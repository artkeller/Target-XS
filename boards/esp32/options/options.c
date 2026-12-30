// Target-XS - parts a user added to the board: the check, without any bus or flash in it
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "options.h"
#include <stdio.h>
#include <string.h>

void opt_check(const opt_part_t* parts, int n_parts, const opt_board_t* b, opt_read16_t read, opt_profile_t* out) {
    memset(out, 0, sizeof *out);
    for (int i = 0; i < n_parts && i < OPT_MAX; i++) {
        opt_entry_t* e = &out->e[out->n++];
        snprintf(e->id, sizeof e->id, "%s", parts[i].id);
        e->state = b->reach == OPT_REACH_NO ? OPT_NO_PORT : b->reach == OPT_REACH_UNKNOWN ? OPT_PORT_UNKNOWN : OPT_NO_ADDRESS;
        if (b->reach != OPT_REACH_YES) continue;
        for (int k = 0; k < b->n; k++) {
            uint16_t v = 0;
            if (b->tries[k].part != i) continue;
            if (e->state == OPT_NO_ADDRESS) e->state = OPT_NO_ANSWER;
            if (!read(b->tries[k].addr, parts[i].reg, &v)) continue;
            bool hit = (v & parts[i].mask) == parts[i].value;
            if (!hit && e->state == OPT_OTHER) continue;
            e->state = hit ? OPT_FOUND : OPT_OTHER;
            e->addr = b->tries[k].addr;
            if (hit) break;
        }
    }
}

const opt_entry_t* opt_find(const opt_profile_t* p, const char* id) {
    for (int i = 0; i < p->n && i < OPT_MAX; i++)
        if (p->e[i].state == OPT_FOUND && strcmp(p->e[i].id, id) == 0) return &p->e[i];
    return 0;
}

int opt_line(const opt_profile_t* p, const char* board, char* out, int n) {
    static const char* const S[] = {"no_answer", "found", "other", "no_address", "no_port", "port_unknown"};
    int k = snprintf(out, n, "TGXS options: board=%s", board);
    for (int i = 0; i < p->n && i < OPT_MAX && k < n; i++) {
        const opt_entry_t* e = &p->e[i];
        k += snprintf(out + k, n - k, " %s=%s", e->id, S[e->state <= OPT_PORT_UNKNOWN ? e->state : 0]);
        if (k < n && (e->state == OPT_FOUND || e->state == OPT_OTHER)) k += snprintf(out + k, n - k, "@0x%02X", e->addr);
    }
    return k;
}
