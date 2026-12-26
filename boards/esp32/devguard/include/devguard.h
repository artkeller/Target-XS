// Target-XS - devguard: recognise a board from its device-file guard, before anything is driven
// Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// One board's guard as data (written by tools/tgxs.py from the device file). dg_check() runs it:
//   1. chip and memory: target, flash size, PSRAM size;
//   2. passive: lines that must be held high from outside (an I2C bus with pull-ups) or must not be,
//      read with the internal pull-down on - nothing is driven;
//   3. I2C: addresses that must answer, identity registers read (never written), on the board's own pins;
//   4. SPI panel: an identity register of the display controller read on the display's own pins.
// Each step runs only if the one before passed. The buses it opens are closed again before it returns.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

typedef struct {
    uint8_t addr;
    int16_t reg;          // -1: answering is enough
    int16_t value;
    const char* what;
    uint8_t group;        // one of each group must be found
} dg_i2c_id_t;

typedef struct {
    const char* id;
    const char* name;
    const char* status;   // tested / untested
    bool target_s3;
    int min_flash_mb, min_psram_mb;
    int up[8], n_up;      // must be pulled up
    int down[8], n_down;  // must not be pulled up
    int i2c_sda, i2c_scl, i2c_hz;
    const dg_i2c_id_t* ids;
    int n_ids, n_groups;
    bool panel;
    int spi_host, mosi, miso, sclk, cs, dc;
    uint8_t cmd, expect[4], alt[2][4];
    int n, n_alt;
    const char* what;
    int rtc_pcf85063;     // I2C address of a PCF85063 RTC, 0 if none
} dg_board_t;

typedef struct {
    bool ok;
    char reason[112];
    char diag[700];       // what the panel answered, when its identity was read
} dg_result_t;

// Runs the guard of one board and writes the result into *r, which the caller provides (about 800 bytes:
// keep it static or in a task with a measured stack, not on a small stack). Returns r->ok.
bool dg_check(const dg_board_t* b, dg_result_t* r);

// Set the board's RTC from a UTC time (seconds since 1970): to local time (UTC + offset_min) by default, or
// to UTC with as_utc. Which of the two it holds is written into the RTC as well (rtc_zone.h), so a reader
// can say it. false if the board has no RTC or it did not answer. Read back into out
// ("YYYY-MM-DD hh:mm:ss local UTC+01:00" or "... UTC").
bool dg_rtc_set(const dg_board_t* b, time_t utc, bool as_utc, int offset_min, char* out, int n);
