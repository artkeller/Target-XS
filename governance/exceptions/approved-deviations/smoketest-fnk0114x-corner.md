---
kind: approved-deviation
id: smoketest-fnk0114x-corner
app: smoketest
boards: [fnk0114b, fnk0114s]
element: touch-calibration_corner
status: example
decision: accepted below the minimum
rejected: [fnk0114b/touch-calibration_corner/68px, fnk0114s/touch-calibration_corner/69px]
accepted: {mm: 3.5}
reason: "68 px is a bit too much"
by: Thomas Walloschke
date: 2026-12-26
version: P1V1R16
magic: TGXS-P1V1R16-20261229
---

# Smoketest on the Freenove boards: the calibration corner mark

**An example** of an approved deviation (see the [policy](../../policies/ergonomics-governance.md)).

During the calibration of the resistive panels the Smoketest shows a mark of 20 px in each corner: 3.56 mm (fnk0114b) and 3.52 mm (fnk0114s). The internal standard asks for 12 mm in a corner. 68 and 69 px were proposed and rejected.

| | |
|---|---|
| App | Smoketest |
| Boards | fnk0114b, fnk0114s |
| Element | touch-calibration_corner |
| Rejected proposal | fnk0114b/touch-calibration_corner/68px, fnk0114s/touch-calibration_corner/69px |
| Accepted, frozen | at least 3.5 mm on the glass |
| Reason | 68 px is a bit too much |
| Decided | Thomas Walloschke, 2026-12-26 |

The deviation lapses when the element gets smaller than 3.5 mm: then it is an open finding again.

(C) 2026 Thomas Walloschke, secon trust consult
