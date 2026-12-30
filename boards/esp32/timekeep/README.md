# The clock service

<!-- Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../../../README.md)

## What is here

| file | what |
|---|---|
| `include/` | `timekeep.h` is for apps; `tz.h`, `timelink.h`, `pcf85063.h` and `rtc_battery.h` hold the parts without any hardware in them |
| `timekeep.c` | the service: RTC, zone, console |
| `timelink.c` | the line a PC sends to set the clock |
| `localtime.c` | a moment as date and time |
| `localtime.h` | its header, inside the service |
| `tz.c` | the offset from UTC at a moment |
| `tz_data.c` | the time zones of the world; generated |
| `CMakeLists.txt` | the ESP-IDF component |

## How it works

The RTC holds UTC. Local time is worked out from the zone's rule each time it is shown, so daylight saving time needs no switch. A small task listens on the console for `clock?` and `settime`. Whether the RTC battery holds is judged by what the clock did while the board was off.

## How it connects

- `tools/clocklink.py` and `docs/settime.html` speak the same line as `timelink.c`.
- `tools/mktz.py` makes `tz_data.c`, `catalog/timezones.json` and the web page from the IANA database.
- `tz.c`, `tz_data.c` and `localtime.c` are compiled for the PC preview and the tests as well.

## If you change something

- The line to the PC: change `include/timelink.h`, `timelink.c`, `tools/clocklink.py` and `tools/settime.template.html` together.
- `tests/test_timezones.py` compares all zones with Python's; `tests/test_clock.py` runs the service in the emulator.

## What not to touch

- Do not edit `tz_data.c`; run `python tools/mktz.py`.
- Do not write local time into the RTC.
- A board without a time says so. Never show a wrong one.

(C) 2026 Thomas Walloschke, secon trust consult
