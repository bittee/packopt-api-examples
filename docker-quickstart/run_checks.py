#!/usr/bin/env python3
"""PackOpt 1-Command Live Verification Suite (Dec 21 UPS Cliff + Shopify Split + EU PPWR Art. 24).

Zero external dependencies (Python 3.9+ stdlib only). Calls the live PackOpt Rust solver
(https://packopt.xyz/api/v1/pack) and exits non-zero if any physics invariant or PPWR check fails.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

API_URL = os.environ.get("PACKOPT_API_URL", "https://packopt.xyz/api/v1/pack")
API_KEY = os.environ.get("PACKOPT_API_KEY", "").strip()

CASES = [
    (
        "Shopify 3-SKU Supplements (USPS Cubic Split)",
        {
            "order": {
                "order_id": "qs-shopify-supplements",
                "zone": 6,
                "items": [
                    {"sku": "WHEY-2LB", "name": "Whey Protein Tub", "length_mm": 152, "width_mm": 152, "height_mm": 228, "weight_g": 1050, "quantity": 2, "upright_only": True, "fragile_padding_mm": 0},
                    {"sku": "SHAKER-28", "name": "Shaker Bottle", "length_mm": 95, "width_mm": 95, "height_mm": 220, "weight_g": 180, "quantity": 1, "upright_only": False, "fragile_padding_mm": 0},
                    {"sku": "ELEC-30", "name": "Electrolytes Pouch", "length_mm": 140, "width_mm": 55, "height_mm": 210, "weight_g": 260, "quantity": 2, "upright_only": False, "fragile_padding_mm": 0},
                ],
            },
            "config": {"region": "us", "zone": 6, "max_boxes": 4, "residential": True, "allow_mailers": True},
        },
        False,
    ),
    (
        "Dec 21 UPS 2027 DIM Cliff (59 lb -> 2 Boxes)",
        {
            "order": {
                "order_id": "qs-ups-dim-cliff",
                "zone": 6,
                "items": [
                    {"sku": "GRIND-PRO", "name": "Espresso Grinder Box", "length_mm": 390, "width_mm": 240, "height_mm": 240, "weight_g": 3200, "quantity": 2, "upright_only": True, "fragile_padding_mm": 0},
                    {"sku": "BEANS-2KG", "name": "2 kg Coffee Roaster Bag", "length_mm": 290, "width_mm": 180, "height_mm": 120, "weight_g": 2050, "quantity": 2, "upright_only": False, "fragile_padding_mm": 0},
                ],
            },
            "config": {"region": "us", "zone": 6, "max_boxes": 4, "residential": True, "allow_mailers": True, "carriers": ["ups_ground"]},
        },
        False,
    ),
    (
        "EU PPWR Art. 24 Skincare (<=50% Empty Space Gate)",
        {
            "order": {
                "order_id": "qs-eu-ppwr",
                "zone": 2,
                "items": [
                    {"sku": "BOTTLE-500", "name": "Shampoo Refill 500 ml", "length_mm": 90, "width_mm": 75, "height_mm": 185, "weight_g": 540, "quantity": 4, "upright_only": True, "fragile_padding_mm": 0},
                    {"sku": "CREAM-200", "name": "Body Balm 200 ml", "length_mm": 90, "width_mm": 90, "height_mm": 85, "weight_g": 280, "quantity": 2, "upright_only": False, "fragile_padding_mm": 0},
                ],
            },
            "config": {"region": "eu", "zone": 2, "max_boxes": 4, "residential": True, "allow_mailers": True, "enforce_ppwr": True},
        },
        True,
    ),
]


def fmt_money(cents: int, currency: str) -> str:
    sym = {"USD": "$", "EUR": "EUR ", "GBP": "GBP "}.get(currency, f"{currency} ")
    return f"{sym}{cents / 100:.2f}"


def main() -> int:
    headers = {"Content-Type": "application/json", "User-Agent": "PackOpt-Docker-Quickstart/1.0"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"

    failures = 0
    print(f"PackOpt Live Verification Suite -> {API_URL}\n")
    for label, payload, require_ppwr in CASES:
        req = urllib.request.Request(API_URL, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        cur = data["optimal_costs"]["currency"]
        base = fmt_money(data["baseline_costs"]["total_landed_cents"], cur)
        opt = fmt_money(data["optimal_costs"]["total_landed_cents"], cur)
        save = fmt_money(data["net_savings_cents"], cur)
        pct = data["net_savings_pct"]
        boxes = " + ".join(b["carton"]["code"] for b in data["optimal_boxes"])
        inv_ok = bool(data["invariants"]["all_passed"])
        ppwr_ok = (not require_ppwr) or bool(data.get("ppwr_compliant"))
        ppwr_note = ""
        if require_ppwr:
            ppwr_note = f" | PPWR={'PASS' if ppwr_ok else 'FAIL'} ({data.get('ppwr_max_empty_space_pct', 0):.1f}% empty)"

        print(f"- {label}")
        print(f"  Baseline -> Optimal: {base} -> {opt} | Saved: {save} ({pct:.1f}%)")
        print(f"  Cartons: {boxes} | Split={data['split_arbitrage_used']} | Solver={data['solver_time_us']} us | Invariants={'11/11 PASS' if inv_ok else 'FAIL'}{ppwr_note}\n")

        if not inv_ok or not ppwr_ok:
            failures += 1

    print("Interactive 3-sec browser test: https://packopt.xyz/compare/boxify")
    print("Full CSV Audit ($49) / Pro API ($79/mo) / Self-Hosted Rust OEM ($1,500): https://packopt.xyz/acquire")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
