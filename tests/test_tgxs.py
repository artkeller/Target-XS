#!/usr/bin/env python3
# Target-XS - tests of the database, the schema checks and the generator (no hardware)
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
import copy
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import tgxs  # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def needs():
    """the stacks by their rule; signs and stack from an app's manifest; the size report"""
    ts, errs = tgxs.stacks()
    ok(not errs and {t["id"]: t["size"] for t in ts} == {"main_lvgl": 7168, "main": 5120, "clock": 5120, "sound": 3072}
       and all(t["size"] >= t["rule"] for t in ts if t["peak"]), "stacks.yaml: every size is that of the source and meets the rule")
    tmp = tempfile.mkdtemp()
    try:
        for sub in ("boards/esp32/app", "boards/esp32/timekeep", "boards/esp32/board"):
            shutil.copytree(os.path.join(ROOT, sub), os.path.join(tmp, sub))
        p = os.path.join(tmp, "boards/esp32/app/stacks.yaml")
        s = open(p).read()
        open(p, "w").write(s.replace("ws43b: 4240", "ws43b: 4900"))
        ok(any("the rule asks for 8192" in e for e in tgxs.stacks(tmp)[1]), "a higher measured value asks for a larger stack")
        open(p, "w").write(s.replace("size: 7168", "size: 8192"))
        ok(any("7168 in" in e for e in tgxs.stacks(tmp)[1]), "a size that is not the one in the source is found")
        a = os.path.join(tmp, "app")
        os.makedirs(os.path.join(a, "main"))
        man, src = os.path.join(a, "requires.yaml"), os.path.join(a, "main", "main.c")
        app = {"app": "demo", "ui": "lvgl", "_path": man}

        def signs(code, **more):
            open(src, "w", encoding="utf-8").write(code)
            return tgxs.uses_signs(dict(app, **more))
        ok(not signs('lv_label_set_text(l, "Gr\u00fc\u00dfe");') and signs('lv_label_set_text(l, LV_SYMBOL_OK);') and signs("k = lv_keyboard_create(s);")
           and signs('t = "\\xEF\\x80\\x8C";') and signs('t = "\uf00c";') and signs('t = "\\uF00C";'), "signs: found in the sources, by name, by widget and as a character")
        ok(signs("", signs=True) and not signs("LV_SYMBOL_OK", signs=False), "signs: the manifest has the last word")
        ok("CONFIG_ESP_MAIN_TASK_STACK_SIZE=10240" in tgxs.gen_needs(dict(app, stack=10240)), "stack: an app gets the stack it asks for")
        try:
            tgxs.gen_needs(dict(app, stack=6144))
            ok(False, "stack: less than every app gets is refused")
        except SystemExit as e:
            ok("below the 7168" in str(e), "stack: less than every app gets is refused")
    finally:
        shutil.rmtree(tmp)
    import sizes
    sec = lambda n: {"size": n}                                             # noqa: E731
    f = {"esp-idf/lvgl_port/liblvgl_port.a:tgxs_text_18.c.obj": {"abbrev_name": "tgxs_text_18.c.obj", "memory_types": {"Flash Data": {"sections": {".flash.rodata": sec(100)}}}},
         "esp-idf/board/libboard.a:hal.c.obj": {"abbrev_name": "hal.c.obj", "memory_types": {"DRAM": {"sections": {".dram0.bss": sec(10), ".dram0.data": sec(5)}}, "IRAM": {"sections": {".iram0.text": sec(7)}}}}}
    g, fonts = sizes.measure(f, set())
    ok(g["fonts"]["flash"] == 100 and fonts == {"tgxs_text_18": 100} and g["target_xs"] == {"flash": 12, "ram": 15, "iram": 7},
       "size report: first values and code kept in RAM count in the flash as well")
    for b in ("fnk0114b", "fnk0114s", "ws28b", "ws43b"):
        r = os.path.join(ROOT, "firmware", "smoketest_%s_%s.size.json" % (b, tgxs.VERSION))
        if os.path.isfile(r):
            x = json.load(open(r))
            ok(x["image"] < x["room"] and 0 <= x["parts"]["gaps"]["flash"] < 0.02 * x["image"] and not x["signs"],
               "%s: the report accounts for the image of %d bytes but for %d" % (b, x["image"], x["parts"]["gaps"]["flash"]))


def main():
    raws = tgxs.raw_all()
    ids = sorted(raws)
    ok(ids == ["cyd2usb", "fnk0114b", "fnk0114s", "ws28b", "ws43b"], "five boards in boards/esp32/devices/: %s" % ids)
    rep = tgxs.check()
    ok(all(not e for e in rep.values()), "every board passes schema and cross-checks")

    # inheritance: the 4.0" takes everything from the 2.8" and replaces touch and guard whole
    b, s = tgxs.resolve("fnk0114b", raws), tgxs.resolve("fnk0114s", raws)
    ok(s["display"]["spi"] == b["display"]["spi"], "fnk0114s inherits the SPI pins of fnk0114b")
    ok(s["touch"]["bus"] == "spi_shared" and "clk" not in s["touch"], "fnk0114s touch replaced, no bitbang pins left")
    ok(s["display"]["driver"] == "st7796" and b["display"]["driver"] == "st7789", "drivers differ")

    # each check catches what it is for
    def errs_with(dev, change):
        d = copy.deepcopy(tgxs.resolve(dev, raws))
        change(d)
        return tgxs.check_one(d, raws)
    e = errs_with("ws28b", lambda d: d["backlight"].__setitem__("pin", 15))
    ok(any("used twice" in x for x in e), "a pin given twice is refused")
    e = errs_with("ws43b", lambda d: d["backlight"].update({"kind": "gpio_pwm", "pin": 43, "active_high": True}))
    ok(any("never-drive" in x for x in e), "a never-drive pin in use is refused")
    e = errs_with("fnk0114b", lambda d: d.__setitem__("colour", "x"))
    ok(any("Additional properties" in x for x in e), "an unknown key is refused (strict schema)")
    e = errs_with("fnk0114b", lambda d: d["display"].__setitem__("bus", "rgb"))
    ok(any("ESP32-S3" in x for x in e), "an RGB panel on a plain ESP32 is refused")
    e = errs_with("fnk0114b", lambda d: d["guard"].__setitem__("chip", "esp32s3"))
    ok(any("guard chip" in x for x in e), "a guard for another chip than the target is refused")
    e = errs_with("ws28b", lambda d: d["sound"].__setitem__("bit", "nope"))
    ok(any("expander output" in x for x in e), "a reference to an undefined expander output is refused")

    # generator: a header with the facts, for every board
    tmp = tempfile.mkdtemp()
    try:
        for i in ids:
            out = os.path.join(tmp, i)
            tgxs.gen(i, out)
            h = open(os.path.join(out, "devcfg.h"), encoding="utf-8").read()
            ok('#define DEV_ID                       "%s"' % i in h, "%s: devcfg.h names the board" % i)
            ok("TGXS-P1V1R20-20270102" in h and "Thomas Walloschke" in h, "%s: magic and copyright in the header" % i)
            ok(os.path.isfile(os.path.join(out, "sdkconfig.tgxs")), "%s: sdkconfig.tgxs written" % i)
            gb = open(os.path.join(out, "devguard_board.h"), encoding="utf-8").read()
            ok('static const dg_board_t DEV_BOARD = {/*id*/ "%s"' % i in gb, "%s: devguard_board.h holds its guard" % i)
            sk = open(os.path.join(out, "sdkconfig.tgxs"), encoding="utf-8").read()
            ok("SECURE" not in sk and "EFUSE" not in sk, "%s: nothing about Secure Boot or eFuses in the settings" % i)
        h = open(os.path.join(tmp, "ws28b", "devcfg.h"), encoding="utf-8").read()
        m = re.search(r"#define DEV_SETUP_INIT_LEN\s+(\d+)", h)
        body = re.search(r"#define DEV_SETUP_INIT\s+\{([^}]*)\}", h).group(1)
        ok(m and int(m.group(1)) == len(body.split(",")), "ws28b: init table length matches its bytes")
        # walk the table: register, count, wait lo, wait hi, data; must end exactly
        vals = [int(x, 16) for x in body.split(",")]
        i = n = 0
        while i < len(vals):
            i += 4 + vals[i + 1]
            n += 1
        ok(i == len(vals) and n == 46, "ws28b: init table holds 46 entries and ends exactly (%d)" % n)
        for target, want in (("esp32", ["cyd2usb", "fnk0114b", "fnk0114s"]), ("esp32s3", ["ws28b", "ws43b"])):
            path, n = tgxs.gen_boards(target, os.path.join(tmp, "b_" + target))
            txt = open(path, encoding="utf-8").read()
            ok(n == len(want) and all('{/*id*/ "%s"' % w in txt for w in want), "analyzer %s: guards of %s" % (target, want))
        txt = open(os.path.join(tmp, "b_esp32s3", "devboards.h"), encoding="utf-8").read()
        ok(txt.count("/*rtc_pcf85063*/ 0x51") == 2, "both Waveshare boards carry their RTC for the analyzer")
        h43 = open(os.path.join(tmp, "ws43b", "devcfg.h"), encoding="utf-8").read()
        ok("DEV_EXP_CH422G" in h43 and "0x23" not in h43, "ws43b: CH422G, no open-drain register anywhere")
    finally:
        shutil.rmtree(tmp)

    # ---- capabilities and app manifests: the static decision ----------------------------------------
    cap = {i: tgxs.capabilities(tgxs.resolve(i, raws)) for i in ids}
    ok(all(list(c) == tgxs.CAP_NAMES for c in cap.values()), "every board is described by the whole catalog, in order")
    ok(tgxs.CAP_NAMES == tgxs._app_schema()["$defs"]["cap"]["enum"], "catalog/capabilities.yaml and the app schema name the same capabilities, in the same order")
    ok(tgxs.CAP_NAMES == [n for n, _ in tgxs.load_catalog()] and len(set(tgxs.CAP_NAMES)) == len(tgxs.CAP_NAMES), "the catalog is read from its file, no name twice")
    import yaml
    cat_text = open(os.path.join(ROOT, "catalog", "capabilities.yaml"), encoding="utf-8").read()
    ok(not re.search(r"(?i)esp32|qmi8658|pcf85063|gpio", yaml.safe_load(cat_text).__repr__()), "the catalog names no chip, part or pin (platform-neutral)")
    ok(cap["ws28b"]["rtc"]["has"] and cap["ws43b"]["rtc"]["has"] and not cap["fnk0114b"]["rtc"]["has"], "RTC: both Waveshare boards, no Freenove")
    ok(cap["ws28b"]["imu"]["has"] and not cap["ws43b"]["imu"]["has"], "motion sensor only on the 2.8B")
    ok(cap["fnk0114b"]["led"]["grade"] == "measured" and cap["fnk0114s"]["led"]["grade"] == "derived", "grades carried over (LED)")
    ok(not cap["ws43b"]["backlight_dim"]["has"] and cap["ws28b"]["backlight_dim"]["has"], "dimmable backlight: 2.8B yes, 4.3B no")
    ok(all(cap["ws43b"][c]["has"] for c in ("storage", "di", "do", "can", "rs485")), "4.3B: TF card, DI, DO, CAN, RS485 described")
    ok(all(cap[b]["storage"]["what"] == "TF card" for b in ("fnk0114b", "fnk0114s")), "Freenove TF slot: from the vendor's schematic")
    vs = {b: yaml.safe_load(open(os.path.join(ROOT, "governance", "variants", b + "-first.yaml"), encoding="utf-8"))["marks"]["pins"].split() for b in ("fnk0114b", "fnk0114s")}
    i2c = tgxs.resolve("fnk0114s", raws)["i2c"]
    ok(all("%d:u" % i2c[k] in vs["fnk0114s"] and "%d:o" % i2c[k] in vs["fnk0114b"] for k in ("sda", "scl")),
       "the I2C of the Freenove 4.0 agrees with its fingerprint: both lines held up there, open on the 2.8")
    m = tgxs.load_app("smoketest")
    ok(m["requires"] == ["display", "backlight", "touch"], "smoketest requires display, backlight, touch")
    rel = {r["board"]: r for r in tgxs.release("smoketest")}
    ok(all(rel[i]["fits"] for i in ids), "smoketest fits all four boards")
    ok(set(rel["ws43b"]["features"]) == {"display", "backlight", "touch", "rtc"} and rel["ws43b"]["left_out"] == ["sound", "led", "imu", "battery"],
       "ws43b: RTC built in; sound, LED, motion sensor, battery voltage left out")
    ok("rtc" not in rel["fnk0114b"]["features"] and "led" in rel["fnk0114b"]["features"], "fnk0114b: no RTC built in, the LED is")

    tmp = tempfile.mkdtemp()
    try:
        # a test board without touch, in a copy of the database: skipped, said why, no devapp.h
        for sub in (os.path.join("boards", "esp32", "devices"), "apps", "schema", "catalog"):
            shutil.copytree(os.path.join(ROOT, sub), os.path.join(tmp, sub))
        notouch = ("id: notouch\nname: test board without touch\nvendor: test\nmodel: test\nstatus: untested\n"
                   "extends: fnk0114b\nreplace: [touch]\nsources:\n  - {what: test, url: \"https://example.org\"}\n"
                   "touch: {controller: none, bus: none}\n")
        open(os.path.join(tmp, "boards", "esp32", "devices", "test_notouch.yaml"), "w", encoding="utf-8").write(notouch)
        ok(not tgxs.check(tmp)["notouch"], "the test board without touch passes the check")
        rel = {r["board"]: r for r in tgxs.release("smoketest", tmp)}
        ok(not rel["notouch"]["fits"] and rel["notouch"]["missing"] == ["touch"], "smoketest on a board without touch: does not fit, touch missing")
        ok(tgxs.skip_reason(rel["notouch"]) == "requires touch, board has none", "the reason is said in words")
        try:
            tgxs.gen("notouch", os.path.join(tmp, "out"), root=tmp, app="smoketest")
            ok(False, "gen with the app refuses the board without touch")
        except tgxs.NoFit as e:
            ok("skipped for notouch: requires touch" in str(e) and not os.path.exists(os.path.join(tmp, "out", "devapp.h")),
               "gen with the app refuses it: no devapp.h, reason given")
        tgxs.gen("notouch", os.path.join(tmp, "out2"), root=tmp)
        ok(os.path.isfile(os.path.join(tmp, "out2", "devcfg.h")), "without an app the board still generates (for other apps)")
        # a manifest naming a capability twice, or one not in the catalog, is refused
        mf = os.path.join(tmp, "apps", "smoketest", "requires.yaml")
        open(mf, "a", encoding="utf-8").write("")
        bad = open(mf, encoding="utf-8").read().replace("optional: [sound,", "optional: [touch, sound,")
        open(mf, "w", encoding="utf-8").write(bad)
        try:
            tgxs.load_app("smoketest", tmp)
            ok(False, "a capability both required and optional is refused")
        except SystemExit as e:
            ok("both required and optional: touch" in str(e), "a capability both required and optional is refused")
        open(mf, "w", encoding="utf-8").write(bad.replace("optional: [touch, sound,", "optional: [flux, sound,"))
        try:
            tgxs.load_app("smoketest", tmp)
            ok(False, "a capability not in the catalog is refused")
        except SystemExit as e:
            ok("flux" in str(e), "a capability not in the catalog is refused")
        # a manifest kept in another project (MCS4-Twin and the like): given as a file, same schema and catalog
        ext = os.path.join(tmp, "elsewhere", "requires.yaml")
        os.makedirs(os.path.dirname(ext))
        open(ext, "w", encoding="utf-8").write("app: demo\nname: demo\nrequires: [display, touch, rtc]\noptional: [psram]\n")
        rel = {r["board"]: r for r in tgxs.release(ext)}
        ok([b for b in sorted(rel) if rel[b]["fits"]] == ["ws28b", "ws43b"] and rel["fnk0114b"]["missing"] == ["rtc"],
           "an external manifest: only the boards with an RTC fit, the others are skipped for it")
        tgxs.gen("ws28b", os.path.join(tmp, "ext"), app=ext)
        h = open(os.path.join(tmp, "ext", "devapp.h"), encoding="utf-8").read()
        ok('"demo"' in h and re.search(r"APP_FEAT_PSRAM\s+1", h), "an external manifest generates devapp.h under its own app name")
        open(ext, "w", encoding="utf-8").write("app: demo\nname: demo\nrequires: [touchscreen]\n")
        try:
            tgxs.load_app(ext)
            ok(False, "an external manifest with a name outside the catalog is refused")
        except SystemExit as e:
            ok("touchscreen" in str(e), "an external manifest with a name outside the catalog is refused")
        # devapp.h of a real board: features as 0/1, the report list with grades
        tgxs.gen("ws43b", os.path.join(tmp, "w43"), app="smoketest")
        h = open(os.path.join(tmp, "w43", "devapp.h"), encoding="utf-8").read()
        ok(re.search(r"APP_FEAT_RTC\s+1", h) and re.search(r"APP_FEAT_SOUND\s+0", h) and re.search(r"APP_FEAT_IMU\s+0", h),
           "ws43b devapp.h: RTC 1, sound 0, motion sensor 0")
        ok('{"rtc", "vendor"}' in h and 'APP_LEFT_OUT                 "sound, led, imu, battery"' in h, "ws43b devapp.h: report with grades and what is left out")
    finally:
        shutil.rmtree(tmp)

    needs()
    # the generated table in docs/ is up to date
    cur = open(os.path.join(ROOT, "docs", "BOARDS.md"), encoding="utf-8").read()
    ok(all(i in cur for i in ids), "docs/BOARDS.md lists every board")
    ok("## Capabilities" in cur and "### smoketest" in cur, "docs/BOARDS.md has the capability table and the app matrix")
    print("test_tgxs: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
