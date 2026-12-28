---
kind: policy
id: TGXS-POL-VAR
domain: boards
title: Board variants
status: example
owner: Thomas Walloschke
version: P1V1R13
magic: TGXS-P1V1R13-20261228
variants: ../variants/
---

# Board variants

Makers change boards without a new name: another flash, another sensor, another panel. This policy says when a board that passes
its board check is one we know, and who decides about one we do not.

## Three outcomes

| Outcome | When | What happens |
|---|---|---|
| **known** | no difference to a released variant with evidence `tested` or `reported` | apps are flashed |
| **to the doctor** | the board check passes, but something differs from every released variant - or the variant is known from papers only | no app is flashed; `factory doctor` says what differs and what next |
| **foreign** | no board check passes | no app is flashed; the board needs a board file |

**Nothing unknown is accepted by itself.** The first device with any difference goes to the doctor, however small the difference is.
Once a person has released it, it counts as known.

## Variant or another board

| A difference in | speaks for |
|---|---|
| chip, flash size, PSRAM type or size, identity of the panel, the state of a pin | a board of its own: it gets a board file |
| maker of the flash or the PSRAM, chip revision, a part on the I2C bus, the revision of a part, the USB part | a variant |

That is what the tool proposes. A person decides, and gives the reason.

## Marks

The analyzer writes down as much as it can measure without driving anything, also what no app uses: a later revision shows itself in a
pin or an address nobody looked at. Two kinds of marks are recorded but not judged, and nobody has to list them, they follow from the board file:

- **depends on what ran before:** the address of a touch controller that takes it at its reset (GT911: 0x5D or 0x14), and its interrupt line.
  That it answers at one of them is judged.
- **restless:** an analog pin (the sound output of the Freenove boards).

A part the user added (`catalog/options`) is reported as such and is no difference.

## Release

1. `factory release <device>`: for the one device that lies on the table. The file names it by its MAC, so it stays in `backups/` on this PC.
2. The Smoketest runs there; a person looks at picture and touch.
3. `factory release <device> --for-all`: a file in `governance/variants/`, without the device. Every device of that kind is known from then on.

If a released device changes, it goes back to the doctor.

| Evidence | Means |
|---|---|
| `tested` | a device lay on our table and the Smoketest ran |
| `reported` | somebody else measured it and sent the fingerprint |
| `documented` | from the maker's papers only. The first device goes to the doctor; its release makes it `tested` |

Old variants stay: a board that was known remains known.

## No mix-up

`tools/tgxs.py check` holds every variant against the board check of every other board and against every other variant. Two boards must differ in at
least two marks that speak for a board of its own; two variants of one board in at least one mark. A release that fails this is not written.

With `TGXS_GOVERNANCE=<folder>` the variants in that folder count besides these, and a release for all is written there.

(C) 2026 Thomas Walloschke, secon trust consult
