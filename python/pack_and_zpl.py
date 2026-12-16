#!/usr/bin/env python3
"""Zero-dependency Python 3.9+ PackOpt REST API starter:
- 3D multi-SKU cartonization (POST /api/v1/pack)
- 4x6 Zebra ZPL thermal packing slip export (POST /api/v1/pack/zpl)
- Single-SKU Pallet Ti-Hi solver (POST /api/v1/pallet/tihi)
"""
from __future__ import annotations

import json
import os
import urllib.request

BASE_URL = os.environ.get("PACKOPT_API_URL", "https://packopt.xyz").rstrip("/")
API_KEY = os.environ.get("PACKOPT_API_KEY")


def post_json(path: str, payload: dict) -> dict:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    order_req = {
        "order": {
            "order_id": "ORD-PY-2027",
            "zone": 5,
            "current_carton_code": "US-181412",
            "items": [
                {"sku": "MUG-01", "name": "Ceramic Mug", "length_mm": 115, "width_mm": 115, "height_mm": 110, "weight_g": 430, "quantity": 2},
                {"sku": "COFFEE-1LB", "name": "Coffee Bag", "length_mm": 220, "width_mm": 130, "height_mm": 85, "weight_g": 480, "quantity": 1},
            ],
        }
    }

    pack = post_json("/api/v1/pack", order_req)
    opt_codes = [b["carton"]["code"] for b in pack["optimal_boxes"]]
    base_codes = [b["carton"]["code"] for b in pack["baseline_boxes"]]
    print(f"[Pack] {order_req['order']['order_id']}: {base_codes} -> {opt_codes} (solved in {pack['solver_time_us']} us)")
    print(f"[Pack] Net savings: ${pack['net_savings_cents']/100:.2f} ({pack['net_savings_pct']:.1f}%) | EU PPWR compliant: {pack['ppwr_compliant']}")
    print(f"[Pack] 3D Embed URL: {pack['embed']['url'][:88]}...")

    zpl = post_json("/api/v1/pack/zpl", order_req)
    first_label = zpl["labels"][0]
    print(f"[ZPL ] Generated {zpl['label_count']} label(s) ({len(first_label)} bytes, starts with {first_label.splitlines()[0]!r})")

    pallet = post_json(
        "/api/v1/pallet/tihi",
        {
            "standard": "us_gma",
            "carton_l_mm": 400,
            "carton_w_mm": 300,
            "carton_h_mm": 250,
            "carton_gross_weight_g": 8200,
            "max_height_mm": 1828,
            "max_weight_g": 1134000,
            "upright_only": True,
        },
    )
    print(f"[TiHi] US GMA 48x40: Ti={pallet['ti']} x Hi={pallet['hi']} = {pallet['total_cartons']} cartons ({pallet['pattern']})")


if __name__ == "__main__":
    main()
