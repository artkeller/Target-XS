// Target-XS - the picture behind a page (background: in requires.yaml), cut, scaled and shaded for this board by tools/png.py
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// It lies in the flash and is drawn from there: it takes no memory, and only what changes in front of it is drawn anew.
// Comes first for every page, so this is also where a page is told to stand still: LVGL lets a finger pull at a screen as soon as
// something lies beyond its edge, and the copyright line does, once it has slid away. What scrolls is a field of its own (tgxs_flow).
#include "tgxs_lvgl.h"
#include "devback.h"

void tgxs_background(lv_obj_t* screen) {
    lv_obj_remove_flag(screen, LV_OBJ_FLAG_SCROLLABLE);
#ifdef APP_BACK_THERE
    lv_obj_set_style_bg_image_src(screen, &BACK, 0);
#else
    (void)screen;
#endif
}
