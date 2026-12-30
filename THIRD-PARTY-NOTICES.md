# Third-party notices

<!-- Target-XS P1V1R17 | Magic: TGXS-P1V1R17-20261230 | (C) 2026 Thomas Walloschke, secon trust consult -->

Nothing below is copied into this repository except where said; the tools are installed or used from their own sources.

| Part | Use here | Licence |
|---|---|---|
| ESP-IDF 5.5.6 (Espressif) | builds the Smoketest app; linked into the firmware images. It carries parts of others, among them FreeRTOS (MIT), TLSF (BSD-3-Clause), Mbed TLS (Apache-2.0 or GPL-2.0-or-later; used here under Apache-2.0) and the Xtensa HAL (MIT). Which of them an image contains is in its SBOM | Apache-2.0 |
| Newlib 4.3.0; libgcc and libstdc++ 14.2.0 | the C and C++ library, from Espressif's compiler package; linked into the firmware images | Newlib: several BSD-style licences; GCC: GPL-3.0-or-later with the GCC Runtime Library Exception 3.1 |
| esptool 5.1.0 (Espressif) | installed by `factory.cmd` / `factory.sh` into `_local/venv`; reads and writes the flash | GPL-2.0-or-later (used as a separate program, not shipped) |
| PyYAML 6.0.5 | reads the device files | MIT |
| jsonschema 4.25.1 | checks the board files and app manifests against `schema/board.schema.json` and `schema/app.schema.json` | MIT |
| tzdata 2026.6 (IANA time zone database 2026f) | `tools/mktz.py` makes `catalog/timezones.json`, the boards' tables and `docs/settime.html` from it; the rules are in the firmware | IANA data: public domain; the package: Apache-2.0 |
| tzlocal 5.4.5 | the PC's time zone as an IANA name | MIT |
| Zig 0.17.1 (package `ziglang`; brings Clang and the mingw-w64 C library) | the compiler of `tools/live.py` and `tools/studio.py`, and of `tools/preview.py` on Windows; fetched by the user's own call, not in this repository and not in the firmware | MIT; LLVM/Clang: Apache-2.0 with LLVM exception |
| wasi-libc (with parts of musl) and LLVM's libc++, from that compiler | linked into the programs in `docs/live.html`, together with LVGL and the fonts named here; not in the firmware | MIT; Apache-2.0 with LLVM exception |
| Pillow | `tools/preview.py` only: writes the preview pictures (not needed for building or flashing) | MIT-CMU (HPND) |
| LVGL 9.4.0 (LVGL Kft) | linked into the images of apps with `ui: lvgl`; fetched by `tools/lvgl.py`, not in this repository. LVGL contains further parts under their own licences: see its COPYRIGHTS.md. The QR codes are drawn by one of them, the QR Code generator library of Project Nayuki (MIT) | MIT |
| Montserrat Medium | `tools/mkuifont.py` makes `ui/fonts/*.c` from it (in this repository, in the firmware of LVGL apps) | SIL Open Font License 1.1, `ui/fonts/OFL.txt` |
| Font Awesome Free 5 (Fonticons, Inc.) | the 60 signs LVGL uses: `tools/mkuifont.py --signs` makes `ui/fonts/tgxs_sym_*.c` from the font file in LVGL (in this repository, in the firmware of LVGL apps). Font Awesome is a trademark of its owner; not affiliated | SIL Open Font License 1.1, `ui/fonts/OFL.txt` |
| JetBrains Mono | subset of 19 characters in `tests/keys_app/fonts`, an example of an app's own font (licence beside it) | SIL Open Font License 1.1 |
| JetBrains Mono, Montserrat Bold | `tools/mkhero.py` fetches them to draw `docs/hero.png`; not in this repository or the firmware | SIL Open Font License 1.1 |
| lv_font_conv 1.5.3 | only to make those fonts anew | MIT |
| DejaVu Sans Mono | `tools/mkfont.py` renders it into the 8 × 16 bitmap font `boards/esp32/board/font8x16.c` (in the firmware) | Bitstream Vera licence with DejaVu changes in the public domain: free to use and embed |
| CycloneDX Sunshine (Luca Capacci, Mattia Fierro) | `tools/sbom_report.py` makes the pages `firmware/*.sbom.html` with it; in this repository, unchanged: `tools/third_party/sunshine/` | Apache-2.0 |
| Bootstrap 5.3.2, jQuery 3.7.1, DataTables 1.13.7 (with Bootstrap 5 styling and Buttons 2.4.2), JSZip 3.10.1, Apache ECharts 5.5.1 | inside the pages `firmware/*.sbom.html`; not in the firmware. Files and SHA-256: `tools/sbom_assets.lock.json` | MIT; JSZip: MIT or GPL-3.0 (used here under MIT); ECharts: Apache-2.0 |

Board facts (pins, timings, register tables) come from the vendors' published documentation and examples, and
from measurements on our boards; each value in `boards/esp32/devices/*.yaml` says which. No vendor code is included: the
drivers in `boards/esp32/` are our own.
