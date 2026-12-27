---
name: core-code-author
description: The neutrino engineering standard. Read before writing or changing
  any code in this repository, Python or TypeScript. Covers where a file goes,
  naming, file and class layout, comments and docstrings, the exception table
  each package keeps, config as the source of truth, the render and apply
  split, the agent channel, the panel's API and UI rules, tests, commits and
  releases. Use when writing a class, reviewing a diff, naming anything,
  choosing an exception kind, or planning a change before implementing it.
---

# neutrino engineering standard

This is the canonical engineering standard for the `neutrino` repository. It is
the single source of truth. Every human and every AI coding agent working in
this repo (Claude Code, Codex, Cursor, or otherwise) follows it.

Read this file first, then open the pillar relevant to your change.

## Why this exists

`neutrino` is a personal developer infrastructure hub, worked on by its owner
and by several AI agents. The code spans a few distinct worlds — xray config
generation, nftables/routing, a FastAPI backend, a React frontend, systemd
deployment, and a device agent that lands on a machine nobody has prepared — and it has to stay calm, consistent, and reviewer-legible no
matter which part or which agent touched it. This document makes the
conventions explicit so nobody drifts.

## The five pillars, and a shelf of reference

1. **Coding style** — the mechanical surface rules. Where files go, how things
   are named, how a file is laid out and formatted.
   - [coding_style/layout.md](coding_style/layout.md) — directory layout, the
     underscore rule, the library-vs-`neutrino_hub/cli/` split, `config/` as data,
     `constants.py`, and why `neutrino_hub/cli/` has no `__init__.py`.
   - [coding_style/naming.md](coding_style/naming.md) — identifiers: module
     legibility, `is_`/`has_` bools, constant prefixes, banned terms.
   - [coding_style/python.md](coding_style/python.md) — file
     internal order, method order, black, Google docstrings, no helper lambdas,
     no shouting caps.
   - [coding_style/exception.md](coding_style/exception.md) — Python's
     own exceptions first, one exceptions table per package in one module,
     never a kind declared elsewhere, `Raises:` on every public docstring.
   - [coding_style/comment.md](coding_style/comment.md) — comments,
     UI copy and error messages. A comment names the thing and stops, except
     a fact the code depends on, such as an order, a lock or a precondition. No
     narrated reasoning.
   - [coding_style/typescript.md](coding_style/typescript.md) — the
     React + TypeScript frontend: prettier/eslint, under_score files, no `any`,
     component order.
   - [coding_style/kotlin.md](coding_style/kotlin.md) and
     [coding_style/swift.md](coding_style/swift.md): the Android
     and iOS apps: formatters, PascalCase files, errors, no force unwrap.
   - [coding_style/go.md](coding_style/go.md): the transport
     module shared by the three sides: gofmt and vet, lowercase package
     directories, one `errors.go` per package, no panic, every goroutine
     owned by a context.

2. **Documentation style** — how the three kinds of document in this repo are
   written, in English and in Chinese. Grounded in a full-text study of the
   Xray-core documentation (106 Chinese pages, 107 English), so the rules come
   with measured frequencies, quoted passages and reusable sentence templates
   rather than opinions.
   - [doc-author/SKILL.md](../doc-author/SKILL.md) — which kind is which and where
     the boundary runs; the rules all three obey (open with a definition, never
     summarise, the filler word list that measures zero, say what is not true);
     the three warning levels and their ratio; what differs between writing
     Chinese and English.
   - [doc-author/technical_guide_style.md](../doc-author/technical_guide_style.md) —
     reference pages: page shape, the six-step field entry, types written as
     literal unions, defaults that say what they do, answering "what if I leave
     it out", counter-examples on the boundary, skeleton code, and the template
     table.
   - [doc-author/usage_guide_style.md](../doc-author/usage_guide_style.md) — guides:
     the three reader levels and stating which one you are, why sentence length
     does not change but person does, one command per block for beginners,
     runnable configurations, translating config into a sentence, handing off
     instead of half-teaching.
   - [doc-author/development_guide_style.md](../doc-author/development_guide_style.md)
     — guides for people changing the code: commands marked REQUIRED, inline
     directory maps, stating a rule once and pointing at it thereafter, where
     first person is allowed, and how much personality is too much.

3. **Design philosophy** — how to decompose and name for mature software
   engineering. Judgment, not surface.
   - [design/general/class_design.md](design/general/class_design.md) —
     cohesion, one concept per class, explicit `__init__` kwargs over config
     objects.
   - [design/general/class_hierarchy.md](design/general/class_hierarchy.md)
     — tree-like semantic class names and the per-package `<Domain><Thing><Role>`
     families.
   - [design/general/architecture.md](design/general/architecture.md) —
     the two-tier library-vs-`neutrino_hub/cli/` principle, `config/` as the single
     source of truth, and the render-vs-apply separation.
   - [design/general/repository_tree.md](design/general/repository_tree.md) — what each
     top-level directory of the source tree is for, and why it is shaped that
     way.
   - [design/general/files.md](design/general/files.md) — where an installed hub puts things:
     five roots, and the one question each of them answers.
   - [design/general/development.md](design/general/development.md): running the hub from
     a checkout, what `--dev` does against a root of its own, and why a
     checkout installs nothing.
   - [design/protocol.md](design/protocol.md) — everything the hub speaks:
     the three ports, how a path is grouped and named, refusals as
     `{code, params}`, every route, the channel's frames, sections and
     kinds, and versioning by protocol number.
   - [design/transport.md](design/transport.md) — the agent port and the Go
     program that holds it, each design with its reason: the doors, the
     member path's header, magic, knock and handshake, an App share's guest
     path, the links, the stream layer, the ways in, what an unadmitted peer
     can cost the hub, admission and the binding, the local channel to the
     Python beside each transport, what an admitted client reaches.
   - [design/hub_components/ai.md](design/hub_components/ai.md) — the AI gateway's behavior:
     how a request routes, the gateway-owned model namespace, what each AI
     panel surface owns, and how usage is metered.
   - [design/hub_components/network.md](design/hub_components/network.md) — the three engines the hub drives
     instead of a network manager, which modes own a machine's network and
     which touch nothing at all, and what was measured on each distribution.
   - [design/ui/visual.md](design/ui/visual.md) — what the accent, the glow and the
     colours are each allowed to mean in the panel, the three button tiers,
     frames and live sections.
   - [design/ui/ui_behavior.md](design/ui/ui_behavior.md) — how each kind of panel
     component behaves: page and panel composition, apply bars and dirty
     frames, when an effect happens, and the ask-before-inventing rule.
   - [design/client.md](design/client.md) — the three clients as one design:
     the one state document, the layout, the button rule, refresh, and every
     page's state machines.
   - [design/general/privilege.md](design/general/privilege.md) — why the panel runs as root, what the
     systemd unit narrows and what it deliberately does not, and the rule that
     stepping down to a service account uses `runuser` rather than `sudo`.

4. **Agent work rules** — how work enters the repository, as opposed to what
   the code looks like.
   - [agent_work_rule/commit.md](agent_work_rule/commit.md) — one author, who
     is answerable for the change; one line `Section: text` of at most twenty
     words with no clause where a phrase will do; no agent co-author trailers.
   - [agent_work_rule/release.md](agent_work_rule/release.md) — one tag builds
     all three packages; hub, agent and client share a version and are
     compatible by protocol number; changelog lines are `feature:` / `change:` /
     `fix:` / `docs:` and nothing else; which file each platform installs.

5. **Hygiene** — the anti-patterns to remove on sight.
   - [kill_on_sight.md](kill_on_sight.md) — self-check this before you finish.

6. **Misc** — reference material that is not a rule.
   - [misc/config.md](misc/config.md) — how `config/` works: which files are
     secrets, how the example files map to the real ones, and the first-run
     and backup flow.
   - [misc/operations.md](misc/operations.md) — verifying an install and
     running the appliance day to day.

## How this standard reaches every agent

The detail lives here, in `skills/core-code-author/`, exactly once; this
file is the skill's `SKILL.md`, the index an agent loads first.

- `AGENTS.md` (repo root) is the index every agent reads: what this repo is,
  the commands, the tree, and a table pointing at the document that settles
  each question. It states no rule it does not link to.
- `CLAUDE.md` is one line, `@AGENTS.md`, so Claude Code reads the same index
  rather than a second copy that can drift.

If you change a rule, change it here. `AGENTS.md` only points.

## How to use it

- Writing or moving code: read the relevant pillar first, then match the
  bad → good example at the top of each detail doc.
- Before you finish: run through [kill_on_sight.md](kill_on_sight.md).
- `black --check` must pass on every Python change; `prettier --check` and
  `eslint` must pass on every frontend change.
