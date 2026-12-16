#!/usr/bin/env python3
"""Zero-dependency JSON-RPC 2.0 Streamable HTTP client for PackOpt Remote MCP.

Calls:
- tools/list on https://packopt.xyz/mcp
- tools/call -> compare_carrier_dim (Dec 21 UPS 50-lb AHS-Dim cliff)
- tools/call -> audit_ppwr_compliance (EU PPWR Art. 24 <=50% empty-space)
"""
from __future__ import annotations

import json
import os
import urllib.request

MCP_URL = os.environ.get("PACKOPT_MCP_URL", "https://packopt.xyz/mcp")
API_KEY = os.environ.get("PACKOPT_API_KEY")


def rpc(method: str, params: dict | None = None, req_id: int = 1) -> dict:
    payload = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    tools = rpc("tools/list")["result"]["tools"]
    print(f"Discovered {len(tools)} PackOpt MCP tools:", ", ".join(t["name"] for t in tools))

    dim_res = rpc(
        "tools/call",
        {
            "name": "compare_carrier_dim",
            "arguments": {
                "outer_l_mm": 1270,
                "outer_w_mm": 254,
                "outer_h_mm": 254,
                "gross_weight_g": 6350,
                "region": "us",
                "zone": 5,
                "is_rigid": True,
                "residential": True,
            },
        },
        req_id=2,
    )
    dim_data = json.loads(dim_res["result"]["content"][0]["text"])
    best = dim_data["quotes"][0]
    ups = next((q for q in dim_data["quotes"] if q["carrier"] == "ups_ground"), dim_data["quotes"][-1])
    print(
        f"[MCP compare_carrier_dim] Best: {best['carrier_name']} ${best['shipping_cents']/100:.2f} "
        f"(billed {best['billable_weight_display']} {best['weight_unit']}) vs "
        f"{ups['carrier_name']} ${ups['shipping_cents']/100:.2f} (billed {ups['billable_weight_display']} {ups['weight_unit']})"
    )

    ppwr_res = rpc(
        "tools/call",
        {
            "name": "audit_ppwr_compliance",
            "arguments": {
                "region": "eu",
                "order": {
                    "order_id": "EU-MCP-101",
                    "current_carton_code": "EU-500400250",
                    "items": [
                        {"sku": "COFFEE-1KG", "name": "Coffee 1kg", "length_mm": 235, "width_mm": 140, "height_mm": 90, "weight_g": 1040, "quantity": 2},
                        {"sku": "MUG-01", "name": "Ceramic Mug", "length_mm": 115, "width_mm": 115, "height_mm": 110, "weight_g": 430, "quantity": 2},
                    ],
                },
            },
        },
        req_id=3,
    )
    if ppwr_res.get("result", {}).get("isError"):
        raise SystemExit(f"MCP tool error: {ppwr_res['result']['content'][0]['text']}")
    ppwr_data = json.loads(ppwr_res["result"]["content"][0]["text"])
    base_pct = ppwr_data["baseline_parcels"][0]["empty_space_pct"]
    opt_pct = ppwr_data["optimal_parcels"][0]["empty_space_pct"]
    print(
        f"[MCP audit_ppwr_compliance] {ppwr_data['order_id']}: "
        f"void {base_pct}% -> {opt_pct}% | "
        f"compliant: {ppwr_data['baseline_compliant']} -> {ppwr_data['optimal_compliant']} | "
        f"savings: EUR {ppwr_data['net_savings_cents']/100:.2f}"
    )


if __name__ == "__main__":
    main()
