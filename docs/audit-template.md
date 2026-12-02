# Independent audit — SET-ME (component)

Copy to `audit-<subject>-YYYY-MM-DD.md`, delete this line. An audit is read-only, ideally
done by an agent that did NOT build the thing, and checks the component against the LIVE
environment — not against its own docs.

**Date:** YYYY-MM-DD · **Auditor:** SET-ME (agent/host, vantage point)
**Scope:** SET-ME (code + docs + live state; what it claims to govern).
**Method:** read-only against live systems. Destructive tests ran only against fakes /
copies in a scratch dir. List every side effect the audit itself had (e.g. regenerated a
gitignored cache).

---

## 1. Topology as actually implemented (verified, not from docs)

A diagram of what was observed, then the consequences that matter to this audit
(numbered). Note every place the docs disagree with reality.

## 2. What it does well

| Control | Status (with evidence) |
|---|---|
| SET-ME | verified how |

State plainly what is right — it is the baseline to keep. Then say what a green dashboard
here does NOT cover.

## 3. Findings

One section per finding, highest severity first:

### F1 — HIGH — one-line statement of the defect

- **Evidence:** the command / file / line that shows it.
- **Impact:** what can actually go wrong, for whom.
- **Fix:** concrete change + how to verify it.

### F2 — MEDIUM — …

## 4. Priority order

| # | Action | Effort | Why first |
|---|---|---|---|
| 1 | SET-ME (fixes F?) | minutes/hours + how to verify | |

## 5. Bottom line

Two paragraphs: what the component honestly does well, and where its assurance is thinner
than its docs imply. End with one bolded sentence stating the component's real boundary
("owns X; does not own Y or Z").

---

Afterwards: index this doc in the root README, link it from the component's README
("read before trusting a '<component> is managed' claim"), and reference finding IDs in
the commits that fix them.
