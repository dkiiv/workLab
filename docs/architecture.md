# Architecture — the agent knowledge system

**What this repo is for:** stand up a record-keeping, skill-keeping, documentation and
knowledge-sharing system for a fleet of Hermes agents (and the humans next to them) in
any environment. This doc is the outline; every component has its own doc or folder.

**Status:** template architecture. Replace `SET-ME` markers as components go live, and
stamp each with `**verified YYYY-MM-DD**` once checked on the live system.

## 1. Components

```text
workLab repo (private, the system of record)
 ├── README.md                 index — every doc, tool and folder gets one line
 ├── docs/                     facts: inventories, runbooks, audits, handoffs, decisions
 ├── files/<tool>/             the scripts/config those docs reference (+ own README)
 │    ├── hermes-skills-git/   the guard: secret scan + auto-sync of skills (built)
 │    └── access/              access-as-code (SET-ME; outline in docs/access-as-code.md)
 ├── hermes-skills/            procedures: Hermes skills shared by every agent (live config)
 ├── token-usage/              generated records: per-agent token use (exporter built)
 └── hooks/                    git hooks the guard wires (core.hooksPath=hooks)

Outside the repo, per agent host:
 ├── ~/.hermes/config.yaml     skills.external_dirs + skills.create_dir → hermes-skills/;
 │                             guard hooks (pre_llm_call, post_tool_call)
 ├── memory / sessions         NOT shared — per agent, never in git
 └── docs connector (MCP)      semantic search over docs/ (SET-ME; docs/docs-rag-connector.md)
```

## 2. Where knowledge goes (the routing rule)

| Kind of knowledge | Home | Why |
|---|---|---|
| Fact about a system (address, version, owner, config) | `docs/<topic>.md`, dated | facts rot; a dated doc can be re-verified |
| Procedure, pitfall, "how we do X here" | `hermes-skills/<cat>/<skill>/` | loaded by every agent when relevant |
| Script, unit file, config the docs reference | `files/<tool>/` | reviewable, deployable, diffable vs live |
| Generated records (usage, inventories) | own folder + exporter script | regenerated, never hand-edited |
| Work in flight between agents | `docs/handoff-*.md` + a state file on the executing host | survives disconnects and agent swaps |
| One agent's preferences / short-lived state | that agent's memory | not shared by design |
| Secrets | nowhere in git — only the PATH of the file that holds them | guard blocks credential shapes |

## 3. Agents and roles

Typical estate (adapt; record the real one in `hermes-skills/README.md` → Hosts):

| Role | Runs where | Does |
|---|---|---|
| always-on agent | a server/VM/container | scheduled jobs, monitors, long-running work, the docs connector |
| workstation agent | an engineer's machine | interactive work, reviews, handoffs to the always-on agent |
| remote/laptop agent | a mobile machine on an overlay network | same skills, different reachability (label paths per machine) |

Every agent is also an **access principal** (its own key, its own grant) — see
`docs/access-as-code.md`. Agents never share a private key.

## 4. Flows

1. **Skill edit** → `skill_manage` → guard `post_tool_call` scans + commits + pushes →
   every other agent pulls `--ff-only` on its next session start (`pre_llm_call`).
   Out-of-band edits (`write_file`, `patch`) sit unpushed until `commit-skills`.
2. **Doc change** → normal commit (hooks scan it) → the docs connector re-indexes on
   its timer → agents find it by meaning, not by remembering the filename.
3. **New agent host** → `hermes-skills/README.md` steps 1–7 (clone, move local skills in,
   point Hermes at the folder, install + doctor the guard) → register it as an access
   principal → add the host-table row.
4. **Cross-agent work** → the sending agent writes `docs/handoff-<subject>.md`
   (`docs/handoff-template.md`): verified current state, gates, hard rules, phases,
   deliverables. The receiving agent keeps a state file and reports back in the doc.
5. **Audit** → an agent (ideally not the author) audits a component read-only and writes
   `docs/audit-<subject>-<date>.md` (`docs/audit-template.md`); findings become tasks,
   fixes land with the finding ID in the commit message.
6. **Drift check** → `docs-live-sync` skill: verify docs against live systems, re-stamp,
   report verified / fixed / open.
7. **Usage record** → any agent runs `token-usage/export_usage.py`, commits its CSVs;
   the summary and graph roll up every agent.

## 5. Invariants (what keeps the system trustworthy)

- **Repo = system of record.** If it is not in the repo, a fresh agent does not know it.
- **Dates on state claims**; retired things are marked, not deleted (rollback history).
- **One authority per concern** — one address map, one key file, one grant matrix; other
  docs point at it instead of copying it.
- **Secrets: paths only.** The guard enforces credential shapes; humans enforce the rest.
- **No local shadow copies** of shared skills (precedence: local beats shared).
- **Fail open, never destructive** for every automation that touches the clone.
- **Generated data is regenerated**, not hand-edited; exporters are idempotent and keep
  history when the source prunes.
- **Shareable outputs are leak-checked by construction** (e.g. the usage graph refuses
  to render a machine name).
- **Self-contained**: no reference to any other environment, person or employer.

## 6. Bring-up order for a new environment

1. Clone, push to the private remote, set `REMOTE_DEFAULT` / identity (root README).
2. First agent host: `hermes-skills/README.md` steps 1–7; prove the guard with a live
   blocked commit (`work-shared-skills` → "Proving the guard").
3. Fill `docs/work-environment-inventory.md` — the map every later doc links into.
4. Access-as-code for agent principals (`docs/access-as-code.md`) before agents start
   touching more than one host.
5. Second agent host; first handoff; first audit.
6. Docs connector once `docs/` has enough content to be worth searching (~20+ docs).
7. Token-usage export on every agent host.
