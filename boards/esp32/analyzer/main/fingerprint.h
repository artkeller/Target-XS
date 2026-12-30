// Target-XS - the fingerprint of a board: everything that can be measured without driving anything
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// The guard (devguard.h) asks whether what we expect is there. The fingerprint writes down whatever is there, and what is
// not, also where no app of ours uses it: a later revision of a board shows itself in a pin or an address nobody looked
// at. It is recorded only; the PC compares it with the released variants of the board (tools/variants.py).
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "devguard.h"

typedef struct {
    uint8_t addr;
    uint16_t reg;
    uint8_t reg_bytes, n;       // n: bytes to read, up to 8
    const char* what;
} fp_read_t;

typedef struct {
    const char* id;             // the board, or the planned one
    bool planned;
    int sda, scl;
    uint64_t never[2];          // bit set: this address is never addressed
    const fp_read_t* reads;
    int n_reads;
    fp_read_t first;            // planned boards: nothing else is read unless this register has this value
    uint8_t first_value;
} fp_bus_t;

// The state of every free pin, before anything else has touched them: call it first thing in app_main(). slow_pins: the
// analog ones, which get more time.
void fp_pins(uint64_t never_pull, uint64_t slow_pins);
// The rest, after the guards. board: the one found, or NULL - then every bus that is pulled up is looked at, and its
// registers are read only where a planned board's first one answers as noted.
void fp_run(const dg_board_t* board, const fp_bus_t* buses, int n);
// "TGXS mark <name> <value>" lines, closed by "TGXS marks <number>".
void fp_print(void);
