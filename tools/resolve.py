#!/usr/bin/env python3
# Target-XS - the resolver: an app's basic design, mapped to a board and judged by ergonomic minimums
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The resolver sits between the layers and is platform-neutral:

    the app        its basic design on an abstract screen (apps/<app>/requires.yaml, design:): proportions,
                   the least resolution, which rows exist, which area is the one to negotiate (flex)
    the board      its properties (catalog/properties.yaml), filled from the board file: pixels, size, touch
    governance     the minimums a person needs and the decisions about them (governance/, an example that
                   anyone may replace: --governance <folder> or TGXS_GOVERNANCE): the internal standard
                   (text by visual angle, touch targets by millimetres) and the approved deviations

In this order: features (the static decision of tgxs.match) -> orientation and aspect -> scale -> fixed and
conditional rows -> what is left for the flexible area -> below its share: the row with the lowest rank
yields (or the board is skipped) -> ergonomic verdict per element: ok, warn (below the recommendation),
fail (below the minimum), each with a proposal where one can be made -> an approved deviation that covers
the element: approved (it lapses when the element is worse than its frozen value). With ergonomics mode
"report" the layout is built as designed and the verdict is reported; "enforce" would build the proposal.

    A design of kind "regions" (apps with ui: lvgl) has areas in percent of the screen; each text gets the largest
    font of ui/fonts that its longest text fits in, and everything else a base font that is easy to read. A region may be
    a field of keys (each key is judged) or running text (the resolver gives its zoom steps); an app may bring fonts of
    its own (fonts:) and approved deviations of its own (the folder approved-deviations beside its manifest).

    python tools/resolve.py <app|manifest.yaml> [--governance <folder>] [board ...]          the report as text
    python tools/resolve.py <app|manifest.yaml> --md [--governance <folder>] [board ...]     as Markdown
    python tools/resolve.py <app|manifest.yaml> --json [--governance <folder>] [board ...]
    python tools/resolve.py <app|manifest.yaml> --summary <board>       one line of JSON for the release list
"""
import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tgxs  # noqa: E402

ARCMIN_PER_RAD = 180.0 / math.pi * 60.0


def _yaml(path):
    import yaml
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _front(path):
    """the YAML header of a Markdown file (between the first two lines of ---)"""
    import yaml
    with open(path, encoding="utf-8") as fh:
        t = fh.read()
    if not t.startswith("---\n"):
        raise SystemExit("resolve: %s has no YAML header" % path)
    end = t.index("\n---\n", 4)
    return yaml.safe_load(t[4:end])


EXC_KEYS = ("id", "app", "boards", "element", "decision", "accepted", "reason", "by", "date")


def governance_dir(root=tgxs.ROOT, folder=None):
    return os.path.abspath(folder or os.environ.get("TGXS_GOVERNANCE") or os.path.join(root, "governance"))


def governance(root=tgxs.ROOT, folder=None, domain="ergonomics"):
    """the governance folder: policy, internal standard, deviations from standards, approved deviations"""
    g = governance_dir(root, folder)
    std = os.path.join(g, "standards", domain, "internal-%s-standard.md" % domain)
    pol = os.path.join(g, "policies", "%s-governance.md" % domain)
    for f in (std, pol):
        if not os.path.isfile(f):
            raise SystemExit("resolve: the governance folder %s has no %s" % (g, os.path.relpath(f, g)))
    out = {"dir": g, "policy": _front(pol), "standard": _front(std), "deviations": [], "exceptions": []}
    dv = os.path.join(g, "standards", domain, "deviations")
    for f in sorted(os.listdir(dv)) if os.path.isdir(dv) else []:
        if f.endswith(".md"):
            out["deviations"].append(_front(os.path.join(dv, f)))
    out["exceptions"] = _deviations(os.path.join(g, "exceptions", "approved-deviations"), g)
    return out


def _deviations(ex, g):
    out = []
    for f in sorted(os.listdir(ex)) if os.path.isdir(ex) else []:
        if not f.endswith(".md"):
            continue
        e = _front(os.path.join(ex, f))
        miss = [k for k in EXC_KEYS if k not in e]
        if miss:
            raise SystemExit("resolve: %s lacks %s" % (os.path.join(ex, f), ", ".join(miss)))
        e["_file"] = os.path.relpath(os.path.join(ex, f), g)
        out.append(e)
    return out


def app_deviations(m):
    """the approved deviations an app carries itself: they hold for this app only"""
    d = os.path.join(os.path.dirname(m["_path"]), "approved-deviations") if "_path" in m else ""
    es = _deviations(d, d) if d else []
    for e in es:
        if e["app"] != m["app"]:
            raise SystemExit("resolve: %s is for app %s - an app approves deviations for itself only" % (os.path.join(d, e["_file"]), e["app"]))
    return es


def ergonomics(root=tgxs.ROOT, folder=None):
    """the internal standard's values (kept as the name the resolver used before)"""
    return governance(root, folder)["standard"]


def board_properties(d):
    """the property catalog filled from one board file (catalog/properties.yaml names)"""
    disp, t, chip = d["display"], d["touch"], d["chip"]
    w, h = disp["width"], disp["height"]
    diag = disp["size"]["diag_in"]
    ppi = math.hypot(w, h) / diag
    sense = t.get("sense", {})
    return {
        "display.w_px": w, "display.h_px": h,
        "display.short_px": min(w, h), "display.long_px": max(w, h),
        "display.aspect": min(w, h) / max(w, h),
        "display.diag_in": diag, "display.diag_grade": disp["size"]["grade"],
        "display.ppi": ppi, "display.pitch_mm": 25.4 / ppi,
        "touch.kind": sense.get("kind", "none"), "touch.points": sense.get("points", 0),
        "touch.calibrate": bool(t.get("calibrate", False)),
        "memory.flash_kb": chip["flash_mb"] * 1024, "memory.psram_kb": chip["psram_mb"] * 1024,
    }


def _board_flag(d, path):
    v = d
    for k in path.split("."):
        if not isinstance(v, dict) or k not in v:
            return False
        v = v[k]
    return bool(v)


def arcmin(mm, view_mm):
    return 2.0 * math.atan(mm / 2.0 / view_mm) * ARCMIN_PER_RAD


def _layout(g, W, H, S, built, dropped):
    """rows and areas at scale S, with the rows in `dropped` left out"""
    cw, ch = g["font"]["cell_px"]
    LH = ch * S + g["line_gap_px"]
    top_rows = sum(r["rows"] for r in g["top"])
    bottom, row = [], 0
    for r in g["bottom"]:
        if r.get("when") and r["when"] not in built:
            continue
        if r["name"] in dropped:
            continue
        n = r["rows"]
        if n == "auto":
            n = 1 if len(r["text"]) * cw * S <= W else 2
        bottom.append({"name": r["name"], "row": row, "rows": n})
        row += n
    y0 = top_rows * LH + g["margin_px"]
    y1 = H - row * LH - g["margin_px"]
    return {"scale": S, "line_h": LH, "top_rows": top_rows, "bottom": bottom, "bottom_rows": row,
            "flex_y0": y0, "flex_y1": y1, "flex_h": y1 - y0, "flex_share": (y1 - y0) / H}


def _judge(value, minimum, recommended):
    if value < minimum:
        return "fail"
    if recommended is not None and value < recommended:
        return "warn"
    return "ok"


ORDER = {"ok": 0, "approved": 0, "warn": 1, "fail": 2}


def resolve(m, d, built, root=tgxs.ROOT, gov=None):
    """the design of manifest m on board d; with design_rows the page drawn directly is resolved as well and judged together
    with it: the result's "rows" """
    r = _resolve(m, d, built, root, gov)
    if not r or not m.get("design_rows"):
        return r
    q = _resolve(dict(m, design=m["design_rows"]), d, built, root, gov)
    r["reasons"] += q["reasons"]
    r["fits"] = r["fits"] and q["fits"]
    if r["fits"]:
        r["rows"] = q
        r["verdict"] = max(r["verdict"], q["verdict"], key=lambda x: ORDER[x])
        r["approved"] = sorted(set(r["approved"]) | set(q["approved"]))
        r["open"] = r["open"] + q["open"]
    return r


def _resolve(m, d, built, root=tgxs.ROOT, gov=None):
    """the design of manifest m on board d, with the capabilities `built` (from tgxs.match)"""
    g = m.get("design")
    if not g:
        return None
    gov = gov or governance(root)
    ergo = gov["standard"]
    p = board_properties(d)
    W, H = p["display.w_px"], p["display.h_px"]       # orientation natural: the panel's own
    out = {"board": d["id"], "app": m["app"], "properties": p, "w": W, "h": H, "fits": True, "reasons": [],
           "dropped": [], "elements": [], "proposal": []}
    a = p["display.aspect"]
    if "aspect" in g and not (g["aspect"]["min"] <= a <= g["aspect"]["max"]):
        out["fits"] = False
        out["reasons"].append("aspect %.2f outside %.2f..%.2f" % (a, g["aspect"]["min"], g["aspect"]["max"]))
        return out
    if g.get("kind") == "regions":
        why = _resolve_regions(m, d, built, gov, out, ergo["profiles"][g["ergonomics"]["profile"]], fonts(tgxs.ROOT))
        if why:
            out["fits"] = False
            out["reasons"].append(why)
            return out
        return _finish(out, m, d, g, gov, ergo["profiles"][g["ergonomics"]["profile"]])
    S = min(p["display.short_px"] // g["grid"]["short"], p["display.long_px"] // g["grid"]["long"])
    if S < g["scale"]["min"]:
        out["fits"] = False
        out["reasons"].append("%d x %d px is below the grid of %d x %d" % (
            p["display.short_px"], p["display.long_px"], g["grid"]["short"], g["grid"]["long"]))
        return out
    dropped = []
    lay = _layout(g, W, H, S, built, dropped)
    ranked = sorted((r for r in g["bottom"] if "rank" in r and (not r.get("when") or r["when"] in built)),
                    key=lambda r: r["rank"])
    while lay["flex_share"] < g["flex"]["min_share"]:
        if g["on_short"] == "skip" or not ranked:
            out["fits"] = False
            out["reasons"].append("%s gets %.0f %% of the height, needs %.0f %%" % (
                g["flex"]["name"], 100 * lay["flex_share"], 100 * g["flex"]["min_share"]))
            break
        r = ranked.pop(0)
        dropped.append(r["name"])
        out["dropped"].append({"row": r["name"], "reason": "%s below %.0f %%" % (g["flex"]["name"], 100 * g["flex"]["min_share"])})
        lay = _layout(g, W, H, S, built, dropped)
    if not g["flex"]["greedy"] and "max_share" in g["flex"] and lay["flex_share"] > g["flex"]["max_share"]:
        lay["flex_y1"] = lay["flex_y0"] + int(g["flex"]["max_share"] * H)
        lay["flex_h"] = lay["flex_y1"] - lay["flex_y0"]
        lay["flex_share"] = lay["flex_h"] / H
    out["_design_rows"] = [b["name"] for b in g["bottom"]]
    out["_copyright"] = next((b for b in g["bottom"] if b["name"] == "copyright" and "text" in b), None)
    out["layout"] = lay
    out["layout"]["copyright_lines"] = next((b["rows"] for b in lay["bottom"] if b["name"] == "copyright"), 0)

    # ergonomic verdict
    prof = ergo["profiles"][g["ergonomics"]["profile"]]
    view = prof["view_mm"]["value"]
    pitch = p["display.pitch_mm"]
    cap_px = g["font"]["cap_px"] * S
    cap_mm = cap_px * pitch
    am = arcmin(cap_mm, view)
    v = _judge(am, prof["text_min_arcmin"]["value"], prof["text_rec_arcmin"]["value"])
    out["elements"].append({"id": "text", "element": "text (%s, capitals)" % g["font"]["name"], "px": cap_px, "mm": cap_mm,
                            "arcmin": am, "min": prof["text_min_arcmin"]["value"],
                            "rec": prof["text_rec_arcmin"]["value"], "verdict": v})
    if v != "ok":
        goal = prof["text_min_arcmin"]["value"] if v == "fail" else prof["text_rec_arcmin"]["value"]
        need_mm = 2.0 * view * math.tan(goal / ARCMIN_PER_RAD / 2.0)
        s2 = math.ceil(need_mm / (g["font"]["cap_px"] * pitch))
        lay2 = _layout(g, W, H, s2, built, [])
        _propose(out, "text", "scale-%d" % s2, "text: scale %d instead of %d reaches %.1f' (the %s; above the %d the grid allows; %s would get %.0f %%)" % (
            s2, S, arcmin(g["font"]["cap_px"] * s2 * pitch, view), "minimum" if v == "fail" else "recommendation",
            S, g["flex"]["name"], 100 * lay2["flex_share"]))
    # does each line fit the width? (a cut-off line is not an ergonomic failure, but it is a fault of the layout)
    cols = W // (g["font"]["cell_px"][0] * S)
    shown = {b["name"] for b in lay["bottom"]}
    for r in g["top"] + g["bottom"]:
        if r["name"] not in shown and r in g["bottom"]:
            continue
        need, what = None, r["name"]
        if r.get("from_board"):
            need, what = len(str(d.get(r["from_board"], ""))) + 2, "%s (board %s)" % (r["name"], r["from_board"])
        elif "chars" in r:
            need = r["chars"]
        elif "wrap" in r:
            n = next(b["rows"] for b in lay["bottom"] if b["name"] == r["name"])
            need = len(r["text"]) if n == 1 else max(len(x) for x in r["wrap"])
        if need is None:
            continue
        out["elements"].append({"id": "line-%s" % r["name"], "element": "line %s" % what, "chars": need, "cols": cols,
                                "verdict": "ok" if need <= cols else "warn"})
        if need > cols:
            _propose(out, "line-%s" % r["name"], "shorten-%d" % cols,
                     "line %s: %d characters, %d fit - %d cut off" % (r["name"], need, cols, need - cols))
    factor = prof["resistive_factor"]["value"] if p["touch.kind"] == "resistive" else 1.0
    for t in g.get("touch_targets", []):
        if t.get("when_board") and not _board_flag(d, t["when_board"]):
            continue
        if t.get("region") == g["flex"]["name"]:
            px = min(W, lay["flex_h"])
        elif "size_px" in t:
            px = t["size_px"]
        else:
            continue
        need = prof["touch_mm"][t["place"]]["value"] * factor
        mm = px * pitch
        v = "ok" if mm >= need else "fail"
        out["elements"].append({"id": "touch-%s" % t["name"], "element": "touch target %s (%s)" % (t["name"], t["place"]),
                                "px": px, "mm": mm, "min_mm": need, "verdict": v})
        if v == "fail":
            _propose(out, "touch-%s" % t["name"], "%dpx" % math.ceil(need / pitch), "touch target %s: %d px instead of %d reach %.0f mm" % (
                t["name"], math.ceil(need / pitch), px, need))
    out = _finish(out, m, d, g, gov, prof)
    if "provisional" in g["flex"].get("note", ""):
        out["provisional"].append("design.flex.min_share")
    return out


def _finish(out, m, d, g, gov, prof):
    """the approved deviations and the verdict, for either kind of design"""
    _apply_exceptions(out, m["app"], d["id"], gov["exceptions"] + app_deviations(m))
    open_ = [e for e in out["elements"] if e["verdict"] in ("warn", "fail")]
    out["verdict"] = max((e["verdict"] for e in open_), key=lambda x: ORDER[x], default="ok")
    out["approved"] = sorted({e["approved_by"] for e in out["elements"] if e["verdict"] == "approved"})
    out["open"] = [e["id"] for e in open_]
    out["governance"] = {"dir": gov["dir"], "policy": gov["policy"].get("id"), "standard": gov["standard"].get("id"),
                         "status": gov["standard"].get("status"), "owner": gov["standard"].get("owner")}
    out["mode"] = g["ergonomics"]["mode"]
    out["provisional"] = sorted(k for k, x in prof.items() if isinstance(x, dict) and x.get("status") == "provisional")
    return out


# ---- design kind regions: areas in percent, each text in the largest font that fits ------------------------------
def fonts(root=tgxs.ROOT):
    """ui/fonts/metrics.json: the text fonts, then the number fonts, each from small to large"""
    with open(os.path.join(root, "ui", "fonts", "metrics.json"), encoding="utf-8") as fh:
        return json.load(fh)["fonts"]


def text_width(f, s):
    """pixels a line takes in a font; None when the font lacks a character"""
    try:
        return sum((f["adv16"][c] + 8) >> 4 for c in s)         # LVGL rounds every character by itself
    except KeyError:
        return None


def _micro(fs, text, w, h, pitch, rule):
    """the micro type of the copyright line, on one line: the smallest font whose capitals reach the size on the glass, or miss
    it by no more than the tolerance (fonts come in steps)"""
    mm = rule["value"] - rule.get("tolerance", 0)
    fit = [f for f in fs if "H" in f["adv16"] and text_width(f, text) is not None and text_width(f, text) <= w and f["line_h"] <= h]
    return next((f for f in fit if f["cap_px"] * pitch >= mm), fit[-1] if fit else None)


SCROLL_MM = 1.5                                     # kept free beside running text, for the scroll bar


def _keys(o, k, short):
    """a field of keys: the gap in pixels and the size of the smallest key (tgxs_key() in tgxs_lvgl.h cuts the same way)"""
    gap = max(1, round(k.get("gap", 1) * short / 100)) if k.get("gap", 1) else 0

    def least(size, n):
        return min((i + 1) * (size + gap) // n - i * (size + gap) // n - gap for i in range(n))
    return {"cols": k["cols"], "rows": k["rows"], "gap": gap, "w": least(o["w"], k["cols"]), "h": least(o["h"], k["rows"])}


def _flow(fs, o, chars, prof, pitch):
    """the zoom steps of running text: every font from the ergonomic minimum up, while a line still holds `chars` characters"""
    view, pad = prof["view_mm"]["value"], round(SCROLL_MM / pitch)
    abc = "abcdefghijklmnopqrstuvwxyz "
    am = lambda f: arcmin(f["cap_px"] * pitch, view)                                       # noqa: E731
    cols = lambda f: int((o["w"] - pad) * len(abc) / text_width(f, abc))                   # noqa: E731
    text = [f for f in fs if "H" in f["adv16"]]
    legible = [f for f in text if am(f) >= prof["text_min_arcmin"]["value"]] or text[-1:]
    steps = [f for f in legible if cols(f) >= chars]
    short = not steps
    steps = steps or legible[:1]
    start = next((i for i, f in enumerate(steps) if am(f) >= prof["text_rec_arcmin"]["value"]), len(steps) - 1)
    return {"steps": steps, "start": start, "pad": pad, "cols": cols(steps[start]), "cols_largest": cols(steps[-1]), "chars": chars, "short": short}


def _region_problem(r, others):
    much, e = 100 + 1e-6, 1e-6                        # 32.2 + 6.6 is a hair more than 38.8 for a computer
    if r["x"] + r["w"] > much or r["y"] + r["h"] > much:
        n, a, b = ("x + w", r["x"], r["w"]) if r["x"] + r["w"] > much else ("y + h", r["y"], r["h"])
        return "region %s reaches beyond the screen: %s = %g + %g = %g, at most 100" % (r["name"], n, a, b, round(a + b, 4))
    for o in others:
        if o.get("page", "main") == r.get("page", "main") and r["x"] + e < o["x"] + o["w"] and o["x"] + e < r["x"] + r["w"] \
                and r["y"] + e < o["y"] + o["h"] and o["y"] + e < r["y"] + r["h"]:
            o, r = (o, r) if o["y"] <= r["y"] else (r, o)
            return "regions %s and %s overlap: %s ends at y %g, %s begins at %g" % (o["name"], r["name"], o["name"], round(o["y"] + o["h"], 4), r["name"], r["y"])
    return None


def _resolve_regions(m, d, built, gov, out, prof, fs):
    g, W, H, pitch = m["design"], out["w"], out["h"], out["properties"]["display.pitch_mm"]
    p = out["properties"]
    if p["display.short_px"] < g["min_px"]["short"] or p["display.long_px"] < g["min_px"]["long"]:
        side, n = ("shorter", "short") if p["display.short_px"] < g["min_px"]["short"] else ("longer", "long")
        return "the screen is too small: its %s side has %d px, the design asks for %d (min_px, %s)" % (side, p["display.%s_px" % n], g["min_px"][n], n)
    side = "landscape" if W > H else "portrait"
    if side not in g:
        return "the design has no %s layout, and this board stands that way" % side
    names, own = {}, tgxs.own_fonts(m)
    g = copy.deepcopy(g)                                    # {board.name} and the like: filled in for this board
    for r in g[side]:
        if "show" in r:
            r["show"] = tgxs.fill(r["show"], m, d, longest=False)
        if "text" in r:
            r["text"]["longest"] = tgxs.fill(r["text"]["longest"], m, d)
    for s in ("portrait", "landscape"):
        seen = []
        for r in g.get(s, []):
            if r["name"] in [x["name"] for x in seen]:
                raise SystemExit("resolve: %s: region %s is there twice" % (s, r["name"]))
            bad = _region_problem(r, seen)
            if bad:
                raise SystemExit("resolve: %s layout: %s" % (s, bad))
            seen.append(r)
            names[r["name"]] = 1
    view, regions = prof["view_mm"]["value"], []
    for r in g[side]:
        if r.get("when") and r["when"] not in built:
            continue
        x0, y0 = round(r["x"] * W / 100), round(r["y"] * H / 100)
        o = {"name": r["name"], "page": r.get("page", "main"), "x": x0, "y": y0, "w": round((r["x"] + r["w"]) * W / 100) - x0,
             "h": round((r["y"] + r["h"]) * H / 100) - y0, "font": None, "keys": None, "flow": None,
             "show": r.get("show"), "align": r.get("align", "left"), "color": r.get("color"), "away": r.get("away")}
        if o["away"] and o["name"] != "copyright":
            raise SystemExit("resolve: %s: region %s has away; only the line copyright can slide away" % (side, o["name"]))
        if o["away"]:
            _away_macros({"regions": [o]}, {"h": H})        # says now when the logo is too high
        if r.get("keys"):
            o["keys"] = _keys(o, r["keys"], min(W, H))
            if min(o["keys"]["w"], o["keys"]["h"]) < 1:
                return "the keys of region %s do not fit into %d x %d px" % (r["name"], o["w"], o["h"])
        if r.get("flow"):
            o["flow"] = _flow(fs, o, r["flow"]["chars"], prof, pitch)
        t = r.get("text")
        if r["name"] == "copyright":
            # the one line that is set in micro type, everywhere and without being asked (standard: micro_mm)
            o["font"] = _micro(fs, m["copyright"], o["w"], o["h"], pitch, prof["micro_mm"])
            if not o["font"]:
                return "the copyright line does not fit region copyright (%d x %d px) in one line of the smallest font" % (o["w"], o["h"])
        elif t:
            use, room = fs, (o["w"], o["h"])
            if t.get("font"):
                use = [f for f in own if f["family"] == t["font"]]
                if not use:
                    raise SystemExit("resolve: region %s: the app has no font family %s (fonts:)" % (r["name"], t["font"]))
            if o["keys"]:
                edge = round(0.6 / pitch)           # a label keeps clear of its key's edge
                room = (o["keys"]["w"] - 2 * edge, o["keys"]["h"] - 2 * edge)
            hard = t["longest"].split("\n")         # line breaks of its own: every line has to fit
            lines = max(t.get("lines", 1), len(hard))
            chars = {c for c in t["longest"] if c != "\n"}
            if any(all(c not in f["adv16"] for f in use) for c in chars):
                raise SystemExit("resolve: region %s: no font has %s" % (r["name"], " ".join(sorted(c for c in chars if all(c not in f["adv16"] for f in use)))))
            # text that breaks at blanks: a fifth of the room is kept for that
            def fits(f):
                w = [text_width(f, x) for x in hard]
                return None not in w and max(w) <= (room[0] if lines == len(hard) else room[0] * lines * 0.8)
            fit = [f for f in use if fits(f)
                   and f["line_h"] * lines <= room[1] and f["size"] <= t.get("max_px", 10 ** 6)]
            if not fit:
                return "the text \"%s\" does not fit %s %s (%d x %d px) in the smallest font" % (t["longest"], "a key of" if o["keys"] else "region", r["name"], room[0], room[1])
            o["font"], o["group"] = fit[-1], t.get("group")
        o["touch"] = r.get("touch")
        regions.append(o)
    for grp in {o["group"] for o in regions if o.get("group")}:
        if len({o["font"].get("family") for o in regions if o.get("group") == grp}) > 1:
            raise SystemExit("resolve: group %s has fonts of different families" % grp)
        small = min((o["font"] for o in regions if o.get("group") == grp), key=lambda f: f["size"])
        for o in regions:
            if o.get("group") == grp:
                o["font"] = small
    back = g.get("background")
    if back:                                            # the texts in front of it: the picture is shaded where they are too weak
        texts = []
        for o in regions if back.get("shade", True) else []:
            if o["font"] and o["page"] == regions[0]["page"]:
                said = m["copyright"] if o["name"] == "copyright" else next(r for r in g[side] if r["name"] == o["name"])["text"]["longest"]
                lines = said.split("\n")
                tw = min(o["w"], max(text_width(o["font"], x) for x in lines))
                th = min(o["h"], o["font"]["line_h"] * max(len(lines), 1))
                left = {"left": 0, "center": (o["w"] - tw) // 2, "right": o["w"] - tw}[o["align"]] if o["show"] or o["name"] == "copyright" else 0
                c = o["color"] or "#FAFAFA"
                texts.append([o["x"] + left, o["y"] + (o["h"] - th) // 2, tw, th, [int(c[i:i + 2], 16) for i in (1, 3, 5)]])
                if not o["show"] and o["name"] != "copyright":          # the code writes there, and how it aligns is not known
                    texts[-1][0], texts[-1][2] = o["x"], o["w"]
        out["_back"] = {"file": back["file"], "focus": back.get("focus", [50, 50]), "texts": texts}
    # the font of everything without a region of its own (LVGL's widgets, lists): the smallest that is easy to read
    text = [f for f in fs if "H" in f["adv16"]]
    base = next((f for f in text if arcmin(f["cap_px"] * pitch, view) >= prof["text_rec_arcmin"]["value"]), text[-1])
    out["layout"] = {"kind": "regions", "side": side, "regions": regions, "base": base, "names": list(names)}
    if back:
        out["layout"]["back"] = out.pop("_back")

    def judge(eid, what, f):
        mm = f["cap_px"] * pitch
        am = arcmin(mm, view)
        v = _judge(am, prof["text_min_arcmin"]["value"], prof["text_rec_arcmin"]["value"])
        out["elements"].append({"id": eid, "element": what, "px": f["cap_px"], "mm": mm, "arcmin": am, "font": f["name"],
                                "min": prof["text_min_arcmin"]["value"], "rec": prof["text_rec_arcmin"]["value"], "verdict": v})
        return v
    judge("text-base", "text base (%s)" % base["name"], base)
    factor = prof["resistive_factor"]["value"] if p["touch.kind"] == "resistive" else 1.0
    for o in regions:
        if o["font"]:
            f, v = o["font"], judge("text-" + o["name"], "text %s (%s)" % (o["name"], o["font"]["name"]), o["font"])
            if v != "ok":
                goal = prof["text_min_arcmin" if v == "fail" else "text_rec_arcmin"]["value"]
                need = 2.0 * view * math.tan(goal / ARCMIN_PER_RAD / 2.0) / pitch
                k = need / f["cap_px"]
                _propose(out, "text-" + o["name"], "x%.1f" % k, "region %s: %.1f times the size (or a shorter longest text) reaches %d'" % (o["name"], k, goal))
        if o["flow"]:
            w = o["flow"]
            judge("text-" + o["name"], "text %s, at the start (%s)" % (o["name"], w["steps"][w["start"]]["name"]), w["steps"][w["start"]])
            out["elements"].append({"id": "flow-" + o["name"], "element": "a line of %s, largest of %d steps" % (o["name"], len(w["steps"])),
                                    "chars": w["chars"], "cols": w["cols_largest"], "verdict": "warn" if w["short"] else "ok"})
            if w["short"]:
                _propose(out, "flow-" + o["name"], "chars-%d" % w["cols_largest"], "region %s: a line holds %d characters in the smallest legible font, %d are asked for" % (
                    o["name"], w["cols_largest"], w["chars"]))
        if o["touch"]:
            need = prof["touch_mm"][o["touch"]]["value"] * factor
            k = o["keys"]
            px = min(k["w"], k["h"]) if k else min(o["w"], o["h"])
            v = "ok" if px * pitch >= need else "fail"
            out["elements"].append({"id": "touch-" + o["name"], "element": ("each of %d keys %s (%s)" % (k["cols"] * k["rows"], o["name"], o["touch"])) if k else
                                    "touch target %s (%s)" % (o["name"], o["touch"]), "px": px, "mm": px * pitch, "min_mm": need, "verdict": v})
            if v == "fail":
                _propose(out, "touch-" + o["name"], "%dpx" % math.ceil(need / pitch), "touch target %s: %d px instead of %d reach %.0f mm" % (
                    o["name"], math.ceil(need / pitch), px, need))
    return None


def region_macros(r):
    lay = r["layout"]
    L = ["#define %-28s %d" % ("APP_LANDSCAPE", lay["side"] == "landscape"),
         "#define %-28s (&%s)" % ("APP_F_BASE", lay["base"]["name"]),
         "// each region of the design: 1 where the board shows it, its place and size in pixels, its font (tgxs_lvgl.h)"]
    have = {o["name"]: o for o in lay["regions"]}
    for n in lay["names"]:
        o, N = have.get(n), n.upper()
        L.append("#define %-28s %d" % ("APP_HAS_" + N, bool(o)))
        if not o:                                    # not on this board: empty, so that the app needs no question
            L += empty(N)
        else:
            L.append("#define %-28s ((tgxs_rect_t){%d, %d, %d, %d})" % ("APP_R_" + N, o["x"], o["y"], o["w"], o["h"]))
            L.append("#define %-28s %s" % ("APP_F_" + N, "(&%s)" % o["font"]["name"] if o["font"] else "APP_F_BASE"))
            if o["keys"]:
                k = o["keys"]
                L.append("#define %-28s ((tgxs_keys_t){{%d, %d, %d, %d}, %d, %d, %d})" % ("APP_K_" + N, o["x"], o["y"], o["w"], o["h"], k["cols"], k["rows"], k["gap"]))
            if o["flow"]:
                f = o["flow"]
                L.append("#define %-28s ((tgxs_flow_t){{%d, %d, %d, %d}, {%s}, %d, %d, %d})" % (
                    "APP_Z_" + N, o["x"], o["y"], o["w"], o["h"], ", ".join("&" + x["name"] for x in f["steps"]), len(f["steps"]), f["start"], f["pad"]))
    return L + _show_macros(lay) + _away_macros(lay, r)


def empty(N):
    """the macros of a region that is not there: 0 wide, which tgxs_place() hides"""
    return ["#define %-28s ((tgxs_rect_t){0, 0, 0, 0})" % ("APP_R_" + N), "#define %-28s APP_F_BASE" % ("APP_F_" + N),
            "#define %-28s ((tgxs_keys_t){{0, 0, 0, 0}, 1, 1, 0})" % ("APP_K_" + N), "#define %-28s ((tgxs_flow_t){{0, 0, 0, 0}, {APP_F_BASE}, 1, 0, 0})" % ("APP_Z_" + N)]


def _show_macros(lay):
    """the texts of requires.yaml (show:), and the places by which boards/esp32/lvgl_port/shows.c knows the screen of a page"""
    shows = [o for o in lay["regions"] if o.get("show")]
    L = ["#define %-28s %d" % ("APP_SHOWS", len(shows))]
    L += ["#define %-28s %d" % ("APP_LIVE", any(c < "\x09" for o in shows for c in o["show"]))]
    if shows:
        pages = sorted({o["page"] for o in lay["regions"]})
        at = lambda o: "%d, {%d, %d, %d, %d}" % (pages.index(o["page"]), o["x"], o["y"], o["w"], o["h"])                      # noqa: E731
        L += ["#define %-28s %d" % ("APP_PAGES", len(pages)), "#define %-28s %d" % ("APP_PAGE_MAIN", pages.index("main") if "main" in pages else 0),
              "#define %-28s {%s}" % ("APP_PLACE_LIST", ", ".join("{%s}" % at(o) for o in lay["regions"])),
              "#define %-28s {%s}" % ("APP_SHOW_LIST", ", ".join("{%s, &%s, LV_TEXT_ALIGN_%s, %s, %s}" % (
                  at(o), o["font"]["name"], o["align"].upper(), "0x" + o["color"][1:] if o["color"] else "-1", tgxs._c_str(o["show"])) for o in shows))]
    return L


def _away_macros(lay, r):
    """the copyright line that slides away (away:), for boards/esp32/lvgl_port/away.c"""
    line = next((o for o in lay["regions"] if o["name"] == "copyright"), {})
    a, L = line.get("away"), ["#define %-28s LV_TEXT_ALIGN_%s" % ("APP_A_COPYRIGHT", line.get("align", "left").upper())]
    if not a:
        return L + ["#define %-28s 0" % n for n in ("APP_AWAY", "APP_AWAY_STRIP_H", "APP_AWAY_STRIP_COLOR")]
    back, strip = a.get("back", []), a.get("strip")
    every = next((int(x * 1000) for x in back if not isinstance(x, str)), 0)
    bits = sum(b for n, b in (("touch", 1), ("anywhere", 2), ("imu", 4), ("page", 8)) if n in back)
    high = max(1, round(strip.get("h", 1) * r["h"] / 100)) if strip is not None else 0
    g = a.get("logo")
    L += ["#define %-28s %d" % ("APP_AWAY_LOGO", 1 if g else 0)]
    if g:
        room = r["h"] - high - line["y"] - 1
        tall = max(4, round(g["h"] * r["h"] / 100)) if "h" in g else room
        if tall > room:
            raise SystemExit("resolve: the logo of away is %d px high, above the strip there are %d; leave h out, and it takes what is there" % (tall, room))
        lay["logo"] = {"file": g["file"], "h": tall}
        L += ["#define %-28s %d" % ("APP_AWAY_LOGO_AT", ("left", "center", "right").index(g.get("at", "left"))), "#define %-28s %d" % ("APP_AWAY_WANDER_MS", int(g.get("wander", 0) * 1000))]
    return L + ["#define %-28s 1" % "APP_AWAY", "#define %-28s %d" % ("APP_AWAY_AFTER_MS", int(a["after"] * 1000)), "#define %-28s %d" % ("APP_AWAY_EVERY_MS", every),
            "#define %-28s %d" % ("APP_AWAY_BACK", bits), "#define %-28s %d" % ("APP_AWAY_STRIP_H", high),
            "#define %-28s 0x%s" % ("APP_AWAY_STRIP_COLOR", (strip or {}).get("color", "#3A4450")[1:])]


def _propose(out, element, what, text):
    pid = "%s/%s/%s" % (out["board"], element, what)
    out["proposal"].append({"id": pid, "element": element, "text": text, "state": "open"})


def _apply_exceptions(out, app, board, exceptions):
    """approved deviations: an element they cover is approved while it is not worse than the frozen value"""
    out["lapsed"] = []
    for x in exceptions:
        if x["app"] not in (app, "all") or (x["boards"] != "all" and board not in x["boards"]):
            continue
        for e in out["elements"]:
            if e["id"] != x["element"]:
                continue
            floor = x["accepted"].get("mm")
            if floor is not None and e.get("mm", 0.0) + 1e-9 < floor:
                out["lapsed"].append({"deviation": x["id"], "element": e["id"],
                                      "why": "%.2f mm, below the frozen %.2f mm" % (e["mm"], floor)})
                continue
            if e["verdict"] in ("warn", "fail"):
                e["judged"] = e["verdict"]
                e["verdict"] = "approved"
                e["approved_by"] = x["id"]
                e["decided"] = "%s, %s" % (x["by"], x["date"])
            for p in out["proposal"]:
                if p["element"] == e["id"]:
                    p["state"] = "rejected" if p["id"] in x.get("rejected", []) else "covered"
                    p["by"] = x["id"]


def c_macros(r):
    """the resolved layout for devapp.h"""
    if not r:
        return ["#define %-28s 0" % "APP_LAYOUT"]
    lay = r["layout"]
    L = ["// resolved layout (tools/resolve.py): design %s on %s, verdict %s (%s)" % (r["app"], r["board"], r["verdict"], r["mode"]),
         "#define %-28s 1" % "APP_LAYOUT"]
    if lay.get("kind") == "regions":
        q = r.get("rows")
        return L + region_macros(r) + (["// the page drawn directly (design_rows)"] + _row_macros(q) if q else []) + _verdict_macros(r)
    return L + _row_macros(r) + _verdict_macros(r)


def _row_macros(r):
    lay = r["layout"]
    L = ["#define %-28s %d" % ("APP_SCALE", lay["scale"]),
         "#define %-28s %d" % ("APP_LINE_H", lay["line_h"]),
         "#define %-28s %d" % ("APP_FLEX_Y0", lay["flex_y0"]),
         "#define %-28s %d" % ("APP_FLEX_Y1", lay["flex_y1"]),
         "#define %-28s %d" % ("APP_COPYRIGHT_LINES", lay["copyright_lines"])]
    rows = {b["name"]: b["row"] for b in lay["bottom"]}
    names = set()
    for b in r.get("_design_rows", []):
        names.add(b)
    for n in sorted(names | set(rows)):
        L.append("#define %-28s %d" % ("APP_ROW_" + n.upper(), rows.get(n, -1)))
    cr = r.get("_copyright")
    if cr:
        L.append("#define %-28s %s" % ("APP_COPYRIGHT_1", tgxs._c_str(cr["wrap"][0])))
        L.append("#define %-28s %s" % ("APP_COPYRIGHT_2", tgxs._c_str(cr["wrap"][1])))
    return L


def _verdict_macros(r):
    return ["#define %-28s %s" % ("APP_ERGO_VERDICT", tgxs._c_str(r["verdict"])),
            "#define %-28s %d" % ("APP_ERGO_APPROVED", len(r["approved"])),
            "#define %-28s %d" % ("APP_ERGO_OPEN", len(r["open"])),
            "#define %-28s %s" % ("APP_ERGO_GOVERNANCE", tgxs._c_str("%s (%s)" % (r["governance"]["standard"], r["governance"]["status"])))]


def resolve_board(app, dev_id, root=tgxs.ROOT, gov=None):
    m = tgxs.load_app(app, root)
    d = tgxs.resolve(dev_id, root=root)
    mt = tgxs.match(m, d)
    if not mt["fits"]:
        return {"board": dev_id, "app": m["app"], "fits": False, "reasons": [tgxs.skip_reason(mt)], "skipped_by": "capabilities"}
    r = resolve(m, d, set(mt["features"]), root, gov)
    return r


def text_report(rs):
    L = []
    gv = next((r["governance"] for r in rs if r and r.get("governance")), None)
    if gv:
        where = os.path.relpath(gv["dir"], tgxs.ROOT)
        where = gv["dir"] if where.startswith("..") else where
        L.append("judged by %s (%s, %s) in %s" % (gv["standard"], gv["status"], gv["owner"], where))
    for r in [x for q in rs if q for x in ([q, q["rows"]] if q.get("rows") else [q])]:
        L.append("%s on %s%s:" % (r["app"], r["board"], ", the page drawn directly" if any(q and q.get("rows") is r for q in rs) else ""))
        if not r["fits"]:
            L.append("  skipped: %s" % "; ".join(r["reasons"]))
            continue
        p, lay = r["properties"], r["layout"]
        L.append("  panel %d x %d px, %.1f in (%s), %.0f ppi, pixel %.3f mm, touch %s/%d" % (
            r["w"], r["h"], p["display.diag_in"], p["display.diag_grade"], p["display.ppi"], p["display.pitch_mm"],
            p["touch.kind"], p["touch.points"]))
        if lay.get("kind") == "regions":
            L.append("  %s layout, base font %s" % (lay["side"], lay["base"]["name"]))
            for o in lay["regions"]:
                L.append("  region %-20s %-8s x %4d  y %4d  %4d x %4d px  %s" % (o["name"], o["page"], o["x"], o["y"], o["w"], o["h"], o["font"]["name"] if o["font"] else "-"))
                if o["keys"]:
                    k = o["keys"]
                    L.append("    %d x %d keys, the smallest %d x %d px (%.1f x %.1f mm), %d px between them" % (
                        k["cols"], k["rows"], k["w"], k["h"], k["w"] * p["display.pitch_mm"], k["h"] * p["display.pitch_mm"], k["gap"]))
                if o["flow"]:
                    w = o["flow"]
                    L.append("    zoom steps %s; starts with %s, about %d characters a line" % (
                        ", ".join(x["name"].split("_")[-1] for x in w["steps"]), w["steps"][w["start"]]["name"], w["cols"]))
        else:
            L.append("  scale %d, line %d px, bars %d..%d (%d px, %.0f %% of the height), rows below: %s" % (
                lay["scale"], lay["line_h"], lay["flex_y0"], lay["flex_y1"], lay["flex_h"], 100 * lay["flex_share"],
                ", ".join("%s%s" % (b["name"], "" if b["rows"] == 1 else " x%d" % b["rows"]) for b in lay["bottom"])))
        for dr in r["dropped"]:
            L.append("  dropped: %s (%s)" % (dr["row"], dr["reason"]))
        for e in r["elements"]:
            v = e["verdict"].upper() + (" (%s, %s)" % (e["judged"], e["approved_by"]) if e["verdict"] == "approved" else "")
            if "chars" in e:
                L.append("  %-40s %4d of %d characters fit                %s" % (
                    e["element"][:40], min(e["chars"], e["cols"]), e["chars"], v))
                continue
            if "arcmin" in e:
                L.append("  %-40s %4d px %5.2f mm %5.1f' (min %d', rec %d')  %s" % (
                    e["element"], e["px"], e["mm"], e["arcmin"], e["min"], e["rec"], v))
            else:
                L.append("  %-40s %4d px %5.2f mm         (min %.0f mm)        %s" % (
                    e["element"], e["px"], e["mm"], e["min_mm"], v))
        L.append("  verdict: %s (%s); approved deviations: %s; open: %s%s" % (
            r["verdict"].upper(), r["mode"], ", ".join(r["approved"]) or "-", ", ".join(r["open"]) or "-",
            "; provisional: " + ", ".join(r["provisional"]) if r["provisional"] else ""))
        for lp in r.get("lapsed", []):
            L.append("  LAPSED: %s for %s (%s)" % (lp["deviation"], lp["element"], lp["why"]))
        for pr in r["proposal"]:
            L.append("  proposal %s [%s%s]: %s" % (pr["id"], pr["state"], " by " + pr["by"] if pr.get("by") else "", pr["text"]))
    return "\n".join(L)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    app, rest = argv[1], argv[2:]
    fmt, folder = "text", None
    while rest and rest[0].startswith("--"):
        if rest[0] == "--governance" and len(rest) > 1:
            folder, rest = rest[1], rest[2:]
        elif rest[0] in ("--json", "--md", "--summary"):
            fmt, rest = rest[0][2:], rest[1:]
        else:
            print(__doc__)
            return 2
    gov = governance(folder=folder)
    boards = rest or sorted(tgxs.raw_all())
    rs = [resolve_board(app, b, gov=gov) for b in boards]
    if fmt == "summary":
        for r in rs:
            if r and r.get("fits") and "verdict" in r:
                print(json.dumps({"verdict": r["verdict"], "approved": r["approved"], "open": r["open"],
                                  "governance": "%s (%s)" % (r["governance"]["standard"], r["governance"]["status"])}))
            else:
                print("null")
        return 0
    if fmt == "json":
        print(json.dumps(rs, indent=2, default=str))
    elif fmt == "md":
        print("```\n" + text_report(rs) + "\n```")
    else:
        print(text_report(rs))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
