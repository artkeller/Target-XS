// Target-XS - the line a PC sends to set a board's clock
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
//   clock?                                                        what does the clock say?
//   settime <utc> <zone> <rule> <iana> <mode> *<crc>              set it
//     utc    seconds since 1970, sent when that second begins
//     zone   IANA name; rule: its POSIX TZ string; iana: the release both come from
//     mode   pc: take the zone unless one is fixed on the board; fix: take it and fix it; auto: take it, not fixed
//     crc    CRC-16/CCITT-FALSE over everything before " *", four hex digits
// Plain C, tested on a PC against tools/clocklink.py.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "tz.h"

#define TL_LINE_MAX 200

typedef enum { TL_NONE, TL_ASK, TL_SET, TL_BAD } tl_kind_t;
typedef enum { TL_PC, TL_FIX, TL_AUTO } tl_mode_t;

typedef struct {
    tl_kind_t kind;
    const char* why;            // TL_BAD: what is wrong with the line
    int64_t utc;
    char zone[TZ_NAME_MAX], rule[TZ_RULE_MAX], iana[8];
    tl_mode_t mode;
} tl_cmd_t;

uint16_t tl_crc(const char* s, int n);
void tl_parse(const char* line, tl_cmd_t* c);       // a line without its line end; TL_NONE: not for the clock

// "2026-12-26 16:45:00 +01:00" (or "... UTC" without a zone) for a moment and an offset
void tl_local(int64_t utc, bool zone, int offset_min, char* out, int n);
