# Third-party notices

<!-- Target-XS P1V1R8 | Magic: TGXS-P1V1R8-20261226 | (C) 2026 Thomas Walloschke, secon trust consult -->

Nothing below is copied into this repository except where said; the tools are installed or used from their own sources.

| Part | Use here | Licence |
|---|---|---|
| ESP-IDF 5.5 (Espressif) | builds the Smoketest app; linked into the firmware images | Apache-2.0 |
| esptool 5.1.0 (Espressif) | installed by `factory.cmd` / `factory.sh` into `_local/venv`; reads and writes the flash | GPL-2.0-or-later (used as a separate program, not shipped) |
| PyYAML 6.0.3 | reads the device files | MIT |
| jsonschema 4.25.1 | checks the board files and app manifests against `schema/board.schema.json` and `schema/app.schema.json` | MIT |
| tzdata 2026.6 (IANA time zone database 2026f) | `tools/mktz.py` makes `catalog/timezones.json`, the boards' tables and `docs/settime.html` from it; the rules are in the firmware | IANA data: public domain; the package: Apache-2.0 |
| tzlocal 5.4.5 | the PC's time zone as an IANA name | MIT |
| Pillow | `tools/preview.py` only: writes the preview pictures (not needed for building or flashing) | MIT-CMU (HPND) |
| DejaVu Sans Mono | `tools/mkfont.py` renders it into the 8 × 16 bitmap font `apps/smoketest/main/font8x16.c` (in the firmware) | Bitstream Vera licence with DejaVu changes in the public domain: free to use and embed |

Board facts (pins, timings, register tables) come from the vendors' published documentation and examples, and
from measurements on our boards; each value in `boards/esp32/devices/*.yaml` says which. No vendor code is included: the
drivers in `apps/smoketest/main` and `boards/esp32/` are our own.
