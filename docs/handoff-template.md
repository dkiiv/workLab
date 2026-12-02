# Handoff: SET-ME (what changes, in one line)

Copy to `handoff-<subject>.md`, delete this line. A handoff moves work from one agent (or
person) to another with ZERO shared context: everything the receiver needs is in here or
linked from here.

**For:** SET-ME (receiving agent/host). **From:** SET-ME, YYYY-MM-DD. Every "current state"
fact below was read live on YYYY-MM-DD unless marked *estimate*. **Approver:** SET-ME
(the gates below).

Goal, in order:

1. Measure the current state as the **control** (so "better/worse" has a baseline).
2. SET-ME
3. Report the numbers. The approver signs off before anything changes in prod.

Out of scope (and why — so nobody "helpfully" does it):
- SET-ME

---

## 0. Read this first

### You may be running on the thing you are changing

If the change can take down the receiver's own model, network path, or host, say so here
and give the options (switch the receiver to another model for the duration; or run every
disruptive step as a detached job that writes results to a file read in a later turn).

Keep a **state file** on the executing host (`~/<subject>-handoff-state.md`), updated after
every step: phase, step, what is running, where the results are. After any disconnect,
resume from it.

### Gates: stop and ask the approver

| Gate | What | Why |
|---|---|---|
| **G1** | SET-ME (anything with downtime) | who/what is down, for how long |
| **G2** | Any change to prod config or software | the approver decides what goes live |
| **G3** | Deleting anything large or irreplaceable | rollback becomes impossible |

Announce every downtime window in advance, with clock times in the approver's timezone.

### Load these first

- Skills: SET-ME
- Docs: SET-ME (the system's doc, its pitfalls section, earlier A/B results)
- Access: which principal/key the receiver uses; where secrets live (paths only).

### Hard rules (carried over from earlier incidents)

- SET-ME — each rule one line, with the incident date it came from.
- Commit identity: the repo identity only. Stage only the paths you own; other work may be
  pending in the same clone. No keys, tokens or passwords in the repo.

---

## 1. Current state (verified YYYY-MM-DD)

| Item | Value | How verified |
|---|---|---|
| SET-ME | | `command` |

## 2. What this change buys, and what it does not

Expected gains with their evidence (or *estimate*), and the things people will assume it
fixes but it won't.

## 3. Phases

| Phase | What | Gate | Disruption |
|---|---|---|---|
| 0 | Preflight (read-only) | — | none |
| 1 | Control measurement | — | none / brief |
| 2 | SET-ME | G1 | SET-ME |
| N | Deliverables | — | none |

## 4. Measurement suite (identical for every arm)

Exact commands, inputs, repetitions, and the numbers to record per arm. Same suite every
time, or the comparison is meaningless.

## 5. Phase details

### 5.0 Preflight
### 5.1 Phase 1: control
### 5.2 Phase 2: SET-ME — include the rollback for every destructive step

## 6. Deliverables

- Results table (every arm, same columns), the recommendation, and what changed in prod
  (should be nothing until the approver says go).
- Doc updates: the system's doc re-stamped `**verified YYYY-MM-DD**`; skill pitfalls added.
- This file: append a dated "Outcome" section; leave the plan intact as history.
