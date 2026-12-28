"""Build travels.izutech.fr into docs/.  python tools/build.py

Reads content/ (blog texts) and data/ (written by tools/fetch_media.py), uses photos in docs/media/.
Makes small thumbnails in docs/media/_t/ when Pillow is installed.

Languages: English at the root, French in docs/fr/, Japanese in docs/ja/ (photos are shared).
Each English build writes the texts to translate to i18n/en/<doc>.txt (segments separated by a line "%%").
i18n/fr/<doc>.txt and i18n/ja/<doc>.txt hold the translations, segment by segment, in the same order:
"=" keeps the English segment as is, "<drop>" leaves the paragraph out. A missing file, or one with
another number of segments, falls back to English (the build prints a warning).
"""
import os, re, json, html, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
SITE = "https://travels.izutech.fr"
e = html.escape
ROUTE_COLORS = ["#c2552d", "#2f7d6d", "#3d63a8", "#9a4fb0", "#b8860b", "#d0435b"]
I18N = os.path.join(ROOT, "i18n")
LANGS = ["en", "fr", "ja"]
LANG_LABELS = {"en": ("EN", "English"), "fr": ("FR", "Français"), "ja": ("日本語", "日本語")}
LANG = "en"
WARNINGS = []

UI = {
    "skip": {"en": "Skip to content", "fr": "Aller au contenu", "ja": "本文へ移動"},
    "site": {"en": "Our travels", "fr": "Nos voyages", "ja": "家族の旅"},
    "journeys": {"en": "Journeys", "fr": "Voyages", "ja": "旅の記録"},
    "map": {"en": "Map", "fr": "Carte", "ja": "地図"},
    "main_nav": {"en": "Main", "fr": "Menu principal", "ja": "メインメニュー"},
    "lang_nav": {"en": "Language", "fr": "Langue", "ja": "言語"},
    "foot1": {"en": "Travel journals of Emma, Izumi and the boys, 2006 to today. Words by Emma unless noted.",
              "fr": "Les carnets de voyage d’Emma, d’Izumi et des garçons, de 2006 à aujourd’hui. Textes d’Emma sauf mention contraire.",
              "ja": "エマ、泉、そして息子たちの旅日記（2006年〜現在）。特に記載のない文章はエマによるものです。"},
    "foot2": {"en": "Izumi, in Pau · <a href=\"mailto:contact@izutech.fr\">Write to me</a> · <a href=\"https://recipe.izutech.fr/en/\">My recipes</a> · <a href=\"https://inspirations.izutech.fr/en.html\">What helped me</a> · <a href=\"https://izutech.fr/?lang=en\">izutech.fr</a>",
              "fr": "Izumi, à Pau · <a href=\"mailto:contact@izutech.fr\">M’écrire</a> · <a href=\"https://recipe.izutech.fr/\">Mes recettes</a> · <a href=\"https://inspirations.izutech.fr/\">Ce qui m’a aidé</a> · <a href=\"https://izutech.fr/\">izutech.fr</a>",
              "ja": "Izumi（フランス・ポー在住） · <a href=\"mailto:contact@izutech.fr\">メールを送る</a> · <a href=\"https://recipe.izutech.fr/ja/\">レシピ</a> · <a href=\"https://inspirations.izutech.fr/ja.html\">助けになったもの</a> · <a href=\"https://izutech.fr/?lang=ja\">izutech.fr</a>"},
    "home_sec": {"en": "Where we’ve lived", "fr": "Où nous avons vécu", "ja": "暮らしてきた町"},
    "start_here": {"en": "Start here", "fr": "Par où commencer", "ja": "まずはここから"},
    "start_note": {"en": "Four of our favourite stories.", "fr": "Quatre de nos récits préférés.", "ja": "お気に入りの記事を4つ。"},
    "more_places": {"en": "More places", "fr": "Autres lieux", "ja": "ほかの場所"},
    "by_country": {"en": "Find a country", "fr": "Trouver un pays", "ja": "国から探す"},
    "newest": {"en": "Newest first.", "fr": "Du plus récent au plus ancien.", "ja": "新しい順に並んでいます。"},
    "tr_note": {"en": "", "fr": "Les textes ont été traduits de l’anglais.", "ja": "文章は英語から翻訳しています。"},
    "prev": {"en": "← Previous", "fr": "← Précédent", "ja": "← 前へ"},
    "next": {"en": "Next →", "fr": "Suivant →", "ja": "次へ →"},
    "more_stories": {"en": "More stories", "fr": "Autres récits", "ja": "ほかの記事"},
    "all_journeys": {"en": "All journeys", "fr": "Tous les voyages", "ja": "すべての旅"},
    "albums": {"en": "Photo albums", "fr": "Albums photo", "ja": "フォトアルバム"},
    "album": {"en": "Photo album", "fr": "Album photo", "ja": "フォトアルバム"},
    "album_desc": {"en": "Photo album: {t}", "fr": "Album photo : {t}", "ja": "フォトアルバム：{t}"},
    "read_story": {"en": "← Read the story: {t}", "fr": "← Lire le récit : {t}", "ja": "← 記事を読む：{t}"},
    "browse_albums": {"en": "Browse all {n} photo albums", "fr": "Voir les {n} albums photo", "ja": "フォトアルバム全{n}冊を見る"},
    "n_photos": {"en": "{n} photos", "fr": "{n} photos", "ja": "写真{n}枚"},
    "n_stories": {"en": "{n} stories", "fr": "{n} récits", "ja": "記事{n}本"},
    "n_stops": {"en": "{n} stops", "fr": "{n} étapes", "ja": "{n}か所"},
    "view_all": {"en": "View all {n} photos", "fr": "Voir les {n} photos", "ja": "写真{n}枚をすべて見る"},
    "all_stops": {"en": "All {n} stops", "fr": "Les {n} étapes", "ja": "立ち寄った{n}か所"},
    "route_map": {"en": "Map of the route: {t}", "fr": "Carte de l’itinéraire : {t}", "ja": "ルートの地図：{t}"},
    "all_map": {"en": "Map of all journeys", "fr": "Carte de tous les voyages", "ja": "すべての旅の地図"},
    "yt_from": {"en": "Plays from YouTube", "fr": "Lecture depuis YouTube", "ja": "YouTube で再生されます"},
    "yt_play": {"en": "Play video: {t}", "fr": "Lire la vidéo : {t}", "ja": "動画を再生：{t}"},
    "video": {"en": "{t} video", "fr": "Vidéo : {t}", "ja": "動画：{t}"},
    "on_the_way": {"en": "On the way", "fr": "En route", "ja": "移動中"},
    "not_found": {"en": "Page not found", "fr": "Page introuvable", "ja": "ページが見つかりません"},
    "back_home": {"en": "Back to all journeys", "fr": "Retour à tous les voyages", "ja": "すべての旅に戻る"},
    "home_title": {"en": "Our travels · Emma, Izumi and the boys", "fr": "Nos voyages · Emma, Izumi et les garçons", "ja": "家族の旅 · エマ、泉と息子たち"},
    "home_lead": {"en": "Emma, Izumi and our three boys: backpacks, a campervan, and a few too many photos. Our travel journals from 2006 to today, all in one place.",
                  "fr": "Emma, Izumi et nos trois garçons : des sacs à dos, un camping-car et un peu trop de photos. Nos carnets de voyage de 2006 à aujourd’hui, réunis au même endroit.",
                  "ja": "エマと泉、そして3人の息子たち。バックパックとキャンピングカー、そして少し多すぎる写真。2006年から今までの旅日記を、ひとつにまとめました。"},
    "home_desc": {"en": "Family travel journals: Nepal and India, Southeast Asia, New Zealand, Japan and van life in Europe.",
                  "fr": "Carnets de voyage en famille : Népal et Inde, Asie du Sud-Est, Nouvelle-Zélande, Japon et vie en camping-car en Europe.",
                  "ja": "家族の旅日記：ネパールとインド、東南アジア、ニュージーランド、日本、そしてキャンピングカーでのヨーロッパ暮らし。"},
    "z_title": {"en": "Zillions of Adventures", "fr": "Zillions of Adventures", "ja": "Zillions of Adventures（冒険いっぱいの旅）"},
    "z_when": {"en": "Oct 2018 – Feb 2021", "fr": "oct. 2018 – févr. 2021", "ja": "2018年10月〜2021年2月"},
    "z_blurb": {"en": "Backpacking Southeast Asia, New Zealand and Japan, then van life in Europe.",
                "fr": "Sac au dos en Asie du Sud-Est, en Nouvelle-Zélande et au Japon, puis la vie en camping-car en Europe.",
                "ja": "東南アジア、ニュージーランド、日本をバックパックで旅し、その後はキャンピングカーでヨーロッパを巡りました。"},
    "z_lead": {"en": "Izumi, Emma, three boys, a dog and a cat. Six months of backpacking through Thailand, Vietnam, Malaysia, New Zealand and Japan, then life on the road in a campervan across Europe. October 2018 to February 2021.",
               "fr": "Izumi, Emma, trois garçons, un chien et un chat. Six mois sac au dos en Thaïlande, au Vietnam, en Malaisie, en Nouvelle-Zélande et au Japon, puis la vie sur la route en camping-car à travers l’Europe. D’octobre 2018 à février 2021.",
               "ja": "泉とエマ、3人の息子、犬1匹と猫1匹。タイ、ベトナム、マレーシア、ニュージーランド、日本を6か月かけてバックパックで旅し、その後はキャンピングカーでヨーロッパを巡る暮らし。2018年10月〜2021年2月。"},
    "z_index_title": {"en": "Zillions of Adventures, 2018–2021", "fr": "Zillions of Adventures, 2018–2021", "ja": "Zillions of Adventures（2018〜2021年）"},
    "z_desc": {"en": "Family travel blog: backpacking in Southeast Asia, New Zealand and Japan, then van life across Europe.",
               "fr": "Blog de voyage en famille : sac au dos en Asie du Sud-Est, en Nouvelle-Zélande et au Japon, puis la vie en camping-car à travers l’Europe.",
               "ja": "家族の旅ブログ：東南アジア、ニュージーランド、日本をバックパックで旅し、その後キャンピングカーでヨーロッパへ。"},
    "i_short": {"en": "Nepal & India 2009–2010", "fr": "Népal et Inde 2009–2010", "ja": "ネパールとインド 2009〜2010年"},
    "i_title": {"en": "Nepal & India, Japan and New York", "fr": "Népal et Inde, Japon et New York", "ja": "ネパールとインド、日本、ニューヨーク"},
    "i_h1": {"en": "Nepal & India, then Japan and New York", "fr": "Népal et Inde, puis Japon et New York", "ja": "ネパールとインド、そして日本とニューヨークへ"},
    "i_when": {"en": "Jul 2009 – Oct 2010", "fr": "juil. 2009 – oct. 2010", "ja": "2009年7月〜2010年10月"},
    "i_blurb": {"en": "Volunteering in Kashmir, Himalayan treks, a Japanese winter, then New York.",
                "fr": "Bénévolat au Cachemire, treks dans l’Himalaya, un hiver au Japon, puis New York.",
                "ja": "カシミールでのボランティア、ヒマラヤのトレッキング、日本の冬、そしてニューヨークへ。"},
    "i_lead": {"en": "Emma and Izumi’s big trip before the boys: a month volunteering at the Hope Disability Centre in Kashmir, Ladakh, Rajasthan and Varanasi, treks in Nepal up to Everest, a winter in Japan, then a new life in New York. July 2009 to October 2010.",
               "fr": "Le grand voyage d’Emma et Izumi avant les garçons : un mois de bénévolat au Hope Disability Centre au Cachemire, le Ladakh, le Rajasthan et Varanasi, des treks au Népal jusqu’à l’Everest, un hiver au Japon, puis une nouvelle vie à New York. De juillet 2009 à octobre 2010.",
               "ja": "息子たちが生まれる前の、エマと泉の大きな旅。カシミールの障がい者施設「Hope Disability Centre」で1か月のボランティア、ラダック、ラジャスタン、バラナシ、エベレストまでのネパールのトレッキング、日本での冬、そしてニューヨークでの新生活。2009年7月〜2010年10月。"},
    "i_index_title": {"en": "Nepal & India, Japan and New York, 2009–2010", "fr": "Népal et Inde, Japon et New York, 2009–2010", "ja": "ネパールとインド、日本、ニューヨーク（2009〜2010年）"},
    "i_desc": {"en": "Travel journal from Kashmir, Ladakh, Rajasthan, Nepal, Japan and New York, 2009–2010.",
               "fr": "Carnet de voyage : Cachemire, Ladakh, Rajasthan, Népal, Japon et New York, 2009–2010.",
               "ja": "カシミール、ラダック、ラジャスタン、ネパール、日本、ニューヨークの旅日記（2009〜2010年）。"},
    "i_albums_desc": {"en": "Photo albums from Nepal, India, Japan and New York, 2009–2010.",
                      "fr": "Albums photo du Népal, de l’Inde, du Japon et de New York, 2009–2010.",
                      "ja": "ネパール、インド、日本、ニューヨークのフォトアルバム（2009〜2010年）。"},
}
COUNTRIES = {
    "fr": {"Malaysia": "Malaisie", "Italy": "Italie", "Japan": "Japon", "Singapore": "Singapour", "Montenegro": "Monténégro",
           "Bosnia and Herzegovina": "Bosnie-Herzégovine", "Macedonia": "Macédoine", "Slovenia": "Slovénie", "Spain": "Espagne",
           "Croatia": "Croatie", "Albania": "Albanie", "Greece": "Grèce", "Bulgaria": "Bulgarie"},
    "ja": {"Malaysia": "マレーシア", "Italy": "イタリア", "Japan": "日本", "Singapore": "シンガポール", "Montenegro": "モンテネグロ",
           "Bosnia and Herzegovina": "ボスニア・ヘルツェゴビナ", "Macedonia": "マケドニア", "Slovenia": "スロベニア", "Spain": "スペイン",
           "Croatia": "クロアチア", "Albania": "アルバニア", "Greece": "ギリシャ", "Qatar": "カタール", "France": "フランス", "Bulgaria": "ブルガリア"},
}
# "Find a country" on the home page: names in EN / FR / JA, then (years, page). Add a line when a journey opens a new country.
Z, I, G = "zillions-of-adventures/", "nepal-india-2009/", "trips/greece-and-the-balkans.html"
PLACES = [
    (("Albania", "Albanie", "アルバニア"), [("2021", G)]),
    (("Australia", "Australie", "オーストラリア"), [("2009", "trips/melbourne.html")]),
    (("Belgium", "Belgique", "ベルギー"), [("2007", "trips/bruges-and-ghent.html")]),
    (("Bosnia and Herzegovina", "Bosnie-Herzégovine", "ボスニア・ヘルツェゴビナ"), [("2021", G), ("2025", "trips/croatia-and-bosnia.html")]),
    (("Bulgaria", "Bulgarie", "ブルガリア"), [("2021", G)]),
    (("China", "Chine", "中国"), [("2008", "trips/china.html")]),
    (("Croatia", "Croatie", "クロアチア"), [("2025", "trips/croatia-and-bosnia.html")]),
    (("Czech Republic", "République tchèque", "チェコ"), [("2007", "trips/prague.html")]),
    (("France", "France", "フランス"), [("2019", Z + "france-in-the-van-aug-oct-2019.html"), ("2020", Z + "southern-france-june-2020.html"), ("2021", "trips/france-summer-2021.html")]),
    (("Germany", "Allemagne", "ドイツ"), [("2016–2018", "trips/sankt-augustin.html")]),
    (("Greece", "Grèce", "ギリシャ"), [("2015", "trips/siena-and-greek-islands.html"), ("2020–2021", G)]),
    (("Hungary", "Hongrie", "ハンガリー"), [("2007", "trips/budapest.html")]),
    (("India", "Inde", "インド"), [("2009", I)]),
    (("Indonesia", "Indonésie", "インドネシア"), [("2007", "trips/bali.html")]),
    (("Ireland", "Irlande", "アイルランド"), [("2008", "trips/ireland.html")]),
    (("Italy", "Italie", "イタリア"), [("2015", "trips/siena-and-greek-islands.html"), ("2020", G)]),
    (("Japan", "Japon", "日本"), [("2009–2010", I), ("2019", Z + "tokyo-japan-march-2019.html"), ("2024", "trips/japan-and-malaysia.html")]),
    (("Kenya", "Kenya", "ケニア"), [("2026", "trips/kenya.html")]),
    (("Malaysia", "Malaisie", "マレーシア"), [("2019", Z + "penang-malaysia-january-2019.html"), ("2024", "trips/japan-and-malaysia.html")]),
    (("Montenegro", "Monténégro", "モンテネグロ"), [("2021", G)]),
    (("Morocco", "Maroc", "モロッコ"), [("2017–2018", "trips/morocco.html")]),
    (("Nepal", "Népal", "ネパール"), [("2009", I)]),
    (("Netherlands", "Pays-Bas", "オランダ"), [("2006–2007", "trips/leiden.html")]),
    (("New Zealand", "Nouvelle-Zélande", "ニュージーランド"), [("2007", "trips/routeburn-track.html"), ("2008–2009", "trips/auckland.html"), ("2015–2016", "trips/new-zealand-christmas-2015.html"), ("2019", Z + "aotearoa-new-zealand-february-march-2019.html")]),
    (("Norway", "Norvège", "ノルウェー"), [("2020", Z + "norway-to-greece-july-to-dec-2020.html")]),
    (("Panama", "Panama", "パナマ"), [("2011", "trips/panama.html")]),
    (("Portugal", "Portugal", "ポルトガル"), [("2020", Z + "spain-portugal-back-to-france-jan-may-2020.html")]),
    (("Saint Lucia", "Sainte-Lucie", "セントルシア"), [("2015", "trips/saint-lucia.html")]),
    (("Spain", "Espagne", "スペイン"), [("2019", Z + "spain-nov-dec-2019.html"), ("2020", Z + "spain-portugal-back-to-france-jan-may-2020.html"), ("2021", "trips/spain-all-saints-2021.html")]),
    (("Thailand", "Thaïlande", "タイ"), [("2018", Z + "chiang-mai-thailand-nov-2018.html"), ("2019", Z + "thailand-again-january-2019.html")]),
    (("United Kingdom", "Royaume-Uni", "イギリス"), [("2008", "trips/york.html")]),
    (("United States (New York)", "États-Unis (New York)", "アメリカ（ニューヨーク）"), [("2010", I), ("2010–2016", "trips/new-york.html")]),
    (("Vietnam", "Vietnam", "ベトナム"), [("2018", Z + "hoi-an-vietnam-dec-2018.html")]),
]
FR_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
FR_SHORT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def T(key, **kw):
    s = UI[key].get(LANG) or UI[key]["en"]
    return s.format(**kw) if kw else s


def country(c):
    return COUNTRIES.get(LANG, {}).get(c, c)


SEP = "\n%%\n"


def localize(doc, segs):
    """English: record the segments in i18n/en/<doc>.txt. Other languages: return the translated segments."""
    if LANG == "en":
        path = os.path.join(I18N, "en", *doc.split("/")) + ".txt"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(SEP.join(segs) + "\n")
        return list(segs)
    path = os.path.join(I18N, LANG, *doc.split("/")) + ".txt"
    if not os.path.exists(path):
        WARNINGS.append(f"{LANG}: no translation for {doc}")
        return list(segs)
    tr = [x.strip() for x in open(path, encoding="utf-8").read().strip("\n").split(SEP)]
    if len(tr) != len(segs):
        WARNINGS.append(f"{LANG}: {doc} has {len(tr)} segments, English has {len(segs)}: using English")
        return list(segs)
    return [s if (not t or t == "=") else ("" if t == "<drop>" else t) for s, t in zip(segs, tr)]


def text_segments(text):
    """Split a text into paragraphs; returns (template, segments) where the template keeps rules (———) as they are."""
    tpl, segs = [], []
    for p in re.split(r"\n\s*\n", text.strip()):
        if not p.strip() or re.fullmatch(r"\s*[—–-]{3,}\s*", p):
            tpl.append(p)
        else:
            tpl.append(len(segs)); segs.append(p.strip())
    return tpl, segs


def text_rebuild(tpl, tr, offset=0):
    out = [tr[x + offset] if isinstance(x, int) else x for x in tpl]
    return "\n\n".join(x for x in out if x).strip()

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
    """Relative path from a page at this depth (inside its language folder) to the site root (assets, media)."""
    return "../" * (depth + (0 if LANG == "en" else 1))


def home(depth):
    """Relative path to the home page of the current language."""
    return "../" * depth or "./"


def lang_prefix(lang=None):
    lang = lang or LANG
    return "" if lang == "en" else lang + "/"


def fdate(d, short=False):
    dt = datetime.date.fromisoformat(d[:10])
    if LANG == "fr":
        return f"{FR_SHORT[dt.month - 1]} {dt.year}" if short else f"{'1er' if dt.day == 1 else dt.day} {FR_MONTHS[dt.month - 1]} {dt.year}"
    if LANG == "ja":
        return f"{dt.year}年{dt.month}月" if short else f"{dt.year}年{dt.month}月{dt.day}日"
    return dt.strftime("%b %Y") if short else f"{dt.day} {dt.strftime('%B %Y')}"


def page(path, title, body, desc, depth=0, og=None, nav_here=None, map_lib=False):
    r, h = up(depth), home(depth)
    if path == "404.html":
        r = h = "/"  # GitHub Pages serves this page at any missing path: links must not be relative
    clean = path[:-10] if path.endswith("index.html") else path
    canon = SITE + "/" + lang_prefix() + clean
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}/{lang_prefix(l)}{clean}">' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{clean}">'
    if path == "404.html":
        alts = ""
        langs = ""
    else:
        langs = "".join(
            f'<a href="{up(depth)}{lang_prefix(l)}{clean}" hreflang="{l}" lang="{l}" title="{LANG_LABELS[l][1]}"'
            + (' aria-current="true"' if l == LANG else "") + f'>{LANG_LABELS[l][0]}</a>' for l in LANGS)
        langs = f'<nav class="langs" aria-label="{T("lang_nav")}">{langs}</nav>'
    note = f'<p>{T("tr_note")}</p>' if T("tr_note") else ""
    og_tag = f'<meta property="og:image" content="{SITE}/{og}">' if og else ""
    maplib = f'<link rel="stylesheet" href="{r}assets/leaflet/leaflet.css"><script defer src="{r}assets/leaflet/leaflet.js"></script>' if map_lib else ""
    return f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{alts}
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
<a class="skip" href="#main">{T("skip")}</a>
<header class="top"><div class="wrap">
<a class="brand" href="{h}">{T("site")}</a>
<div class="top-r"><nav aria-label="{T("main_nav")}"><a href="{h if h != './' else ''}#journeys">{T("journeys")}</a><a href="{h if h != './' else ''}#map">{T("map")}</a></nav>{langs}</div>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<p>{T("foot1")}</p>{note}
<p>{T("foot2")}</p>
</div></footer>
</body>
</html>
"""


def write(path, text):
    full = os.path.join(DOCS, *(lang_prefix() + path).split("/"))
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
    return (f'<div class="video"><button type="button" class="yt" data-id="{e(vid)}" aria-label="{e(T("yt_play", t=label))}" '
            f'style="background-image:url(https://i.ytimg.com/vi/{e(vid)}/hqdefault.jpg)"><span aria-hidden="true">▶</span></button>'
            f'<p class="vnote">{T("yt_from")}</p></div>')


def inline_md(s):
    s = e(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![A-Za-z0-9*])\*([^*\n]+)\*(?![A-Za-z0-9])", r"<em>\1</em>", s)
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


IMG_LINE = r"\s*-?\s*!\[(.*)\]\((@[^)]+)\)\s*"
VIDEO_LINE = r"\s*\[\[VIDEO (\S+)\]\]\s*"


def localize_zillions(p):
    """Translate a post: segments are the title, each text paragraph and each photo caption, in order."""
    segs, items, para = [p["title"]], [], []

    def flush():
        if para:
            txt = "\n".join(para).strip()
            if txt and not re.fullmatch(r"[—–-]{3,}", txt):
                items.append(("seg", len(segs))); segs.append(txt)
            else:
                items.append(("raw", "\n".join(para)))
            para.clear()

    for line in p["body"].splitlines():
        m = re.fullmatch(IMG_LINE, line)
        if m:
            flush()
            if m.group(1).strip():
                items.append(("img", m.group(2), len(segs))); segs.append(m.group(1).strip())
            else:
                items.append(("img", m.group(2), None))
        elif re.fullmatch(VIDEO_LINE, line) or not line.strip():
            flush(); items.append(("raw", line))
        else:
            para.append(line)
    flush()
    tr = localize(f"zillions/{p['slug']}", segs)
    out = []
    for it in items:
        if it[0] == "seg":
            if tr[it[1]]:
                out.append(tr[it[1]])
        elif it[0] == "img":
            out.append(f"![{tr[it[2]] if it[2] is not None else ''}]({it[1]})")
        else:
            out.append(it[1])
    body = re.sub(r"(\n\s*[—–-]{3,}\s*)+$", "", "\n".join(out).rstrip())  # no rule left dangling after a dropped part
    return dict(p, title=tr[0], body=body)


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
        m = re.fullmatch(IMG_LINE, line)
        v = re.fullmatch(VIDEO_LINE, line)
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
    posts = [localize_zillions(p) for p in posts]
    for i, p in enumerate(posts):
        prev_p, next_p = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
        cover = zpath(p["cover"]) if p["cover"] else None
        hero = f'<div class="post-hero">{photo(cover, 1, p["title"])}</div>' if cover and p["cover"] not in p["body"] else ""
        nav = pn_nav(prev_p and (prev_p["slug"] + ".html", prev_p["title"]), next_p and (next_p["slug"] + ".html", next_p["title"]))
        body = f"""<article class="post wrap-narrow">
<p class="crumbs"><a href="./">{T("z_title")}</a> · {fdate(p['date'])}</p>
<h1>{e(p['title'])}</h1>
{hero}
<div class="prose">{render_zillions_body(p['body'], 1, p['title'])}</div>
{nav}
</article>"""
        first = re.sub(r"!\[.*?\]\(.*?\)|\[\[.*?\]\]", "", p["body"]).strip()
        write(f"{base}/{p['slug']}.html", page(f"{base}/{p['slug']}.html", f"{p['title']} · {T('z_title')}", body, first[:155], 1, thumb(cover) if cover else None))
    cards = "".join(post_card(f"{p['slug']}.html", p["title"], fdate(p["date"]), zpath(p["cover"]) if p["cover"] else None, 1) for p in posts)
    body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">{T("all_journeys")}</a></p>
<h1>{T("z_title")}</h1>
<p class="lead">{T("z_lead")}</p>
</section>
<section class="wrap"><ol class="cards">{cards}</ol></section>
{PN_SLOT}"""
    write(f"{base}/index.html", page(f"{base}/index.html", T("z_index_title"), body, T("z_desc"), 1,
                                     thumb(zpath(posts[0]["cover"])) if posts[0]["cover"] else None))
    return {"href": f"{base}/", "title": T("z_title"), "when": T("z_when"),
            "sort": "2018-10-27", "blurb": T("z_blurb"),
            "cover": zpath(posts[-1]["cover"]), "count": T("n_stories", n=len(posts)),
            "stories": {f"{base}/{p['slug']}.html": (p["title"], fdate(p["date"]), zpath(p["cover"]) if p["cover"] else None) for p in posts}}


PN_SLOT = "<!--journey-nav-->"


def link_journeys(journeys):
    """Previous / next links, by date, at the end of every journey page and (separately) of every home page."""
    for is_home in (False, True):
        chain = sorted((j for j in journeys if bool(j.get("home")) == is_home), key=lambda j: j["sort"])
        for i, j in enumerate(chain):
            near = [("../" + k["href"], k["title"]) if k else None for k in (chain[i - 1] if i else None, chain[i + 1] if i + 1 < len(chain) else None)]
            path = j["href"] + ("index.html" if j["href"].endswith("/") else "")
            full = os.path.join(DOCS, *(lang_prefix() + path).split("/"))
            with open(full, encoding="utf-8") as f:
                text = f.read()
            if PN_SLOT not in text:
                WARNINGS.append(f"no place for previous/next links in {path}")
            write(path, text.replace(PN_SLOT, f'<div class="wrap-narrow">{pn_nav(*near, T("more_places") if is_home else T("journeys"))}</div>'))


def post_card(href, title, when, cover, depth):
    img = ""
    if cover:
        t = thumb(cover)
        w, h = dims(t)
        img = f'<img src="{up(depth)}{t}" alt="" loading="lazy" decoding="async" width="{w}" height="{h}">'
    else:
        img = '<div class="noimg" aria-hidden="true"></div>'
    return f'<li class="card"><a href="{href}">{img}<div class="card-b"><p class="when">{e(when)}</p><h2>{e(title)}</h2></div></a></li>'


def pn_nav(prev_t, next_t, label=None):
    a = f'<a href="{prev_t[0]}" rel="prev"><span>{T("prev")}</span>{e(prev_t[1])}</a>' if prev_t else "<span></span>"
    b = f'<a href="{next_t[0]}" rel="next" class="next"><span>{T("next")}</span>{e(next_t[1])}</a>' if next_t else "<span></span>"
    return f'<nav class="pn" aria-label="{label or T("more_stories")}">{a}{b}</nav>'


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
# card and sharing picture for stories without photos of their own, or that would repeat another card: (album, photo number)
INDIA_COVERS = {
    "nearly-on-our-way": ("Hope Centre", 14), "love-for-sale-free-for-you": ("Hope Centre", 27), "15-august-chaos": ("Hope Centre", 23),
    "rajasthan-and-gujarat": ("Golden Temple", 2), "vipassana-10-day-course": ("Nepal 4", 8),
    "kite-fighting-in-kathmandu": ("Nepal 4", 16), "rafting-canyoning-and-trekking": ("Annapurna", 30),
}
# "Start here" row on the home page
FAVOURITES = [Z + "a-tour-of-our-van-home.html", Z + "hoi-an-vietnam-dec-2018.html", I + "arrived-at-the-hope-centre.html", Z + "norway-to-greece-july-to-dec-2020.html"]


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
        if p["slug"] in INDIA_COVERS:
            name, n = INDIA_COVERS[p["slug"]]
            p["cover"] = next(a["images"][n - 1] for a in albums if name in a["title"])
    # translations: URLs and album matching stay on the English titles; pages show the translated ones
    for p in posts:
        tpl, segs = text_segments(p["body"])
        tr = localize(f"india/{p['slug']}", [p["title"]] + segs)
        p["title"], p["body"] = tr[0], text_rebuild(tpl, tr, 1)
    for a, t in zip(albums, localize("india/albums", [a["title"] for a in albums])):
        a["slug"] = slugify(a["title"])
        a["title"] = t

    for i, a in enumerate(albums):
        near = [(b["slug"] + ".html", b["title"]) if b else None for b in (albums[i - 1] if i else None, albums[i + 1] if i + 1 < len(albums) else None)]
        stories = [p for p in posts if a in p["albums"]]
        back = "".join(f'<p><a class="btn" href="../{p["slug"]}.html">{e(T("read_story", t=p["title"]))}</a></p>' for p in stories)
        body = f"""<section class="wrap">
<p class="crumbs"><a href="../">{e(T("i_short"))}</a> · <a href="./">{T("albums")}</a></p>
<h1>{e(a['title'])}</h1>
<p class="lead">{T("n_photos", n=len(a['images']))}</p>
{back}
{gallery(a['images'], 2, a['title'])}
{pn_nav(*near, T("albums"))}
</section>"""
        write(f"{base}/albums/{a['slug']}.html", page(f"{base}/albums/{a['slug']}.html", f"{a['title']} · {T('album')}", body, T("album_desc", t=a['title']), 2, thumb(a["images"][0])))
    if albums:
        cards = "".join(post_card(f"{a['slug']}.html", a["title"], T("n_photos", n=len(a['images'])), a["images"][0], 2) for a in albums)
        write(f"{base}/albums/index.html", page(f"{base}/albums/index.html", f"{T('albums')} · {T('i_short')}",
              f'<section class="j-head wrap"><p class="crumbs"><a href="../">{e(T("i_short"))}</a></p><h1>{T("albums")}</h1></section><section class="wrap"><ol class="cards">{cards}</ol></section>',
              T("i_albums_desc"), 2))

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
                extra += f'<div class="video"><iframe src="{e(v)}" title="{e(T("video", t=p["title"]))}" loading="lazy" allowfullscreen></iframe></div>'
        for a in p["albums"]:  # the whole album, right in the story (thumbnails load lazily)
            extra += f'<section class="album-peek" aria-label="{e(a["title"])}"><h2>{e(a["title"])} <small>· {T("n_photos", n=len(a["images"]))}</small></h2>{gallery(a["images"], 1, a["title"])}</section>'
        nav = pn_nav(prev_p and (prev_p["slug"] + ".html", prev_p["title"]), next_p and (next_p["slug"] + ".html", next_p["title"]))
        body = f"""<article class="post wrap-narrow">
<p class="crumbs"><a href="./">{e(T("i_short"))}</a> · {fdate(p['date'])}</p>
<h1>{e(p['title'])}</h1>
<div class="prose">{paras(p['body'])}</div>
{extra}
{nav}
</article>"""
        write(f"{base}/{p['slug']}.html", page(f"{base}/{p['slug']}.html", f"{p['title']} · {T('i_short')}", body, p["body"][:155], 1, thumb(p["cover"]) if p["cover"] else None))

    cards = "".join(post_card(f"{p['slug']}.html", p["title"], fdate(p["date"]), p["cover"], 1) for p in posts)
    alb = f'<p><a class="btn" href="albums/">{T("browse_albums", n=len(albums))}</a></p>' if albums else ""
    body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">{T("all_journeys")}</a></p>
<h1>{e(T("i_h1"))}</h1>
<p class="lead">{T("i_lead")}</p>
{alb}
</section>
<section class="wrap"><ol class="cards">{cards}</ol></section>
{PN_SLOT}"""
    cover = next((p["cover"] for p in posts if p["cover"] and p["slug"] not in INDIA_COVERS), None)
    write(f"{base}/index.html", page(f"{base}/index.html", T("i_index_title"), body, T("i_desc"), 1, thumb(cover) if cover else None))
    return {"href": f"{base}/", "title": T("i_title"), "when": T("i_when"), "sort": "2009-07-24",
            "blurb": T("i_blurb"), "cover": cover,
            "count": T("n_stories", n=len(posts)) + (", " + T("n_photos", n=sum(len(a['images']) for a in albums)) if albums else ""),
            "stories": {f"{base}/{p['slug']}.html": (p["title"], fdate(p["date"]), p["cover"]) for p in posts}}


# ------------------------------------------------------------------ Polarsteps trips
TRIP_INTROS = {
    3804445: "From home near Toulouse through the Alps and Italy, a lockdown winter on the beaches of the Peloponnese, then Bulgaria’s ski slopes and the Balkans.",
    4001494: "A summer criss-crossing France in the van.",
    4403360: "A few days in Spain over the All Saints’ holiday.",
    12350409: "A summer in Japan and Malaysia.",
    22559906: "A week in Croatia, and in Bosnia and Herzegovina.",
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
        # translations: segments are the title, the intro, every stop name, then each paragraph of each stop
        names = [s["name"] if s["name"] and s["name"] not in ("Unknown Step Name", "Somewhere in the world") else (s["place"] or "On the way") for s in t["steps"]]
        segs, tpls = [title, TRIP_INTROS.get(tid, t.get("summary") or "")] + names, []
        for s in t["steps"]:
            tpl, ps = text_segments(s["text"] or "")
            tpls.append((tpl, len(segs))); segs += ps
        tr = localize(f"trips/{tid}", segs)
        title, intro, names = tr[0], tr[1], tr[2:2 + len(names)]
        texts = [text_rebuild(tpl, tr, off) for tpl, off in tpls]
        color = ROUTE_COLORS[n % len(ROUTE_COLORS)]
        steps = [s for s in t["steps"] if s.get("lat") is not None]
        pts = []
        sections = []
        for k, s in enumerate(t["steps"]):
            name = names[k]
            sid = f"s{k + 1}"
            if s.get("lat") is not None:
                pts.append([round(s["lat"], 4), round(s["lon"], 4), name, f"#{sid}"])
            photos = [m for m in s["media"] if not m["video"]]
            vids = [m for m in s["media"] if m["video"] and os.path.exists(os.path.join(DOCS, *m["src"].split("/")))]
            vids_html = "".join(f'<video controls preload="none" playsinline {"poster=" + chr(34) + up(1) + v["poster"] + chr(34) if v.get("poster") else ""}><source src="{up(1)}{v["src"]}" type="video/mp4"></video>' for v in vids)
            where = country(s.get("country") or "")
            sections.append(f"""<section class="step" id="{sid}">
<header><p class="when">{fdate(s['date'])}{' · ' + e(where) if where else ''}</p><h2>{e(name)}</h2></header>
{paras(texts[k]) if texts[k] else ''}
{gallery([m['src'] for m in photos], 1, name, [(name + ' · ' + fdate(s['date'])) + (' · ' + m['caption'] if m.get('caption') else '') for m in photos], scoped=False)}
{('<div class="videos">' + vids_html + '</div>') if vids else ''}
</section>""")
        routes.append({"color": color, "points": [[p[0], p[1], p[2], f"{slug}.html{p[3]}"] for p in pts]})
        nphotos = sum(1 for s in t["steps"] for m in s["media"] if not m["video"])
        stops = "".join(f'<li><a href="#s{k + 1}">{e(n)}</a> <span>{fdate(t["steps"][k]["date"], names.count(n) == 1)}</span></li>' for k, n in enumerate(names))
        start, end = t["start"][:10], t["end"][:10]
        km = f" · {round(t['km']):,} km".replace(",", " ") if t.get("km") else ""
        body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">{T("all_journeys")}</a></p>
<h1>{e(title)}</h1>
<p class="when">{fdate(start)} – {fdate(end)} · {T("n_stops", n=len(t['steps']))} · {T("n_photos", n=nphotos)}{km}</p>
<p class="lead">{e(intro)}</p>
</section>
<div class="wrap">{map_block([{'color': color, 'points': pts}], T("route_map", t=title))}</div>
<div class="wrap-narrow trip-tools">
{('<button type="button" class="btn slideshow">' + T("view_all", n=nphotos) + '</button>') if nphotos else ''}
<details class="stops"><summary>{T("all_stops", n=len(t['steps']))}</summary><ol>{stops}</ol></details>
</div>
<div class="timeline wrap-narrow" data-gallery>{''.join(sections)}</div>
{PN_SLOT}"""
        write(f"{slug}.html", page(f"{slug}.html", f"{title} · {T('site')}", body, intro or title, 1,
                                   thumb(t["cover"]) if t.get("cover") else None, map_lib=True))
        out.append({"href": f"{slug}.html", "title": title, "when": fdate(start, True) if fdate(start, True) == fdate(end, True) else f"{fdate(start, True)} – {fdate(end, True)}", "sort": start,
                    "blurb": intro if tid in TRIP_INTROS else "", "cover": t.get("cover"), "count": T("n_stops", n=len(t['steps'])) + ", " + T("n_photos", n=nphotos)})
    return out, routes


# ------------------------------------------------------------------ photo albums (from shared Google Photos albums)
def build_albums():
    """data/albums.json lists journeys made only of photos: one page each, with a short text and a gallery."""
    cfg = os.path.join(ROOT, "data", "albums.json")
    out = []
    if not os.path.exists(cfg):
        return out
    for a in json.load(open(cfg, encoding="utf-8")):
        keys = ("title", "when", "blurb", "text")
        a = dict(a, **dict(zip(keys, localize(f"albums/{a['slug']}", [a.get(k) or "" for k in keys]))))
        photos = json.load(open(os.path.join(ROOT, "data", a["data"]), encoding="utf-8"))["photos"]
        if a.get("pick"):
            photos = [photos[i - 1] for i in a["pick"]]
        photos = [p for p in photos if exists(p["src"])]
        slug = f"trips/{a['slug']}"
        body = f"""<section class="j-head wrap">
<p class="crumbs"><a href="../">{T("all_journeys")}</a></p>
<h1>{e(a['title'])}</h1>
<p class="when">{e(a['when'])} · {T("n_photos", n=len(photos))}</p>
<p class="lead">{e(a['blurb'])}</p>
</section>
<div class="wrap-narrow trip-tools"><button type="button" class="btn slideshow">{T("view_all", n=len(photos))}</button></div>
<div class="timeline wrap-narrow" data-gallery><section class="step">
{paras(a['text']) if a.get('text') else ''}
{gallery([p['src'] for p in photos], 1, a['title'], [a['title'] + ' · ' + a['when']] * len(photos), scoped=False)}
</section></div>
{PN_SLOT}"""
        write(f"{slug}.html", page(f"{slug}.html", f"{a['title']} · {T('site')}", body, a["blurb"], 1, thumb(a["cover"])))
        out.append({"href": f"{slug}.html", "title": a["title"], "when": a["when"], "sort": a["sort"],
                    "home": a.get("home", False),
                    "blurb": a["blurb"], "cover": a["cover"], "count": T("n_photos", n=len(photos))})
    return out


# ------------------------------------------------------------------ home
def build_home(journeys, routes):
    journeys.sort(key=lambda j: j["sort"], reverse=True)
    cards = {True: "", False: ""}  # places we live(d) in, then journeys
    for j in journeys:
        if j.get("home"):  # compact card: the journeys are the heart of the page
            cards[True] += post_card(j["href"], j["title"], j["when"], j["cover"], 0)
            continue
        img = ""
        if j.get("cover"):
            t = thumb(j["cover"], 900)
            w, h = dims(t)
            img = f'<img src="{up(0)}{t}" alt="" loading="lazy" decoding="async" width="{w}" height="{h}">'
        else:
            img = '<div class="noimg" aria-hidden="true"></div>'
        cards[False] += f"""<li class="jcard"><a href="{j['href']}">{img}<div class="card-b">
<p class="when">{e(j['when'])} · {e(j['count'])}</p><h2>{e(j['title'])}</h2><p>{e(j['blurb'])}</p></div></a></li>"""
    m = map_block(routes, T("all_map"), "clamp(300px,55vh,560px)") if routes else ""
    li = LANGS.index(LANG)
    for _, links in PLACES:
        for _, href in links:
            if not os.path.exists(os.path.join(DOCS, *href.split("/"))):
                WARNINGS.append(f"PLACES: missing page {href}")
    places = f'<details class="places wrap"><summary>{T("by_country")}</summary><ul>' + "".join(
        f'<li><strong>{e(n[li])}</strong> ' + " · ".join(f'<a href="{h}" aria-label="{e(n[li])} {y}">{y}</a>' for y, h in links) + "</li>"
        for n, links in sorted(PLACES, key=lambda p: p[0][li].replace("É", "E").replace("é", "e") if LANG != "ja" else "")) + "</ul></details>"
    stories = {k: v for j in journeys for k, v in j.get("stories", {}).items()}
    start = "".join(post_card(h, *stories[h], 0) for h in FAVOURITES)
    hero_img = next((j["cover"] for j in journeys if j.get("cover")), None)
    body = f"""<section class="hero wrap">
<h1>{T("site")}</h1>
<p class="lead">{T("home_lead")}</p>
</section>
{places}
<section class="wrap" id="start" aria-labelledby="s-t"><h2 id="s-t" class="sec">{T("start_here")}</h2><p class="sec-note">{T("start_note")}</p><ol class="cards row4">{start}</ol></section>
<section class="wrap" id="journeys" aria-labelledby="j-t"><h2 id="j-t" class="sec">{T("journeys")}</h2><p class="sec-note">{T("newest")}</p><ol class="jcards">{cards[False]}</ol></section>
{('<section class="wrap" id="home" aria-labelledby="h-t"><h2 id="h-t" class="sec">' + T("home_sec") + '</h2><ol class="cards row4">' + cards[True] + '</ol></section>') if cards[True] else ''}
{('<section class="wrap" aria-labelledby="m-t"><h2 id="m-t" class="sec">' + T("map") + '</h2>' + m + '</section>') if m else ''}"""
    write("index.html", page("index.html", T("home_title"), body, T("home_desc"), 0,
                             thumb(hero_img, 900) if hero_img else None, map_lib=bool(routes)))
    if LANG == "en":  # one 404 page for the whole site, in the three languages
        body = '<section class="hero wrap"><h1>Page not found</h1><p><a href="/">Back to all journeys</a></p>' \
               '<p lang="fr">Page introuvable · <a href="/fr/">Retour à tous les voyages</a></p>' \
               '<p lang="ja">ページが見つかりません · <a href="/ja/">すべての旅に戻る</a></p></section>'
        write("404.html", page("404.html", "Page not found · Our travels", body, "Page not found", 0))


def main():
    os.makedirs(DOCS, exist_ok=True)
    assets = os.path.join(DOCS, "assets")
    os.makedirs(assets, exist_ok=True)
    for f in ("site.css", "site.js"):
        shutil.copy(os.path.join(ROOT, "tools", "static", f), os.path.join(assets, f))
    shutil.copytree(os.path.join(ROOT, "tools", "static", "leaflet"), os.path.join(assets, "leaflet"), dirs_exist_ok=True)
    global LANG
    for LANG in LANGS:
        journeys = [build_zillions(load_zillions()), build_india()]
        trips, routes = build_trips()
        journeys += trips + build_albums()
        link_journeys(journeys)
        build_home(journeys, routes)
    LANG = "en"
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
    for w in WARNINGS:
        print("warning:", w)
    print(f"Built {len(pages)} pages in {len(LANGS)} languages, {len(journeys)} journeys")


if __name__ == "__main__":
    main()
