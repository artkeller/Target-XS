#!/usr/bin/env python3
# Target-XS - fetches LVGL into _local/, pinned to one commit; build.sh and preview.py use it for apps with ui: lvgl
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/lvgl.py       prints the folder; fetches LVGL first when it is missing (git, some 100 MB, one time)

9.4.0 on purpose: 9.6 calls many functions deprecated that every example and every AI writes for LVGL 9.
LVGL (MIT licence, github.com/lvgl/lvgl) is not part of this repository. The folder is outside every app; TGXS_LVGL names
another copy, whose version is then your own business."""
import os
import shutil
import subprocess
import sys

VERSION = "9.4.0"
COMMIT = "c016f72d4c125098287be5e83c0f1abed4706ee5"
URL = "https://github.com/lvgl/lvgl.git"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def _head(path):
    r = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def folder():
    own = os.environ.get("TGXS_LVGL")
    if own:
        if not os.path.isfile(os.path.join(own, "lvgl.h")):
            sys.exit("lvgl: TGXS_LVGL=%s has no lvgl.h" % own)
        return os.path.abspath(own)
    path = os.path.join(ROOT, "_local", "lvgl-" + VERSION, "lvgl")
    if os.path.isfile(os.path.join(path, "lvgl.h")) and _head(path) == COMMIT:
        return path
    if not shutil.which("git"):
        sys.exit("lvgl: git is missing - install it with your package manager, then run this again")
    if os.environ.get("TGXS_VERBOSITY") != "quiet":
        print("lvgl: fetching LVGL %s from github.com/lvgl/lvgl into _local/ (one time only)" % VERSION, file=sys.stderr)
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "v" + VERSION, "-c", "advice.detachedHead=false", URL, path])
    if r.returncode:
        sys.exit("lvgl: fetching failed")
    if _head(path) != COMMIT:
        sys.exit("lvgl: tag v%s is commit %s, expected %s - not used" % (VERSION, _head(path), COMMIT))
    return path


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(__doc__)
        sys.exit(2)
    print(folder())
