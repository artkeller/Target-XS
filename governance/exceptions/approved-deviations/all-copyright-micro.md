---
kind: approved-deviation
id: all-copyright-micro
app: all
boards: all
element: text-copyright
status: example
decision: accepted below the minimum, permanently
accepted: {mm: 1.05}
reason: "the copyright line belongs on every screen, but takes no room from what the app is for"
by: Thomas Walloschke
date: 2026-12-27
version: P1V1R19
magic: TGXS-P1V1R19-20261230
---

# The copyright line in micro type, for all apps on all boards

**An example** of an approved deviation (see the [policy](../../policies/ergonomics-governance.md)).

The line `(C) ...` at the bottom left is set in micro type: capitals of about 1.15 mm on the glass, 13 arc minutes at 300 mm, below the
minimum of 16. The resolver does this by itself for the region named `copyright`: the smallest font that reaches 1.15 mm, or misses it by 0.05 mm at the most, and leaves
the line in one piece. So it has the same size on every board, whatever its resolution.

| | |
|---|---|
| Apps | all |
| Boards | all |
| Element | text-copyright |
| Accepted, frozen | at least 1.05 mm on the glass |
| Reason | the copyright line belongs on every screen, but takes no room from what the app is for |
| Holds | permanently |
| Decided | Thomas Walloschke, 2026-12-27 |

It covers this one line only. The deviation lapses on a board where the line gets smaller than 1.05 mm.

(C) 2026 Thomas Walloschke, secon trust consult
