// Target-XS - time zones: a moment as local date and time, for apps
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Without any board in it: the PC preview uses the same file.
#include <string.h>
#include "localtime.h"
#include "tz.h"

void tk_split(int64_t utc, int offset_min, tk_time_t* t) {
    int64_t s = utc + offset_min * 60, d = s / 86400;
    int r = (int)(s % 86400);
    if (r < 0) { r += 86400; d--; }
    tz_date(d, &t->year, &t->month, &t->day);
    t->hour = r / 3600;
    t->minute = r / 60 % 60;
    t->second = r % 60;
    t->weekday = (int)(((d + 4) % 7 + 7) % 7);          // 1970-01-01 was a Thursday
    t->offset_min = offset_min;
}

bool tk_zone_time(const char* zone, tk_time_t* t) {
    int off;
    int64_t now = tk_now();
    memset(t, 0, sizeof *t);
    if (!now || !tz_offset(zone, now, &off)) return false;
    tk_split(now, off, t);
    return true;
}
