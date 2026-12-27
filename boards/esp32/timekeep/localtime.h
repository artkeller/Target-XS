// Target-XS - time zones: a moment as local date and time (inside the clock service)
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include "timekeep.h"
void tk_split(int64_t utc, int offset_min, tk_time_t* t);
