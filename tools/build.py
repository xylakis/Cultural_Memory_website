"""Build the Cultural Memory static site.

    python tools/build.py

Reads   content/  (site.json, posts.json, team.json, pages/<lang>/*.html, posts/<lang>/*.html)
        media/    (original images)
Writes  public/   (HTML for every page in English and Greek, responsive WebP images,
                   sitemap.xml, robots.txt, 404.html)

public/assets/css, public/assets/js and public/assets/fonts are hand-written and
are not touched by this script. The only dependency is Pillow (pip install pillow).
"""
import html, json, os, re, shutil, sys
from datetime import date
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
PUBLIC = os.path.join(ROOT, "public")
IMG_OUT = os.path.join(PUBLIC, "assets", "img")
LANGS = ["en", "el"]
WIDTHS = [480, 960, 1600]
SECTIONS = ["projects", "paths-of-memory", "news"]
NAV = ["about", "projects", "paths-of-memory", "news", "gallery", "contact"]

SITE = json.load(open(os.path.join(CONTENT, "site.json"), encoding="utf8"))
POSTS = json.load(open(os.path.join(CONTENT, "posts.json"), encoding="utf8"))
TEAM = json.load(open(os.path.join(CONTENT, "team.json"), encoding="utf8"))
LEAF = open(os.path.join(PUBLIC, "assets", "img", "brand", "leaf.svg"), encoding="utf8").read().strip()
LEAF = LEAF.replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1)
import hashlib
ASSET_VERSION = hashlib.sha1(b"".join(
    open(os.path.join(PUBLIC, "assets", p), "rb").read() for p in ("css/fonts.css", "css/styles.css", "js/main.js")
)).hexdigest()[:10]
esc = html.escape
written = []


# ------------------------------------------------------------------ helpers
def T(lang):
    return SITE["i18n"][lang]


def url(lang, path):
    return ("/el" if lang == "el" else "") + path


def fmt_date(lang, iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {T(lang)['months'][m - 1]} {y}"


# ------------------------------------------------------------------- images
_img_cache = {}


def process_image(src):
    """media/foo.jpg -> dict(name, w, h, widths) ; writes WebP variants once."""
    if src in _img_cache:
        return _img_cache[src]
    path = os.path.join(ROOT, src)
    if not os.path.exists(path):
        print("  ! missing image", src)
        _img_cache[src] = None
        return None
    name = os.path.splitext(os.path.basename(src))[0]
    im = Image.open(path)
    w, h = im.size
    widths = [x for x in WIDTHS if x < w] + [min(w, WIDTHS[-1])]
    widths = sorted(set(widths))
    for x in widths:
        out = os.path.join(IMG_OUT, f"{name}-{x}.webp")
        if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(path):
            r = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            r = r.resize((x, round(h * x / w)), Image.LANCZOS)
            r.save(out, "WEBP", quality=80, method=6)
    info = {"name": name, "w": w, "h": h, "widths": widths}
    _img_cache[src] = info
    return info


def img_url(src, width=None):
    info = process_image(src)
    if not info:
        return ""
    ws = info["widths"]
    x = width if width in ws else ws[-1] if width is None else min([w for w in ws if w >= width] or [ws[-1]])
    return f"/assets/img/{info['name']}-{x}.webp"


def img_tag(src, cls="", sizes="100vw", eager=False, alt=""):
    info = process_image(src)
    if not info:
        return ""
    ws = info["widths"]
    srcset = ", ".join(f"/assets/img/{info['name']}-{x}.webp {x}w" for x in ws)
    mid = ws[min(1, len(ws) - 1)]
    h = round(info["h"] * mid / info["w"])
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="/assets/img/{info["name"]}-{mid}.webp" srcset="{srcset}" sizes="{sizes}" '
            f'width="{mid}" height="{h}" alt="{esc(alt, quote=True)}" {load} decoding="async">')


def rewrite_media(body):
    """Turn <img src="media/x"> and <a href="media/x"> inside content into responsive WebP."""
    def img(m):
        attrs = m.group(0)
        src = re.search(r'src="(media/[^"]+)"', attrs).group(1)
        alt = re.search(r'alt="([^"]*)"', attrs)
        return img_tag(src, sizes="(min-width: 1000px) 900px, 100vw", alt=html.unescape(alt.group(1)) if alt else "")
    body = re.sub(r'<img [^>]*src="media/[^"]+"[^>]*>', img, body)
    body = re.sub(r'href="(media/[^"]+)"', lambda m: f'href="{img_url(m.group(1))}" data-lightbox', body)
    return body


# --------------------------------------------------------------- components
def header(lang, active, alt_path):
    t = T(lang)
    other = "el" if lang == "en" else "en"
    if alt_path == "/404/":
        alt_path = "/"
    cur = ' aria-current="page"'
    links = "".join(
        f'<li><a href="{url(lang, "/" + k + "/")}"{cur if k == active else ""}>{esc(t["nav"][k])}</a></li>'
        for k in NAV)
    return f"""<a class="skip-link" href="#main">{esc(t['skip'])}</a>
<header class="site-header" data-header>
  <div class="container site-header__inner">
    <a class="brand" href="{url(lang, '/')}" aria-label="{esc(t['siteName'])} — {esc(t['nav']['home'])}">
      <span class="brand__mark">{LEAF}</span>
      <span class="brand__text"><span class="brand__name">{esc(t['siteName'])}</span><span class="brand__sub">{esc(t['tagline'].split(' · ')[0])}</span></span>
    </a>
    <nav class="site-nav" id="site-nav" aria-label="Main">
      <ul class="site-nav__list">{links}</ul>
      <div class="site-nav__extra">
        <a class="lang-switch" href="{url(other, alt_path)}" hreflang="{other}" lang="{other}" title="{esc(t['otherLangLabel'])}">{T(other)['langShort']}</a>
        <a class="btn btn--small" href="{url(lang, '/support/')}">{esc(t['nav']['support'])}</a>
      </div>
    </nav>
    <button class="nav-toggle" type="button" aria-controls="site-nav" aria-expanded="false" data-nav-toggle>
      <span class="nav-toggle__bars" aria-hidden="true"></span><span class="sr-only">{esc(t['menu'])}</span>
    </button>
  </div>
</header>"""


def footer(lang):
    t = T(lang)
    links = "".join(f'<li><a href="{url(lang, "/" + k + "/")}">{esc(t["nav"][k])}</a></li>' for k in NAV + ["support"])
    return f"""<footer class="site-footer">
  <div class="container site-footer__grid">
    <div class="site-footer__about">
      <a class="brand brand--light" href="{url(lang, '/')}"><span class="brand__mark">{LEAF}</span><span class="brand__text"><span class="brand__name">{esc(t['siteName'])}</span><span class="brand__sub">{esc(t['tagline'])}</span></span></a>
      <p>{esc(t['footerAbout'])}</p>
    </div>
    <div>
      <h2 class="site-footer__title">{esc(t['footerExplore'])}</h2>
      <ul class="site-footer__links">{links}</ul>
    </div>
    <div>
      <h2 class="site-footer__title">{esc(t['footerContact'])}</h2>
      <ul class="site-footer__links">
        <li>{esc(t['address'])}</li>
        <li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li>
      </ul>
      <h2 class="site-footer__title">{esc(t['footerFollow'])}</h2>
      {social()}
    </div>
  </div>
  <div class="container site-footer__bottom">
    <p>© <span data-year>{date.today().year}</span> {esc(t['legal'])}</p>
    <p><a href="{url('el' if lang == 'en' else 'en', '/')}">{esc(t['otherLangLabel'])}</a></p>
  </div>
</footer>"""


def social():
    fb = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8.5V6.8c0-.8.5-1 1-1h2V2.2L14.3 2C11.4 2 10.5 4 10.5 5.9v2.6H8v3.6h2.5V22h3.6v-9.9h2.7l.4-3.6H14z"/></svg>'
    ig = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7.4a4.6 4.6 0 1 0 0 9.2 4.6 4.6 0 0 0 0-9.2zm0 7.6a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm5.9-7.8a1.1 1.1 0 1 1-2.2 0 1.1 1.1 0 0 1 2.2 0zM21.9 8.2c-.1-1.6-.4-3-1.6-4.2S17.6 2.4 16 2.3c-1.6-.1-6.5-.1-8.1 0-1.6.1-3 .4-4.2 1.6S2.1 6.6 2.1 8.2c-.1 1.6-.1 6.5 0 8.1.1 1.6.4 3 1.6 4.2s2.6 1.5 4.2 1.6c1.6.1 6.5.1 8.1 0 1.6-.1 3-.4 4.2-1.6s1.5-2.6 1.6-4.2c.1-1.6.1-6.5 0-8.1zm-2.1 9.8a3.3 3.3 0 0 1-1.9 1.9c-1.3.5-4.4.4-5.9.4s-4.6.1-5.9-.4A3.3 3.3 0 0 1 4.2 18c-.5-1.3-.4-4.4-.4-5.9s-.1-4.6.4-5.9A3.3 3.3 0 0 1 6.1 4.3c1.3-.5 4.4-.4 5.9-.4s4.6-.1 5.9.4a3.3 3.3 0 0 1 1.9 1.9c.5 1.3.4 4.4.4 5.9s.1 4.6-.4 5.9z"/></svg>'
    return (f'<ul class="social"><li><a href="{SITE["facebook"]}" target="_blank" rel="noopener" aria-label="Facebook">{fb}</a></li>'
            f'<li><a href="{SITE["instagram"]}" target="_blank" rel="noopener" aria-label="Instagram">{ig}</a></li></ul>')


def layout(lang, path, title, description, body, active=None, body_class="", image=None):
    t = T(lang)
    other = "el" if lang == "en" else "en"
    full_title = title if t["siteName"] in title else f"{title} · {t['siteName']}"
    canonical = SITE["baseUrl"] + url(lang, path)
    og_img = SITE["baseUrl"] + (img_url(image, 1600) if image else "/assets/img/brand/og-image.jpg")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description, quote=True)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{SITE['baseUrl'] + url('en', path)}">
<link rel="alternate" hreflang="el" href="{SITE['baseUrl'] + url('el', path)}">
<link rel="alternate" hreflang="x-default" href="{SITE['baseUrl'] + url('en', path)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(t['siteName'], quote=True)}">
<meta property="og:title" content="{esc(full_title, quote=True)}">
<meta property="og:description" content="{esc(description, quote=True)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta property="og:locale" content="{'el_GR' if lang == 'el' else 'en_GB'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#34421e">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/literata-normal-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/fonts.css?v={ASSET_VERSION}">
<link rel="stylesheet" href="/assets/css/styles.css?v={ASSET_VERSION}">
<script defer src="/assets/js/main.js?v={ASSET_VERSION}"></script>
</head>
<body class="{body_class}">
{header(lang, active, path)}
<main id="main">
{body}
</main>
{footer(lang)}
</body>
</html>
"""


def card(lang, p, heading="h3"):
    t = T(lang)
    href = url(lang, f"/{p['section']}/{p['slug']}/")
    label = t["kind"].get(p.get("kind") or p["section"], "")
    meta = t["status"] if p["section"] == "projects" else fmt_date(lang, p["date"])
    title = p["title"].get(lang) or p["title"]["en"]
    excerpt = p["excerpt"].get(lang) or p["excerpt"]["en"]
    return f"""<article class="card reveal">
  <a class="card__link" href="{href}">
    <div class="card__media">{img_tag(p['image'], sizes='(min-width: 1000px) 33vw, (min-width: 640px) 50vw, 100vw')}</div>
    <div class="card__body">
      <p class="card__meta"><span class="tag">{esc(label)}</span><span>{esc(meta)}</span></p>
      <{heading} class="card__title">{esc(title)}</{heading}>
      <p class="card__excerpt">{esc(excerpt)}</p>
      <span class="card__more">{esc(t['readMore'])}</span>
    </div>
  </a>
</article>"""


def cards(lang, section, limit=None, exclude=None):
    items = [p for p in POSTS if p["section"] == section and p["slug"] != exclude]
    items.sort(key=lambda p: p["date"], reverse=True)
    if limit:
        items = items[:limit]
    return '<div class="cards">' + "\n".join(card(lang, p) for p in items) + "</div>"


def page_hero(title, eyebrow, lede, image=""):
    media = img_tag(image, "page-hero__img", "100vw", eager=True) if image else ""
    cls = "page-hero page-hero--image" if image else "page-hero"
    return f"""<section class="{cls}">
  {media}
  <div class="container page-hero__inner">
    <p class="eyebrow">{esc(eyebrow)}</p>
    <h1>{esc(title)}</h1>
    {f'<p class="lede">{esc(lede)}</p>' if lede else ''}
  </div>
  <span class="page-hero__leaf" aria-hidden="true">{LEAF}</span>
</section>"""


def support_band(lang):
    t = T(lang)
    return f"""<section class="support-band">
  <span class="support-band__leaf" aria-hidden="true">{LEAF}</span>
  <div class="container support-band__inner reveal">
    <h2>{esc(t['supportCtaTitle'])}</h2>
    <p>{esc(t['supportCtaText'])}</p>
    <a class="btn btn--light" href="{url(lang, '/support/')}">{esc(t['supportCtaButton'])}</a>
  </div>
</section>"""


def support_cta(lang):
    t = T(lang)
    return f"""<aside class="cm-support">
  <h3>{esc(t['supportCtaTitle'])}</h3>
  <p>{esc(t['supportCtaText'])}</p>
  <a class="btn" href="{url(lang, '/support/')}">{esc(t['supportCtaButton'])}</a>
</aside>"""


def app_cta(lang):
    """QR code + optional 'Open the app' button for the Halepa Paths of Memory web app."""
    t = T(lang)
    link = SITE.get("memoryAppUrl", "")
    qr = img_tag(SITE["memoryAppQr"], "cm-app__qr", "180px", alt=t["appQrAlt"]) if SITE.get("memoryAppQr") else ""
    if link and qr:
        qr = f'<a href="{esc(link, quote=True)}" target="_blank" rel="noopener">{qr}</a>'
    btn = (f'<a class="btn btn--light" href="{esc(link, quote=True)}" target="_blank" rel="noopener">{esc(t["appOpen"])}</a>'
           if link else "")
    return f"""<aside class="cm-app">
  <div class="cm-app__text">
    <h3>{esc(t['appCtaTitle'])}</h3>
    <p>{esc(t['appCtaText'])}</p>
    {btn}
  </div>
  {f'<div class="cm-app__code">{qr}</div>' if qr else ''}
</aside>"""


def team(lang):
    t = T(lang)
    out = ['<div class="team">']
    for m in TEAM:
        bio = m["bio"].get(lang) or m["bio"]["en"]
        did = "bio-" + m["slug"]
        out.append(f"""<article class="member reveal" id="{m['slug']}">
  <button class="member__btn" type="button" data-dialog="{did}">
    <span class="member__photo">{img_tag(m['photo'], sizes='(min-width: 1000px) 25vw, 50vw', alt=m['name'])}</span>
    <span class="member__name">{esc(m['name'])}</span>
    <span class="member__more">{esc(t['readBio'])}</span>
  </button>
  <dialog class="bio" id="{did}" aria-labelledby="{did}-name">
    <div class="bio__inner">
      <div class="bio__photo">{img_tag(m['photo'], sizes='320px', alt='')}</div>
      <div class="bio__text">
        <h3 id="{did}-name">{esc(m['name'])}</h3>
        <p>{esc(bio)}</p>
      </div>
    </div>
    <button class="bio__close" type="button" data-dialog-close aria-label="{esc(t['close'])}">×</button>
  </dialog>
</article>""")
    out.append("</div>")
    return "\n".join(out)


def gallery(images):
    items = "".join(
        f'<a class="masonry__item reveal" href="{img_url(s)}" data-lightbox>{img_tag(s, sizes="(min-width: 1000px) 33vw, 50vw")}</a>'
        for s in images)
    return f'<div class="masonry">{items}</div>'


def bank(lang):
    t = T(lang)
    b = SITE["bank"]
    rows = ""
    for k in ("name", "account", "iban", "bic"):
        btn = ""
        if k in ("iban", "account"):
            btn = (f'<button class="copy" type="button" data-copy="{esc(b[k])}" '
                   f'data-copied="{esc(t["copied"])}">{esc(t["copy"])}</button>')
        rows += f'<div class="bank__row"><dt>{esc(t["bankLabels"][k])}</dt><dd><span>{esc(b[k])}</span>{btn}</dd></div>'
    return f"""<div class="panel reveal">
  <h3>{esc(t['bankTitle'])}</h3>
  <p>{esc(t['bankIntro'])}</p>
  <dl class="bank">{rows}</dl>
</div>"""


def donate_online(lang):
    if not SITE.get("donateUrl"):
        return ""
    t = T(lang)
    return f"""<div class="panel panel--accent reveal">
  <h3>{esc(t['onlineTitle'])}</h3>
  <p>{esc(t['onlineText'])}</p>
  <a class="btn btn--light" href="{esc(SITE['donateUrl'], quote=True)}" target="_blank" rel="noopener">{esc(t['onlineButton'])}</a>
</div>"""


def contact_details(lang):
    t = T(lang)
    return f"""<dl class="details">
  <div><dt>{'Διεύθυνση' if lang == 'el' else 'Address'}</dt><dd>{esc(t['address'])}</dd></div>
  <div><dt>Email</dt><dd><a href="mailto:{SITE['email']}">{SITE['email']}</a></dd></div>
  <div><dt>{esc(t['footerFollow'])}</dt><dd>{social()}</dd></div>
</dl>"""


def contact_form(lang):
    f = T(lang)["form"]
    return f"""<form class="form" data-contact-form data-endpoint="{esc(SITE.get('contactFormEndpoint', ''), quote=True)}" data-email="{SITE['email']}"
      data-msg-ok="{esc(f['ok'], quote=True)}" data-msg-err="{esc(f['err'], quote=True)}" data-msg-mailto="{esc(f['mailto'], quote=True)}" data-msg-sending="{esc(f['sending'], quote=True)}">
  <div class="form__row">
    <label><span>{esc(f['name'])} *</span><input name="name" autocomplete="name" required></label>
    <label><span>{esc(f['email'])} *</span><input name="email" type="email" autocomplete="email" required></label>
  </div>
  <label><span>{esc(f['phone'])}</span><input name="phone" type="tel" autocomplete="tel"></label>
  <label><span>{esc(f['message'])} *</span><textarea name="message" rows="6" required></textarea></label>
  <input type="text" name="_gotcha" tabindex="-1" autocomplete="off" class="hp" aria-hidden="true">
  <button class="btn" type="submit">{esc(f['send'])}</button>
  <p class="form__status" role="status" aria-live="polite"></p>
</form>"""


def map_embed(lang):
    label = "Χάρτης" if lang == "el" else "Map"
    title = "Ίμπρος, Σφακιά — OpenStreetMap" if lang == "el" else "Imbros, Sfakia — OpenStreetMap"
    return f"""<section class="map" aria-label="{label}">
  <iframe title="{title}" loading="lazy"
    src="https://www.openstreetmap.org/export/embed.html?bbox=24.164026%2C35.250742%2C24.180026%2C35.258742&amp;layer=mapnik&amp;marker=35.254742%2C24.172026"></iframe>
</section>"""


def render_placeholders(lang, body):
    def sub(m):
        key, _, arg = m.group(1).partition(":")
        if key == "url":
            return url(lang, arg)
        if key == "img":
            parts = arg.split("|") + ["", "", ""]
            return img_tag(parts[0], parts[1], parts[2] or "100vw", eager=parts[3] == "eager")
        if key == "cards":
            section, _, limit = arg.partition(":")
            return cards(lang, section, int(limit) if limit else None)
        if key == "page_hero":
            return page_hero(*(arg.split("|") + [""] * 4)[:4])
        if key == "tourBookingUrl":
            return SITE["tourBookingUrl"]
        fn = {"team": lambda: team(lang), "gallery": lambda: gallery(SITE["gallery"]), "bank": lambda: bank(lang),
              "donate_online": lambda: donate_online(lang), "contact_form": lambda: contact_form(lang),
              "contact_details": lambda: contact_details(lang), "support_band": lambda: support_band(lang),
              "support_cta": lambda: support_cta(lang), "map": lambda: map_embed(lang), "app_cta": lambda: app_cta(lang)}.get(key)
        if fn:
            return fn()
        print("  ! unknown placeholder", m.group(0))
        return m.group(0)
    return re.sub(r"\{\{([^}]+)\}\}", sub, body)


def read_fragment(path):
    raw = open(path, encoding="utf8").read()
    m = re.match(r"\s*<!--(\{.*?\})-->", raw, re.S)
    meta = json.loads(m.group(1)) if m else {}
    return meta, raw[m.end():] if m else raw


def write(rel_path, content):
    out = os.path.join(PUBLIC, rel_path.lstrip("/"))
    if out.endswith("/") or not os.path.splitext(out)[1]:
        out = os.path.join(out, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf8", newline="\n").write(content)
    written.append(rel_path)


# -------------------------------------------------------------------- pages
def build_pages(lang):
    pages_dir = os.path.join(CONTENT, "pages", lang)
    for fn in sorted(os.listdir(pages_dir)):
        name = fn[:-5]
        meta, body = read_fragment(os.path.join(pages_dir, fn))
        path = "/" if name == "home" else f"/{name}/"
        body = render_placeholders(lang, body)
        write(url(lang, path), layout(lang, path, meta.get("title", name), meta.get("description", T(lang)["description"]),
                                      body, active=name, body_class=meta.get("bodyClass", f"page-{name}")))


def build_sections(lang):
    for section in SECTIONS:
        s = SITE["sections"][section]
        st = s[lang]
        body = page_hero(st["title"], st["eyebrow"], st["intro"], s.get("hero", ""))
        body += f'<section class="section"><div class="container">{cards(lang, section)}</div></section>'
        body += support_band(lang)
        path = f"/{section}/"
        write(url(lang, path), layout(lang, path, st["title"], st["intro"], body, active=section, image=s.get("hero")))


def build_posts(lang):
    t = T(lang)
    for p in POSTS:
        src = os.path.join(CONTENT, "posts", lang, p["slug"] + ".html")
        if not os.path.exists(src):
            src = os.path.join(CONTENT, "posts", "en", p["slug"] + ".html")
        content = open(src, encoding="utf8").read()
        content = rewrite_media(render_placeholders(lang, content))
        title = p["title"].get(lang) or p["title"]["en"]
        sec = SITE["sections"][p["section"]][lang]
        label = t["kind"].get(p.get("kind") or p["section"], "")
        meta = t["status"] if p["section"] == "projects" else fmt_date(lang, p["date"])
        booking = ""
        if p.get("kind") == "tour":
            booking = f'<a class="btn btn--light" href="{SITE["tourBookingUrl"]}" target="_blank" rel="noopener">{esc(t["bookTour"])}</a>'
        hero = f"""<section class="post-hero">
  {img_tag(p.get('hero') or p['image'], 'post-hero__img', '100vw', eager=True)}
  <div class="container post-hero__inner">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="{url(lang, '/')}">{esc(t['nav']['home'])}</a><span aria-hidden="true">/</span><a href="{url(lang, '/' + p['section'] + '/')}">{esc(sec['title'])}</a></nav>
    <p class="post-hero__meta"><span class="tag tag--light">{esc(label)}</span><span>{esc(meta)}</span></p>
    <h1>{esc(title)}</h1>
    {booking}
  </div>
</section>"""
        more = cards(lang, p["section"], 3, exclude=p["slug"])
        related = ""
        if '<article' in more:
            related = f"""<section class="section section--tint">
  <div class="container">
    <div class="section-head"><div><p class="eyebrow">{esc(t['moreFrom'])}</p><h2>{esc(sec['title'])}</h2></div>
    <a class="link-arrow" href="{url(lang, '/' + p['section'] + '/')}">{esc(t['viewAll'])}</a></div>
    {more}
  </div>
</section>"""
        cta = "" if "cm-support" in content else f'<div class="container prose-wrap">{support_cta(lang)}</div>'
        body = hero + f'<article class="post"><div class="container prose-wrap"><div class="prose">{content}</div></div>{cta}</article>' + related
        path = f"/{p['section']}/{p['slug']}/"
        write(url(lang, path), layout(lang, path, title, p["excerpt"].get(lang) or p["excerpt"]["en"], body,
                                      active=p["section"], body_class="page-post", image=p["image"]))


def build_404():
    t = T("en")
    g = T("el")
    body = f"""<section class="page-hero not-found">
  <div class="container page-hero__inner">
    <p class="eyebrow">404</p>
    <h1>{esc(t['notFoundTitle'])}</h1>
    <p class="lede">{esc(t['notFoundText'])}</p>
    <p class="lede" lang="el">{esc(g['notFoundText'])}</p>
    <p><a class="btn" href="/">{esc(t['goHome'])}</a> <a class="btn btn--ghost" href="/el/">{esc(g['goHome'])}</a></p>
  </div>
  <span class="page-hero__leaf" aria-hidden="true">{LEAF}</span>
</section>"""
    open(os.path.join(PUBLIC, "404.html"), "w", encoding="utf8").write(
        layout("en", "/404/", t["notFoundTitle"], t["notFoundText"], body))


def build_meta_files():
    urls = [u for u in written if not u.startswith("/404")]
    today = date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u in sorted(urls):
        sm.append(f"  <url><loc>{SITE['baseUrl']}{u}</loc><lastmod>{today}</lastmod></url>")
    sm.append("</urlset>")
    open(os.path.join(PUBLIC, "sitemap.xml"), "w", encoding="utf8").write("\n".join(sm) + "\n")
    open(os.path.join(PUBLIC, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE['baseUrl']}/sitemap.xml\n")
    fav = LEAF.replace('stroke="currentColor"', 'stroke="#658a63"').replace('stroke-width="7"', 'stroke-width="16"')
    fav = fav.replace(' aria-hidden="true" focusable="false"', "")
    open(os.path.join(PUBLIC, "favicon.svg"), "w", encoding="utf8").write(fav + "\n")


STATIC_REDIRECTS = [
    ("/giving", "/support/"), ("/sermons", "/news/"), ("/plan-a-visit", "/"), ("/home-2", "/"), ("/home-3", "/"),
    ("/cultural-memory-2", "/"), ("/category/our-projects", "/projects/"), ("/category/ongoing-projects", "/projects/"),
    ("/category/paths-of-memory", "/paths-of-memory/"), ("/category/guided-tours", "/paths-of-memory/"),
    ("/category/articles", "/paths-of-memory/"), ("/category/news", "/news/"), ("/category/newsevents", "/news/"),
    ("/category/events", "/news/"),
    ("/shop", "/"), ("/cart", "/"), ("/checkout", "/"), ("/my-account", "/"), ("/refund_returns", "/"),
    ("/donor-dashboard", "/support/"), ("/donation-history", "/support/"),
    ("/dt_team", "/about/"), ("/el/dt_team", "/el/about/"),
    ("/product-category/self-guided-apps", "/paths-of-memory/halepa-paths-of-memory-app/"),
    ("/el/sxetika-me-emas", "/el/about/"),
    ("/el/epikoinonia", "/el/contact/"), ("/el/stirixte-to-ergo-mas", "/el/support/"), ("/el/nea-kai-ekdiloseis", "/el/news/"),
    ("/el/category/ta-erga-mas", "/el/projects/"), ("/el/category/erga-se-exelixi", "/el/projects/"),
    ("/el/category/monopatia-mnimis", "/el/paths-of-memory/"), ("/el/category/ksenagiseis", "/el/paths-of-memory/"),
    ("/el/category/arthra", "/el/paths-of-memory/"), ("/el/category/nea", "/el/news/"),
    ("/el/category/nea-ekdiloseis", "/el/news/"), ("/el/category/ekdiloseis", "/el/news/"),
]

# Patterns, applied after the exact redirects above. Vercel matches the raw, case-sensitive URL, so never write
# percent-encoded Greek in a redirect (%ce%b5 does not match %CE%B5): use a pattern such as /el/home-(.*) instead.
PATTERN_REDIRECTS = [
    ("/el/home-(.*)", "/el/"),  # old Greek home page: /el/home-ελληνικά/
    ("/home-3/(.*)", "/"),
    ("/category/our-projects/(.*)", "/projects/"), ("/category/newsevents/(.*)", "/news/"),
    ("/category/paths-of-memory/(.*)", "/paths-of-memory/"),
    ("/el/category/ta-erga-mas/(.*)", "/el/projects/"), ("/el/category/nea-ekdiloseis/(.*)", "/el/news/"),
    ("/el/category/monopatia-mnimis/(.*)", "/el/paths-of-memory/"),
]


def build_vercel_json():
    """vercel.json lives in the repo root; redirects map every old WordPress URL to its new home."""
    redirects = []
    def add(src, dst):
        src = src.rstrip("/")
        if src and src != dst.rstrip("/"):
            redirects.append({"source": src, "destination": dst, "permanent": True})
            redirects.append({"source": src + "/", "destination": dst, "permanent": True})
    for src, dst in STATIC_REDIRECTS:
        add(src, dst)
    for p in POSTS:
        new = f"/{p['section']}/{p['slug']}/"
        for key, lang in (("old_url", "en"), ("old_url_el", "el")):
            if p.get(key):
                add(re.sub(r"^https?://[^/]+", "", p[key]), url(lang, new))
    for m in TEAM:
        add(f"/dt_team/{m['slug']}", f"/about/#{m['slug']}")
        add(f"/el/dt_team/{m['slug']}-ellinika", f"/el/about/#{m['slug']}")
    exact = len(redirects) // 2
    for src, dst in PATTERN_REDIRECTS:
        redirects.append({"source": src, "destination": dst, "permanent": True})
    config = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "buildCommand": "",
        "outputDirectory": "public",
        "cleanUrls": True,
        "trailingSlash": True,
        "redirects": redirects,
        "headers": [
            {"source": "/assets/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
            {"source": "/(.*)", "headers": [
                {"key": "X-Content-Type-Options", "value": "nosniff"},
                {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
                {"key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=()"}]},
        ],
    }
    open(os.path.join(ROOT, "vercel.json"), "w", encoding="utf8", newline="\n").write(json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    return exact + len(PATTERN_REDIRECTS)


def main():
    os.makedirs(IMG_OUT, exist_ok=True)
    # clear old generated HTML (keep assets)
    for entry in os.listdir(PUBLIC):
        p = os.path.join(PUBLIC, entry)
        if entry in ("assets", "apple-touch-icon.png"):
            continue
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif entry.endswith((".html", ".xml", ".txt", ".svg")):
            os.remove(p)
    for lang in LANGS:
        build_pages(lang)
        build_sections(lang)
        build_posts(lang)
    build_404()
    build_meta_files()
    print(f"vercel.json: {build_vercel_json()} redirects from old WordPress URLs")
    # remove image variants that are no longer referenced
    used = {f"{i['name']}-{w}.webp" for i in _img_cache.values() if i for w in i["widths"]}
    for f in os.listdir(IMG_OUT):
        if f.endswith(".webp") and f not in used:
            os.remove(os.path.join(IMG_OUT, f))
    print(f"Built {len(written)} pages, {len(used)} images -> public/")


if __name__ == "__main__":
    main()
