# smoketest P1V1R20 on ws43b: what it takes

<!-- Magic: TGXS-P1V1R20-20270102 | made by tools/sizes.py with the build -->

**Flash:** 639.6 KB of 6144 KB for the app (10 %). **Fixed memory:** 19.9 KB data, 71.8 KB code kept in RAM.

| Part | Flash KB | Fixed data KB | Code in RAM KB |
|---|---:|---:|---:|
| the app itself | 3.4 | 0.1 | 0.0 |
| fonts | 112.1 | 0.0 | 0.0 |
| LVGL | 197.4 | 0.6 | 0.0 |
| Target-XS (board, clock, options) | 30.7 | 3.1 | 0.0 |
| texts of all parts (the linker keeps equal ones once) | 50.3 | 0.0 | 0.0 |
| C and C++ library | 43.8 | 1.0 | 2.1 |
| ESP-IDF | 197.1 | 15.2 | 69.7 |
| gaps between the parts, headers | 4.8 | 0.0 | 0.0 |

**Fonts:** tgxs_text_32 37.1 KB, tgxs_text_28 29.6 KB, tgxs_text_24 22.5 KB, lv_font_montserrat_14 13.3 KB, tgxs_text_14 9.5 KB. LVGL's signs are left out: the app draws none.

**Stacks**, from the free memory at run time: main 7168 bytes, clock 5120 bytes. Their sizes come from measurement: `boards/esp32/app/stacks.yaml`.

(C) 2026 Thomas Walloschke, secon trust consult
