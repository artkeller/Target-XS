// Target-XS - work beside the screen: one task on the other core, and rings to hand things over
// Version: P1V1R10 | Magic: TGXS-P1V1R10-20261227 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// For what cannot wait for the screen or would hold it up: an emulation in real time, a long calculation. The worker runs
// on the second core; the screen, LVGL and every callback stay on the first one. The rule that keeps this simple:
//   the worker calls nothing of LVGL and nothing that draws or reads touch; both sides exchange data through rings only.
// Free for the worker: tgxs_ms(), tgxs_wait(), tgxs_put(), tgxs_get(), tk_now(), tk_local(), snd_pattern(), snd_beep().
#pragma once
#include "tgxs.h"

#ifdef __cplusplus
extern "C" {
#endif

// Starts the worker, once; stack in bytes (its unused part is on the console every 5 s). fn has its own endless loop and
// has to call tgxs_wait(1) or more at least once a second; when it returns, the worker ends. false: there is one already, or
// not enough memory.
bool tgxs_worker(void (*fn)(void), int stack);

// A ring: one side only puts, the other only gets; no locks, nobody waits. TGXS_RING(keys, uint8_t, 32) makes a ring
// "keys" for up to 31 bytes; items are copied. The same ring must not have two writers or two readers.
typedef struct { uint32_t in, out, slots, item; uint8_t* data; } tgxs_ring_t;
#define TGXS_RING(name, type, n) \
    static uint8_t name##_data[(n) * sizeof(type)] __attribute__((aligned(8))); \
    static tgxs_ring_t name = {0, 0, (n), sizeof(type), name##_data}
bool tgxs_put(tgxs_ring_t* r, const void* item);        // false: full, the item was not taken
bool tgxs_get(tgxs_ring_t* r, void* item);              // false: empty

#ifdef __cplusplus
}
#endif
