# Kill on sight

The hygiene checklist. Run through it before you finish any change; remove these
the moment you see them.

- **Helper lambdas.** A lambda used merely as a helper — flatten it into a named
  function or a class method. See
  [coding_style/python.md](coding_style/python.md).
- **Speckled classes.** One cohesive concept shattered into a config class plus
  a data class plus a renderer plus an applier. Merge into one cohesive class
  with clear `__init__` kwargs (rendering and applying are genuinely separate
  concepts, though — do not fuse those). See
  [design/general/class_design.md](design/general/class_design.md).
- **Opaque names.** Non-semantic class or module names (`Manager`, `Handler`,
  `loader.py`, `config_thing.py`) that a reviewer cannot decode from the name
  alone. See
  [design/general/class_hierarchy.md](design/general/class_hierarchy.md)
  and [coding_style/naming.md](coding_style/naming.md).
- **Grab-bag directories.** `utils2/`, `misc/`, `helpers/`, `common/` as source
  directories, or `helpers.py` / `misc.py` dumping grounds inside a package. See
  [coding_style/layout.md](coding_style/layout.md).
- **Execution in a library.** `main()`, `argparse`, `if __name__ == "__main__"`,
  or a wiring-config class inside a library package. It belongs in `neutrino_hub/cli/`.
  See [design/general/architecture.md](design/general/architecture.md).
- **System effects in a renderer.** `systemctl`, `nft`, `ip`, or any subprocess
  with an effect inside a `*_renderer.py` or any `render()` method. Rendering is
  pure; effects live in the apply/routes/services layer. See
  [design/general/architecture.md](design/general/architecture.md).
- **Hand-editing `/etc`.** Writing a generated file (`/var/lib/neutrino/hub/generated/`,
  a dnsmasq configuration, an nft ruleset) from anywhere other than a renderer +
  apply. The only source of truth is `config/`; everything downstream is
  regenerated, never hand-patched.
- **Secrets in git.** A real node password, admin hash, session secret, or
  device SSH key committed instead of living in a `.gitignore`d config file with
  a committed `.example.json`. See [config.md](misc/config.md).
- **Scattered constants.** The same value defined in more than one module
  instead of one `constants.py`, or a user-tunable value hardcoded in a library
  instead of read from `config/`.
- **Bools without `is_` / `has_`.** A boolean named like a noun or a getter, in
  Python or in a `config/` JSON key or a TypeScript field.
- **Shouting caps.** Uppercase words for emphasis in comments, docstrings, or
  prose.
- **A comment that makes code act like a person, or hangs a tail on a fact.**
  `the gateway answers`, `the box knows`, a `, which ...` tail, more than one
  `, so`, or more than three comma pieces in a sentence. See "Sentence shapes"
  in [coding_style/comment.md](coding_style/comment.md).
- **`any` in TypeScript.** Reach for `unknown` and narrow, or write the real
  type. See [coding_style/typescript.md](coding_style/typescript.md).
- **A secret on a command line.** A token, a password or a link with a token
  passed as an argument. It goes on standard input or into a file of its
  own. See [design/security/review.md](design/security/review.md), "The
  checklist".
- **Root writing where an account writes.** A write, `chmod`, `chown` or
  move by path in a folder a service account or an account can write. See
  [design/security/review.md](design/security/review.md), "The checklist".
- **A value in an option string.** A request's or a peer's value joined into
  `-o`, a shell string or a line of a generated file. See
  [design/security/review.md](design/security/review.md), "The checklist".
- **A listener nobody listed.** A port on every address, or one no design
  page names. See [design/security/review.md](design/security/review.md),
  "The checklist".
- **A route or a WebSocket with no session and no origin check.** See
  [design/security/review.md](design/security/review.md), "The checklist".
- **A length from the wire used before its limit.** See
  [design/security/review.md](design/security/review.md), "The checklist".
- **A fetched file run with no digest.** See
  [design/security/review.md](design/security/review.md), "The checklist".
- **A new public host.** A URL or host literal with no entry in
  `packaging/ci/scan_hosts_allowed.json` under its row of
  [design/security/privacy.md](design/security/privacy.md).
- **A scanner silenced for a file or the tree.** A `nosec` with no rule, or
  a skip added to `.bandit`. A line looked at carries the tool's marker with
  its rule and a reason. See
  [design/security/review.md](design/security/review.md), "The tools".
- **black / prettier / eslint not run.** `black --check` must pass on Python;
  `prettier --check` and `eslint` must pass on the frontend.
- **Unasked survival machinery.** Persistence, reconciliation, or migration
  added on nobody's request so state outlives a restart, reinstall, or
  upgrade of an unreleased version. Before release, a clean reconfigure or a
  reinstall is the recovery path; released versions get migration design when
  the user asks for it. Never mixed into a commit that was asked to do
  something else.

- A comment, hint, or error message that narrates reasoning instead of
  stating the fact — see coding_style/comment.md.
