"""One-off importer: convert the old WordPress posts + team into clean content files.

Inputs : _crawl/api/*.json, _crawl/media_map.json, _crawl/media/*
Outputs: content/posts.json, content/team.json, content/posts/<lang>/<slug>.html,
         media/<image> (originals, resized to max 2000px)

After the migration you edit the files in content/ directly; you should not
need to run this script again (it would overwrite your edits).
"""
import html, json, os, re, shutil
from html.parser import HTMLParser
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, "_crawl")
CONTENT = os.path.join(ROOT, "content")
MEDIA = os.path.join(ROOT, "media")
MAP = json.load(open(os.path.join(CRAWL, "media_map.json"), encoding="utf8"))

# --------------------------------------------------------------------- media
def strip_size(url):
    return re.sub(r"-\d+x\d+(\.\w+)$", r"\1", url)


def local_media(url=None, wp_id=None):
    """Copy an image into media/ (max 2000px) and return 'media/<file>'."""
    if wp_id is not None:
        info = MAP["ids"].get(str(wp_id))
        if not info:
            return None
        url = info["url"]
    fn = MAP["urls"].get(strip_size(url)) or MAP["urls"].get(url)
    if not fn:
        print("  ! no local file for", url)
        return None
    src = os.path.join(CRAWL, "media", fn)
    base, ext = os.path.splitext(fn)
    out_name = base + (".png" if ext == ".png" else ".jpg")
    dst = os.path.join(MEDIA, out_name)
    if not os.path.exists(dst):
        im = Image.open(src)
        im.thumbnail((2000, 2000))
        if ext == ".png":
            im.save(dst, optimize=True)
        else:
            im.convert("RGB").save(dst, quality=88, optimize=True)
    return "media/" + out_name


# ----------------------------------------------------------------- converter
SC = re.compile(r"(\[/?vc_[a-z_]+[^\]]*\])")
INLINE = {"strong": "strong", "b": "strong", "em": "em", "i": "em", "a": "a", "br": "br"}


def sc_attrs(token):
    return dict(re.findall(r'(\w+)=["”″“]+([^"”″“]*)["”″“]+', token))


class Converter(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.block, self.skip = [], None, 0
        self.gallery, self.gdepth = None, 0
        self.capture, self.capture_buf, self.capture_attrs = None, [], {}

    # blocks -------------------------------------------------------------
    def open_block(self, tag):
        self.flush()
        self.block = (tag, [])

    def flush(self):
        if self.block:
            tag, buf = self.block
            content = "".join(buf).strip()
            text = re.sub(r"<[^>]+>|&nbsp;|\s", "", content)
            if text:
                self.out.append(f"<{tag}>{content}</{tag}>")
            self.block = None

    def emit(self, s, text=False):
        if self.block is None:
            if text and not s.strip():
                return
            self.open_block("p")
        self.block[1].append(s)

    # html events --------------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if self.gallery is not None:
            if tag == "div":
                self.gdepth += 1
            if tag == "a" and "uploads" in (a.get("href") or ""):
                self.gallery.append(a["href"])
            return
        if tag in ("script", "style"):
            self.skip += 1
            return
        if tag == "div" and "dt-gallery-container" in cls:
            self.flush()
            self.gallery, self.gdepth = [], 1
            return
        if tag == "p":
            self.open_block("p")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.open_block("h2" if tag == "h1" else tag)
        elif tag in ("ul", "ol"):
            self.flush()
            self.out.append(f"<{tag}>")
        elif tag == "li":
            self.open_block("li")
        elif tag == "img":
            src = a.get("data-src") or a.get("src") or ""
            if src.startswith("data:"):
                return
            m = local_media(url=src)
            if m:
                self.flush()
                alt = html.escape(a.get("alt") or "", quote=True)
                self.out.append(f'<figure class="cm-figure"><img src="{m}" alt="{alt}"></figure>')
        elif tag in INLINE:
            t = INLINE[tag]
            if t == "br":
                self.emit("<br>")
            elif t == "a":
                href = html.escape(a.get("href") or "#", quote=True)
                ext = ' target="_blank" rel="noopener"' if href.startswith("http") and "culturalmemory.gr" not in href else ""
                self.emit(f'<a href="{href}"{ext}>')
            else:
                self.emit(f"<{t}>")

    def handle_endtag(self, tag):
        if self.gallery is not None:
            if tag == "div":
                self.gdepth -= 1
                if self.gdepth == 0:
                    imgs = [local_media(url=h) for h in self.gallery]
                    items = "".join(f'<a href="{m}"><img src="{m}" alt=""></a>' for m in imgs if m)
                    self.out.append(f'<div class="cm-gallery">{items}</div>')
                    self.gallery = None
            return
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag in ("p", "h1", "h2", "h3", "h4", "li"):
            self.flush()
        elif tag in ("ul", "ol"):
            self.flush()
            self.out.append(f"</{tag}>")
        elif tag in INLINE and INLINE[tag] != "br" and self.block:
            self.emit(f"</{INLINE[tag]}>")

    def handle_data(self, data):
        if self.skip or self.gallery is not None:
            return
        for piece in SC.split(data):
            if not piece:
                continue
            if SC.fullmatch(piece):
                self.shortcode(piece)
            elif self.capture:
                self.capture_buf.append(piece)
            else:
                self.emit(html.escape(piece, quote=False), text=True)

    def shortcode(self, tok):
        name = re.match(r"\[/?(vc_[a-z_]+)", tok).group(1)
        closing = tok.startswith("[/")
        attrs = sc_attrs(tok)
        if name in ("vc_raw_html", "vc_cta"):
            if not closing:
                self.flush()
                self.capture, self.capture_buf, self.capture_attrs = name, [], attrs
            else:
                if name == "vc_raw_html":
                    self.out.append("{{support_cta}}")
                else:
                    a = self.capture_attrs
                    link = re.search(r"url:([^|]+)", a.get("btn_link", ""))
                    link = html.unescape(re.sub(r"%([0-9A-F]{2})", lambda m: chr(int(m.group(1), 16)), link.group(1))) if link else "#"
                    self.out.append(
                        '<aside class="cm-cta">'
                        f'<h3>{html.escape(a.get("h2", ""))}</h3>'
                        f'<p>{html.escape("".join(self.capture_buf).strip())}</p>'
                        f'<a class="btn" href="{html.escape(link, quote=True)}" target="_blank" rel="noopener">{html.escape(a.get("btn_title", "Book"))}</a>'
                        "</aside>")
                self.capture = None
            return
        self.flush()
        if name in ("vc_row", "vc_row_inner"):
            if closing:
                self.out.append("</div>")
            else:
                tint = " cm-row--tint" if "bg_color_value" in attrs else ""
                inner = " cm-row--inner" if name == "vc_row_inner" else ""
                self.out.append(f'<div class="cm-row{tint}{inner}">')
        elif name in ("vc_column", "vc_column_inner"):
            if closing:
                self.out.append("</div>")
            else:
                w = attrs.get("width", "1/1").replace("/", "-")
                self.out.append(f'<div class="cm-col w-{w}">')
        elif name == "vc_single_image" and not closing:
            m = local_media(wp_id=attrs.get("image"))
            if m:
                self.out.append(f'<figure class="cm-figure"><img src="{m}" alt=""></figure>')


def convert(rendered):
    c = Converter()
    c.feed(rendered)
    c.flush()
    out = "\n".join(c.out)
    # drop empty columns / rows produced by layout-only shortcodes
    for _ in range(4):
        out = re.sub(r'<div class="cm-col[^"]*">\s*</div>', "", out)
        out = re.sub(r'<div class="cm-row[^"]*">\s*</div>', "", out)
    out = re.sub(r"<h2>(\d+\.\s.*?)</h2>", r'<h3 class="cm-step">\1</h3>', out)
    out = re.sub(r"((?:<figure class=\"cm-figure\">.*?</figure>\n){2,})",
                 lambda m: '<div class="cm-figs">\n' + m.group(1) + "</div>\n", out)
    out = re.sub(r'\n{2,}', "\n", out)
    return out.strip() + "\n"


# --------------------------------------------------------------------- posts
SECTION = {12: "projects", 17: "projects", 19: "paths-of-memory", 21: "paths-of-memory", 39: "paths-of-memory",
           6: "news", 13: "news", 14: "news"}
SLUG = {
    "cultural-memory-at-hacksocial-crete-2025-second-prize-for-our-first-initiative-2": "hacksocial-crete-2025-second-prize",
    "walking-through-the-history-of-halepa-with-the-students-of-the-10th-elementary-school-2": "halepa-walk-with-10th-elementary-school",
    "halepa-cosmopolitan-life-and-industry": "halepa-guided-tour",
    "a-walk-through-the-industrial-and-cosmopolitan-alleys-of-halepa": "industrial-and-cosmopolitan-alleys-of-halepa",
}
KIND = {21: "tour", 39: "article", 14: "event"}


def excerpt(body, n=190):
    m = re.search(r"<p>(.*?)</p>", body, re.S)
    t = re.sub(r"<[^>]+>", "", m.group(1) if m else "")
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def main():
    posts = json.load(open(os.path.join(CRAWL, "api", "posts.json"), encoding="utf8"))
    os.makedirs(MEDIA, exist_ok=True)
    en = [p for p in posts if not p["slug"].endswith("-ellinika")]
    el = {p["slug"][: -len("-ellinika")]: p for p in posts if p["slug"].endswith("-ellinika")}
    index = []
    for p in sorted(en, key=lambda p: p["date"], reverse=True):
        slug = SLUG.get(p["slug"], p["slug"])
        section = next(SECTION[c] for c in p["categories"] if c in SECTION)
        kind = next((KIND[c] for c in p["categories"] if c in KIND), None)
        entry = {"slug": slug, "section": section, "kind": kind, "date": p["date"][:10],
                 "image": local_media(wp_id=p["featured_media"]), "old_url": p["link"],
                 "title": {}, "excerpt": {}}
        for lang, src in (("en", p), ("el", el.get(p["slug"]))):
            if not src:
                continue
            body = convert(src["content"]["rendered"])
            d = os.path.join(CONTENT, "posts", lang)
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, slug + ".html"), "w", encoding="utf8").write(body)
            entry["title"][lang] = html.unescape(src["title"]["rendered"]).replace("Ηalepa", "Halepa")
            entry["excerpt"][lang] = excerpt(body)
            if lang == "el":
                entry["old_url_el"] = src["link"]
        index.append(entry)
        print("post", section, slug)
    json.dump(index, open(os.path.join(CONTENT, "posts.json"), "w", encoding="utf8"), ensure_ascii=False, indent=2)

    team = json.load(open(os.path.join(CRAWL, "api", "team.json"), encoding="utf8"))
    t_en = [t for t in team if not t["slug"].endswith("-ellinika")]
    t_el = {t["slug"][: -len("-ellinika")]: t for t in team if t["slug"].endswith("-ellinika")}
    order = ["emmanouil-xylakis", "stelios-mavrakis", "giorgos-psaroudakis", "anja-zuckmantel",
             "giannis-aristarchos-poulakas", "panagiotis-papadakis"]
    members = []
    for t in sorted(t_en, key=lambda t: order.index(t["slug"]) if t["slug"] in order else 99):
        def bio(x):
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x["content"]["rendered"]))).strip()
        members.append({"slug": t["slug"], "name": html.unescape(t["title"]["rendered"]),
                        "photo": local_media(wp_id=t["featured_media"]),
                        "bio": {"en": bio(t), "el": bio(t_el[t["slug"]]) if t["slug"] in t_el else ""}})
    json.dump(members, open(os.path.join(CONTENT, "team.json"), "w", encoding="utf8"), ensure_ascii=False, indent=2)
    print(len(members), "team members")


if __name__ == "__main__":
    main()
