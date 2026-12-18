#!/usr/bin/env python3
"""Zero-dependency Regional & Custom Carrier 3D Cartonization Starter (EU PPWR, InPost PL, Nova Poshta UA, Yamato JP).

Runs directly against https://packopt.xyz/api/v1/pack with Python 3.9+ stdlib only (no signup required):
  python3 eu-pl-ua-custom-carriers/pack_regional_carriers.py
"""
from __future__ import annotations

import json
import urllib.request

PACK_URL = "https://packopt.xyz/api/v1/pack"


def call_pack(payload: dict) -> dict:
    req = urllib.request.Request(
        PACK_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "packopt-api-examples/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fmt_money(cents: int, currency: str) -> str:
    if currency == "JPY":
        return f"JPY {cents // 100:,}"
    return f"{currency} {cents / 100:.2f}"


def summarize(title: str, res: dict) -> None:
    base = res["baseline_costs"]
    opt = res["optimal_costs"]
    cur = opt["currency"]
    boxes = res.get("optimal_boxes") or []
    box_desc = []
    for b in boxes:
        c = b.get("carton") or {}
        q = b.get("best_quote") or {}
        code = c.get("code", "box")
        dims = f"{c.get('outer_l_mm', 0)}x{c.get('outer_w_mm', 0)}x{c.get('outer_h_mm', 0)}mm"
        svc = q.get("service") or q.get("carrier") or ""
        box_desc.append(f"{code} ({dims}" + (f", {svc})" if svc else ")"))
    inv = res.get("invariants") or {}
    checks = {k: v for k, v in inv.items() if isinstance(v, bool) and k != "all_passed"}
    passed = sum(1 for v in checks.values() if v)
    print(f"=== {title} ===")
    print(f"  Solver time   : {res.get('solver_time_us', 0)} us | Invariants: {passed}/{len(checks)} PASS (all_passed={inv.get('all_passed')})")
    print(f"  Optimal boxes : {len(boxes)}x [{', '.join(box_desc)}]")
    print(f"  Baseline cost : {fmt_money(base['total_landed_cents'], cur)}")
    print(f"  Optimal cost  : {fmt_money(opt['total_landed_cents'], cur)} (net save {res.get('net_savings_pct', 0):.1f}%)")
    print(f"  EU PPWR <=50% : {res.get('ppwr_compliant')} (max void: {res.get('ppwr_max_empty_space_pct', 0):.1f}%)")
    print(f"  Air removed   : {res.get('void_air_eliminated_liters', 0):.2f} L\n")


def main() -> None:
    # 1. EU PPWR Art. 24(3) + DPD/GLS/DHL (EUR)
    eu_res = call_pack({
        "config": {
            "region": "eu",
            "zone": 2,
            "enforce_ppwr": True,
        },
        "order": {
            "order_id": "EU-PPWR-2026-01",
            "current_carton_code": "EU-500400250",
            "items": [
                {"sku": "SERUM-30ML", "name": "Vitamin C Serum 30ml", "length_mm": 65, "width_mm": 65, "height_mm": 120, "weight_g": 210, "quantity": 2},
                {"sku": "CREAM-50ML", "name": "Barrier Cream 50ml", "length_mm": 75, "width_mm": 75, "height_mm": 65, "weight_g": 180, "quantity": 2},
            ],
        },
    })
    summarize("1. EU PPWR Art. 24(3) <=50% Void + DPD/GLS/DHL (EUR)", eu_res)

    # 2. Poland InPost Paczkomat Locker Slots A/B/C (PLN)
    inpost_res = call_pack({
        "config": {
            "region": "global",
            "zone": 1,
            "custom_carrier": {
                "carrier_name": "InPost Paczkomat PL",
                "currency": "PLN",
                "base_fee_cents": 1699,
                "per_kg_cents": 0,
                "volumetric_divisor_cm3_per_kg": 6000,
                "max_weight_g": 25000,
                "max_side_mm": 640,
                "locker_tiers": [
                    {"label": "Gabaryt A", "max_l_mm": 640, "max_w_mm": 380, "max_h_mm": 80, "max_weight_g": 25000, "price_cents": 1699},
                    {"label": "Gabaryt B", "max_l_mm": 640, "max_w_mm": 380, "max_h_mm": 190, "max_weight_g": 25000, "price_cents": 1899},
                    {"label": "Gabaryt C", "max_l_mm": 640, "max_w_mm": 380, "max_h_mm": 410, "max_weight_g": 25000, "price_cents": 2099},
                ],
            },
        },
        "order": {
            "order_id": "PL-INPOST-01",
            "items": [
                {"sku": "BOOK-HC", "name": "Hardcover Design Book", "length_mm": 240, "width_mm": 170, "height_mm": 32, "weight_g": 620, "quantity": 2},
            ],
        },
    })
    summarize("2. Poland InPost Paczkomat Gabaryt A/B/C Locker Routing (PLN)", inpost_res)

    # 3. Ukraine Nova Poshta DIM-4000 (UAH)
    np_res = call_pack({
        "config": {
            "region": "global",
            "zone": 1,
            "custom_carrier": {
                "carrier_name": "Nova Poshta DIM-4000",
                "currency": "UAH",
                "base_fee_cents": 8000,
                "per_kg_cents": 1500,
                "volumetric_divisor_cm3_per_kg": 4000,
                "weight_step_g": 1000,
                "max_weight_g": 30000,
                "max_side_mm": 1200,
            },
        },
        "order": {
            "order_id": "UA-NP-DIM4000-01",
            "items": [
                {"sku": "COFFEE-1KG", "name": "Specialty Coffee Bag 1kg", "length_mm": 260, "width_mm": 140, "height_mm": 95, "weight_g": 1050, "quantity": 2},
                {"sku": "V60-DRIPPER", "name": "Ceramic V60 Dripper", "length_mm": 135, "width_mm": 135, "height_mm": 115, "weight_g": 380, "quantity": 1},
            ],
        },
    })
    summarize("3. Ukraine Nova Poshta DIM-4000 Volumetric Optimization (UAH)", np_res)

    # 4. Japan Yamato Takkyubin Edge-Sum 60/80/100/120 cm (JPY)
    yamato_res = call_pack({
        "config": {
            "region": "global",
            "zone": 1,
            "custom_carrier": {
                "carrier_name": "Yamato Takkyubin",
                "currency": "JPY",
                "base_fee_cents": 94000,
                "per_kg_cents": 0,
                "volumetric_divisor_cm3_per_kg": 0,
                "max_weight_g": 25000,
                "max_side_mm": 1600,
                "edge_sum_tiers": [
                    {"label": "Size 60", "max_sum_mm": 600, "max_weight_g": 2000, "price_cents": 94000},
                    {"label": "Size 80", "max_sum_mm": 800, "max_weight_g": 5000, "price_cents": 123000},
                    {"label": "Size 100", "max_sum_mm": 1000, "max_weight_g": 10000, "price_cents": 153000},
                    {"label": "Size 120", "max_sum_mm": 1200, "max_weight_g": 15000, "price_cents": 185000},
                ],
            },
        },
        "order": {
            "order_id": "JP-YAMATO-01",
            "items": [
                {"sku": "MATCHA-TIN", "name": "Ceremonial Matcha Tin", "length_mm": 85, "width_mm": 85, "height_mm": 95, "weight_g": 180, "quantity": 4},
            ],
        },
    })
    summarize("4. Japan Yamato Takkyubin Edge-Sum Tiers 60-120cm (JPY)", yamato_res)


if __name__ == "__main__":
    main()
