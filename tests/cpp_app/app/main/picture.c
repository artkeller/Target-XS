// Target-XS - C++ test app: a picture as an array in the flash, 8 x 8 points in RGB565
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

#define O 0xFC00
#define B 0x18E4
static const uint16_t PX[64] = {B, B, O, O, O, O, B, B, B, O, O, O, O, O, O, B, O, O, B, O, O, B, O, O, O, O, O, O, O, O, O, O,
                                O, O, B, O, O, B, O, O, O, O, O, B, B, O, O, O, B, O, O, O, O, O, O, B, B, B, O, O, O, O, B, B};
const lv_image_dsc_t picture = {.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565, .w = 8, .h = 8, .stride = 16},
                                .data_size = sizeof PX, .data = (const uint8_t*)PX};
