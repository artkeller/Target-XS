#!/usr/bin/env python3
# Target-XS - the board BOMs and the Integration BOMs (tools/boardbom.py)
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""No board, no ESP-IDF: looks at boms/, at the Integration BOMs beside the images in firmware/, and at what the tool does
when a board answers differently."""
import copy
import glob
import hashlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import boardbom                                                     # noqa: E402
import tgxs                                                         # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def props(c):
    return {p["name"][5:]: p["value"] for p in c.get("properties", [])}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def whole(b):
    """what is wrong with how a BOM hangs together"""
    main, bad = b["metadata"]["component"], []
    refs = [main["bom-ref"]] + [c["bom-ref"] for c in b["components"]]
    deps = {d["ref"]: d["dependsOn"] for d in b["dependencies"]}
    if len(set(refs)) != len(refs) or set(deps) != set(refs) or any(x not in refs for v in deps.values() for x in v):
        bad.append("parts and dependencies do not match")
    seen, todo = set(), [refs[0]]
    while todo:
        x = todo.pop()
        if x not in seen:
            seen.add(x)
            todo += deps.get(x, [])
    if seen != set(refs):
        bad.append("not reached: %s" % sorted(set(refs) - seen))
    if b["compositions"] != [{"aggregate": "incomplete", "assemblies": [b["compositions"][0]["assemblies"][0]]}] or b["compositions"][0]["assemblies"][0] not in refs:
        bad.append("does not say that it is incomplete")
    if any("vulnerab" in k for k in b):
        bad.append("vulnerabilities")
    return bad


def schema(files):
    try:
        from cyclonedx.schema import SchemaVersion
        from cyclonedx.validation.json import JsonStrictValidator
    except ImportError:
        print('skip  the schema of CycloneDX 1.6: pip install "cyclonedx-python-lib[json-validation]" brings it')
        return
    v = JsonStrictValidator(SchemaVersion.V1_6)
    bad = [os.path.basename(f) for f in files if v.validate_str(read(f))]
    ok(files and not bad, "all %d are valid by the schema of CycloneDX 1.6%s" % (len(files), "" if not bad else ": not " + ", ".join(bad)))


def main():
    bs = {d["id"]: (v, d, b) for v, d, b in boardbom.all_boards()}
    t = boardbom.table()
    files = sorted(glob.glob(os.path.join(ROOT, "boms", "*.cdx.json")))
    ok(sorted(os.path.basename(f) for f in files) == sorted(boardbom.name_of(v) for v, _, _ in bs.values()), "a board BOM for each released variant, and no other: %d" % len(files))
    ok(all(json.loads(read(os.path.join(ROOT, "boms", boardbom.name_of(v)))) == b for v, _, b in bs.values()), "boms/ is up to date")
    ok(read(os.path.join(ROOT, "docs", "BOMS.md")) == boardbom.page([bs[i] for i in bs]), "docs/BOMS.md is up to date")
    bad = {i: whole(b) for i, (_, _, b) in bs.items()}
    ok(not any(bad.values()), "each part once, all reached from the board, called incomplete, no vulnerabilities %s" % {k: x for k, x in bad.items() if x})
    text = "".join(read(f) for f in files)
    ok(not re.search(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}|/home/|/tmp/|[A-Z]:\\\\", text), "no MAC address and no path of a PC")
    schema(files)

    # how something is known
    parts = {i: {c["bom-ref"]: c for c in b["components"]} for i, (_, _, b) in bs.items()}
    ok(all(props(c)["presence"] in ("measured", "vendor") and props(c)["identity"] in ("measured", "vendor", "derived") and props(c)["evidence"] for x in parts.values() for c in x.values()),
       "every part says how it is known that it is there, what it is, and what was seen")
    named = {(i, r) for i, x in parts.items() for r, c in x.items() if props(c)["identity"] == "measured" and r not in ("chip", "psram")}
    ok(named == {("fnk0114b", "st7789"), ("fnk0114s", "st7796"), ("ws28b", "gt911"), ("ws28b", "gt911-firmware"), ("ws28b", "qmi8658"), ("ws43b", "gt911"), ("ws43b", "gt911-firmware")},
       "only what named itself has a measured identity: %s" % sorted(named))
    f = parts["ws28b"]["flash"]
    ok("XMC" in f["manufacturer"]["name"] and "W25Q128J" in props(f)["evidence"] and "another part" in props(f)["evidence"], "ws28b: another flash than the schematic names, and the BOM says so")
    ok(parts["ws28b"]["gt911-firmware"]["version"] == "0x1060" and parts["fnk0114s"]["chip"]["version"] == "v3.1", "versions as the parts state them: GT911 firmware 0x1060, chip v3.1")
    ok(props(parts["ws43b"]["ch422g"])["presence"] == "vendor" and "not asked" in props(parts["ws43b"]["ch422g"])["evidence"], "a part that must not be asked is not called measured")
    ids = {x["name"] for x in t["parts"].values()}
    ok(len(ids) == len(t["parts"]) and all(x["use"] in ("always", "itself", "never") or x["use"] in tgxs.CAP_NAMES for x in t["parts"].values()), "parts.yaml: no name twice, each use is known")

    # a board that answers differently
    v, d, b = bs["ws28b"]
    w = copy.deepcopy(v)
    w["marks"]["flash.id"] = "EF4018"
    n = boardbom.board_bom(w, d, t)
    x = {c["bom-ref"]: c for c in n["components"]}["flash"]
    ok(x["name"] == "flash EF4018" and "manufacturer" not in x and n["serialNumber"] != b["serialNumber"], "a flash not in the list: its number, no guessed maker, another BOM number")
    w = copy.deepcopy(v)
    w["marks"]["i2c.15.7"] = "20 6B"
    x = {c["bom-ref"]: c for c in boardbom.board_bom(w, d, t)["components"]}["pcf85063"]
    ok(props(x)["presence"] == "vendor" and "did not answer" in props(x)["evidence"], "a clock that does not answer is not called measured")
    ok(boardbom.board_bom(v, d, t) == b, "the same variant gives the same BOM")

    # with an image on it
    made = sorted(glob.glob(os.path.join(ROOT, "firmware", "*_%s.*.integration.cdx.json" % tgxs.VERSION)))
    images = sorted(glob.glob(os.path.join(ROOT, "firmware", "*_%s.cdx.json" % tgxs.VERSION)))
    images = [x for x in images if not os.path.basename(x).startswith(("analyzer_", "probe_", "look_"))]
    if not images:
        print("skip  no images of this version in firmware/ (build.sh --all makes them)")
    else:
        ok(len(made) == len(images), "an Integration BOM for each of the %d images of an app" % len(images))
        schema(made)
        for f in made:
            b, bad = json.loads(read(f)), []
            bad += whole(b)
            comp = {c["bom-ref"]: c for c in b["components"]}
            img = next(c for c in comp.values() if c["type"] == "firmware" and c["bom-ref"].startswith("image:"))
            brd = next(c for r, c in comp.items() if r.startswith("board:"))
            for c, where in ((img, "firmware"), (brd, "boms")):
                l = c["externalReferences"][0]
                p = os.path.join(ROOT, where, l["comment"].split(": ")[1])
                raw = open(p, "rb").read()
                o = json.loads(raw)
                if l["hashes"][0]["content"] != hashlib.sha256(raw).hexdigest() or l["url"] != "urn:cdx:%s/%d" % (o["serialNumber"][9:], o["version"]):
                    bad.append("the link to %s does not hold" % os.path.basename(p))
            if img["hashes"][0]["content"] != hashlib.sha256(open(os.path.join(ROOT, "firmware", img["name"] + ".bin"), "rb").read()).hexdigest():
                bad.append("not the image beside it")
            board = json.load(open(p, encoding="utf-8"))
            urns = {"urn:cdx:%s/1#%s" % (board["serialNumber"][9:], c["bom-ref"]) for c in board["components"]}
            if {c["externalReferences"][0]["url"] for c in comp.values() if c not in (img, brd)} != urns:
                bad.append("the parts are not those of the board BOM")
            ok(not bad, "%s: image and board by number and SHA-256, every part of the board%s" % (os.path.basename(f), " - " + "; ".join(bad) if bad else ""))
        at = {b: json.loads(read(f)) for f in made for b in [os.path.basename(f).split("_")[1]]}
        use = {b: {c["bom-ref"]: props(c).get("used_by_image") for c in x["components"]} for b, x in at.items()}
        ok(use["ws43b"]["tja1051"] == use["ws43b"]["sp3485"] == use["ws43b"]["pc817x"] == "no" and use["ws43b"]["gt911"] == "yes" and use["ws43b"]["cs8501"] == "itself",
           "ws43b: the Smoketest leaves CAN, RS485 and the isolated outputs alone")
        with tempfile.TemporaryDirectory() as tmp:
            m = os.path.join(tmp, "requires.yaml")
            with open(m, "w", encoding="utf-8") as g:
                g.write("app: ticker\nname: Ticker\nversion: P1V1R1\nrequires: [rtc]\n")
            src = os.path.join(tmp, "x.cdx.json")
            with open(images[-2], encoding="utf-8") as g, open(src, "w", encoding="utf-8") as h:
                h.write(g.read())
            dev = os.path.basename(images[-2]).split("_")[1]
            x = json.loads(read(boardbom.integrate(src, dev, m)[0]))
            u = {c["bom-ref"]: props(c).get("used_by_image") for c in x["components"]}
            ok(dev == "ws28b" and u["pcf85063"] == "yes" and u["st7701"] == u["gt911"] == u["qmi8658"] == "no", "an app that asks for the clock only: display, touch and motion sensor stand as not used")
            try:
                boardbom.integrate(src, "ws43b", m)
                ok(False, "an image for another board is refused")
            except SystemExit as e:
                ok("not the SBOM of an image for ws43b" in str(e), "an image for another board is refused")
    print("test_boms: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
