---
kind: approved-deviation
id: keys_app-2in8-pad
app: keys_app
boards: [ws28b, fnk0114b]
element: touch-pad
decision: accepted below the minimum
accepted: {mm: 6.2}
reason: "twenty keys on one page of a 2.8 inch panel; a second page would be worse to use"
by: the test
date: 2026-12-27
---

# Keys below 7 mm on the 2.8 inch boards

An app carries the deviations that concern only itself in the folder `approved-deviations` beside its `requires.yaml`. This one is
an example for the tests. It is frozen at 6.2 mm: a smaller key makes it lapse.

(C) 2026 Thomas Walloschke, secon trust consult
