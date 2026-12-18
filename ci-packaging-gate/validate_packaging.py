#!/usr/bin/env python3
"""Unified EU PPWR Art. 24 + US 2027 UPS/FedEx 50-lb AHS-Dim CI Packaging Gate.

Zero-dependency Python 3.9+ validator for e-commerce, 3PL, and WMS SKU-to-box
mapping CSVs. Runs 100% offline by default (exact integer math); pass --live
to enrich US/EU rows with live carrier quotes from https://packopt.xyz/mcp.

Exit codes:
  0  All checks passed (or --strict not set)
  1  One or more EU PPWR (>50% void) or US 2027 AHS-Dim violations under --strict

Usage:
  python3 validate_packaging.py sample_catalog.csv --check-eu-ppwr --check-us-ahs --markdown
  python3 validate_packaging.py sample_catalog.csv --check-eu-ppwr --check-us-ahs --live --strict
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

MCP_URL = "https://packopt.xyz/mcp"


def live_carrier_spread(outer_l_mm: int, outer_w_mm: int, outer_h_mm: int, gross_weight_g: int, region: str) -> str:
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "compare_carrier_dim",
            "arguments": {
                "outer_l_mm": outer_l_mm,
                "outer_w_mm": outer_w_mm,
                "outer_h_mm": outer_h_mm,
                "gross_weight_g": gross_weight_g,
                "region": "eu" if region == "eu" else "us",
                "zone": 2 if region == "eu" else 5,
            },
        },
    }
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        rpc = json.loads(resp.read().decode("utf-8"))
    if rpc["result"].get("isError"):
        return "API error"
    data = json.loads(rpc["result"]["content"][0]["text"])
    quotes = data.get("quotes") or []
    if not quotes:
        return "-"
    best = min(quotes, key=lambda q: q["shipping_cents"])
    worst = max(quotes, key=lambda q: q["shipping_cents"])
    sym = "€" if best.get("currency") == "EUR" else "$"
    return f"{best['carrier_name']} {sym}{best['shipping_cents']/100:.2f} (spread {sym}{(worst['shipping_cents']-best['shipping_cents'])/100:.2f})"


def check_row(row: dict[str, str], check_eu: bool, check_us: bool, live: bool) -> dict:
    sku = row["sku"].strip()
    region = row["region"].strip().lower()
    il, iw, ih = int(row["item_l_mm"]), int(row["item_w_mm"]), int(row["item_h_mm"])
    qty = int(row["qty"])
    bl, bw, bh = int(row["box_inner_l_mm"]), int(row["box_inner_w_mm"]), int(row["box_inner_h_mm"])
    ol, ow, oh = int(row["box_outer_l_mm"]), int(row["box_outer_w_mm"]), int(row["box_outer_h_mm"])
    wt_g = int(row["gross_weight_g"])

    raw_vol = il * iw * ih * qty
    inner_vol = bl * bw * bh
    void_pct = (1.0 - (raw_vol / inner_vol)) * 100.0 if inner_vol > 0 else 100.0

    # Exact integer EU PPWR Art. 24(3): <= 50% empty-space iff 2 * raw_vol >= inner_vol
    ppwr_pass = (2 * raw_vol) >= inner_vol

    # Exact US 2027 UPS (Dec 21) / FedEx (Jan 18) AHS-Dim thresholds in inches
    dims_in = sorted([ol / 25.4, ow / 25.4, oh / 25.4], reverse=True)
    l_in, w_in, h_in = dims_in
    cubic_in3 = l_in * w_in * h_in
    lg_in = l_in + 2.0 * (w_in + h_in)
    us_flags: list[str] = []
    if l_in > 48.0:
        us_flags.append('L>48" (50lb AHS)')
    if w_in > 30.0:
        us_flags.append('2nd>30" (50lb AHS)')
    if lg_in > 105.0:
        us_flags.append('L+G>105" (50lb AHS)')
    if cubic_in3 > 10368.0:
        us_flags.append("Cubic>10,368 in³")

    failures: list[str] = []
    if check_eu and region == "eu" and not ppwr_pass:
        failures.append(f"EU PPWR Art.24 FAIL ({void_pct:.1f}% void > 50.0%)")
    if check_us and region == "us" and us_flags:
        failures.append("US 2027 AHS-Dim FAIL: " + ", ".join(us_flags))

    status = "FAIL" if failures else "PASS"
    notes = "; ".join(failures) if failures else (
        f"PPWR OK ({void_pct:.1f}% void)" if region == "eu" else (
            f"USPS Cubic <=0.50ft³" if (cubic_in3 / 1728.0 <= 0.50 and l_in <= 18.0) else f"DIM-139 {math.ceil(cubic_in3/139.0)}lb OK"
        )
    )
    quote = live_carrier_spread(ol, ow, oh, wt_g, region) if live else "-"
    return {
        "sku": sku,
        "region": region.upper(),
        "void_pct": void_pct,
        "status": status,
        "notes": notes,
        "quote": quote,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="EU PPWR Art. 24 + US 2027 AHS-Dim CI Packaging Gate")
    ap.add_argument("csv_path", help="Path to SKU-to-box catalog CSV")
    ap.add_argument("--check-eu-ppwr", action="store_true", help="Check EU rows against Art. 24(3) <=50% empty-space cap")
    ap.add_argument("--check-us-ahs", action="store_true", help="Check US rows against 2027 UPS/FedEx 50-lb AHS-Dim cliffs")
    ap.add_argument("--live", action="store_true", help="Fetch live carrier quotes via https://packopt.xyz/mcp")
    ap.add_argument("--markdown", action="store_true", help="Render GitHub Actions Markdown table (also appends to GITHUB_STEP_SUMMARY if set)")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 if any check fails")
    args = ap.parse_args()

    check_eu = args.check_eu_ppwr or (not args.check_eu_ppwr and not args.check_us_ahs)
    check_us = args.check_us_ahs or (not args.check_eu_ppwr and not args.check_us_ahs)

    rows = []
    with Path(args.csv_path).open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(check_row(r, check_eu, check_us, args.live))

    fails = [r for r in rows if r["status"] == "FAIL"]
    lines = [
        "### PackOpt CI Packaging Compliance Gate",
        "",
        "| SKU | Region | Void % | Status | Check Details | Live Carrier Quote |",
        "| --- | :---: | ---: | :---: | --- | --- |",
    ]
    for r in rows:
        badge = "❌ FAIL" if r["status"] == "FAIL" else "✅ PASS"
        lines.append(f"| `{r['sku']}` | {r['region']} | {r['void_pct']:.1f}% | {badge} | {r['notes']} | {r['quote']} |")
    lines.append("")
    lines.append(f"**Summary:** {len(rows) - len(fails)}/{len(rows)} passed, **{len(fails)} violation(s)**.")

    report = "\n".join(lines)
    print(report)

    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if args.markdown and summary_file:
        with open(summary_file, "a", encoding="utf-8") as sf:
            sf.write(report + "\n")

    if args.strict and fails:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
