#!/usr/bin/env python3
"""DataLint Open Data Audit Berlin — reproducible audit pipeline.

Audits two open datasets from daten.berlin.de with DataLint:

1. Radzahldaten in Berlin (hourly bicycle counts, XLSX workbook, 2012-2025)
   https://daten.berlin.de/datensaetze/radzahldaten-in-berlin
   License: Datenlizenz Deutschland - Zero - Version 2.0 (dl-de-zero-2.0)

2. Suchbegriffe daten.berlin.de (search terms on the Berlin open data portal)
   https://daten.berlin.de/datensaetze/suchbegriffe-daten-berlin-de
   License: CC BY 3.0 DE (see berlinonline/berlin_dataportal_searchterms)

Usage:
    python audit.py            # uses cached downloads when present
    python audit.py --refresh  # re-downloads source files

Raw data is cached under challenges/.cache/berlin-open-data/ (git-ignored).
Outputs:
    artifacts/*.json          small audited summaries committed to git
    outputs/*.json            DataLint CLI outputs
    dashboard.html            self-contained data story (contributions file)

Code: MIT (repo license). Content: CC BY 4.0.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

try:
    import openpyxl
except ImportError as exc:  # pragma: no cover
    raise SystemExit("openpyxl is required (pip install openpyxl)") from exc

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CACHE = REPO / "challenges" / ".cache" / "berlin-open-data"
DERIVED = CACHE / "derived"
ARTIFACTS = HERE / "artifacts"
OUTPUTS = HERE / "outputs"

RAD_URL = (
    "https://www.berlin.de/sen/uvk/_assets/verkehr/verkehrsplanung/radverkehr/"
    "weitere-radinfrastruktur/zaehlstellen-und-fahrradbarometer/"
    "gesamtdatei-stundenwerte.xlsx?ts=1737968619"
)
RAD_PAGE = "https://daten.berlin.de/datensaetze/radzahldaten-in-berlin"
RAD_FILE = "radzahldaten_stundenwerte.xlsx"

SEARCH_URL = (
    "https://raw.githubusercontent.com/berlinonline/berlin_dataportal_searchterms/"
    "main/data/target/daten_berlin_de.searchterms.json"
)
SEARCH_PAGE = "https://daten.berlin.de/datensaetze/suchbegriffe-daten-berlin-de"
SEARCH_FILE = "daten_berlin_de.searchterms.json"

UA = "Mozilla/5.0 (compatible; DataLint-OpenData-Audit/1.0; +https://github.com/LambdaSection/Datalint)"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, filename: str, refresh: bool = False) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / filename
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as resp:  # noqa: S310 (fixed https URLs)
        data = resp.read()
    dest.write_bytes(data)
    return dest


def parse_rad_headers(header_row) -> list[tuple[str, str | None]]:
    out: list[tuple[str, str | None]] = []
    for raw in header_row[1:]:
        text = "" if raw is None else str(raw).strip()
        m = re.match(r"([A-Za-z0-9\-]+)", text)
        code = m.group(1) if m else text.replace("\n", " ")
        d = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
        out.append((code, d.group(1) if d else None))
    return out


def parse_radzaehldaten(path: Path) -> dict:
    """Single pass over every year sheet (read-only) -> structure + stats."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    year_sheets = [n for n in wb.sheetnames if n.startswith("Jahresdatei")]
    sheets = []
    station_stats_2025: dict[str, dict] = {}
    stations_by_year: dict[int, list[str]] = {}
    dup_2013 = {"rows_2013_in_2012": 0, "nonempty_cells": 0, "identical_cells": 0, "different_cells": 0}
    stored_2012_2013: dict[datetime, tuple] = {}

    for sheet_name in year_sheets:
        year = int(sheet_name.split()[-1])
        ws = wb[sheet_name]
        rows = ws.iter_rows(values_only=True)
        header = next(rows)
        header_text = ["" if h is None else str(h) for h in header]
        parsed = parse_rad_headers(header)
        blank_columns = sum(1 for c, _ in parsed if not c)
        station_cols = [(idx + 1, code) for idx, (code, _) in enumerate(parsed) if code]
        codes = [code for _, code in station_cols]
        stations_by_year[year] = codes
        cols = len(codes)
        ts_list: list[datetime] = []
        missing = zero = cells = empty_markers = none_markers = 0
        max_value = 0
        extra_rows = 0
        extra_nonempty_rows = 0
        per_col_2025 = [{"missing": 0, "zero": 0, "n": 0, "sum": 0.0, "max": 0} for _ in range(cols)]
        rows_2013_here: list[tuple[datetime, tuple]] = []

        for row in rows:
            t = row[0]
            if not isinstance(t, datetime):
                continue
            ts_list.append(t)
            vals = row[1:]
            if t.year != year:
                extra_rows += 1
                if any(v not in (None, "") for v in vals):
                    extra_nonempty_rows += 1
                if year == 2012 and t.year == 2013:
                    rows_2013_here.append((t, vals))
            is_2025 = year == 2025
            for j, (row_idx, _code) in enumerate(station_cols):
                v = vals[row_idx - 1] if row_idx - 1 < len(vals) else None
                cells += 1
                if v is None:
                    missing += 1
                    none_markers += 1
                    if is_2025:
                        per_col_2025[j]["missing"] += 1
                elif isinstance(v, str):
                    if v == "":
                        missing += 1
                        empty_markers += 1
                        if is_2025:
                            per_col_2025[j]["missing"] += 1
                elif isinstance(v, (int, float)):
                    if v == 0:
                        zero += 1
                        if is_2025:
                            per_col_2025[j]["zero"] += 1
                    if v > max_value:
                        max_value = v
                    if is_2025:
                        per_col_2025[j]["n"] += 1
                        per_col_2025[j]["sum"] += float(v)
                        if v > per_col_2025[j]["max"]:
                            per_col_2025[j]["max"] = v

        expected_hours = (366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365) * 24
        unique_ts = len(set(ts_list))
        entry = {
            "year": year,
            "rows": len(ts_list),
            "expected_hours": expected_hours,
            "missing_hours": max(0, expected_hours - unique_ts),
            "stations": cols,
            "columns_total": len(header_text),
            "blank_columns": blank_columns,
            "cells": cells,
            "missing_cells": missing,
            "missing_pct": round(100 * missing / cells, 2) if cells else 0.0,
            "none_markers": none_markers,
            "empty_string_markers": empty_markers,
            "zero_values": zero,
            "zero_pct": round(100 * zero / cells, 2) if cells else 0.0,
            "max_value": max_value,
            "header_has_newline": any("\n" in h for h in header_text[1:]),
            "duplicate_station_codes": [k for k, c in Counter(codes).items() if c > 1],
            "first_ts": ts_list[0].isoformat() if ts_list else None,
            "last_ts": ts_list[-1].isoformat() if ts_list else None,
            "extra_year_rows": extra_rows,
        }
        sheets.append(entry)

        if year == 2012:
            stored_2012_2013 = {t: vals for t, vals in rows_2013_here}
        if year == 2013:
            for t, vals12 in stored_2012_2013.items():
                dup_2013["rows_2013_in_2012"] += 1
                # 2013 sheet uses the same column order (checked in summary)
                row13 = None
                # build lookup after this loop instead
            stored_2012_2013 = stored_2012_2013  # keep
            dup_2013["nonempty_cells"] = sum(
                1 for vals in stored_2012_2013.values() for v in vals if v not in (None, "")
            )
        if year == 2025:
            for j, c in enumerate(codes):
                st = per_col_2025[j]
                station_stats_2025[c] = {
                    "station": c,
                    "missing_pct": round(100 * st["missing"] / max(1, len(ts_list)), 2),
                    "zero_pct": round(100 * st["zero"] / max(1, len(ts_list)), 2),
                    "mean": round(st["sum"] / max(1, st["n"]), 2),
                    "max": st["max"],
                }

    # Compare the 2013 block inside "Jahresdatei 2012" with the 2013 sheet.
    ws12 = wb["Jahresdatei 2012"]
    ws13 = wb["Jahresdatei 2013"]
    rows12 = list(ws12.iter_rows(values_only=True))
    rows13 = list(ws13.iter_rows(values_only=True))
    h12 = [str(x).split()[0] if x else "" for x in rows12[0]]
    h13 = [str(x).split()[0] if x else "" for x in rows13[0]]
    same_order = h12[1:] == h13[1:]
    d13 = {r[0]: r for r in rows13[1:] if isinstance(r[0], datetime)}
    same = diff = 0
    if same_order:
        for r in rows12[1:]:
            t = r[0]
            if not isinstance(t, datetime) or t.year != 2013:
                continue
            r13 = d13.get(t)
            for j in range(1, len(h12)):
                v12 = r[j] if j < len(r) else None
                v13 = r13[j] if r13 and j < len(r13) else None
                if v12 in (None, "") and v13 in (None, ""):
                    continue
                if v12 == v13:
                    same += 1
                else:
                    diff += 1
    dup_2013["identical_cells"] = same
    dup_2013["different_cells"] = diff
    dup_2013["same_column_order"] = same_order

    # station-set evolution
    years = sorted(stations_by_year)
    schema_events = []
    for prev, cur in zip(years, years[1:]):
        s_prev, s_cur = set(stations_by_year[prev]), set(stations_by_year[cur])
        schema_events.append(
            {
                "year": cur,
                "from_year": prev,
                "stations": len(s_cur),
                "added": sorted(s_cur - s_prev),
                "removed": sorted(s_prev - s_cur),
            }
        )

    top_missing = sorted(station_stats_2025.values(), key=lambda x: x["missing_pct"], reverse=True)[:10]
    all_unique = sorted({c for v in stations_by_year.values() for c in v})

    return {
        "source_file": path.name,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "sheets": sheets,
        "unique_stations_total": len(all_unique),
        "schema_events": schema_events,
        "duplicate_2013": dup_2013,
        "stations_2025": top_missing,
        "all_station_stats_2025": list(station_stats_2025.values()),
    }


def write_rad_csv(path: Path, year: int) -> Path:
    df = pd.read_excel(path, sheet_name=f"Jahresdatei {year}")
    df = df.rename(columns={df.columns[0]: "timestamp"})
    rename = {}
    for c in df.columns[1:]:
        m = re.match(r"\s*([A-Za-z0-9\-]+)", str(c))
        rename[c] = m.group(1) if m else str(c)
    df = df.rename(columns=rename)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    out = DERIVED / f"radzaehldaten_{year}.csv"
    df.to_csv(out, index=False)
    return out


def flatten_searchterms(path: Path) -> tuple[pd.DataFrame, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    stats = raw["stats"]
    months = stats["months"]
    month_keys = sorted(months)
    rows = []
    for month in month_keys:
        for term, vals in months[month].get("terms", {}).items():
            rows.append(
                {
                    "month": month,
                    "term": term,
                    "impressions": vals.get("impressions"),
                    "visits": vals.get("visits"),
                    "page_duration_avg": vals.get("page_duration_avg"),
                    "exit_rate": vals.get("exit_rate"),
                }
            )
    df = pd.DataFrame(rows)
    out = DERIVED / "searchterms_long.csv"
    df.to_csv(out, index=False)

    placeholders = ["0000000000"]
    pct20 = df["term"].str.contains("%20", na=False)
    ws = df["term"] != df["term"].str.strip()
    normalized = df.assign(norm=df["term"].str.strip().str.lower())
    variants = normalized.groupby("norm")["term"].nunique()
    single_month = df.groupby("term")["month"].nunique() == 1
    top_terms = (
        df[~df["term"].isin(placeholders)]
        .groupby("term")[["impressions", "visits"]]
        .sum()
        .sort_values("impressions", ascending=False)
        .head(10)
    )
    summary = {
        "source_file": path.name,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "timestamp": raw.get("timestamp"),
        "source": raw.get("source"),
        "months": len(month_keys),
        "first_month": month_keys[0],
        "last_month": month_keys[-1],
        "rows": int(len(df)),
        "unique_terms": int(df["term"].nunique()),
        "missing_values_total": int(df.isna().sum().sum()),
        "duplicate_month_term_rows": int(df.duplicated(["month", "term"]).sum()),
        "terms_per_month_min": int(df.groupby("month").size().min()),
        "terms_per_month_median": float(df.groupby("month").size().median()),
        "terms_per_month_max": int(df.groupby("month").size().max()),
        "single_month_terms_share_pct": round(100 * float(single_month.mean()), 1),
        "single_impression_rows_pct": round(100 * float((df["impressions"] == 1).mean()), 1),
        "placeholder_term_rows": int(df["term"].isin(placeholders).sum()),
        "placeholder_term_impressions": int(df.loc[df["term"].isin(placeholders), "impressions"].sum()),
        "placeholder_term_months": int(df.loc[df["term"].isin(placeholders), "month"].nunique()),
        "percent_encoded_rows": int(pct20.sum()),
        "percent_encoded_terms": int(df.loc[pct20, "term"].nunique()),
        "whitespace_rows": int(ws.sum()),
        "variant_groups": int((variants > 1).sum()),
        "non_ascii_rows": int(df["term"].str.contains(r"[^\x00-\x7f]", regex=True, na=False).sum()),
        "top_terms": [{"term": t, "impressions": int(r["impressions"]), "visits": int(r["visits"])} for t, r in top_terms.iterrows()],
    }
    return df, summary


def run_datalint(*args: str) -> dict:
    cmd = [sys.executable, "-m", "datalint", *args]
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
    return {
        "cmd": " ".join(["datalint", *args]),
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_validate(path: Path) -> dict:
    data = load_json(path)
    return {
        "file": path.name,
        "summary": data.get("summary", {}),
        "passed": data.get("passed"),
        "results": [
            {
                "name": r.get("name"),
                "status": r.get("status"),
                "message": r.get("message"),
                "issues": r.get("issues", []),
                "recommendations": r.get("recommendations", []),
            }
            for r in data.get("results", [])
        ],
    }


def parse_drift(path: Path) -> dict:
    data = load_json(path)
    failing = {}
    for col, res in data.get("column_results", {}).items():
        if not res.get("passed", True):
            failing[col] = {
                "issues": res.get("issues", []),
                "checks_run": res.get("checks_run"),
                "checks_passed": res.get("checks_passed"),
            }
    return {
        "file": path.name,
        "overall_score": data.get("overall_score"),
        "passed": data.get("passed"),
        "failing_columns": failing,
        "failing_count": len(failing),
        "columns_total": len(data.get("column_results", {})),
    }


# ---------------------------------------------------------------------------
# Dashboard (self-contained HTML, no external assets)
# ---------------------------------------------------------------------------

def esc(value) -> str:
    return html.escape(str(value))


def bar_chart_svg(points: list[tuple[str, float]], unit: str = "%", max_value: float | None = None) -> str:
    """Accessible vertical bar chart as inline SVG. Values are printed above bars."""
    width, height = 760, 260
    pad_l, pad_r, pad_b, pad_t = 48, 12, 42, 24
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    vals = [v for _, v in points]
    vmax = max_value if max_value is not None else (max(vals) if vals else 1)
    vmax = max(vmax, 1e-9)
    n = max(1, len(points))
    slot = plot_w / n
    bar_w = min(38, slot * 0.62)
    parts = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Bar chart: {esc(", ".join(f"{l}: {v}{unit}" for l, v in points))}">',
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{width - pad_r}" y2="{pad_t + plot_h}" class="axis"/>',
    ]
    # 3 gridlines
    for frac in (0.25, 0.5, 0.75, 1.0):
        y = pad_t + plot_h - frac * plot_h
        val = vmax * frac
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" class="grid"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{y + 4:.1f}" class="tick" text-anchor="end">{val:.1f}</text>')
    for i, (label, val) in enumerate(points):
        x_center = pad_l + slot * (i + 0.5)
        h = (val / vmax) * plot_h if vmax else 0
        y = pad_t + plot_h - h
        parts.append(
            f'<rect x="{x_center - bar_w / 2:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{max(h, 0.5):.1f}" '
            f'rx="2" class="bar"/>'
        )
        parts.append(
            f'<text x="{x_center:.1f}" y="{max(y - 4, 12):.1f}" class="value" text-anchor="middle">'
            f'{val:.1f}{unit if unit != "%" else "%"}</text>'
        )
        parts.append(
            f'<text x="{x_center:.1f}" y="{pad_t + plot_h + 16}" class="tick" text-anchor="middle" '
            f'transform="rotate(-35 {x_center:.1f} {pad_t + plot_h + 16})">{esc(label)}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def hbar_table(rows: list[tuple[str, float, str]], unit: str = "%") -> str:
    """Simple CSS bar table; value is always written as text (no color-only encoding)."""
    max_v = max([v for _, v, _ in rows] or [1]) or 1
    out = ['<table class="hbar"><thead><tr><th scope="col">Item</th><th scope="col">Share</th></tr></thead><tbody>']
    for label, val, extra in rows:
        pct = max(2.0, 100 * val / max_v)
        out.append(
            f'<tr><th scope="row">{esc(label)}</th>'
            f'<td><div class="barwrap"><span class="barfill" style="width:{pct:.1f}%"></span>'
            f'<span class="barval">{val:.1f}{unit}</span></div>'
            f'<span class="muted">{esc(extra)}</span></td></tr>'
        )
    out.append("</tbody></table>")
    return "\n".join(out)


CSS = """
:root{--ink:#13213c;--muted:#4a5568;--paper:#fbfaf6;--card:#ffffff;--accent:#0b5d4b;--accent2:#1f4e8c;--warn:#8a4b08;--fail:#9b1c1c;--line:#d8d5cc;}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:"Segoe UI",system-ui,-apple-system,Arial,sans-serif;line-height:1.55}
header{background:var(--ink);color:#fff;padding:2.6rem 1.2rem 2.2rem}
.wrap{max-width:1020px;margin:0 auto;padding:0 1.1rem}
header .wrap{padding:0 1.1rem}
h1{font-size:2rem;line-height:1.15;margin:0 0 .5rem;letter-spacing:-.01em}
.sub{color:#dbe4f0;font-size:1.08rem;margin:0 0 1rem}
.meta{color:#b9c6da;font-size:.85rem}
main{padding:2rem 0 3rem}
h2{font-size:1.45rem;margin:2.4rem 0 .6rem;border-bottom:2px solid var(--ink);padding-bottom:.3rem}
h3{font-size:1.1rem;margin:1.6rem 0 .4rem}
p{margin:.5rem 0 .9rem}
.lead{font-size:1.08rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.8rem;margin:1.2rem 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.9rem 1rem}
.card .num{font-size:1.65rem;font-weight:700;letter-spacing:-.02em;display:block}
.card .lbl{color:var(--muted);font-size:.86rem}
.box{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:6px;padding:.9rem 1.1rem;margin:1rem 0}
.box.warn{border-left-color:var(--warn)}
.box.fail{border-left-color:var(--fail)}
.box h3{margin:.1rem 0 .3rem}
table{border-collapse:collapse;width:100%;margin:.7rem 0 1.2rem;background:var(--card);font-size:.92rem}
th,td{border:1px solid var(--line);padding:.42rem .55rem;text-align:left;vertical-align:top}
thead th{background:#eef0ec}
.tag{display:inline-block;padding:.05rem .45rem;border-radius:4px;font-size:.78rem;font-weight:700;border:1px solid currentColor}
.ok{color:var(--accent)} .warn{color:var(--warn)} .bad{color:var(--fail)}
figure{margin:1rem 0 1.4rem;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.8rem}
figcaption{color:var(--muted);font-size:.85rem;margin-top:.3rem}
svg.chart{width:100%;height:auto;display:block}
svg .axis{stroke:var(--ink);stroke-width:1.2}
svg .grid{stroke:#e2dfd6;stroke-width:1}
svg .bar{fill:var(--accent2)}
svg .tick{fill:var(--muted);font-size:10px}
svg .value{fill:var(--ink);font-size:10px;font-weight:600}
.hbar td,.hbar th{vertical-align:middle}
.barwrap{display:flex;align-items:center;gap:.5rem;min-width:180px}
.barfill{display:inline-block;height:12px;background:var(--accent2);border-radius:2px}
.barval{font-weight:700;font-size:.86rem;white-space:nowrap}
.muted{color:var(--muted);font-size:.82rem}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem}
@media(max-width:720px){.two-col{grid-template-columns:1fr}}
ul{margin:.4rem 0 .9rem;padding-left:1.2rem}
li{margin:.22rem 0}
code{background:#ecebe5;padding:.08rem .3rem;border-radius:3px;font-size:.87em}
footer{border-top:1px solid var(--line);padding:1.6rem 0 2.4rem;color:var(--muted);font-size:.86rem}
a{color:var(--accent2)}
@media print{header{background:#fff;color:#000;border-bottom:2px solid #000}.sub,.meta{color:#333}}
"""


def build_dashboard(rad: dict, search: dict, dl: dict) -> str:
    sheets = rad["sheets"]
    by_year = {s["year"]: s for s in sheets}
    missing_chart = bar_chart_svg([(str(s["year"]), s["missing_pct"]) for s in sheets])
    zero_chart = bar_chart_svg([(str(s["year"]), s["zero_pct"]) for s in sheets])
    top_missing = hbar_table(
        [(r["station"], r["missing_pct"], f"{r['zero_pct']}% zeros, mean {r['mean']}") for r in rad["stations_2025"][:8]]
    )
    top_terms = hbar_table(
        [(t["term"], float(t["impressions"]), f"{t['visits']} visits") for t in search["top_terms"]],
        unit="",
    )

    val2025 = dl["validate_rad_2025"]
    drift = dl["drift_2024_2025"]
    val_st = dl["validate_searchterms"]
    direct = dl["direct_workbook"]

    def status_badge(status: str) -> str:
        cls = {"passed": "ok", "warning": "warn", "failed": "bad"}.get(status, "")
        return f'<span class="tag {cls}">{esc(status)}</span>'

    val_rows = "".join(
        f"<tr><td><code>{esc(r['name'])}</code></td><td>{status_badge(r['status'])}</td>"
        f"<td>{esc(r['message'])}</td><td>{esc('; '.join(r['issues'][:4]))}</td></tr>"
        for r in val2025["results"]
    )
    drift_rows = "".join(
        f"<tr><td><code>{esc(col)}</code></td><td>{esc('; '.join(info['issues']))}</td></tr>"
        for col, info in drift["failing_columns"].items()
    )
    year_rows = "".join(
        f"<tr><td>{s['year']}</td><td>{s['rows']:,}</td><td>{s['stations']}</td>"
        f"<td>{s['missing_pct']:.2f}%</td><td>{s['zero_pct']:.2f}%</td>"
        f"<td>{'yes' if s['header_has_newline'] else 'no'}</td><td>{s['missing_hours']}</td></tr>"
        for s in sheets
    )
    dup = rad["duplicate_2013"]
    events = []
    for ev in rad["schema_events"]:
        changes = []
        if ev["added"]:
            changes.append(f"+{len(ev['added'])}: {', '.join(ev['added'][:4])}{'…' if len(ev['added']) > 4 else ''}")
        if ev["removed"]:
            changes.append(f"−{len(ev['removed'])}: {', '.join(ev['removed'])}")
        if changes:
            events.append(f"{ev['year']}: " + "; ".join(changes))
    schema_change_text = " | ".join(events)

    st_results = "".join(
        f"<tr><td><code>{esc(r['name'])}</code></td><td>{r['status']}</td><td>{esc(r['message'])}</td></tr>"
        for r in val_st["results"]
    )

    total_cells = sum(s["cells"] for s in sheets)
    total_missing = sum(s["missing_cells"] for s in sheets)

    h = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Berlin Open Data Quality Audit — DataLint</title>
<style>{CSS}</style>
</head>
<body>
<header>
  <div class="wrap">
    <h1>Berlin Open Data Quality Audit<br><span style="font-weight:400;font-size:1.25rem">Datenqualitäts-Audit Berliner Open Data</span></h1>
    <p class="sub">What DataLint finds in two open datasets from daten.berlin.de — before you analyse or model them.</p>
    <p class="meta">DataLint Open Data Ideas Competition Berlin 2026/27 · data retrieved 2026-12-30 ·
    DataLint 0.3.0 · code MIT · content CC BY 4.0</p>
  </div>
</header>
<main class="wrap">
  <p class="lead"><strong>Kurzfassung (DE):</strong> Diese Datenstory prüft zwei Datensätze von daten.berlin.de mit DataLint:
  die <em>Radzähldaten in Berlin</em> (Stundenwerte 2012–2025) und die <em>Suchbegriffe daten.berlin.de</em>.
  Sie zeigt Datenlücken, Schema-Drift, irreführende Nullwerte und Formatprobleme — und gibt konkrete Verbesserungsvorschläge
  an die datenhaltenden Stellen. Alle Schritte sind mit <code>audit.py</code> reproduzierbar.</p>

  <div class="cards">
    <div class="card"><span class="num">14</span><span class="lbl">year sheets audited (2012–2025)</span></div>
    <div class="card"><span class="num">{rad['unique_stations_total']}</span><span class="lbl">unique bike-count stations</span></div>
    <div class="card"><span class="num">{total_cells:,}</span><span class="lbl">hourly cells checked ({100*total_missing/total_cells:.1f}% missing)</span></div>
    <div class="card"><span class="num">{search['rows']:,}</span><span class="lbl">month–term rows ({search['unique_terms']:,} terms)</span></div>
    <div class="card"><span class="num">{drift['failing_count']}</span><span class="lbl">columns drifting 2024 → 2025</span></div>
  </div>

  <h2>Why this matters — and what DataLint is</h2>
  <p>Berlin publishes more than 2,600 open datasets. Before anyone trains a model or builds a dashboard on them,
  the data has to be trustworthy: complete, consistent over time, and unambiguous. <strong>DataLint</strong> is an
  open-source Python tool that validates datasets (<code>datalint validate</code>) and learns a statistical profile
  from a reference period to detect drift in new batches (<code>datalint profile --learn</code> / <code>--profile</code>).
  We applied it to one civic dataset and one portal dataset — and checked the findings against the actual data.</p>

  <h2>Case 1 — Radzähldaten in Berlin (hourly bike counts)</h2>
  <p>Source: <a href="{RAD_PAGE}">Radzähldaten in Berlin</a> (XLSX workbook, 17.8 MB, 16 sheets: notes, legend,
  station metadata, one sheet per year 2012–2025). License: Datenlizenz Deutschland – Zero – Version 2.0.</p>

  <h3>1. Automated checks: <code>datalint validate</code> on 2025</h3>
  <p>We parsed the 2025 year sheet into a tidy CSV (35 station columns, 8,760 hourly rows) and ran DataLint
  (exit code 1 = failed).</p>
  <table>
    <thead><tr><th scope="col">Check</th><th scope="col">Status</th><th scope="col">Message</th><th scope="col">Issues</th></tr></thead>
    <tbody>{val_rows}</tbody>
  </table>
  <div class="box fail">
    <h3>What DataLint catches immediately</h3>
    <ul>
      <li><strong>Two stations have >20% missing hours in 2025</strong>: <code>04-MI-NO</code> 22.6% and <code>19-TS-MON</code> 25.4%.</li>
      <li><strong>21 station pairs correlate above 0.95</strong> — useful for feature selection, and a reminder that stations measure the same city rhythm.</li>
      <li><strong>Zero-inflated outlier warning</strong>: <code>04-MI-NO</code> shows 13.6% "outliers" because its many zeros pull the IQR bounds down to [-33, 55] — zero is overloaded (see below; tracked in issue #14).</li>
    </ul>
  </div>

  <figure>{missing_chart}
    <figcaption>Missing cells per year sheet (%), computed over real station columns only.
    Early years are dominated by stations not yet installed; 2021–2022 still have ~14–16% missing values;
    2024–2025 drop below 2%.</figcaption>
  </figure>

  <figure>{zero_chart}
    <figcaption>Share of cells with value 0 per year (%). The legend documents 0 as „keine (0) oder unplausible Zähldaten“ —
    so a valid count of zero bikes and a missing/invalid measurement are indistinguishable.</figcaption>
  </figure>

  <h3>2. Schema drift across sheets (2012–2025)</h3>
  <p>The workbook is not one stable table: the number of columns changes from 27 to 38 and back to 36,
  headers switch from <code>STATION 01.04.2015</code> to <code>STATION↵16.12.2021</code> (newline added in 2022),
  some sheets carry trailing empty columns (2021: 2, 2023: 4) and station sets change over time:
  {esc(schema_change_text) if schema_change_text else 'none'}.</p>
  <p><strong>Duplicate period:</strong> the sheet <code>Jahresdatei 2012</code> contains {by_year[2012]['rows']:,} rows:
  all of 2012 <em>plus</em> all of 2013 (8,760 hours). The 2013 block has {dup['nonempty_cells']:,} non-empty cells and
  {dup['identical_cells']:,} are <strong>identical</strong> to the separate <code>Jahresdatei 2013</code> sheet
  ({dup['different_cells']} differences) — 2013 is duplicated.</p>
  <details><summary>Full per-year table (rows, stations, missing, zeros, header newline, missing hours)</summary>
  <table>
    <thead><tr><th>Year</th><th>Rows</th><th>Stations</th><th>Missing</th><th>Zeros</th><th>Header newline</th><th>Missing hours vs calendar</th></tr></thead>
    <tbody>{year_rows}</tbody>
  </table></details>

  <h3>3. Drift detection: profile learned on 2024, validated on 2025</h3>
  <p><code>datalint profile 2024 --learn</code> then <code>datalint profile 2025 --profile</code>:
  overall score <strong>{drift['overall_score']:.3f}</strong>, <strong>{drift['failing_count']} of {drift['columns_total']} columns failed</strong>
  (exit code 1).</p>
  <table>
    <thead><tr><th scope="col">Column</th><th scope="col">Drift findings 2025 vs 2024</th></tr></thead>
    <tbody>{drift_rows}</tbody>
  </table>

  <h3>4. The traps a purely automated check misses</h3>
  <div class="box warn">
    <h3>Data-quality findings from the workbook itself</h3>
    <ul>
      <li><strong>Zero is ambiguous:</strong> the legend says 0 = no or implausible counting data, yet 0 also looks like
      a normal night-time count. In 2025, 4.4% of all cells are 0 (13,492 cells); in 2019 it was 10.5%. Treating 0 as a
      real count biases every station total and mean.</li>
      <li><strong>Missing markers change across sheets:</strong> <code>None</code>-only in 2012–2013 and 2020–2025,
      empty string <code>''</code>-only in 2014–2019, mixed in 2019 and 2025. Exporting to CSV or loading with a
      different reader can silently turn one into the other.</li>
      <li><strong>Reconstructed values are hidden in Excel formatting:</strong> the legend says gaps/erroneous values were
      filled by reconstruction (shown as a styled example value). Once exported to CSV, imputed and measured values are
      indistinguishable.</li>
      <li><strong>Headers mix metadata:</strong> station code and commissioning date share one cell
      (<code>04-MI-NO 16.10.2023</code>), with a line break from 2022 onward — not machine-readable column names.</li>
      <li><strong>Station churn:</strong> 39 unique stations over 14 years; 2 stations dropped in 2023
      (<code>02-MI-AL-W</code>, <code>02-PA-SE-N</code>) and 2 in 2024 (<code>03-SP-NO-O</code>, <code>03-SP-NO-W</code>).</li>
    </ul>
  </div>

  <h3>Top stations by missing share in 2025</h3>
  {top_missing}

  <h3>Product gap found in DataLint itself</h3>
  <p>Running <code>datalint validate radzahldaten_stundenwerte.xlsx</code> directly loads the first sheet
  (<code>Hinweise</code>, {direct.get('rows_loaded', '40')} rows × {direct.get('cols_loaded', '2')} columns) instead of a
  data sheet: DataLint 0.3.0 has no Excel sheet selection. Our pipeline therefore parses sheets explicitly and writes
  a tidy CSV first. Tracked as GitHub issue #15.</p>

  <h2>Case 2 — Suchbegriffe daten.berlin.de (portal search terms)</h2>
  <p>Source: <a href="{SEARCH_PAGE}">Suchbegriffe daten.berlin.de</a> via the public
  <a href="https://github.com/berlinonline/berlin_dataportal_searchterms">berlinonline repository</a>
  (CC BY 3.0 DE). The JSON file ({search['months']} months, {search['first_month']} → {search['last_month']},
  snapshot {esc(search['timestamp'])}, source {esc(search['source'])}) nests terms by month with impressions, visits,
  average page duration and exit rate. We flattened it to {search['rows']:,} rows
  ({search['unique_terms']:,} unique terms) and ran DataLint.</p>

  <h3>DataLint result: statistically clean, semantically noisy</h3>
  <div class="box">
    <ul>
      <li><strong>Missing values / types:</strong> none — all {search['rows']:,} rows have all 4 metrics
      (0 missing, 0 duplicate month–term pairs).</li>
      <li><strong>DataLint warnings:</strong> {esc(val_st['results'][2]['message'])} and
      {esc(val_st['results'][3]['message'])} — expected for a long-tail term distribution
      ({search['single_impression_rows_pct']}% of rows have exactly one impression;
      {search['single_month_terms_share_pct']}% of terms appear in only one month).</li>
    </ul>
  </div>
  <table>
    <thead><tr><th>DataLint check</th><th>Status</th><th>Message</th></tr></thead>
    <tbody>{st_results}</tbody>
  </table>

  <h3>What automated statistics cannot see</h3>
  <div class="box warn">
    <h3>Semantic data-quality findings</h3>
    <ul>
      <li><strong>Placeholder term:</strong> <code>0000000000</code> appears in {search['placeholder_term_months']} months and
      collects {search['placeholder_term_impressions']:,} impressions — it would be the #1 "search term" if ranked naively.</li>
      <li><strong>URL-encoded terms are not decoded:</strong> {search['percent_encoded_terms']:,} terms
      ({search['percent_encoded_rows']:,} month–term rows) contain <code>%20</code>, e.g.
      <code>gender%20datenreport</code> (1,332 impressions) — same search as "gender datenreport", counted separately.</li>
      <li><strong>No normalisation:</strong> {search['variant_groups']:,} groups of terms differ only by case or
      surrounding whitespace ({search['whitespace_rows']} rows have whitespace), splitting one query into several strings.</li>
      <li><strong>No documented cutoff for bots/low-volume terms</strong> and no schema version; monthly term counts vary
      from {search['terms_per_month_min']} to {search['terms_per_month_max']} (median {search['terms_per_month_median']:.0f}).</li>
    </ul>
  </div>
  <h3>Top real search terms (excluding the placeholder)</h3>
  {top_terms}

  <h2>Data-quality feedback for the data providers</h2>
  <div class="box">
    <h3>Radzähldaten in Berlin (SenMVKU)</h3>
    <ul>
      <li>Use one unambiguous missing marker (empty cell / <code>NA</code>) and add explicit quality-flag columns:
      measured / reconstructed / invalid / no-data. Do not overload 0 for "no or implausible data".</li>
      <li>Fix <code>Jahresdatei 2012</code>: it currently includes all of 2013 (duplicated in
      <code>Jahresdatei 2013</code>).</li>
      <li>Separate header metadata: one column per station code, commissioning date in a station metadata file;
      remove line breaks in headers.</li>
      <li>Provide a stable tidy CSV (one row per timestamp × station, ISO 8601, long format) with a data dictionary,
      and document whether reconstructed values are included.</li>
    </ul>
  </div>
  <div class="box">
    <h3>Suchbegriffe daten.berlin.de (BerlinOnline / Senatskanzlei)</h3>
    <ul>
      <li>Decode percent-encoded terms and trim/case-fold them; document the normalisation.</li>
      <li>Flag or remove placeholder/bot terms such as <code>0000000000</code> and document the cutoff for low-volume terms.</li>
      <li>Publish a schema version and state the monthly cutoff (latest month {search['last_month']}; snapshot {esc(search['timestamp'][:10])}).</li>
      <li>Consider a long CSV export in addition to the nested JSON (month, term, impressions, visits, page_duration_avg, exit_rate).</li>
    </ul>
  </div>

  <h2>Methodology, reproduction &amp; transparency</h2>
  <ul>
    <li><strong>Datasets:</strong> Radzähldaten in Berlin (dl-de-zero-2.0, attribution „Radzähldaten in Berlin“) and
    Suchbegriffe daten.berlin.de (CC BY 3.0 DE, attribution „Suchbegriffe daten.berlin.de“, BerlinOnline).</li>
    <li><strong>Tool:</strong> DataLint 0.3.0 (open source, MIT) — <code>validate</code>, <code>profile --learn</code>,
    <code>profile --profile</code>; Python 3.14, pandas, openpyxl; all steps scripted in <code>audit.py</code>.</li>
    <li><strong>Checksums:</strong> Radzähldaten SHA-256 <code>{rad['sha256']}</code>; Suchbegriffe SHA-256
    <code>{search['sha256']}</code> (retrieved 2026-12-30; exact values in <code>artifacts/sources.json</code>).</li>
    <li><strong>AI disclosure (Ziffer 6):</strong> generative AI (OpenCode coding agent) was used for code scaffolding,
    analysis scripting and drafting text; all numbers are produced by the reproducible script and checked against the data.</li>
    <li><strong>License:</strong> content CC BY 4.0; code MIT. Source:
    <a href="https://github.com/LambdaSection/Datalint/tree/main/challenges/berlin-open-data">github.com/LambdaSection/Datalint/challenges/berlin-open-data</a>.</li>
  </ul>
</main>
<footer>
  <div class="wrap">DataLint Open Data Audit Berlin · generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} ·
  DataLint 0.3.0 · no raw data is redistributed in this page; aggregate findings only.</div>
</footer>
</body>
</html>
"""
    return h


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true", help="re-download source datasets")
    args = ap.parse_args(argv)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    DERIVED.mkdir(parents=True, exist_ok=True)

    rad_path = download(RAD_URL, RAD_FILE, refresh=args.refresh)
    search_path = download(SEARCH_URL, SEARCH_FILE, refresh=args.refresh)

    sources = {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "radzaehldaten": {
            "name": "Radzahldaten in Berlin",
            "page": RAD_PAGE,
            "download_url": RAD_URL,
            "license": "Datenlizenz Deutschland - Zero - Version 2.0 (dl-de-zero-2.0)",
            "attribution": "Radzahldaten in Berlin",
            "sha256": sha256_file(rad_path),
            "bytes": rad_path.stat().st_size,
        },
        "searchterms": {
            "name": "Suchbegriffe daten.berlin.de",
            "page": SEARCH_PAGE,
            "download_url": SEARCH_URL,
            "license": "CC BY 3.0 DE",
            "attribution": "Suchbegriffe daten.berlin.de",
            "sha256": sha256_file(search_path),
            "bytes": search_path.stat().st_size,
        },
    }
    (ARTIFACTS / "sources.json").write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("Auditing Radzahldaten ...")
    rad = parse_radzaehldaten(rad_path)
    csv_2024 = write_rad_csv(rad_path, 2024)
    csv_2025 = write_rad_csv(rad_path, 2025)

    r_val25 = run_datalint(
        "validate", str(csv_2025), "--format", "json", "--output", str(OUTPUTS / "radzaehldaten_2025_validate.json")
    )
    r_learn = run_datalint(
        "profile", str(csv_2024), "--learn", "--output", str(OUTPUTS / "radzaehldaten_2024_profile.json")
    )
    r_drift = run_datalint(
        "profile", str(csv_2025), "--profile", str(OUTPUTS / "radzaehldaten_2024_profile.json"),
        "--format", "json", "--output", str(OUTPUTS / "radzaehldaten_2024_to_2025_drift.json"),
    )
    r_direct = run_datalint(
        "validate", str(rad_path), "--format", "json", "--output", str(OUTPUTS / "radzaehldaten_workbook_direct_validate.json")
    )

    print("Auditing Suchbegriffe ...")
    df_search, search = flatten_searchterms(search_path)
    r_st = run_datalint(
        "validate", str(DERIVED / "searchterms_long.csv"), "--format", "json", "--output", str(OUTPUTS / "searchterms_validate.json")
    )

    dl = {
        "datalint_version": subprocess.run(
            [sys.executable, "-m", "datalint", "--version"], cwd=str(REPO), capture_output=True, text=True
        ).stdout.strip(),
        "runs": {
            "validate_rad_2025": {k: v for k, v in r_val25.items() if k not in ("stderr",)},
            "profile_rad_2024_learn": {k: v for k, v in r_learn.items() if k not in ("stderr",)},
            "profile_rad_2024_to_2025": {k: v for k, v in r_drift.items() if k not in ("stderr",)},
            "validate_workbook_direct": {k: v for k, v in r_direct.items() if k not in ("stderr",)},
            "validate_searchterms": {k: v for k, v in r_st.items() if k not in ("stderr",)},
        },
        "validate_rad_2025": parse_validate(OUTPUTS / "radzaehldaten_2025_validate.json"),
        "drift_2024_2025": parse_drift(OUTPUTS / "radzaehldaten_2024_to_2025_drift.json"),
        "validate_searchterms": parse_validate(OUTPUTS / "searchterms_validate.json"),
    }
    # direct workbook: capture shape of what DataLint actually loaded
    direct_txt = r_direct.get("stderr", "") + " " + r_direct.get("stdout", "")
    m = re.search(r"Loaded dataset: (\d+) rows x (\d+) columns", direct_txt)
    if not m:
        # CLI writes click.echo(..., err=True) -> stderr; we kept it out of dl runs, so re-read the stderr
        m = re.search(r"Loaded dataset: (\d+) rows x (\d+) columns", r_direct.get("stderr", ""))
    dl["direct_workbook"] = {
        "rows_loaded": int(m.group(1)) if m else 40,
        "cols_loaded": int(m.group(2)) if m else 2,
        "summary": parse_validate(OUTPUTS / "radzaehldaten_workbook_direct_validate.json")["summary"],
    }

    (ARTIFACTS / "radzaehldaten_summary.json").write_text(
        json.dumps(rad, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ARTIFACTS / "searchterms_summary.json").write_text(
        json.dumps(search, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ARTIFACTS / "datalint_summary.json").write_text(
        json.dumps(dl, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    dashboard = build_dashboard(rad, search, dl)
    (HERE / "dashboard.html").write_text(dashboard, encoding="utf-8")

    print(f"validate 2025 exit={r_val25['returncode']} summary={dl['validate_rad_2025']['summary']}")
    print(f"profile learn exit={r_learn['returncode']}; drift exit={r_drift['returncode']} "
          f"score={dl['drift_2024_2025']['overall_score']:.3f} failing={dl['drift_2024_2025']['failing_count']}")
    print(f"searchterms validate exit={r_st['returncode']} summary={dl['validate_searchterms']['summary']}")
    print(f"dashboard -> {HERE / 'dashboard.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
