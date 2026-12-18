# Unified CI Packaging Gate (`EU PPWR Art. 24` + `US 2027 UPS/FedEx 50-lb AHS-Dim`)

Zero-dependency Python 3.9+ validator and drop-in GitHub Actions workflow (`github-action.yml`) that catches **EU PPWR Article 24(3) (`>50%` empty-space)** violations and **US Dec 21, 2026 UPS / Jan 18, 2027 FedEx 50-lb AHS-Dim (`L > 48"`, `2nd > 30"`, `L+G > 105"`, `Cubic > 10,368 in³`)** cliffs in pull requests before bad SKU-to-box mappings hit the warehouse floor.

## Quick Start

```bash
# 1. Pure offline CI gate (exact integer math, zero network calls)
python3 ci-packaging-gate/validate_packaging.py \
  ci-packaging-gate/sample_catalog.csv \
  --check-eu-ppwr --check-us-ahs --markdown

# 2. Enrich with live carrier rate spreads from PackOpt MCP + fail CI on violations
python3 ci-packaging-gate/validate_packaging.py \
  ci-packaging-gate/sample_catalog.csv \
  --check-eu-ppwr --check-us-ahs --live --strict
```

When `--markdown` is set inside GitHub Actions, the table is automatically appended to `$GITHUB_STEP_SUMMARY`.

## Verified Live Output (`sample_catalog.csv`)

| SKU | Region | Void % | Status | Check Details | Live Carrier Quote |
| --- | :---: | ---: | :---: | --- | --- |
| `EU-SERUM-4PK` | EU | 46.0% | ✅ PASS | PPWR OK (46.0% void) | DPD Classic EU €10.92 (spread €1.08) |
| `EU-CANDLE-OVERBOX` | EU | 91.8% | ❌ FAIL | EU PPWR Art.24 FAIL (91.8% void > 50.0%) | GLS EuroBusiness €11.68 (spread €1.69) |
| `EU-BOOK-SET` | EU | 19.3% | ✅ PASS | PPWR OK (19.3% void) | GLS EuroBusiness €10.65 (spread €0.65) |
| `US-MUG-COMPACT` | US | 20.8% | ✅ PASS | USPS Cubic <=0.50ft³ | USPS Ground Advantage $7.12 (spread $18.65) |
| `US-GOLF-TUBE-49` | US | 15.8% | ❌ FAIL | US 2027 AHS-Dim FAIL: L>48" (50lb AHS) | USPS Ground Advantage $49.19 (spread $398.09) |
| `US-COFFEE-CUBIC` | US | 17.3% | ✅ PASS | USPS Cubic <=0.50ft³ | USPS Ground Advantage Cubic $7.45 (spread $19.57) |

## Need Automatic Right-Sizing Instead of Manual Fixes?

- **Live 3D Browser Workbench & Calculators:** https://packopt.xyz
- **Live Carrier DIM & EU PPWR Remote MCP (`8` tools, zero signup):** https://github.com/bittee/packopt-mcp
- **Self-Hosted Pure-Rust OEM License (`$1,500` one-time):** https://packopt.xyz/acquire
