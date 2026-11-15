"""Check that every internal link, image and asset referenced by public/ exists."""
import os, re, sys, glob
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")
bad = 0
for page in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
    html = open(page, encoding="utf8").read()
    refs = re.findall(r'(?:href|src)="(/[^"#?]*)', html) + [u.split()[0] for s in re.findall(r'srcset="([^"]+)"', html) for u in s.split(",")]
    for r in set(refs):
        p = os.path.join(ROOT, r.lstrip("/"))
        if r.endswith("/") or not os.path.splitext(r)[1]:
            p = os.path.join(p, "index.html")
        if not os.path.exists(p):
            bad += 1
            print("MISSING", os.path.relpath(page, ROOT), "->", r)
print("broken references:", bad)
sys.exit(1 if bad else 0)
