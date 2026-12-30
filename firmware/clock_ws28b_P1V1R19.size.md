# clock P1V1R19 on ws28b: what it takes

<!-- Magic: TGXS-P1V1R19-20261230 | made by tools/sizes.py with the build -->

**Flash:** 1304.6 KB of 6144 KB for the app (21 %). **Fixed memory:** 20.3 KB data, 72.2 KB code kept in RAM.

| Part | Flash KB | Fixed data KB | Code in RAM KB |
|---|---:|---:|---:|
| the app itself | 0.0 | 0.0 | 0.0 |
| fonts | 175.9 | 0.0 | 0.0 |
| LVGL | 196.2 | 0.6 | 0.0 |
| Target-XS (board, clock, options) | 630.4 | 3.4 | 0.0 |
| texts of all parts (the linker keeps equal ones once) | 51.6 | 0.0 | 0.0 |
| C and C++ library | 43.8 | 1.0 | 2.1 |
| ESP-IDF | 201.9 | 15.4 | 70.1 |
| gaps between the parts, headers | 4.8 | 0.0 | 0.0 |

**Fonts:** tgxs_text_40 58.7 KB, tgxs_num_144 52.5 KB, tgxs_text_32 37.1 KB, tgxs_text_18 14.3 KB, lv_font_montserrat_14 13.3 KB. LVGL's signs are left out: the app draws none.

**Stacks**, from the free memory at run time: main 7168 bytes, clock 5120 bytes. Their sizes come from measurement: `boards/esp32/app/stacks.yaml`.

(C) 2026 Thomas Walloschke, secon trust consult
