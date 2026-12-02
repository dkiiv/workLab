# Writing docs here

`docs/` is operational knowledge written for a reader with **zero prior context**:
a fresh Hermes agent (or a new colleague) who has never seen this environment.
If it isn't written down, it doesn't exist. Start with [architecture.md](architecture.md)
for how docs, skills, tools and agents fit together.

## Rules

1. **One doc per system / procedure / incident.** Name it after the subject,
   kebab-case: `vpn-access-setup.md`, `runbook-*.md`, `*-inventory.md`,
   `handoff-*.md`, `audit-<subject>-YYYY-MM-DD.md`.
2. **Index it in the same commit.** Every doc gets a one-line entry in the root
   `README.md` → "Docs" section, with the bolded gist up front (what it is + the date
   that matters). An unindexed doc is invisible to the agents.
3. **Date state claims.** "Last updated", "current gateway", "retired 2026-11-xx".
   After checking a doc against the live system, stamp it `**verified YYYY-MM-DD**`.
   A doc's own "Last updated" line is not evidence — the live system is (see the
   `docs-live-sync` skill).
4. **Retire, don't delete.** Mark retired docs ⚠️ with the date and keep them as
   rollback history. Blocks labelled *historical* keep old values and are exempt
   from drift sweeps; only live sections must match reality.
5. **One authority per concern.** One address map, one key file, one grant matrix.
   Other docs link to the authority instead of copying its values (copies rot first).
6. **State ≠ reason.** "X is off" can be true while "because Y" is untested. Write
   reasons as hypotheses with how they were tested.
7. **Secrets: paths, never values.** Write `/etc/app/app.env`, never its contents.
   `*.env` is gitignored; templates ship as `*.env.example`. The pre-commit guard
   blocks credential-shaped strings (`guard:allow` at end-of-line whitelists a
   line that must *show* a secret shape).
8. **No personal data.** No personal names or emails in examples, no payroll or HR
   details, no real account numbers. Placeholders instead.
9. **Scripts referenced from docs live in `files/<tool>/`** — the doc explains
   why/when, the folder holds the how (units, installers, configs) plus its own
   README (quick start, layout table, hard rules). Fixes made in the repo get copied
   to the deployed location in the same session.

## Doc shapes that work

| Shape | Use for | Template |
|---|---|---|
| **Inventory** | host → address → role → owning doc; ingress paths; schedules. The agent's map of the world | [work-environment-inventory.md](work-environment-inventory.md) |
| **Runbook** | symptom → diagnosis → fix → verification → hardening; write it *during* the incident | [runbook-template.md](runbook-template.md) |
| **Deployment record** | one deployed tool/service: what runs where, verified, measured, ops, rollback | [tool-doc-template.md](tool-doc-template.md) |
| **Handoff** | moving a piece of work to another agent: gates, hard rules, phases, deliverables | [handoff-template.md](handoff-template.md) |
| **Audit** | independent read-only check of a component vs the live estate: findings F1…Fn, priority, boundary | [audit-template.md](audit-template.md) |
| **Decision record** | context → options → what we chose → why → revisit date | (free form) |
| **Architecture outline** | a component not built yet: model, rules, traps, non-goals | e.g. [access-as-code.md](access-as-code.md) |
