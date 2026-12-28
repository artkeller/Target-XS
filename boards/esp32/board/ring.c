// Target-XS - board: the ring between worker and screen; also in the PC preview
// Version: P1V1R13 | Magic: TGXS-P1V1R13-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <string.h>
#include "tgxs_worker.h"

// "in" is written by the putting side only, "out" by the getting side only. Release and acquire make sure that an item
// is there before the other core sees the new index.
bool tgxs_put(tgxs_ring_t* r, const void* item) {
    uint32_t in = __atomic_load_n(&r->in, __ATOMIC_RELAXED), next = in + 1 == r->slots ? 0 : in + 1;
    if (next == __atomic_load_n(&r->out, __ATOMIC_ACQUIRE)) return false;
    memcpy(r->data + in * r->item, item, r->item);
    __atomic_store_n(&r->in, next, __ATOMIC_RELEASE);
    return true;
}

bool tgxs_get(tgxs_ring_t* r, void* item) {
    uint32_t out = __atomic_load_n(&r->out, __ATOMIC_RELAXED);
    if (out == __atomic_load_n(&r->in, __ATOMIC_ACQUIRE)) return false;
    memcpy(item, r->data + out * r->item, r->item);
    __atomic_store_n(&r->out, out + 1 == r->slots ? 0 : out + 1, __ATOMIC_RELEASE);
    return true;
}
