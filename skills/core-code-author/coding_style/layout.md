# Layout

Where files and directories go. These are hard rules, not preferences.

## Example: library must not carry execution

```text
# BAD — main()/argparse buried in a library module, config class, hyphen dir
modules/xray/
├── render-config.py          # hyphen dir/file; script logic inside a library pkg
│     def main():
│         p = argparse.ArgumentParser(); ...        # execution verbosity in library
│     class RenderConfig:                           # config class for wiring
│         listen_port = 12345
│     if __name__ == "__main__": main()

# GOOD — library is pure functions/classes; execution lives in scripts/
modules/xray/config_renderer.py
      class XrayConfigRenderer:                       # explicit kwargs, no main()
          def __init__(self, *, nodes, routing): ...
neutrino_hub/cli/apply.py
      # --- config ---
      GENERATED_DIR = "/var/lib/neutrino/hub/generated"   # plain module constant
      def main() -> None:                             # the only place main() lives
          args = argparse.ArgumentParser()...
```

## Rules

- Python and TypeScript source directories and files use `under_score`:
  never hyphens, never camelCase, never PascalCase. No exceptions.
- Kotlin and Swift files follow their language: a file is named after the one
  type it holds, in PascalCase (`ChannelSocketClient.kt`,
  `ChannelSocketClient.swift`). Their directories still use `under_score`,
  apart from the target directories Xcode names after each target.
  Details: [kotlin.md](kotlin.md), [swift.md](swift.md).
- Go files are `under_score` and Go package directories are lowercase with
  no underscore, as Go asks: `transport/knock/`, `agent/sshserver/`. A
  binary's directory under `cmd/` is the binary's name,
  `cmd/neutrino_transport/`. Details: [go.md](go.md).
- A directory name states a role, not a grab-bag: `modules/xray/`,
  `modules/router/`, `neutrino_hub/system/`. Do not create `utils2/`, `misc/`, `helpers/`, `common/`,
  `stuff/`, `new/`, or `tmp/` as source directories, and never name a directory
  after a person.
- One cohesive concept is one module named after it; a reader guesses the
  contents from the filename. No `utils.py` / `helpers.py` / `misc.py` dumping
  grounds inside a package. `neutrino_hub/utils/` is the one shared-primitive package, and
  even there each module owns one concept (`json_file.py`, `subprocess_run.py`),
  never a `helpers.py`. `neutrino_agent/modules/shared/` is the agent's one
  package of what every module runner shares, each file one concept, never a
  `helpers.py`.
- Code is never shared across the hub, the agent and the client. Each package
  has its own copy of a binding or a decoder (`win32.py`, `windows_net.py`)
  and changes it alone. `transport/` is no exception to this: it is a
  program of its own that every package carries as a binary, and each
  package reaches it over the local channel, never by importing it. What two packages pin equal is data alone, a schema or a
  recorded answer, never a code file. A change on one side then fails the
  other side's tests only when the data changed.

## The two-tier split (no exceptions)

Library packages are purely functional. All execution verbosity lives in
`neutrino_hub/cli/`.

- Library packages (`neutrino_hub/modules/<name>/`, `neutrino_hub/system/`, `neutrino_hub/web/`, `neutrino_hub/utils/`)
  contain no `main()`, no `argparse`, no `if __name__ == "__main__"`, and no
  wiring-config classes. Every tunable is an explicit constructor keyword or a
  value read from `config/`.
- `neutrino_hub/cli/` holds one file per tool, whose tunables are plain
  variables in commented config sections. `entry.py` dispatches, and each of
  the others is one `nhub` subcommand — the set lives in its `COMMANDS`
  table and is documented in
  [docs/reference/nhub.md](../../../docs/reference/nhub.md).
- A new tool is a new `neutrino_hub/cli/<name>.py` and a new `nhub` subcommand,
  never a flag bolted onto an unrelated one.

The rationale (why the render libraries never touch the system, why applying is
its own layer) lives in
[../design/general/architecture.md](../design/general/architecture.md).

## `config/` is data, not code

Every module's runtime configuration lives under `config/<module>/` as JSON, the
single source of truth (see
[../design/general/architecture.md](../design/general/architecture.md)).
Real files carrying secrets (node passwords, admin hash, device SSH keys) are
`.gitignore`d; a committed `<name>.example.json` documents every field. Library
code reads `config/` through `utils/json_file.py`; it never hardcodes what
belongs in `config/`.

## Constants have one home per package

Non-configurable constants (fwmark values, table names, socket paths, prefixes)
live in one `constants.py` per package. Never scatter them across modules, never
redefine the same value in two files. Values a user changes at runtime belong in
`config/`, not `constants.py`.

```text
# BAD — magic numbers / per-module constants scattered
# nft_renderer.py
FWMARK_PROXY = 0x1
# routes.py
FWMARK_PROXY = 0x1          # redefined, drifts

# GOOD — modules/router/constants.py owns them, others import
from modules.router.constants import ROUTER_FWMARK_PROXY
```

## Packages and `__init__.py`

- Library packages have `__init__.py` (`modules/` and every
  `neutrino_hub/modules/<name>/`, `neutrino_hub/system/`, `neutrino_hub/web/`, `neutrino_hub/utils/`).
- `neutrino_hub/cli/` has one too. `pip install -e "hub[dev]"` is what puts
  `nhub` on the path and the package on `sys.path`, so every subcommand
  resolves `from neutrino_hub.modules.xray.config_renderer import
  XrayConfigRenderer` from a checkout and from a package alike.
