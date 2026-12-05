"""Download every photo used by travels.izutech.fr so the site no longer depends on the old blogs.

Run once from the repo root on a machine that can reach the old hosts:
    python tools/fetch_media.py
Standard library only. Safe to re-run: files already downloaded are skipped.

Sources:
  * WordPress.com blog "Zillions of Adventures" (photos referenced in content/zillions/*.md)
  * Polarsteps trips (full trip data + every photo and video)
  * over-blog "Emma et Izumi 2009-2010" (every photo album + the posts' own HTML)
"""
import json, os, re, sys, time, html, urllib.request, urllib.parse
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(ROOT, "docs", "media")
DATA = os.path.join(ROOT, "data")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"}
POLARSTEPS_TRIPS = [3804445, 4001494, 4403360, 12350409, 22559906]
WP = "https://millionsofadventures.wordpress.com/wp-content/uploads/"
OB = "https://emmaizumi.over-blog.com"
MAX_VIDEO = 80 * 1024 * 1024
errors = []
count = {"new": 0, "skip": 0}


def get(url, binary=False, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                return data if binary else data.decode("utf-8", "replace")
        except Exception as e:  # noqa
            if i == tries - 1:
                raise
            time.sleep(2 + 3 * i)


def download(url, dest, max_bytes=None):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        count["skip"] += 1
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    try:
        data = get(url, binary=True)
        if max_bytes and len(data) > max_bytes:
            errors.append(f"too big, skipped: {url}")
            return False
        with open(dest + ".part", "wb") as f:
            f.write(data)
        os.replace(dest + ".part", dest)
        count["new"] += 1
        if count["new"] % 25 == 0:
            print(f"  ... {count['new']} files downloaded")
        return True
    except Exception as e:
        errors.append(f"{url} -> {e}")
        return False


def safe(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")


# ---------------------------------------------------------------- WordPress
def fetch_wordpress():
    print("WordPress photos (Zillions of Adventures)")
    folder = os.path.join(ROOT, "content", "zillions")
    paths = set()
    for f in os.listdir(folder):
        t = open(os.path.join(folder, f), encoding="utf-8").read()
        paths.update(re.findall(r"@(\d{4}/\d{2}/[^)\s|]+)", t))
    for p in sorted(paths):
        dest = os.path.join(MEDIA, "zillions", p.replace("/", os.sep))
        if not download(WP + p + "?w=1600", dest):
            download(WP + p, dest)
    print(f"  {len(paths)} photos referenced")


# ---------------------------------------------------------------- Polarsteps
def fetch_polarsteps():
    print("Polarsteps trips")
    os.makedirs(os.path.join(DATA, "polarsteps"), exist_ok=True)
    for tid in POLARSTEPS_TRIPS:
        try:
            raw = json.loads(get(f"https://api.polarsteps.com/trips/{tid}?polarsteps_api_version=62"))
        except Exception as e:
            errors.append(f"Polarsteps trip {tid}: {e}")
            continue
        steps = raw.get("all_steps") or raw.get("steps") or []
        trip = {
            "id": tid, "name": (raw.get("name") or "").strip(), "summary": raw.get("summary") or "",
            "start": raw.get("start_date"), "end": raw.get("end_date"), "km": raw.get("total_km"),
            "cover": None, "steps": [],
        }
        for s in sorted(steps, key=lambda s: s.get("start_time") or ""):
            loc = s.get("location") or {}
            step = {
                "id": s.get("id"), "date": s.get("start_time"), "name": s.get("display_name") or s.get("name") or "",
                "place": loc.get("name") or loc.get("locality") or "", "country": loc.get("detail") or loc.get("country") or "",
                "cc": loc.get("country_code") or "", "lat": loc.get("lat"), "lon": loc.get("lon"),
                "text": s.get("description") or "", "media": [],
            }
            for m in sorted(s.get("media") or [], key=lambda m: m.get("order") or 0):
                is_video = m.get("type") == 1
                url = m.get("path") if is_video else (m.get("large_thumbnail_path") or m.get("path"))
                if not url:
                    continue
                name = safe(os.path.basename(urllib.parse.urlparse(url).path))
                rel = f"polarsteps/{tid}/{name}"
                ok = download(url, os.path.join(MEDIA, *rel.split("/")), MAX_VIDEO if is_video else None)
                if not ok and not is_video and m.get("path") and m.get("path") != url:
                    ok = download(m["path"], os.path.join(MEDIA, *rel.split("/")))
                if not ok:
                    continue
                item = {"src": "media/" + rel, "video": is_video, "caption": m.get("description") or ""}
                if is_video and m.get("large_thumbnail_path"):
                    pn = safe(os.path.basename(urllib.parse.urlparse(m["large_thumbnail_path"]).path))
                    prel = f"polarsteps/{tid}/poster-{pn}"
                    if download(m["large_thumbnail_path"], os.path.join(MEDIA, *prel.split("/"))):
                        item["poster"] = "media/" + prel
                step["media"].append(item)
            trip["steps"].append(step)
        firsts = [m["src"] for st in trip["steps"] for m in st["media"] if not m["video"]]
        trip["cover"] = firsts[0] if firsts else None
        with open(os.path.join(DATA, "polarsteps", f"{tid}.json"), "w", encoding="utf-8") as f:
            json.dump(trip, f, ensure_ascii=False, indent=1)
        print(f"  {trip['name']}: {len(trip['steps'])} steps, {sum(len(s['media']) for s in trip['steps'])} media")


# ---------------------------------------------------------------- over-blog
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img":
            self.imgs.append(a.get("data-src") or a.get("src") or "")


def parse(page):
    p = Links()
    p.feed(page)
    return p


def ob_image_name(url):
    m = re.search(r"idata%2F\d+%2F(.+)$", url)
    return safe(urllib.parse.unquote(m.group(1)).replace("/", "_")) if m else safe(os.path.basename(urllib.parse.urlparse(url).path))


def fetch_overblog():
    print("over-blog albums and posts")
    seen_pages, albums = set(), {}
    queue = [OB + "/"] + [f"{OB}/page/{i}" for i in range(2, 6)]
    while queue:
        u = queue.pop(0)
        if u in seen_pages:
            continue
        seen_pages.add(u)
        try:
            page = get(u)
        except Exception as e:
            errors.append(f"{u}: {e}")
            continue
        for href in parse(page).links:
            full = urllib.parse.urljoin(u, href).split("#")[0]
            if re.search(r"/album-\d+\.html$", full) and full not in albums:
                albums[full] = None
    result = []
    try:  # keep titles already known (over-blog pages don't always expose them cleanly)
        with open(os.path.join(DATA, "overblog.json"), encoding="utf-8") as f:
            known = {a["id"]: a["title"] for a in json.load(f)["albums"] if a["title"] != "Album"}
    except Exception:
        known = {}
    for aurl in albums:
        try:
            page = get(aurl)
        except Exception as e:
            errors.append(f"{aurl}: {e}")
            continue
        m = re.search(r'<meta property="og:title" content="([^"]+)"', page) or re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S) \
            or re.search(r"<title>(.*?)</title>", page, re.S)
        title = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        title = re.sub(r"^Album\s*-\s*", "", title).split(" - ")[0].strip()
        pages, imgs = [aurl], []
        for href in parse(page).links:  # album pagination, if any
            full = urllib.parse.urljoin(aurl, href)
            if full.startswith(aurl.replace(".html", "")) and full not in pages and "page" in full:
                pages.append(full)
        for i, pu in enumerate(pages):
            pg = page if i == 0 else get(pu)
            for src in parse(pg).imgs:
                if "image.over-blog.com" in src and "idata" in src and src not in imgs:
                    imgs.append(src)
        slug = safe(re.search(r"album-(\d+)", aurl).group(0))
        title = known.get(slug, title)
        local = []
        for src in imgs:
            rel = f"overblog/{slug}/{ob_image_name(src)}"
            if download(src, os.path.join(MEDIA, *rel.split("/"))):
                local.append("media/" + rel)
        result.append({"id": slug, "title": title, "url": aurl, "images": local})
        print(f"  album {title}: {len(local)} photos")
    # posts: keep each post's own HTML so the build can pick up embedded photos/videos and missing texts
    posts = []
    try:
        rss = get(OB + "/rss")
        for item in re.findall(r"<item>(.*?)</item>", rss, re.S):
            def tag(name):
                m = re.search(rf"<{name}>(.*?)</{name}>", item, re.S)
                return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1))).strip() if m else ""
            title, link, date = tag("title"), tag("link"), tag("pubDate")
            page = get(link)
            m = re.search(r'<div class="ob-sections">(.*?)<div class="ob-(?:footer|comment)', page, re.S) or \
                re.search(r'<div class="ob-section ob-section-html">(.*?)<div class="ob-share', page, re.S) or \
                re.search(r'(<div class="ob-text[^"]*">.*?)</article>', page, re.S) or re.search(r"<article.*?</article>", page, re.S)
            body = m.group(1) if m and m.groups() else (m.group(0) if m else "")
            local = []
            for src in parse(body).imgs:
                if "image.over-blog.com" in src or "idata.over-blog" in src or "img.over-blog" in src:
                    rel = f"overblog/posts/{ob_image_name(src)}"
                    if download(src, os.path.join(MEDIA, *rel.split("/"))):
                        local.append({"remote": src, "local": "media/" + rel})
            iframes = re.findall(r'<iframe[^>]+src="([^"]+)"', body)
            posts.append({"title": title, "link": link, "date": date, "html": body, "images": local, "iframes": iframes})
    except Exception as e:
        errors.append(f"over-blog posts: {e}")
    with open(os.path.join(DATA, "overblog.json"), "w", encoding="utf-8") as f:
        json.dump({"albums": result, "posts": posts}, f, ensure_ascii=False, indent=1)
    print(f"  {len(result)} albums, {len(posts)} posts")


if __name__ == "__main__":
    which = sys.argv[1:] or ["wordpress", "polarsteps", "overblog"]
    if "wordpress" in which: fetch_wordpress()
    if "polarsteps" in which: fetch_polarsteps()
    if "overblog" in which: fetch_overblog()
    print(f"\nDone: {count['new']} downloaded, {count['skip']} already there, {len(errors)} problems")
    if errors:
        with open(os.path.join(DATA, "fetch-errors.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(errors))
        print("See data/fetch-errors.txt")
