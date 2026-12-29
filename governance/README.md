# Who decided what, and why

<!-- Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `policies/` | how decisions are made: ergonomics, board variants |
| `standards/` | the values the house sets, and where it departs from a published standard |
| `exceptions/` | approved deviations: one element below the standard, on purpose |
| `variants/` | the released variants of the boards |

## How it works

Each file is Markdown or YAML with the values for the tools on top and the reasons for people below. An example: the decisions of the author for his boards. Bring a folder of your own with `TGXS_GOVERNANCE=<folder>`.

## How it connects

- `tools/resolve.py` judges a layout by `standards/` and `exceptions/`.
- `tools/variants.py` judges a board by `variants/`; `factory release` writes there.
- The verdict goes into `devapp.h`, the release list and the log of the device.

## If you change something

- A deviation names the proposal it rejects, the value it accepts, the reason, the name and the date.
- A variant is made by `factory release <MAC end> --for-all`, after the Smoketest ran well on that device. Then `python tools/tgxs.py check`.

## What not to touch

- Do not approve a deviation only so that the report turns green.
- No MAC, no serial number, no name of a customer in a file here. The repository is public.

(C) 2026 Thomas Walloschke, secon trust consult
