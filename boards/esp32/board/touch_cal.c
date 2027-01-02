// Target-XS - board: calibration of a resistive touch panel - the four corners once, the values kept in NVS
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include <stdlib.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal.h"
#include "nvs.h"

#if DEV_TOUCH_CALIBRATE
static const char* TAG = "touch";

// A tap: wait for a press, gather readings while it is held (up to 0.8 s), wait for the release. Only
// filtered readings count (see touch_raw); fewer than 5 and the tap is asked for again.
static bool wait_tap(int* rx, int* ry) {
    int sx = 0, sy = 0, n = 0, a, b;
    while (!touch_raw(&a, &b)) vTaskDelay(pdMS_TO_TICKS(20));
    for (int i = 0; i < 40; i++) {
        if (touch_raw(&a, &b)) { sx += a; sy += b; n++; }
        else if (i < 8) return false;            // let go within 150 ms: not a deliberate tap
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    for (int quiet = 0; quiet < 5;) {          // released: five readings in a row without a press
        quiet = touch_raw(&a, &b) ? 0 : quiet + 1;
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    if (n < 5) return false;
    *rx = sx / n;
    *ry = sy / n;
    return true;
}

void touch_calibrate(void) {
    nvs_handle_t h;
    // the calibration is stored with the display mapping it was made under; a changed mapping (another
    // mirroring or size in a new release) makes it invalid, and the crosses come again
    // tag: display size and mirroring, plus the calibration's own format (format 5: four corners)
    const int32_t tag = (5 << 28) | (DEV_DISP_W << 16) | (DEV_DISP_H << 4) | ((DEV_DISP_TURN == 90) << 2) | (DEV_DISP_MIRROR_X << 1) | DEV_DISP_MIRROR_Y;
    int32_t cal[7] = {0};
    size_t len = sizeof cal;
    // NVS namespace "devdb": an early name, kept so that calibrated boards keep their calibration
    bool have = nvs_open("devdb", NVS_READONLY, &h) == ESP_OK && nvs_get_blob(h, "tcal", cal, &len) == ESP_OK &&
                len == sizeof cal && cal[5] == 1 && cal[6] == tag;
    if (have) nvs_close(h);
    int rx, ry;
    vTaskDelay(pdMS_TO_TICKS(300));
    bool held = touch_raw(&rx, &ry);             // finger on the screen at start: calibrate again
    if (have && !held) {
        touch_set_cal(cal);
        ESP_LOGI(TAG, "touch calibration from NVS");
        return;
    }
    // a quiet panel first: half a second without any press (a panel that reports presses on its own would
    // otherwise take the marks at once - the log then shows it)
    for (int quiet = 0, waited = 0; quiet < 25; waited++) {
        quiet = touch_raw(&rx, &ry) ? 0 : quiet + 1;
        if (waited == 250) ESP_LOGW(TAG, "touch reports presses without a touch - lift the stylus, or the panel is noisy");
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    // The four corners, tapped as close to the corner as the stylus goes, as the vendor's calibration sketch
    // does it. The raw values there become the first and last pixel, so the whole screen can be reached.
    // (Three crosses a tenth inward were tried first: edges then ended 5-15 pixels short.)
    const int cx[4] = {0, DEV_DISP_W - 1, DEV_DISP_W - 1, 0}, cy[4] = {0, 0, DEV_DISP_H - 1, DEV_DISP_H - 1};
    const char* name[4] = {"top left", "top right", "bottom right", "bottom left"};
    int r[4][2];
    ESP_LOGI(TAG, "touch calibration: tap the four corners");
    cal_screen();
    for (int i = 0; i < 4; i++) {
        cal_corner(cx[i], cy[i], CAL_MARK);
        cal_words(1, name[i]);
        while (!wait_tap(&r[i][0], &r[i][1])) cal_words(0, "again, a bit firmer");
        cal_words(0, "");
        cal_corner(cx[i], cy[i], CAL_TAKEN);            // green: taken
#if APP_FEAT_SOUND
        if (DEV_SOUND_DEFAULT_ON) snd_beep(20);
#endif
        vTaskDelay(pdMS_TO_TICKS(250));
        cal_corner(cx[i], cy[i], CAL_BG);
        ESP_LOGI(TAG, "touch calibration: %s raw %d %d", name[i], r[i][0], r[i][1]);
    }
    // the raw axis that changes most from top left to top right is the screen's x axis
    int swap = abs(r[1][1] - r[0][1]) > abs(r[1][0] - r[0][0]);
    if (swap) for (int i = 0; i < 4; i++) { int t = r[i][0]; r[i][0] = r[i][1]; r[i][1] = t; }
    cal[0] = (r[0][0] + r[3][0]) / 2;            // raw x at the left edge (pixel 0)
    cal[1] = (r[1][0] + r[2][0]) / 2;            // raw x at the right edge (pixel W-1)
    cal[2] = (r[0][1] + r[1][1]) / 2;            // raw y at the top edge
    cal[3] = (r[3][1] + r[2][1]) / 2;            // raw y at the bottom edge
    cal[4] = swap;
    cal[5] = (abs(cal[1] - cal[0]) > 500 && abs(cal[3] - cal[2]) > 500) ? 1 : 0;   // corners far enough apart
    cal[6] = tag;
    if (!cal[5]) ESP_LOGW(TAG, "touch calibration not plausible (corners too close) - it will be asked for again");
    touch_set_cal(cal);
    if (cal[5] && nvs_open("devdb", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_blob(h, "tcal", cal, sizeof cal);
        nvs_commit(h);
        nvs_close(h);
    }
    ESP_LOGI(TAG, "touch calibration x %ld..%ld y %ld..%ld swap %ld", (long)cal[0], (long)cal[1], (long)cal[2],
             (long)cal[3], (long)cal[4]);
}
#endif
