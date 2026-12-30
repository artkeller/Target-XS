// Target-XS - the clock of a board: holds UTC, shows local time, takes the time from a PC
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// tk_start() reads the zone kept in NVS and the board's RTC, sets the chip's own clock from it, and starts a
// small task that listens on the console for a PC (timelink.h). An RTC an earlier release set to local time is
// rewritten to UTC once. A board without an RTC, or whose RTC had no power, has no time until a PC sends it;
// it says so instead of showing a wrong one. Lines for the PC:
//   TGXS clock: board=.. app=.. rtc=<state> raw=<s> utc=<s> zone=.. fixed=0|1 kept=0|1 iana=.. was=.. battery=.. off=.. stack=..
//     rtc    none | no_answer | stopped | foreign | old | ok (local: an earlier release's, could not be rewritten)
//     raw    what the RTC's registers say, as seconds since 1970; utc: the board's time, 0 when it has none
//     was    "-", or the offset of the local time the RTC held before it was rewritten to UTC at this start
//     battery  the RTC battery: ok | missing | unknown (rtc_battery.h), "-" without an RTC
//     off    seconds the clock went on without this service before this start, -1 when not known
//     stack  bytes of the clock task's stack never used
//   TGXS settime: ok rtc=set|none|no_answer utc=.. zone=.. fixed=.. kept=.. local=<date>T<time><offset>
//   TGXS settime: refused: <why>
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "rtc_battery.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {        // how to reach the PCF85063: registers from <reg> on, and a write (register number first)
    bool (*read)(uint8_t reg, uint8_t* buf, int n);
    bool (*write)(const uint8_t* buf, int n);
} tk_rtc_t;

// nvs_flash_init() first; rtc NULL: the board has none. app: "P1V1R19". power: was the board without power
// before this start, as far as it can tell. Prints the clock line once.
void tk_start(const char* board, const char* app, const tk_rtc_t* rtc, tk_power_t power);

// The RTC battery, as a line for the screen: "RTC battery ok", "RTC battery missing or empty", "RTC battery not judged yet".
cell_state_t tk_battery(void);
const char* tk_battery_text(void);

// The time from the RTC once more, where there is one: after the chip has slept.
void tk_again(void);

// Another command on the console the clock service listens on, by its whole line; before tk_start(). The function
// runs in the clock's task. One is enough so far ("options?").
void tk_command(const char* line, void (*fn)(void));

// The RTC, read now, as a line for the screen: "2026-12-26 16:45:00 +01:00" ("... UTC" as long as no zone is
// known, "... zone?" when someone else set it), "--:--:-- factory settime" when its time is lost.
// answered: it could be read; the return value: the time can be relied on.
bool tk_rtc_text(char* out, int n, bool* answered);

// ---- for apps ----
// Local time as numbers. weekday: 0 = Sunday .. 6 = Saturday. offset_min: minutes ahead of UTC, daylight saving included.
typedef struct { int year, month, day, hour, minute, second, weekday, offset_min; } tk_time_t;
bool tk_local(tk_time_t* t);                            // in the board's zone; false: the board has no time (all 0)
bool tk_zone_time(const char* zone, tk_time_t* t);      // in any zone by its IANA name ("Asia/Tokyo"); false also for an unknown name
const char* tk_zone(void);                              // the board's zone ("Europe/Berlin"), "" as long as no PC has named one: tk_local() is UTC then

// The board's time, RTC or not: seconds since 1970, or 0 when it has none; and its local time as text.
int64_t tk_now(void);
bool tk_local_text(char* out, int n);

#ifdef __cplusplus
}
#endif
