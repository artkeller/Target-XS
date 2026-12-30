# The shared words

<!-- Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `capabilities.yaml` | what a board can offer an app |
| `properties.yaml` | the quantities a board has, with units |
| `connectors.yaml` | plugs: names, pitch, what fits what |
| `options/` | parts a user can add, one file each |
| `timezones.json` | the time zones of the world; generated |

## How it works

Apps and boards never name each other. An app asks for a capability, a board says that it has it, and `tools/tgxs.py match` compares. Nothing here names a chip or a pin.

## How it connects

- `schema/app.schema.json` lists the same capabilities; the tests check that both agree.
- `boards/esp32/devices/*.yaml` say which board has what.
- `docs/BOARDS.md` and `docs/HARDWARE.md` are made from this.

## If you change something

- A new capability: here, in `schema/app.schema.json`, and in `capabilities()` of `tools/tgxs.py`; then give the apps their function in `tgxs.h`.
- A new part or plug: the end of `docs/HARDWARE.md` says how.

## What not to touch

- Do not rename a capability: apps in other repositories use the word.
- Do not edit `timezones.json`; run `python tools/mktz.py`.

(C) 2026 Thomas Walloschke, secon trust consult
