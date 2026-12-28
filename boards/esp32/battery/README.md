# The lithium battery

<!-- Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `include/` | `battery.h` for apps; `battery_trend.h`: charging or discharging, plain C |
| `battery.c` | reads the voltage |
| `CMakeLists.txt` | the ESP-IDF component |

## How it works

The voltage comes from an input behind a divider, or from a gauge the user added; the gauge goes first. A straight line through the last ten minutes gives the tendency, and it counts only when it is clearly more than its own uncertainty.

## How it connects

- Pin and factor of the divider stand in the board file under `battery:`.
- Whether there is a gauge comes from the profile of `../options`.
- `../board/include/tgxs.h` includes it for the apps.

## If you change something

- The limits of the tendency are chosen, not measured yet. Who measures them on a real battery enters the values in `include/battery_trend.h` and says where they come from.
- `tests/test_options.py` runs the tendency on simulated curves.

## What not to touch

- Do not turn the voltage into a percentage. Above 3.7 V it says too little about it; only a gauge may.

(C) 2026 Thomas Walloschke, secon trust consult
