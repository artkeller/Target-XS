// Target-XS - which time an RTC holds: local time with its offset, or UTC (one byte in the RTC)
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The PCF85063 has one free RAM byte (register 0x03). When the board analyzer sets the clock it writes there
// what the clock holds, so every later reader can say it:
//   bit 7      1: set by Target-XS or its predecessor ESP32-DeviceDB (0: someone else set the clock, or nobody - the zone is not known)
//   bits 6..0  the offset from UTC in quarter hours, two's complement (-48..+56 for -12:00..+14:00);
//              0x40 (-64, no real offset) means: the clock holds UTC
// The offset is the one at the moment of setting; the RTC does not follow daylight saving time.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

#define RTC_ZONE_REG 0x03

static inline uint8_t rtc_zone_byte(bool utc, int offset_min) {
    if (utc) return 0x80 | 0x40;
    int q = offset_min / 15;
    if (q < -48) q = -48;
    if (q > 56) q = 56;
    return (uint8_t)(0x80 | ((uint8_t)q & 0x7F));
}

// "UTC", "local UTC+01:00", or "zone not known"
static inline void rtc_zone_text(uint8_t b, char* out, int n) {
    if (!(b & 0x80)) { snprintf(out, n, "zone not known"); return; }
    int v = b & 0x7F;
    if (v == 0x40) { snprintf(out, n, "UTC"); return; }
    int q = v >= 0x40 ? v - 0x80 : v;
    int m = q * 15, a = m < 0 ? -m : m;
    snprintf(out, n, "local UTC%c%02d:%02d", m < 0 ? '-' : '+', a / 60, a % 60);
}

// the short form for a screen line: "+01:00", "UTC" or "zone?"
static inline void rtc_zone_short(uint8_t b, char* out, int n) {
    char t[24];
    rtc_zone_text(b, t, sizeof t);
    if (t[0] == 'l') snprintf(out, n, "%s", t + 9);        /* "local UTC+01:00" -> "+01:00" */
    else if (t[0] == 'U') snprintf(out, n, "UTC");
    else snprintf(out, n, "zone?");
}
