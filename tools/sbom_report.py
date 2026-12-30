#!/usr/bin/env python3
# Target-XS - an SBOM as a page to look at: made with CycloneDX Sunshine, one HTML file that opens offline
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""
    python tools/sbom_report.py <file.cdx.json> ...      writes <file>.sbom.html beside each (an Integration BOM as well)
    python tools/sbom_report.py --relock                 fetches the web libraries anew and rewrites their list

1. Sunshine (tools/third_party/sunshine) must have the SHA-256 written below; a changed file is not run. It imports
   "requests" for looking up vulnerabilities, which is not used here: an empty stand-in takes its place.
2. The page Sunshine writes loads its libraries from the internet. Here they are put into the page itself. They come once
   from the npm registry into _local/webassets and must match tools/sbom_assets.lock.json (SHA-256) byte for byte.
   Left out: pdfmake, 2 MB for a "PDF" button - the browser prints to PDF.
Exit code 3: a web library could not be fetched, no page. The SBOM itself does not need any of this."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import urllib.request

VERSION = "P1V1R19"
MAGIC = "TGXS-P1V1R19-20261230"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SUNSHINE = os.path.join(HERE, "third_party", "sunshine", "sunshine.py")
SUNSHINE_SHA256 = "a2ca519f3b19c684d58dfa33f2066718d9364b12de62d15dda6b1f320f26a7a7"
LOCK = os.path.join(HERE, "sbom_assets.lock.json")
CACHE = os.path.join(ROOT, "_local", "webassets")
REGISTRY = "https://registry.npmjs.org/%s/-/%s-%s.tgz"
# the address in Sunshine's page: npm package, version, file in it
ASSETS = {
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css": ("bootstrap", "5.3.2", "dist/css/bootstrap.min.css"),
    "https://cdn.datatables.net/1.13.7/css/dataTables.bootstrap5.min.css": ("datatables.net-bs5", "1.13.7", "css/dataTables.bootstrap5.min.css"),
    "https://code.jquery.com/jquery-3.7.1.js": ("jquery", "3.7.1", "dist/jquery.js"),
    "https://cdn.datatables.net/1.13.7/js/jquery.dataTables.min.js": ("datatables.net", "1.13.7", "js/jquery.dataTables.min.js"),
    "https://cdn.datatables.net/1.13.7/js/dataTables.bootstrap5.min.js": ("datatables.net-bs5", "1.13.7", "js/dataTables.bootstrap5.min.js"),
    "https://cdn.datatables.net/buttons/2.4.2/js/dataTables.buttons.min.js": ("datatables.net-buttons", "2.4.2", "js/dataTables.buttons.min.js"),
    "https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js": ("jszip", "3.10.1", "dist/jszip.min.js"),
    "https://cdn.datatables.net/buttons/2.4.2/js/buttons.html5.min.js": ("datatables.net-buttons", "2.4.2", "js/buttons.html5.min.js"),
    "https://cdn.datatables.net/buttons/2.4.2/js/buttons.print.min.js": ("datatables.net-buttons", "2.4.2", "js/buttons.print.min.js"),
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js": ("bootstrap", "5.3.2", "dist/js/bootstrap.bundle.min.js"),
    "https://fastly.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js": ("echarts", "5.5.1", "dist/echarts.min.js"),
}
LEFT_OUT = ("https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.8/pdfmake.min.js", "https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.8/vfs_fonts.js")
FOOTER = ('<div style="position:fixed;left:0;bottom:26px;padding:4px 10px;font:12px sans-serif;color:#555;background:rgba(255,255,255,.9);z-index:9999">'
          "(C) 2026 Thomas Walloschke, secon trust consult &middot; %s &middot; made with CycloneDX Sunshine</div>")

# Sunshine counts vulnerabilities; here nobody looked for any, and a zero must not read like a clean result
NOTE = ('<div style="margin:12px 20px;padding:10px 14px;background:#fff3cd;color:#533f03;border-radius:4px;font:15px sans-serif"><b>Vulnerabilities were not looked up.</b> '
        "The zeros below mean &ldquo;not checked&rdquo;, not &ldquo;none&rdquo;. %s</div>")
IN_IMAGE = "This page shows what is in the image. <b>tgxs:bytes</b> says how much of each part the linker kept."
IN_DEVICE = ("This page shows a board with an image on it. <b>tgxs:used_by_image</b> says which parts of the board the image uses. The software inside the image "
             "is in the image's own SBOM, how each part of the board is known is in the board BOM; both are named here by number and SHA-256.")


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def fetch(pkg, ver):
    with urllib.request.urlopen(REGISTRY % (pkg, pkg, ver), timeout=60) as r:
        blob = r.read()
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        return {m.name.split("/", 1)[-1]: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}


def assets(relock=False):
    """{address: content}, each checked; None when one cannot be had"""
    lock, new, packs, out = {}, [], {}, {}
    if not relock:
        with open(LOCK, encoding="utf-8") as f:
            lock = {(a["package"], a["file"]): a for a in json.load(f)["assets"]}
    for url, (pkg, ver, name) in ASSETS.items():
        path = os.path.join(CACHE, "%s@%s" % (pkg, ver), *name.split("/"))
        raw = None
        if not relock and os.path.isfile(path):
            with open(path, "rb") as f:
                raw = f.read()
        if raw is None:
            try:
                if (pkg, ver) not in packs:
                    packs[pkg, ver] = fetch(pkg, ver)
                raw = packs[pkg, ver][name]
            except Exception as e:                      # network, proxy, certificate, another content
                print("sbom report: %s@%s could not be fetched (%s) - no page; the SBOM is complete without it" % (pkg, ver, e), file=sys.stderr)
                return None
        if relock:
            lic = json.loads(packs[pkg, ver]["package.json"]).get("license", "NOASSERTION")
            new.append({"package": pkg, "version": ver, "file": name, "sha256": sha256(raw), "licence": lic, "source": REGISTRY % (pkg, pkg, ver)})
        elif sha256(raw) != lock[pkg, name]["sha256"]:
            raise SystemExit("sbom report: %s of %s@%s is not the file in tools/sbom_assets.lock.json - not used" % (name, pkg, ver))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(raw)
        out[url] = raw
    if relock:
        with open(LOCK, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"comment": "Web libraries put into the SBOM pages by tools/sbom_report.py, from the npm registry. Rewritten only by --relock.", "magic": MAGIC, "assets": new}, f, indent=1)
            f.write("\n")
    return out


def sunshine(sbom, out):
    with open(SUNSHINE, "rb") as f:
        if sha256(f.read()) != SUNSHINE_SHA256:
            raise SystemExit("sbom report: tools/third_party/sunshine/sunshine.py is not the pinned file - not run")
    # a process of its own with a fixed order of sets: the same SBOM gives the same page
    run = ("import runpy, sys, types; sys.modules['requests'] = types.ModuleType('requests'); "
           "sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", run, SUNSHINE, "-i", sbom, "-o", out], capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8"))
    if r.returncode or not os.path.isfile(out):
        raise SystemExit("sbom report: Sunshine failed on %s:\n%s" % (sbom, (r.stdout + r.stderr)[-2000:]))
    with open(out, encoding="utf-8") as f:
        return f.read()


def page(sbom, have):
    out = re.sub(r"\.cdx\.json$|\.json$", "", sbom) + ".sbom.html"
    tmp = out + ".tmp"
    try:
        html = sunshine(sbom, tmp)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    # our own lines first: the libraries put in below contain <body> and </body> as text as well
    html, n = re.subn(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + NOTE % (IN_DEVICE if ".integration." in os.path.basename(sbom) else IN_IMAGE), html, count=1)
    if not n:
        raise SystemExit("sbom report: the page has no <body>")
    end = html.rfind("</body>")
    html = html[:end] + FOOTER % MAGIC + "\n" + html[end:]
    html = html.replace("<head>", "<head>\n<!-- Target-XS SBOM page | Version: %s | Magic: %s | ID: P=TGXS O=SECON-TC -->" % (VERSION, MAGIC), 1)

    def put(m):
        url = m.group(2)
        if url in LEFT_OUT:
            return ""
        if url not in have:
            raise SystemExit("sbom report: the page wants %s, which is not in the list" % url)
        kind, body = ("style", have[url].decode("utf-8")) if m.group(1) == "link" else ("script", have[url].decode("utf-8").replace("</script", "<\\/script"))
        return "<%s>/* %s */\n%s\n</%s>" % (kind, url.rsplit("/", 1)[-1], body, kind)
    html = re.sub(r'<(link) rel="stylesheet" href="([^"]+)">', put, html)
    html = re.sub(r'<(script) src="([^"]+)"></script>', put, html)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return out


def main(argv):
    files = [a for a in argv[1:] if not a.startswith("-")]
    if "--relock" in argv:
        return 0 if assets(relock=True) else 3
    if not files:
        print(__doc__)
        return 2
    have = assets()
    if have is None:
        return 3
    for f in files:
        out = page(f, have)
        if os.environ.get("TGXS_VERBOSITY") != "quiet":
            print("sbom report: %s (%d KB, opens offline)" % (os.path.basename(out), os.path.getsize(out) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
