"""Build travels.izutech.fr into docs/.  python tools/build.py

Reads content/ (blog texts) and data/ (written by tools/fetch_media.py), uses photos in docs/media/.
Makes small thumbnails in docs/media/_t/ when Pillow is installed.
"""
import os, re, json, html, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
SITE = "https://travels.izutech.fr"
e = html.escape
ROUTE_COLORS = ["#c2552d", "#2f7d6d", "#3d63a8", "#9a4fb0", "#b8860b", "#d0435b"]

try:
    from PIL import Image, ImageOps
except Exception:  # Pillow optional
    Image = None


# ------------------------------------------------------------------ helpers
def exists(rel):
    return os.path.exists(os.path.join(DOCS, *rel.split("/")))


def thumb(rel, width=640):
    """Return a thumbnail path for a docs-relative image path (falls back to the image itself)."""
    if not Image or not rel.startswith("media/") or not exists(rel) or rel.lower().endswith((".mp4", ".mov")):
        return rel
    trel = "media/_t/" + rel[len("media/"):]
    trel = os.path.splitext(trel)[0] + ".jpg"
    src, dst = os.path.join(DOCS, *rel.split("/")), os.path.join(DOCS, *trel.split("/"))
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            im.thumbnail((width, width * 2))
            im.save(dst, "JPEG", quality=78, optimize=True, progressive=True)
        except Exception:
            return rel
    return trel


def dims(rel):
    if Image and exists(rel):
        try:
            with Image.open(os.path.join(DOCS, *rel.split("/"))) as im:
                w, h = im.size
                return w, h
        except Exception:
            pass
    return 4, 3


def up(depth):
    return "../" * depth


def fdate(d, short=False):
    dt = datetime.date.fromisoformat(d[:10])
    return dt.strftime("%b %Y") if short else f"{dt.day} {dt.strftime('%B %Y')}"


def page(path, title, body, desc, depth=0, og=None, nav_here=None, map_lib=False):
    r = up(depth)
    if path == "404.html":
        r = "/"  # GitHub Pages serves this page at any missing path: links must not be relative
    canon = SITE + "/" + (path[:-10] if path.endswith("index.html") else path)
    og_tag = f'<meta property="og:image" content="{SITE}/{og}">' if og else ""
    maplib = f'<link rel="stylesheet" href="{r}assets/leaflet/leaflet.css"><script defer src="{r}assets/leaflet/leaflet.js"></script>' if map_lib else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
{og_tag}
<meta name="theme-color" content="#1f3b4d">
<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%20100%20100'%3E%3Ctext%20y='.9em'%20font-size='90'%3E%F0%9F%A7%AD%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="{r}assets/site.css">
{maplib}
<script defer src="{r}assets/site.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
<a class="brand" href="{r or './'}">Our travels</a>
<nav aria-label="Main"><a href="{r}#journeys">Journeys</a><a href="{r}#map">Map</a></nav>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<p>Travel journals of Emma, Izumi and the boys, 2009 to today. Words by Emma unless noted.</p>
<p>A family site by <a href="https://izutech.fr/">IzuTech</a>.</p>
</div></footer>
</body>
</html>
"""


def write(path, text):
    full = os.path.join(DOCS, *path.split("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def photo(rel, depth, alt="", caption="", cls=""):
    """Thumbnail that opens the full photo in the viewer."""
    t = thumb(rel)
    w, h = dims(t)
    r = up(depth)
    return (f'<a class="ph {cls}" href="{r}{rel}" data-caption="{e(caption)}">'
            f'<img src="{r}{t}" alt="{e(alt)}" loading="lazy" decoding="async" width="{w}" height="{h}"></a>')


def gallery(rels, depth, alt="", caps=None, scoped=True):
    if not rels:
        return ""
    caps = caps or [""] * len(rels)
    cls = "g1" if len(rels) == 1 else ("g2" if len(rels) == 2 else "gn")
    return f'<div class="gal {cls}"{" data-gallery" if scoped else ""}>' + "".join(photo(x, depth, alt, c) for x, c in zip(rels, caps)) + "</div>"


def yt(vid, label="Video"):
    return (f'<div class="video"><button type="button" class="yt" data-id="{e(vid)}" aria-label="Play video: {e(label)}" '
            f'style="background-image:url(https://i.ytimg.com/vi/{e(vid)}/hqdefault.jpg)"><span aria-hidden="true">▶</span></button>'
            f'<p class="vnote">Plays from YouTube</p></div>')


def inline_md(s):
    s = e(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", s)
    return s


def paras(text):
    out = []
    for p in re.split(r"\n\s*\n", text.strip()):
        p = p.strip().strip("-").strip()
        if not p:
            continue
        if re.fullmatch(r"[—–-]{3,}", p):
            out.append("<hr>")
            continue
        out.append("<p>" + inline_md(p).replace("\n", "<br>") + "</p>")
    return "\n".join(out)


def map_block(routes, label, height="clamp(280px,48vh,520px)"):
    data = json.dumps({"routes": routes}, ensure_ascii=False)
    return f'<div class="map" id="map" role="region" aria-label="{e(label)}" style="height:{height}"><script type="application/json">{data}</script></div>'


# ------------------------------------------------------------------ Zillions of Adventures (WordPress)
def load_zillions():
    folder = os.path.join(ROOT, "content", "zillions")
    posts = []
    for f in os.listdir(folder):
        head, _, body = open(os.path.join(folder, f), encoding="utf-8").read().partition("\n---\n")
        meta = dict(l.split(": ", 1) for l in head.splitlines() if ": " in l)
        posts.append({"slug": f[:-3], "date": meta["date"], "title": meta["title"], "cover": meta.get("cover", ""), "body": body})
    return sorted(posts, key=lambda p: p["date"])


def zpath(token):
    return "media/zillions/" + token.lstrip("@")


def render_zillions_body(body, depth, title):
    out, buf_imgs, buf_caps, text = [], [], [], []

    def flush_text():
        if text:
            out.append(paras("\n".join(text)))
            text.clear()

    def flush_imgs():
        if buf_imgs:
            out.append(gallery(buf_imgs[:], depth, title, buf_caps[:]))
            buf_imgs.clear(); buf_caps.clear()

    for line in body.splitlines():
        m = re.fullmatch(r"\s*-?\s*!\[(.*)\]\((@[^)]+)\)\s*", line)
        v = re.fullmatch(r"\s*\[\[VIDEO (\S+)\]\]\s*", line)
        if m:
            flush_text(); buf_imgs.append(zpath(m.group(2))); buf_caps.append(m.group(1))
        elif v:
            flush_text(); flush_imgs(); out.append(yt(v.group(1), title))
        elif not line.strip():
            if buf_imgs:
                continue
            text.append("")
        else:
            flush_imgs(); text.append(line)
    flush_text(); flush_imgs()
    return "\n".join(out)


def build_zillions(posts):
    base = "zillions-of-adventures"
    for i, p in enumerate(posts):
        prev_p, next_p = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        cover = zpath(p["cover"]) if p["cover"] else None
        hero = f'<div class="post-hero">{photo(cover, 1, p["title"])}</div>' if cover and p["cover"] not in p["body"] else ""
        nav = pn_nav(prev_p and (prev_p["slug"] + ".html", prev_p["title"]), next_p and (next_p["slug"] + ".html", next_p["title"]))
        body = f"""<article class="post wrap-narrow">
<p class="crumbs"><a href="./">Zillions of Adventures</a> · {fdate(p['date'])}</p>
<h1>{e(p['title'])}</h1>
{hero}
<div class="prose">{render_zillions_body(p['body'], 1, p['title'])}</div>
{nav}
</article>"""
        first = re.sub(r"!\[.*?\]\(.*?\)|\[\[.*?\]\]", "", p["body"]).strip()
        write(f"{base}/{p['slug']}.html", page(f"{base}/{p['slug']}.html", f"{p['title']} · Zillions of Adventures", body, first[:155], 1, thumb(cover) if cover else None))
    cards = "".join(post_card(f"{p['slug']}.html", p["title"], fdate(p["date"]), zpath(p["cover"]) if p["cover"] else None, 1) for p in posts)
    body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">All journeys</a></p>
<h1>Zillions of Adventures</h1>
<p class="lead">Izumi, Emma, three boys, a dog and a cat. Six months of backpacking through Thailand, Vietnam, Malaysia, New Zealand and Japan, then life on the road in a campervan across Europe. October 2018 to February 2021.</p>
</section>
<section class="wrap"><ol class="cards">{cards}</ol></section>"""
    write(f"{base}/index.html", page(f"{base}/index.html", "Zillions of Adventures, 2018–2021", body,
                                     "Family travel blog: backpacking in Southeast Asia, New Zealand and Japan, then van life across Europe.", 1,
                                     thumb(zpath(posts[0]["cover"])) if posts[0]["cover"] else None))
    return {"href": f"{base}/", "title": "Zillions of Adventures", "when": "Oct 2018 – Feb 2021",
            "sort": "2018-10-27", "blurb": "Backpacking Southeast Asia, New Zealand and Japan, then van life in Europe.",
            "cover": zpath(posts[-1]["cover"]), "count": f"{len(posts)} stories"}


def post_card(href, title, when, cover, depth):
    img = ""
    if cover:
        t = thumb(cover)
        w, h = dims(t)
        img = f'<img src="{up(depth)}{t}" alt="" loading="lazy" decoding="async" width="{w}" height="{h}">'
    else:
        img = '<div class="noimg" aria-hidden="true"></div>'
    return f'<li class="card"><a href="{href}">{img}<div class="card-b"><p class="when">{e(when)}</p><h2>{e(title)}</h2></div></a></li>'


def pn_nav(prev_t, next_t):
    a = f'<a href="{prev_t[0]}" rel="prev"><span>← Previous</span>{e(prev_t[1])}</a>' if prev_t else "<span></span>"
    b = f'<a href="{next_t[0]}" rel="next" class="next"><span>Next →</span>{e(next_t[1])}</a>' if next_t else "<span></span>"
    return f'<nav class="pn" aria-label="More stories">{a}{b}</nav>'


# ------------------------------------------------------------------ Nepal & India 2009-2010 (over-blog)
INDIA_ALBUMS = {
    "Arrived at the Hope Centre!": ["Hope Centre"], "Love for Sale. Free for You.": ["India 2"],
    "Kashmiri Wedding": ["Kashmir Wedding"], "Night on a Houseboat": ["House Boat"], "Ladakh": ["Ladakh"],
    "In Nepal": ["Nepal 4"], "Kite fighting in Kathmandu": ["Kathmandu"],
    "From Chitwan Jungles to Golden Temple": ["Chitwan", "Golden Temple"], "Rajasthan and Gujarat": ["Rajasthan", "Gujarat", "India 7"],
    "Taj Mahal and Varanasi": ["Agra"], "Annapurna Base Camp Panorama": ["Annapurna"], "Rafting, Canyoning, and Trekking": ["Annapurna"],
    "From the top of Everest to the heart of Tokyo...(well, not quite but close!)": ["Everest", "Bridget"],
    "Life in Japan": ["Japan"], "In New York": ["New York 2010", "Central Park"], "Maki and Marlo": ["Maki"],
}


def slugify(s):
    s = s.lower().replace("’", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60]


def html_to_text(h):
    h = re.sub(r"(?is)<(script|style).*?</\1>", "", h)
    h = re.sub(r"(?i)<br\s*/?>", "\n", h)
    h = re.sub(r"(?i)</(p|div|h\d|li)>", "\n\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h))
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def build_india():
    base = "nepal-india-2009"
    posts = json.load(open(os.path.join(ROOT, "content", "india", "posts.json"), encoding="utf-8"))
    ob_path = os.path.join(ROOT, "data", "overblog.json")
    ob = json.load(open(ob_path, encoding="utf-8")) if os.path.exists(ob_path) else {"albums": [], "posts": []}
    albums = [a for a in ob["albums"] if a["images"]]
    by_title = {p["title"].strip(): p for p in posts}
    for op in ob["posts"]:
        t = op["title"].strip()
        target = by_title.get(t) or next((p for p in posts if p["title"].rstrip(".…") == t.rstrip(".…")), None)
        if target is None:
            d = datetime.datetime.strptime(op["date"][5:16], "%d %b %Y").date().isoformat()
            txt = html_to_text(op["html"]).split("Publicité")[0]  # over-blog page furniture starts at the first ad slot
            txt = re.sub(r"[ \t]+\n", "\n", txt)
            txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
            txt = txt.replace(" or you can view the videos below", "")  # old Flash videos are gone
            if not txt and "Panorama" in t:
                txt = "A panorama from Annapurna Base Camp. The photos from the trek are in the album below."
            target = {"title": t, "date": d, "body": txt}
            posts.append(target)
        target["images"] = [i["local"] for i in op.get("images", []) if not i["local"].endswith("camera.png")]  # over-blog UI icon, not a photo
        target["videos"] = [s for s in op.get("iframes", [])]
    posts.sort(key=lambda p: p["date"])
    for p in posts:
        p["slug"] = slugify(p["title"])
        keys = INDIA_ALBUMS.get(p["title"], [])
        p["albums"] = [a for a in albums if any(k.lower() in a["title"].lower() for k in keys)]
        imgs = p.get("images") or []
        p["cover"] = imgs[0] if imgs else (p["albums"][0]["images"][0] if p["albums"] else None)

    for a in albums:
        a["slug"] = slugify(a["title"])
        stories = [p for p in posts if a in p["albums"]]
        back = "".join(f'<p><a class="btn" href="../{p["slug"]}.html">← Read the story: {e(p["title"])}</a></p>' for p in stories)
        body = f"""<section class="wrap">
<p class="crumbs"><a href="../">Nepal &amp; India 2009–2010</a> · <a href="./">Photo albums</a></p>
<h1>{e(a['title'])}</h1>
<p class="lead">{len(a['images'])} photos</p>
{back}
{gallery(a['images'], 2, a['title'])}
</section>"""
        write(f"{base}/albums/{a['slug']}.html", page(f"{base}/albums/{a['slug']}.html", f"{a['title']} · Photo album", body, f"Photo album: {a['title']}", 2, thumb(a["images"][0])))
    if albums:
        cards = "".join(post_card(f"{a['slug']}.html", a["title"], f"{len(a['images'])} photos", a["images"][0], 2) for a in albums)
        write(f"{base}/albums/index.html", page(f"{base}/albums/index.html", "Photo albums · Nepal & India 2009–2010",
              f'<section class="j-head wrap"><p class="crumbs"><a href="../">Nepal &amp; India 2009–2010</a></p><h1>Photo albums</h1></section><section class="wrap"><ol class="cards">{cards}</ol></section>',
              "Photo albums from Nepal, India, Japan and New York, 2009–2010.", 2))

    for i, p in enumerate(posts):
        prev_p, next_p = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        extra = ""
        if p.get("images"):
            extra += gallery(p["images"], 1, p["title"])
        for v in p.get("videos") or []:
            m = re.search(r"(?:youtube(?:-nocookie)?\.com/embed/|youtu\.be/)([\w-]{6,})", v)
            if m:
                extra += yt(m.group(1), p["title"])
            elif "dailymotion" in v:
                extra += f'<div class="video"><iframe src="{e(v)}" title="{e(p["title"])} video" loading="lazy" allowfullscreen></iframe></div>'
        for a in p["albums"]:  # the whole album, right in the story (thumbnails load lazily)
            extra += f'<section class="album-peek" aria-label="{e(a["title"])}"><h2>{e(a["title"])} <small>· {len(a["images"])} photos</small></h2>{gallery(a["images"], 1, a["title"])}</section>'
        nav = pn_nav(prev_p and (prev_p["slug"] + ".html", prev_p["title"]), next_p and (next_p["slug"] + ".html", next_p["title"]))
        body = f"""<article class="post wrap-narrow">
<p class="crumbs"><a href="./">Nepal &amp; India 2009–2010</a> · {fdate(p['date'])}</p>
<h1>{e(p['title'])}</h1>
<div class="prose">{paras(p['body'])}</div>
{extra}
{nav}
</article>"""
        write(f"{base}/{p['slug']}.html", page(f"{base}/{p['slug']}.html", f"{p['title']} · Nepal & India 2009–2010", body, p["body"][:155], 1, thumb(p["cover"]) if p["cover"] else None))

    cards = "".join(post_card(f"{p['slug']}.html", p["title"], fdate(p["date"]), p["cover"], 1) for p in posts)
    alb = f'<p><a class="btn" href="albums/">Browse all {len(albums)} photo albums</a></p>' if albums else ""
    body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">All journeys</a></p>
<h1>Nepal &amp; India, then Japan and New York</h1>
<p class="lead">Emma and Izumi’s first big trip together: a month volunteering at the Hope Disability Centre in Kashmir, Ladakh, Rajasthan and Varanasi, treks in Nepal up to Everest, a winter in Japan, then a new life in New York. July 2009 to October 2010.</p>
{alb}
</section>
<section class="wrap"><ol class="cards">{cards}</ol></section>"""
    cover = next((p["cover"] for p in posts if p["cover"]), None)
    write(f"{base}/index.html", page(f"{base}/index.html", "Nepal & India, Japan and New York, 2009–2010", body,
                                     "Travel journal from Kashmir, Ladakh, Rajasthan, Nepal, Japan and New York, 2009–2010.", 1, thumb(cover) if cover else None))
    return {"href": f"{base}/", "title": "Nepal & India, Japan and New York", "when": "Jul 2009 – Oct 2010", "sort": "2009-07-24",
            "blurb": "Volunteering in Kashmir, Himalayan treks, a Japanese winter, then New York.", "cover": cover,
            "count": f"{len(posts)} stories" + (f", {sum(len(a['images']) for a in albums)} photos" if albums else "")}


# ------------------------------------------------------------------ Polarsteps trips
TRIP_INTROS = {
    3804445: "From home near Toulouse through the Alps and Italy, a lockdown winter on the beaches of the Peloponnese, then Bulgaria’s ski slopes and the Balkans.",
    4001494: "A summer criss-crossing France in the van.",
    4403360: "A short All Saints’ holiday trip to Spain.",
    12350409: "Summer in Japan and Malaysia.",
    22559906: "A week in Croatia and Bosnia and Herzegovina.",
}
TRIP_TITLES = {3804445: "Greece and the Balkans", 4001494: "France, summer 2021", 4403360: "Spain, All Saints’ 2021",
               12350409: "Japan and Malaysia", 22559906: "Croatia and Bosnia"}


def build_trips():
    folder = os.path.join(ROOT, "data", "polarsteps")
    out, routes = [], []
    if not os.path.isdir(folder):
        return out, routes
    for n, f in enumerate(sorted(os.listdir(folder))):
        t = json.load(open(os.path.join(folder, f), encoding="utf-8"))
        tid = t["id"]
        title = TRIP_TITLES.get(tid, t["name"])
        slug = f"trips/{slugify(title)}"
        color = ROUTE_COLORS[n % len(ROUTE_COLORS)]
        steps = [s for s in t["steps"] if s.get("lat") is not None]
        pts = []
        sections = []
        for k, s in enumerate(t["steps"]):
            name = s["name"] if s["name"] and s["name"] not in ("Unknown Step Name", "Somewhere in the world") else (s["place"] or "On the way")
            sid = f"s{k + 1}"
            if s.get("lat") is not None:
                pts.append([round(s["lat"], 4), round(s["lon"], 4), name, f"#{sid}"])
            photos = [m for m in s["media"] if not m["video"]]
            vids = [m for m in s["media"] if m["video"] and os.path.exists(os.path.join(DOCS, *m["src"].split("/")))]
            vids_html = "".join(f'<video controls preload="none" playsinline {"poster=" + chr(34) + "../" + v["poster"] + chr(34) if v.get("poster") else ""}><source src="../{v["src"]}" type="video/mp4"></video>' for v in vids)
            where = ", ".join(x for x in [s.get("country") or ""] if x)
            sections.append(f"""<section class="step" id="{sid}">
<header><p class="when">{fdate(s['date'])}{' · ' + e(where) if where else ''}</p><h2>{e(name)}</h2></header>
{paras(s['text']) if s['text'] else ''}
{gallery([m['src'] for m in photos], 1, name, [(name + ' · ' + fdate(s['date'])) + (' · ' + m['caption'] if m.get('caption') else '') for m in photos], scoped=False)}
{('<div class="videos">' + vids_html + '</div>') if vids else ''}
</section>""")
        routes.append({"color": color, "points": [[p[0], p[1], p[2], f"{slug}.html{p[3]}"] for p in pts]})
        nphotos = sum(1 for s in t["steps"] for m in s["media"] if not m["video"])
        stops = "".join(f'<li><a href="#s{k + 1}">{e(p[2])}</a> <span>{fdate(t["steps"][k]["date"], True)}</span></li>' for k, p in enumerate([[0, 0, (st["name"] if st["name"] and st["name"] not in ("Unknown Step Name", "Somewhere in the world") else (st["place"] or "On the way"))] for st in t["steps"]]))
        start, end = t["start"][:10], t["end"][:10]
        km = f" · {round(t['km']):,} km".replace(",", " ") if t.get("km") else ""
        body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">All journeys</a></p>
<h1>{e(title)}</h1>
<p class="when">{fdate(start)} – {fdate(end)} · {len(t['steps'])} stops · {nphotos} photos{km}</p>
<p class="lead">{e(TRIP_INTROS.get(tid, t.get('summary') or ''))}</p>
</section>
<div class="wrap">{map_block([{'color': color, 'points': pts}], 'Map of the route: ' + title)}</div>
<div class="wrap-narrow trip-tools">
{('<button type="button" class="btn slideshow">View all ' + str(nphotos) + ' photos</button>') if nphotos else ''}
<details class="stops"><summary>All {len(t['steps'])} stops</summary><ol>{stops}</ol></details>
</div>
<div class="timeline wrap-narrow" data-gallery>{''.join(sections)}</div>"""
        write(f"{slug}.html", page(f"{slug}.html", f"{title} · Our travels", body, TRIP_INTROS.get(tid, title), 1,
                                   thumb(t["cover"]) if t.get("cover") else None, map_lib=True))
        out.append({"href": f"{slug}.html", "title": title, "when": fdate(start, True) if fdate(start, True) == fdate(end, True) else f"{fdate(start, True)} – {fdate(end, True)}", "sort": start,
                    "blurb": TRIP_INTROS.get(tid, ""), "cover": t.get("cover"), "count": f"{len(t['steps'])} stops, {nphotos} photos"})
    return out, routes


# ------------------------------------------------------------------ photo albums (from shared Google Photos albums)
def build_albums():
    """data/albums.json lists journeys made only of photos: one page each, with a short text and a gallery."""
    cfg = os.path.join(ROOT, "data", "albums.json")
    out = []
    if not os.path.exists(cfg):
        return out
    for a in json.load(open(cfg, encoding="utf-8")):
        photos = json.load(open(os.path.join(ROOT, "data", a["data"]), encoding="utf-8"))["photos"]
        if a.get("pick"):
            photos = [photos[i - 1] for i in a["pick"]]
        photos = [p for p in photos if exists(p["src"])]
        slug = f"trips/{a['slug']}"
        body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">All journeys</a></p>
<h1>{e(a['title'])}</h1>
<p class="when">{e(a['when'])} · {len(photos)} photos</p>
<p class="lead">{e(a['blurb'])}</p>
</section>
<div class="wrap-narrow trip-tools"><button type="button" class="btn slideshow">View all {len(photos)} photos</button></div>
<div class="timeline wrap-narrow" data-gallery><section class="step">
{paras(a['text']) if a.get('text') else ''}
{gallery([p['src'] for p in photos], 1, a['title'], [a['title'] + ' · ' + a['when']] * len(photos), scoped=False)}
</section></div>"""
        write(f"{slug}.html", page(f"{slug}.html", f"{a['title']} · Our travels", body, a["blurb"], 1, thumb(a["cover"])))
        out.append({"href": f"{slug}.html", "title": a["title"], "when": a["when"], "sort": a["sort"],
                    "blurb": a["blurb"], "cover": a["cover"], "count": f"{len(photos)} photos"})
    return out


# ------------------------------------------------------------------ home
def build_home(journeys, routes):
    journeys.sort(key=lambda j: j["sort"], reverse=True)
    cards = ""
    for j in journeys:
        img = ""
        if j.get("cover"):
            t = thumb(j["cover"], 900)
            w, h = dims(t)
            img = f'<img src="{t}" alt="" loading="lazy" decoding="async" width="{w}" height="{h}">'
        else:
            img = '<div class="noimg" aria-hidden="true"></div>'
        cards += f"""<li class="jcard"><a href="{j['href']}">{img}<div class="card-b">
<p class="when">{e(j['when'])} · {e(j['count'])}</p><h2>{e(j['title'])}</h2><p>{e(j['blurb'])}</p></div></a></li>"""
    m = map_block(routes, "Map of all journeys", "clamp(300px,55vh,560px)") if routes else ""
    hero_img = next((j["cover"] for j in journeys if j.get("cover")), None)
    body = f"""<section class="hero wrap">
<h1>Our travels</h1>
<p class="lead">Emma, Izumi and our three boys: backpacks, a campervan, and a few too many photos. Our travel journals from 2009 to today, all in one place.</p>
</section>
<section class="wrap" id="journeys" aria-labelledby="j-t"><h2 id="j-t" class="sec">Journeys</h2><ol class="jcards">{cards}</ol></section>
{('<section class="wrap" aria-labelledby="m-t"><h2 id="m-t" class="sec">Map</h2>' + m + '</section>') if m else ''}"""
    write("index.html", page("index.html", "Our travels · Emma, Izumi and the boys", body,
                             "Family travel journals: Nepal and India, Southeast Asia, New Zealand, Japan and van life in Europe.", 0,
                             thumb(hero_img, 900) if hero_img else None, map_lib=bool(routes)))
    write("404.html", page("404.html", "Page not found · Our travels", '<section class="hero wrap"><h1>Page not found</h1><p><a href="/">Back to all journeys</a></p></section>', "Page not found", 0))


def main():
    os.makedirs(DOCS, exist_ok=True)
    assets = os.path.join(DOCS, "assets")
    os.makedirs(assets, exist_ok=True)
    for f in ("site.css", "site.js"):
        shutil.copy(os.path.join(ROOT, "tools", "static", f), os.path.join(assets, f))
    shutil.copytree(os.path.join(ROOT, "tools", "static", "leaflet"), os.path.join(assets, "leaflet"), dirs_exist_ok=True)
    journeys = [build_zillions(load_zillions()), build_india()]
    trips, routes = build_trips()
    journeys += trips + build_albums()
    build_home(journeys, routes)
    pages = []
    for d, _, fs in os.walk(DOCS):
        for f in fs:
            if f.endswith(".html") and f != "404.html":
                rel = os.path.relpath(os.path.join(d, f), DOCS).replace(os.sep, "/")
                pages.append(SITE + "/" + (rel[:-10] if rel.endswith("index.html") else rel))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
          "".join(f"<url><loc>{u}</loc></url>" for u in sorted(pages)) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    print(f"Built {len(pages)} pages, {len(journeys)} journeys")


if __name__ == "__main__":
    main()
