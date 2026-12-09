//! Tests of the headless driver: its flags, its codes, the JSON of its
//! commands, and its commands on a store in a temporary home.

use super::*;
use crate::test_support::{EnvVars, TempUserHome};
use std::path::{Path, PathBuf};

const HUB: &str = "http://127.0.0.1:8317";
const KEY: &str = "sk-neutrino-test-key";

fn argv(words: &[&str]) -> Vec<String> {
    std::iter::once("cc-switch-headless")
        .chain(words.iter().copied())
        .map(String::from)
        .collect()
}

fn run(words: &[&str]) -> Result<Reply, Failure> {
    execute(argv(words))
}

fn ok_json(words: &[&str]) -> Value {
    match run(words) {
        Ok(reply) => reply.json,
        Err(failure) => panic!("{words:?} failed: {failure:?}"),
    }
}

fn failure(words: &[&str]) -> Failure {
    match run(words) {
        Ok(reply) => panic!("{words:?} ran: {reply:?}"),
        Err(failure) => failure,
    }
}

/// A temporary home as `HOME`, `USERPROFILE` and `CC_SWITCH_TEST_HOME`, with
/// the store in `store/` under it as `CC_SWITCH_CONFIG_DIR`, settings read
/// from there. Fields drop in order: the store's variable, then the home.
struct Sandbox {
    _store: EnvVars,
    home: TempUserHome,
}

impl Sandbox {
    fn new() -> Self {
        let home = TempUserHome::new();
        let store = home.path().join("store");
        std::fs::create_dir_all(&store).expect("store directory");
        std::fs::create_dir_all(home.path().join(".claude")).expect("claude directory");
        let env = EnvVars::new().set("CC_SWITCH_CONFIG_DIR", &store);
        crate::settings::reload_settings().expect("settings");
        Self { _store: env, home }
    }

    fn path(&self) -> &Path {
        self.home.path()
    }

    fn store(&self) -> PathBuf {
        self.path().join("store")
    }

    fn claude_settings(&self) -> String {
        std::fs::read_to_string(self.path().join(".claude").join("settings.json"))
            .unwrap_or_default()
    }

    fn add_claude_hub(&self) {
        ok_json(&[
            "--json",
            "provider",
            "add",
            "--id",
            "neutrino",
            "--name",
            "Neutrino Hub",
            &format!("--base-url={HUB}"),
            &format!("--api-key={KEY}"),
            "--model",
            "claude-sonnet-4-5",
        ]);
    }
}

impl Drop for Sandbox {
    fn drop(&mut self) {
        let _ = crate::settings::reload_settings();
    }
}

// --- the command line ---

#[test]
fn global_flags_take_the_app_its_aliases_and_json() {
    let global =
        parse_global(argv(&["--json", "--app", "open-code", "provider", "list"])).expect("parsed");
    assert_eq!(global.app, AppType::OpenCode);
    assert_eq!(global.rest, vec!["provider", "list"]);

    let global = parse_global(argv(&["--app=kimi-code", "apps"])).expect("parsed");
    assert_eq!(global.app, AppType::Kimi);

    let global = parse_global(argv(&["apps"])).expect("parsed");
    assert_eq!(global.app, AppType::Claude);
}

#[test]
fn an_unknown_app_is_refused_with_its_code() {
    let refused = parse_global(argv(&["--app", "nosuchapp", "apps"])).unwrap_err();
    assert_eq!(refused.code, CODE_UNKNOWN_APP);
    assert_eq!(refused.status, STATUS_USAGE);
}

#[test]
fn a_flag_without_its_value_is_usage() {
    let refused = parse_global(argv(&["--app"])).unwrap_err();
    assert_eq!(refused.code, CODE_USAGE);

    let words: Vec<String> = ["--id"].iter().map(|word| word.to_string()).collect();
    let refused = Flags::parse(&words).unwrap_err();
    assert_eq!(refused.code, CODE_USAGE);
    assert_eq!(refused.status, STATUS_USAGE);
}

#[test]
fn flags_take_both_spellings_switches_and_words() {
    let words: Vec<String> = ["--id", "a", "--model=m", "--yes", "x", "--common-config"]
        .iter()
        .map(|word| word.to_string())
        .collect();
    let flags = Flags::parse(&words).expect("parsed");
    assert_eq!(flags.get("id").as_deref(), Some("a"));
    assert_eq!(flags.get("model").as_deref(), Some("m"));
    assert!(flags.is_confirmed());
    assert!(flags.has("--common-config"));
    assert_eq!(flags.positional, vec!["x"]);
    assert_eq!(flags.only(&["id"]).unwrap_err().code, CODE_USAGE);
}

#[test]
fn an_unknown_command_is_usage() {
    let refused = failure(&["provider", "rename", "x"]);
    assert_eq!(refused.code, CODE_USAGE);
    assert_eq!(refused.status, STATUS_USAGE);
}

#[test]
fn an_unknown_flag_of_add_is_usage() {
    let refused = failure(&["provider", "add", "--id", "x", "--colour", "red"]);
    assert_eq!(refused.code, CODE_USAGE);
}

// --- the codes ---

#[test]
fn every_kind_of_the_desktop_s_error_has_an_english_code() {
    let io = || std::io::Error::new(std::io::ErrorKind::NotFound, "missing");
    let json_error = || serde_json::from_str::<Value>("{").unwrap_err();
    let cases = vec![
        (AppError::Config("c".into()), "config_error"),
        (AppError::InvalidInput("i".into()), "invalid_input"),
        (AppError::Conflict("x".into()), "conflict"),
        (AppError::io("/tmp/a", io()), "io_error"),
        (
            AppError::IoContext {
                context: "ctx".into(),
                source: io(),
            },
            "io_error",
        ),
        (AppError::json("/tmp/a.json", json_error()), "json_error"),
        (
            AppError::JsonSerialize {
                source: json_error(),
            },
            "json_error",
        ),
        (
            AppError::toml(
                "/tmp/a.toml",
                toml::from_str::<toml::Value>("=").unwrap_err(),
            ),
            "toml_error",
        ),
        (AppError::Lock("l".into()), "lock_failed"),
        (AppError::McpValidation("m".into()), "mcp_invalid"),
        (AppError::Message("m".into()), "failed"),
        (
            AppError::HttpStatus {
                status: 502,
                body: "bad".into(),
            },
            "http_error",
        ),
        (AppError::Database("d".into()), "database_error"),
        (AppError::OmoConfigNotFound, "omo_config_not_found"),
        (AppError::AllProvidersCircuitOpen, "all_providers_open"),
        (AppError::NoProvidersConfigured, "no_providers"),
        (
            AppError::localized("switch.official_blocked_by_proxy", "中文", "english"),
            "switch_official_blocked_by_proxy",
        ),
    ];
    for (error, code) in cases {
        let failure = Failure::from(error);
        assert_eq!(failure.code, code);
        assert_eq!(failure.status, STATUS_FAILED);
        assert!(failure.message.is_ascii(), "{}", failure.message);
    }
}

#[test]
fn a_keyed_error_carries_its_english_message() {
    let failure = Failure::from(AppError::localized("provider.not_found", "中文", "gone"));
    assert_eq!(failure.code, CODE_PROVIDER_NOT_FOUND);
    assert_eq!(failure.message, "gone");
}

// --- commands that open no store ---

#[test]
fn apps_names_the_desktop_s_19_apps() {
    let reply = ok_json(&["--json", "apps"]);
    let ids: Vec<&str> = reply["apps"]
        .as_array()
        .expect("apps")
        .iter()
        .map(|app| app["id"].as_str().expect("id"))
        .collect();
    let expected: Vec<&str> = AppType::all().map(|app| app.spec().id).collect();
    assert_eq!(ids, expected);
    assert_eq!(ids.len(), 19);
    let opencode = reply["apps"]
        .as_array()
        .expect("apps")
        .iter()
        .find(|app| app["id"] == "opencode")
        .expect("opencode");
    assert_eq!(opencode["is_additive"], true);
}

#[test]
fn version_names_the_upstream_version() {
    let reply = ok_json(&["--json", "--version"]);
    assert_eq!(reply["upstream"], env!("CARGO_PKG_VERSION"));
    assert!(reply["version"].as_str().is_some());
}

#[test]
#[serial_test::serial]
fn a_delete_with_json_and_no_yes_asks_nothing() {
    let _sandbox = Sandbox::new();
    let refused = failure(&["--json", "provider", "delete", "neutrino"]);
    assert_eq!(refused.code, CODE_CONFIRMATION_NEEDED);
    assert_eq!(refused.status, STATUS_USAGE);
    let refused = failure(&["--json", "provider", "forget", "neutrino"]);
    assert_eq!(refused.code, CODE_CONFIRMATION_NEEDED);
}

// --- commands on a store ---

#[test]
#[serial_test::serial]
fn claude_code_is_added_made_current_and_listed() {
    let sandbox = Sandbox::new();
    sandbox.add_claude_hub();
    assert!(!sandbox.claude_settings().contains(HUB));

    let used = ok_json(&["--json", "use", "neutrino"]);
    assert_eq!(used["app"], "claude");
    assert_eq!(used["id"], "neutrino");
    assert!(used["warnings"].is_array());
    let settings = sandbox.claude_settings();
    assert!(settings.contains(HUB), "{settings}");
    assert!(settings.contains(KEY), "{settings}");

    let current = ok_json(&["--json", "provider", "current"]);
    assert_eq!(current["id"], "neutrino");
    assert_eq!(current["name"], "Neutrino Hub");

    let listed = ok_json(&["--json", "provider", "list"]);
    assert_eq!(listed["current"], "neutrino");
    let rows = listed["providers"].as_array().expect("providers");
    let hub = rows
        .iter()
        .find(|row| row["id"] == "neutrino")
        .expect("hub");
    assert_eq!(hub["is_current"], true);
    assert!(rows.iter().any(|row| row["id"] == "claude-official"));

    assert!(sandbox.store().join("cc-switch.db").is_file());
    assert!(!sandbox.path().join(".cc-switch").exists());
}

#[test]
#[serial_test::serial]
fn an_id_the_store_holds_is_refused_by_add() {
    let sandbox = Sandbox::new();
    sandbox.add_claude_hub();
    let refused = failure(&[
        "provider",
        "add",
        "--id",
        "neutrino",
        &format!("--base-url={HUB}"),
        &format!("--api-key={KEY}"),
    ]);
    assert_eq!(refused.code, CODE_PROVIDER_EXISTS);
}

#[test]
#[serial_test::serial]
fn an_id_the_store_lacks_is_refused_by_use_delete_and_forget() {
    let _sandbox = Sandbox::new();
    assert_eq!(failure(&["use", "nosuch"]).code, CODE_PROVIDER_NOT_FOUND);
    assert_eq!(
        failure(&["provider", "delete", "nosuch", "--yes"]).code,
        CODE_PROVIDER_NOT_FOUND
    );
    assert_eq!(
        failure(&["provider", "forget", "nosuch", "--yes"]).code,
        CODE_PROVIDER_NOT_FOUND
    );
}

#[test]
#[serial_test::serial]
fn the_current_provider_is_refused_by_delete() {
    let sandbox = Sandbox::new();
    sandbox.add_claude_hub();
    ok_json(&["use", "neutrino"]);
    let refused = failure(&["--json", "provider", "delete", "neutrino", "--yes"]);
    assert_eq!(refused.code, CODE_PROVIDER_IN_USE);
    assert_eq!(refused.status, STATUS_FAILED);
}

#[test]
#[serial_test::serial]
fn a_provider_that_needs_the_router_is_refused() {
    let _sandbox = Sandbox::new();
    let refused = failure(&[
        "provider",
        "add",
        "--id",
        "routed",
        &format!("--base-url={HUB}"),
        &format!("--api-key={KEY}"),
        "--model=m",
        "--api-format=openai_chat",
    ]);
    assert_eq!(refused.code, CODE_NEEDS_ROUTER);
}

#[test]
#[serial_test::serial]
fn forget_keeps_the_live_file_and_clears_the_current_pointer() {
    let sandbox = Sandbox::new();
    sandbox.add_claude_hub();
    ok_json(&["use", "neutrino"]);
    let before = sandbox.claude_settings();

    let forgot = ok_json(&["--json", "provider", "forget", "neutrino", "--yes"]);
    assert_eq!(forgot["id"], "neutrino");

    assert_eq!(sandbox.claude_settings(), before);
    let current = ok_json(&["--json", "provider", "current"]);
    assert_ne!(current["id"], "neutrino");
    let listed = ok_json(&["--json", "provider", "list"]);
    let rows = listed["providers"].as_array().expect("providers");
    assert!(rows.iter().all(|row| row["id"] != "neutrino"));
}

#[test]
#[serial_test::serial]
fn a_provider_switched_away_from_is_deleted() {
    let sandbox = Sandbox::new();
    sandbox.add_claude_hub();
    ok_json(&["use", "neutrino"]);
    ok_json(&["use", "claude-official"]);
    let deleted = ok_json(&["--json", "provider", "delete", "neutrino", "--yes"]);
    assert_eq!(deleted["id"], "neutrino");
    assert!(!sandbox.claude_settings().contains(KEY));
}

#[test]
#[serial_test::serial]
fn settings_are_stored_in_the_store() {
    let sandbox = Sandbox::new();
    let set = ok_json(&["--json", "settings", "set", "language", "en"]);
    assert_eq!(set, json!({"key": "language", "value": "en"}));
    ok_json(&["settings", "set", "qoder-edition", "global"]);
    assert_eq!(
        crate::settings::get_settings().language.as_deref(),
        Some("en")
    );
    assert!(sandbox.store().join("settings.json").is_file());
    assert!(!sandbox.path().join(".cc-switch").exists());
    assert_eq!(
        failure(&["settings", "set", "language", "xx"]).code,
        CODE_USAGE
    );
}

#[test]
#[serial_test::serial]
fn the_common_snippet_is_stored_and_shown() {
    let sandbox = Sandbox::new();
    let file = sandbox.path().join("payload");
    std::fs::write(&file, "{\"includeCoAuthoredBy\": false}").expect("payload");
    let path = file.to_string_lossy().to_string();
    ok_json(&["config", "common", "set", "--file", &path]);
    let shown = ok_json(&["--json", "config", "common", "show"]);
    assert_eq!(shown["snippet"], "{\"includeCoAuthoredBy\": false}");
}
