// Target-XS - the probe: what the SPI driver asks of the cache, answered for a program without one
// Version: P1V1R16 | Magic: TGXS-P1V1R16-20261229 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// A program in the RAM only is built without the component that manages flash cache and PSRAM (esp_mm), yet the SPI master
// driver calls three of its functions. The internal memory of the ESP32 and the ESP32-S3 has no cache in front of it:
// nothing to align, nothing to write back.
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

esp_err_t esp_cache_get_alignment(uint32_t heap_caps, size_t* out);
esp_err_t esp_cache_msync(void* addr, size_t size, int flags);
bool spi_flash_cache_enabled(void);

esp_err_t esp_cache_get_alignment(uint32_t heap_caps, size_t* out) {
    *out = 1;
    return ESP_OK;
}
esp_err_t esp_cache_msync(void* addr, size_t size, int flags) { return ESP_OK; }
bool spi_flash_cache_enabled(void) { return true; }     // "code in the flash can run": all code is in the RAM
