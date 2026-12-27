// Target-XS - time zones: the offset from UTC at a moment, from the IANA database in tz_data.c
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Plain C without any board in it: the same file runs on the boards and in the tests on a PC. A clock holds
// UTC; local time is worked out from the zone's rule each time it is shown, so daylight saving time follows
// by itself. The rule is a POSIX TZ string ("CET-1CEST,M3.5.0,M10.5.0/3"), with the hours IANA uses beyond
// 0..24 (-167..167). A few zones have changes no rule covers; those are listed one by one (TZ_FIXED).
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define TZ_NAME_MAX 40       // longest name and rule taken, with the ending zero
#define TZ_RULE_MAX 64

typedef struct { uint32_t utc; int16_t min; } tz_change_t;      // from this second on: this offset, in minutes
typedef struct { const char* name; const tz_change_t* ch; int n; } tz_fixed_t;

extern const char* const TZ_IANA;       // "2026f"
extern const int64_t TZ_SINCE;          // the date of the database; an earlier time is not covered
extern const int TZ_ZONES_N;
extern const char* const TZ_RULES[];
extern const char TZ_NAMES[];
extern const uint8_t TZ_RULE_OF[];
extern const tz_fixed_t TZ_FIXED[];     // ended by an entry without a name

// The rule of a zone by its IANA name ("Europe/Berlin"), or NULL if the database does not have it.
const char* tz_rule(const char* name);
// Does the database list this zone's changes one by one?
bool tz_has_list(const char* name);
// The offset from UTC in minutes that a rule gives at a moment; false if the rule cannot be read.
bool tz_rule_offset(const char* rule, int64_t utc, int* min);
// The same for a zone of the database, its listed changes included.
bool tz_offset(const char* name, int64_t utc, int* min);

// Days since 1970-01-01 of a date, and back (Gregorian calendar).
int64_t tz_days(int y, int m, int d);
void tz_date(int64_t days, int* y, int* m, int* d);
