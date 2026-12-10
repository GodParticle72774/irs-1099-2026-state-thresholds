# 2026 US 1099-NEC & 1099-K State Thresholds Validator (IRS IRIS / OBBBA)

Deterministic, zero-dependency Python CLI + JSON Schema + 2026 statutory ruleset validator for **Tax Year 2026 Form 1099-NEC, Form 1099-K, IRS IRIS e-filing (post-FIRE retirement), and Sub-$2,000 CF/SF Dead-Zone detection**.

> **Circular 230 Notice:** Informational compliance software utility only. Not tax, accounting, or legal advice. Verify final filings with a qualified CPA or state DOR bulletin.

## Why 2026 Breaks Legacy 1099 Scripts & LLM Prompts

1. **IRS FIRE Permanently Retired (Nov 19, 2026):** **IRS IRIS** (`IRIS_XML`) is the sole federal electronic filing system starting January 1, 2027 (mandatory for `>= 10` aggregate information returns).
2. **Federal OBBBA `$2,000` Threshold Creates the Sub-$2,000 CF/SF Dead-Zone:** Federal Form 1099-NEC moved to `$2,000`, while Tier-1 states (`DC`, `MS`, `MT`, `OK`, `MO`, and others) retain lower state thresholds (`$600–$1,200`). When you pay a contractor `$1,500`, **no federal 1099-NEC is filed**, so the IRS Combined Federal/State Filing (**CF/SF**) program **will NOT forward a copy to the state**—forcing direct state portal submission (`PUB_1220` or `IRIS_XML`) by February/March 2027.
3. **2026 Statutory Drift:** States like **Missouri** (`RSMo 143.591`, `$1,200` direct MyTax Missouri), **Montana** (`$600` direct TAP `IRIS_XML`), and **Mississippi** (`$600` sub-$2,000 direct TAP + practitioner advisory) diverge sharply from outdated 2024/2025 training data in general-purpose LLMs.

## Included 5-State MIT Sample (`rules_sample_5_states.json`)

| State | 2026 1099-NEC Threshold | CF/SF Sub-$2,000 Dead-Zone? | Direct Portal | Export Format | Statutory Due Date |
| :--- | :---: | :---: | :--- | :---: | :---: |
| **DC** | `$600` | **YES** | MyTax.DC.gov | `PUB_1220` | `2027-02-01` |
| **MO** | `$1,200` *(if federal filing required)* | **NO** *(RSMo 143.591)* | MyTax Missouri | `PUB_1220` | `2027-03-01` |
| **MS** | `$600` | **YES** | Mississippi TAP | `PUB_1220` | `2027-02-01` |
| **MT** | `$600` | **YES** | Montana TAP | `IRIS_XML` | `2027-02-01` |
| **OK** | `$750` | **YES** | Oklahoma OkTAP | `PUB_1220` | `2027-02-01` |

## Quick Start (Zero Dependencies, Python 3.10+)

```bash
python validate_1099.py --input sample_payees.csv --fail-on-dead-zone
```

Exit codes:
- `0`: Batch evaluated cleanly (or `--fail-on-dead-zone` not set).
- `2`: One or more **Sub-$2,000 CF/SF Dead-Zone** traps detected (use directly in CI/CD pipelines).

## Full 51-Jurisdiction Pack, Form 1099-DA Crypto Pack, Hosted API & Offline Windows Desktop App

- **Full 51-State Statutory Ruleset JSON + 51-State Test Vectors Pack (`$49` one-time):** All 50 US States + DC (`schema_version 2026.2.0`, verified Dec 10, 2026), JSON Schema, and regression suite -> **[Get the Full 51-State Pack on Polar.sh ($49)](https://buy.polar.sh/polar_cl_gsz9TMlxqXOV3wIUFpUNJKu8BcwPqm9dpYkft0GjCxO)**
- **TY2026 IRS Form 1099-DA Digital Asset Lot-Splitter & IRIS Pack (`$59` one-time):** Deterministic 4-bucket single-sale lot splitting (FIFO/HIFO/SpecID), `$10k` stablecoin / `$600` PDAP all-or-nothing / `$600` NFT de minimis cliffs, DTIF/TIN masking & 40 adversarial test vectors -> **[Get the 1099-DA 40-Vector Pack on Polar.sh ($59)](https://buy.polar.sh/polar_cl_n4bVIJnOf8g3nLCsKUeEy60m3lHwzQAmL2IRG1QN5ur)** (MIT 5-vector starter: https://github.com/GodParticle72774/irs-1099-da-2026-crypto-iris-pack)
- **Hosted REST / MCP API (51 Jurisdictions, Edge Latency):**
  - Zyla API Hub (`ID 16338`, MCP-ready): https://zylalabs.com/api-marketplace/other/us+tax+2026+form+1099+state+thresholds+api/16338
  - Cloudflare Edge OpenAPI & AEO Discovery: https://rapid-zyla-edge-api.godparticle.workers.dev/llms.txt
- **Zero-Egress Offline Windows 11 App (No Cloud TIN Upload):**
  - **DockPack LocalVault** on Microsoft Store: https://apps.microsoft.com/detail/9NQ0N96R7HM1

## License

MIT License — see [LICENSE](LICENSE).
