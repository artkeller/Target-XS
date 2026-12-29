// Target-XS - the board's lithium battery: voltage, and where it is going
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Two sources: an input of the board behind a divider, or a MAX17048 gauge the profile names (options.h). The
// gauge has priority. Call bat_tick() often; it measures when it is time.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "battery_trend.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef bool (*bat_read16_t)(uint8_t addr, uint8_t reg, uint16_t* v);

bool bat_adc(int gpio, int factor_x1000);           // battery voltage = pin voltage * factor / 1000
void bat_gauge(uint8_t addr, bat_read16_t read);    // addr 0: none (any more)
void bat_tick(void);
// "BAT 3.87 V discharging ~3 h", "BAT 3.87 V 64% -8.3%/h", "BAT not connected"; false: no source has answered yet
bool bat_text(char* out, int n);

#ifdef __cplusplus
}
#endif
