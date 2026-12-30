// Target-XS - the profile of added parts, kept in NVS
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <string.h>
#include "nvs.h"
#include "options.h"

bool opt_load(opt_profile_t* p) {
    nvs_handle_t h;
    size_t n = sizeof *p;
    memset(p, 0, sizeof *p);
    if (nvs_open("tgxs_opt", NVS_READONLY, &h) != ESP_OK) return false;
    bool ok = nvs_get_blob(h, "profile", p, &n) == ESP_OK && n == sizeof *p && p->n <= OPT_MAX;
    nvs_close(h);
    if (!ok) memset(p, 0, sizeof *p);
    for (int i = 0; i < p->n; i++) p->e[i].id[sizeof p->e[i].id - 1] = 0;
    return ok;
}

bool opt_save(const opt_profile_t* p) {
    opt_profile_t old;
    if (opt_load(&old) && memcmp(&old, p, sizeof old) == 0) return true;       // flash is written only for a change
    nvs_handle_t h;
    if (nvs_open("tgxs_opt", NVS_READWRITE, &h) != ESP_OK) return false;
    bool ok = nvs_set_blob(h, "profile", p, sizeof *p) == ESP_OK && nvs_commit(h) == ESP_OK;
    nvs_close(h);
    return ok;
}
