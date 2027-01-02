#!/usr/bin/env python3
# Target-XS - what an image is made of: its software bill of materials (SBOM), CycloneDX 1.6 with the BSI TR-03183-2 properties
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/sbom.py <what> <target> <version> <image.bin> --build <folder> --idf <ESP-IDF> --idf-python <python>
                         [--app-dir <folder>] [--board <id>] [--lvgl <folder>]

Called by build.sh after each build. Writes <image>.cdx.json beside the image. what: the app's name, "analyzer", "probe" or "look".

Nothing is listed because it might be in there: the linker's map says which object files really are in the image, the
compiler's list says from which source each was made, and the source says where it belongs (tools/sbom_parts.yaml, or
the sbom.yml ESP-IDF keeps beside parts of others) and under which licence it stands (its SPDX line).

The same image gives the same SBOM: the time stamp is the release date, not the clock (or SOURCE_DATE_EPOCH).
Vulnerabilities are not in it: they change, the image does not (TR-03183-2 keeps them apart as well). The chip's own ROM
is not in it either: it is part of the board. tools/sbom_report.py makes a page to look at from it."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import uuid

import yaml

import sizes

VERSION = "P1V1R20"
MAGIC = "TGXS-P1V1R20-20270102"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SUPPLIER = {"name": "secon trust consult", "contact": [{"email": "contact@secon-tc.eu"}]}
COPYRIGHT = "(C) 2026 Thomas Walloschke, secon trust consult"
SPDX = re.compile(r"SPDX-License-Identifier:\s*([^\n*]+)")


def _read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def digests(path):
    with open(path, "rb") as f:
        raw = f.read()
    return [{"alg": "SHA-256", "content": hashlib.sha256(raw).hexdigest()}, {"alg": "SHA-512", "content": hashlib.sha512(raw).hexdigest()}]


def bsi(filename, executable, structured, licence):
    return [{"name": "bsi:component:" + k, "value": v} for k, v in (
        ("executable", "executable" if executable else "non-executable"), ("archive", "no archive"),
        ("structured", "structured" if structured else "unstructured"), ("filename", filename), ("effectiveLicence", licence))]


def both(licences):
    """one SPDX expression for all of them"""
    ls = sorted(set(licences))
    return " AND ".join("(%s)" % x if len(ls) > 1 and " OR " in x else x for x in ls)


def effective(spdx):
    """of a choice (A OR B) the first is the one used here"""
    return both(re.sub(r"[()]", "", x).split(" OR ")[0].strip() for x in re.split(r" AND (?![^(]*\))", spdx))


def licence_entry(spdx, names):
    if spdx in names:
        return [{"license": {"name": names[spdx]}}]
    return [{"expression": spdx}] if re.search(r" (AND|OR|WITH) ", spdx) else [{"license": {"id": spdx}}]


class Trees:
    """where a source belongs"""

    def __init__(self, a, parts, idf_version):
        self.table = parts
        self.lvgl_version = re.search(r'^VERSION = "([\d.]+)"', _read(os.path.join(ROOT, "tools", "lvgl.py")), re.M).group(1)
        with open(os.path.join(ROOT, "catalog", "timezones.json"), encoding="utf-8") as f:
            iana = json.load(f)["iana"]
        self.words = {"idf": idf_version, "lvgl": self.lvgl_version, "iana": iana}
        self.app, self.version = a.what, a.version
        self.app_dir = os.path.realpath(a.app_dir) if a.app_dir else None
        self.build = os.path.realpath(a.build)
        self.idf = os.path.realpath(a.idf)
        self.lvgl = os.path.realpath(a.lvgl) if a.lvgl else None
        self._own = {}

    def _entry(self, e, tree):
        v = str(e["version"])
        for k, x in self.words.items():
            v = v.replace("{%s}" % k, x)
        out = dict(e, version=v, url=e.get("url", "").replace("{idf}", self.words["idf"]), ref="%s/%s" % (tree, e["name"]), under=tree)
        if e.get("cpe"):
            out["cpe"] = e["cpe"].replace("{}", v)
        return out

    def _table(self, tree, rel):
        return next((self._entry(e, tree) for e in self.table[tree] if re.match(e["path"], rel)), None)

    def idf_own(self, rel):
        """the sbom.yml ESP-IDF keeps nearest above a source, if it describes one part with a version"""
        d = os.path.dirname(rel)
        while d.count("/") >= 1:
            if d not in self._own:
                p = os.path.join(self.idf, d, "sbom.yml")
                y = yaml.safe_load(_read(p)) if os.path.isfile(p) else None
                self._own[d] = y if y and y.get("version") else None
            y = self._own[d]
            if y:
                name = y.get("name") or os.path.basename(d)
                v = str(y["version"])
                who = re.sub(r"^\w+:\s*|\s*<.*>$", "", y.get("originator") or y["supplier"])
                return {"name": name.lower().replace(" ", "-"), "version": v, "supplier": who, "description": y.get("description", ""), "ref": "esp-idf-carries/" + name.lower().replace(" ", "-"),
                        "under": "esp-idf", "cpe": y["cpe"].replace("{}", v) if y.get("cpe") else None,
                        "url": "https://github.com/espressif/esp-idf/tree/v%s/%s" % (self.words["idf"], d)}
            d = os.path.dirname(d)
        return None

    def of(self, src):
        """the part a source belongs to"""
        s = os.path.realpath(src)
        inside = lambda top: top and s.startswith(top + os.sep)             # noqa: E731
        if inside(self.build):                       # written by the build itself: one line that names the ELF file
            return {"ref": "target-xs", "tree": "target-xs"}
        if inside(self.idf):
            rel = os.path.relpath(s, self.idf).replace(os.sep, "/")
            p = self._table("esp-idf", rel) or self.idf_own(rel)
            if p:
                return p
            c = rel.split("/")[1]
            return {"ref": "esp-idf/" + c, "name": c, "version": self.words["idf"], "supplier": "Espressif Systems (Shanghai) CO LTD", "under": "esp-idf",
                    "description": "ESP-IDF component " + c, "url": "https://github.com/espressif/esp-idf/tree/v%s/components/%s" % (self.words["idf"], c), "part_of": "esp-idf"}
        if inside(self.lvgl):
            return self._table("lvgl", os.path.relpath(s, self.lvgl).replace(os.sep, "/")) or {"ref": "lvgl", "tree": "lvgl"}
        if inside(self.app_dir):
            return {"ref": "app", "tree": "app"}
        if inside(ROOT):
            rel = os.path.relpath(s, ROOT).replace(os.sep, "/")
            return self._table("target-xs", rel) or {"ref": "target-xs", "tree": "target-xs"}
        return {"ref": "app", "tree": "app"}          # sources: a folder outside the app's own

    def library(self, path, toolchain):
        """a ready-made library"""
        name = os.path.basename(path)[3:].rsplit(".", 1)[0]
        e = self.table["library"].get(name)
        if e is None:
            raise SystemExit("sbom: %s is in the image, but tools/sbom_parts.yaml does not know it: say there whose it is" % os.path.basename(path))
        if "same" in e:
            e = self.table["library"][e["same"]]
        self.words.update(toolchain)
        out = self._entry(e, "compiler" if name != "xt_hal" else "esp-idf")
        return dict(out, under="esp-idf") if name == "xt_hal" else dict(out, under=None)


def linked(python, mapfile):
    """{file of the map: bytes in the image}, what the linker kept"""
    r = sizes.files_json(python, mapfile)
    if r.returncode:
        raise SystemExit("sbom: esp_idf_size failed: %s" % (r.stderr.strip().splitlines() or ["?"])[-1])
    out = {}
    for name, x in json.loads(r.stdout).items():
        n = sum(s["size"] for t in x["memory_types"].values() for sec, s in t["sections"].items() if not sec.endswith((".bss", ".noinit", ".heap", ".rtc_reserved")))
        ram = sum(s["size"] for t in x["memory_types"].values() for sec, s in t["sections"].items() if sec.endswith((".bss", ".noinit")))
        if n or ram:
            out[name] = n
    return out


def sources(build):
    """{(folder of the library, object file): [source]}, from the compiler's list"""
    out = {}
    for x in json.loads(_read(os.path.join(build, "compile_commands.json"))):
        o = x["output"].replace("\\", "/")
        top = o.split("/CMakeFiles/")[0] if "/CMakeFiles/" in o else ""
        out.setdefault((top, os.path.basename(o)), []).append(x["file"])
    return out


def toolchain(build):
    """versions of what comes with the compiler"""
    cc = json.loads(_read(os.path.join(build, "compile_commands.json")))[0]["command"].split()[0]
    m = re.search(r"/esp-([\d.]+)_(\d+)/", cc)
    bases = [os.path.join(os.path.dirname(cc), "..", "xtensa-esp-elf", d, "_newlib_version.h") for d in ("include", "sys-include")]
    h = next((_read(p) for p in bases if os.path.isfile(p)), "")
    v = re.search(r'_NEWLIB_VERSION "([\d.]+)"', h)
    if not m or not v:
        raise SystemExit("sbom: cannot tell the versions of the compiler and its C library from %s" % cc)
    return {"gcc": "%s (esp-%s_%s)" % (m[1], m[1], m[2]), "newlib": v[1]}


def collect(trees, python, build, mapfile, where, parts):
    """adds what one binary contains to parts: {ref: part with bytes per binary and licences}"""
    src, tc = sources(build), toolchain(build)
    for name, n in linked(python, mapfile).items():
        lib, _, obj = name.rpartition(":")
        top = os.path.dirname(lib).replace("\\", "/")
        files = src.get((top, obj)) or ([x for (t, o), fs in src.items() if o == obj and not lib for x in fs])
        if files:
            found = [(trees.of(f), f) for f in files]
        elif not lib or os.path.isabs(lib) or lib.startswith(".."):
            if not lib or os.path.basename(obj).startswith("crt"):
                p = trees.library("libgcc.a", tc)     # the start files of the compiler
            else:
                p = trees.library(lib, tc)
            found = [(p, None)]
        else:
            raise SystemExit("sbom: no source for %s" % name)
        for i, (p, f) in enumerate(found):
            x = parts.setdefault(p["ref"], dict(p, bytes={}, licences=set(), files=set()))
            x["bytes"][where] = x["bytes"].get(where, 0) + (n if i == 0 else 0)
            x["files"].add(name)
            m = SPDX.search(_read(f)[:4000]) if f else None
            if m:
                x["licences"].add(m.group(1).strip().rstrip("*/ ").strip())


def component(p, names, default, binaries):
    lic = p.get("licence") or both(p["licences"]) or default
    out = {"type": p.get("type", "library"), "bom-ref": p["ref"], "supplier": {"name": p["supplier"]}, "name": p["name"], "version": p["version"],
           "description": p["description"], "licenses": licence_entry(lic, names)}
    if p.get("part_of"):
        out["group"] = p["part_of"]
    if p.get("cpe"):
        out["cpe"] = p["cpe"]
    if p.get("purl"):
        out["purl"] = p["purl"]
    if p.get("copyright"):
        out["copyright"] = p["copyright"]
    if p.get("url"):
        out["externalReferences"] = [{"type": "website" if "github.com" not in p["url"] else "vcs", "url": p["url"]}]
    out["properties"] = bsi(p.get("filename", p["name"]), p.get("type") != "data", True, effective(lic)) + [
        {"name": "tgxs:bytes:" + w, "value": str(p["bytes"][w])} for w in binaries if w in p["bytes"]]
    return out


def make(a):
    parts_file = yaml.safe_load(_read(os.path.join(ROOT, "tools", "sbom_parts.yaml")))
    names = parts_file["licence_names"]
    v = _read(os.path.join(a.idf, "tools", "cmake", "version.cmake"))
    idf_version = ".".join(re.search(r"IDF_VERSION_%s (\d+)" % k, v).group(1) for k in ("MAJOR", "MINOR", "PATCH"))
    trees = Trees(a, parts_file, idf_version)
    own = a.what in ("analyzer", "probe", "look")
    image = os.path.basename(a.image)
    parts, binaries = {}, ["app"]
    collect(trees, a.idf_python, a.build, os.path.join(a.build, a.what + ".map"), "app", parts)
    boot = os.path.join(a.build, "bootloader")
    if a.what not in ("probe", "look"):
        binaries.append("bootloader")
        collect(trees, a.idf_python, boot, os.path.join(boot, "bootloader.map"), "bootloader", parts)

    # the trees themselves
    trees_of = {
        "app": dict(name=a.what, version=a.version, supplier="the app's author", description="The app itself", default=None),
        "target-xs": dict(name="target-xs", version=VERSION, supplier=SUPPLIER["name"], description="Board layer, clock, options and board check", default="Apache-2.0", copyright=COPYRIGHT),
        "lvgl": dict(name="lvgl", version=trees.lvgl_version, supplier="LVGL Kft", description="Graphics library", default="MIT", url="https://github.com/lvgl/lvgl",
                     purl="pkg:github/lvgl/lvgl@v" + trees.lvgl_version),
        "esp-idf": dict(name="esp-idf", version=idf_version, supplier="Espressif Systems (Shanghai) CO LTD", description="The SDK: the components listed under it are the ones linked",
                        default="Apache-2.0", url="https://github.com/espressif/esp-idf", purl="pkg:github/espressif/esp-idf@v" + idf_version,
                        cpe="cpe:2.3:a:espressif:esp-idf:%s:*:*:*:*:*:*:*" % idf_version)}
    if a.app_dir and os.path.dirname(os.path.realpath(a.app_dir)) == os.path.join(os.path.realpath(ROOT), "apps"):
        trees_of["app"].update(supplier=SUPPLIER["name"], default="Apache-2.0", copyright=COPYRIGHT)
    comps, deps = [], {}
    for t, d in trees_of.items():
        if t == "esp-idf":
            mine = [p for p in parts.values() if p.get("part_of") == "esp-idf"]
            p = {"ref": t, "bytes": {w: sum(x["bytes"].get(w, 0) for x in mine) for w in binaries if any(w in x["bytes"] for x in mine)},
                 "licences": {x for q in mine for x in q["licences"]}}
        else:
            p = parts.pop(t, None)
        if p is None:
            continue
        p = dict(p, **d)
        if not p["licences"] and p["default"] is None:
            p["licence"] = "NOASSERTION"
        comps.append(component(p, dict(names, NOASSERTION="not stated: the app's sources carry no SPDX line"), p["default"], binaries))
        deps[t] = []
    for ref in sorted(parts):
        p = parts[ref]
        comps.append(component(p, names, "Apache-2.0" if p.get("under") == "esp-idf" else None, binaries))
        deps[ref] = []
        if p.get("under") in deps:
            deps[p["under"]].append(ref)
    tops = lambda w: [c["bom-ref"] for c in comps if ("tgxs:bytes:" + w) in {x["name"] for x in c["properties"]}            # noqa: E731
                      and not any(c["bom-ref"] in v for k, v in deps.items() if k in trees_of)]
    title = {"analyzer": "Target-XS board analyzer", "probe": "Target-XS probe, a program for the RAM", "look": "Target-XS look program, for the RAM: a picture, the touch, the LED"}.get(a.what, a.what)
    root = "image:" + image
    if a.what in ("probe", "look"):
        deps[root] = tops("app")
    else:
        files = [("bootloader", os.path.join(boot, "bootloader.bin"), "firmware", "ESP-IDF's second-stage boot loader", trees_of["esp-idf"]["supplier"], idf_version, "Apache-2.0"),
                 ("partitions", os.path.join(a.build, "partition_table", "partition-table.bin"), "data", "The partition table", SUPPLIER["name"], VERSION, "Apache-2.0"),
                 ("app", os.path.join(a.build, a.what + ".bin"), "firmware", "The program", SUPPLIER["name"] if own else trees_of["app"]["supplier"], a.version, None)]
        deps[root] = []
        for w, path, kind, desc, who, ver, lic in files:
            ref = "file:" + os.path.basename(path)
            all_lic = lic or both(x for c in comps if "tgxs:bytes:app" in {q["name"] for q in c["properties"]} for q in c["properties"] if q["name"].endswith("effectiveLicence")
                                  for x in q["value"].split(" AND ") if x != "NOASSERTION")
            comps.insert(len(deps[root]), {"type": kind, "bom-ref": ref, "supplier": {"name": who}, "name": os.path.basename(path), "version": ver, "description": desc, "hashes": digests(path),
                                           "licenses": licence_entry(all_lic, names), "properties": bsi(os.path.basename(path), kind == "firmware", True, all_lic)})
            deps[root].append(ref)
            # the boot loader takes a few parts of ESP-IDF, so they are named one by one; the program names its trees
            deps[ref] = {"app": lambda: tops("app"), "partitions": list,
                         "bootloader": lambda: [c["bom-ref"] for c in comps if c["bom-ref"] not in trees_of and "tgxs:bytes:bootloader" in {x["name"] for x in c["properties"]}]}[w]()
    lic = next((q["value"] for c in comps for q in c["properties"] if c["bom-ref"] == ("target-xs" if own else "app") and q["name"].endswith("effectiveLicence")), "NOASSERTION")
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        import time
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(epoch)))
    else:
        d = MAGIC.rsplit("-", 1)[1]
        stamp = "%s-%s-%sT00:00:00Z" % (d[:4], d[4:6], d[6:])
    hashes = digests(a.image)
    props = bsi(image, True, True, lic) + [{"name": "tgxs:" + k, "value": x} for k, x in (
        ("magic", MAGIC), ("project", "TGXS"), ("organisation", "SECON-TC"), ("target", a.target), ("board", a.board or "every board of this chip"))]
    bom = {"$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json", "bomFormat": "CycloneDX", "specVersion": "1.6",
           "serialNumber": "", "version": 1,
           "metadata": {"timestamp": stamp, "lifecycles": [{"phase": "build"}],
                        "tools": {"components": [{"type": "application", "name": "Target-XS sbom.py", "version": VERSION, "supplier": SUPPLIER}]},
                        "authors": [{"name": "Thomas Walloschke", "email": "contact@secon-tc.eu"}], "supplier": SUPPLIER,
                        "component": {"type": "firmware", "bom-ref": root, "supplier": {"name": SUPPLIER["name"] if own else trees_of["app"]["supplier"]}, "name": image[:-4], "version": a.version,
                                      "description": title + (" for " + a.board if a.board else ""), "hashes": hashes,
                                      "licenses": licence_entry(lic, dict(names, NOASSERTION="not stated: the app's sources carry no SPDX line")), "properties": props},
                        "licenses": [{"license": {"id": "CC0-1.0"}}]},
           "components": comps, "dependencies": [{"ref": k, "dependsOn": sorted(set(x))} for k, x in deps.items()]}
    # a number of its own for each content
    bom["serialNumber"] = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "target-xs#" + hashlib.sha256(json.dumps(bom, sort_keys=True).encode()).hexdigest())
    return bom


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what")
    ap.add_argument("target")
    ap.add_argument("version")
    ap.add_argument("image")
    for k in ("--build", "--idf", "--idf-python"):
        ap.add_argument(k, required=True)
    for k in ("--app-dir", "--board", "--lvgl"):
        ap.add_argument(k)
    a = ap.parse_args(argv[1:])
    a.lvgl = a.lvgl or None
    bom = make(a)
    out = a.image[:-4] + ".cdx.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(bom, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("%s: SBOM %s, %d parts" % (a.board or "%s %s" % (a.what, a.target), os.path.basename(out), sum(not c["bom-ref"].startswith("file:") for c in bom["components"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
