# Our travels — travels.izutech.fr

Static site (GitHub Pages from `docs/`) bringing together the family travel journals:
- Zillions of Adventures (former WordPress.com blog, 2018–2021) — `content/zillions/`
- Nepal & India, Japan and New York 2009–2010 (former over-blog) — `content/india/` + `data/overblog.json`
- Polarsteps trips 2020–2025 — `data/polarsteps/`

Photos are stored in the repo under `docs/media/` so the site does not depend on the old platforms.

- `python tools/fetch_media.py` — one-off download of all photos and Polarsteps data (needs internet access to the old hosts).
- `python tools/build.py` — regenerates `docs/` (Pillow optional, for thumbnails).

## Languages

English is at the root, French in `docs/fr/`, Japanese in `docs/ja/` (same paths, photos shared). Each page has an EN · FR · 日本語 switch and hreflang links.

- Interface texts: the `UI` table in `tools/build.py`.
- Story texts: `python tools/build.py` writes the English texts to `i18n/en/<doc>.txt`, segments separated by a line `%%`. `i18n/fr/` and `i18n/ja/` hold the translations, one segment for one segment, in the same order (`=` keeps the English, `<drop>` leaves the paragraph out).
- After adding or editing a story: build, then add the new segments to the fr/ja files. A file whose segment count no longer matches falls back to English, and the build prints a warning.
