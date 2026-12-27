// Target-XS - the PCF85063 clock chip: what its registers say, and what to write
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Plain C, no bus in it. Registers 0x03 (one free RAM byte) to 0x0A (years) are read and written in one go.
// The RAM byte says what the clock holds; it is lost with the time when the chip has no power:
//   0xC0   UTC, written by Target-XS
//   0x80 | quarter hours (7 bits, two's complement): local time with this offset, written by releases up to
//          P1V1R6 - the UTC time is worked out from it exactly
//   bit 7 clear: someone else set the clock, or nobody
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "tz.h"

#define PCF_REG 0x03
#define PCF_LEN 8
#define PCF_UTC 0xC0

typedef enum {
    PCF_STOPPED,        // the oscillator had stopped (OS bit), or the registers hold no date: the time is lost
    PCF_FOREIGN,        // it runs, but what it holds is not known
    PCF_LOCAL,          // it runs and holds local time with a known offset (an earlier release set it)
    PCF_OK              // it runs and holds UTC
} pcf_state_t;

static inline int pcf_bcd(uint8_t v) { return (v >> 4) < 10 && (v & 15) < 10 ? (v >> 4) * 10 + (v & 15) : -1; }

// raw: the date and time as the registers have it, in seconds since 1970; utc: only for PCF_LOCAL and PCF_OK
static inline pcf_state_t pcf_decode(const uint8_t b[PCF_LEN], int64_t* raw, int64_t* utc, int* offset_min) {
    int s = pcf_bcd(b[1] & 0x7F), mi = pcf_bcd(b[2] & 0x7F), h = pcf_bcd(b[3] & 0x3F), d = pcf_bcd(b[4] & 0x3F),
        mo = pcf_bcd(b[6] & 0x1F), y = pcf_bcd(b[7]);
    *raw = *utc = 0;
    *offset_min = 0;
    if (s < 0 || s > 59 || mi < 0 || mi > 59 || h < 0 || h > 23 || d < 1 || d > 31 || mo < 1 || mo > 12 || y < 0) return PCF_STOPPED;
    *raw = tz_days(2000 + y, mo, d) * 86400 + h * 3600 + mi * 60 + s;
    if (b[1] & 0x80) return PCF_STOPPED;
    if (!(b[0] & 0x80)) return PCF_FOREIGN;
    int q = b[0] & 0x7F;
    if (q == 0x40) { *utc = *raw; return PCF_OK; }
    if (q > 0x40) q -= 0x80;
    *offset_min = q * 15;
    *utc = *raw - q * 900;
    return PCF_LOCAL;
}

// the register number first, then the registers: UTC; the OS bit is cleared by writing it as 0
static inline void pcf_encode(int64_t utc, uint8_t w[1 + PCF_LEN]) {
    int y, m, d, t = (int)(utc % 86400);
    tz_date(utc / 86400, &y, &m, &d);
#define PCF_B(v) ((uint8_t)(((v) / 10 << 4) | (v) % 10))
    w[0] = PCF_REG;
    w[1] = PCF_UTC;
    w[2] = PCF_B(t % 60);
    w[3] = PCF_B(t / 60 % 60);
    w[4] = PCF_B(t / 3600);
    w[5] = PCF_B(d);
    w[6] = (uint8_t)((utc / 86400 + 4) % 7);
    w[7] = PCF_B(m);
    w[8] = PCF_B(y % 100);
#undef PCF_B
}
