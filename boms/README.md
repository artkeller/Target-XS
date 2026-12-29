# What the boards are made of, for programs

<!-- Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `*.cdx.json` | the board BOM of one released variant, `<board>-<variant>`, CycloneDX 1.6 |

To read: [docs/BOMS.md](../docs/BOMS.md).

## How it works

`tools/boardbom.py` takes a variant a person released (`governance/variants`: what a real board answered), the board file and the names in `boards/esp32/parts.yaml`. Each part says how it is known: `tgxs:presence` (is it there?), `tgxs:identity` (what is it?) and `tgxs:evidence` (what was seen).

## How it connects

- `build.sh` joins the SBOM of an image with the board BOM: `firmware/<image>.<variant>.integration.cdx.json`, the Integration BOM. It names both by number and SHA-256.
- `tests/test_boms.py` compares the files here with what the tool would write now.

## If you change something

- Not by hand. Change the variant, the board file or `boards/esp32/parts.yaml`, then `python tools/boardbom.py boards`.
- After that every Integration BOM is out of date: its hash of the board BOM no longer holds. Build the images again.

## What not to touch

- Nothing that tells one board from its sister comes in here: no MAC address, no serial number.
- No vulnerabilities. They change, these lists do not; they belong into a VEX document that points here by BOM-Link.
- Nothing is called measured that did not answer.

(C) 2026 Thomas Walloschke, secon trust consult
