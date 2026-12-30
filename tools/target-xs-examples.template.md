# Target-XS: complete examples

<!-- {{HEADER}} -->

Three apps that belong to the tests of Target-XS {{VERSION}}, complete and as they are, and the Smoketest. For most apps `target-xs-model.md` is enough; its
section 11 has a small complete app. Take from here what your app has in common with one of these, and leave the rest: everything they use is explained
in the model. Made by `tools/mkmodel.py`.

Contents: 1 The Smoketest, explained - 2 A setting that is kept, an optional part - 3 A worker, in C++ - 4 Keys, running text, a font of its own

## 1 The Smoketest, explained

The first app of Target-XS: it shows that a board is what its file says and that each part moves. It uses every part of the interface, and it
has two pages with the same content: page 1 drawn directly in blocks, page 2 with LVGL. A tap on the top changes the page. Your app needs only the way of
page 2; page 1 is there to compare, and for boards on which LVGL itself is in doubt. These are all of its files.

| step | where | what to learn from it |
|---|---|---|
| say what is needed | `requires.yaml` | three requirements, five options; `design` in regions for page 2, `design_rows` for page 1 |
| start | `tgxs_start()`, `tgxs_lvgl_run()` | board check, buses, clock, display, touch and its calibration; it returns only on the right board |
| build a page | `smooth_screen()` | every place and font is a macro the resolver wrote: `APP_R_NAME`, `APP_F_NAME` |
| the copyright line | `APP_R_COPYRIGHT`, `APP_F_COPYRIGHT` | bottom left, micro type, `APP_COPYRIGHT` as the text |
| optional parts | `snd_pattern()`, `led_rgb()`, `imu_read()`; `if (APP_FEAT_IMU)` | used without asking, a missing part does nothing; a plain `if` only where the content differs. No `#if` anywhere |
| a part that does not answer | `tgxs_part("touch")`, `imu_read()` | said on the screen; the app goes on |
| no time | `line_rtc()` | orange, with the remedy, never a wrong time |
| what changes | `tick()`, `line()` in page_smooth.c | nothing blocks; a label is set only when its text has changed |
| two pages | `change_page()` | one LVGL screen each, `lv_screen_load()` |

`apps/smoketest/requires.yaml`

```yaml
{{SMOKE_REQ}}
```

`apps/smoketest/main/main.c`

```c
{{SMOKE_MAIN}}
```

`apps/smoketest/main/pages.h`

```c
{{SMOKE_PAGES_H}}
```

`apps/smoketest/main/page_smooth.c`

```c
{{SMOKE_SMOOTH}}
```

`apps/smoketest/main/page_direct.c`

```c
{{SMOKE_DIRECT}}
```

What the resolver made of both designs for `ws28b` (from `devapp.h`; on another board the same names have other values):

```c
{{SMOKE_MACROS}}
```

## 2 A setting that is kept, an optional part

The pattern for `ui: lvgl`: regions, a value that changes, a button, a setting that is kept, an optional part. Built and run for all boards in the
tests of this release.

`requires.yaml`

```yaml
{{LV_REQ}}
```

`main/main.c`

```c
{{LV_MAIN}}
```

## 3 A worker, in C++

For an app whose heart runs in real time or calculates for long: the core has no idea of board or screen and lies outside
`main/`, the worker drives it, rings connect it with the screen. The example also has a QR code, an image and a sound pattern. Files: `app/requires.yaml`,
`app/main/app.cpp`, `app/main/picture.c`, `core/counter.h`, `core/counter.cpp`.

`app/requires.yaml`

```yaml
{{CPP_REQ}}
```

`core/counter.h`

```cpp
{{CPP_CORE}}
```

`app/main/app.cpp`

```cpp
{{CPP_MAIN}}
```

`app/main/picture.c`

```c
{{CPP_PIC}}
```

## 4 Keys, running text, a font of its own

`fonts/` was made with `tools/mkuifont.py --own`; `approved-deviations/` holds the owner's decision
on the size of the keys on the 2.8 inch boards.

`requires.yaml`

```yaml
{{KEYS_REQ}}
```

`main/main.c`

```c
{{KEYS_MAIN}}
```

`approved-deviations/keys_app-2in8-pad.md`

```
{{KEYS_DEV}}
```

(C) 2026 Thomas Walloschke, secon trust consult
