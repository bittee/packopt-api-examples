#!/usr/bin/env python3
"""Zero-dependency Python 3.9+ WooCommerce REST API v3 Order -> PackOpt 3D Cartonization & ZPL.

Converts a standard WooCommerce order (cm/kg or in/lb product dimensions) into a live
PackOpt 3D solve (POST /api/v1/pack), prints optimal carton(s), carrier rates, and
EU PPWR Art. 24 <=50% empty-space compliance, and fetches a 4x6 Zebra ZPL packing slip.

Run live example (no pip install, no login):
  python3 woocommerce-box-packer/pack_woocommerce_order.py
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


def wc_order_to_packopt(wc_order: dict, dimension_unit: str = "cm", weight_unit: str = "kg") -> dict:
    dim_scale = 10.0 if dimension_unit == "cm" else 25.4
    wt_scale = 1000.0 if weight_unit == "kg" else 453.59237

    items = []
    for line in wc_order["line_items"]:
        d = line["dimensions"]
        items.append(
            {
                "sku": line["sku"],
                "name": line["name"],
                "length_mm": max(1, round(float(d["length"]) * dim_scale)),
                "width_mm": max(1, round(float(d["width"]) * dim_scale)),
                "height_mm": max(1, round(float(d["height"]) * dim_scale)),
                "weight_g": max(1, round(float(line["weight"]) * wt_scale)),
                "quantity": int(line["quantity"]),
                "upright_only": bool(line.get("upright_only", False)),
            }
        )

    cc = wc_order.get("shipping", {}).get("country", "DE").upper()
    region = {"US": "us", "CA": "ca", "GB": "uk", "AU": "au"}.get(cc, "eu")
    return {
        "region": region,
        "order": {
            "order_id": f"WC-{wc_order['id']}",
            "zone": 2 if region == "eu" else 5,
            "items": items,
        },
    }


def main() -> None:
    # Standard WooCommerce REST v3 order (EU shipment in cm & kg)
    sample_wc_order = {
        "id": 48219,
        "shipping": {"country": "DE", "postcode": "10115"},
        "line_items": [
            {
                "sku": "ESPRESSO-BEANS-1KG",
                "name": "Whole Bean Espresso 1kg",
                "quantity": 2,
                "weight": "1.05",
                "dimensions": {"length": "26", "width": "14", "height": "9"},
            },
            {
                "sku": "MILK-PITCHER-600",
                "name": "Steel Milk Pitcher 600ml",
                "quantity": 1,
                "weight": "0.38",
                "dimensions": {"length": "12", "width": "10", "height": "11.5"},
                "upright_only": True,
            },
        ],
    }

    req_body = wc_order_to_packopt(sample_wc_order, dimension_unit="cm", weight_unit="kg")
    pack = post_json("/api/v1/pack", req_body)
    opt_codes = [b["carton"]["code"] for b in pack["optimal_boxes"]]
    cheapest = pack["optimal_boxes"][0]["all_quotes"][0]
    curr = cheapest.get("currency", "EUR")
    print(
        f"[WooCommerce] Order {req_body['order']['order_id']} ({req_body['region'].upper()}): "
        f"packed into {opt_codes} in {pack['solver_time_us']} us"
    )
    print(
        f"[WooCommerce] Cheapest carrier: {cheapest['carrier_name']} = {curr} {cheapest['shipping_cents']/100:.2f} | "
        f"EU PPWR Art. 24 compliant: {pack['ppwr_compliant']}"
    )

    zpl = post_json("/api/v1/pack/zpl", req_body)
    print(f"[WooCommerce] Zebra 4x6 ZPL slip ready: {zpl['label_count']} label(s), {len(zpl['labels'][0])} bytes")


if __name__ == "__main__":
    main()
