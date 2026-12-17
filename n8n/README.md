# n8n Ready-to-Import Workflow: 3D Cartonization & EU PPWR Void Check

Import [`packopt-3d-cartonization-workflow.json`](packopt-3d-cartonization-workflow.json) directly into any self-hosted or cloud **n8n** instance (**Workflows -> Import from File**).

## What It Does

1. **Order Webhook (`POST /webhook/packopt-order`):** Receives an order payload from Shopify, WooCommerce, Odoo, NetSuite, or a custom WMS.
2. **PackOpt 3D Pack API (`POST https://packopt.xyz/api/v1/pack`):** Runs deterministic pure-Rust 3D cartonization and carrier DIM-weight optimization (no API key needed for smoke tests; add `Authorization: Bearer <PACKOPT_API_KEY>` header for production quotas).
3. **Format Cartonization Summary:** Extracts `optimal_cartons`, `net_savings_usd`, `net_savings_pct`, `ppwr_compliant`, `ppwr_max_empty_space_pct`, `solver_time_us`, and `recommendation_summary`.
4. **EU PPWR Art. 24 Branch (`<=50%` empty-space ratio):** Routes compliant orders to `Respond Compliant` and >50% empty-space cartons to `Respond Void Warning` (wire Slack/Email/ERP alert nodes here).

## Test the Live PackOpt Payload Without n8n

```bash
curl -sS -X POST https://packopt.xyz/api/v1/pack \
  -H "Content-Type: application/json" \
  -d '{
    "order": {
      "order_id": "N8N-DEMO-1",
      "zone": 5,
      "current_carton_code": "US-181412",
      "items": [
        {"sku": "MUG-01", "name": "Ceramic Mug", "length_mm": 115, "width_mm": 115, "height_mm": 110, "weight_g": 430, "quantity": 2},
        {"sku": "COFFEE-1LB", "name": "Coffee Bag", "length_mm": 220, "width_mm": 130, "height_mm": 85, "weight_g": 480, "quantity": 1}
      ]
    },
    "region": "us"
  }' | jq '{optimal_cartons: [.optimal_boxes[].carton.code], net_savings_usd: (.net_savings_cents / 100), ppwr_compliant, ppwr_max_empty_space_pct, solver_time_us}'
```

For AI agent workflows inside n8n (AI Agent + MCP Client Tool node), point the **MCP Client** directly at `https://packopt.xyz/mcp` (Streamable HTTP, 8 read-only tools, no auth required on free tier).
