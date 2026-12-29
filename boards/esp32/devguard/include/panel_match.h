// Target-XS - Smoketest app: find an expected identity in a panel's reply, at any bit offset 0..9
// Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
// Kept apart from guard.c so that tests/test_smoketest_host.py can check it on the build host.
#pragma once
#include <stdbool.h>
#include <stdint.h>

static inline bool panel_match(const uint8_t* rx, int nrx, const uint8_t* want, int n) {
    for (int shift = 0; shift <= 9; shift++) {
        bool ok = true;
        for (int i = 0; i < n && ok; i++) {
            int bit = shift + 8 * i;
            if (bit / 8 + 1 >= nrx + 1) { ok = false; break; }
            uint16_t w = (uint16_t)(rx[bit / 8] << 8 | (bit / 8 + 1 < nrx ? rx[bit / 8 + 1] : 0));
            if ((uint8_t)(w >> (8 - bit % 8)) != want[i]) ok = false;
        }
        if (ok) return true;
    }
    return false;
}
