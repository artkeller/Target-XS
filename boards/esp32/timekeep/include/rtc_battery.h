// Target-XS - does the RTC battery hold? Judged from what the clock did while the board was off
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// No board so far can measure the voltage of its RTC battery. What can be seen is its effect: the clock had been
// set, the board was without power, and the clock went on - or it did not. So:
//   missing or empty  the clock had been set before and has lost its time;
//   ok                the clock went on while the board was off, for long enough that no charge left in the
//                     board's capacitors explains it (CELL_OFF_S; not measured, chosen with a wide margin);
//   unknown           neither happened yet.
// How long the board was off: while it runs, the clock service writes the time into the RTC's alarm registers
// every CELL_STAMP_S seconds, with every alarm switched off - they are kept by the same battery and cost no
// flash. The gap between that stamp and the clock at the next start is the time without the service.
// Whether the power was really gone in that gap: a board with a TCA9554 can tell (the expander is back at its
// power-on values); one without cannot tell it from another firmware running or a long backup, so there the
// gap has to be CELL_UNSURE_S.
// Plain C, tested on a PC.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pcf85063.h"

#define CELL_STAMP_S 10
#define CELL_OFF_S 300
#define CELL_UNSURE_S 3600
#define CELL_REG 0x0B           // second, minute, hour, day alarm; bit 7 of each: this alarm is off
#define CELL_LEN 4

typedef enum { TK_POWER_UNKNOWN, TK_POWER_KEPT, TK_POWER_LOST } tk_power_t;
typedef enum { CELL_UNKNOWN, CELL_OK, CELL_BAD } cell_state_t;

typedef struct {        // kept in NVS
    uint8_t was_set;    // the clock ran with a known time when the board was last seen
    uint8_t armed;      // the expander has been set up since the clock was set: "back at power-on values" counts
    uint8_t cell;       // cell_state_t
} cell_t;

static inline void cell_stamp(int64_t utc, uint8_t w[1 + CELL_LEN]) {
    uint8_t t[1 + PCF_LEN];
    pcf_encode(utc, t);
    w[0] = CELL_REG;
    for (int i = 0; i < CELL_LEN; i++) w[1 + i] = t[2 + i] | 0x80;
}

// seconds from the stamp to now (a stamp has no month: up to one month), -1 without a stamp
static inline int64_t cell_gap(const uint8_t b[CELL_LEN], int64_t now) {
    int s = pcf_bcd(b[0] & 0x7F), mi = pcf_bcd(b[1] & 0x7F), h = pcf_bcd(b[2] & 0x3F), d = pcf_bcd(b[3] & 0x3F);
    if (s < 0 || s > 59 || mi < 0 || mi > 59 || h < 0 || h > 23 || d < 1 || d > 31) return -1;
    for (int64_t day = now / 86400; day > now / 86400 - 62; day--) {
        int y, m, dd;
        tz_date(day, &y, &m, &dd);
        int64_t t = day * 86400 + h * 3600 + mi * 60 + s;
        if (dd == d && t <= now + 2) return t > now ? 0 : now - t;
    }
    return -1;
}

// at a start, before the clock is touched; returns whether *c changed
static inline bool cell_judge(cell_t* c, bool stopped, bool runs, int64_t gap, tk_power_t power) {
    cell_t old = *c;
    if (stopped && c->was_set) {
        c->cell = CELL_BAD;
        c->was_set = 0;
    } else if (runs) {
        if (c->was_set && ((power == TK_POWER_LOST && c->armed && gap >= CELL_OFF_S) || (power == TK_POWER_UNKNOWN && gap >= CELL_UNSURE_S)))
            c->cell = CELL_OK;
        else if (c->was_set && c->cell == CELL_BAD && power != TK_POWER_KEPT && gap >= CELL_OFF_S)
            c->cell = CELL_UNKNOWN;         // it may have been replaced
        c->was_set = 1;
    }
    c->armed = power != TK_POWER_UNKNOWN;
    return old.was_set != c->was_set || old.armed != c->armed || old.cell != c->cell;
}
