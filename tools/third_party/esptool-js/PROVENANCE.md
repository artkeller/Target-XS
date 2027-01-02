# esptool-js: where this copy comes from

<!-- Target-XS P1V1R20 | Magic: TGXS-P1V1R20-20270102 | (C) 2026 Thomas Walloschke, secon trust consult (this note only) -->

| | |
|---|---|
| Project | esptool-js by Espressif Systems, speaks to the boot loader of the ESP chips from a browser |
| Source | https://github.com/espressif/esptool-js, npm package `esptool-js` 0.8.1 |
| File | `bundle.js`, unchanged |
| SHA-256 | `a19b9baeb7a29aeb497f60aa547c207a975d60d0f6360a3f1d5644d9beec14df` |
| Licence | Apache License 2.0, `LICENSE` in this folder. In the bundle as well: pako (MIT and Zlib), atob-lite, esp-flasher-stub |
| Use | in the browser only, inside `docs/onboard.html`; nothing of it is in a firmware |

`tools/onboard.py` compares the SHA-256 before it makes the page.
