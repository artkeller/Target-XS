---
kind: standard
id: TGXS-STD-ERG
domain: ergonomics
title: Internal ergonomics standard
status: example
owner: Thomas Walloschke
version: P1V1R19
magic: TGXS-P1V1R19-20261230
policy: ../../policies/ergonomics-governance.md
# Each value: status adopted (taken from a standard, named in `standard`, with the secondary source in `via`
# where the value was taken from one), decided (set by the house, with name, date and reason) or provisional
# (to be settled once more results are seen).
profiles:
  handheld:
    what: held in the hand or lying on the desk in front of the user
    view_mm:
      value: 300
      status: decided
      by: Thomas Walloschke
      date: 2026-12-26
      reason: "400 mm and 16' were synthetic values; at 300 mm, a distance for a panel held in the hand, every board reaches the minimum"
    text_min_arcmin:
      value: 16
      status: adopted
      standard: ANSI/HFES 100-2007
      via: "ACORN HSI style guide, arXiv 2312.12579"
    text_rec_arcmin:
      value: 22
      status: adopted
      standard: ISO 9241-303:2011
      via: "Ophthalmic Physiol Opt 2023, doi 10.1111/opo.13170: 22 arc minutes to reach the recommended range"
    touch_mm:
      center: {value: 7, status: adopted, standard: "S. Hoober, touch target sizes", via: "IxDF, How to use tappability affordances"}
      edge:   {value: 9, status: adopted, standard: "S. Hoober, touch target sizes; W3C mobile technique M002 (9 x 9 mm)", via: "IxDF"}
      corner: {value: 12, status: adopted, standard: "S. Hoober, touch target sizes", via: "IxDF"}
    micro_mm:
      value: 1.15
      tolerance: 0.05
      status: decided
      by: Thomas Walloschke
      date: 2026-12-27
      reason: "the copyright line in micro type, on one line, of the same size on the glass of every board; below the minimum on purpose, approved for all apps (all-copyright-micro)"
    resistive_factor:
      value: 1.0
      status: provisional
      note: "a resistive panel is less precise; 1.0 means no allowance yet"
---

# Internal ergonomics standard

**An example**, as the [policy](../../policies/ergonomics-governance.md) says: the values the author of
Target-XS judges his layouts by. The machine-readable values are in the header above; this text explains them.

## What is judged

- **Text** by the height of a capital letter on the glass, as the visual angle at the viewing distance, in arc
  minutes: `2 * atan(height / 2 / distance)`. The height is measured from the app's font (the Smoketest's
  8 x 16 font has capitals of 10 px) times the scale, times the size of one pixel of the board.
- **Touch targets** by their size on the glass in millimetres, by where they sit: centre, edge, corner.

The size of one pixel comes from the board file: the pixels and the visible diagonal (`display.size`).

## The values

| Value | handheld | Status | From |
|---|---|---|---|
| Viewing distance | 300 mm | decided, Thomas Walloschke, 2026-12-26 | the house |
| Text, minimum | 16' | adopted | ANSI/HFES 100-2007, via the ACORN HSI style guide |
| Text, recommended | 22' | adopted | ISO 9241-303:2011, via Ophthalmic Physiol Opt 2023 |
| Micro type, capital, copyright line only | 1.15 mm (13'), 0.05 mm less at the most | decided, Thomas Walloschke, 2026-12-27 | the house |
| Touch target, centre | 7 mm | adopted | S. Hoober, via IxDF |
| Touch target, edge | 9 mm | adopted | S. Hoober; W3C M002 |
| Touch target, corner | 12 mm | adopted | S. Hoober, via IxDF |
| Allowance for resistive touch | x 1.0 | provisional | - |

The values marked adopted were taken from the secondary sources named; the texts of the standards themselves
were not at hand. Where the house knowingly departs from a standard, it is in `deviations/`.

## Why a fixed minimum at all

On a phone, the reader can enlarge text with the system's text size, and the rules for apps (WCAG, EN 301 549)
ask that text can be enlarged rather than that it has a size. A panel on an ESP32 with one touch point has no
such setting. So the minimum has to be in the design, and it is judged before the image is built.

(C) 2026 Thomas Walloschke, secon trust consult
