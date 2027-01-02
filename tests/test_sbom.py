#!/usr/bin/env python3
# Target-XS - the SBOM of each image, its page, and the READMEs of the folders
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""No board, no ESP-IDF: looks at the released images in firmware/ and at the rules in tools/sbom.py."""
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sbom                                                         # noqa: E402
import sbom_report                                                  # noqa: E402
import tgxs                                                         # noqa: E402

FAILS = []


def ok(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def props(c):
    return {p["name"]: p["value"] for p in c.get("properties", [])}


def one(path):
    """what is wrong with one SBOM"""
    text = open(path, encoding="utf-8").read()
    b, image = json.loads(text), path[:-len(".cdx.json")] + ".bin"
    raw = open(image, "rb").read()
    bad, main, comps = [], b["metadata"]["component"], b["components"]
    if main["hashes"][0]["content"] != hashlib.sha256(raw).hexdigest() or main["hashes"][1]["content"] != hashlib.sha512(raw).hexdigest():
        bad.append("is not the SBOM of the image beside it")
    refs = [c["bom-ref"] for c in comps] + [main["bom-ref"]]
    if len(set(refs)) != len(refs):
        bad.append("a part twice")
    deps = {d["ref"]: d["dependsOn"] for d in b["dependencies"]}
    if set(deps) != set(refs) or not all(x in refs for v in deps.values() for x in v):
        bad.append("parts and dependencies do not match")
    seen, todo = set(), [main["bom-ref"]]
    while todo:
        x = todo.pop()
        if x not in seen:
            seen.add(x)
            todo += deps[x]
    if seen != set(refs):
        bad.append("not reached from the image: %s" % sorted(set(refs) - seen))
    for c in comps + [main]:
        p = props(c)
        if not c.get("version") or "{" in c["version"] or not c["supplier"]["name"] or not c.get("licenses"):
            bad.append("%s: no version, supplier or licence" % c["bom-ref"])
        if not all("bsi:component:" + k in p for k in ("executable", "archive", "structured", "filename", "effectiveLicence")):
            bad.append("%s: a BSI property is missing" % c["bom-ref"])
        if not (c["bom-ref"].startswith(("file:", "image:")) or any(k.startswith("tgxs:bytes:") for k in p)):
            bad.append("%s: no bytes" % c["bom-ref"])
    if re.search(r"/home/|/tmp/|/root/|[A-Z]:\\\\|(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", text):
        bad.append("a path of the PC or a MAC")
    if any("vulnerab" in k for k in b):
        bad.append("vulnerabilities")
    # the parts are the program: their bytes add up to it, up to what lies between them (ESP-IDF's own sum is over its components)
    n = sum(int(props(c).get("tgxs:bytes:app", 0)) for c in comps if c["bom-ref"] != "esp-idf")
    if not os.path.basename(path).startswith(("probe_", "look_")) and not 0.85 * len(raw) < n + 0x10000 < 1.02 * len(raw):
        bad.append("the parts add up to %d of %d bytes" % (n, len(raw)))
    return bad


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "firmware", "*_%s.cdx.json" % tgxs.VERSION)))
    images = sorted(glob.glob(os.path.join(ROOT, "firmware", "*_%s.bin" % tgxs.VERSION)))
    if not images:
        print("skip  no images of this version in firmware/ (build.sh --all makes them)")
    else:
        ok([f[:-9] for f in files] == [i[:-4] for i in images], "each of the %d images has its SBOM" % len(images))
        for f in files:
            bad = one(f)
            ok(not bad, "%s: right image, every part with version, supplier, licence and bytes%s" % (os.path.basename(f), "" if not bad else " - " + "; ".join(bad)))
        at = {os.path.basename(f).split("_")[1]: json.load(open(f, encoding="utf-8")) for f in files if "smoketest_" in f}
        have = {b: {c["bom-ref"] for c in x["components"]} for b, x in at.items()}
        if {"ws28b", "fnk0114s"} <= set(have):
            ok("esp-idf/esp_psram" in have["ws28b"] and "esp-idf/esp_psram" not in have["fnk0114s"], "what only one board needs is only in its SBOM (PSRAM)")
        ok(all("esp-idf-carries/freertos" in h and "compiler/newlib" in h and "esp-idf/wpa_supplicant" not in h and "esp-idf/esp_wifi" not in h for h in have.values()),
           "FreeRTOS and Newlib are named on their own; Wi-Fi is compiled by ESP-IDF, but not in the image, so not in the SBOM")
        probes = [json.load(open(f, encoding="utf-8")) for f in files if os.path.basename(f).startswith(("probe_", "look_"))]
        ok(all(not any(c["bom-ref"] in ("esp-idf/spi_flash", "esp-idf/nvs_flash") for c in b["components"]) for b in probes), "the probe and the look program have no driver for the flash: their SBOM shows it")

        try:
            from cyclonedx.schema import SchemaVersion
            from cyclonedx.validation.json import JsonStrictValidator
            v = JsonStrictValidator(SchemaVersion.V1_6)
            bad = [os.path.basename(f) for f in files if v.validate_str(open(f, encoding="utf-8").read())]
            ok(not bad, "all %d are valid by the schema of CycloneDX 1.6%s" % (len(files), "" if not bad else ": not " + ", ".join(bad)))
        except ImportError:
            print('skip  the schema of CycloneDX 1.6: pip install "cyclonedx-python-lib[json-validation]" brings it')

    ok(sbom.both({"MIT", "Apache-2.0"}) == "Apache-2.0 AND MIT" and sbom.both({"MIT"}) == "MIT", "licences of one part are joined")
    ok(sbom.both({"MIT", "Apache-2.0 OR GPL-2.0-or-later"}) == "(Apache-2.0 OR GPL-2.0-or-later) AND MIT", "a choice stays a choice")
    ok(sbom.effective("(Apache-2.0 OR GPL-2.0-or-later) AND MIT") == "Apache-2.0 AND MIT", "of a choice the first is used here")
    ok(sbom.effective("GPL-3.0-or-later WITH GCC-exception-3.1") == "GPL-3.0-or-later WITH GCC-exception-3.1", "an exception stays with its licence")

    raw = open(sbom_report.SUNSHINE, "rb").read()
    note = open(os.path.join(ROOT, "tools", "third_party", "sunshine", "PROVENANCE.md"), encoding="utf-8").read()
    ok(sbom_report.sha256(raw) == sbom_report.SUNSHINE_SHA256 and sbom_report.SUNSHINE_SHA256 in note, "Sunshine is the pinned file, and its provenance says the same")
    for f in sorted(glob.glob(os.path.join(ROOT, "firmware", "*_%s.sbom.html" % tgxs.VERSION))):
        t = open(f, encoding="utf-8").read()
        num = json.load(open(f[:-len(".sbom.html")] + ".cdx.json", encoding="utf-8"))["serialNumber"]
        out = re.findall(r'<(?:script|link)[^>]+(?:src|href)="https?://', t)
        bare = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", t)         # what stands in the page itself, not in a library
        ok(num in t and not out and bare.count("Vulnerabilities were not looked up") == 1 and "(C) 2026 Thomas Walloschke" in bare and "secon trust consult" in t,
           "%s: of this SBOM, loads nothing from the internet, says that no vulnerabilities were looked up" % os.path.basename(f))

    # the READMEs of the folders
    ok(not tgxs.readmes(), "every folder has its README, and it names what is there")
    with tempfile.TemporaryDirectory() as t:
        for d in ("apps", "boards", "boms", "catalog", "docs", "governance", "prompt", "schema", "tests", "tools", "ui", "web"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(t, d), ignore=shutil.ignore_patterns("out", "__pycache__", "firmware", "sdkconfig"))
        shutil.copy(os.path.join(ROOT, "README.md"), t)
        ok(not tgxs.readmes(t), "the same in a copy")
        os.remove(os.path.join(t, "schema", "README.md"))
        os.remove(os.path.join(t, "boards", "esp32", "battery", "battery.c"))
        open(os.path.join(t, "catalog", "new.yaml"), "w").close()
        e = " | ".join(tgxs.readmes(t))
        ok("schema has no README.md" in e and "names battery.c, which is not there" in e and "catalog/README.md: does not name new.yaml" in e, "a missing README, a file that is gone and a new one are reported")

    print("test_sbom: %d FAIL" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
