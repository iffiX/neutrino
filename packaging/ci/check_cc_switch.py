"""Run the client's command shapes for every app against a built
cc-switch-headless, in a throwaway home.

    python3 packaging/ci/check_cc_switch.py <archive> [--run-dir DIR]

Runs on: the system the archive is for. Every command runs with ``HOME``,
``USERPROFILE``, the XDG directories and ``CC_SWITCH_TEST_HOME`` set to a
temporary home and ``CC_SWITCH_CONFIG_DIR`` to a store inside it, so no file
of the machine's own home is read or written; the workflow runs it on a
throwaway runner.

For each of the 19 apps, with the person's own Claude Code, Codex, Gemini and
OpenCode files there first: the provider list, the MCP import and the common
snippet where the client takes them, then the hub added and made current.
Each app's files must then name the hub. The switch back makes the previous
provider current, writes the person's files back, and deletes the hub's
provider, or forgets it where the delete is refused. The person's files must
then be as they were, and nothing may be under ``~/.cc-switch``. In a second
home every app with a link import takes the hub through ``import-link``, and
each file that changed must be the same in both homes, the providers' ids
aside. The run directory keeps every command with its output in
``log.txt``.

Not pure: runs the binary and writes the run directory.
"""

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import zipfile
from pathlib import Path

# The hub as the client names it: its id, its name, the gateway's address on
# the agent's forward, and a key that is no secret.
CHECK_ID = "neutrino"
CHECK_NAME = "Neutrino Hub"
CHECK_GATEWAY = "http://127.0.0.1:8317"
CHECK_KEY = "sk-neutrino-check-key"
# Each app's endpoint suffix and model; the rest take /v1 and CHECK_MODEL.
CHECK_MODEL = "gpt-5.1"
CHECK_APPS = {
    "claude": ("", "claude-sonnet-4-5"),
    "claude-desktop": ("", "claude-sonnet-4-5"),
    "codex": ("/v1", "gpt-5.1-codex"),
    "gemini": ("", "gemini-2.5-pro"),
    "agy": ("", "gemini-2.5-pro"),
    "grokbuild": ("/v1", "grok-code-fast-1"),
    "kimi": ("/v1", "kimi-k2"),
}
# Claude Code's other two role slots.
CHECK_CLAUDE_ROLES = ("--opus-model=claude-opus-4-1", "--haiku-model=claude-haiku-4-5")
# The apps whose MCP servers and common snippet the client takes in first.
CHECK_ADOPTED = ("claude", "codex", "gemini")
# The apps left out of the comparison: the window imports no link for
# CodeBuddy and Qoder, and the client gives OpenCode's provider whole as
# --config.
CHECK_NO_LINK = ("codebuddy", "qoder", "opencode")
# Ids the link import makes up, and their upper-case form in DeepSeek
# Harness's key variable, written as CHECK_ID before the comparison.
CHECK_LINK_IDS = re.compile(
    r"neutrino-?hub(?:-[0-9a-f]{32}|-[0-9]{13}|-[0-9]+)?|neutrinohub-[0-9]{13}"
)
CHECK_LINK_VARIABLES = re.compile(r"NEUTRINO_HUB_[0-9A-F]{32}")
# The store, and the files no comparison reads: databases, logs and locks.
CHECK_STORE = "store"
CHECK_SKIPPED = re.compile(r"(\.db(-\w+)?|\.lock|\.log)$")

# The person's own files, by path under the home.
CHECK_SEEDS = {
    ".claude/settings.json": json.dumps(
        {
            "env": {
                "ANTHROPIC_BASE_URL": "https://old.example.com",
                "ANTHROPIC_AUTH_TOKEN": "sk-old-dummy",
            },
            "permissions": {"allow": ["Bash(ls:*)"]},
            "includeCoAuthoredBy": False,
        },
        indent=2,
    )
    + "\n",
    ".claude.json": json.dumps(
        {
            "mcpServers": {
                "fetch": {
                    "type": "stdio",
                    "command": "uvx",
                    "args": ["mcp-server-fetch"],
                }
            }
        }
    )
    + "\n",
    ".codex/config.toml": 'model_provider = "old"\nmodel = "gpt-old"\n'
    'model_reasoning_effort = "high"\n\n[model_providers.old]\nname = "old"\n'
    'base_url = "https://old.example.com/v1"\nwire_api = "responses"\n\n'
    '[mcp_servers.fetch]\ncommand = "uvx"\nargs = ["mcp-server-fetch"]\n',
    ".codex/auth.json": '{"OPENAI_API_KEY": "sk-old-dummy"}\n',
    ".gemini/.env": "GEMINI_API_KEY=old-dummy\n"
    "GOOGLE_GEMINI_BASE_URL=https://old.example.com\n",
    ".gemini/settings.json": '{"mcpServers": {"fetch": {"command": "uvx", '
    '"args": ["mcp-server-fetch"]}}}\n',
    ".config/opencode/opencode.json": json.dumps(
        {
            "$schema": "https://opencode.ai/config.json",
            "provider": {
                "old": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "Old",
                    "options": {
                        "baseURL": "https://old.example.com/v1",
                        "apiKey": "sk-old-dummy",
                    },
                    "models": {"m1": {"name": "m1"}},
                }
            },
        },
        indent=2,
    )
    + "\n",
}


def main() -> int:
    """Run the check.

    Returns:
        The process exit status: 0 when every app passed.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archive", help="a cc-switch-headless archive")
    parser.add_argument("--run-dir", default="", help="keep the run here")
    arguments = parser.parse_args()
    run_dir = Path(
        arguments.run_dir or tempfile.mkdtemp(prefix="cc_switch_check_")
    ).absolute()
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    binary = unpack(Path(arguments.archive), run_dir)
    check = Check(binary, run_dir)
    failures = check.run()
    print(f"log: {run_dir / 'log.txt'}")
    for failure in failures:
        print(f"FAIL {failure}")
    print(f"{len(failures)} failures over {len(check.apps)} apps")
    return 1 if failures else 0


def unpack(archive: Path, run_dir: Path) -> Path:
    """The binary at the archive's top, unpacked into the run directory.

    Args:
        archive: A ``.tar.gz`` or ``.zip`` of cc-switch-headless.
        run_dir: The run directory.

    Returns:
        The binary.

    Raises:
        SystemExit: When the archive holds no binary at its top.
    """
    target = run_dir / "bin"
    target.mkdir()
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as opened:
            opened.extract("cc-switch-headless.exe", target)
        return target / "cc-switch-headless.exe"
    with tarfile.open(archive) as opened:
        opened.extract("cc-switch-headless", target, filter="data")
    binary = target / "cc-switch-headless"
    binary.chmod(0o755)
    return binary


class Check:
    """One run of the check over every app, in two throwaway homes."""

    def __init__(self, binary: Path, run_dir: Path):
        """Keep the binary and the run directory.

        Args:
            binary: The unpacked cc-switch-headless.
            run_dir: Where the homes and the log go.
        """
        self.binary = binary
        self.run_dir = run_dir
        self.log = (run_dir / "log.txt").open("w", encoding="utf-8")
        self.apps: list = []
        self.failures: list = []

    def run(self) -> list:
        """Run every app's switch and switch back, then the comparison.

        Returns:
            One sentence per failure.
        """
        home = self.run_dir / "home"
        self.seed(home)
        self.apps = [app["id"] for app in self.ccs(home, "apps")["apps"]]
        if len(self.apps) != 19:
            self.failures.append(f"apps names {len(self.apps)} apps, not 19")
        self.ccs(home, "settings", "set", "language", "en")
        self.ccs(home, "settings", "set", "qoder-edition", "global")
        written = {}
        for app in self.apps:
            written[app] = self.switch_and_back(home, app)
        if (home / ".cc-switch").exists():
            self.failures.append("a file was written under ~/.cc-switch")
        self.compare_links(written)
        self.log.close()
        return self.failures

    def seed(self, home: Path) -> None:
        """Write the person's own files into a home."""
        for relative, text in CHECK_SEEDS.items():
            path = home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
        (home / CHECK_STORE).mkdir(mode=0o700, parents=True, exist_ok=True)

    def switch_and_back(self, home: Path, app: str) -> dict:
        """Point one app at the hub, check it, and switch it back.

        Args:
            home: The throwaway home.
            app: The app id.

        Returns:
            The files the switch changed, by path under the home.
        """
        self.note(f"################ {app}")
        before = snapshot(home)
        listed = self.ccs(home, "--app", app, "provider", "list")
        previous = str(listed.get("current", "") or "")
        common = []
        if app in CHECK_ADOPTED:
            self.ccs(home, "--app", app, "mcp", "import")
            if self.ccs(home, "--app", app, "config", "common", "show").get("snippet"):
                common = ["--common-config"]
        self.ccs(home, "--app", app, "provider", "add", *add_flags(app), *common)
        self.ccs(home, "--app", app, "use", CHECK_ID)
        after = snapshot(home)
        changed = {
            path: text for path, text in after.items() if before.get(path) != text
        }
        host = urllib.parse.urlsplit(CHECK_GATEWAY).netloc
        if not any(host in text for text in changed.values()):
            self.failures.append(f"{app}: no file names the hub after use")

        if previous and previous != CHECK_ID:
            self.ccs(home, "--app", app, "use", previous, is_checked=False)
        restore(home, before)
        deleted = self.ccs(
            home,
            "--app",
            app,
            "provider",
            "delete",
            CHECK_ID,
            "--yes",
            is_checked=False,
        )
        if "error" in deleted:
            self.ccs(home, "--app", app, "provider", "forget", CHECK_ID, "--yes")
        restore(home, before)
        if snapshot(home) != before:
            self.failures.append(
                f"{app}: the person's files differ after the switch back"
            )
        rows = self.ccs(home, "--app", app, "provider", "list").get("providers", [])
        if any(row.get("id") == CHECK_ID for row in rows):
            self.failures.append(f"{app}: the hub's provider is still listed")
        return changed

    def compare_links(self, written: dict) -> None:
        """Take the hub through the window's link import in a second home, and
        compare each changed file with the first home's.

        Args:
            written: The files each app's switch changed in the first home.
        """
        home = self.run_dir / "home_link"
        self.seed(home)
        self.ccs(home, "settings", "set", "language", "en")
        self.ccs(home, "settings", "set", "qoder-edition", "global")
        for app in self.apps:
            if app in CHECK_NO_LINK:
                continue
            self.note(f"################ {app} (link)")
            before = snapshot(home)
            if app in CHECK_ADOPTED:
                self.ccs(home, "--app", app, "mcp", "import")
            suffix, model = CHECK_APPS.get(app, ("/v1", CHECK_MODEL))
            query = {
                "resource": "provider",
                "app": app,
                "name": CHECK_NAME,
                "endpoint": CHECK_GATEWAY + suffix,
                "apiKey": CHECK_KEY,
                "model": model,
                "enabled": "true",
            }
            if app == "claude":
                query.update(opusModel="claude-opus-4-1", haikuModel="claude-haiku-4-5")
            link = "ccswitch://v1/import?" + urllib.parse.urlencode(
                query, quote_via=urllib.parse.quote
            )
            imported = self.ccs(home, "--app", app, "provider", "import-link", link)
            self.ccs(home, "--app", app, "use", str(imported.get("id", "")))
            after = snapshot(home)
            linked = {
                path: without_ids(text)
                for path, text in after.items()
                if before.get(path) != text and path != ".claude.json"
            }
            added = {
                path: without_ids(text)
                for path, text in written[app].items()
                if path != ".claude.json"
            }
            for path in sorted(set(linked) | set(added)):
                if linked.get(path) != added.get(path):
                    self.failures.append(f"{app}: {path} differs from the link import")
                    self.log.writelines(
                        difflib.unified_diff(
                            (added.get(path) or "(not written)\n").splitlines(True),
                            (linked.get(path) or "(not written)\n").splitlines(True),
                            f"add:{path}",
                            f"link:{path}",
                        )
                    )

    def ccs(self, home: Path, *words: str, is_checked: bool = True) -> dict:
        """Run one command with ``--json`` in a home, and log it.

        Args:
            home: The throwaway home.
            *words: The command line after the binary.
            is_checked: Whether a failure counts against the run.

        Returns:
            The JSON document the command printed; ``{"error": ...}`` for a
            failure.
        """
        command = [str(self.binary), "--json", *words]
        result = subprocess.run(
            command,
            env=environment(home),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.note(f"$ cc-switch-headless --json {' '.join(words)}")
        self.note(f"{result.stdout.strip()}{result.stderr.strip()}")
        self.note(f"[exit {result.returncode}]")
        try:
            document = json.loads(result.stdout or "{}")
        except json.JSONDecodeError:
            document = {"error": {"code": "not_json", "message": result.stdout[:200]}}
            self.failures.append(f"{' '.join(words)}: printed no JSON")
        if result.returncode != 0 and is_checked:
            self.failures.append(f"{' '.join(words)}: exit {result.returncode}")
        return document

    def note(self, line: str) -> None:
        """Write one line to the log."""
        self.log.write(line + "\n")


def add_flags(app: str) -> list:
    """The client's ``provider add`` flags for one app.

    Args:
        app: The app id.

    Returns:
        The flags.
    """
    suffix, model = CHECK_APPS.get(app, ("/v1", CHECK_MODEL))
    url = CHECK_GATEWAY + suffix
    flags = ["--id", CHECK_ID, "--name", CHECK_NAME]
    if app == "opencode":
        provider = {
            "npm": "@ai-sdk/openai-compatible",
            "name": CHECK_NAME,
            "options": {"baseURL": url, "apiKey": CHECK_KEY},
            "models": {model: {"name": model}},
        }
        return flags + ["--config", json.dumps(provider)]
    flags += [f"--base-url={url}", f"--api-key={CHECK_KEY}", f"--model={model}"]
    if app == "claude":
        flags += list(CHECK_CLAUDE_ROLES)
    return flags


def without_ids(text: str) -> str:
    """A file's text with the ids the link import made up written as CHECK_ID.

    Args:
        text: The file's text.

    Returns:
        The text with each made-up id replaced.
    """
    text = CHECK_LINK_IDS.sub(CHECK_ID, text)
    return CHECK_LINK_VARIABLES.sub(CHECK_ID.upper(), text)


def environment(home: Path) -> dict:
    """The environment of every command: the home and the store, nothing else
    of the machine's.

    Args:
        home: The throwaway home.

    Returns:
        The variables.
    """
    names = ("PATH", "SystemRoot", "SYSTEMROOT", "TEMP", "TMP", "LANG")
    kept = {name: os.environ[name] for name in names if name in os.environ}
    return {
        **kept,
        "HOME": str(home),
        "USERPROFILE": str(home),
        "APPDATA": str(home / "AppData" / "Roaming"),
        "LOCALAPPDATA": str(home / "AppData" / "Local"),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "XDG_STATE_HOME": str(home / ".local" / "state"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "CC_SWITCH_TEST_HOME": str(home),
        "CC_SWITCH_CONFIG_DIR": str(home / CHECK_STORE),
        "NO_COLOR": "1",
    }


def snapshot(home: Path) -> dict:
    """Every text file under a home but the store's, by path under the home.

    Args:
        home: The throwaway home.

    Returns:
        ``{path: text}``, a binary file's text being ``(binary)``.
    """
    files = {}
    for path in sorted(home.rglob("*")):
        relative = path.relative_to(home).as_posix()
        if not path.is_file() or relative.startswith(CHECK_STORE + "/"):
            continue
        if CHECK_SKIPPED.search(relative) or "/backups/" in f"/{relative}":
            continue
        data = path.read_bytes()
        try:
            files[relative] = data.decode("utf-8")
        except UnicodeDecodeError:
            files[relative] = "(binary)"
    return files


def restore(home: Path, files: dict) -> None:
    """Write a snapshot's files back and take away every file it lacks.

    Args:
        home: The throwaway home.
        files: What :func:`snapshot` returned before.
    """
    for relative in set(snapshot(home)) - set(files):
        (home / relative).unlink()
    for relative, text in files.items():
        if text == "(binary)":
            continue
        path = home / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))


if __name__ == "__main__":
    sys.exit(main())
