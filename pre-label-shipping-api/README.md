# Pre-Label Multi-Carrier Cartonization Middleware (Python & Node.js)

Drop **[PackOpt](https://packopt.xyz)** directly in front of your multi-carrier carrier allocation and label generation API (ClickPost, ShipEngine, EasyPost, ShipStation, or internal WMS/TMS) with **zero dependencies**.

## Why Pre-Label?

Post-purchase & multi-carrier shipping APIs allocate carriers and generate labels **after** parcel dimensions are chosen. Running PackOpt pre-label (`31 µs` p50 US Olist / `170 µs` p50 across 1,000,000 multi-item real-SKU baskets, `<40 MB` live RSS) computes:

- Exact `parcels[]` outer dimensions (`mm`) and gross weights (`g`) ready for downstream carrier rate/label APIs
- Automatic **multi-box split arbitrage** (e.g., splitting a blender + 2 fragile glass pitchers saves **$16.05 / 31.5% net** in **302 µs** even at a 35% carrier discount)
- **EU PPWR Art. 24(3)** `<=50%` empty-space compliance flag (`52 µs` solve on EU orders)
- `11/11` verified physics & integer-cent accounting invariants (`0 / 972,681` failures across `1,297,288` real-SKU benchmark orders)

## Run Live (Zero Signup, Zero Installs)

```bash
# Python 3.9+ (stdlib only)
python3 pre-label-shipping-api/pre_label_middleware.py

# Node.js 20+ (native fetch only)
node pre-label-shipping-api/pre_label_middleware.mjs
```

Point `PACKOPT_API_URL=http://127.0.0.1:8784` to swap from the hosted API to a self-hosted pure-Rust OEM container (`$1,500` one-time source license, zero per-label royalties: https://packopt.xyz/acquire).
