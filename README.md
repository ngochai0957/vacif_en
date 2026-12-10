# VaciF English Static Website (`vacif.com/en/`)

Lightweight static HTML5 / CSS3 / Vanilla JS English website for **VACIF Co., Ltd**.

## Structure

- `_src/build.py` — Pure-Python (stdlib-only) static site generator.
- `_src/pages/` — Page HTML fragments wrapped in the shared layout, header, footer, and consultation form.
- `site/` — Build output (30 indexable pages + `404.html`, `sitemap.xml`, `robots.txt`, `assets/`).

## Build & Local Preview

```bash
python _src/build.py
python -m http.server 8080 --directory site
```

## Deployment (Cloudflare Pages)

- **Production branch:** `main`
- **Build command:** `python3 _src/build.py` (or empty since `site/` is committed)
- **Build output directory:** `site`
