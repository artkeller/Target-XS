// Target-XS - the line a PC sends to set a board's clock
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "timelink.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint16_t tl_crc(const char* s, int n) {
    uint16_t c = 0xFFFF;
    while (n-- > 0) {
        c ^= (uint16_t)((uint8_t)*s++ << 8);
        for (int i = 0; i < 8; i++) c = (uint16_t)(c & 0x8000 ? c << 1 ^ 0x1021 : c << 1);
    }
    return c;
}

// the next word into out; false when there is none, it is too long, or has other than printing characters
static bool word(const char** p, char* out, int n) {
    while (**p == ' ') (*p)++;
    int i = 0;
    for (; **p && **p != ' '; (*p)++) {
        if (i >= n - 1 || **p < 33 || **p > 126) return false;
        out[i++] = **p;
    }
    out[i] = 0;
    return i > 0;
}

void tl_parse(const char* line, tl_cmd_t* c) {
    memset(c, 0, sizeof *c);
    if (strcmp(line, "clock?") == 0) { c->kind = TL_ASK; return; }
    if (strncmp(line, "settime ", 8) != 0) return;
    c->kind = TL_BAD;
    c->why = "damaged on the way";
    const char* star = strrchr(line, '*');
    char* end;
    if (!star || star < line + 9 || star[-1] != ' ' || strlen(star) != 5) return;
    unsigned long want = strtoul(star + 1, &end, 16);
    if (*end || want != tl_crc(line, (int)(star - 1 - line))) return;
    const char* p = line + 8;
    char num[16], mode[8];
    c->why = "not understood";
    if (!word(&p, num, sizeof num) || !word(&p, c->zone, sizeof c->zone) || !word(&p, c->rule, sizeof c->rule) ||
        !word(&p, c->iana, sizeof c->iana) || !word(&p, mode, sizeof mode)) return;
    while (*p == ' ') p++;
    if (p != star) return;
    c->utc = strtoll(num, &end, 10);
    c->why = "no such time";
    if (*end || c->utc < TZ_SINCE || c->utc >= 4102444800LL) return;            // the RTC counts to 2099
    int off;
    c->why = "the rule of the zone cannot be read";
    if (!tz_rule_offset(c->rule, c->utc, &off)) return;
    c->why = "not understood";
    if (strcmp(mode, "pc") == 0) c->mode = TL_PC;
    else if (strcmp(mode, "fix") == 0) c->mode = TL_FIX;
    else if (strcmp(mode, "auto") == 0) c->mode = TL_AUTO;
    else return;
    c->kind = TL_SET;
    c->why = "";
}

void tl_local(int64_t utc, bool zone, int off, char* out, int n) {
    int64_t t = utc + (zone ? off * 60 : 0);
    int y, m, d, s = (int)(t % 86400), a = off < 0 ? -off : off;
    tz_date(t / 86400, &y, &m, &d);
    int k = snprintf(out, n, "%04d-%02d-%02d %02d:%02d:%02d ", y, m, d, s / 3600, s / 60 % 60, s % 60);
    if (k < 0 || k >= n) return;
    if (zone) snprintf(out + k, n - k, "%c%02d:%02d", off < 0 ? '-' : '+', a / 60 % 100, a % 60);
    else snprintf(out + k, n - k, "UTC");
}
