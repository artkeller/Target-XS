# smoketest P1V1R13 on fnk0114b: what it takes

<!-- Magic: TGXS-P1V1R13-20261228 | made by tools/sizes.py with the build -->

**Flash:** 538.6 KB of 3072 KB for the app (18 %). **Fixed memory:** 17.5 KB data, 59.2 KB code kept in RAM.

| Part | Flash KB | Fixed data KB | Code in RAM KB |
|---|---:|---:|---:|
| the app itself | 3.0 | 0.1 | 0.0 |
| fonts | 47.7 | 0.0 | 0.0 |
| LVGL | 197.4 | 0.6 | 0.0 |
| Target-XS (board, clock, options) | 29.4 | 3.6 | 0.0 |
| texts of all parts (the linker keeps equal ones once) | 45.8 | 0.0 | 0.0 |
| C and C++ library | 41.3 | 0.9 | 1.2 |
| ESP-IDF | 169.6 | 12.3 | 58.0 |
| gaps between the parts, headers | 4.4 | 0.0 | 0.0 |

**Fonts:** lv_font_montserrat_14 13.3 KB, tgxs_text_16 11.7 KB, tgxs_text_14 9.5 KB, tgxs_text_12 7.8 KB, tgxs_text_9 5.3 KB. LVGL's signs are left out: the app draws none.

**Stacks**, from the free memory at run time: main 7168 bytes, clock 4096 bytes, sound 3072 bytes. Their sizes come from measurement: `boards/esp32/app/stacks.yaml`.

(C) 2026 Thomas Walloschke, secon trust consult
