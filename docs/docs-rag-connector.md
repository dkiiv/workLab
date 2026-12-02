# Docs connector — semantic search over this repo for agents (architecture outline)

**Status:** outline, not deployed. Implementation: SET-ME (any docs-RAG server that
speaks MCP). When deployed, turn this into the deployment record using
`docs/tool-doc-template.md` and keep the outline sections that still apply.

**Problem:** with dozens of docs, an agent only finds what it already knows the filename
of. A connector lets every agent search `docs/` (and other corpora) by meaning and get
answers with file + line citations.

## Shape

| Piece | Choice | Notes |
|---|---|---|
| Corpus | this repo's markdown **minus `hermes-skills/`** | skills are already indexed by Hermes itself |
| Extra corpora | product docs the agents use (e.g. the installed Hermes docs), vendor runbooks | one index per corpus, one connector per index |
| Index | a local file per corpus (e.g. SQLite with vectors + BM25) | lives outside the repo (`~/.local/share/<tool>/`) |
| Embeddings | an embeddings endpoint (self-hosted or API) | SET-ME; record model + endpoint here |
| Answers (`ask_docs`) | a chat model, reasoning off for latency | must answer "the docs don't say" when unsupported |
| Hermes wiring | `mcp_servers.<name>` in `~/.hermes/config.yaml` (copy in `files/<tool>/`) | back up config before editing |
| Refresh | a user timer (daily) re-indexing changed files only | a no-change run should take < 1 s |

Tools each connector exposes: `search_docs` (hybrid / dense / bm25), `read_doc`,
`ask_docs`, `recent_changes`, `index_info`.

## Evaluation (do this before trusting it)

- A private question set: ~20+ questions whose answer file is known, plus a handful of
  **unanswerable** questions (negatives).
- Measure file hit@1 / hit@5 / hit@10, MRR@10, search latency p50, `ask_docs` citation
  rate, and how many negatives correctly got "the docs don't say".
- Pin an eval corpus snapshot so numbers are reproducible across code changes.
- Keep the questions and results in `files/<tool>/eval/` (private repo only).

## Degradation (write it down so nobody panics)

- Embeddings endpoint down → dense/hybrid search errors; `mode: bm25` still works.
- Chat model down → only `ask_docs` fails; search and read still work.
- Index stale → `recent_changes` / `index_info` show when it last ran.

## Pitfalls

- Right after editing `config.yaml`, the first agent turn can run **before** the gateway
  reconciles the new MCP servers — the tools are simply missing. Wait for the
  "MCP servers reconciled" log line (or re-ask) before calling it broken.
- Verify with `hermes mcp test <name>` and one real question whose answer you know; record
  the tool calls, latencies and the cited lines as the "verified" evidence.

## Rollback

Delete the `mcp_servers` entries (or restore the config backup), disable the timer,
uninstall the tool. The repo is unaffected — the index is a cache.
