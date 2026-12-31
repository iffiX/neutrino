//! The desktop cc-switch's provider, MCP and settings services, driven by
//! arguments instead of the window.
//!
//! Copied into `cc_switch_lib` as `crate::headless` by Neutrino's build, so it
//! calls the same crate-internal functions the window's startup and its link
//! import call. Every write goes through `ProviderService`, `McpService`, the
//! settings or the database, as the window's commands do. Nothing here writes
//! a tool's file itself.

use crate::app_config::AppType;
use crate::database::Database;
use crate::deeplink::DeepLinkImportRequest;
use crate::error::AppError;
use crate::provider::{Provider, ProviderMeta};
use crate::services::mcp::McpService;
use crate::services::provider::ProviderService;
use crate::store::AppState;
use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::str::FromStr;
use std::sync::Arc;

#[cfg(test)]
mod tests;

/// The build's version, `<upstream version>-<recipe>`, set by Neutrino's build.
const VERSION: &str = match option_env!("CC_SWITCH_HEADLESS_VERSION") {
    Some(version) => version,
    None => "dev",
};

/// The desktop's own version, the upstream tag the build was made from.
const UPSTREAM_VERSION: &str = env!("CARGO_PKG_VERSION");

/// Exit status of a command that ran.
const STATUS_OK: i32 = 0;
/// Exit status of a command that failed.
const STATUS_FAILED: i32 = 1;
/// Exit status of a command line that cannot run.
const STATUS_USAGE: i32 = 2;

/// Codes of the failures this driver finds itself.
const CODE_USAGE: &str = "usage";
const CODE_UNKNOWN_APP: &str = "unknown_app";
const CODE_CONFIRMATION_NEEDED: &str = "confirmation_needed";
const CODE_PROVIDER_NOT_FOUND: &str = "provider_not_found";
const CODE_PROVIDER_EXISTS: &str = "provider_exists";
const CODE_PROVIDER_IN_USE: &str = "provider_in_use";
const CODE_NEEDS_ROUTER: &str = "needs_router";

/// Flags that take no value.
const SWITCHES: &[&str] = &["--common-config", "--yes", "-y"];

/// The languages `settings set language` takes.
const LANGUAGES: &[&str] = &["en", "zh", "zh-TW", "ja"];

/// The CLI fork's spellings of two app ids, and the ids they stand for.
const APP_ALIASES: &[(&str, &str)] = &[("open-code", "opencode"), ("open-claw", "openclaw")];

const USAGE: &str = "\
cc-switch-headless: the desktop cc-switch's provider services without its window

Usage: cc-switch-headless [--app APP] [--json] COMMAND ...

  --version                             the version
  apps                                  the app ids, and which are additive
  provider list                         the providers of APP
  provider current                      the current provider of APP
  provider add --id ID [--name NAME] [--base-url URL] [--api-key KEY]
               [--model M] [--opus-model M] [--sonnet-model M] [--haiku-model M]
               [--api-format anthropic|openai_chat|openai_responses|gemini_native]
               [--config JSON] [--common-config]
                                        add a provider; an additive app gets it
                                        written into its file at once
  provider use ID | use ID              make ID current, or enable it in an
                                        additive app
  provider delete ID [--yes]            delete a provider and take it out of the
                                        app's file; asks (y/N) without --yes
  provider forget ID [--yes]            delete a provider's row from the store
                                        alone; asks (y/N) without --yes
  provider import-link URL              the window's ccswitch:// import
  mcp import                            take APP's live MCP servers into the store
  config common show                    the common snippet of APP
  config common extract --file F        the common part of a live settings payload
  config common set --file F            store F as the common snippet of APP
  settings set language en|zh|zh-TW|ja  the language of the desktop's defaults
  settings set qoder-edition global|cn  which Qoder CLI edition is managed

APP is one of the 20 app ids `apps` lists, claude when left out.
--json prints one JSON document on standard output; a failure prints
{\"error\": {\"code\", \"message\"}}. The exit status is 0, 1 for a failure and
2 for a command line that cannot run.
The store is ~/.cc-switch, or the directory CC_SWITCH_CONFIG_DIR names.
";

/// Runs one command, prints its result and returns the exit status.
pub fn main_with_args(args: Vec<String>) -> i32 {
    let is_json = args.iter().skip(1).any(|arg| arg == "--json");
    let status = match execute(args) {
        Ok(reply) => {
            reply.print(is_json);
            STATUS_OK
        }
        Err(failure) => {
            failure.print(is_json);
            failure.status
        }
    };
    // The window's exit step: the empty values a Claude Code switch wrote for
    // open sessions are removed, at most 3 seconds after the switch.
    crate::services::provider::claude_direct::finish_tombstones_before_exit();
    status
}

/// What a command prints: its text, and its JSON document for `--json`.
#[derive(Debug)]
struct Reply {
    text: String,
    json: Value,
}

impl Reply {
    fn new(text: impl Into<String>, json: Value) -> Self {
        Self {
            text: text.into(),
            json,
        }
    }

    fn print(&self, is_json: bool) {
        if is_json {
            println!("{}", self.json);
        } else if !self.text.is_empty() {
            println!("{}", self.text.trim_end_matches('\n'));
        }
    }
}

/// A command that failed: its code, its English message and its exit status.
#[derive(Debug)]
struct Failure {
    code: String,
    message: String,
    status: i32,
}

impl Failure {
    fn new(code: &str, message: impl Into<String>) -> Self {
        Self {
            code: code.to_string(),
            message: message.into(),
            status: STATUS_FAILED,
        }
    }

    fn usage(message: impl Into<String>) -> Self {
        Self {
            code: CODE_USAGE.to_string(),
            message: message.into(),
            status: STATUS_USAGE,
        }
    }

    fn print(&self, is_json: bool) {
        if is_json {
            println!(
                "{}",
                json!({"error": {"code": self.code, "message": self.message}})
            );
        } else {
            eprintln!("Error: {} [{}]", self.message, self.code);
            if self.code == CODE_USAGE {
                eprint!("\n{USAGE}");
            }
        }
    }
}

impl From<AppError> for Failure {
    fn from(error: AppError) -> Self {
        let (code, message) = match error {
            AppError::Localized { key, en, .. } => (key.replace('.', "_"), en),
            AppError::Config(text) => ("config_error".into(), text),
            AppError::InvalidInput(text) => ("invalid_input".into(), text),
            AppError::Conflict(text) => ("conflict".into(), text),
            AppError::Io { path, source } => ("io_error".into(), format!("{path}: {source}")),
            AppError::IoContext { context, source } => {
                ("io_error".into(), format!("{context}: {source}"))
            }
            AppError::Json { path, source } => ("json_error".into(), format!("{path}: {source}")),
            AppError::JsonSerialize { source } => ("json_error".into(), source.to_string()),
            AppError::Toml { path, source } => ("toml_error".into(), format!("{path}: {source}")),
            AppError::Lock(text) => ("lock_failed".into(), text),
            AppError::McpValidation(text) => ("mcp_invalid".into(), text),
            AppError::Message(text) => ("failed".into(), text),
            AppError::HttpStatus { status, body } => {
                ("http_error".into(), format!("HTTP {status}: {body}"))
            }
            AppError::Database(text) | AppError::PreMigrationBackup(text) => {
                ("database_error".into(), text)
            }
            AppError::OmoConfigNotFound => (
                "omo_config_not_found".into(),
                "the Oh My OpenCode configuration file is missing".into(),
            ),
            AppError::AllProvidersCircuitOpen => (
                "all_providers_open".into(),
                "every provider's circuit is open".into(),
            ),
            AppError::NoProvidersConfigured => {
                ("no_providers".into(), "no provider is configured".into())
            }
        };
        Self {
            code,
            message,
            status: STATUS_FAILED,
        }
    }
}

/// The global flags and the command's words.
#[derive(Debug)]
struct Global {
    app: AppType,
    rest: Vec<String>,
}

fn parse_global(args: Vec<String>) -> Result<Global, Failure> {
    let mut app = String::from("claude");
    let mut rest = Vec::new();
    let mut iter = args.into_iter().skip(1);
    while let Some(arg) = iter.next() {
        if arg == "--app" {
            app = iter
                .next()
                .ok_or_else(|| Failure::usage("--app needs a value"))?;
        } else if let Some(value) = arg.strip_prefix("--app=") {
            app = value.to_string();
        } else if arg != "--json" {
            rest.push(arg);
        }
    }
    let app = APP_ALIASES
        .iter()
        .find(|(alias, _)| *alias == app)
        .map(|(_, id)| id.to_string())
        .unwrap_or(app);
    let app = AppType::from_str(&app).map_err(|_| Failure {
        code: CODE_UNKNOWN_APP.to_string(),
        message: format!("'{app}' is none of the apps `apps` lists"),
        status: STATUS_USAGE,
    })?;
    Ok(Global { app, rest })
}

/// The flags of one command: `--name value`, `--name=value`, bare switches and
/// the words in between.
#[derive(Debug)]
struct Flags {
    values: Vec<(String, String)>,
    switches: Vec<String>,
    positional: Vec<String>,
}

impl Flags {
    fn parse(args: &[String]) -> Result<Self, Failure> {
        let mut flags = Self {
            values: Vec::new(),
            switches: Vec::new(),
            positional: Vec::new(),
        };
        let mut index = 0;
        while index < args.len() {
            let arg = &args[index];
            if SWITCHES.contains(&arg.as_str()) {
                flags.switches.push(arg.clone());
            } else if let Some(body) = arg.strip_prefix("--") {
                if let Some((name, value)) = body.split_once('=') {
                    flags.values.push((name.to_string(), value.to_string()));
                } else {
                    let value = args
                        .get(index + 1)
                        .ok_or_else(|| Failure::usage(format!("--{body} needs a value")))?;
                    flags.values.push((body.to_string(), value.clone()));
                    index += 1;
                }
            } else {
                flags.positional.push(arg.clone());
            }
            index += 1;
        }
        Ok(flags)
    }

    fn get(&self, name: &str) -> Option<String> {
        self.values
            .iter()
            .rev()
            .find(|(key, _)| key == name)
            .map(|(_, value)| value.clone())
    }

    fn has(&self, name: &str) -> bool {
        self.switches.iter().any(|value| value == name)
    }

    fn is_confirmed(&self) -> bool {
        self.has("--yes") || self.has("-y")
    }

    /// Refuses every value flag outside `known`.
    fn only(&self, known: &[&str]) -> Result<(), Failure> {
        match self
            .values
            .iter()
            .find(|(name, _)| !known.contains(&name.as_str()))
        {
            Some((name, _)) => Err(Failure::usage(format!("unknown flag --{name}"))),
            None => Ok(()),
        }
    }

    /// The one word a command takes.
    fn one_word(&self, command: &str) -> Result<String, Failure> {
        match self.positional.as_slice() {
            [word] => Ok(word.clone()),
            [] => Err(Failure::usage(format!("{command} needs an id"))),
            _ => Err(Failure::usage(format!("{command} takes one id"))),
        }
    }
}

fn execute(args: Vec<String>) -> Result<Reply, Failure> {
    let is_json = args.iter().skip(1).any(|arg| arg == "--json");
    let global = parse_global(args)?;
    let app = &global.app;
    let words: Vec<&str> = global.rest.iter().map(String::as_str).collect();
    match words.as_slice() {
        [] | ["help"] | ["--help"] | ["-h"] => Ok(Reply::new(USAGE, json!({"usage": USAGE}))),
        ["--version"] | ["version"] => Ok(Reply::new(
            format!("cc-switch-headless {VERSION} (cc-switch {UPSTREAM_VERSION})"),
            json!({"version": VERSION, "upstream": UPSTREAM_VERSION}),
        )),
        ["apps"] => Ok(list_apps()),
        ["provider", "list"] => provider_list(&open_state()?, app),
        ["provider", "current"] => provider_current(&open_state()?, app),
        ["provider", "add", ..] => {
            let flags = Flags::parse(&global.rest[2..])?;
            provider_add(&open_state()?, app, &flags)
        }
        ["provider", "use", id] | ["use", id] | ["provider", "switch", id] => {
            provider_use(&open_state()?, app, id)
        }
        ["provider", "delete", ..] | ["provider", "forget", ..] => {
            let is_forget = words[1] == "forget";
            let command = format!("provider {}", words[1]);
            let flags = Flags::parse(&global.rest[2..])?;
            flags.only(&[])?;
            let id = flags.one_word(&command)?;
            if !flags.is_confirmed() && !confirm(&command, app, &id, is_json)? {
                return Ok(Reply::new(
                    "Cancelled",
                    json!({"app": app.as_str(), "id": ""}),
                ));
            }
            let state = open_state()?;
            if is_forget {
                provider_forget(&state, app, &id)
            } else {
                provider_delete(&state, app, &id)
            }
        }
        ["provider", "import-link", url] => import_link(&open_state()?, url),
        ["mcp", "import"] => {
            let count = McpService::import_from_app(&open_state()?, app)?;
            Ok(Reply::new(
                format!("Imported {count} MCP server(s) from {}", app.as_str()),
                json!({"app": app.as_str(), "count": count}),
            ))
        }
        ["config", "common", ..] => {
            let flags = Flags::parse(&global.rest[2..])?;
            config_common(app, &flags)
        }
        ["settings", "set", key, value] => settings_set(key, value),
        _ => Err(Failure::usage(format!(
            "unknown command: {}",
            global.rest.join(" ")
        ))),
    }
}

/// Asks `(y/N)` on standard input; with `--json` nothing is asked.
fn confirm(command: &str, app: &AppType, id: &str, is_json: bool) -> Result<bool, Failure> {
    if is_json {
        return Err(Failure {
            code: CODE_CONFIRMATION_NEEDED.to_string(),
            message: format!("{command} with --json needs --yes"),
            status: STATUS_USAGE,
        });
    }
    print!(
        "{} provider '{id}' of {}? (y/N) ",
        verb(command),
        app.as_str()
    );
    std::io::stdout().flush().ok();
    let mut answer = String::new();
    std::io::stdin().lock().read_line(&mut answer).ok();
    Ok(matches!(answer.trim().to_lowercase().as_str(), "y" | "yes"))
}

fn verb(command: &str) -> &'static str {
    if command.ends_with("forget") {
        "Forget"
    } else {
        "Delete"
    }
}

/// The store, opened as the window opens it, with the window's startup steps
/// that touch providers in its order (`lib.rs` setup). It finishes a
/// half-written tool file and takes each live configuration never seen before
/// in as `default`. Then come DeepSeek Harness's profiles, the official
/// providers seeded once, and the additive apps' live providers. Skills,
/// history migrations, the proxy and the tray are left out.
fn open_state() -> Result<AppState, Failure> {
    use crate::services::provider as p;
    let db = Arc::new(Database::init()?);
    crate::mode::operation::recover_on_startup(&db);
    let state = AppState::new(db);

    for app_type in AppType::all().filter(p::imports_default_config) {
        if !p::should_import_default_config_on_startup(&state, &app_type).unwrap_or(false) {
            continue;
        }
        if let Err(error) = ProviderService::import_default_config(&state, app_type.clone()) {
            log::debug!(
                "no live config to import for {}: {error}",
                app_type.as_str()
            );
        }
    }
    if let Err(error) = p::initialize_dsh_profiles(&state) {
        log::warn!("reading DeepSeek Harness profiles failed: {error}");
    }
    if let Err(error) = state.db.init_default_official_providers() {
        log::warn!("seeding the official providers failed: {error}");
    }
    let imports: [(&str, fn(&AppState) -> Result<usize, AppError>); 6] = [
        ("opencode", p::import_opencode_providers_from_live),
        ("openclaw", p::import_openclaw_providers_from_live),
        ("hermes", p::import_hermes_providers_from_live),
        ("pi", p::import_pi_providers_from_live),
        ("omp", p::import_omp_providers_from_live),
        ("zcode", p::import_zcode_providers_from_live),
    ];
    for (name, import) in imports {
        if let Err(error) = import(&state) {
            log::warn!("reading the live providers of {name} failed: {error}");
        }
    }
    Ok(state)
}

fn list_apps() -> Reply {
    let apps: Vec<Value> = AppType::all()
        .map(|app| {
            let spec = app.spec();
            json!({"id": spec.id, "is_additive": spec.additive})
        })
        .collect();
    let text = apps
        .iter()
        .map(|app| {
            let kind = if app["is_additive"].as_bool() == Some(true) {
                "additive"
            } else {
                "switching"
            };
            format!("{:<16} {kind}", app["id"].as_str().unwrap_or_default())
        })
        .collect::<Vec<_>>()
        .join("\n");
    Reply::new(text, json!({ "apps": apps }))
}

fn current_id(state: &AppState, app: &AppType) -> Result<String, Failure> {
    Ok(ProviderService::current(state, app.clone())?)
}

fn has_provider(state: &AppState, app: &AppType, id: &str) -> Result<bool, Failure> {
    if state.db.get_provider_by_id(id, app)?.is_some() {
        return Ok(true);
    }
    Ok(state.db.get_unreadable_provider(app, id)?.is_some())
}

fn require_provider(state: &AppState, app: &AppType, id: &str) -> Result<(), Failure> {
    if has_provider(state, app, id)? {
        return Ok(());
    }
    Err(Failure::new(
        CODE_PROVIDER_NOT_FOUND,
        format!("{} has no provider '{id}'", app.as_str()),
    ))
}

fn provider_list(state: &AppState, app: &AppType) -> Result<Reply, Failure> {
    let providers = ProviderService::list(state, app.clone())?;
    let current = current_id(state, app).unwrap_or_default();
    let rows: Vec<Value> = providers
        .values()
        .map(|provider| {
            json!({
                "id": provider.id,
                "name": provider.name,
                "category": provider.category,
                "is_current": provider.id == current,
            })
        })
        .collect();
    // The CLI fork's table: cells split by U+2506, the id in the second cell.
    let mut text = String::from("│   ┆ ID ┆ Name │");
    for provider in providers.values() {
        let mark = if provider.id == current { "✓" } else { " " };
        text.push_str(&format!(
            "\n│ {mark} ┆ {} ┆ {} │",
            provider.id, provider.name
        ));
    }
    Ok(Reply::new(
        text,
        json!({"app": app.as_str(), "current": current, "providers": rows}),
    ))
}

fn provider_current(state: &AppState, app: &AppType) -> Result<Reply, Failure> {
    let current = current_id(state, app)?;
    let name = if current.is_empty() {
        String::new()
    } else {
        state
            .db
            .get_provider_by_id(&current, app)?
            .map(|provider| provider.name)
            .unwrap_or_default()
    };
    let text = if current.is_empty() {
        format!("No current provider for {}", app.as_str())
    } else {
        format!("ID: {current}\nName: {name}")
    };
    Ok(Reply::new(
        text,
        json!({"app": app.as_str(), "id": current, "name": name}),
    ))
}

/// Builds the provider as the window's `ccswitch://` import builds it from the
/// same fields (`deeplink::provider::build_provider_from_request`), under the
/// given id.
fn provider_add(state: &AppState, app: &AppType, flags: &Flags) -> Result<Reply, Failure> {
    flags.only(&[
        "id",
        "name",
        "base-url",
        "api-key",
        "model",
        "opus-model",
        "sonnet-model",
        "haiku-model",
        "api-format",
        "config",
    ])?;
    if let Some(word) = flags.positional.first() {
        return Err(Failure::usage(format!(
            "provider add takes no word '{word}'"
        )));
    }
    let id = flags
        .get("id")
        .filter(|id| !id.is_empty())
        .ok_or_else(|| Failure::usage("provider add needs --id"))?;
    let name = flags.get("name").unwrap_or_else(|| id.clone());
    let base_url = flags.get("base-url");

    let mut provider = if let Some(config) = flags.get("config") {
        let settings: Value = serde_json::from_str(&config)
            .map_err(|error| Failure::usage(format!("--config is no JSON: {error}")))?;
        Provider::with_id(id.clone(), name.clone(), settings, base_url.clone())
    } else if *app == AppType::Codebuddy {
        codebuddy_provider(&id, &name, flags)?
    } else {
        let request = DeepLinkImportRequest {
            version: "v1".into(),
            resource: "provider".into(),
            app: Some(app.as_str().to_string()),
            name: Some(name.clone()),
            enabled: Some(true),
            homepage: base_url.clone(),
            endpoint: base_url.clone(),
            api_key: flags.get("api-key"),
            model: flags.get("model"),
            haiku_model: flags.get("haiku-model"),
            sonnet_model: flags.get("sonnet-model"),
            opus_model: flags.get("opus-model"),
            api_format: flags.get("api-format"),
            ..Default::default()
        };
        let request = crate::deeplink::parse_and_merge_config(&request)?;
        let mut provider = crate::deeplink::build_provider_from_request(app, &request)?;
        provider.id = id.clone();
        if *app == AppType::Kimi {
            namespace_kimi_models(&mut provider.settings_config, &id);
        }
        provider
    };
    refuse_routed(app, &provider)?;
    if has_provider(state, app, &id)? {
        return Err(Failure::new(
            CODE_PROVIDER_EXISTS,
            format!("{} already has a provider '{id}'", app.as_str()),
        ));
    }
    if flags.has("--common-config") {
        provider
            .meta
            .get_or_insert_with(ProviderMeta::default)
            .common_config_enabled = Some(true);
    }

    if app.spec().additive {
        ProviderService::add(state, app.clone(), provider, true)?;
    } else {
        ProviderService::add_without_switching(state, app.clone(), provider)?;
    }
    Ok(Reply::new(
        format!("Added provider '{id}' to {}", app.as_str()),
        json!({"app": app.as_str(), "id": id}),
    ))
}

/// The model table key the window's import gives a Kimi Code provider,
/// `<provider id>/<model>` (`deeplink::provider::namespace_kimi_models`).
fn namespace_kimi_models(settings: &mut Value, id: &str) {
    if let Some(models) = settings.get_mut("models").and_then(Value::as_object_mut) {
        *models = std::mem::take(models)
            .into_iter()
            .map(|(key, model)| (format!("{id}/{key}"), model))
            .collect();
    }
}

/// The one `models.json` entry the window's form writes for CodeBuddy, which
/// has no link import. Its key is the provider id and its `url` the full Chat
/// Completions address.
fn codebuddy_provider(id: &str, name: &str, flags: &Flags) -> Result<Provider, Failure> {
    let base_url = flags
        .get("base-url")
        .ok_or_else(|| Failure::usage("provider add for codebuddy needs --base-url"))?;
    let trimmed = base_url.trim_end_matches('/');
    let url = if trimmed.ends_with("/chat/completions") {
        trimmed.to_string()
    } else {
        format!("{trimmed}/chat/completions")
    };
    let entry = json!({
        "name": flags.get("model").unwrap_or_else(|| name.to_string()),
        "vendor": name,
        "url": url,
        "apiKey": flags.get("api-key").unwrap_or_default(),
        "supportsToolCall": true,
    });
    Ok(Provider::with_id(
        id.to_string(),
        name.to_string(),
        entry,
        Some(base_url),
    ))
}

/// Refuses a provider the desktop serves through its local router: a protocol
/// the tool does not speak, a full URL or an OAuth account. The router runs in
/// the window's process.
fn refuse_routed(app: &AppType, provider: &Provider) -> Result<(), Failure> {
    if crate::tray::provider_needs_routing(app, provider) {
        return Err(Failure::new(
            CODE_NEEDS_ROUTER,
            format!(
                "provider '{}' of {} needs the desktop's local router",
                provider.id,
                app.as_str()
            ),
        ));
    }
    Ok(())
}

fn provider_use(state: &AppState, app: &AppType, id: &str) -> Result<Reply, Failure> {
    require_provider(state, app, id)?;
    if let Some(provider) = state.db.get_provider_by_id(id, app)? {
        refuse_routed(app, &provider)?;
    }
    let result = ProviderService::switch(state, app.clone(), id)?;
    let mut text = format!("Switched {} to '{id}'", app.as_str());
    for warning in &result.warnings {
        text.push_str(&format!("\nWarning: {warning}"));
    }
    Ok(Reply::new(
        text,
        json!({"app": app.as_str(), "id": id, "warnings": result.warnings}),
    ))
}

fn provider_delete(state: &AppState, app: &AppType, id: &str) -> Result<Reply, Failure> {
    require_provider(state, app, id)?;
    if !app.spec().additive && crate::mode::current::is_referenced(&state.db, app, id)? {
        return Err(Failure::new(
            CODE_PROVIDER_IN_USE,
            format!(
                "provider '{id}' is the current provider of {}",
                app.as_str()
            ),
        ));
    }
    ProviderService::delete(state, app.clone(), id)?;
    Ok(Reply::new(
        format!("Deleted provider '{id}' from {}", app.as_str()),
        json!({"app": app.as_str(), "id": id}),
    ))
}

/// Deletes the provider's row from the store alone. The app's direct pointer is
/// cleared first when it names the provider. No live file is read or written.
fn provider_forget(state: &AppState, app: &AppType, id: &str) -> Result<Reply, Failure> {
    use crate::mode::current::{provider_for, Purpose};
    require_provider(state, app, id)?;
    if provider_for(&state.db, app, Purpose::Direct)?.as_deref() == Some(id) {
        crate::settings::set_current_provider(app, None)?;
    }
    state.db.delete_provider(app, id)?;
    Ok(Reply::new(
        format!("Forgot provider '{id}' of {}", app.as_str()),
        json!({"app": app.as_str(), "id": id}),
    ))
}

/// The window's own `ccswitch://` import, past its confirmation dialog.
fn import_link(state: &AppState, url: &str) -> Result<Reply, Failure> {
    let request = crate::deeplink::parse_deeplink_url(url)?;
    let app = request.app.clone().unwrap_or_default();
    let imported = crate::deeplink::import_provider_from_deeplink(state, request)?;
    if let Some(error) = imported.activation_error {
        return Err(AppError::Message(error).into());
    }
    let id = imported.id;
    Ok(Reply::new(
        format!("Imported provider '{id}' to {app}"),
        json!({"app": app, "id": id}),
    ))
}

/// The device settings the window sets on its settings page. Without them the
/// desktop follows the system locale, and with no locale at all it picks
/// Chinese and Qoder's China edition (`tray::detect_system_tray_language`,
/// `qoder_config::edition_for`).
fn settings_set(key: &str, value: &str) -> Result<Reply, Failure> {
    let mut settings = crate::settings::get_settings();
    match key {
        "language" if LANGUAGES.contains(&value) => settings.language = Some(value.to_string()),
        "language" => {
            return Err(Failure::usage(format!(
                "language is one of {}, not '{value}'",
                LANGUAGES.join(", ")
            )))
        }
        "qoder-edition" => {
            settings.qoder_edition = Some(match value {
                "global" => crate::settings::QoderEdition::Global,
                "cn" => crate::settings::QoderEdition::Cn,
                other => {
                    return Err(Failure::usage(format!(
                        "qoder-edition is global or cn, not '{other}'"
                    )))
                }
            })
        }
        other => {
            return Err(Failure::usage(format!(
                "settings set takes language or qoder-edition, not '{other}'"
            )))
        }
    }
    crate::settings::update_settings(settings)?;
    Ok(Reply::new(
        format!("Set {key} to {value}"),
        json!({"key": key, "value": value}),
    ))
}

fn config_common(app: &AppType, flags: &Flags) -> Result<Reply, Failure> {
    flags.only(&["file"])?;
    let action = match flags.positional.as_slice() {
        [action] => action.as_str(),
        _ => return Err(Failure::usage("config common takes show, extract or set")),
    };
    match action {
        "show" => {
            let state = open_state()?;
            let snippet = state.db.get_config_snippet(app)?.unwrap_or_default();
            Ok(Reply::new(
                format!("App: {}\n{snippet}", app.as_str()),
                json!({"app": app.as_str(), "snippet": snippet}),
            ))
        }
        "extract" => {
            let text = read_file_flag(flags, "extract")?;
            let settings: Value = serde_json::from_str(&text)
                .map_err(|error| Failure::new("json_error", format!("--file: {error}")))?;
            let snippet = ProviderService::extract_common_config_snippet_from_settings(
                app.clone(),
                &settings,
            )?;
            Ok(Reply::new(
                snippet.clone(),
                json!({"app": app.as_str(), "snippet": snippet}),
            ))
        }
        "set" => {
            let text = read_file_flag(flags, "set")?;
            let state = open_state()?;
            state.db.set_config_snippet(app, Some(text))?;
            state.db.set_config_snippet_cleared(app, false)?;
            Ok(Reply::new(
                format!("Stored the common snippet of {}", app.as_str()),
                json!({ "app": app.as_str() }),
            ))
        }
        other => Err(Failure::usage(format!(
            "config common takes show, extract or set, not '{other}'"
        ))),
    }
}

fn read_file_flag(flags: &Flags, action: &str) -> Result<String, Failure> {
    let path = flags
        .get("file")
        .ok_or_else(|| Failure::usage(format!("config common {action} needs --file")))?;
    std::fs::read_to_string(&path).map_err(|error| Failure::from(AppError::io(&path, error)))
}
