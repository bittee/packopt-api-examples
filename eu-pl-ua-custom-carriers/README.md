# Regional & Custom Carrier 3D Cartonization (EU PPWR, InPost Paczkomat PL, Nova Poshta UA, Yamato JP)

Zero-dependency Python 3.9+ starter demonstrating PackOpt's **`region: "eu"` (EU PPWR Art. 24)** and **`region: "global"` (`CustomCarrierConfig`)** engine for regional parcel lockers, custom volumetric divisors, and edge-sum tariffs:

1. **EU PPWR Art. 24(3) + DPD/GLS/DHL (`EUR`):** Enforces `<=50%` empty-space ratio (counting void fill as empty space) and eliminates excess air volume.
2. **Poland InPost Paczkomat (`PLN`):** Models `Gabaryt A` (`640×380×80 mm`), `Gabaryt B` (`640×380×190 mm`), and `Gabaryt C` (`640×380×410 mm`) locker slot tiers directly inside 3D carton selection.
3. **Ukraine Nova Poshta (`UAH`):** Exact `DIM-4000` (`L×W×H / 4000`) volumetric billing vs. actual weight optimization.
4. **Japan Yamato Takkyubin (`JPY`):** `L+W+H` edge-sum tiers (`60 / 80 / 100 / 120 cm`).

## Run Live (Zero Dependencies, No Login)

```bash
python3 eu-pl-ua-custom-carriers/pack_regional_carriers.py
```

- **Interactive Calculators:** [EU PPWR Art. 24](https://packopt.xyz/calculators/eu-ppwr) · [InPost Gabaryt A/B/C](https://packopt.xyz/calculators/inpost-gabaryt) · [Nova Poshta DIM-4000](https://packopt.xyz/calculators/nova-poshta-dim)
- **Self-Hosted Rust OEM Source (`$1,500`) / Buyout (`$2,500`):** https://packopt.xyz/acquire
