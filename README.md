# workLab

Git-backed external memory for the Hermes agent(s) in a **work** environment:
markdown documentation, the Hermes skills agents share, the tools those docs
reference, and generated records — kept in sync through git.
This repo is **self-contained**: it holds work knowledge only and references no
other environment or repo. Keep it that way: this repo may end up on managed
machines; keep it free of non-work details.

Useful website: https://markdownviewer.org/

## Layout

- `README.md` — this file (index)
- `docs/` — markdown documentation (architecture, inventories, runbooks, handoffs, audits) — start with [docs/architecture.md](docs/architecture.md), then [docs/README.md](docs/README.md)
- `files/` — scripts, tools, and their config (one subfolder per tool)
- `hermes-skills/` — skills shared by all Hermes agents here; its README has the
  self-setup steps to give a new agent and the git sync rules
- `token-usage/` — generated per-agent token-use records (exporter ships, data does not)
- `hooks/` — git hooks wired by the guard (`core.hooksPath=hooks`)

## The idea in one paragraph

A Hermes agent's memory dies with its session, and its skills die with its
`~/.hermes` home. This repo fixes that: skills live *in git* (via Hermes
`skills.external_dirs` + `skills.create_dir`), operational knowledge lives in
`docs/`, and the working scripts live in `files/`. Any agent on any machine
clones this repo, reads and edits the same skill tree, and the guard in
`files/hermes-skills-git/` makes edits commit + push automatically and blocks
commits containing secret-shaped text. A fresh agent becomes productive by
reading the repo, not by being re-taught.

## Getting started (human)

This clone's remote is the **staging** repo `dkiiv/workLab`. Plan: clone it on the
work machine, push it to the work private repo, then:
1. Point `origin` there (`git remote set-url origin <work-remote>`) and update
   `REMOTE_DEFAULT` in `files/hermes-skills-git/work_skills_guard.py`.
2. Set `ID_NAME`/`ID_EMAIL` to the work commit identity if different — never a
   personal email.
3. Delete/lock the staging repo once the work copy is live, so only one canonical
   remote exists.
4. Follow the bring-up order in [docs/architecture.md](docs/architecture.md) §6.

## Docs

- [docs/architecture.md](docs/architecture.md) — **how the whole system fits together**: components, where each kind of knowledge goes, agent roles, flows (skill sync, handoffs, audits, drift checks), invariants, bring-up order
- [docs/README.md](docs/README.md) — how to write docs here (naming, index rule, verified stamps, one authority per concern, secrets policy) + the table of doc shapes
- [docs/work-environment-inventory.md](docs/work-environment-inventory.md) — TEMPLATE: hosts, reachability planes, ingress map, access paths, schedules; fill it in as the first real doc
- [docs/runbook-template.md](docs/runbook-template.md) — TEMPLATE: incident/runbook doc shape (what broke → recovery order → fix → hardening → remaining single points of failure)
- [docs/tool-doc-template.md](docs/tool-doc-template.md) — TEMPLATE: deployment record for one tool/service (what runs where, verified, measured, ops, rollback)
- [docs/handoff-template.md](docs/handoff-template.md) — TEMPLATE: hand a piece of work to another agent (gates, hard rules, state file, phases, deliverables)
- [docs/audit-template.md](docs/audit-template.md) — TEMPLATE: independent read-only audit of a component vs the live estate (findings F1…Fn, priority, boundary)
- [docs/access-as-code.md](docs/access-as-code.md) — **OUTLINE, not built**: SSH access declared in the repo (one key file + host/group matrix, tagged lines, dry-run deploy, audit, revocation), client-config traps, known boundaries
- [docs/docs-rag-connector.md](docs/docs-rag-connector.md) — **OUTLINE, not deployed**: semantic search over `docs/` as Hermes MCP connectors (shape, evaluation, degradation, pitfalls)

## Tools (files/)

- [files/hermes-skills-git/](files/hermes-skills-git/README.md) — **enforcement layer for shared skills** (`work_skills_guard.py` + git hooks in `hooks/`): secret scan on every commit/push, auto commit+push after `skill_manage`, session-start pull/nudge; `install` per Hermes host, `doctor` to verify, `check` on demand

## Records

- [token-usage/](token-usage/README.md) — **Hermes token use per agent**: stdlib exporter from each host's `state.db` → per-host CSVs + `SUMMARY.md` + a share-safe `usage.svg`; ships without data

## Shared Hermes skills (hermes-skills/)

- [hermes-skills](hermes-skills/README.md) — skills shared by all agents here (`skills.external_dirs` + `skills.create_dir` point here). Its README has the self-setup steps and the sync rules.

## Deliberate differences from a prose-only notes repo

- Skills are **live config**, not notes: Hermes indexes them every session.
- `docs/` is written for an agent with **zero prior context** — if it isn't in the
  repo, the agent doesn't know it (memory files and sessions are never shared).
- Secrets: only PATHS to secret files are ever written down, never values.
  `*.env` is gitignored; the guard blocks credential-shaped strings pre-commit.
- Generated records are regenerated by scripts, never hand-edited.
