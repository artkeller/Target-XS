// Target-XS - is the battery charging or discharging? Judged from its voltage over time
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One value every TR_STEP_S seconds (each an average of many readings), the last TR_N of them; a straight line
// through them gives the slope and how sure it is. A slope counts only when it is clearly larger than its own
// uncertainty and than TR_MIN mV per hour. The values are chosen, not measured on a battery yet. A step in the
// load (screen on or off) moves the voltage as well and shows as a slope until it has left the window.
// Plain C, tested on a PC.
#pragma once
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#define TR_STEP_S 10
#define TR_N 60                 // ten minutes
#define TR_FIRST 18             // nothing is said before three minutes
#define TR_MIN 15.0f            // mV per hour
#define TR_BLUR 60.0f           // an uncertainty above this: still measuring

typedef enum { TR_MEASURING, TR_STEADY, TR_RISING, TR_FALLING } trend_t;
typedef struct { float y[TR_N]; int n; } tr_t;

static inline void tr_add(tr_t* t, float mv) {
    if (t->n == TR_N) memmove(t->y, t->y + 1, (TR_N - 1) * sizeof t->y[0]);
    else t->n++;
    t->y[t->n - 1] = mv;
}

// mV per hour, and three standard errors of it
static inline trend_t tr_judge(const tr_t* t, float* slope, float* blur) {
    *slope = *blur = 0;
    if (t->n < TR_FIRST) return TR_MEASURING;
    float n = t->n, mx = (n - 1) / 2, my = 0, sxx = 0, sxy = 0, r = 0;
    for (int i = 0; i < t->n; i++) my += t->y[i] / n;
    for (int i = 0; i < t->n; i++) { sxx += (i - mx) * (i - mx); sxy += (i - mx) * (t->y[i] - my); }
    float b = sxy / sxx;
    for (int i = 0; i < t->n; i++) { float d = t->y[i] - my - b * (i - mx); r += d * d; }
    const float per_h = 3600.0f / TR_STEP_S;
    *slope = b * per_h;
    *blur = 3 * sqrtf(r / (n - 2) / sxx) * per_h;
    float limit = *blur > TR_MIN ? *blur : TR_MIN;
    if (*slope > limit) return TR_RISING;
    if (*slope < -limit) return TR_FALLING;
    return *blur > TR_BLUR ? TR_MEASURING : TR_STEADY;
}

// MAX17048: its registers as values
static inline int max17048_mv(uint16_t vcell) { return (int)((vcell * 78125LL + 500000) / 1000000); }
static inline int max17048_soc(uint16_t soc) { return (soc + 128) >> 8; }                  // percent
static inline int max17048_rate(uint16_t crate) { return (int16_t)crate * 208 / 100; }     // tenths of a percent per hour
