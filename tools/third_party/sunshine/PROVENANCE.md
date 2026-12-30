# CycloneDX Sunshine: where this copy comes from

<!-- Target-XS P1V1R19 | Magic: TGXS-P1V1R19-20261230 | (C) 2026 Thomas Walloschke, secon trust consult (this note only) -->

| | |
|---|---|
| Project | CycloneDX Sunshine, shows an SBOM as a page |
| Source | https://github.com/CycloneDX/Sunshine |
| Commit | `beaab3faf2bab234069a8677fc627de2f0f01a3d` |
| File | `sunshine.py`, unchanged |
| SHA-256 | `a2ca519f3b19c684d58dfa33f2066718d9364b12de62d15dda6b1f320f26a7a7` |
| Licence | Apache License 2.0, `LICENSE` in this folder |
| Authors | Luca Capacci, contributor Mattia Fierro |
| Use | on the PC only, by `tools/sbom_report.py`; nothing of it is in a firmware |

`tools/sbom_report.py` compares the SHA-256 before every run. To take a newer one: replace `sunshine.py` and `LICENSE`, enter commit
and SHA-256 here and in `tools/sbom_report.py`, then make a page and look at it.
