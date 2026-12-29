---
kind: policy
id: TGXS-POL-ERG
domain: ergonomics
title: Ergonomics governance
status: example
owner: Thomas Walloschke
version: P1V1R16
magic: TGXS-P1V1R16-20261229
standard: ../standards/ergonomics/internal-ergonomics-standard.md
exceptions: ../exceptions/approved-deviations/
---

# Ergonomics governance

**This is an example.** It is the governance the author of Target-XS uses for his own boards and apps. Anyone may
change it or replace it with their own: copy the `governance/` folder, change it, and give it to the resolver
with `--governance <folder>` (or `TGXS_GOVERNANCE=<folder>` for the build). Whoever builds a product with it is
responsible for the values they choose.

## Purpose

An app gives its basic design on an abstract screen: proportions and the least resolution, not the real size.
Target-XS maps that design to each board and judges the result by what a person in front of the glass needs:
the size of text as visual angle, the size of touch targets in millimetres. This policy says where those
values come from, who may deviate from them, and how a deviation is recorded.

## Levels

| Level | Where | What it holds | Who changes it |
|---|---|---|---|
| Standards | cited, not copied | what ISO, ANSI/HFES, WCAG and W3C say | nobody here |
| Internal standard | `standards/ergonomics/internal-ergonomics-standard.md` | which values the house adopts, from which standard, and the values the house sets itself | the owner |
| Deviations from a standard | `standards/ergonomics/deviations/<standard>-deviations.md` | where the internal standard knowingly departs from a standard, with the reason | the owner |
| Approved deviations | `exceptions/approved-deviations/<app>-<board>-<element>.md` | one app, one or more boards, one element below the internal standard, accepted on purpose | the owner, per app; `app: all` and `boards: all` for a decision that holds everywhere |

The texts of the standards are not reproduced. The internal standard names the standard, its edition and the
value; where a value was taken from a secondary source, that source is named.

## Process

1. The resolver maps the design to a board and judges each element: `ok`, `warn` (below the recommendation),
   `fail` (below the minimum). Where it can, it makes a proposal, each with a stable id
   (`<board>/<element>/<proposal>`, for example `ws28b/text/scale-3`).
2. The owner decides. A proposal that is taken goes into the app's design. A proposal that is rejected, or an
   element that is accepted below the internal standard, becomes an approved deviation: one file in
   `exceptions/approved-deviations/` with the frozen value, the reason, the name and the date.
3. The resolver reads the approved deviations. An element they cover is reported as `approved` with the id of
   the deviation, not as `warn` or `fail`. A rejected proposal is reported as rejected, not as open.
4. **Frozen means frozen.** The deviation holds only as long as the element is not worse than the accepted value.
   Is it worse (a smaller pixel, a changed font, another scale), the deviation lapses, the element is an open
   finding again, and the report says which deviation lapsed and why.
5. Open findings stay visible: a finding without a decision does not stop the build (mode `report`), but it is
   listed as open in the report, the release list and the start line of the device.
6. One deviation holds for every app and every board, without an end date: the copyright line is set in micro type
   (`all-copyright-micro`). It is there to be found, not to be read at arm's length. No other text may use it.
7. An app may carry approved deviations of its own, in the folder `approved-deviations` beside its `requires.yaml`. They hold for this
   app only; `app: all` is refused there.
8. A deviation may carry a review date. After it, the deviation still holds, and the report marks it as due.

## Where the result is seen

- `python tools/resolve.py <app>`: the report, with the governance folder it was judged by;
- `docs/preview/<app>_report.md`: the same, with the pictures;
- `firmware/release_<app>_<version>.json`: per board the verdict, the approved deviations and the open findings;
- the device: one line at start (`layout: ...`).

(C) 2026 Thomas Walloschke, secon trust consult
