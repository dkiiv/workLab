# token-usage — Hermes token use per agent

Token counts Hermes recorded for the models you track, exported from each agent's
`~/.hermes/state.db` so other agents (and humans) can read them without access to that
host. Generated data; refresh it with the script, never hand-edit.

This folder ships **without data**. The first export on an agent host creates
`token-usage/<instance>/`, `SUMMARY.md` and `usage.svg`; commit them to the private repo.

**Before the first run:** set `DEFAULT_MODELS` / `DEFAULT_PROVIDERS` at the top of
`export_usage.py` (both empty = export every model). Optionally set `PRIMARY_SERIES` in
`plot_usage.py` so one series (e.g. your self-hosted model) always gets the first colour.

| Path | What |
|---|---|
| `SUMMARY.md` | **start here** — rollups across every instance: totals, last 30 days, by month, by task, by source (generated) |
| `usage.svg` | cumulative total tokens + tokens per week, stacked by model (generated) |
| `<instance>/sessions.csv` | raw rows, one per session × model × endpoint × task (instance = the host's lowercase hostname) |
| `<instance>/activity.csv` | assistant messages per session per UTC day (counts only), so the graph puts multi-day sessions on the days they ran |
| [export_usage.py](export_usage.py) | exporter (Python 3.9+, stdlib only): writes this host's CSVs, then rebuilds SUMMARY.md and usage.svg from all of them |
| [plot_usage.py](plot_usage.py) | graph only (stdlib only); export_usage.py calls it, or run it alone to redraw |

## Refresh (any Hermes host with this repo cloned)

```bash
cd <repo> && git pull --ff-only
python3 token-usage/export_usage.py          # default filter (see "Before the first run")
git add token-usage && git commit -m "token-usage: export $(hostname) $(date -u +%F)" && git push
```

- Re-running is safe. Rows are keyed by (session, provider, model, endpoint, task); fresh
  values replace old ones, and rows whose session no longer exists in state.db are kept, so
  history survives pruning. activity.csv keeps, per session, whichever side (file or db)
  counted more messages.
- Each agent adds its own usage by running the same command on its host. Two agents
  refreshing at once only conflict in generated files — pull, re-run `--summary-only`
  (also redraws the graph), commit.
- Flags: `--all` (every model), `--model X` / `--provider Y` (repeatable, replace the
  default filter for that run), `--instance NAME`, `--db PATH` (another profile:
  `~/.hermes/profiles/<name>/state.db`), `--summary-only`.
- Graph alone: `python3 token-usage/plot_usage.py` (stacked by model), `--by instance`
  (stacked by agent, labelled "agent 1, agent 2…" by first activity; stdout prints which
  folder each number is), `--out FILE.svg` (draw somewhere else).
- To track another model permanently, add it to the defaults. A one-off `--provider` run is
  not remembered: later default runs keep those rows but stop updating them.

## Privacy by construction

- **The graph is shareable as-is:** only model names, token counts and dates — no
  hostnames, usernames, addresses or paths (agents are numbered). `plot_usage.py` refuses
  to write the SVG if any instance folder name would appear in it.
- **Session titles are never exported** — they can name sensitive topics. Look a session up
  on its host if you need to know what it was.
- **The CSVs are NOT shareable**: the `endpoint` column holds `host:port` of the model
  server. Keep them in the private repo only.

## Columns (`sessions.csv`)

| Column | Meaning |
|---|---|
| `session_id` | Hermes session id on that instance |
| `parent_session_id` | set when the session is a subagent |
| `source` | where the session came from: `cli`, `tui`, `telegram`, `api_server`, `subagent`, `oneshot`, `desktop`, … |
| `task` | `main` = the conversation itself; the rest are Hermes background calls: `title_generation`, `approval`, `background_review`, `compression`, `vision`, `cache_warm` |
| `provider` | Hermes billing provider (a self-hosted OpenAI-compatible server may show as `custom` or blank) |
| `model` | model name as Hermes sent it |
| `endpoint` | `host:port` the calls went to (blank on rows that predate route tracking) |
| `first_seen_utc` / `last_seen_utc` | first and last call for this row |
| `api_calls` | model API calls |
| `input_tokens` | prompt tokens **not** served from cache |
| `cache_read_tokens` | prompt tokens served from the prompt cache |
| `cache_write_tokens` | tokens written to the cache (providers that report it) |
| `output_tokens` | generated tokens |
| `reasoning_tokens` | thinking tokens the server reported separately (0 when it doesn't split them) |
| `est_cost_usd` | Hermes's own list-price estimate at the time; blank when the row was not priced |
| `cost_status` | Hermes pricing status (`estimated`, `unknown`, blank) |

Prompt tokens per call = `input_tokens + cache_read_tokens + cache_write_tokens`.
Cache hit (in SUMMARY.md) = `cache_read / prompt`.

## Caveats

- **Dates are UTC.** SUMMARY.md counts a session entirely in the month its row's first call
  was made (Hermes stores no per-call timestamps for usage). The graph instead spreads each
  multi-day row over the days it was used, weighted by that session's assistant messages per
  day from activity.csv; rows with no activity data fall back to an even spread. The SVG
  footnote shows how much was placed each way.
- **Token counts are each model's own tokenizer** — the same text is a different number of
  tokens on different models.
- **`est_cost_usd` is not a bill.** Some rows are never priced; self-hosted rows are blank.
- **Only traffic through Hermes on that instance.** Chats sent straight to a model server,
  other coding tools, etc. are not here.
