#!/usr/bin/env python3
"""Draw token-usage/usage.svg: Hermes token use over time, from every <instance>/sessions.csv.

Stdlib only (Python 3.9+). export_usage.py calls this after it rebuilds SUMMARY.md, so the normal
refresh keeps the graph current. Run it alone to redraw from the CSVs already in the folder:

    python3 token-usage/plot_usage.py                  # stacked by model (default)
    python3 token-usage/plot_usage.py --by instance    # stacked by Hermes agent ("agent 1", "agent 2")

The image is always shareable: no hostnames, usernames or repo paths, only model names, token counts
and dates. Agents are numbered by first activity (agent 1 = oldest); the stdout line maps the numbers
to instance folders. write_svg() refuses to write if any instance folder name appears in the image.

Total tokens = input (uncached) + cache read + cache write + output, i.e. every prompt token plus
every generated token. Each usage row is placed on the days it happened: by the session's per-day
assistant-message counts from <instance>/activity.csv when the exporter wrote one, otherwise spread
evenly over the row's first_seen..last_seen span. The footnote in the SVG says how much was placed
which way.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOKEN_FIELDS = ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens")
PALETTE = ("#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#1f78b4",
           "#666666")
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
# SET-ME (optional): a series name (e.g. your self-hosted model) that always gets the first colour.
PRIMARY_SERIES = ""
GENERIC_NAMES = {"hermes", "agent", "model", "total", "local", "desktop", "laptop", "server"}

# canvas layout (px)
W, H = 980, 680
ML, MR = 80, 215                    # left axis labels / right legend
PW = W - ML - MR
P1_TOP, P1_H = 96, 280              # cumulative panel
P2_TOP, P2_H = 440, 150             # weekly panel


# ------------------------------------------------------------------ data -- #

def parse_ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def day_start(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def load(base: Path):
    usage, activity, through = [], defaultdict(dict), {}
    for path in sorted(base.glob("*/sessions.csv")):
        inst = path.parent.name
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["_instance"] = inst
        usage.extend(rows)
        through[inst] = max((r["last_seen_utc"] for r in rows if r["last_seen_utc"]), default="")
        act = path.parent / "activity.csv"
        if act.exists():
            with act.open(newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    activity[(inst, r["session_id"])][r["day_utc"]] = int(r["assistant_messages"] or 0)
    return usage, activity, through


def spread(r: dict, activity: dict) -> tuple[list[tuple[date, float]], str]:
    """Split one usage row over UTC days. Returns ([(day, share)], how)."""
    t0 = parse_ts(r["first_seen_utc"])
    t1 = parse_ts(r["last_seen_utc"]) if r["last_seen_utc"] else t0
    t1 = max(t0, t1)
    d0, d1 = t0.date(), t1.date()
    if d0 == d1:
        return [(d0, 1.0)], "single_day"
    weights = activity.get((r["_instance"], r["session_id"]), {})
    days = {date.fromisoformat(d): n for d, n in weights.items()
            if n > 0 and d0 <= date.fromisoformat(d) <= d1}
    total = sum(days.values())
    if total:
        return [(d, n / total) for d, n in days.items()], "activity"
    span = (t1 - t0).total_seconds()
    out, d = [], d0
    while d <= d1:
        lo, hi = max(t0, day_start(d)), min(t1, day_start(d + timedelta(days=1)))
        out.append((d, (hi - lo).total_seconds() / span))
        d += timedelta(days=1)
    return out, "even"


def daily_series(usage: list, activity: dict, by: str):
    daily = defaultdict(lambda: defaultdict(float))   # series -> day -> tokens
    placed = defaultdict(float)
    for r in usage:
        if not r["first_seen_utc"]:
            continue
        tokens = sum(int(r[f] or 0) for f in TOKEN_FIELDS)
        if not tokens:
            continue
        key = r["_instance"] if by == "instance" else (r["model"] or "?")
        parts, how = spread(r, activity)
        for d, share in parts:
            daily[key][d] += tokens * share
        placed[how] += tokens
    return daily, placed


# ---------------------------------------------------------------- format -- #

def fmt(n: float) -> str:
    if n >= 1e9:
        return f"{n / 1e9:.2f}B"
    if n >= 1e6:
        return f"{n / 1e6:.0f}M" if n >= 1e8 else f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.0f}k"
    return f"{n:.0f}"


def nice_ticks(vmax: float, n: int = 5) -> list[float]:
    if vmax <= 0:
        return [0.0, 1.0]
    raw = vmax / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if raw <= m * mag)
    top = math.ceil(vmax / step - 1e-9) * step
    return [i * step for i in range(int(round(top / step)) + 1)]


def text(x, y, s, size=12, anchor="start", weight="normal", fill="#333", **extra) -> str:
    attrs = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in extra.items())
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" fill="{fill}"{attrs}>{escape(s)}</text>')


# ----------------------------------------------------------------- chart -- #

def render(usage: list, activity: dict, through: dict, by: str) -> tuple[str, dict]:
    daily, placed = daily_series(usage, activity, by)
    if not daily:
        raise SystemExit("no token rows with timestamps in */sessions.csv")
    agents = {}
    if by == "instance":   # instance folders are hostnames: number them, oldest first (stable)
        for i, k in enumerate(sorted(daily, key=lambda k: (min(daily[k]), k)), 1):
            agents[f"agent {i}"] = k
        daily = {a: daily[k] for a, k in agents.items()}
    totals = {k: sum(v.values()) for k, v in daily.items()}
    order = sorted(totals, key=lambda k: -totals[k])          # biggest series at the bottom
    # colours follow the name, not the size rank, so a series keeps its colour between refreshes
    colour = {PRIMARY_SERIES: PALETTE[0]} if PRIMARY_SERIES and PRIMARY_SERIES in totals else {}
    rest = iter(PALETTE[1:] if colour else PALETTE)
    for k in sorted(totals):
        if k not in colour:
            colour[k] = next(rest, "#999999")
    grand = sum(totals.values())

    first = min(min(v) for v in daily.values())
    last = max(max(v) for v in daily.values())
    dom0 = first - timedelta(days=first.weekday())             # Monday of the first week
    dom1 = last - timedelta(days=last.weekday()) + timedelta(days=7)
    span_days = (dom1 - dom0).days

    def x(d: date) -> float:
        return ML + (d - dom0).days / span_days * PW

    # cumulative per series at the end of each day, stacked
    days = [dom0 + timedelta(days=i) for i in range(span_days)]
    cum, running = {}, defaultdict(float)
    for k in order:
        vals = []
        for d in days:
            running[k] += daily[k].get(d, 0.0)
            vals.append(running[k])
        cum[k] = vals
    stacked, base = {}, [0.0] * len(days)
    for k in order:
        top = [b + c for b, c in zip(base, cum[k])]
        stacked[k] = (base, top)
        base = top

    # weekly stacked bars
    weeks = [dom0 + timedelta(days=7 * i) for i in range(span_days // 7)]
    weekly = {k: [sum(daily[k].get(w + timedelta(days=j), 0.0) for j in range(7)) for w in weeks]
              for k in order}
    week_tot = [sum(weekly[k][i] for k in order) for i in range(len(weeks))]

    y1_ticks = nice_ticks(grand)
    y2_ticks = nice_ticks(max(week_tot), 4)

    def y1(v: float) -> float:
        return P1_TOP + P1_H - v / y1_ticks[-1] * P1_H

    def y2(v: float) -> float:
        return P2_TOP + P2_H - v / y2_ticks[-1] * P2_H

    cache_read = sum(int(r["cache_read_tokens"] or 0) for r in usage if r["first_seen_utc"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FONT}">',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           text(ML, 34, "Hermes token use over time", 20, weight="bold", fill="#111"),
           text(ML, 58, f"{fmt(grand)} total tokens (prompt + output) across "
                        f"{len(through)} Hermes agent{'s' if len(through) != 1 else ''}, by {by} · "
                        f"cache reads are {cache_read / grand:.0%} of it", 13, fill="#555")]

    # month gridlines + labels (both panels); the first data day gets a label too
    first_label = f"{first:%b} {first.day}, {first.year}"
    out.append(text(x(first), P2_TOP + P2_H + 18, first_label, 11, anchor="start", fill="#888"))
    first_label_end = x(first) + len(first_label) * 6.2 + 18   # ~6.2 px per 11px glyph + 'Sep'/2
    m = date(dom0.year, dom0.month, 1)
    while m < dom1:
        if m >= dom0:
            gx = x(m)
            for top, h in ((P1_TOP, P1_H), (P2_TOP, P2_H)):
                out.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{top + h}" '
                           f'stroke="#e3e3e3" stroke-width="1"/>')
            label = m.strftime("%b %Y") if m.month == 1 else m.strftime("%b")
            if gx > first_label_end:     # don't collide with the first-day label
                out.append(text(gx, P2_TOP + P2_H + 18, label, 11, anchor="middle", fill="#555"))
            out.append(text(gx, P1_TOP + P1_H + 16, label, 11, anchor="middle", fill="#999"))
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)

    # panel 1: cumulative stacked area
    out.append(text(ML, P1_TOP - 12, "Cumulative total tokens", 13, weight="bold", fill="#222"))
    for t in y1_ticks:
        out.append(f'<line x1="{ML}" y1="{y1(t):.1f}" x2="{ML + PW}" y2="{y1(t):.1f}" stroke="#eeeeee"/>')
        out.append(text(ML - 8, y1(t) + 4, fmt(t), 11, anchor="end", fill="#666"))
    xs = [x(dom0)] + [x(d + timedelta(days=1)) for d in days]
    for k in order:
        lo, hi = stacked[k]   # every band starts at 0 on the domain's left edge
        pts_hi = [(xs[0], y1(0))] + [(xs[i + 1], y1(v)) for i, v in enumerate(hi)]
        pts_lo = [(xs[i + 1], y1(v)) for i, v in enumerate(lo)][::-1] + [(xs[0], y1(0))]
        pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts_hi + pts_lo)
        out.append(f'<polygon points="{pts}" fill="{colour[k]}" fill-opacity="0.85" stroke="{colour[k]}" '
                   f'stroke-width="0.5"/>')
    out.append(f'<line x1="{ML}" y1="{P1_TOP + P1_H}" x2="{ML + PW}" y2="{P1_TOP + P1_H}" stroke="#999"/>')
    lx = x(last + timedelta(days=1))
    out.append(f'<circle cx="{lx:.1f}" cy="{y1(grand):.1f}" r="3" fill="#111"/>')
    out.append(text(lx - 6, y1(grand) - 8, f"{fmt(grand)} by {last.isoformat()}", 12, anchor="end",
                    weight="bold", fill="#111"))

    # panel 2: weekly stacked bars
    out.append(text(ML, P2_TOP - 12, "Total tokens per week (Mon-Sun, UTC)", 13, weight="bold", fill="#222"))
    for t in y2_ticks:
        out.append(f'<line x1="{ML}" y1="{y2(t):.1f}" x2="{ML + PW}" y2="{y2(t):.1f}" stroke="#eeeeee"/>')
        out.append(text(ML - 8, y2(t) + 4, fmt(t), 11, anchor="end", fill="#666"))
    bw = PW / len(weeks)
    for i, w in enumerate(weeks):
        acc = 0.0
        for k in order:
            v = weekly[k][i]
            if v <= 0:
                continue
            out.append(f'<rect x="{x(w) + bw * 0.12:.1f}" y="{y2(acc + v):.1f}" width="{bw * 0.76:.1f}" '
                       f'height="{y2(acc) - y2(acc + v):.1f}" fill="{colour[k]}" fill-opacity="0.85"/>')
            acc += v
    if last < dom1 - timedelta(days=1):   # current week still running
        out.append(text(x(weeks[-1]) + bw / 2, y2(week_tot[-1]) - 6, "partial", 10, anchor="middle",
                        fill="#888"))
    out.append(f'<line x1="{ML}" y1="{P2_TOP + P2_H}" x2="{ML + PW}" y2="{P2_TOP + P2_H}" stroke="#999"/>')

    # legend (top series first, matching the stack)
    lgx, lgy = ML + PW + 22, P1_TOP + 4
    out.append(text(lgx, lgy, by.capitalize(), 12, weight="bold", fill="#222"))
    for i, k in enumerate(reversed(order)):
        yy = lgy + 22 + i * 22
        out.append(f'<rect x="{lgx}" y="{yy - 10}" width="12" height="12" fill="{colour[k]}" fill-opacity="0.85"/>')
        out.append(text(lgx + 18, yy, k, 12, fill="#222"))
        out.append(text(W - 12, yy, fmt(totals[k]), 12, anchor="end", fill="#555"))
    yy = lgy + 22 + len(order) * 22 + 4
    out.append(f'<line x1="{lgx}" y1="{yy - 12}" x2="{W - 12}" y2="{yy - 12}" stroke="#ccc"/>')
    out.append(text(lgx + 18, yy + 2, "total", 12, weight="bold", fill="#111"))
    out.append(text(W - 12, yy + 2, fmt(grand), 12, anchor="end", weight="bold", fill="#111"))

    # footnotes
    pct = {h: placed.get(h, 0.0) / grand for h in ("single_day", "activity", "even")}
    newest = max((t for t in through.values() if t), default="")
    n = len(through)
    out.append(text(ML, H - 46, f"Data: {n} Hermes agent{'s' if n != 1 else ''}, through "
                                f"{newest[:10] or 'n/a'} (UTC).", 11, fill="#666"))
    out.append(text(ML, H - 30,
                    f"Day placement: {pct['single_day']:.0%} single-day rows, {pct['activity']:.0%} split by the "
                    f"session's assistant messages per day, {pct['even']:.0%} spread evenly over the row's span "
                    f"(no activity data).", 11, fill="#666"))
    out.append(text(ML, H - 14, f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC from Hermes "
                                f"usage records. Each model counts its own tokenizer.", 11, fill="#666"))
    out.append("</svg>")
    stats = {"total": grand, "first": first, "last": last, "placed": pct, "series": totals, "agents": agents}
    return "\n".join(out) + "\n", stats


def assert_shareable(svg: str, names) -> None:
    """Refuse to publish if a machine name (instance folder = hostname) made it into the image.

    Generic words the template itself uses (e.g. a host literally named "hermes") are not identifying
    and are skipped, so they can't block the pipeline with a false alarm.
    """
    low = svg.lower()
    leaks = sorted(n for n in names
                   if len(n) >= 3 and n.lower() not in GENERIC_NAMES and n.lower() in low)
    if leaks:
        raise SystemExit(f"usage.svg not written: it would show machine name(s) {leaks}")


def write_svg(base: Path = HERE, by: str = "model", out: Path | None = None) -> tuple[Path, dict]:
    usage, activity, through = load(base)
    svg, stats = render(usage, activity, through, by)
    assert_shareable(svg, through)
    out = out or base / "usage.svg"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(out)
    return out, stats


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--by", choices=("model", "instance"), default="model",
                    help="what the stacked colours split by (default: %(default)s)")
    ap.add_argument("--out", type=Path, help="output SVG (default: token-usage/usage.svg)")
    args = ap.parse_args()
    t = time.time()
    path, s = write_svg(HERE, args.by, args.out)
    p = s["placed"]
    print(f"{path}: {fmt(s['total'])} tokens {s['first']}..{s['last']} "
          f"(placement: single-day {p['single_day']:.0%}, activity {p['activity']:.0%}, "
          f"even {p['even']:.0%}) in {time.time() - t:.2f}s")
    for a, inst in s["agents"].items():   # stdout only, never in the image
        print(f"  {a} = {inst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
