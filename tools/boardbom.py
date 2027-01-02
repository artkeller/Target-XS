#!/usr/bin/env python3
# Target-XS - what a board is made of (board BOM), and what a board with an image on it is made of (Integration BOM), CycloneDX 1.6
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/boardbom.py boards                          writes boms/<board>-<variant>.cdx.json for each released variant, and docs/BOMS.md
    python tools/boardbom.py integrate <image.cdx.json> --board <id> --app <name or folder>
                                                             writes <image>.<variant>.integration.cdx.json beside the image (build.sh does)

A board BOM comes from a variant a person released (governance/variants): from what a real board answered, not from its
data sheet alone. Every part says two things apart, because they are not known in the same way:
    tgxs:presence   how it is known that something is there: measured (it answered), vendor (the schematic says so)
    tgxs:identity   how it is known what it is:              measured (it named itself), vendor, derived (looked up)
and tgxs:evidence says in words what was seen. A list like this is never complete: resistors, plugs, the panel's glass are
not in it, and the file says so itself (compositions: incomplete).

An Integration BOM repeats neither the SBOM of the image nor the board BOM. It names both by number, version and
SHA-256 (BOM-Link), and states what only both together show: which part of the board this image uses, and which it leaves
alone. Vulnerabilities are in none of the three: they change, the lists do not. They belong into a VEX document of their
own that points to these parts by BOM-Link.

Nothing in it tells one board from its sister: no MAC address, no serial number, no unique number of a chip."""
import argparse
import hashlib
import json
import os
import re
import sys
import uuid

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tgxs                                                         # noqa: E402
import variants                                                     # noqa: E402

VERSION = "P1V1R20"
MAGIC = "TGXS-P1V1R20-20270102"
ROOT = tgxs.ROOT
SUPPLIER = {"name": "secon trust consult", "contact": [{"email": "contact@secon-tc.eu"}]}
CHIPMAKER = "Espressif Systems (Shanghai) CO LTD"


def table(root=ROOT):
    with open(os.path.join(root, "boards", "esp32", "parts.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _props(**k):
    return [{"name": "tgxs:" + n, "value": str(v)} for n, v in k.items() if v not in (None, "")]


def _stamp():
    d = MAGIC.rsplit("-", 1)[1]
    return "%s-%s-%sT00:00:00Z" % (d[:4], d[4:6], d[6:])


def _number(bom):
    """a number of its own for each content"""
    bom["serialNumber"] = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "target-xs#" + hashlib.sha256(json.dumps(bom, sort_keys=True).encode()).hexdigest())
    return bom


def _bom(lifecycle, main, comps, deps, incomplete):
    return _number({
        "$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json", "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": "", "version": 1,
        "metadata": {"timestamp": _stamp(), "lifecycles": [{"phase": lifecycle}],
                     "tools": {"components": [{"type": "application", "name": "Target-XS boardbom.py", "version": VERSION, "supplier": SUPPLIER}]},
                     "authors": [{"name": "Thomas Walloschke", "email": "contact@secon-tc.eu"}], "supplier": SUPPLIER, "component": main,
                     "licenses": [{"license": {"id": "CC0-1.0"}}]},
        "components": comps, "dependencies": [{"ref": k, "dependsOn": sorted(v)} for k, v in deps.items()],
        "compositions": [{"aggregate": "incomplete", "assemblies": [incomplete]}]})


def write(path, bom):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(bom, f, indent=1, ensure_ascii=False)
        f.write("\n")


# ---- the board ---------------------------------------------------------------------------------------------
def _part(ref, name, what, use, presence, identity, evidence, maker=None, version=None, kind="device", **more):
    c = {"type": kind, "bom-ref": ref, "name": name, "description": what}
    if maker:
        c["manufacturer"] = {"name": maker}
    if version:
        c["version"] = version
    if more.get("cpe"):
        c["cpe"] = more.pop("cpe")
    c["properties"] = _props(presence=presence, identity=identity, evidence=evidence, use=use, **more)
    return c


def parts_of(v, d, t):
    """([component], {ref: refs inside it}) of one released variant v of board d; t: parts.yaml"""
    m, out, inside = v["marks"], [], {}
    answers = {int(a, 16): k for k, x in m.items() if re.fullmatch(r"i2c\.\d+\.\d+", k) and x != "none" for a in x.split()}

    def known(pid, presence, identity, evidence, **more):
        p = t["parts"].get(pid)
        if p is None:
            raise SystemExit("boardbom: %s: boards/esp32/parts.yaml does not know %r" % (d["id"], pid))
        out.append(_part(pid, p["name"], p["what"], p["use"], presence, identity, evidence, p.get("maker"), count=p.get("count"), **more))
        return p

    # the chip, its ROM, its flash and PSRAM
    rev = m["chip.revision"]
    chip = next((c for c in t["chips"] if c["target"] == m["chip"] and c["package"] == m["chip.package"] and c["revision"] == rev.split(".")[0]), None)
    out.append(_part("chip", chip["name"] if chip else m["chip"].upper(), "microcontroller", "always", "measured", "measured",
                     "its fuses: package %s, revision %s" % (m["chip.package"], rev), CHIPMAKER, "v" + rev, cpe=chip and chip.get("cpe")))
    out.append(_part("chip-rom", "%s ROM code" % m["chip"].upper().replace("S3", "-S3"), "the first program that runs; fixed in the chip, so only another chip revision changes it",
                     "always", "measured", "derived", "the chip starts through it; it goes with the chip revision", CHIPMAKER, "v" + rev, "firmware"))
    inside["chip"] = ["chip-rom"]
    f, paper = t["flash"].get(m["flash.id"]), d.get("flash_in_schematic")
    size = "%d MB" % (int(m["flash.kb"]) // 1024)
    note = "answers with identity %s; %s" % (m["flash.id"], f["source"] if f else "not in boards/esp32/parts.yaml")
    if paper:
        note += ". The vendor's schematic names a %s: another part than the one that answers" % paper
    out.append(_part("flash", f["name"] if f else "flash " + m["flash.id"], "flash memory, %s: holds the image" % size, "always", "measured", "derived" if f else "measured", note,
                     f and f["maker"], jedec_id=m["flash.id"]))
    if m.get("psram"):
        p = t["psram"].get(m.get("psram.maker"))
        out.append(_part("psram", p["name"] if p else "PSRAM", "external RAM, %s" % m["psram"], "always", "measured", "measured" if p else "derived",
                         "found at its size%s" % ("; the chip's fuses name the maker: %s" % m["psram.maker"] if p else ""), p and p["maker"]))
        inside["chip"].append("psram")
    if d.get("module"):
        out.append(_part("module", d["module"]["name"], "module with the chip and its flash", "always", "vendor", d["module"]["grade"], "the vendor's schematic", d["module"].get("maker")))
        inside["module"] = ["chip", "flash"]

    # display and touch
    pid = d["guard"].get("panel_id")
    if m.get("panel"):
        known(d["display"]["driver"], "measured", "measured", "%s answers %s" % (pid["what"], m["panel"]))
    else:
        known(d["display"]["driver"], "measured", "vendor",
              "shows a picture with this controller's set-up; it was not asked for its name" if d["display"].get("setup") else "shows a picture; it cannot be asked for its name")
    c = d["touch"]["controller"]
    if m.get(c):
        b = [int(x, 16) for x in m[c].split()]
        name, fw = bytes(b[:4]).rstrip(b"\0").decode("ascii", "replace"), "0x%02X%02X" % (b[5], b[4])
        known(c, "measured", "measured", "names itself \"%s\"" % name)
        out.append(_part(c + "-firmware", c.upper() + " firmware", "the touch controller's own program, not part of our image", "touch", "measured", "measured",
                         "its version register", t["parts"][c]["maker"], fw, "firmware"))
        inside[c] = [c + "-firmware"]
    else:
        known(c, "measured", "vendor", "answers its commands; the schematic names the part")

    # what answers on the board's own I2C
    ex = d.get("expander")
    on_bus = ([(ex["chip"], [ex["addr"]] if ex.get("addr") else [])] if ex else []) + [(s["kind"], s.get("addrs", [s.get("addr")])) for s in d.get("sensors", [])]
    for kind, addrs in on_bus:
        at = [a for a in addrs if a in answers]
        who = next((k for k in m if k.startswith(kind + ".")), None)
        if who:
            known(kind, "measured", "measured", "answers at 0x%02X, identity register %s" % (at[0], m[who]))
        elif at:
            known(kind, "measured", "vendor", "answers at 0x%02X; the schematic names the part" % at[0])
        else:
            known(kind, "vendor", "vendor", "the schematic; not asked, because the part takes an address itself as a command" if kind == "ch422g" else "the schematic; it did not answer")
    # the rest: from the schematic, only the USB part says something itself
    for p in d.get("parts", []):
        if p == "ch340" and m.get("usb", "").startswith("1A86:"):
            known(p, "measured", "vendor", "the PC sees it as USB %s; the schematic names the part" % m["usb"])
        else:
            known(p, "vendor", "vendor", "the vendor's schematic")
    return out, inside


def board_bom(v, d, t=None):
    comps, inside = parts_of(v, d, t or table())
    ref = "board:" + d["id"]
    within = {x for xs in inside.values() for x in xs}
    deps = {ref: [c["bom-ref"] for c in comps if c["bom-ref"] not in within]}
    deps.update({c["bom-ref"]: inside.get(c["bom-ref"], []) for c in comps})
    main = {"type": "device", "bom-ref": ref, "manufacturer": {"name": d["vendor"]}, "name": d["name"], "version": v["variant"], "description": "Board, variant \"%s\": %s" % (v["variant"], v["seen"]),
            "externalReferences": [{"type": "documentation", "url": s["url"], "comment": s["what"]} for s in d["sources"]],
            "properties": _props(magic=MAGIC, project="TGXS", organisation="SECON-TC", board=d["id"], variant=v["variant"], evidence=v["evidence"], seen=v["seen"], released="%s, %s" % (v["by"], v["date"]))}
    return _bom("discovery", main, comps, deps, ref)


def name_of(v):
    return "%s-%s.cdx.json" % (v["board"], v["variant"])


def all_boards(root=ROOT):
    """[(variant, board, BOM)] of every released variant"""
    raws, t = tgxs.raw_all(root), table(root)
    return [(v, d, board_bom(v, d, t)) for v in variants.released(root) for d in [tgxs.resolve(v["board"], raws, root)]]


# ---- the board with an image on it ---------------------------------------------------------------------------
def used(part, features):
    """(does this image use it: yes | itself | no, in words)"""
    u = next(p["value"] for p in part["properties"] if p["name"] == "tgxs:use")
    if u in ("always", "itself", "never"):
        return {"always": ("yes", "every image needs it"), "itself": ("itself", "works without the program"), "never": ("no", "our code does not touch it")}[u]
    return ("yes", "for: " + u) if u in features else ("no", "the image did not ask for: " + u)


def _link(bom, path, what):
    """names another BOM by number, version and content"""
    with open(path, "rb") as f:
        raw = f.read()
    return {"type": "bom", "url": "urn:cdx:%s/%d" % (bom["serialNumber"].split(":")[-1], bom["version"]), "comment": "%s: %s" % (what, os.path.basename(path)),
            "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(raw).hexdigest()}]}


def integration(sbom_path, v, d, board, board_path, features):
    with open(sbom_path, encoding="utf-8") as f:
        sbom = json.load(f)
    image = sbom["metadata"]["component"]
    if {p["name"]: p["value"] for p in image["properties"]}.get("tgxs:board") != d["id"]:
        raise SystemExit("boardbom: %s is not the SBOM of an image for %s" % (os.path.basename(sbom_path), d["id"]))
    root, urn = "device", "urn:cdx:%s/%d#" % (board["serialNumber"].split(":")[-1], board["version"])
    img = {k: image[k] for k in ("type", "bom-ref", "supplier", "name", "version", "description", "hashes", "licenses")}
    img["externalReferences"] = [_link(sbom, sbom_path, "SBOM of the image")]
    b = board["metadata"]["component"]
    brd = {k: b[k] for k in ("type", "bom-ref", "manufacturer", "name", "version", "description")}
    brd["externalReferences"] = [_link(board, board_path, "board BOM")]
    comps, uses = [img, brd], []
    for c in board["components"]:
        u, why = used(c, features)
        x = {k: c[k] for k in ("type", "bom-ref", "manufacturer", "name", "version", "description", "cpe") if k in c}
        x["externalReferences"] = [{"type": "bom", "url": urn + c["bom-ref"], "comment": "this part in the board BOM"}]
        x["properties"] = _props(used_by_image=u, because=why)
        comps.append(x)
        uses += [c["bom-ref"]] if u == "yes" else []
    deps = {root: [img["bom-ref"], brd["bom-ref"]], img["bom-ref"]: uses}
    deps.update({x["ref"]: x["dependsOn"] for x in board["dependencies"]})
    main = {"type": "device", "bom-ref": root, "supplier": image["supplier"], "name": "%s on %s" % (image["name"], b["name"]), "version": "%s on %s" % (image["version"], b["version"]),
            "description": "Integration BOM: a board of this variant with this image on it",
            "properties": _props(magic=MAGIC, project="TGXS", organisation="SECON-TC", board=d["id"], variant=v["variant"],
                                 parts_used=len(uses), parts_left_alone=sum(p["value"] == "no" for c in comps for p in c.get("properties", []) if p["name"] == "tgxs:used_by_image"))}
    return _bom("build", main, comps, deps, brd["bom-ref"])


def integrate(sbom_path, dev_id, app, root=ROOT):
    r = tgxs.match(tgxs.load_app(app, root), tgxs.resolve(dev_id, tgxs.raw_all(root), root))
    out = []
    for v, d, b in all_boards(root):
        if v["board"] != dev_id:
            continue
        path = os.path.join(root, "boms", name_of(v))
        if not os.path.isfile(path) or json.load(open(path, encoding="utf-8")) != b:
            if os.path.dirname(os.path.dirname(os.path.dirname(v["_file"]))) == root:
                raise SystemExit("boardbom: boms/%s is not up to date - python tools/boardbom.py boards" % name_of(v))
            path = os.path.join(os.path.dirname(os.path.abspath(sbom_path)), name_of(v))      # a variant of the user's own: its BOM lies beside the image
            write(path, b)
        x = sbom_path[:-len(".cdx.json")] + ".%s.integration.cdx.json" % v["variant"]
        write(x, integration(sbom_path, v, d, b, path, r["features"]))
        out.append(x)
    return out


# ---- to read -------------------------------------------------------------------------------------------------
def page(bs):
    p = lambda c: {x["name"][5:]: x["value"] for x in c["properties"]}                       # noqa: E731
    L = ["# What the boards are made of", "", "<!-- Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC U=<login at runtime> -->" % (VERSION, MAGIC),
         "", "Written by `python tools/boardbom.py boards` from the released variants (`governance/variants/`), the board files and",
         "`boards/esp32/parts.yaml`. For programs: `boms/*.cdx.json`, CycloneDX 1.6.", "",
         "*There* and *what it is* are known in different ways: **measured** - a real board answered; **vendor** - the schematic says so;",
         "**derived** - looked up from what was measured. Resistors, plugs and the glass of the panel are not listed."]
    for v, d, b in bs:
        L += ["", "## `%s` %s, variant \"%s\"" % (d["id"], d["name"], v["variant"]), "", "Seen: %s. File: `boms/%s`." % (v["seen"], name_of(v)), "",
              "| part | what | maker | there | what it is | seen |", "|---|---|---|---|---|---|"]
        for c in b["components"]:
            q = p(c)
            L.append("| %s%s%s | %s | %s | %s | %s | %s |" % (q["count"] + " x " if "count" in q else "", c["name"], " " + c["version"] if "version" in c else "", c["description"],
                                                             c.get("manufacturer", {}).get("name", "not stated"), q["presence"], q["identity"], q["evidence"]))
    return "\n".join(L + ["", tgxs.WITHOUT_GUARANTEE, "", "Part names and makers are trademarks of their owners; not affiliated.", "", "(C) 2026 Thomas Walloschke, secon trust consult", ""])


def boards(root=ROOT):
    bs = all_boards(root)
    os.makedirs(os.path.join(root, "boms"), exist_ok=True)
    for v, d, b in bs:
        write(os.path.join(root, "boms", name_of(v)), b)
    with open(os.path.join(root, "docs", "BOMS.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page(bs))
    return bs


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("boards", "integrate"))
    ap.add_argument("sbom", nargs="?")
    ap.add_argument("--board")
    ap.add_argument("--app")
    a = ap.parse_args(argv[1:])
    if a.what == "boards":
        for v, d, b in boards():
            print("board BOM: boms/%s, %d parts" % (name_of(v), len(b["components"])))
        return 0
    if not (a.sbom and a.sbom.endswith(".cdx.json") and a.board and a.app):
        ap.error("integrate needs <image>.cdx.json, --board and --app")
    for x in integrate(a.sbom, a.board, a.app):
        print("%s: Integration BOM %s" % (a.board, os.path.basename(x)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
