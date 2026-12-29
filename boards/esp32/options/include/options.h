// Target-XS - parts a user added to the board: looked for once, kept as a profile
// Version: P1V1R15 | Magic: TGXS-P1V1R15-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Which parts there can be is data (catalog/options/), and so is where each may be looked for on this board: the
// generator leaves out every address the board itself uses. The check reads one identity register per address,
// nothing is written into a part. The result is kept in NVS as the board's profile; an app reads the profile
// and never searches the bus. The analyzer makes it, and "options?" on the console makes it anew:
//   TGXS options: board=<id> <part>=<state>[@<address>] ...
//     found        the identity is right            no_answer  nobody there (a part fed by a battery: or no battery)
//     other        somebody else answers there      no_address every address it can have is taken on this board
//     no_port      no I2C a user can reach          port_unknown not known yet whether there is one
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define OPT_MAX 8

typedef struct { const char* id; uint8_t reg; uint16_t mask, value; } opt_part_t;       // a 16-bit register, high byte first
typedef struct { uint8_t part, addr; } opt_try_t;                                     // where to look on this board
typedef enum { OPT_REACH_NO, OPT_REACH_YES, OPT_REACH_UNKNOWN } opt_reach_t;
typedef struct { opt_reach_t reach; const opt_try_t* tries; int n; } opt_board_t;

typedef enum { OPT_NO_ANSWER, OPT_FOUND, OPT_OTHER, OPT_NO_ADDRESS, OPT_NO_PORT, OPT_PORT_UNKNOWN } opt_state_t;
typedef struct { char id[16]; uint8_t state, addr; } opt_entry_t;
typedef struct { uint8_t n; opt_entry_t e[OPT_MAX]; } opt_profile_t;

// 0: nobody answers at the address; 1: read into *v
typedef bool (*opt_read16_t)(uint8_t addr, uint8_t reg, uint16_t* v);

void opt_check(const opt_part_t* parts, int n_parts, const opt_board_t* b, opt_read16_t read, opt_profile_t* out);
const opt_entry_t* opt_find(const opt_profile_t* p, const char* id);      // only a part that was found, else NULL
int opt_line(const opt_profile_t* p, const char* board, char* out, int n);

// options_store.c: the profile in NVS
bool opt_load(opt_profile_t* p);
bool opt_save(const opt_profile_t* p);
