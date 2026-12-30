// Target-XS - the picture behind a page (background: in requires.yaml), cut, scaled and shaded for this board by tools/png.py
// Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// It lies in the flash and is drawn from there: it takes no memory, and only what changes in front of it is drawn anew.
#include "tgxs_lvgl.h"
#include "devback.h"

void tgxs_background(lv_obj_t* screen) {
#ifdef APP_BACK_THERE
    lv_obj_set_style_bg_image_src(screen, &BACK, 0);
#else
    (void)screen;
#endif
}
