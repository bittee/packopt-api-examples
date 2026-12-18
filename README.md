# PackOpt API & Remote MCP Integration Starters (`Docker`, `curl`, Python, Node.js, Shopify, WooCommerce, n8n, MCP)

Zero-dependency, copy-paste starters for the deterministic pure-Rust **[PackOpt](https://packopt.xyz)** 3D cartonization, 2027 carrier DIM-weight, 4×6 Zebra ZPL packing slip, GMA/EPAL Pallet Ti-Hi, and EU PPWR Art. 24 API & Remote MCP server (**149/149 release tests · 1,297,288 real-SKU orders benchmarked (`972,681` 3D solves, `0` invariant failures, `375K–602K` real Olist orders/sec, `<40 MB` live RSS)**).

Every script in this repo runs directly against `https://packopt.xyz` with **no `pip install`, no `npm install`, and no login required** for smoke tests.

> **OpenAPI 3.1 Spec:** https://packopt.xyz/openapi.json  
> **Live 3D Browser Workbench:** https://packopt.xyz  
> **Remote MCP Server (`8` tools):** https://github.com/bittee/packopt-mcp  
> **Self-Hosted Rust OEM License (`$1,500`) / Full Buyout (`$2,500`):** https://packopt.xyz/acquire

---

## Included Starters

| Starter | Command | Live Endpoints Called |
|---|---|---|
| **1-Command Docker & CI Quickstart** | `cd docker-quickstart && docker compose up --build --abort-on-container-exit` | Live 3-case verification: Shopify USPS Cubic split (`$9.86 / 29.4%` saved), Dec 21 UPS DIM cliff (`$17.91 / 13.6%` saved), EU PPWR Art. 24 gate (`40.1%` void PASS) |
| **cURL / Bash** | `bash curl/quickstart.sh` | `POST /api/v1/pack`, `/api/v1/pack/zpl`, `/api/v1/compare-dim`, `/api/v1/pallet/tihi` |
| **Python 3.9+ (stdlib)** | `python3 python/pack_and_zpl.py` | 3D multi-SKU cartonization, 4×6 203dpi Zebra ZPL slip, 3D embed URL, US GMA Pallet Ti-Hi |
| **Node.js 20+ (native fetch)** | `node node/compare_dim_and_pack.mjs` | 2027 UPS 50-lb AHS-Dim cliff comparison + 3D `(x, y, z)` SKU placement coordinates |
| **Shopify CarrierService (Node 20+)** | `node shopify-carrier-service/server.mjs --selftest` | Real-time Shopify checkout `POST /shopify/rates` -> `POST /api/v1/pack` sorted carrier rates |
| **WooCommerce Box Packer (Python 3.9+)** | `python3 woocommerce-box-packer/pack_woocommerce_order.py` | WooCommerce REST v3 order (cm/kg) -> 3D pack, EU PPWR Art. 24 check, 4×6 Zebra ZPL slip |
| **3PL Big & Bulky + Amazon FBA Master Carton (Python 3.9+)** | `python3 fba-and-big-bulky/pack_3pl_custom_catalog.py` | Custom `36"–48"` oversized cartons (`45%` 3PL discount, split arbitrage) + FBA `<=25" / 50 lb` cases + 72" GMA Pallet Ti-Hi |
| **n8n Workflow (Ready-to-Import JSON)** | Import `n8n/packopt-3d-cartonization-workflow.json` | Webhook -> `POST /api/v1/pack` -> EU PPWR `<=50%` void branch -> Webhook Response |
| **Pre-Label Multi-Carrier Middleware (Python & Node.js)** | `python3 pre-label-shipping-api/pre_label_middleware.py` · `node pre-label-shipping-api/pre_label_middleware.mjs` | Drop-in pre-label `parcels[]` builder for ClickPost/ShipEngine/EasyPost/WMS (`31.5%` / `$16.05` US split savings in `302 µs` + EU PPWR `52 µs`) |
| **Unified CI Packaging Gate (GitHub Action + Python)** | `python3 ci-packaging-gate/validate_packaging.py ci-packaging-gate/sample_catalog.csv --live --markdown` | Offline exact-integer EU PPWR Art. 24 (`<=50%` void) + US 2027 50-lb AHS-Dim cliff gate + live carrier spread `$GITHUB_STEP_SUMMARY` table |
| **EU / InPost PL / Nova Poshta UA / Yamato JP Regional Carriers (Python 3.9+)** | `python3 eu-pl-ua-custom-carriers/pack_regional_carriers.py` | EU PPWR Art. 24 (EUR), Poland InPost Paczkomat Gabaryt A/B/C (PLN), Ukraine Nova Poshta DIM-4000 (UAH), Japan Yamato Takkyubin Edge-Sum (JPY) |
| **Remote MCP (JSON-RPC 2.0)** | `python3 mcp/call_mcp.py` | `tools/list`, `compare_carrier_dim`, `audit_ppwr_compliance` on `POST https://packopt.xyz/mcp` |

---

## Quick Start

```bash
git clone https://github.com/bittee/packopt-api-examples.git
cd packopt-api-examples

bash curl/quickstart.sh
python3 python/pack_and_zpl.py
node node/compare_dim_and_pack.mjs
node shopify-carrier-service/server.mjs --selftest
python3 woocommerce-box-packer/pack_woocommerce_order.py
python3 fba-and-big-bulky/pack_3pl_custom_catalog.py
python3 pre-label-shipping-api/pre_label_middleware.py
node pre-label-shipping-api/pre_label_middleware.mjs
python3 ci-packaging-gate/validate_packaging.py ci-packaging-gate/sample_catalog.csv --live --markdown
python3 eu-pl-ua-custom-carriers/pack_regional_carriers.py
python3 mcp/call_mcp.py
```

Optional authentication for higher quotas (`$0/mo` free key = 100 live solves/mo, `$79/mo` Pro = 10,000 solves/mo, `$199/mo` Fleet = 50,000 solves/mo):

```bash
export PACKOPT_API_KEY="YOUR_PACKOPT_API_KEY"
```

---

## Verified Live Output

### Python (`python3 python/pack_and_zpl.py`)

```text
[Pack] ORD-PY-2027: ['US-141008'] -> ['US-100809'] (solved in 104 us)
[Pack] Net savings: $0.50 (4.5%) | EU PPWR compliant: False
[Pack] 3D Embed URL: https://packopt.xyz/embed/box?scene=...
[ZPL ] Generated 1 label(s) (19280 bytes, starts with '^XA')
[TiHi] US GMA 48x40: Ti=10 x Hi=6 = 60 cartons (block_split_y)
```

### Node.js (`node node/compare_dim_and_pack.mjs`)

```text
2027 Carrier DIM & UPS 50-lb AHS-Dim Cliff (50x10x10 in, 14 lb, Zone 5):
  USPS Ground Advantage    | billed=36 lb | $86.93
  UPS Ground Commercial    | billed=50 lb | $134.28
  FedEx Home Delivery      | billed=50 lb | $135.56

Optimal Carton: US-100806 | Placements: 4 | Savings: $0.00 (0.0%)
  SKU BOOK-HC      @ (2, 2, 2) mm [240x170x32]
  SKU CANDLE-300G  @ (2, 2, 34) mm [92x92x108]
  SKU CANDLE-300G  @ (94, 2, 34) mm [92x92x108]
  SKU CANDLE-300G  @ (2, 94, 34) mm [92x92x108]
```

### Shopify CarrierService (`node shopify-carrier-service/server.mjs --selftest`)

```text
[Shopify CarrierService] Packed [US-141212] in 193 us | 3 carrier rate(s):
  USPS Ground Advantage    | USD $25.79 | 3D packed in 1 carton(s) [US-141212] in 193 us
  UPS Ground Commercial    | USD $40.50 | 3D packed in 1 carton(s) [US-141212] in 193 us
  FedEx Home Delivery      | USD $41.36 | 3D packed in 1 carton(s) [US-141212] in 193 us
```

### WooCommerce Box Packer (`python3 woocommerce-box-packer/pack_woocommerce_order.py`)

```text
[WooCommerce] Order WC-48219 (EU): packed into ['EU-400300150'] in 79 us
[WooCommerce] Cheapest carrier: DPD Classic EU = EUR 13.55 | EU PPWR Art. 24 compliant: False
[WooCommerce] Zebra 4x6 ZPL slip ready: 1 label(s), 19433 bytes
```

### 3PL Big & Bulky + Amazon FBA Master Carton (`python3 fba-and-big-bulky/pack_3pl_custom_catalog.py`)

```text
=== 1. Big & Bulky Custom Catalog (45% 3PL Carrier Discount) ===
Order   : 3PL-BULKY-9042 (solved in 101 us)
Cartons : ['3PL-BULKY-481414'] -> ['3PL-BULKY-281412', '3PL-BULKY-281412']
Savings : $35.86 (26.9%) | Void cut: 0.1 L

=== 2. Amazon FBA Master Carton (<=25" & <=50 lb) + 72" GMA Pallet Ti-Hi ===
Inbound : FBA-INBOUND-4410 (solved in 962 us)
Cases   : ['FBA-MC-221614', 'FBA-MC-221614']
Pallet  : US GMA 48x40 (<=72", <=1500 lb) -> Ti=4 x Hi=4 = 16 cases/pallet (grid_l)
```

### Related Open-Source PackOpt Repositories

- **PackOpt Remote MCP Server:** https://github.com/bittee/packopt-mcp
- **Dec 21 UPS 50-lb AHS-Dimension Cliff Benchmark CLI:** https://github.com/bittee/ups-2027-50lb-ahs-cliff-benchmark
- **EU PPWR Art. 24 `<=50%` Empty-Space Audit CLI:** https://github.com/bittee/eu-ppwr-art24-empty-space-audit

## License

MIT — see [LICENSE](LICENSE).
