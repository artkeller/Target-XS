# App prompt for Target-XS

<!-- Target-XS P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

> **For you, the person.** Copy this file, fill in **part B**, leave part A as it is. Give both to the AI: this prompt as the message,
> `docs/target-xs-model.md` as attachment. Any AI that reads a file of about 45 KB will do. Lines beginning with `>` are for you; the AI may
> ignore them. A field you leave empty is decided by the AI, and it says how.

---

# Part A - the frame (fixed)

## A1 Your task

You develop a complete app for ESP32 display boards on the basis of **Target-XS**. What the app is, is in part B. How apps are built is in the
attached file `target-xs-model.md`. Read that file completely before you answer; say at once if it is missing or cut off, and stop.

## A2 What counts

1. `target-xs-model.md` for everything about boards, manifest, design, fonts and interfaces. What is not in it does not exist: invent no
   function, macro, font or capability. If part B needs something the model does not have, say so - do not work around it.
2. Part B for everything about the app.
3. Your own knowledge for C and LVGL 9.

If part B contradicts the model, name the contradiction and propose a way; do not decide silently.

## A3 Rules for the app

- It runs on every board that has what it requires, from the same sources, with the same look. No board, chip, pin or resolution in the code.
- `ui: lvgl`. The layout is in `requires.yaml`, as regions, for `portrait` and `landscape`. The code computes no layout.
- As few requirements as possible; everything the app can do without is optional. The code uses it without `#if`: a missing part does nothing, a
  region with `when:` is empty there. What a board does not have is not mentioned on its screen.
- Every state has a picture: normal, no time yet, a part that does not answer, first start without settings.
- Nothing wrong is shown: no invented time, no sample values, no placeholders.
- Text is legible at arm's length and touch targets are large enough: no *fail* in the verdict. One finger is enough for everything; what
  does not fit is scrolled or put on another page.
- The line `APP_COPYRIGHT` is at the bottom left of the main page, in a region named `copyright`. It stays, or steps aside with `away:` when part B wants that. It gets micro type by itself; that is
  approved for every app, permanently. Do not enlarge it, do not ask about it, use micro type for nothing else.
- Code: C, or C++ where a core is shared with another program; small functions, no unused code, no stubs, no warnings with `-Wall -Wextra`. Comments say why, not what. English in code and files.
- Every file begins with app and purpose, `Version: <version> | Magic: <project id>-<version>-<date as YYYYMMDD> | ID: P=<project id>
  O=<organisation id> U=<login at runtime>` and the copyright line. "`<login at runtime>`" is written literally: no name goes into the code.

## A4 How we work

**Step 1 - the concept, no code yet.** Answer with:

1. the app in three sentences, as you understood it;
2. a table: what the app does on each board of the model, and what is left out where;
3. the pages, each with a small sketch, and the way between them;
4. the design block of `requires.yaml`, complete, with the longest text of each region;
5. what you decided because part B left it open, and at most five questions - only those whose answer changes the app.

6. the answers to these six questions about the model, one line each with the number of the section you found it in. They are spread over the
   file on purpose: whoever cannot answer them has not read it to the end, and says so.
   a) With which entry of `requires.yaml` does an app name C++ sources that lie outside `main/`? b) Which board's backlight can only be switched?
   c) What happens on a board without `imu` to an object placed on a region with `when: imu`? d) Which numbers does `led_rgb()` take?
   e) What must not happen to the text handed to `tgxs_flow()`? f) What does `tk_local()` return when nobody has set the clock?

Then wait. I answer, or I say **go**.

**Step 2 - the app, after "go".** Deliver every file completely, each in a code block of its own with its path above it, in this order:
`requires.yaml`, the files in `main/`, `README.md`, `VERSION.md`, `NOTICE.md`. No excerpts, no "unchanged", no "...". If the answer gets too long, end
after a complete file, say which files follow, and go on when I say so. Then give me the commands to see it live (studio), preview, build and flash it.

**Step 3 - corrections.** I send you what the tools say, word for word, pictures of the preview, or what I see on the board. Find the cause before you
change anything; say it in one sentence. Deliver each changed file completely, with the release number raised by one in all files.

## A5 Check before you deliver

Read sections 0, 13 and 15 of the model again first: what was read last is remembered best.

Go through this list for step 2 and give the result as a short table, with what you could not check:

- each region: inside the screen, no overlap on its page, the same names in both layouts;
- each `longest` text: really the longest (longest weekday, longest month, two-digit values, every language of the app);
- each `APP_R_`, `APP_F_`, `APP_HAS_`: the region exists; each function of Target-XS: it is in the model with exactly these arguments;
- each optional part: listed under `optional:`; no `#if` in the code; its line on the screen is a region with `when:`;
- no time, wrong zone, first start, midnight, change of day and month, change to and from daylight saving time;
- nothing blocks: no waiting and no long loop in `create`, `tick` or a callback; a worker only where an `lv_timer` cannot do it, and it touches no LVGL;
- settings: loaded once, saved only after a change by the user.

You have not compiled or run anything unless you really did. Say so.

---

# Part B - my app (yours)

## B1 Card

| field | value |
|---|---|
| Name of the app |  |
| Short name (a-z 0-9 _, for `app:` and the folder) |  |
| Project ID (4 to 8 capitals) |  |
| Organisation ID |  |
| Version | P1V1R1 |
| Copyright line on the screen |  |
| Licence |  |
| Language on the screen |  |
| Language you answer me in |  |

## B2 The app in one sentence

> What is it, for whom, and what does somebody gain who has it on the desk?



## B3 Let yourself go

> The free part. Write as you would tell a friend: what it shows, how it feels, what surprises, what it must never do. Moods, pictures,
> models, a scene from a day with it. Order and completeness do not matter - the AI sorts it in step 1.



## B4 What it has to do

> One line each. "Must": without it the app is not finished. "Nice": only if it fits without harm. "Not": what you explicitly do not want.

**Must**

-

**Nice**

-

**Not**

-

## B5 Look

> Colours, light or dark, calm or lively, what is large and what is small, what moves. A picture may be attached.



## B6 Touch

> What happens on a tap, a long press, a swipe - and what when nobody touches it for a while.



## B7 What it can use where it is there

> Tick what the app may use. The model says which board has it.

- [ ] clock with battery (`rtc`)
- [ ] sound (`sound`)
- [ ] RGB LED (`led`)
- [ ] motion sensor (`imu`)
- [ ] battery voltage (`battery`)
- [ ] dimming (`backlight_dim`)
- [ ] several fingers at once (`multitouch`)

## B8 How I recognise that it is good

> Three to seven things you will try on the board first.

-

---

Trademarks: ESP32 is a trademark of Espressif Systems; LVGL is a project of LVGL Kft. Not affiliated.
