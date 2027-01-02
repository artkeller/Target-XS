// Target-XS - time zones: the offset from UTC at a moment, from the IANA database in tz_data.c
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tz.h"
#include <string.h>

int64_t tz_days(int y, int m, int d) {
    y -= m <= 2;
    int64_t era = (y >= 0 ? y : y - 399) / 400;
    int yoe = (int)(y - era * 400), doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    return era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719468;
}

void tz_date(int64_t z, int* y, int* m, int* d) {
    z += 719468;
    int64_t era = (z >= 0 ? z : z - 146096) / 146097;
    int doe = (int)(z - era * 146097);
    int yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    int doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153;
    *d = doy - (153 * mp + 2) / 5 + 1;
    *m = mp < 10 ? mp + 3 : mp - 9;
    *y = (int)(yoe + era * 400) + (*m <= 2);
}

// ---- reading a POSIX TZ string: each part moves the pointer on, or fails -------------------------------
static bool num(const char** p, int max, int* v) {
    if (**p < '0' || **p > '9') return false;
    int n = 0;
    while (**p >= '0' && **p <= '9') {
        n = n * 10 + (*(*p)++ - '0');
        if (n > max) return false;
    }
    *v = n;
    return true;
}

static bool abbr(const char** p) {                      // "CET" or "<+0530>"
    const char* s = *p;
    if (*s == '<') {
        while (*s && *s != '>') s++;
        if (*s != '>') return false;
        *p = s + 1;
        return true;
    }
    while ((*s >= 'A' && *s <= 'Z') || (*s >= 'a' && *s <= 'z')) s++;
    if (s - *p < 3) return false;
    *p = s;
    return true;
}

static bool hms(const char** p, int* sec) {             // [+-]hh[:mm[:ss]], hours up to 167
    int sign = 1, h, m = 0, s = 0;
    if (**p == '-' || **p == '+') sign = *(*p)++ == '-' ? -1 : 1;
    if (!num(p, 167, &h)) return false;
    if (**p == ':') { (*p)++; if (!num(p, 59, &m)) return false; }
    if (**p == ':') { (*p)++; if (!num(p, 59, &s)) return false; }
    *sec = sign * (h * 3600 + m * 60 + s);
    return true;
}

typedef struct { char kind; int m, w, d, sec; } day_t;  // kind M, J or 0

static bool day(const char** p, day_t* r) {
    if (*(*p)++ != ',') return false;
    r->sec = 7200;
    r->kind = 0;
    if (**p == 'M') {
        r->kind = 'M';
        (*p)++;
        if (!num(p, 12, &r->m) || r->m < 1 || *(*p)++ != '.' || !num(p, 5, &r->w) || r->w < 1 || *(*p)++ != '.' || !num(p, 6, &r->d)) return false;
    } else {
        if (**p == 'J') { r->kind = 'J'; (*p)++; }
        if (!num(p, 365, &r->d) || (r->kind == 'J' && r->d < 1)) return false;
    }
    if (**p == '/') { (*p)++; return hms(p, &r->sec); }
    return true;
}

static bool leap(int y) { return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0; }

static int64_t day_at(const day_t* r, int y) {          // seconds since 1970 on the clock on the wall
    int64_t d;
    if (r->kind == 'M') {
        int64_t first = tz_days(y, r->m, 1), next = r->m == 12 ? tz_days(y + 1, 1, 1) : tz_days(y, r->m + 1, 1);
        int wd = (int)((first + 4) % 7);                // 1970-01-01 was a Thursday
        d = first + (r->d - wd + 7) % 7 + 7 * (r->w - 1);
        while (d >= next) d -= 7;                       // week 5: the last one of the month
    } else {
        d = tz_days(y, 1, 1) + (r->kind == 'J' ? r->d - 1 + (leap(y) && r->d >= 60) : r->d);
    }
    return d * 86400 + r->sec;
}

bool tz_rule_offset(const char* p, int64_t utc, int* min) {
    int std, dst;
    day_t a, b;
    if (!p || utc < 0 || !abbr(&p) || !hms(&p, &std)) return false;
    std = -std;                                         // POSIX counts west as positive
    if (!*p) { *min = std / 60; return true; }
    if (!abbr(&p)) return false;
    dst = std + 3600;
    if (*p != ',') { if (!hms(&p, &dst)) return false; dst = -dst; }
    if (!day(&p, &a) || !day(&p, &b) || *p) return false;
    // the latest change up to now decides; a change may fall into the year beside its own (hours beyond a day)
    int y, m, d;
    tz_date((utc + std) / 86400, &y, &m, &d);
    int64_t best = INT64_MIN;
    int off = std;
    for (int k = y - 1; k <= y + 1; k++) {
        int64_t on = day_at(&a, k) - std, out = day_at(&b, k) - dst;
        if (on <= utc && on >= best) { best = on; off = dst; }
        if (out <= utc && out > best) { best = out; off = std; }
    }
    *min = off / 60;
    return true;
}

// ---- the database --------------------------------------------------------------------------------------
const char* tz_rule(const char* name) {
    const char* p = TZ_NAMES;
    for (int i = 0; i < TZ_ZONES_N; i++, p += strlen(p) + 1)
        if (strcmp(p, name) == 0) return TZ_RULES[TZ_RULE_OF[i]];
    return 0;
}

static const tz_fixed_t* fixed(const char* name) {
    for (const tz_fixed_t* f = TZ_FIXED; f->name; f++)
        if (strcmp(f->name, name) == 0) return f;
    return 0;
}

bool tz_has_list(const char* name) { return fixed(name) != 0; }

bool tz_offset(const char* name, int64_t utc, int* min) {
    const tz_fixed_t* f = fixed(name);
    if (f && utc < f->ch[f->n - 1].utc) {
        int i = 0;
        while (i + 1 < f->n && f->ch[i + 1].utc <= utc) i++;
        *min = f->ch[i].min;
        return true;
    }
    return tz_rule_offset(tz_rule(name), utc, min);
}
