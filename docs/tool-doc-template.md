# SET-ME (tool/service name) — deployment record

Copy to `<tool>.md`, delete this line. One doc per deployed tool/service: the doc says
why/where/how-verified; `files/<tool>/` holds the units, configs and installers.

**Deployed:** YYYY-MM-DD on SET-ME (host). **Code:** `files/<tool>/` (or SET-ME external
repo). **Status:** running / not deployed as of YYYY-MM-DD / ⚠️ retired YYYY-MM-DD.

## What runs where

| Piece | Where |
|---|---|
| Binary / CLI | path, how installed, how to reinstall after a code change |
| Config | path (secrets: the env-file PATH only) |
| Data / index / state | path |
| Dependencies | other services + their docs |
| Schedule | timer/cron, when, and how long a no-op run takes |
| Agent wiring | config keys (copy of the block in `files/<tool>/`), backup of the old config |

## Verified YYYY-MM-DD

- The exact commands run and what they returned (health check, one real end-to-end use).
- Pitfalls hit during the deploy, with the fix.

## Measured (YYYY-MM-DD)

Real numbers only (throughput, latency, accuracy), with the dataset/method and where the
full results live.

## Ops

```bash
# restart / re-run now
# query / smoke test
# health
```

What still works when each dependency is down.

## Rollback

Exact steps to remove it cleanly and restore the previous state.

## Known gaps / next steps

Built-but-unrun pieces, open questions, revisit dates.
