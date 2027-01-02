# The website's first page

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `index.html` | the page: its frame, its looks, and how a line of the clock shows its place on the boards |
| `texts.yaml` | every sentence in English, German and Japanese |

## How it works

`tools/mksite.py` puts the sentences, the 26 lines and the boards into the page and collects everything the site needs in `build/site`. Nothing is typed in twice: the lines are read from `apps/clock`, the numbers are counted, the running clock is taken out of `docs/live-clock.html`.

## How it connects

- `.github/workflows/pages.yml` does the same after every push and puts the site online. It needs one setting, once: Settings, Pages, Source "GitHub Actions".
- The other pages are those of `docs/`: `onboard.html`, `settime.html`, `live.html`, and the data sheet and the board list, made into pages.

## If you change something

- Then `python tools/mksite.py --serve`, and look at it; `python tests/test_site.py` checks it.
- A sentence: in all three languages. `{lines}` and the like are filled in, a number never stands in a sentence if it can change.
- What the page says must be true word for word, above all about "show it on your board". What is open stands under "still open".

## What not to touch

- The page loads nothing from elsewhere, sets no cookies and counts nobody.
- No other project is named and none is compared with. Portability is the aim here; drawing each pixel by hand is another one, and a good one.
