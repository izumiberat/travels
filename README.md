# Our travels — travels.izutech.fr

Static site (GitHub Pages from `docs/`) bringing together the family travel journals:
- Zillions of Adventures (former WordPress.com blog, 2018–2021) — `content/zillions/`
- Nepal & India, Japan and New York 2009–2010 (former over-blog) — `content/india/` + `data/overblog.json`
- Polarsteps trips 2020–2025 — `data/polarsteps/`

Photos are stored in the repo under `docs/media/` so the site does not depend on the old platforms.

- `python tools/fetch_media.py` — one-off download of all photos and Polarsteps data (needs internet access to the old hosts).
- `python tools/build.py` — regenerates `docs/` (Pillow optional, for thumbnails).
