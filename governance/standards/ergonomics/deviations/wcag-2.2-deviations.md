---
kind: deviations
standard: WCAG 2.2
domain: ergonomics
status: example
owner: Thomas Walloschke
version: P1V1R19
magic: TGXS-P1V1R19-20261230
deviations:
  - id: wcag22-2.5.8
    what: "SC 2.5.8 Target Size (Minimum), level AA: 24 x 24 CSS pixels"
    decision: not applied
    instead: "touch targets in millimetres on the glass (internal standard, touch_mm)"
    reason: "a CSS pixel is a unit of web browsers; a panel on an ESP32 has no fixed relation to it"
    by: Thomas Walloschke
    date: 2026-12-26
  - id: wcag22-1.4.4
    what: "SC 1.4.4 Resize Text, level AA: text can be resized up to 200 %"
    decision: not applicable
    instead: "a fixed minimum size of text in the design (internal standard, text_min_arcmin), judged before the build"
    reason: "the panels have no system setting for the size of text, and with one touch point no zoom"
    by: Thomas Walloschke
    date: 2026-12-26
---

# Deviations from WCAG 2.2

**An example.** WCAG is written for web content and, through EN 301 549, applied to apps. The panels Target-XS
serves are not web content; two of its criteria are replaced by values of the internal standard.

| Criterion | Decision | Instead | Reason |
|---|---|---|---|
| 2.5.8 Target Size (Minimum) | not applied | touch targets in mm | CSS pixels do not carry over to a panel |
| 1.4.4 Resize Text | not applicable | fixed minimum size of text, judged at build time | no system text size, no zoom with one touch point |

Decided by Thomas Walloschke, 2026-12-26.

(C) 2026 Thomas Walloschke, secon trust consult
