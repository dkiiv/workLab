#!/usr/bin/env python3
"""Export Hermes token usage from state.db into this folder, then rebuild SUMMARY.md.

Stdlib only. Run it on any Hermes host from the repo root:

    python3 token-usage/export_usage.py                # this host, default filter
    python3 token-usage/export_usage.py --all          # every model, not just the default filter
    python3 token-usage/export_usage.py --summary-only # just rebuild SUMMARY.md from the CSVs

Writes token-usage/<instance>/sessions.csv (one row per session x model x route x task),
token-usage/<instance>/activity.csv (assistant messages per session per UTC day, for the graph),
token-usage/SUMMARY.md (rolled up across every instance folder) and token-usage/usage.svg (the
graph, via plot_usage.py). Re-running is safe: rows are keyed, fresh values replace old ones, and
rows whose session is gone from state.db are kept.
Session titles are never exported (they can name sensitive topics).
"""
from __future__ import annotations

import argparse
import csv
import os
import socket
import sqlite3
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
# SET-ME: what a default run tracks. A row is kept when its model is in DEFAULT_MODELS OR its
# billing provider is in DEFAULT_PROVIDERS, e.g. DEFAULT_MODELS = ("my-local-model",) and
# DEFAULT_PROVIDERS = ("anthropic", "openrouter"). Both empty = export everything (same as --all).
DEFAULT_MODELS: tuple[str, ...] = ()
DEFAULT_PROVIDERS: tuple[str, ...] = ()

FIELDS = (
    "session_id", "parent_session_id", "source", "task", "provider", "model", "endpoint",
    "first_seen_utc", "last_seen_utc", "api_calls", "input_tokens", "cache_read_tokens",
    "cache_write_tokens", "output_tokens", "reasoning_tokens", "est_cost_usd", "cost_status",
)
KEY = ("session_id", "provider", "model", "endpoint", "task")
INTS = ("api_calls", "input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens",
        "reasoning_tokens")


def iso(ts: float | None) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def endpoint(url: str | None) -> str:
    """host[:port] of the billing base URL; scheme and path dropped so /v1 and /v1/ merge."""
    if not url:
        return ""
    parts = urlsplit(url if "://" in url else f"http://{url}")
    return parts.netloc or url.rstrip("/")


def read_db(db: Path, models: tuple[str, ...], providers: tuple[str, ...], everything: bool):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = con.execute(
        """select u.session_id, s.parent_session_id, s.source, u.task, u.billing_provider, u.model,
                  u.billing_base_url, u.first_seen, u.last_seen, u.api_call_count, u.input_tokens,
                  u.cache_read_tokens, u.cache_write_tokens, u.output_tokens, u.reasoning_tokens,
                  u.estimated_cost_usd, u.cost_status
             from session_model_usage u left join sessions s on s.id = u.session_id"""
    ).fetchall()
    con.close()
    out: dict[tuple, dict] = {}
    for (sid, parent, source, task, prov, model, base, first, last, calls, inp, cr, cw, outp, rs,
         cost, status) in rows:
        prov, model = prov or "", model or ""
        if not everything and model not in models and prov not in providers:
            continue
        rec = {
            "session_id": sid, "parent_session_id": parent or "", "source": source or "",
            "task": task or "main", "provider": prov, "model": model, "endpoint": endpoint(base),
        }
        k = tuple(rec[f] for f in KEY)
        cur = out.get(k)
        if cur is None:
            cur = out[k] = {**rec, "_first": first, "_last": last, "est_cost_usd": 0.0,
                            "cost_status": status or "", **{f: 0 for f in INTS}}
        else:  # same key after endpoint normalisation (e.g. .../v1 and .../v1/): sum
            cur["_first"] = min(x for x in (cur["_first"], first) if x) if (cur["_first"] or first) else None
            cur["_last"] = max(cur["_last"] or 0, last or 0) or None
            if status and status != cur["cost_status"]:
                cur["cost_status"] = "mixed" if cur["cost_status"] else status
        for f, v in zip(INTS, (calls, inp, cr, cw, outp, rs)):
            cur[f] += int(v or 0)
        cur["est_cost_usd"] += float(cost or 0)
    for r in out.values():
        r["first_seen_utc"], r["last_seen_utc"] = iso(r.pop("_first")), iso(r.pop("_last"))
        r["est_cost_usd"] = f"{r['est_cost_usd']:.4f}" if r["est_cost_usd"] else ""
    return out


def read_csv(path: Path) -> dict[tuple, dict]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        return {tuple(r[k] for k in KEY): r for r in csv.DictReader(f)}


# --------------------------------------------------------------- activity -- #
# activity.csv = assistant messages per session per UTC day. Hermes stores usage per session, not
# per call, so plot_usage.py uses these counts to place a multi-day session's tokens on the days it
# was actually used. Counts only: no content, no titles.

ACT_FIELDS = ("session_id", "day_utc", "assistant_messages")


def read_activity_db(db: Path, sessions: set[str]) -> dict[str, dict[str, int]]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = con.execute("select session_id, timestamp from messages "
                       "where role = 'assistant' and timestamp is not null").fetchall()
    con.close()
    out: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for sid, ts in rows:
        if sid in sessions:
            out[sid][datetime.fromtimestamp(float(ts), timezone.utc).strftime("%Y-%m-%d")] += 1
    return out


def read_activity_csv(path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[r["session_id"]][r["day_utc"]] = int(r["assistant_messages"] or 0)
    return out


def merge_activity(old: dict, fresh: dict) -> dict:
    """Per session, keep whichever side counted more messages (history survives db pruning)."""
    merged = dict(old)
    for sid, days in fresh.items():
        if sum(days.values()) >= sum(old.get(sid, {}).values()):
            merged[sid] = dict(days)
    return merged


def write_activity_csv(path: Path, act: dict) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(ACT_FIELDS)
        for sid in sorted(act):
            for day in sorted(act[sid]):
                w.writerow((sid, day, act[sid][day]))
    tmp.replace(path)


def write_csv(path: Path, rows: dict[tuple, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(rows.values(), key=lambda r: (r["first_seen_utc"], r["session_id"], r["task"],
                                                   r["model"], r["endpoint"]))
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(ordered)
    tmp.replace(path)


def merge(old: dict, fresh: dict) -> tuple[dict, dict]:
    stats = {"new": 0, "updated": 0, "unchanged": 0, "kept_larger": 0, "kept_pruned": 0}
    merged = dict(old)
    for k, r in fresh.items():
        o = old.get(k)
        if o is None:
            stats["new"] += 1
        elif int(o["api_calls"] or 0) > r["api_calls"]:
            stats["kept_larger"] += 1  # db shrank for this key; keep the bigger historical row
            continue
        elif all(str(o.get(f, "")) == str(r[f]) for f in FIELDS):
            stats["unchanged"] += 1
        else:
            stats["updated"] += 1
        merged[k] = r
    stats["kept_pruned"] = sum(1 for k in old if k not in fresh)
    return merged, stats


# ---------------------------------------------------------------- summary -- #

def m(n: int) -> str:
    return f"{n / 1e6:,.2f}M" if n >= 10_000 else f"{n:,}"


def hit(a: dict) -> str:
    prompt = a["input_tokens"] + a["cache_read_tokens"] + a["cache_write_tokens"]
    return f"{a['cache_read_tokens'] / prompt:.0%}" if prompt else "-"


def rollup(rows, keyfn):
    acc = defaultdict(lambda: {"sessions": set(), "cost": 0.0, "priced": 0, "rows": 0, **{f: 0 for f in INTS}})
    for r in rows:
        a = acc[keyfn(r)]
        a["sessions"].add((r["_instance"], r["session_id"]))
        a["rows"] += 1
        for f in INTS:
            a[f] += int(r[f] or 0)
        if r["est_cost_usd"]:
            a["cost"] += float(r["est_cost_usd"])
            a["priced"] += 1
    return acc


def table(acc, head: tuple[str, ...], cost: bool = False) -> list[str]:
    cols = list(head) + ["sessions", "API calls", "input (uncached)", "cache read", "cache write",
                         "output", "cache hit"] + (["Hermes est. $"] if cost else [])
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for k in sorted(acc):
        a = acc[k]
        cells = list(k) + [str(len(a["sessions"])), f"{a['api_calls']:,}", m(a["input_tokens"]),
                           m(a["cache_read_tokens"]), m(a["cache_write_tokens"]), m(a["output_tokens"]),
                           hit(a)]
        if cost:
            cells.append(f"{a['cost']:,.2f} ({a['priced']}/{a['rows']} rows)" if a["priced"] else "-")
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def build_summary(base: Path) -> str:
    rows, instances = [], []
    for csv_path in sorted(base.glob("*/sessions.csv")):
        inst = csv_path.parent.name
        data = list(read_csv(csv_path).values())
        for r in data:
            r["_instance"] = inst
        last = max((r["last_seen_utc"] for r in data), default="")
        instances.append(f"`{inst}` ({len(data)} rows, data through {last or 'n/a'})")
        rows.extend(data)
    month = lambda r: r["first_seen_utc"][:7]  # noqa: E731
    cutoff = iso(time.time() - 30 * 86400)
    recent = [r for r in rows if r["first_seen_utc"] >= cutoff]
    out = [
        "# Token usage summary",
        "",
        "Generated by `export_usage.py` — do not hand-edit; re-run the script. Column meanings and "
        "caveats: [README.md](README.md).",
        "",
        f"Generated {iso(time.time())} from: " + (", ".join(instances) or "no instance data yet"),
        "",
        "## Totals by model",
        "",
        *table(rollup(rows, lambda r: (r["_instance"], r["model"])), ("instance", "model"), cost=True),
        "",
        f"## Last 30 days by model (sessions started since {cutoff[:10]})",
        "",
        *table(rollup(recent, lambda r: (r["_instance"], r["model"])), ("instance", "model"), cost=True),
        "",
        "## By month (UTC, month the session started)",
        "",
        *table(rollup(rows, lambda r: (month(r), r["_instance"], r["model"])), ("month", "instance", "model")),
        "",
        "## By task (main = the conversation; the rest are Hermes background calls)",
        "",
        *table(rollup(rows, lambda r: (r["_instance"], r["model"], r["task"])), ("instance", "model", "task")),
        "",
        "## By source (where the session came from)",
        "",
        *table(rollup(rows, lambda r: (r["_instance"], r["model"], r["source"] or "?")),
               ("instance", "model", "source")),
        "",
    ]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    home = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
    ap.add_argument("--db", type=Path, default=home / "state.db", help="Hermes state.db (default: %(default)s)")
    ap.add_argument("--instance", default=socket.gethostname().lower(),
                    help="folder name for this host's data (default: hostname, %(default)s)")
    ap.add_argument("--model", action="append", help=f"model to include (repeatable; default {DEFAULT_MODELS})")
    ap.add_argument("--provider", action="append",
                    help=f"billing provider to include (repeatable; default {DEFAULT_PROVIDERS})")
    ap.add_argument("--all", action="store_true", help="export every model/provider")
    ap.add_argument("--summary-only", action="store_true", help="only rebuild SUMMARY.md from existing CSVs")
    args = ap.parse_args()

    if not args.summary_only:
        if not args.db.exists():
            print(f"state.db not found: {args.db}", file=sys.stderr)
            return 1
        models = tuple(args.model or DEFAULT_MODELS)
        providers = tuple(args.provider or DEFAULT_PROVIDERS)
        csv_path = HERE / args.instance / "sessions.csv"
        fresh = read_db(args.db, models, providers, args.all or not (models or providers))
        merged, stats = merge(read_csv(csv_path), fresh)
        write_csv(csv_path, merged)
        print(f"{csv_path.relative_to(HERE.parent)}: {len(merged)} rows "
              + ", ".join(f"{k}={v}" for k, v in stats.items()))
        act_path = csv_path.parent / "activity.csv"
        act = merge_activity(read_activity_csv(act_path),
                             read_activity_db(args.db, {r["session_id"] for r in merged.values()}))
        write_activity_csv(act_path, act)
        print(f"{act_path.relative_to(HERE.parent)}: {len(act)} sessions, "
              f"{sum(len(d) for d in act.values())} session-days")
    (HERE / "SUMMARY.md").write_text(build_summary(HERE), encoding="utf-8")
    print(f"{(HERE / 'SUMMARY.md').relative_to(HERE.parent)} rebuilt")
    sys.path.insert(0, str(HERE))
    import plot_usage  # noqa: E402  (same folder; stdlib only)
    svg, s = plot_usage.write_svg(HERE)
    print(f"{svg.relative_to(HERE.parent)} redrawn ({plot_usage.fmt(s['total'])} tokens through {s['last']}; "
          f"{s['placed']['even']:.0%} placed without activity data)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
