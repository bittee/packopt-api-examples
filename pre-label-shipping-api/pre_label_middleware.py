#!/usr/bin/env python3
"""
Pre-Label Multi-Carrier Cartonization Middleware (Python 3.9+, zero dependencies).

Drop PackOpt directly in front of your carrier allocation & label generation API
(ClickPost, ShipEngine, EasyPost, ShipStation, or proprietary WMS/TMS) to compute:
  1. Exact 3D outer parcel dimensions & gross weights (`parcels[]`)
  2. Multi-box split arbitrage (dodging UPS Dec 21 50-lb AHS-Dim & FedEx Jan 2027 cliffs)
  3. EU PPWR Art. 24(3) <=50% empty-space compliance flag
  4. Verified 11/11 physics & integer-cent accounting invariants

Runs live against https://packopt.xyz with zero signup (or point PACKOPT_API_URL to your
self-hosted Rust OEM instance: http://127.0.0.1:8784).
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

BASE_URL = os.environ.get("PACKOPT_API_URL", "https://packopt.xyz").rstrip("/")
API_KEY = os.environ.get("PACKOPT_API_KEY", "").strip()


def pre_label_cartonize(
    order: dict[str, Any],
    *,
    region: str = "us",
    carrier_discount_pct: int = 0,
    cartons: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Call PackOpt pre-label and return normalized carrier-API-ready parcels[]."""
    payload: dict[str, Any] = {
        "order": order,
        "config": {
            "region": region,
            "carrier_discount_pct": carrier_discount_pct,
        },
    }
    if cartons:
        payload["cartons"] = cartons

    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"

    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/pack",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        comp = json.loads(resp.read().decode("utf-8"))

    parcels = []
    for box in comp["optimal_boxes"]:
        c = box["carton"]
        quote = box["best_quote"]
        parcels.append(
            {
                "box_index": box["box_index"],
                "carton_code": c["code"],
                "outer_l_mm": c["outer_l_mm"],
                "outer_w_mm": c["outer_w_mm"],
                "outer_h_mm": c["outer_h_mm"],
                "gross_weight_g": box["gross_weight_g"],
                "billable_weight": f"{quote['billable_weight_display']} {quote['weight_unit']}",
                "dim_triggered": quote["dim_triggered"],
                "recommended_carrier": quote["carrier"],
                "recommended_carrier_name": quote["carrier_name"],
                "shipping_cents": quote["shipping_cents"],
                "surcharge_cents": quote["surcharge_cents"],
                "surcharge_flags": quote["surcharge_flags"],
                "currency": quote["currency"],
                "fill_ratio_pct": round(box["fill_ratio_pct"], 1),
                "item_count": len(box["placements"]),
            }
        )

    return {
        "order_id": order["order_id"],
        "parcels": parcels,
        "split_arbitrage_used": comp["split_arbitrage_used"],
        "net_savings_cents": comp["net_savings_cents"],
        "net_savings_pct": round(comp["net_savings_pct"], 2),
        "ppwr_compliant": comp.get("ppwr_compliant", False),
        "ppwr_max_empty_space_pct": round(comp.get("ppwr_max_empty_space_pct", 0.0), 1),
        "invariants_all_passed": comp["invariants"]["all_passed"],
        "solver_time_us": comp["solver_time_us"],
        "embed_url": comp.get("embed", {}).get("url"),
    }


def main() -> None:
    us_result = pre_label_cartonize(
        {
            "order_id": "ALLOC-US-8841",
            "zone": 5,
            "items": [
                {"sku": "BLENDER-PRO", "name": "Countertop Blender", "length_mm": 240, "width_mm": 210, "height_mm": 340, "weight_g": 3100, "quantity": 1},
                {"sku": "GLASS-JAR-2PK", "name": "Glass Pitcher Set", "length_mm": 190, "width_mm": 190, "height_mm": 240, "weight_g": 1250, "quantity": 2, "fragile_padding_mm": 10},
            ],
        },
        region="us",
        carrier_discount_pct=35,
    )
    print("=== US PRE-LABEL RESULT ===")
    print(json.dumps(us_result, indent=2))

    eu_result = pre_label_cartonize(
        {
            "order_id": "ALLOC-EU-4410",
            "zone": 2,
            "items": [
                {"sku": "SERUM-BOX", "name": "Glass Skincare Set", "length_mm": 160, "width_mm": 110, "height_mm": 75, "weight_g": 420, "quantity": 3},
            ],
        },
        region="eu",
    )
    print("\n=== EU PRE-LABEL + PPWR RESULT ===")
    print(json.dumps(eu_result, indent=2))

    assert us_result["invariants_all_passed"], "US physics invariants failed"
    assert eu_result["invariants_all_passed"], "EU physics invariants failed"
    assert len(us_result["parcels"]) >= 1 and len(eu_result["parcels"]) >= 1


if __name__ == "__main__":
    main()
