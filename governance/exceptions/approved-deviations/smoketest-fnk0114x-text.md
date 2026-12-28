---
kind: approved-deviation
id: smoketest-fnk0114x-text
app: smoketest
boards: [fnk0114b, fnk0114s]
element: text
status: example
decision: accepted below the recommendation
rejected: [fnk0114b/text/scale-2, fnk0114s/text/scale-2]
accepted: {mm: 1.76}
reason: "400 mm and 16' were synthetic values; the shortfall at 400 mm was under 5 %; at 300 mm a good solution"
by: Thomas Walloschke
date: 2026-12-26
version: P1V1R14
magic: TGXS-P1V1R14-20261228
---

# Smoketest on the Freenove boards: text below the recommendation

**An example** of an approved deviation (see the [policy](../../policies/ergonomics-governance.md)).

The capitals of the Smoketest are 10 px (scale 1), 1.78 mm on the 2.8" panel (fnk0114b) and 1.76 mm on the 4.0" panel (fnk0114s). That is above the minimum of the internal standard and below its recommendation. Scale 2 was proposed for both and rejected.

| | |
|---|---|
| App | Smoketest |
| Boards | fnk0114b, fnk0114s |
| Element | text |
| Rejected proposal | fnk0114b/text/scale-2, fnk0114s/text/scale-2 |
| Accepted, frozen | at least 1.76 mm on the glass |
| Reason | 400 mm and 16' were synthetic values; the shortfall at 400 mm was under 5 %; at 300 mm a good solution |
| Decided | Thomas Walloschke, 2026-12-26 |

The deviation lapses when the element gets smaller than 1.76 mm: then it is an open finding again.

(C) 2026 Thomas Walloschke, secon trust consult
