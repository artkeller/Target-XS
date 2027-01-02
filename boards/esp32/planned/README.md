# Boards that come next

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `*.yaml` | one note per board, with its sources |

## How it works

Notes, not board files: what the papers say, how the board might be recognised, what has to be found out first. Nothing is built from them.

## How it connects

- `docs/HARDWARE.md` lists them.
- On a board that fits none of ours, the analyzer and `factory probe --ask` also look at the buses named under `markers:`. They only record.

## If you change something

- When the board is on the table: take its fingerprint with `factory probe` before anything else touches it, then make a file in `../devices/` and delete the note here.

## What not to touch

- Do not copy a value from here into a board file without checking it.

(C) 2026 Thomas Walloschke, secon trust consult
