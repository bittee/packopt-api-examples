#!/usr/bin/env node
/**
 * Zero-dependency Node.js 20+ Shopify CarrierService Webhook -> PackOpt 3D Cartonization
 *
 * Receives Shopify's POST carrier-service rate request, resolves SKU dimensions,
 * packs all line items in 3D via PackOpt (POST /api/v1/pack), and returns exact
 * Shopify checkout `rates[]` sorted by cheapest real carrier landed cost.
 *
 * Run live self-test (no server needed):
 *   node shopify-carrier-service/server.mjs --selftest
 *
 * Run webhook server:
 *   PORT=8787 PACKOPT_API_KEY=pk_... node shopify-carrier-service/server.mjs
 */

import http from "node:http";

const BASE_URL = (process.env.PACKOPT_API_URL || "https://packopt.xyz").replace(/\/$/, "");
const API_KEY = process.env.PACKOPT_API_KEY;
const PORT = Number(process.env.PORT || 8787);

// Replace with your ERP / Shopify metafields lookup (dimensions in mm)
const SKU_DIMENSIONS_MM = {
  "BOOT-US10": { l: 330, w: 225, h: 125, upright_only: false },
  "CANDLE-300G": { l: 92, w: 92, h: 108, upright_only: true },
  "THERMOS-32OZ": { l: 95, w: 95, h: 265, upright_only: true },
  "DEFAULT": { l: 200, w: 150, h: 100, upright_only: false },
};

const COUNTRY_TO_REGION = {
  US: "us",
  CA: "ca",
  GB: "uk",
  AU: "au",
};

function resolveRegion(countryCode) {
  const cc = String(countryCode || "US").toUpperCase();
  if (COUNTRY_TO_REGION[cc]) return COUNTRY_TO_REGION[cc];
  return "eu";
}

function mapShopifyItems(items) {
  return items.map((item, idx) => {
    const sku = String(item.sku || `SKU-${idx + 1}`);
    const dims = SKU_DIMENSIONS_MM[sku] || SKU_DIMENSIONS_MM.DEFAULT;
    const props = item.properties || {};
    return {
      sku,
      name: String(item.name || sku),
      length_mm: Number(props._length_mm || dims.l),
      width_mm: Number(props._width_mm || dims.w),
      height_mm: Number(props._height_mm || dims.h),
      weight_g: Math.max(1, Number(item.grams || 500)),
      quantity: Math.max(1, Number(item.quantity || 1)),
      upright_only: Boolean(dims.upright_only),
    };
  });
}

async function quoteShopifyRateRequest(shopifyPayload) {
  const rate = shopifyPayload?.rate || {};
  const items = mapShopifyItems(rate.items || []);
  if (items.length === 0) return { rates: [] };

  const region = resolveRegion(rate.destination?.country || rate.origin?.country);
  const headers = { "Content-Type": "application/json", Accept: "application/json" };
  if (API_KEY) headers.Authorization = `Bearer ${API_KEY}`;

  const res = await fetch(`${BASE_URL}/api/v1/pack`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      region,
      order: {
        order_id: `SHOPIFY-${Date.now()}`,
        zone: 5,
        items,
      },
    }),
  });
  if (!res.ok) {
    throw new Error(`PackOpt HTTP ${res.status}: ${await res.text()}`);
  }
  const pack = await res.json();

  // Aggregate per-carrier total across all packed boxes in the order
  const boxCodes = pack.optimal_boxes.map((b) => b.carton.code).join(" + ");
  const carrierTotals = new Map();
  for (const box of pack.optimal_boxes) {
    for (const q of box.all_quotes || []) {
      const prev = carrierTotals.get(q.carrier) || {
        service_name: q.carrier_name,
        service_code: `PACKOPT_${q.carrier.toUpperCase()}`,
        total_cents: 0,
        currency: q.currency || rate.currency || "USD",
        boxes_quoted: 0,
      };
      prev.total_cents += Number(q.shipping_cents || 0);
      prev.boxes_quoted += 1;
      carrierTotals.set(q.carrier, prev);
    }
  }

  const rates = [...carrierTotals.values()]
    .filter((c) => c.boxes_quoted === pack.optimal_boxes.length)
    .sort((a, b) => a.total_cents - b.total_cents)
    .map((c) => ({
      service_name: c.service_name,
      service_code: c.service_code,
      total_price: String(c.total_cents), // Shopify expects integer cents as string
      description: `3D packed in ${pack.optimal_boxes.length} carton(s) [${boxCodes}] in ${pack.solver_time_us} us`,
      currency: c.currency,
    }));

  return { rates, meta: { solver_time_us: pack.solver_time_us, box_codes: boxCodes, ppwr_compliant: pack.ppwr_compliant } };
}

async function runSelfTest() {
  const sampleWebhook = {
    rate: {
      origin: { country: "US", postal_code: "90001", province: "CA" },
      destination: { country: "US", postal_code: "10001", province: "NY" },
      currency: "USD",
      items: [
        { name: "Waterproof Hiking Boot", sku: "BOOT-US10", quantity: 1, grams: 1250 },
        { name: "Insulated Bottle 32oz", sku: "THERMOS-32OZ", quantity: 2, grams: 480 },
      ],
    },
  };
  const { rates, meta } = await quoteShopifyRateRequest(sampleWebhook);
  console.log(`[Shopify CarrierService] Packed [${meta.box_codes}] in ${meta.solver_time_us} us | ${rates.length} carrier rate(s):`);
  for (const r of rates.slice(0, 4)) {
    console.log(`  ${r.service_name.padEnd(24)} | ${r.currency} $${(Number(r.total_price) / 100).toFixed(2)} | ${r.description}`);
  }
}

if (process.argv.includes("--selftest")) {
  runSelfTest().catch((err) => {
    console.error(err);
    process.exit(1);
  });
} else {
  const server = http.createServer(async (req, res) => {
    if (req.method !== "POST" || req.url !== "/shopify/rates") {
      res.writeHead(404, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: "POST /shopify/rates expected" }));
      return;
    }
    try {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const payload = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      const { rates } = await quoteShopifyRateRequest(payload);
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ rates }));
    } catch (err) {
      res.writeHead(502, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: String(err.message || err) }));
    }
  });
  server.listen(PORT, "127.0.0.1", () => {
    console.log(`PackOpt Shopify CarrierService listening on http://127.0.0.1:${PORT}/shopify/rates`);
  });
}
