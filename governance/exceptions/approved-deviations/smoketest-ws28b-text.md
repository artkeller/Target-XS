---
kind: approved-deviation
id: smoketest-ws28b-text
app: smoketest
boards: [ws28b]
element: text
status: example
decision: accepted below the recommendation
rejected: [ws28b/text/scale-3]
accepted: {mm: 1.77}
reason: "400 mm and 16' were synthetic values; the shortfall at 400 mm was under 5 %; at 300 mm a good solution"
by: Thomas Walloschke
date: 2026-12-26
version: P1V1R14
magic: TGXS-P1V1R14-20261228
---

# Smoketest on ws28b: text below the recommendation

**An example** of an approved deviation (see the [policy](../../policies/ergonomics-governance.md)).

The capitals of the Smoketest are 20 px (scale 2) on the 2.8" panel of 480 x 640 px, 1.78 mm on the glass. That is above the minimum of the internal standard and below its recommendation. Scale 3 was proposed and rejected.

| | |
|---|---|
| App | Smoketest |
| Boards | ws28b |
| Element | text |
| Rejected proposal | ws28b/text/scale-3 |
| Accepted, frozen | at least 1.77 mm on the glass |
| Reason | 400 mm and 16' were synthetic values; the shortfall at 400 mm was under 5 %; at 300 mm a good solution |
| Decided | Thomas Walloschke, 2026-12-26 |

The deviation lapses when the element gets smaller than 1.77 mm: then it is an open finding again.

(C) 2026 Thomas Walloschke, secon trust consult
