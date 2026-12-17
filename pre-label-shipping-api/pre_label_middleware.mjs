#!/usr/bin/env node
/**
 * Pre-Label Multi-Carrier Cartonization Middleware (Node.js 20+, zero dependencies).
 *
 * Calls PackOpt right before carrier allocation / label generation to produce exact
 * 3D parcel dimensions, multi-box splits, 2027 UPS/FedEx/USPS/EU DIM quotes, and
 * EU PPWR Art. 24 compliance flags.
 */

const BASE_URL = (process.env.PACKOPT_API_URL || "https://packopt.xyz").replace(/\/+$/, "");
const API_KEY = (process.env.PACKOPT_API_KEY || "").trim();

export async function preLabelCartonize(order, { region = "us", carrierDiscountPct = 0, cartons = null } = {}) {
  const payload = {
    order,
    config: {
      region,
      carrier_discount_pct: carrierDiscountPct,
    },
  };
  if (cartons) payload.cartons = cartons;

  const headers = { "Content-Type": "application/json" };
  if (API_KEY) headers.Authorization = `Bearer ${API_KEY}`;

  const res = await fetch(`${BASE_URL}/api/v1/pack`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`PackOpt HTTP ${res.status}: ${await res.text()}`);
  }
  const comp = await res.json();

  return {
    order_id: order.order_id,
    parcels: comp.optimal_boxes.map((box) => ({
      box_index: box.box_index,
      carton_code: box.carton.code,
      outer_l_mm: box.carton.outer_l_mm,
      outer_w_mm: box.carton.outer_w_mm,
      outer_h_mm: box.carton.outer_h_mm,
      gross_weight_g: box.gross_weight_g,
      billable_weight: `${box.best_quote.billable_weight_display} ${box.best_quote.weight_unit}`,
      dim_triggered: box.best_quote.dim_triggered,
      recommended_carrier: box.best_quote.carrier,
      recommended_carrier_name: box.best_quote.carrier_name,
      shipping_cents: box.best_quote.shipping_cents,
      surcharge_cents: box.best_quote.surcharge_cents,
      surcharge_flags: box.best_quote.surcharge_flags,
      currency: box.best_quote.currency,
      fill_ratio_pct: Number(box.fill_ratio_pct.toFixed(1)),
      item_count: box.placements.length,
    })),
    split_arbitrage_used: comp.split_arbitrage_used,
    net_savings_cents: comp.net_savings_cents,
    net_savings_pct: Number(comp.net_savings_pct.toFixed(2)),
    ppwr_compliant: Boolean(comp.ppwr_compliant),
    ppwr_max_empty_space_pct: Number((comp.ppwr_max_empty_space_pct ?? 0).toFixed(1)),
    invariants_all_passed: Boolean(comp.invariants?.all_passed),
    solver_time_us: comp.solver_time_us,
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const result = await preLabelCartonize(
    {
      order_id: "ALLOC-NODE-5519",
      zone: 5,
      items: [
        { sku: "BLENDER-PRO", name: "Countertop Blender", length_mm: 240, width_mm: 210, height_mm: 340, weight_g: 3100, quantity: 1 },
        { sku: "GLASS-JAR-2PK", name: "Glass Pitcher Set", length_mm: 190, width_mm: 190, height_mm: 240, weight_g: 1250, quantity: 2, fragile_padding_mm: 10 },
      ],
    },
    { region: "us", carrierDiscountPct: 35 }
  );
  console.log(JSON.stringify(result, null, 2));
  if (!result.invariants_all_passed || result.parcels.length === 0) {
    process.exit(1);
  }
}
