#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${PACKOPT_API_URL:-https://packopt.xyz}"
AUTH_ARGS=()
if [[ -n "${PACKOPT_API_KEY:-}" ]]; then
  AUTH_ARGS=(-H "Authorization: Bearer ${PACKOPT_API_KEY}")
fi

echo "=== 1. 3D Cartonization (POST /api/v1/pack) ==="
curl -sS -X POST "${BASE_URL}/api/v1/pack" \
  -H "Content-Type: application/json" "${AUTH_ARGS[@]}" \
  -d '{
    "order": {
      "order_id": "DEMO-1001",
      "zone": 5,
      "current_carton_code": "US-181412",
      "items": [
        {"sku": "MUG-01", "name": "Ceramic Mug", "length_mm": 115, "width_mm": 115, "height_mm": 110, "weight_g": 430, "quantity": 2},
        {"sku": "COFFEE-1LB", "name": "Coffee Bag", "length_mm": 220, "width_mm": 130, "height_mm": 85, "weight_g": 480, "quantity": 1}
      ]
    }
  }' | python3 -c "import sys,json; d=json.load(sys.stdin); print('Baseline:', [b['carton']['code'] for b in d['baseline_boxes']], '-> Optimal:', [b['carton']['code'] for b in d['optimal_boxes']], '| Savings:', f\"\${d['net_savings_cents']/100:.2f} ({d['net_savings_pct']:.1f}%)\")"

echo ""
echo "=== 2. 4x6 Thermal Zebra ZPL Packing Slip (POST /api/v1/pack/zpl) ==="
curl -sS -X POST "${BASE_URL}/api/v1/pack/zpl" \
  -H "Content-Type: application/json" "${AUTH_ARGS[@]}" \
  -d '{
    "order": {
      "order_id": "DEMO-1001",
      "zone": 5,
      "items": [
        {"sku": "MUG-01", "name": "Ceramic Mug", "length_mm": 115, "width_mm": 115, "height_mm": 110, "weight_g": 430, "quantity": 2}
      ]
    }
  }' | python3 -c "import sys,json; d=json.load(sys.stdin); print('Labels:', d['label_count'], '| Embed:', d['embed_url']); print('\n'.join(d['labels'][0].splitlines()[:8]))"

echo ""
echo "=== 3. 2027 UPS 50-lb AHS-Dim Cliff Quote (POST /api/v1/compare-dim) ==="
curl -sS -X POST "${BASE_URL}/api/v1/compare-dim" \
  -H "Content-Type: application/json" "${AUTH_ARGS[@]}" \
  -d '{"outer_l_mm":1270,"outer_w_mm":254,"outer_h_mm":254,"gross_weight_g":6350,"region":"us","zone":5,"is_rigid":true,"residential":true}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); [print(f\"{q['carrier_name']:24s} | billed={q['billable_weight_display']:4.0f} lb | \${q['shipping_cents']/100:6.2f}\") for q in d['quotes'][:3]]"

echo ""
echo "=== 4. Single-SKU GMA Pallet Ti-Hi (POST /api/v1/pallet/tihi) ==="
curl -sS -X POST "${BASE_URL}/api/v1/pallet/tihi" \
  -H "Content-Type: application/json" "${AUTH_ARGS[@]}" \
  -d '{"standard":"us_gma","carton_l_mm":400,"carton_w_mm":300,"carton_h_mm":250,"carton_gross_weight_g":8200,"max_height_mm":1828,"max_weight_g":1134000,"upright_only":true}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(f\"Standard={d['standard']} | Ti={d['ti']} x Hi={d['hi']} = {d['total_cartons']} cartons/pallet | pattern={d['pattern']}\")"
