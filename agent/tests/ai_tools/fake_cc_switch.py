"""cc-switch-headless as a small scripted store, and an account it runs as.

The store answers the way cc-switch-headless does to the commands the
switcher makes, and keeps every call in order. The account is a home of
files in memory: whatever the session reads, writes or removes there is a
call recorded too, so a test can say what was done and as whom.

A switching tool has one current provider and the seeded official one;
``use`` writes the hub's settings into the tool's files, for Claude Code,
Codex and Gemini only into a tool directory that is there, and switching
to another provider writes that provider's settings laid out its own way.
Antigravity CLI's file names ``wireProtocol`` ``openai`` for a provider
added with ``--api-format openai_chat``, and ``genai`` otherwise.
An additive tool keeps the hub's provider beside the account's own in its
file from ``provider add`` on, with none current; OpenCode takes its
provider whole as ``--config``, with each model's ``limit.input`` dropped.
``provider delete`` takes ``--yes`` and refuses the current provider, and
Kimi Code's, Qoder CLI's and MiniMax Code's while their file names the hub's
model as the default; ``provider forget`` takes a provider out of the store alone; both ask
and change nothing without ``--yes``.
``--json provider list`` prints
``{app, current, providers: [{id, name, category, is_current}]}``.
"""

import json

from neutrino_agent.ai_tools.constants import (
    AI_TOOLS_APP_KEPT_FILES,
    AI_TOOLS_APPS,
    AI_TOOLS_CC_SWITCH_APPS,
    AI_TOOLS_OFFICIAL_PROVIDERS,
    AI_TOOLS_PROVIDER_ID,
    AI_TOOLS_STORE_SETTINGS_NAME,
    AI_TOOLS_SWITCHING_APPS,
)
from neutrino_agent.ai_tools.switcher import app_dir
from neutrino_agent.exceptions import ToolSwitchError

# Each tool by cc-switch's own name for it.
APPS_BY_CC_SWITCH_NAME = {name: app for app, name in AI_TOOLS_CC_SWITCH_APPS.items()}
# The tools whose files cc-switch writes only into a directory that is there.
DIR_BOUND_APPS = ("claude", "codex", "gemini")
# Antigravity CLI's ``wireProtocol`` by the API format its provider was added
# in; ``genai`` for none.
AGY_WIRE_PROTOCOLS = {"openai_chat": "openai", "gemini_native": "genai"}
# What cc-switch-headless says to a delete or a forget without ``--yes``
# whose standard input gives no answer; it exits 0 and changes nothing.
CANCELLED = "Cancelled"
# The tools that refuse to delete the provider their file names as the default.
DEFAULT_HOLDING_APPS = ("kimi", "qoder", "mcode")
# MiniMax Code's model line, YAML above the JSON the fake writes its file in.
MCODE_MODEL_LINE = "defaultModel:"


def split_model_line(app: str, text: str) -> tuple:
    """MiniMax Code's model line apart from the rest of its file; none for another tool."""
    if app != "mcode":
        return "", text
    lines = text.splitlines(keepends=True)
    head = "".join(line for line in lines if line.startswith(MCODE_MODEL_LINE))
    return head, "".join(
        line for line in lines if not line.startswith(MCODE_MODEL_LINE)
    )


def has_dir(files: dict, dirs: set, path: str) -> bool:
    """Whether a directory is in a home of files in memory."""
    return path in dirs or any(
        name.startswith(path + "/") or name.startswith(path + "\\") for name in files
    )


def flag_values(arguments) -> dict:
    """The ``--flag=value`` pairs of a provider add, as a dict."""
    return {
        flag: value
        for flag, value in (
            argument.split("=", 1) for argument in arguments if "=" in argument
        )
    }


def os_of(home: str) -> str:
    """The system a home is spelled for."""
    return "windows" if ":" in home[:3] else "linux"


class FakeCcSwitch:
    """cc-switch, scripted: a store per tool, and every call made."""

    HEADER = "Common Config Snippet\n=====\nApp: {app}\n"

    def __init__(self, *, current="default", extracted=""):
        self.calls: list = []
        self.stores: list = []
        self.current = {
            app: current if app in AI_TOOLS_SWITCHING_APPS else ""
            for app in AI_TOOLS_APPS
        }
        self.snippet = {app: "" for app in AI_TOOLS_APPS}
        self.providers = {app: set() for app in AI_TOOLS_APPS}
        for app in AI_TOOLS_APPS:
            if self.current[app]:
                self.providers[app].add(self.current[app])
            if app in AI_TOOLS_OFFICIAL_PROVIDERS:
                self.providers[app].add(AI_TOOLS_OFFICIAL_PROVIDERS[app])
        self.extracted = extracted
        self.added: dict = {}
        self.refusals: dict = {}
        self.settings: dict = {}
        self.is_delete_kept = False
        # The keys of a model's ``limit`` the live file loses at an add.
        self.dropped_limit_keys = ("input",)

    def answer(self, session, arguments, app) -> tuple:
        """``(returncode, stdout, stderr)`` for one call, as the account."""
        app = APPS_BY_CC_SWITCH_NAME.get(app, app)
        is_json = "--json" in arguments
        key = tuple(argument for argument in arguments if argument != "--json")
        self.calls.append((session.account, app, key))
        for prefix, words in self.refusals.items():
            if key[: len(prefix)] == prefix:
                return 1, "", words
        if key[:2] == ("settings", "set"):
            self.settings[key[2]] = key[3]
            path = self._store_file(session)
            if path:
                session.files[path] = json.dumps(self.settings)
            return 0, f"Set {key[2]} to {key[3]}", ""
        if key[:2] == ("provider", "list"):
            rows = [
                {
                    "id": identifier,
                    "name": identifier,
                    "category": "custom",
                    "is_current": identifier == self.current[app],
                }
                for identifier in sorted(self.providers[app])
            ]
            if is_json:
                listing = {
                    "app": app,
                    "current": self.current[app] or "",
                    "providers": rows,
                }
                return 0, json.dumps(listing), ""
            return 0, "\n".join(row["id"] for row in rows), ""
        if key[:2] == ("provider", "add"):
            return self._add(session, key, app)
        if key[:1] == ("use",):
            return self._use(session, key[1], app)
        if key[:2] == ("provider", "delete"):
            return self._delete(session, key, app)
        if key[:2] == ("provider", "forget"):
            if "--yes" not in key:
                return 0, CANCELLED, ""
            self.providers[app].discard(key[2])
            if self.current[app] == key[2]:
                self.current[app] = ""
            return 0, f"Forgot provider '{key[2]}'", ""
        if key[:3] == ("config", "common", "show"):
            return 0, self.HEADER.format(app=app) + self.snippet[app], ""
        if key[:3] == ("config", "common", "extract"):
            return 0, self.extracted, ""
        if key[:3] == ("config", "common", "set"):
            self.snippet[app] = session.files[key[4]]
            return 0, "", ""
        return 0, "", ""

    def live(self, session, app, name=None) -> str:
        """Where one tool keeps a file below the account's home."""
        name = name or AI_TOOLS_APP_KEPT_FILES[app][0]
        return session.path(*app_dir(app, os_of(session.home)), *name.split("/"))

    def made(self, app) -> list:
        """The verbs called for one tool, in order."""
        return [
            " ".join(key[:3] if key[:1] == ("config",) else key[:2])
            for _account, made_app, key in self.calls
            if made_app == app
        ]

    def _store_file(self, session) -> str:
        """The store's settings file, where the session names its store."""
        store = getattr(session, "store_path", None)
        if store is None:
            return ""
        separator = "\\" if os_of(session.home) == "windows" else "/"
        return store() + separator + AI_TOOLS_STORE_SETTINGS_NAME

    def _add(self, session, key, app) -> tuple:
        """``provider add``: stored, and an additive tool's file written at once."""
        identifier = key[key.index("--id") + 1]
        given = flag_values(key)
        if app == "opencode" and "--config" not in given:
            return 1, "", "Error: opencode needs --config"
        self.added[app] = key
        if app in AI_TOOLS_SWITCHING_APPS:
            self.providers[app].add(identifier)
            return 0, "added", ""
        live = self.live(session, app)
        try:
            head, body = split_model_line(app, session.files.get(live, ""))
            document = json.loads(body or "{}")
        except ValueError:
            return 1, "", f"Error: JSON parse error: {live}: key must be a string"
        if app == "opencode":
            provider = json.loads(given["--config"])
            for entry in (provider.get("models") or {}).values():
                for dropped in self.dropped_limit_keys:
                    entry.get("limit", {}).pop(dropped, None)
            document.setdefault("provider", {})[identifier] = provider
        else:
            document.setdefault("providers", {})[identifier] = {
                "baseUrl": given.get("--base-url", ""),
                "apiKey": given.get("--api-key", ""),
                "model": given.get("--model", ""),
            }
            if app == "kimi":
                document["default_model"] = f"{identifier}/{given.get('--model', '')}"
            if app == "qoder":
                document["model"] = {"name": f"{identifier}/{given.get('--model', '')}"}
        session.files[live] = head + json.dumps(document, indent=2)
        self.providers[app].add(identifier)
        return 0, "added", ""

    def _use(self, session, identifier, app) -> tuple:
        """``use``: a switching tool's current provider written into its files."""
        if app not in AI_TOOLS_SWITCHING_APPS:
            return 0, f"Switched {app} to '{identifier}'", ""
        if identifier not in self.providers[app]:
            return 1, "", f"Error: provider {identifier} not found"
        self.current[app] = identifier
        if app in DIR_BOUND_APPS:
            folder = app_dir(app, os_of(session.home))
            if not session.has_dir(session.path(*folder)):
                return 0, "Live sync skipped: client not initialized", ""
        given = flag_values(self.added.get(app, ()))
        if identifier != AI_TOOLS_PROVIDER_ID:
            live = self.live(session, app)
            if live in session.files:
                session.files[live] = session.files[live].replace(" ", "")
            return 0, "", ""
        if app == "claude":
            env = {
                "ANTHROPIC_BASE_URL": given["--base-url"],
                "ANTHROPIC_AUTH_TOKEN": given["--api-key"],
            }
            if "--model" in given:
                env["ANTHROPIC_MODEL"] = given["--model"]
            session.files[self.live(session, app)] = json.dumps({"env": env})
        elif app == "codex":
            session.files[self.live(session, app)] = (
                f'model_provider = "custom"\n\n[model_providers.custom]\n'
                f'base_url = "{given["--base-url"]}"\n'
                f'experimental_bearer_token = "{given["--api-key"]}"\n'
            )
        elif app == "gemini":
            session.files[self.live(session, app)] = (
                f"GEMINI_API_KEY={given['--api-key']}\n"
                f"GOOGLE_GEMINI_BASE_URL={given['--base-url']}"
            )
            session.files[self.live(session, app, "settings.json")] = "{}"
        else:
            document = {"url": given["--base-url"], "apiKey": given["--api-key"]}
            if app == "agy":
                document["wireProtocol"] = AGY_WIRE_PROTOCOLS.get(
                    given.get("--api-format", ""), "genai"
                )
            session.files[self.live(session, app)] = json.dumps(document)
        return 0, "", ""

    def _delete(self, session, key, app) -> tuple:
        """``provider delete ID --yes``."""
        identifier = key[2]
        if "--yes" not in key:
            return 0, CANCELLED, ""
        if self.current[app] == identifier:
            return 1, "", "Error: cannot delete the provider in use"
        live = self.live(session, app)
        head, text = split_model_line(app, session.files.get(live, ""))
        holds = f"{identifier}/" in head if head else f'"{identifier}/' in text
        if app in DEFAULT_HOLDING_APPS and holds:
            return 1, "", "Error: select another default model first"
        if self.is_delete_kept:
            return 0, f"Deleted provider '{identifier}'", ""
        self.providers[app].discard(identifier)
        if app not in AI_TOOLS_SWITCHING_APPS and live in session.files:
            try:
                document = json.loads(text)
            except ValueError:
                document = None
            if isinstance(document, dict):
                for field in ("provider", "providers"):
                    if isinstance(document.get(field), dict):
                        document[field].pop(identifier, None)
                session.files[live] = head + json.dumps(document, indent=2)
        return 0, f"Deleted provider '{identifier}'", ""


class FakeSession:
    """One account as the switcher reaches it: a home in memory and the store."""

    def __init__(
        self, cc_switch, *, account="ann", home="/home/ann", files=None, dirs=()
    ):
        self.account = account
        self.home = home
        self.os_name = os_of(home)
        self.cc_switch = cc_switch
        self.files: dict = dict(files or {})
        self.dirs: set = {self.path(name) for name in dirs}
        self.modes: dict = {}
        self.is_own_store = True
        self.store_calls: list = []
        self.file_calls: list = []

    def path(self, *parts):
        return "/".join([self.home, *parts])

    def store_path(self):
        return self.path(
            ".local", "share", "neutrino", "agent", "ai_tools", "cc_switch"
        )

    def store_file(self, name):
        return self.store_path() + "/" + name

    def prepare_store(self):
        self.store_calls.append("prepare")
        self.dirs.add(self.store_path())

    def remove_store(self):
        self.store_calls.append("remove")
        self.dirs.discard(self.store_path())
        for name in [n for n in self.files if n.startswith(self.store_path() + "/")]:
            del self.files[name]

    def payload_path(self):
        return self.path(".local", "share", "neutrino", "agent", "ai_tools", "payload")

    def remove_payload(self):
        self.remove(self.payload_path())

    def failure(self, detail):
        return ToolSwitchError(
            "switch_failed", {"account": self.account, "detail": detail[:300]}
        )

    def cc(self, arguments, app, *, is_checked=True):
        import subprocess

        self.cc_switch.stores.append(self.is_own_store)
        code, out, err = self.cc_switch.answer(self, arguments, app)
        if is_checked and code != 0:
            raise subprocess.CalledProcessError(
                code, ["cc-switch-headless"], output=out, stderr=err
            )
        return out

    def read_text(self, path):
        self.file_calls.append(("read", path))
        return self.files.get(path, "").lstrip("﻿")

    def read_kept(self, path):
        self.file_calls.append(("read", path))
        return self.files.get(path, "")

    def is_file(self, path):
        self.file_calls.append(("is_file", path))
        return path in self.files

    def write_text(self, path, text):
        self.file_calls.append(("write", path))
        self.files[path] = text

    def remove(self, path):
        self.file_calls.append(("remove", path))
        self.files.pop(path, None)

    def has_dir(self, path):
        return has_dir(self.files, self.dirs, path)

    def mode_of(self, path):
        self.file_calls.append(("mode_of", path))
        if path not in self.files:
            return None
        return self.modes.get(path, 0o644)

    def set_mode(self, path, mode):
        self.file_calls.append(("set_mode", path, mode))
        self.modes[path] = mode

    def is_dir(self, path):
        self.file_calls.append(("is_dir", path))
        return self.has_dir(path)

    def make_dir(self, path):
        self.file_calls.append(("make_dir", path))
        self.dirs.add(path)

    def remove_empty_dir(self, path):
        self.file_calls.append(("remove_empty_dir", path))
        if not any(name.startswith(path + "/") for name in self.files):
            self.dirs.discard(path)
