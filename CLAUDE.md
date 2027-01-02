# CLAUDE.md — Cultural Memory website

Project notes for Claude (and humans). Keep the **Status**, **Todo** and **Log** sections up to date
whenever work is done on this project.

Test for whatever

## What this is

Static bilingual (EN at `/`, EL at `/el/`) website for Cultural Memory (Πολιτισμική Μνήμη ΚοινΣΕπ),
a social cooperative in Chania, Crete. **Live at https://culturalmemory.gr** (replaced the old WordPress site there).
Hosted on Vercel from GitHub; no build step on Vercel — `public/` is committed and served as-is.

## Architecture (read README.md for full details)

- `content/` is the source of truth for all text. `media/` holds original images.
- `python tools/build.py` renders `content/` → `public/*.html`, makes WebP variants (480/960/1600 px) in
  `public/assets/img/`, writes `sitemap.xml`, `robots.txt`, `404.html`, `favicon.svg` and the root `vercel.json`
  (including 301 redirects from every old WordPress URL).
- `public/assets/css/styles.css`, `public/assets/js/main.js`, `public/assets/fonts/` and
  `public/assets/img/brand/` are hand-written / static — edit them directly.
- Only dependency: Python 3.11+ with Pillow. No npm, no framework.
- After any change: run `python tools/build.py` then `python tools/check_links.py` (must report 0 broken).
- Local preview: `python -m http.server 8080 --directory public` (also in `.claude/launch.json` as "site").

## Conventions

- **Git:** never commit or push, and don't ask or offer to. The user and their collaborators always do this
  themselves. After a change, just build, run the link check and report what changed.
- Every page/text must exist in **both English and Greek**. UI strings live in `content/site.json → i18n`.
- **Name:** "Cultural Memory" in English, **«Πολιτισμική Μνήμη»** everywhere on the Greek site (templates read
  `i18n.<lang>.siteName`). Decline it in Greek text: η/την Πολιτισμική Μνήμη, της Πολιτισμικής Μνήμης; after
  a noun use quotes: «Επιχείρησης «Πολιτισμική Μνήμη»». Legal name: Πολιτισμική Μνήμη ΚοινΣΕπ (bank account
  holder stays "Politismiki Mnimi KoinSEp" as registered).
- Never hand-edit generated files in `public/` (HTML, `assets/img/*.webp`) or `vercel.json` — change the
  source and rebuild.
- Design tokens are CSS variables at the top of `styles.css`. Brand: ginkgo leaf, sage `#658a63`,
  deep olive `#34421e`, warm paper `#f6f2e9`. Fonts: Literata (headings) + Commissioner (text), both
  self-hosted with Greek subsets (no Google Fonts requests — GDPR-friendly).
- The header becomes transparent over pages whose first block is a photo hero (`.hero`, `.post-hero`,
  `.page-hero--image`) via CSS `:has()`.
- Don't re-run `tools/import_wordpress.py` or `tools/crawl_media.py` — they were one-off migration
  scripts and would overwrite edited content.
- `_crawl/` (gitignored) holds the raw WordPress API dumps and original image downloads for reference.
- `Various Logos/` holds the original brand source files (.af, .psd, .svg, .png).

## Status

- [x] Crawled old site via WP REST API (pages, posts, team, media) → `_crawl/`
- [x] Converted 8 posts × 2 languages from WPBakery shortcodes to clean HTML (`content/posts/`)
- [x] Pages: Home, About (team with bio dialogs), Projects, Paths of Memory, News, Gallery, Support, Contact, 404 — EN + EL
- [x] Responsive WebP images, lightbox galleries, mobile menu, scroll reveals, copy-IBAN buttons
- [x] SEO: titles, descriptions, canonical, hreflang EN/EL, Open Graph, sitemap.xml, robots.txt
- [x] `vercel.json` with 72 redirects from old WordPress URLs + caching/security headers
- [x] Link checker passes (0 broken references); checked in browser at desktop and mobile widths
- [x] Headquarters moved to Imbros, Sfakia: EN/EL contact details, footer, contact-page descriptions and exact map pin updated (35.254742, 24.172026).
- [x] Paths of Memory post for the Halepa web app (`halepa-paths-of-memory-app`, EN + EL), adapted from the
      presentation slide: feature grid with icons, device mockups, how-to steps, QR-code panel (`{{app_cta}}`)
- [x] Homepage features the Halepa self-guided web app (EN + EL); the guided-tour post is unlisted from section
      and related-post cards, and the app article no longer promotes the tour.
- [x] GitHub repo: https://github.com/xylakis/Cultural_Memory_website (branch `main`) — `_crawl/` is gitignored
- [x] Deployed on Vercel (team "xylakis' projects", Hobby), auto-deploys on every push to `main`.
      Vercel address: https://culturalmemorywebsite.vercel.app/ — verified 2026-11-15: EN/EL pages, new posts,
      sitemap, custom 404, old-URL redirects (308) and cache/security headers all working.
- [x] **Live on https://culturalmemory.gr since 2026-12-30**, with HTTPS (certificate managed by Vercel).
      `www` and `http://` redirect (308) to it. See "Domain & hosting" below.

## Domain & hosting

- Domain and DNS are managed at **Hostinger** (hPanel → Domains → DNS / Nameservers). Nameservers stay at
  Hostinger (`ns1`/`ns2.dns-parking.com`). Records used by the site:
  - `A` `@` → `216.198.79.1` (Vercel)
  - `CNAME` `www` → `cd3507e4d940af3f.vercel-dns-017.com` (Vercel)
  - **No `AAAA` record on `@`.** The old one pointed to WordPress and conflicted with Vercel; don't re-add it.
  - `A` `ftp` → `82.198.228.96` (old WordPress server; not used by the site)
- Vercel: `culturalmemory.gr` = Production, `www.culturalmemory.gr` = 308 redirect to it.
- The GitHub repo is **public**, because Vercel's free plan only deploys commits by the account owner when the
  repo is private. Public means anyone can read it, but only invited collaborators can push. Never put
  passwords, API keys or private data in it.
- Keep the Hostinger domain registration and DNS active even if the WordPress hosting is cancelled.

## Todo

**Next steps now that the site is live**
- [x] Domain `culturalmemory.gr` (+ `www`) connected to Vercel and DNS switched at Hostinger (2026-12-30).
- [x] Old `AAAA` record gone from Hostinger's nameservers and public DNS (checked 2026-12-30).
- [ ] Back up the old WordPress site, then cancel only its hosting once the new site has run well for a few weeks.
- [ ] Submit `https://culturalmemory.gr/sitemap.xml` in Google Search Console.
- [ ] Contact form: create a Formspree form (or similar) and paste the endpoint into
      `content/site.json → contactFormEndpoint` (currently falls back to opening the visitor's email app).
- [ ] Online donations: the old GiveWP form is gone. Set up a Stripe Payment Link / PayPal / Donorbox and paste
      it into `content/site.json → donateUrl` (bank transfer details are shown meanwhile).
- [ ] Proof-read Greek copy that was newly written for the redesign (hero lede, section intros, headings such as
      "Η ιστορία, πέρα από το αρχείο", card/footer labels in `site.json`).
- [x] Contact map pin verified against the supplied Google Maps link for the new Imbros headquarters (`map_embed` in `tools/build.py`).
- [x] Halepa web app URL set in `content/site.json → memoryAppUrl` (https://vite-project-lemon-delta.vercel.app/)
      — "Open the app" button + clickable QR. If the app moves to its own domain, update it there and rebuild.
- [ ] Confirm the QR image (cropped from the slide) points to the same URL as `memoryAppUrl` — it could not be
      decoded automatically.
- [ ] Replace the app mockups (`media/halepa-app-*.png`, cropped from the slide at ~770 px wide) with
      higher-resolution screenshots when available; consider generating the QR code from the URL instead.
- [ ] Proof-read the Greek text of the app post (`content/posts/el/halepa-paths-of-memory-app.html`).

**Content issues carried over from WordPress**
- [ ] Kallikratis project, activity 1, says material "related to **Sougia** and the wider area" — likely a copy/paste
      error, should probably say Kallikratis (both EN and EL files).
- [ ] Team members have no roles/titles — consider adding a `role` field in `team.json`.
- [ ] Most images have empty `alt` text — add descriptions (accessibility + SEO), especially in `content/posts/`.
- [ ] Greek post "Halepa: A Neighbourhood of Work…" title differs from the tour name on the page — decide on one.

- [ ] Greek social-share image: `public/assets/img/brand/og-image.jpg` is the English banner ("Cultural Memory
      Coop"), used for link previews on both languages. Consider a Greek version for `/el/` pages.

**Nice to have**
- [ ] Privacy policy page (EN/EL) — needed if Formspree/analytics are added.
- [ ] Privacy-friendly analytics (e.g. Vercel Web Analytics or Plausible).
- [ ] German version? (projects mention German-language material.)
- [ ] Event dates / upcoming events listing for guided tours.
- [ ] Optimise `media/` originals further if the repo grows (currently ~29 MB; `public/` ~20 MB).

## Log

- **2026-11-14** — Initial migration from WordPress. Crawled site, built generator, design, EN/EL pages,
  Vercel config, README and this file. Old site features dropped on purpose: WooCommerce shop/cart,
  GiveWP donor dashboard, unused theme demo pages ("Plan a visit", "Sermons").
- **2026-11-15** — Added the "Chania – Halepa: Paths of Memory Web App" post under Paths of Memory, based on
  presentation slide "Project 03 · Self guided applications" (original slide kept in `_crawl/slides/`).
  New: `kind: "app"` label, optional `hero` field in `posts.json` (post header image separate from the card
  image), `{{app_cta}}` placeholder, `memoryAppUrl` / `memoryAppQr` settings, CSS for `.cm-features`,
  `.cm-steps`, `.cm-app`, `.cm-figure--plain`.
- **2026-11-15** — Pushed to GitHub (`xylakis/Cultural_Memory_website`, "Initial commit") and imported into
  Vercel (project names must be lowercase, e.g. `cultural-memory-website`). Workflow from now on:
  edit → `python tools/build.py` → `python tools/check_links.py` → commit + push (done by the team, not Claude) → Vercel redeploys.
- **2026-11-15** — Gallery page: added 4 Kallikratis photos (group on the road, guide, memorial, church), spread
  through the list in `content/site.json → gallery` (23 photos total). Gallery order = order in that list.
- Note: `.claude/launch.json` hard-codes port 8080 in the command (now with `autoPort: false`); if 8080 is
  busy, stop the old `python -m http.server` process first.
- **2026-11-15** — Added News post "Historical Walk through the Martyred Village of Kallikratis"
  (`historical-walk-in-kallikratis`, EN + EL, dated 19 Oct 2026, walk held 18 Oct 2026) from the cooperative's
  Facebook post. Photos live in `media/kallikratis/` (subfolders in `media/` work; image names must stay unique
  across all folders because generated WebP files are named by file name only). Links to the Kallikratis project.
- **2026-11-15** — Greek site now uses «Πολιτισμική Μνήμη» instead of "Cultural Memory" everywhere: 27 places in
  Greek content (declined by case), plus header/footer brand, page titles, og:site_name via `siteName`. Legal
  name corrected from «Πολιτιστική» to «Πολιτισμική». Nav links no longer wrap (`white-space: nowrap`) and the
  mobile menu now starts at ≤1200px (was 1080px) so the longer Greek labels fit.
- **2026-12-30** — Changed the headquarters from Askyfou to Imbros, Sfakia, using the supplied Google Maps
  point (35.254742, 24.172026). Updated EN/EL addresses (contact details and every footer), contact-page
  descriptions and the OpenStreetMap embed, with language-specific map labels and a closer view.
- **2026-12-30** — Site went live on https://culturalmemory.gr: domain added in Vercel, DNS records changed at
  Hostinger, GitHub repo made public so collaborators' commits can deploy on Vercel's free plan. Checked: EN/EL home
  pages, sitemap, HTTPS, and the `www` and `http://` redirects.
- **2026-12-30** — Fixed old WordPress addresses that returned 404, first noticed from Google: `/el/home-ελληνικά/` failed because
  the redirect used lowercase percent-encoding. Added `PATTERN_REDIRECTS` in `tools/build.py` plus redirects for nested
  categories, `/dt_team/` and `/product-category/self-guided-apps/` (72 redirects in total).
- **2027-01-02** — Removed the "Help keep local memory alive" support section above the footer on all pages and posts
  (EN + EL), with its template code, strings and CSS; the menu button, footer link and Support page stay. "Project
  information" now fills the row on project pages (`.cm-info`). Also moved the team's removal of the small green
  sentences above page titles from `public/` into the source (empty eyebrow in `{{page_hero:…}}` / `site.json` = hidden;
  commented out in `home.html`). The Support page keeps its one.
- **2027-01-02** — Paths of Memory: removed "with us" / «μαζί μας» from the intro and hid `halepa-guided-tour`
  from all cards with `"listed": false` in `posts.json` (its existing URL remains available). The homepage now
  features "Chania – Halepa: Paths of Memory Web App" and its self-guided subtitle, linking to the app article.
  Removed the guided-tour invitation from that article. Updated both EN and EL.
