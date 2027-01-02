#!/usr/bin/env python3
# Target-XS - PC preview: an app's screen on every board, from the resolved layout, before anything is flashed
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""For each board the app fits: tgxs gen writes the board's headers with the resolved layout, the app's own
screen code is built for the PC, and the picture it draws is saved.

    python tools/preview.py <app> [board ...] [--out <folder>] [--governance <folder>]
                            [--after <ms>] [--tap <x>,<y>@<ms>] ... [--shot <name>@<ms>] ... [--no-time]

<app>: smoketest, or the folder of any other app. Writes, per board, <app>_<board>.png in the panel's own
pixels, <app>_sheet.png (all boards side by side at their true size, 10 pixels per mm, a millimetre grid, each with
its ergonomic verdict) and <app>_report.md, the resolver's report. Default folder: docs/preview for the Smoketest,
<folder of the app>/preview for any other.

The app runs unchanged, app_main() included, in simulated time (tools/preview/host.c): the picture
is taken 1000 ms after the start, or after --after. --tap touches the screen (x and y in percent, at a time), --shot takes
a further picture <app>_<board>_<name>.png at a time, --no-time shows the app on a board whose clock is not set. A
label whose text is cut off is reported as a finding. LVGL is fetched once into _local/ and built once (a few minutes).

Linux and WSL: needs gcc and Pillow. Windows (x64 and ARM64): needs nothing installed. The first call fetches a compiler and
Pillow, pinned in tools/requirements-kit.txt, into _local/kit (about 100 MB); a gcc that is there is not used.
The pictures are the same. Linux checks more: a read or write outside an array stops the app there (AddressSanitizer);
Windows has no such check with this compiler.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resolve  # noqa: E402
import tgxs  # noqa: E402

ROOT = tgxs.ROOT
INC = ["boards/esp32/board/include", "boards/esp32/board", "boards/esp32/timekeep/include", "boards/esp32/timekeep", "boards/esp32/battery/include"]
PX_PER_MM = 10
WIN = os.name == "nt"
KIT = os.path.join(ROOT, "_local", "kit")
if os.path.isdir(os.path.join(KIT, "ziglang")) and not os.path.isfile(os.path.join(KIT, "ziglang", "zig.exe" if WIN else "zig")):
    KIT += "-win" if WIN else "-linux"                  # one folder for Windows and WSL: the other system has its own there
SANE = [] if WIN else ["-fsanitize=address,undefined"]


def _bytes(path):
    with open(path, "rb") as f:
        return f.read()


def _rgb565_to_png(raw, w, h, path):
    from PIL import Image
    px = bytearray()
    for i in range(0, len(raw), 2):
        v = raw[i] | raw[i + 1] << 8
        r, g, b = (v >> 11) & 0x1F, (v >> 5) & 0x3F, v & 0x1F
        px += bytes(((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)))
    img = Image.frombytes("RGB", (w, h), bytes(px))
    img.save(path)
    return img


def kit():
    """compiler and Pillow, fetched once into _local/kit; nothing is installed on the PC"""
    want = os.path.join(HERE, "requirements-kit.txt")
    have = os.path.join(KIT, "ready.txt")
    with open(want, encoding="utf-8") as f:
        text = f.read()
    ready = ""
    if os.path.isfile(have):
        with open(have, encoding="utf-8") as f:
            ready = f.read()
    if ready != text:
        print("preview: fetching a compiler and Pillow into _local%skit (one time only, about 100 MB)" % os.sep, flush=True)
        shutil.rmtree(KIT, ignore_errors=True)
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-warn-script-location", "--only-binary=:all:", "--target", KIT, "-r", want])
        if r.returncode:
            sys.exit("preview: they could not be fetched (pip says why, above)")
        with open(have, "w", encoding="utf-8") as f:
            f.write(text)
    if WIN and KIT not in sys.path:
        sys.path.insert(0, KIT)
    os.environ["ZIG_GLOBAL_CACHE_DIR"] = os.environ["ZIG_LOCAL_CACHE_DIR"] = os.path.join(KIT, "cache")      # not in AppData


def _tool(name, web=False):
    """the command for cc, c++ or ar; web: for WebAssembly"""
    zig = os.path.join(KIT, "ziglang", "zig.exe" if WIN else "zig")
    if web:
        return [zig, name] + (["-target", "wasm32-wasi", "-fno-sanitize=undefined", "-ffile-prefix-map=%s=." % ROOT] if name != "ar" else [])
    if not WIN:
        return [{"cc": "gcc", "c++": "g++"}.get(name, name)]
    return [zig, name] + (["-mcpu=baseline"] if name != "ar" else [])


def _run(cmd, what, cwd=None):
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode:
        sys.exit("preview: %s failed:\n%s" % (what, (r.stdout + r.stderr)[-4000:]))
    return r.stdout


def lvgl_lib(web=False):
    """LVGL and our fonts, built for the PC once, beside the copy lvgl.py fetched; (include options, library)"""
    import glob
    import hashlib
    import lvgl
    src = lvgl.folder()
    fonts = sorted(glob.glob(os.path.join(ROOT, "ui", "fonts", "*.c")))
    conf = os.path.join(HERE, "preview", "lv_conf.h")
    inc = ["-DLV_CONF_INCLUDE_SIMPLE", "-I", os.path.join(HERE, "preview"), "-isystem", src, "-isystem", os.path.join(src, "include"), "-I", os.path.join(ROOT, "ui", "fonts")]
    key = hashlib.sha256(b"".join(open(f, "rb").read() for f in [conf] + fonts)).hexdigest()[:12]
    lib = os.path.join(ROOT, "_local", "lvgl-pc", "%s-%s%s" % (lvgl.VERSION, key, "-web" if web else "-win" if WIN else ""), "liblvgl.a")
    if os.path.isfile(lib) and "TGXS_LVGL" not in os.environ:
        return inc, lib
    print("preview: building LVGL %s for the %s (one time only, a few minutes)" % (lvgl.VERSION, "browser" if web else "PC"), flush=True)
    d = os.path.dirname(lib)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    cs = sorted(glob.glob(os.path.join(src, "src", "**", "*.c"), recursive=True)) + fonts

    def one(i):
        o = "%d.o" % i
        _run(_tool("cc", web) + ["-std=gnu11" if web else "-std=c11", "-Os" if web else "-O1", "-w", "-ffunction-sections", "-fdata-sections"] + inc + ["-c", cs[i], "-o", o], "building LVGL (%s)" % os.path.basename(cs[i]), d)
        return o
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        os_ = list(ex.map(one, range(len(cs))))
    # by their short names: Windows takes at most 32767 characters in one command
    _run(_tool("ar", web) + ["rcs", "liblvgl.a.tmp"] + os_, "building LVGL", d)
    for o in os_:
        os.remove(os.path.join(d, o))
    os.replace(lib + ".tmp", lib)
    return inc, lib


def compile_app(app, dev_id, tmp, web=False):
    """the app for one board as a program in tmp: for the PC, or with web for the browser; its path"""
    import glob
    i = tgxs.app_info(app)
    name = i["app"]
    gen, exe = os.path.join(tmp, "gen"), os.path.join(tmp, "app.wasm" if web else "preview.exe" if WIN else "preview")
    tgxs.gen(dev_id, gen, app=app)
    flags = ["-Wall", "-Wextra", "-Wno-unused-parameter", "-Wno-missing-field-initializers", "-Wno-error=deprecated-declarations"]
    flags += ["-Os", "-ffunction-sections", "-fdata-sections"] if web else ["-O1", "-g", "-fno-omit-frame-pointer"] + ([] if WIN else ["-Werror"]) + SANE
    flags += ["-I", gen, "-I", os.path.join(i["dir"], "main")]
    files, dirs = tgxs.app_sources(tgxs.load_app(app))
    for x in dirs + [os.path.join(ROOT, x) for x in INC]:
        flags += ["-I", x]
    libs = ["-lm"]
    if i["ui"] == "lvgl":
        inc, lib = lvgl_lib(web)
        flags += inc + ["-I", os.path.join(ROOT, "boards", "esp32", "lvgl_port", "include")]
        libs = [lib] + libs
    esp = os.path.join(ROOT, "boards", "esp32")
    src = sorted(glob.glob(os.path.join(i["dir"], "main", "*.c")) + glob.glob(os.path.join(i["dir"], "main", "*.cpp"))) + files
    src += [os.path.join(HERE, "preview", "host.c")] + [os.path.join(esp, "timekeep", f) for f in ("tz.c", "tz_data.c", "localtime.c")]
    src += [os.path.join(esp, "board", f) for f in ("ring.c", "font8x16.c", "cal_screen.c")]
    src += [os.path.join(esp, "lvgl_port", f) for f in ("flow.c", "shows.c", "away.c", "back.c", "idle.c")] if i["ui"] == "lvgl" else []
    cpp = any(f.endswith(".cpp") for f in src)
    if cpp and not web and not WIN and not shutil.which("g++"):
        sys.exit("preview: g++ is missing - %s has C++ sources" % name)
    what = "building %s for the %s" % (name, "browser" if web else "PC")

    def one(n):
        f = src[n]
        _run((_tool("c++", web) + ["-std=gnu++17"] if f.endswith(".cpp") else _tool("cc", web) + ["-std=gnu11"]) + flags + ["-c", os.path.abspath(f), "-o", "%d.o" % n], what, tmp)
        return "%d.o" % n
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        objs = list(ex.map(one, range(len(src))))
    more = ["-s", "-Wl,--export=__stack_pointer", "-Wl,-z,stack-size=262144"] if web else SANE
    _run(_tool("c++" if cpp else "cc", web) + more + objs + libs + ["-Wl,--gc-sections", "-o", exe], "linking %s" % name, tmp)
    return exe


def render(app, dev_id, out, opt):
    """the pictures of one board: {"main": image, <name>: image ...}"""
    name, tmp = tgxs.app_info(app)["app"], tempfile.mkdtemp()
    d = tgxs.resolve(dev_id)
    w, h = d["display"]["width"], d["display"]["height"]
    try:
        exe = compile_app(app, dev_id, tmp)
        shots = {"main": "%s_%s.raw" % (name, dev_id)}         # in tmp, by name: a path may hold letters C cannot open on Windows
        ev = [(opt["after"], "shot:%d:%s" % (opt["after"], shots["main"]))]
        for n, ms in opt["shots"]:
            shots[n] = "%s_%s_%s.raw" % (name, dev_id, n)
            ev.append((ms, "shot:%d:%s" % (ms, shots[n])))
        ev += [(ms, "tap:%d:%.6f:%.6f" % (ms, x, y)) for x, y, ms in opt["taps"]]
        ev += [(d[4], "drag:%d:%.6f:%.6f:%.6f:%.6f" % (d[4], *d[:4])) for d in opt.get("drags", [])]      # for the tests
        args = [e for _, e in sorted(ev, key=lambda x: x[0])]
        if opt["cal"] and d["touch"].get("calibrate"):
            shots["calibration"] = "%s_%s_calibration.raw" % (name, dev_id)
            args.insert(0, "cal:0:" + shots["calibration"])
        if opt["notime"]:
            args.append("notime:0")
        said = subprocess.run([exe] + args, capture_output=True, encoding="utf-8", errors="replace", timeout=300, cwd=tmp, env=dict(os.environ, ASAN_OPTIONS="detect_leaks=0:detect_stack_use_after_return=0"))
        for line in sorted(set(said.stdout.splitlines())):
            print("preview: %s" % line.replace(".raw", ""))
        if said.returncode:
            sys.exit("preview: %s stopped on %s (code %d):\n%s" % (name, dev_id, said.returncode, said.stderr[-3000:]))
        pics = {}
        for n, raw in shots.items():
            raw = os.path.join(tmp, raw)
            if os.path.exists(raw):
                pics[n] = _rgb565_to_png(_bytes(raw), w, h, os.path.join(out, "%s_%s%s.png" % (name, dev_id, "" if n == "main" else "_" + n)))
        return pics
    finally:
        shutil.rmtree(tmp, ignore_errors=WIN)       # a virus scanner may still hold a file there


def sheet(app, items, out):
    """all boards at their true size: PX_PER_MM pixels per millimetre, a millimetre grid behind them"""
    from PIL import Image, ImageDraw
    pad, label_h = 40, 150
    sized = []
    for dev_id, img, r in items:
        pitch = r["properties"]["display.pitch_mm"]
        sw, sh = round(img.width * pitch * PX_PER_MM), round(img.height * pitch * PX_PER_MM)
        sized.append((dev_id, img.resize((sw, sh), Image.NEAREST), r))
    W = pad + sum(s[1].width + pad for s in sized)
    H = pad + max(s[1].height for s in sized) + label_h + pad
    can = Image.new("RGB", (W, H), (250, 250, 248))
    dr = ImageDraw.Draw(can)
    for x in range(0, W, PX_PER_MM):
        dr.line([(x, 0), (x, H)], fill=(205, 215, 225) if x % (10 * PX_PER_MM) == 0 else (235, 238, 242))
    for y in range(0, H, PX_PER_MM):
        dr.line([(0, y), (W, y)], fill=(205, 215, 225) if y % (10 * PX_PER_MM) == 0 else (235, 238, 242))
    x = pad
    for dev_id, img, r in sized:
        can.paste(img, (x, pad))
        p, lay = r["properties"], r["layout"]
        text = min((e for e in r["elements"] if "arcmin" in e and e["id"] != "text-copyright"), key=lambda e: e["arcmin"])
        lay_text = "%s layout, %d regions" % (lay["side"], len(lay["regions"])) if lay.get("kind") == "regions" else "scale %d, bars %.0f %%" % (lay["scale"], 100 * lay["flex_share"])
        y = pad + img.height + 12
        lines = ["%s  %.1f in, %d x %d px, %.0f ppi" % (dev_id, p["display.diag_in"], r["w"], r["h"], p["display.ppi"]),
                 lay_text,
                 "smallest text but the copyright: %.2f mm = %.1f' (min %d', rec %d')" % (text["mm"], text["arcmin"], text["min"], text["rec"]),
                 "verdict: %s (%s), %d approved, %d open" % (r["verdict"].upper(), r["mode"], len(r["approved"]), len(r["open"]))]
        for i, t in enumerate(lines):
            dr.text((x, y + 18 * i), t, fill=(30, 30, 30) if i != 3 else
                    {"ok": (20, 130, 60), "warn": (190, 120, 0), "fail": (190, 30, 30)}[r["verdict"]])
        x += img.width + pad
    dr.text((pad, H - pad + 8), "true size at %d px per mm; grid 1 mm, bold every 10 mm. "
            "(C) 2026 Thomas Walloschke, secon trust consult" % PX_PER_MM, fill=(90, 90, 90))
    path = os.path.join(out, "%s_sheet.png" % app)
    can.save(path)
    return path


def main(argv):
    if len(argv) < 2 or argv[1].startswith("-"):
        print(__doc__)
        return 2
    if not WIN and not shutil.which("gcc"):
        sys.exit("preview: gcc is missing - install it with your package manager")
    app, args, boards = argv[1], argv[2:], []
    info = tgxs.app_info(app)
    out = os.path.join(ROOT, "docs", "preview") if info["home"] == ROOT else os.path.join(info["dir"], "preview")
    # the Smoketest: page 1 when its light is up, then a tap on the top and page 2, with a dot on both
    smoke = info["app"] == "smoketest" and info["home"] == ROOT and not any(a.startswith("--") and a not in ("--out", "--governance") for a in args)
    opt = {"after": 1000, "taps": [], "shots": [], "notime": False, "cal": smoke}
    if smoke:
        opt.update(after=2600, taps=[(62, 40, 2200), (50, 5, 2800), (62, 45, 3400)], shots=[("page2", 3900)])
    try:
        while args:
            a = args.pop(0)
            if a == "--out":
                out = os.path.abspath(args.pop(0))
            elif a == "--governance":                 # for the resolver here and for tgxs gen in render()
                os.environ["TGXS_GOVERNANCE"] = os.path.abspath(args.pop(0))
            elif a == "--after":
                opt["after"] = int(args.pop(0))
            elif a == "--tap":
                xy, ms = args.pop(0).split("@")
                x, y = xy.split(",")
                opt["taps"].append((int(x), int(y), int(ms)))
            elif a == "--shot":
                n, ms = args.pop(0).split("@")
                opt["shots"].append((n, int(ms)))
            elif a == "--no-time":
                opt["notime"] = True
            elif a.startswith("-"):
                raise ValueError(a)
            else:
                boards.append(a)
    except (ValueError, IndexError):
        print(__doc__)
        return 2
    if WIN:
        kit()
    os.makedirs(out, exist_ok=True)
    items, rs, name = [], [], info["app"]
    import cleaner
    cleaner.say(app, "preview")
    for b in boards or sorted(tgxs.raw_all()):
        r = resolve.resolve_board(app, b)
        rs.append(r)
        if not r or not r["fits"]:
            print("preview: %s skipped on %s: %s" % (name, b, "; ".join(r["reasons"]) if r else "no design"))
            continue
        pics = render(app, b, out, opt)
        items.append((b, pics["page2"] if smoke else pics["main"], r))
        print("preview: %s_%s.png%s" % (name, b, "".join(" (+ %s)" % n for n in pics if n != "main")))

    def rel(p):
        return os.path.relpath(p, ROOT) if info["home"] == ROOT else p
    if items:
        print("preview: %s" % rel(sheet(name, items, out)))
    rep = os.path.join(out, "%s_report.md" % name)
    with open(rep, "w", encoding="utf-8") as f:
        f.write("# %s: resolved layout and ergonomic verdict\n\n" % name)
        f.write("Generated by `tools/preview.py` (Target-XS %s). Sizes from the boards' stated diagonals; "
                "sensor values and times in the pictures are samples.\n\n" % tgxs.VERSION)
        f.write("![true size](%s_sheet.png)\n\n```\n%s\n```\n\n" % (name, resolve.text_report(rs)))
        f.write("(C) 2026 Thomas Walloschke, secon trust consult\n")
    print("preview: %s" % rel(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
