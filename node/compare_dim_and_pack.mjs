#!/usr/bin/env node
/**
 * Zero-dependency Node.js 20+ (native fetch) PackOpt REST API starter:
 * - 2027 UPS 50-lb AHS-Dim Cliff multi-carrier quote comparison (/api/v1/compare-dim)
 * - Deterministic 3D multi-SKU cartonization (/api/v1/pack)
 */

const BASE_URL = (process.env.PACKOPT_API_URL || "https://packopt.xyz").replace(/\/$/, "");
const API_KEY = process.env.PACKOPT_API_KEY;

async function postJson(path, body) {
  const headers = { "Content-Type": "application/json", Accept: "application/json" };
  if (API_KEY) headers.Authorization = `Bearer ${API_KEY}`;
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} on ${path}: ${await res.text()}`);
  }
  return res.json();
}

async function main() {
  // 1. Compare 50x10x10" (1270x254x254 mm, 14 lb) across USPS, UPS 2027 50-lb cliff, and FedEx
  const dim = await postJson("/api/v1/compare-dim", {
    outer_l_mm: 1270,
    outer_w_mm: 254,
    outer_h_mm: 254,
    gross_weight_g: 6350,
    region: "us",
    zone: 5,
    is_rigid: true,
    residential: true,
  });

  console.log("2027 Carrier DIM & UPS 50-lb AHS-Dim Cliff (50x10x10 in, 14 lb, Zone 5):");
  for (const q of dim.quotes.slice(0, 3)) {
    console.log(
      `  ${q.carrier_name.padEnd(24)} | billed=${String(q.billable_weight_display).padStart(2)} ${q.weight_unit} | $${(q.shipping_cents / 100).toFixed(2)}`
    );
  }

  // 2. Pack a multi-SKU order and print 3D placement coordinates
  const pack = await postJson("/api/v1/pack", {
    order: {
      order_id: "ORD-NODE-2027",
      zone: 5,
      current_carton_code: "US-181412",
      items: [
        { sku: "CANDLE-300G", name: "Glass Candle", length_mm: 92, width_mm: 92, height_mm: 108, weight_g: 520, quantity: 3, upright_only: true },
        { sku: "BOOK-HC", name: "Hardcover Book", length_mm: 240, width_mm: 170, height_mm: 32, weight_g: 680, quantity: 1 },
      ],
    },
  });

  const opt = pack.optimal_boxes[0];
  console.log(
    `\nOptimal Carton: ${opt.carton.code} | Placements: ${opt.placements.length} | Savings: $${(pack.net_savings_cents / 100).toFixed(2)} (${pack.net_savings_pct.toFixed(1)}%)`
  );
  for (const p of opt.placements) {
    console.log(`  SKU ${p.sku.padEnd(12)} @ (${p.x_mm}, ${p.y_mm}, ${p.z_mm}) mm [${p.dx_mm}x${p.dy_mm}x${p.dz_mm}]`);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
