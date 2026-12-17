#!/usr/bin/env python3
"""
3PL Custom Box Catalog Starter: Big & Bulky (36"-48", up to 150 lb) + Amazon FBA Master Cartons (<=25", <=50 lb)
Zero external dependencies (Python 3.9+ stdlib). Runs live against https://packopt.xyz.
"""
import json
import os
import urllib.request

BASE_URL = os.environ.get("PACKOPT_API_URL", "https://packopt.xyz").rstrip("/")
API_KEY = os.environ.get("PACKOPT_API_KEY", "").strip()


def post_json(path: str, payload: dict) -> dict:
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def custom_box(code: str, name: str, l_in: float, w_in: float, h_in: float, tare_g: int, max_lb: float, cost_cents: int) -> dict:
    """Create a PackOpt CartonSpec in mm/g from US inches & pounds (supports up to 78.7 in / 330 lb)."""
    in_to_mm = 25.4
    wall_mm = 6  # ~1/4" double-wall corrugated allowance
    il, iw, ih = round(l_in * in_to_mm), round(w_in * in_to_mm), round(h_in * in_to_mm)
    return {
        "code": code,
        "name": name,
        "region": "us",
        "inner_l_mm": il,
        "inner_w_mm": iw,
        "inner_h_mm": ih,
        "outer_l_mm": il + wall_mm,
        "outer_w_mm": iw + wall_mm,
        "outer_h_mm": ih + wall_mm,
        "tare_weight_g": tare_g,
        "max_weight_g": round(max_lb * 453.592),
        "box_cost_cents": cost_cents,
        "is_rigid": True,
    }


def main() -> None:
    # ------------------------------------------------------------------
    # Scenario 1: Big & Bulky 3PL Custom Carton Fleet + 45% Negotiated Carrier Discount
    # ------------------------------------------------------------------
    bulky_catalog = [
        custom_box("3PL-BULKY-281412", '28x14x12" Heavy Fitness RSC', 28, 14, 12, 1180, 95, 420),
        custom_box("3PL-BULKY-361816", '36x18x16" Oversized Appliance RSC', 36, 18, 16, 1650, 120, 640),
        custom_box("3PL-BULKY-481414", '48x14x14" Long Heavy Equipment RSC', 48, 14, 14, 1920, 150, 790),
    ]
    bulky_req = {
        "order": {
            "order_id": "3PL-BULKY-9042",
            "zone": 5,
            "current_carton_code": "3PL-BULKY-481414",
            "items": [
                {"sku": "YOGA-MAT-PRO", "name": "Heavy TPE Yoga Mat", "length_mm": 660, "width_mm": 152, "height_mm": 152, "weight_g": 2700, "quantity": 2},
                {"sku": "KETTLEBELL-35LB", "name": "35 lb Cast Iron Kettlebell", "length_mm": 230, "width_mm": 210, "height_mm": 260, "weight_g": 15875, "quantity": 1},
            ],
        },
        "cartons": bulky_catalog,
        "config": {
            "region": "us",
            "carrier_discount_pct": 45,  # Typical 3PL negotiated UPS/FedEx discount
        },
    }
    bulky = post_json("/api/v1/pack", bulky_req)
    print("=== 1. Big & Bulky Custom Catalog (45% 3PL Carrier Discount) ===")
    print(f"Order   : {bulky_req['order']['order_id']} (solved in {bulky['solver_time_us']} us)")
    print(f"Cartons : {[b['carton']['code'] for b in bulky['baseline_boxes']]} -> {[b['carton']['code'] for b in bulky['optimal_boxes']]}")
    print(f"Savings : ${bulky['net_savings_cents']/100:.2f} ({bulky['net_savings_pct']:.1f}%) | Void cut: {bulky['void_air_eliminated_liters']:.1f} L")
    print(f"Summary : {bulky['recommendation_summary']}\n")

    # ------------------------------------------------------------------
    # Scenario 2: Amazon FBA Master Carton Rules (<=25" max side, <=50 lb max gross) + GMA Pallet Ti-Hi
    # ------------------------------------------------------------------
    fba_catalog = [
        custom_box("FBA-MC-181412", '18x14x12" FBA Standard Case', 18, 14, 12, 680, 50, 215),
        custom_box("FBA-MC-221614", '22x16x14" FBA Mid Master', 22, 16, 14, 910, 50, 295),
        custom_box("FBA-MC-241816", '24x18x16" FBA Max Standard (<=25")', 24, 18, 16, 1080, 50, 355),
    ]
    fba_req = {
        "order": {
            "order_id": "FBA-INBOUND-4410",
            "zone": 4,
            "current_carton_code": "FBA-MC-241816",
            "items": [
                {"sku": "SUPP-TUB-2LB", "name": "Whey Protein 2lb Tub", "length_mm": 152, "width_mm": 152, "height_mm": 228, "weight_g": 1050, "quantity": 18},
            ],
        },
        "cartons": fba_catalog,
        "config": {"region": "us", "carrier_discount_pct": 40},
    }
    fba = post_json("/api/v1/pack", fba_req)
    opt_box = fba["optimal_boxes"][0]["carton"]
    tihi = post_json("/api/v1/pallet/tihi", {
        "standard": "us_gma",
        "carton_l_mm": opt_box["outer_l_mm"],
        "carton_w_mm": opt_box["outer_w_mm"],
        "carton_h_mm": opt_box["outer_h_mm"],
        "carton_gross_weight_g": fba["optimal_boxes"][0]["gross_weight_g"],
        "max_height_mm": 1828,  # 72" Amazon FBA standard pallet max height
        "max_weight_g": 680388,  # 1,500 lb Amazon FBA standard pallet limit
        "upright_only": True,
    })
    print("=== 2. Amazon FBA Master Carton (<=25\" & <=50 lb) + 72\" GMA Pallet Ti-Hi ===")
    print(f"Inbound : {fba_req['order']['order_id']} (solved in {fba['solver_time_us']} us)")
    print(f"Cases   : {[b['carton']['code'] for b in fba['optimal_boxes']]} | Savings vs 24x18x16: ${fba['net_savings_cents']/100:.2f} ({fba['net_savings_pct']:.1f}%)")
    print(f"Pallet  : US GMA 48x40 (<=72\", <=1500 lb) -> Ti={tihi['ti']} x Hi={tihi['hi']} = {tihi['total_cartons']} cases/pallet ({tihi['pattern']})")


if __name__ == "__main__":
    main()
