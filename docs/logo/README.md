# The logo of Target-XS

<!-- Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../README.md)

## What is here

| file | what |
|---|---|
| `target-xs-logo-light.svg`, `target-xs-logo-light.png` | mark and name, for a light ground |
| `target-xs-logo-dark.svg`, `target-xs-logo-dark.png` | the same for a dark ground |
| `target-xs-mark-light.svg`, `target-xs-mark-dark.svg` | the mark alone |
| `target-xs-icon.svg`, `target-xs-icon.png`, `favicon.ico` | the mark on its own ground, for tabs and apps |

## How it connects

- The README shows the logo, light or dark as the reader's system is.
- `tools/live/page.html` has the mark and the icon built in: the page has to open without a network.
- `apps/smoketest/logo.png` is `target-xs-mark-dark.svg` as a PNG without a ground: it wanders over the strip on page 2.

## If you change something

- Change all of them together, those two copies as well.

## What not to touch

- The logo stands for this project. An app or a fork takes a logo of its own; see [NOTICE.md](../../NOTICE.md).
