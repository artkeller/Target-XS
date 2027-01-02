# The tools on the PC

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `tgxs.py` | check, decide, generate: the centre of it all |
| `resolve.py` | maps an app's design to each board and judges it |
| `cleaner.py` | does the code of an app go with its `requires.yaml`? Heals what can be healed, says the rest |
| `words.py` | the messages in German, for the studio |
| `preview.py` | the app's screen on every board, as pictures |
| `preview/` | the stand-ins the preview is compiled with |
| `live.py` | the app running in the browser, on every board, as one file |
| `studio.py` | the same beside the files of the app: change one, save, and it is built again; without a name: all apps |
| `png.py` | the pictures of an app, its logo and the one behind its page: from PNG to what LVGL draws, scaled for the board |
| `template/` | the app a new one begins with; also section 11 of the model |
| `live/` | the page and what runs the app in it |
| `factory.py` | everything that talks to a board; behind `factory.cmd` and `factory.sh` |
| `imagecheck.py` | what is inside a backup of the flash |
| `clocklink.py` | the line that sets a clock |
| `variants.py` | known, to the doctor, or foreign |
| `sizes.py` | what an image takes, after each build |
| `sbom.py` | what an image is made of, after each build |
| `sbom_parts.yaml` | the parts of others an image can contain, by where their sources lie |
| `sbom_report.py` | a page to look at from an SBOM |
| `boardbom.py` | what a board is made of, and the Integration BOM of an image with its board |
| `sbom_assets.lock.json` | the web libraries of that page, with SHA-256 |
| `onboard.py` | the onboarding page: a new board says who it is, a person says what is on its screen |
| `onboard/` | what that page is made of |
| `mksite.py` | collects the website: the first page out of `web/`, and the pages of `docs/` |
| `third_party/` | CycloneDX Sunshine and esptool-js, unchanged |
| `lvgl.py` | fetches LVGL, pinned to one commit |
| `requirements.txt` | the Python packages, pinned |
| `requirements-kit.txt` | what the live preview fetches, and on Windows the preview: a compiler and Pillow, pinned |
| `settime.template.html` | `docs/settime.html` before the zones are put in |
| `mktz.py` | makes the time zone files |
| `mkfont.py` | makes the bitmap font |
| `mkuifont.py` | makes the fonts of LVGL apps |
| `mkmodel.py` | makes `docs/target-xs-model.md` and `docs/target-xs-examples.md` |
| `target-xs-model.template.md` | the model before the parts from the sources are put in |
| `target-xs-examples.template.md` | the same for the larger examples |
| `mkhero.py` | makes `docs/hero.png` |

## How it works

Two kinds. Tools you call: `tgxs.py`, `resolve.py`, `preview.py`, and `factory.py` through `factory.cmd` or `factory.sh`, which brings its own Python environment. Tools that make a file of this repository: everything with `mk` in front; call them only when their source has changed.

## How it connects

- `build.sh` calls `cleaner.py`, then `tgxs.py gen`, then ESP-IDF, then `sizes.py`, `sbom.py` and for an app `boardbom.py`, and with `--all` `sbom_report.py`.
- Only `factory.py` opens a serial port, and only while a command runs.

## If you change something

- Each file says in its first lines what it does and how it is called.
- A new or changed message of `resolve.py`: its German line in `words.py`; `tests/test_cleaner.py` looks for it.
- A new library in an image: `sbom.py` stops when it does not know a ready-made library. Say in `sbom_parts.yaml` whose it is.
- A new part on a board: `boards/esp32/parts.yaml`, then `python tools/boardbom.py boards`.
- `tests/run_tests.sh`; for `factory.py` above all `tests/test_factory_qemu.py`.

## What not to touch

- Nothing is installed outside `_local/`, nothing asks for sudo, nothing starts by itself.
- `factory.py` flashes nothing without a backup of that board. Leave that lock in place.
- Do not edit `third_party/`; its `PROVENANCE.md` says how to take a newer one.

(C) 2026 Thomas Walloschke, secon trust consult
