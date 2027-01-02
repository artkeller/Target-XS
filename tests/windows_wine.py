#!/usr/bin/env python3
# Target-XS - the PC tools with Python for Windows, on Linux under Wine: preview, live preview, studio
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tests/windows_wine.py [--fresh]        needs Linux x64, wine64, the internet and docs/preview, docs/live.html of this version

Not part of run_tests.sh: it fetches about 200 MB into _local/wine (Python for Windows from conda-forge, the packages, the compiler)
and takes some minutes. A copy of the repository runs in a folder with a blank and an umlaut in its name.

What it shows: the tools are right with Windows' paths, its limit of 32767 characters for a command, and its way to start programs;
the pictures are the same pixel by pixel, and the programs of the live preview byte by byte. What it does not show: Wine cannot run the
Zig compiler for Windows, so a stand-in passes its calls to the same version for Linux, which compiles for Windows. The compiler
itself is only tried on a real Windows PC (done on ARM64 on 2026-12-28)."""
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lvgl                                                         # noqa: E402
import preview                                                      # noqa: E402

WORK = os.path.join(ROOT, "_local", "wine")
WINPY, PREFIX = os.path.join(WORK, "python"), os.path.join(WORK, "prefix")
COPY = os.path.join(WORK, "L\u00f6w Test", "target-xs")
CONDA = "https://conda.anaconda.org/conda-forge/win-64/"
FAILS = []

SHIM = r'''
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
int main(void) {                     // in place of zig.exe: hands the call to a script on Linux and waits for its answer
    wchar_t* c = GetCommandLineW();
    static wchar_t b[200000];
    size_t n = wcslen(c);
    FILE* l = fopen("Z:WORK\\longest.log", "a");
    if (l) { fprintf(l, "%u\n", (unsigned)n); fclose(l); }
    if (n >= 32767) { fprintf(stderr, "WinError 206: %u characters\n", (unsigned)n); return 206; }
    if (*c == '"') c = wcschr(c + 1, '"') + 1; else while (*c && *c != ' ') c++;
    char f[600];
    sprintf(f, "Z:WORK\\answers\\%lu_%lu", GetCurrentProcessId(), GetTickCount());
    swprintf(b, 200000, L"\"Z:WORK\\zig.py\" %hs%ls", strrchr(f, '\\') + 1, c);
    STARTUPINFOW si = {sizeof si};
    PROCESS_INFORMATION pi;
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = GetStdHandle(-10); si.hStdOutput = GetStdHandle(-11); si.hStdError = GetStdHandle(-12);
    if (!CreateProcessW(L"Z:WORK\\zig.py", b, 0, 0, 1, 0, 0, 0, &si, &pi)) return 9;
    int r = 7;
    for (;; Sleep(5)) { FILE* q = fopen(f, "r"); if (q) { fscanf(q, "%d", &r); fclose(q); DeleteFileA(f); return r; } }
}
'''
ZIG = r'''#!/usr/bin/python3
import os, subprocess, sys
a = []
for x in sys.argv[2:]:
    for lead in ("-ffile-prefix-map=", ""):
        if x[len(lead):len(lead) + 3].upper() == "Z:\\" and x.startswith(lead):
            x = lead + x[len(lead) + 2:].replace("\\", "/")
            break
        if x[len(lead):len(lead) + 3].upper() == "C:\\" and x.startswith(lead):
            x = lead + "PREFIX/drive_c/" + x[len(lead) + 3:].replace("\\", "/")
            break
    a.append(x)
if a and a[0] in ("cc", "c++") and "-target" not in a:
    a[1:1] = ["-target", "x86_64-windows-gnu"]
env = {"PATH": "/usr/bin:/bin", "HOME": "WORK", "ZIG_GLOBAL_CACHE_DIR": "WORK/cache", "ZIG_LOCAL_CACHE_DIR": "WORK/cache", "LC_ALL": "C.UTF-8"}
r = subprocess.run(["KIT/ziglang/zig"] + a, env=env).returncode
f = "WORK/answers/" + sys.argv[1]
open(f + ".t", "w").write(str(r))
os.rename(f + ".t", f)
'''


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what), flush=True)
    if not cond:
        FAILS.append(what)


def pip(target, *what):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--only-binary=:all:", "--target", target] + list(what), check=True)


def python():
    """Python 3.13 for Windows with what it needs to run, from conda-forge, and the packages of tools/requirements.txt but esptool"""
    if os.path.isfile(os.path.join(WINPY, "ready.txt")):
        return
    print("fetching Python for Windows into _local/wine (one time only)", flush=True)
    shutil.rmtree(WINPY, ignore_errors=True)
    pip(os.path.join(WORK, "py"), "zstandard")
    sys.path.insert(0, os.path.join(WORK, "py"))
    import zstandard
    get = lambda f: urllib.request.urlopen(CONDA + f, timeout=300).read()                                  # noqa: E731
    plain = lambda b: zstandard.ZstdDecompressor().stream_reader(io.BytesIO(b)).read()                     # noqa: E731
    d, by, have = json.loads(plain(get("repodata.json.zst"))), {}, {}
    for f, x in {**d["packages"], **d["packages.conda"]}.items():
        by.setdefault(x["name"], []).append((x.get("timestamp", 0), f, x))
    todo = [("python", lambda x: re.fullmatch(r"3\.13\.\d+", x["version"]) and x["build"].endswith("_cp313"))]
    while todo:
        name, fits = todo.pop()
        if name in have or name not in by or name in ("tzdata", "python_abi", "pip", "ca-certificates", "tk"):
            continue
        have[name] = max([t for t in by[name] if fits(t[2])] or by[name], key=lambda t: t[0])
        for dep in have[name][2]["depends"]:
            top = re.search(r"<(\d+)", dep)
            todo.append((dep.split()[0], lambda x, top=top: not top or int(re.match(r"\d+", x["version"])[0]) < int(top[1]) if x["version"][0].isdigit() else True))
    os.makedirs(WINPY)
    for name, (_, f, _x) in have.items():
        b = get(f)
        if f.endswith(".conda"):
            z = zipfile.ZipFile(io.BytesIO(b))
            t = tarfile.open(fileobj=io.BytesIO(plain(z.read(next(q for q in z.namelist() if q.startswith("pkg-"))))))
        else:
            t = tarfile.open(fileobj=io.BytesIO(b))
        t.extractall(WINPY, filter="data")
    with open(os.path.join(ROOT, "tools", "requirements.txt"), encoding="utf-8") as f:
        want = [x.strip() for x in f if re.match(r"(PyYAML|jsonschema|tzlocal|tzdata)==", x)]
    pip(os.path.join(WINPY, "Lib", "site-packages"), "--platform", "win_amd64", "--python-version", "313", *want, "pyserial")
    open(os.path.join(WINPY, "ready.txt"), "w").close()


def copy():
    """the repository as a user has it, with the kit for Windows and the stand-in for its compiler"""
    shutil.rmtree(os.path.dirname(COPY), ignore_errors=True)
    shutil.copytree(ROOT, COPY, ignore=lambda d, fs: [f for f in fs if f in ("_local", "out", "firmware", "__pycache__", ".git", "backups")])
    for f in glob.glob(os.path.join(COPY, "docs", "preview", "*")) + glob.glob(os.path.join(COPY, "docs", "live*.html")):
        os.remove(f)
    preview.kit()
    src = lvgl.folder()
    shutil.copytree(os.path.dirname(src), os.path.join(COPY, "_local", "lvgl-" + lvgl.VERSION), symlinks=True)
    kit, req = os.path.join(COPY, "_local", "kit"), os.path.join(COPY, "tools", "requirements-kit.txt")
    pip(kit, "--platform", "win_amd64", "--python-version", "313", "-r", req)
    shutil.copy(req, os.path.join(kit, "ready.txt"))
    os.makedirs(os.path.join(WORK, "answers"), exist_ok=True)
    with open(os.path.join(WORK, "zig.py"), "w") as f:
        f.write(ZIG.replace("KIT", preview.KIT).replace("PREFIX", PREFIX).replace("WORK", WORK))
    os.chmod(os.path.join(WORK, "zig.py"), 0o755)
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=os.path.join(WORK, "cache"), ZIG_LOCAL_CACHE_DIR=os.path.join(WORK, "cache"))
    for name, text, out in (("shim", SHIM.replace("WORK", WORK.replace("/", "\\\\")), os.path.join(kit, "ziglang", "zig.exe")),
                            ("git", '#include <stdio.h>\nint main(void) { puts("%s"); return 0; }\n' % lvgl.COMMIT, os.path.join(WINPY, "git.exe"))):
        c = os.path.join(WORK, name + ".c")
        with open(c, "w") as f:
            f.write(text)
        subprocess.run([os.path.join(preview.KIT, "ziglang", "zig"), "cc", "-w", "-target", "x86_64-windows-gnu", c, "-o", out], check=True, env=env)


def windows(*args):
    """starts a tool with Python for Windows; its input and output are pipes, as Wine's Python wants them"""
    wine = next(p for p in ("/usr/lib/wine/wine64", shutil.which("wine64"), shutil.which("wine")) if p and os.path.exists(p))
    env = {"HOME": WORK, "PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "WINEPREFIX": PREFIX, "WINEDEBUG": "-all", "PYTHONIOENCODING": "utf-8", "WINEPATH": "Z:" + WINPY.replace("/", "\\")}
    return subprocess.Popen([wine, os.path.join(WINPY, "python.exe"), "tools/factory.py"] + list(args), cwd=COPY, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def done(*args):
    p = windows(*args)
    out = p.communicate(timeout=1500)[0].decode("utf-8", "replace")
    if p.returncode:
        print(out[-2500:])
    return p.returncode


def main(argv):
    if len(argv) > 1 and argv[1] != "--fresh":
        print(__doc__)
        return 2
    if sys.platform != "linux" or not (os.path.exists("/usr/lib/wine/wine64") or shutil.which("wine64") or shutil.which("wine")):
        sys.exit("windows_wine: needs Linux with wine64")
    if len(argv) > 1:
        shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    python()
    copy()
    longest = os.path.join(WORK, "longest.log")
    if os.path.exists(longest):
        os.remove(longest)
    from PIL import Image, ImageChops
    ok(done("preview", "smoketest") == 0 and done("preview", "clock") == 0, "preview: runs with Python for Windows, in a folder with a blank and an umlaut")
    pics = sorted(glob.glob(os.path.join(ROOT, "docs", "preview", "*.png")))
    other = [os.path.basename(f) for f in pics if not os.path.isfile(os.path.join(COPY, "docs", "preview", os.path.basename(f)))
             or ImageChops.difference(Image.open(f).convert("RGB"), Image.open(os.path.join(COPY, "docs", "preview", os.path.basename(f))).convert("RGB")).getbbox()]
    ok(pics and not other, "preview: all %d pictures are the same as on Linux, pixel by pixel%s" % (len(pics), "" if not other else ": not " + ", ".join(other)))
    ok(done("live", "smoketest") == 0, "live preview: is made with Python for Windows")
    sums = [re.findall(r'"hash": "(\w+)", "id": "(\w+)"', open(os.path.join(r, "docs", "live.html"), encoding="utf-8").read()) if os.path.isfile(os.path.join(r, "docs", "live.html")) else r for r in (ROOT, COPY)]
    ok(sums[0] == sums[1] and sums[0], "live preview: its %d programs are the same as on Linux, byte by byte" % len(sums[0]))
    n = [int(x) for x in open(longest)]
    ok(max(n) < 32767, "no command is longer than Windows allows (%d calls, the longest %d characters)" % (len(n), max(n)))
    p = windows("studio", "tests/cpp_app/app", "ws28b", "--no-browser", "--port", "8416")
    said = []
    threading.Thread(target=lambda: said.extend(iter(p.stdout.readline, b"")), daemon=True).start()
    end = time.time() + 300
    while time.time() < end and not any(b"built" in x for x in said) and p.poll() is None:
        time.sleep(0.2)
    try:
        w = urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://127.0.0.1:8416/app/ws28b.wasm", timeout=10).read()
    except OSError as e:
        w = str(e).encode()
    ok(w[:4] == b"\0asm", "studio: builds a C++ app and gives it to the browser (%d KB)" % (len(w) // 1024))
    # its files: read, saved with their Windows line ends, built again
    url, web = "http://127.0.0.1:8416", urllib.request.build_opener(urllib.request.ProxyHandler({}))
    f = os.path.join(COPY, "tests", "cpp_app", "app", "main", "app.cpp")
    raw = open(f, "rb").read()
    try:
        key = re.search(r'const KEY = "(\w+)"', web.open(url, timeout=10).read().decode()).group(1)
        x = json.loads(web.open(url + "/file?name=main/app.cpp", timeout=10).read())
        shared = json.loads(web.open(url + "/file?name=../core/counter.cpp", timeout=10).read())
        body = json.dumps({"name": x["name"], "text": x["text"].replace('"sent %d"', '"went %d"'), "hash": x["hash"]}).encode()
        code = web.open(urllib.request.Request(url + "/save", body, {"X-Studio-Key": key, "Origin": url, "Content-Type": "application/json"}), timeout=10).status
        end = time.time() + 60
        while time.time() < end and sum(b"built" in x for x in said) < 2:
            time.sleep(0.2)
        ok(code == 200 and shared["text"] and open(f, "rb").read() == raw.replace(b'"sent %d"', b'"went %d"') != raw and sum(b"built" in x for x in said) == 2,
           "studio: gives out the files of the app, saves one from the page, and builds it again")
    except (OSError, AttributeError, KeyError) as e:
        ok(False, "studio: the files of the app: %s" % e)
    p.terminate()
    with open(f, "wb") as g:
        g.write(raw)
    subprocess.run(["wineserver", "-k"], env=dict(os.environ, WINEPREFIX=PREFIX), stderr=subprocess.DEVNULL) if shutil.which("wineserver") else None
    print("windows_wine: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
