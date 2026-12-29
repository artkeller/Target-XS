# The project around any app

<!-- Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `CMakeLists.txt` | the ESP-IDF project; takes the app from outside |
| `main/` | takes every source of the app's `main/`, and what its manifest names |
| `sdkconfig.common` | settings every app gets |
| `sdkconfig.lvgl` | further ones for apps with LVGL |
| `partitions_app3.csv` | 3 MB for the app, on boards with 4 MB flash |
| `partitions_app6.csv` | 6 MB for the app |
| `stacks.yaml` | the size of each stack, with the measurement it comes from |

## How it works

An app brings no build files. `build.sh` calls this project with the folder of the app and the folder of its generated headers, and puts the result into the app's own `out/<board>/`.

## How it connects

- In: `devcfg.h`, `devapp.h`, `app.cmake` and `sdkconfig.needs`, written by `tools/tgxs.py gen`.
- Out: the image; then `tools/sizes.py` says what it takes and `tools/sbom.py` what it is made of.
- The paths of the PC are taken out of the image, so the same sources give the same bytes in any folder.

## If you change something

- A setting for one app goes into that app's `sdkconfig.app`, not here.
- A stack is never guessed: enter the new measurement in `stacks.yaml`, then `python tools/tgxs.py check` says what size the rule gives.

## What not to touch

- Do not change the partition table lightly: the NVS keeps the touch calibration, and it survives an update only at the same place and size.
- `dependencies.lock` appears by itself while building and is not part of a release.

(C) 2026 Thomas Walloschke, secon trust consult
