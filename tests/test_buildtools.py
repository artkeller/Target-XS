#!/usr/bin/env python3
# Target-XS - build.sh with the helpers ESP-IDF brings: old and new ones, missing ones, a folder shared by two systems
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""ESP-IDF fetches its helpers by a list of its own, which changes: on one PC esptool 5 and esp_idf_size 2, on the next 4 and 1, with
other names for the same thing. Stand-ins here take only the words of their version, as the real ones do. Needs bash; no ESP-IDF."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import factory    # noqa: E402
import sizes      # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def put(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.chmod(path, mode)


def bash(text, **env):
    return subprocess.run(["bash", "-c", text], capture_output=True, text=True, env=dict(os.environ, **env))


def part(name):
    """one function of build.sh, as it stands there"""
    with open(os.path.join(ROOT, "build.sh"), encoding="utf-8") as f:
        return re.search(r"^%s\(\) \{.*?^\}" % name, f.read(), re.M | re.S).group(0) + "\n"


def merging(tmp):
    for version, word, other in (("5.7.0", "merge-bin", "merge_bin"), ("4.12.0", "merge_bin", "merge-bin")):
        d = os.path.join(tmp, "v" + version)
        put(os.path.join(d, "esptool", "__init__.py"), "__version__ = %r\n" % version)
        put(os.path.join(d, "esptool", "__main__.py"), "import sys\na = sys.argv\n"
            "if %r not in a: sys.exit('invalid choice')\nif 'fail' in open('flash_args').read(): sys.exit('broken part')\nopen(a[a.index('-o') + 1], 'w').write('image')\n" % word)
        put(os.path.join(d, "bin", "python"), "#!/bin/sh\nexec '%s' \"$@\"\n" % sys.executable, 0o755)
        env = {"PYTHONPATH": d, "PATH": os.path.join(d, "bin") + os.pathsep + os.environ["PATH"]}
        img, build = os.path.join(d, "x.bin"), os.path.join(d, "build")
        put(os.path.join(build, "flash_args"), "0x0 a.bin\n")
        r = bash("set -euo pipefail\n%s merge_image '%s' esp32s3 0x0 '%s'" % (part("merge_image"), build, img), **env)
        ok(r.returncode == 0 and os.path.isfile(img), "esptool %s: %s is called, not %s %s" % (version, word, other, r.stderr[-300:]))
        put(img + ".json", "{}")
        put(os.path.join(build, "flash_args"), "fail\n")
        r = bash("set -euo pipefail\n%s merge_image '%s' esp32s3 0x0 '%s' || exit 7" % (part("merge_image"), build, img), **env)
        ok(r.returncode == 7 and "broken part" in r.stderr and not os.path.exists(img) and not os.path.exists(img + ".json"),
           "esptool %s: when it fails the build stops, says why and leaves no old image" % version)


def measuring(tmp):
    for version, need in (("2.4", ""), ("1.7", "if '--ng' not in a: sys.exit(\"argument --format: invalid choice: 'json2'\")\n")):
        d = os.path.join(tmp, "size" + version)
        put(os.path.join(d, "esp_idf_size", "__main__.py"), "import sys\na = sys.argv\n%sif 'json2' not in a or '--files' not in a: sys.exit('?')\nif a[-1] == 'none': sys.exit('no such map')\nprint('{}')\n" % need)
        was = os.environ.get("PYTHONPATH")
        os.environ["PYTHONPATH"] = d
        put(os.path.join(d, "esp_idf_size", "__init__.py"), "")
        r, bad = sizes.files_json(sys.executable, "x.map"), sizes.files_json(sys.executable, "none")
        os.environ.pop("PYTHONPATH") if was is None else os.environ.__setitem__("PYTHONPATH", was)
        ok(r.returncode == 0 and r.stdout.strip() == "{}" and bad.returncode != 0 and "no such map" in bad.stderr, "esp_idf_size %s: is asked in its own words, an error of its own is passed on" % version)
    for f in ("sizes.py", "sbom.py"):
        with open(os.path.join(ROOT, "tools", f), encoding="utf-8") as fh:
            ok(fh.read().count('"esp_idf_size"') == (1 if f == "sizes.py" else 0), "%s: esp_idf_size is called in one place only" % f)


def installing(tmp):
    home, stub = os.path.join(tmp, "home"), os.path.join(tmp, "stub")
    put(os.path.join(stub, "git"), '#!/bin/bash\nd="${@: -1}"; mkdir -p "$d"; echo cloned >> "%s/clones"\n' % tmp +
        'printf \'#!/bin/bash\\n[ -f %s/fine ] || exit 1\\n\' > "$d/install.sh"; chmod +x "$d/install.sh"\n' % tmp, 0o755)
    put(os.path.join(stub, "ldconfig"), '#!/bin/bash\n[ -f "%s/usb" ] && echo "libusb-1.0.so.0 (libc6)"; exit 0\n' % tmp, 0o755)
    put(os.path.join(stub, "uname"), "#!/bin/bash\necho Linux\n", 0o755)
    for t in ("cmake", "ninja"):
        put(os.path.join(stub, t), "#!/bin/bash\n", 0o755)
    os.makedirs(home)
    run = lambda: bash('set -euo pipefail; HERE="%s"; VB=normal; IDF_WANT=v5.5.6\nsay() { echo "$@"; }\ndie() { echo "$@" >&2; exit 1; }\n%s%s idf_install' % (       # noqa: E731
        home, part("logrun"), part("idf_install")), PATH=stub + os.pathsep + os.environ["PATH"])
    clones = lambda: open(os.path.join(tmp, "clones")).read().count("cloned") if os.path.exists(os.path.join(tmp, "clones")) else 0                                  # noqa: E731
    r = run()
    ok(r.returncode == 1 and "libusb-1.0-0" in r.stderr and clones() == 0, "without libusb: said before anything is loaded, with the command that helps")
    put(os.path.join(tmp, "usb"), "")
    r = run()
    ok(r.returncode == 1 and clones() == 1 and not os.path.exists(os.path.join(home, "_local", "esp-idf.ready")), "the tools fail to install: it stops")
    put(os.path.join(tmp, "fine"), "")
    r = run()
    ok(r.returncode == 0 and clones() == 1 and os.path.isfile(os.path.join(home, "_local", "esp-idf.ready")), "the next attempt goes on with what is loaded %s" % r.stderr[-200:])


def shared(tmp):
    """one folder for Windows and WSL: each system keeps to its own environment"""
    for name, lines in (("factory.sh", r'^if \[ -n "\$\{TGXS_ENV:-\}" \]; then.*?^fi\n.*?\n'), ("build.sh", r'^VENV=.*?\n.*?\n.*?\n')):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            s = re.search(lines, f.read(), re.M | re.S).group(0)
        for theirs in ("Scripts", "bin"):
            h = os.path.join(tmp, "s" + name + theirs)
            os.makedirs(os.path.join(h, "_local", "venv", theirs))
            r = bash('set -uo pipefail; HERE="%s"; unset TGXS_ENV\n%s\necho "$VENV"' % (h, s))
            want = "venv-linux" if theirs == "Scripts" else "venv"
            ok(os.path.basename(r.stdout.strip()) == want, "%s: beside an environment with %s/ it takes _local/%s %s" % (name, theirs, want, r.stderr[-200:]))
    with open(os.path.join(ROOT, "factory.cmd"), encoding="utf-8") as f:
        ok('if exist "%VENV%\\bin\\" set "VENV=%VENV%-win"' in f.read(), "factory.cmd: beside an environment with bin\\ it takes one of its own")


def says():
    was = factory.VERB
    try:
        factory._not_built("demo", "P1V1R1", "ws43b", os.path.join(ROOT, "..", "demo"), "somewhere")
        said = "-"
    except SystemExit as e:
        said = str(e)
    factory.VERB = was
    ok("./build.sh --app '%s' ws43b" % os.path.abspath(os.path.join(ROOT, "..", "demo")) in said and "cd '%s'" % ROOT in said and "of your PC only" in said, "factory flash without an image: names the command that makes it")


def main():
    if not shutil.which("bash"):
        print("skip  no bash")
        return 0
    tmp = tempfile.mkdtemp()
    try:
        merging(tmp)
        measuring(tmp)
        installing(tmp)
        shared(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    says()
    print("test_buildtools: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
