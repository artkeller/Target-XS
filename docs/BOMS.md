# What the boards are made of

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

Written by `python tools/boardbom.py boards` from the released variants (`governance/variants/`), the board files and
`boards/esp32/parts.yaml`. For programs: `boms/*.cdx.json`, CycloneDX 1.6.

*There* and *what it is* are known in different ways: **measured** - a real board answered; **vendor** - the schematic says so;
**derived** - looked up from what was measured. Resistors, plugs and the glass of the panel are not listed.

## `cyd2usb` Cheap Yellow Display 2.8" 2 USB, variant "first"

Seen: 1 device, 4 recordings by the probe. File: `boms/cyd2usb-first.cdx.json`.

| part | what | maker | there | what it is | seen |
|---|---|---|---|---|---|
| ESP32-D0WD-V3 v3.1 | microcontroller | Espressif Systems (Shanghai) CO LTD | measured | measured | its fuses: package 1, revision 3.1 |
| ESP32 ROM code v3.1 | the first program that runs; fixed in the chip, so only another chip revision changes it | Espressif Systems (Shanghai) CO LTD | measured | derived | the chip starts through it; it goes with the chip revision |
| XMC flash 204016 | flash memory, 4 MB: holds the image | XMC (Wuhan Xinxin Semiconductor Manufacturing) | measured | derived | answers with identity 204016; the same maker and type bytes as 204018; the name of the part is not looked up |
| ESP32-WROOM-32 | module with the chip and its flash | not stated | vendor | vendor | the vendor's schematic |
| ILI9341 | display controller | Ilitek | measured | vendor | shows a picture; it cannot be asked for its name |
| XPT2046 | resistive touch controller | not stated | measured | vendor | answers its commands; the schematic names the part |
| CH340C | USB to serial converter | WCH (Nanjing Qinheng Microelectronics) | measured | vendor | the PC sees it as USB 1A86:7523; the schematic names the part |

## `fnk0114b` Freenove ESP32 Display 2.8" FNK0114B, variant "first"

Seen: 1 device, 4 recordings. File: `boms/fnk0114b-first.cdx.json`.

| part | what | maker | there | what it is | seen |
|---|---|---|---|---|---|
| ESP32-D0WD-V3 v3.1 | microcontroller | Espressif Systems (Shanghai) CO LTD | measured | measured | its fuses: package 1, revision 3.1 |
| ESP32 ROM code v3.1 | the first program that runs; fixed in the chip, so only another chip revision changes it | Espressif Systems (Shanghai) CO LTD | measured | derived | the chip starts through it; it goes with the chip revision |
| GT25Q32 | flash memory, 4 MB: holds the image | Giantec Semiconductor | measured | derived | answers with identity C46016; flashrom, include/flashchips.h: GIANTEC_GT25Q32 |
| ESP32-32E | module with the chip and its flash | not stated | vendor | vendor | the vendor's schematic |
| ST7789 | display controller | Sitronix | measured | measured | ST7789 RDDID answers 81 81 B3 |
| XPT2046 | resistive touch controller | not stated | measured | vendor | answers its commands; the schematic names the part |
| CH340C | USB to serial converter | WCH (Nanjing Qinheng Microelectronics) | measured | vendor | the PC sees it as USB 1A86:7523; the schematic names the part |
| SC8002B | audio amplifier | not stated | vendor | vendor | the vendor's schematic |
| TP4054 | lithium battery charger | not stated | vendor | vendor | the vendor's schematic |
| ME6217C33M5G | 3.3 V regulator | not stated | vendor | vendor | the vendor's schematic |

## `fnk0114s` Freenove ESP32 Display 4.0" FNK0114S, variant "first"

Seen: 1 device, 3 recordings. File: `boms/fnk0114s-first.cdx.json`.

| part | what | maker | there | what it is | seen |
|---|---|---|---|---|---|
| ESP32-D0WD-V3 v3.1 | microcontroller | Espressif Systems (Shanghai) CO LTD | measured | measured | its fuses: package 1, revision 3.1 |
| ESP32 ROM code v3.1 | the first program that runs; fixed in the chip, so only another chip revision changes it | Espressif Systems (Shanghai) CO LTD | measured | derived | the chip starts through it; it goes with the chip revision |
| GT25Q32 | flash memory, 4 MB: holds the image | Giantec Semiconductor | measured | derived | answers with identity C46016; flashrom, include/flashchips.h: GIANTEC_GT25Q32 |
| ESP32-32E | module with the chip and its flash | not stated | vendor | vendor | the vendor's schematic |
| ST7796 | display controller | Sitronix | measured | measured | ST7796 ID4 answers 00 77 96 |
| XPT2046 | resistive touch controller | not stated | measured | vendor | answers its commands; the schematic names the part |
| CH340C | USB to serial converter | WCH (Nanjing Qinheng Microelectronics) | measured | vendor | the PC sees it as USB 1A86:7523; the schematic names the part |
| SC8002B | audio amplifier | not stated | vendor | vendor | the vendor's schematic |
| TP4054 | lithium battery charger | not stated | vendor | vendor | the vendor's schematic |
| ME6217C33M5G | 3.3 V regulator | not stated | vendor | vendor | the vendor's schematic |

## `ws28b` Waveshare ESP32-S3-Touch-LCD-2.8B, variant "first"

Seen: 1 device, 9 recordings. File: `boms/ws28b-first.cdx.json`.

| part | what | maker | there | what it is | seen |
|---|---|---|---|---|---|
| ESP32-S3 (QFN56) v0.2 | microcontroller | Espressif Systems (Shanghai) CO LTD | measured | measured | its fuses: package 0, revision 0.2 |
| ESP32-S3 ROM code v0.2 | the first program that runs; fixed in the chip, so only another chip revision changes it | Espressif Systems (Shanghai) CO LTD | measured | derived | the chip starts through it; it goes with the chip revision |
| XM25QH128C or XM25QH128D | flash memory, 16 MB: holds the image | XMC (Wuhan Xinxin Semiconductor Manufacturing) | measured | derived | answers with identity 204018; flashrom, include/flashchips.h: XMC_XM25QH128C; ESP-IDF lists it among the XMC chips. The vendor's schematic names a W25Q128J: another part than the one that answers |
| PSRAM in the chip's package | external RAM, octal 8192 KB | AP Memory | measured | measured | found at its size; the chip's fuses name the maker: AP_3v3 |
| ST7701 | display controller | Sitronix | measured | vendor | shows a picture with this controller's set-up; it was not asked for its name |
| GT911 | capacitive touch controller | Goodix | measured | measured | names itself "911" |
| GT911 firmware 0x1060 | the touch controller's own program, not part of our image | Goodix | measured | measured | its version register |
| TCA9554PWR | port expander | Texas Instruments | measured | vendor | answers at 0x20; the schematic names the part |
| QMI8658C | motion sensor | QST Corporation | measured | measured | answers at 0x6B, identity register 05 7C |
| PCF85063ATL | real-time clock | NXP Semiconductors | measured | vendor | answers at 0x51; the schematic names the part |
| ETA6098 | lithium battery charger | not stated | vendor | vendor | the vendor's schematic |
| MP1605G | 3.3 V converter | Monolithic Power Systems | vendor | vendor | the vendor's schematic |

## `ws43b` Waveshare ESP32-S3-Touch-LCD-4.3B, variant "first"

Seen: 1 device, 3 recordings. File: `boms/ws43b-first.cdx.json`.

| part | what | maker | there | what it is | seen |
|---|---|---|---|---|---|
| ESP32-S3 (QFN56) v0.2 | microcontroller | Espressif Systems (Shanghai) CO LTD | measured | measured | its fuses: package 0, revision 0.2 |
| ESP32-S3 ROM code v0.2 | the first program that runs; fixed in the chip, so only another chip revision changes it | Espressif Systems (Shanghai) CO LTD | measured | derived | the chip starts through it; it goes with the chip revision |
| XMC flash 464018 | flash memory, 16 MB: holds the image | XMC (Wuhan Xinxin Semiconductor Manufacturing) | measured | derived | answers with identity 464018; ESP-IDF, spi_flash_hpm_enable.c: listed among the XMC chips, without the name of the part |
| PSRAM in the chip's package | external RAM, octal 8192 KB | AP Memory | measured | measured | found at its size; the chip's fuses name the maker: AP_3v3 |
| ESP32-S3-WROOM-1-N16R8 | module with the chip and its flash | Espressif Systems | vendor | vendor | the vendor's schematic |
| display panel | display panel on RGB timing alone; its controller is not named by the vendor | not stated | measured | vendor | shows a picture; it cannot be asked for its name |
| GT911 | capacitive touch controller | Goodix | measured | measured | names itself "911" |
| GT911 firmware 0x1060 | the touch controller's own program, not part of our image | Goodix | measured | measured | its version register |
| CH422G | port expander | WCH (Nanjing Qinheng Microelectronics) | vendor | vendor | the schematic; not asked, because the part takes an address itself as a command |
| PCF85063ATL | real-time clock | NXP Semiconductors | measured | vendor | answers at 0x51; the schematic names the part |
| TJA1051T/3 | CAN transceiver | NXP Semiconductors | vendor | vendor | the vendor's schematic |
| SP3485EN | RS485 transceiver | MaxLinear | vendor | vendor | the vendor's schematic |
| 2 x PC817X3CSP9F | optocouplers of the isolated inputs and outputs | Sharp | vendor | vendor | the vendor's schematic |
| 2 x PC814X1CSP9F | optocouplers of the isolated inputs and outputs | Sharp | vendor | vendor | the vendor's schematic |
| CS8501 | lithium battery charger and booster | not stated | vendor | vendor | the vendor's schematic |
| AP3032KTR-G1 | switching regulator | Diodes Incorporated | vendor | vendor | the vendor's schematic |
| SY8293FCC | switching regulator | Silergy | vendor | vendor | the vendor's schematic |
| SGM2212-3.3 | 3.3 V regulator | SG Micro | vendor | vendor | the vendor's schematic |

Determined to the best of our knowledge and belief, without guarantee. Nach bestem Wissen und Gewissen ermittelt, ohne Gewähr.

Part names and makers are trademarks of their owners; not affiliated.

(C) 2026 Thomas Walloschke, secon trust consult
