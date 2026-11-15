"""One-off helper: download every image referenced by the old WordPress site.

Reads the API dumps in _crawl/api, downloads originals into _crawl/media and
writes _crawl/media_map.json mapping WordPress media IDs and URLs to local files.
"""
import json, re, os, glob, urllib.request, urllib.parse, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "_crawl", "api")
OUT = os.path.join(ROOT, "_crawl", "media")
UA = {"User-Agent": "Mozilla/5.0 (site-migration)"}
os.makedirs(OUT, exist_ok=True)


def get(url):
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?=&%"), headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def safe_name(url):
    name = urllib.parse.unquote(url.split("/")[-1].split("?")[0])
    base, ext = os.path.splitext(name)
    gr = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψωάέήίόύώϊϋΐΰ",
                  ["a","v","g","d","e","z","i","th","i","k","l","m","n","x","o","p","r","s","s","t","y","f","ch","ps","o",
                   "a","e","i","i","o","y","o","i","y","i","y"]))
    base = "".join(gr.get(ch, ch) for ch in base.lower())
    base = unicodedata.normalize("NFKD", base)
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", base).strip("-").lower() or "img"
    return base[:80] + ext.lower()


texts = []
ids = set()
for f in glob.glob(os.path.join(API, "*.json")):
    data = json.load(open(f, encoding="utf8"))
    for item in data if isinstance(data, list) else [data]:
        if not isinstance(item, dict):
            continue
        c = (item.get("content") or {}).get("rendered", "")
        texts.append(c)
        if item.get("featured_media"):
            ids.add(int(item["featured_media"]))
import html as _html
blob = _html.unescape("\n".join(texts))
ids |= {int(x) for x in re.findall(r"image=[\"”″]+(\d+)", blob)}
ids |= {int(x) for x in re.findall(r"id\^(\d+)\|url", blob)}

urls = set(re.findall(r"https://culturalmemory\.gr/wp-content/uploads/[^\s\"'<>)\]|?]+\.(?:jpe?g|png|webp)", blob, re.I))
# strip WordPress size suffixes to get originals
urls = {re.sub(r"-\d+x\d+(\.\w+)$", r"\1", u) for u in urls}

mapping = {"ids": {}, "urls": {}}
for i in sorted(ids):
    try:
        m = json.loads(get(f"https://culturalmemory.gr/wp-json/wp/v2/media/{i}"))
        mapping["ids"][str(i)] = {"url": m["source_url"], "alt": m.get("alt_text", "")}
        urls.add(m["source_url"])
    except Exception as e:
        print("media id failed", i, e)

for u in sorted(urls):
    fn = safe_name(u)
    path = os.path.join(OUT, fn)
    if not os.path.exists(path):
        try:
            open(path, "wb").write(get(u))
        except Exception as e:
            print("download failed", u, e)
            continue
    mapping["urls"][u] = fn

json.dump(mapping, open(os.path.join(ROOT, "_crawl", "media_map.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(len(mapping["ids"]), "ids,", len(mapping["urls"]), "files")
