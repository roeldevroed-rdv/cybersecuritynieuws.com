"""Bouwt de statische website in de map dist/ op basis van content/articles/*.json."""
from __future__ import annotations

import json
import math
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def _asset_version() -> str:
    """Korte hash van stijl, scripts en beeldgenerator: verandert iets, dan laden browsers meteen de nieuwe versie."""
    import hashlib
    h = hashlib.sha1()
    for f in sorted([*(ROOT / "static").rglob("*"), ROOT / "pipeline" / "covers.py", *(ROOT / "assets").glob("*.png")]):
        if f.is_file():
            h.update(f.read_bytes())
    return h.hexdigest()[:8]


ASSET_V = _asset_version()
MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
          "september", "oktober", "november", "december"]
SEVERITY = {"kritiek": "Kritiek", "hoog": "Hoog", "middel": "Middel", "laag": "Laag", "info": "Info"}


def label_slug(text: str) -> str:
    text = text.lower().replace("ë", "e").replace("&", "en")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def nl_date(dt: datetime, with_time: bool = False) -> str:
    local = dt.astimezone(timezone(timedelta(hours=1)))  # CET; prima voor weergave
    s = f"{local.day} {MONTHS[local.month - 1]} {local.year}"
    return s + f", {local:%H:%M}" if with_time else s


def ago(dt: datetime) -> str:
    mins = int((datetime.now(timezone.utc) - dt).total_seconds() // 60)
    if mins < 60:
        return f"{max(mins, 1)} min geleden"
    if mins < 60 * 24:
        return f"{mins // 60} uur geleden"
    days = mins // 1440
    return "gisteren" if days == 1 else (f"{days} dagen geleden" if days < 7 else nl_date(dt))


def load_articles() -> list[dict]:
    """Laadt alle artikelen. Zolang er nog geen echte artikelen zijn, worden de
    (als fictief gemarkeerde) voorbeeldartikelen uit content/voorbeelden/ gebruikt."""
    files = list((ROOT / "content" / "articles").glob("*.json"))
    if not files:
        files = list((ROOT / "content" / "voorbeelden").glob("*.json"))
        if files:
            print("Nog geen echte artikelen: voorbeeldartikelen worden gebruikt.")
    arts = []
    for p in files:
        a = json.loads(p.read_text(encoding="utf-8"))
        # Ingepland artikel (publicatiedatum in de toekomst): pas bouwen zodra die datum is bereikt
        if "offset_hours" not in a and a.get("published") and datetime.fromisoformat(a["published"]) > datetime.now(timezone.utc):
            print(f"Ingepland, nog niet gepubliceerd: {a['slug']} ({a['published']})")
            continue
        if "offset_hours" in a:  # voorbeeldartikelen: datum relatief aan het bouwmoment
            dt = datetime.now(timezone.utc) - timedelta(hours=a["offset_hours"])
            a["published"] = dt.isoformat(timespec="seconds")
        a["dt"] = datetime.fromisoformat(a["published"])
        a["url"] = f"/{'interview' if a.get('type') == 'interview' else 'artikel'}/{a['slug']}/"
        a.setdefault("example", False)
        a.setdefault("type", "nieuws")
        a.setdefault("faq", [])
        a.setdefault("image", None)
        a.setdefault("meta_description", "")
        a.setdefault("updated", None)
        a["updated_dt"] = datetime.fromisoformat(a["updated"]) if a.get("updated") else None
        # Ruwe HTML in door AI geschreven tekst wordt niet uitgevoerd (alleen Markdown).
        a["html"] = markdown.markdown(a["body"].replace("<", "&lt;"), extensions=["extra", "sane_lists"])
        a["reading_min"] = max(1, round(len(a["body"].split()) / 200))
        a["all_labels"] = [l for vals in a["labels"].values() for l in vals]
        arts.append(a)
    return sorted(arts, key=lambda a: a["dt"], reverse=True)


LINK_RE = re.compile(r'<a href="([^"]*)"([^>]*)>(.*?)</a>', re.S)


def _domain_ok(host: str, allowed: set[str]) -> bool:
    host = host.lower().split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    return any(host == d or host.endswith("." + d) for d in allowed)


def clean_links(a: dict, valid_urls: set[str], trusted: set[str]) -> None:
    """Houdt alleen links over die kloppen: interne links naar bestaande pagina's, externe links naar
    de bronnen van het artikel of naar betrouwbare domeinen. Andere links worden gewone tekst."""
    from urllib.parse import urlparse
    allowed = set(trusted) | {urlparse(s["url"]).netloc.lower().removeprefix("www.") for s in a.get("sources", [])}
    # Interviews e.d.: extra toegestane domeinen per artikel (bijv. website en LinkedIn van de geïnterviewde)
    allowed |= {d.lower().removeprefix("www.") for d in a.get("link_domeinen", [])}
    if a.get("sponsor", {}).get("url"):
        allowed.add(urlparse(a["sponsor"]["url"]).netloc.lower().removeprefix("www."))
    ext_rel = "sponsored noopener" if a.get("type") == "partner" else "noopener"
    stats = {"intern": 0, "extern": 0, "verwijderd": 0}

    def fix(m: re.Match) -> str:
        href, text = m.group(1), m.group(3)
        if href.startswith("/"):
            path = href.split("#")[0]
            path = path if path.endswith("/") else path + "/"
            if path in valid_urls and path != a["url"]:
                stats["intern"] += 1
                return f'<a href="{path}">{text}</a>'
        elif href.startswith("https://") and _domain_ok(urlparse(href).netloc, allowed):
            stats["extern"] += 1
            return f'<a href="{href}" rel="{ext_rel}" target="_blank">{text}</a>'
        stats["verwijderd"] += 1
        return text

    a["html"] = LINK_RE.sub(fix, a["html"])
    a["link_stats"] = stats


TOPIC_GENERIC = {"nederland", "nederlandse", "nederlanders", "belgië", "belgische", "belgen", "europa", "europese", "eu",
                 "amerikaanse", "britse", "duitse", "franse", "ai", "mfa", "wat", "zo", "hoe", "waarom", "let", "pas", "top",
                 "nieuwe", "update", "windows", "google", "microsoft", "apple", "android", "ios", "iphone", "iphones", "cisa",
                 "ncsc", "fbi", "politie", "kifid", "cyberaanval", "datalek", "hack", "lek", "ransomware", "phishing", "malware",
                 "kritiek", "kritieke", "actief", "nep", "echt", "gids", "klanten", "websites", "verdachte", "code", "codes"}


def topic_entities(a: dict) -> set[str]:
    """Namen (bedrijven, producten, lekken) uit de titel + CVE-nummers: daarmee herkennen we artikelen over hetzelfde onderwerp."""
    kw = " ".join(a.get("keywords", [])).lower()
    out = set()
    for i, w in enumerate(re.findall(r"[\wÀ-ÿ][\wÀ-ÿ.\-']*", a["title"])):
        for part in re.split(r"[-']", w.strip(".-'")):
            part = part.strip(".")
            lp = part.lower()
            if len(part) < 3 or lp in TOPIC_GENERIC or lp.isdigit():
                continue
            if not any(c.isupper() for c in part):
                continue
            if i == 0 and lp not in kw:
                continue
            out.add(lp)
    out |= {c.lower() for c in a.get("cves", [])[:3]}
    return out


def topic_links(arts: list[dict], max_df: int = 10, n: int = 5) -> dict:
    """Per artikel: andere artikelen met een gedeelde, onderscheidende naam of CVE (blok 'Meer over dit onderwerp')."""
    ents = {id(a): topic_entities(a) for a in arts}
    df = Counter(e for s in ents.values() for e in s)
    out = {}
    for a in arts:
        mine = {e for e in ents[id(a)] if df[e] <= max_df}
        if not mine:
            out[id(a)] = []
            continue
        cand = []
        for b in arts:
            if b is a or b.get("example"):
                continue
            shared = mine & ents[id(b)]
            if shared:
                cand.append((len(shared), b["dt"], b))
        cand.sort(key=lambda x: (x[0], x[1]), reverse=True)
        out[id(a)] = [b for _, _, b in cand[:n]]
    return out


def relatedness(a: dict, b: dict) -> float:
    s = 3.0 if a["category"] == b["category"] else 0.0
    s += 2.0 * len(set(a["cves"]) & set(b["cves"]))
    s += len(set(a["all_labels"]) & set(b["all_labels"])) * 0.7
    s += len({k.lower() for k in a.get("keywords", [])} & {k.lower() for k in b.get("keywords", [])})
    s += 1.0 if b.get("type") == "gids" else 0.0
    return s


def threat_level(arts: list[dict]) -> dict:
    """Dreigingsniveau op basis van de afgelopen 7 dagen: actief misbruikte en kritieke kwetsbaarheden."""
    week = [a for a in arts if a["dt"] > datetime.now(timezone.utc) - timedelta(days=7) and a.get("type") != "gids"]
    exploited = sum(1 for a in week if a["exploited"] or a["zero_day"])
    critical = sum(1 for a in week if a["severity"] == "kritiek")
    score = exploited * 2 + critical
    # 'Kritiek' alleen bij uitschieters: hoge score én een kritiek, actief misbruikt lek in de afgelopen 48 uur
    recent_hot = sum(1 for a in week if a["severity"] == "kritiek" and a["exploited"]
                     and a["dt"] > datetime.now(timezone.utc) - timedelta(hours=48)) >= 3
    # (drempel, sleutel, naam, uitleg, advies thuis, advies bedrijf)
    levels = [(0, "laag", "Laag", "Geen bijzondere dreigingen op dit moment.",
               "Laat automatische updates aanstaan.", "Houd je normale updateritme aan."),
              (15, "verhoogd", "Verhoogd", "Er worden lekken in software actief misbruikt door hackers.",
               "Installeer deze week alle updates op je telefoon, computer en router.",
               "Controleer of je de updates uit de lijst hieronder hebt geïnstalleerd."),
              (35, "hoog", "Hoog", "Meerdere ernstige lekken worden op dit moment actief misbruikt.",
               "Installeer vandaag nog alle updates op je telefoon, computer en router.",
               "Geef updates deze week voorrang. Begin met de lijst hieronder."),
              (70, "kritiek", "Kritiek", "Hackers misbruiken op grote schaal ernstige lekken in veelgebruikte software.",
               "Installeer nu alle openstaande updates op je telefoon, computer en router.",
               "Installeer direct de updates uit de lijst hieronder en controleer je systemen op inbraak.")]
    level = [l for l in levels if score >= l[0]][-1]
    if level[1] == "kritiek" and not recent_hot:
        level = levels[2]
    return {"key": level[1], "name": level[2], "advice": level[3], "thuis": level[4], "bedrijf": level[5],
            "exploited": exploited, "critical": critical, "index": levels.index(level)}


def active_ads(config: dict) -> dict[str, list[dict]]:
    today = datetime.now(timezone.utc).date().isoformat()
    out: dict[str, list[dict]] = defaultdict(list)
    for ad in config.get("ads") or []:
        if str(ad.get("van", "0000")) <= today <= str(ad.get("tot", "9999")):
            out[ad.get("slot", "sidebar")].append(ad)
    return out


def product_matches(a: dict, terms: list[str]) -> bool:
    text = " ".join([a["title"], a["tldr"], " ".join(a.get("keywords", [])), " ".join(k.get("product", "") for k in a.get("kev", []) if isinstance(k, dict))]).lower()
    return any(t in text for t in terms)


class Site:
    def __init__(self, config: dict):
        self.c = config
        self.env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
        self.env.filters.update(nl_date=nl_date, ago=ago, label_slug=label_slug,
                                faq_entity=lambda f: {"@type": "Question", "name": f["q"],
                                                      "acceptedAnswer": {"@type": "Answer", "text": f["a"]}})
        self.env.globals.update(asset_v=ASSET_V, site=config["site"], categories=config["categories"], severity_names=SEVERITY,
                                year=datetime.now().year, now=datetime.now(timezone.utc))
        self.urls: list[str] = []

    def page(self, path: str, template: str, **ctx) -> None:
        out = DIST / path.strip("/") / "index.html" if not path.endswith(".html") else DIST / path.strip("/")
        out.parent.mkdir(parents=True, exist_ok=True)
        html = self.env.get_template(template).render(path=path, **ctx)
        out.write_text(html, encoding="utf-8")
        # alleen indexeerbare pagina's in de sitemap (geen noindex: paginering, zoeken, privacy enz.)
        if path.endswith("/") and not re.search(r'<meta name="robots" content="[^"]*noindex', html):
            self.urls.append(path)

    def listing(self, base: str, title: str, items: list[dict], intro: str = "", **ctx) -> None:
        per = self.c["site"]["articles_per_page"]
        pages = max(1, math.ceil(len(items) / per))
        for n in range(1, pages + 1):
            path = base if n == 1 else f"{base}pagina/{n}/"
            self.page(path, "list.html", title=title, intro=intro, items=items[(n - 1) * per:n * per],
                      page_num=n, pages=pages, base=base, **ctx)


def items_ld(items: list[dict], site_url: str = "") -> list[dict]:
    """ItemList-elementen (schema.org) voor overzichtspagina's."""
    return [{"@type": "ListItem", "position": i, "url": site_url + a["url"], "name": a["title"]} for i, a in enumerate(items, 1)]


def build(config: dict) -> None:
    arts = load_articles()
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST / "static")
    if (ROOT / "content" / "instagram").exists():  # publieke media voor de Instagram-koppeling
        shutil.copytree(ROOT / "content" / "instagram", DIST / "ig", ignore=shutil.ignore_patterns("*.json"))
    # Standaardlocaties waar browsers en iOS zelf naar het icoon zoeken
    from PIL import Image as _Img
    shutil.copy(ROOT / "static/img/icon-180.png", DIST / "apple-touch-icon.png")
    shutil.copy(ROOT / "static/img/icon-180.png", DIST / "apple-touch-icon-precomposed.png")
    _Img.open(ROOT / "static/logo-512.png").convert("RGBA").save(DIST / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    site = Site(config)
    from .covers import brand_photo, make_cover
    for a in arts:
        make_cover(a, config["categories"], DIST / "og" / f"{a['slug']}.png", config["site"]["name"])
        make_cover(a, config["categories"], DIST / "beeld" / f"{a['slug']}.webp", config["site"]["name"], with_title=False)
        a["cover"] = f"/og/{a['slug']}.png?v={ASSET_V}"           # met titel: voor delen op sociale media
        a["art"] = f"/beeld/{a['slug']}.webp?v={ASSET_V}"          # zonder titel: voor op de site
        img = a.get("image") or {}
        src = ROOT / "content" / "fotos" / img.get("file", "-")
        if img.get("file") and src.exists():
            (DIST / "foto" / "og").mkdir(parents=True, exist_ok=True)
            brand_photo(src, (1200, 675)).save(DIST / "foto" / f"{a['slug']}.webp", quality=82, method=6)
            brand_photo(src, (1200, 630)).save(DIST / "foto" / "og" / f"{a['slug']}.jpg", quality=85, optimize=True)
            img["url"] = f"/foto/{a['slug']}.webp?v={ASSET_V}"
            img["og"] = f"{config['site']['url']}/foto/og/{a['slug']}.jpg?v={ASSET_V}"
        else:
            a["image"] = None  # geen (eigen gehoste) foto: typografisch beeld
        g_beeld = (a.get("geinterviewde") or {}).get("beeld") if a.get("type") == "interview" else None
        if g_beeld and (ROOT / g_beeld.lstrip("/")).exists():  # eigen foto van de geïnterviewde i.p.v. stock/typografisch
            from PIL import ImageOps as _Ops
            (DIST / "foto" / "og").mkdir(parents=True, exist_ok=True)
            _Ops.fit(_Img.open(ROOT / g_beeld.lstrip("/")).convert("RGB"), (1200, 630), _Img.LANCZOS).save(
                DIST / "foto" / "og" / f"{a['slug']}.jpg", quality=85, optimize=True)
            a["image"] = {"url": f"{g_beeld}?v={ASSET_V}", "alt": a["title"],
                          "og": f"{config['site']['url']}/foto/og/{a['slug']}.jpg?v={ASSET_V}"}
        a["thumb"] = a["image"]["url"] if a.get("image") else a["art"]
    red = config.get("redactie") or {}
    site.env.globals["items_ld"] = lambda items: items_ld(items, config["site"]["url"].rstrip("/"))
    site.env.globals.update(
        redactie=red, editor=red.get("hoofdredacteur") or f"Redactie {config['site']['name']}",
        threat=threat_level(arts), ads=active_ads(config), forms=config.get("forms") or {},
        analytics=config.get("analytics") or {}, products=config.get("products") or [],
        zoekmachines=config.get("zoekmachines") or {})
    valid = {a["url"] for a in arts} | {f"/thema/{c}/" for c in config["categories"]} | {"/gidsen/", "/interviews/", "/actief-misbruikt/", "/weekoverzicht/", "/over/", "/redactie/", "/contact/",
             "/adverteren/", "/nieuwsbrief/", "/ransomware-tracker/", "/patch-tuesday/", "/producten/",
             "/privacy/", "/cookies/", "/colofon/"} | {f"/product/{p['slug']}/" for p in config.get("products") or []}
    trusted = set(config.get("trusted_domains", []))
    totals = defaultdict(int)
    for a in arts:
        clean_links(a, valid, trusted)
        for k, v in a["link_stats"].items():
            totals[k] += v
    print(f"Links: {totals['intern']} intern, {totals['extern']} extern, {totals['verwijderd']} ongeldig verwijderd")
    exploited = [a for a in arts if a["exploited"] or a["zero_day"]]
    site.env.globals.update(ticker=[a for a in arts if a.get("type", "nieuws") == "nieuws"][:10], latest=[a for a in arts if a.get("type") != "gids"][:6],
                            guides=[a for a in arts if a.get("type") == "gids"][:6],
                            interviews=[a for a in arts if a.get("type") == "interview"])

    by_cat, by_label = defaultdict(list), defaultdict(list)
    for a in arts:
        by_cat[a["category"]].append(a)
        for l in a["all_labels"]:
            by_label[l].append(a)
    site.env.globals["cat_counts"] = {k: len(v) for k, v in by_cat.items()}

    # Voorpagina: hoofdverhaal = nieuwste nieuwsbericht; alleen een actief misbruikt lek
    # van de laatste 3 uur gaat voor (urgent nieuws blijft dan kort bovenaan staan).
    nieuws = [a for a in arts if a.get("type", "nieuws") == "nieuws"] or arts
    urgent = [a for a in nieuws if a["exploited"] and a["dt"] > datetime.now(timezone.utc) - timedelta(hours=3)]
    hero = max(urgent or nieuws, key=lambda a: a["dt"]) if nieuws else None
    # Uitgelicht (veld `uitgelicht_tot`, ISO-datum): staat bovenaan tot die datum (actief misbruik staat ernaast)
    nu = datetime.now(timezone.utc)
    uitgelicht = [a for a in arts if a.get("uitgelicht_tot") and datetime.fromisoformat(a["uitgelicht_tot"]).replace(
        tzinfo=datetime.fromisoformat(a["uitgelicht_tot"]).tzinfo or timezone.utc) > nu]
    if uitgelicht:
        hero = max(uitgelicht, key=lambda a: a["dt"])
    rest = [a for a in arts if a is not hero]
    # Laatste nieuws = alleen nieuwsberichten; gidsen en interviews krijgen een eigen blok.
    # Het NL/BE-blok en 'Actief misbruikt' tonen geen berichten die al bij Laatste nieuws staan.
    items = [a for a in rest if a.get("type", "nieuws") in ("nieuws", "partner")][:10]
    shown = {id(a) for a in items} | {id(hero)}
    nl = [a for a in arts if {"Nederland", "België"} & set(a["labels"].get("regio", [])) and id(a) not in shown]
    exploited_home = [a for a in exploited if id(a) not in shown] or exploited
    # Recent bijgewerkte berichten (vervolgnieuws dat als update in een bestaand artikel staat)
    grens = datetime.now(timezone.utc) - timedelta(days=7)
    updates = sorted((a for a in arts if a.get("updated_dt") and a["updated_dt"] > grens
                      and a["updated_dt"] - a["dt"] > timedelta(hours=2) and a.get("update_note")),
                     key=lambda a: a["updated_dt"], reverse=True)[:5]
    # Videoblok: de 4 nieuwste reels (content/videos.json, omslagen in static/img/videos)
    vf = ROOT / "content" / "videos.json"
    videos = sorted(json.loads(vf.read_text(encoding="utf-8")), key=lambda v: v["datum"], reverse=True)[:4] if vf.exists() else []
    site.page("/", "home.html", videos=videos, hero=hero, items=items, nl_items=nl[:5], exploited=exploited_home[:5],
              more=len(rest) > 10, updates=updates)
    if len(rest) > 10:
        site.listing("/nieuws/", "Al het nieuws", arts)

    topics = topic_links(arts)
    for a in arts:
        topic = sorted(topics[id(a)], key=lambda b: b["dt"], reverse=True)
        seen = {id(b) for b in topic}
        related = sorted((b for b in arts if b is not a and id(b) not in seen),
                         key=lambda b: (relatedness(a, b), b["dt"]), reverse=True)[:4]
        site.page(a["url"], "article.html", a=a, related=related, topic=topic)

    # Introteksten voor overzichtspagina's (content/intros.yaml): maakt van lijsten echte onderwerppagina's
    intros_file = ROOT / "content" / "intros.yaml"
    intros = yaml.safe_load(intros_file.read_text(encoding="utf-8")) if intros_file.exists() else {}
    by_slug = {a["slug"]: a for a in arts}

    def hub(key: str, fallback: str = "") -> dict:
        h = intros.get(key) or {}
        return {"intro": h.get("intro") or fallback,
                "uitleg_html": markdown.markdown(h["tekst"], extensions=["extra"]) if h.get("tekst") else "",
                "hub_gidsen": [by_slug[s] for s in h.get("gidsen", []) if s in by_slug]}

    for slug, name in config["categories"].items():
        site.listing(f"/thema/{slug}/", name, by_cat.get(slug, []), kind="Thema", **hub(f"thema/{slug}"))
    for label, items in by_label.items():
        site.listing(f"/label/{label_slug(label)}/", label, items, kind="Label", **hub(f"label/{label_slug(label)}"))
    site.listing("/actief-misbruikt/", "Actief misbruikt", exploited, kind="Urgent",
                 intro="Kwetsbaarheden die aanvallers nu al misbruiken (bevestigd via de CISA KEV-lijst) en zero-days. Patch deze als eerste.")
    week = [a for a in arts if a["dt"] > datetime.now(timezone.utc) - timedelta(days=7)]
    week_by_cat = {k: [a for a in week if a["category"] == k] for k in config["categories"]}
    guides = [a for a in arts if a.get("type") == "gids"]
    site.listing("/gidsen/", "Gidsen", guides, kind="Uitgelegd",
                 intro="Tijdloze uitleg en stappenplannen: van phishing herkennen tot NIS2. Praktisch, in gewoon Nederlands.")
    site.listing("/interviews/", "Interviews", [a for a in arts if a.get("type") == "interview"], kind="Interview",
                 intro="Gesprekken met mensen uit de cybersecuritywereld: wat speelt er, wat zien zij, en wat kun jij ermee?")
    site.page("/weekoverzicht/", "week.html", week=week, week_by_cat=week_by_cat)
    site.page("/zoeken/", "search.html")
    # Vertrouwen, contact, verdienmodel
    for path, tpl in [("/redactie/", "redactie.html"), ("/contact/", "contact.html"), ("/adverteren/", "adverteren.html"),
                      ("/nieuwsbrief/", "nieuwsbrief.html"), ("/privacy/", "privacy.html"), ("/cookies/", "cookies.html"),
                      ("/colofon/", "colofon.html")]:
        site.page(path, tpl, stats={"artikelen": len(arts), "gidsen": len(guides)})
    # Doorverwijzingen voor samengevoegde rubrieken (oude links blijven werken)
    for old, new in (config.get("category_redirects") or {}).items():
        target = "/gidsen/" if new == "gidsen" else f"/thema/{new}/"
        out = DIST / "thema" / old / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>Doorverwijzing</title>'
                       f'<link rel="canonical" href="{config["site"]["url"]}{target}"><meta name="robots" content="noindex">'
                       f'<meta http-equiv="refresh" content="0; url={target}"></head>'
                       f'<body><p>Deze rubriek is verhuisd: <a href="{target}">ga verder</a>.</p></body></html>', encoding="utf-8")
    # Interviews stonden eerder onder /artikel/: oude links (o.a. LinkedIn) blijven werken
    for a in arts:
        if a.get("type") == "interview":
            out = DIST / "artikel" / a["slug"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>Doorverwijzing</title>'
                           f'<link rel="canonical" href="{config["site"]["url"]}{a["url"]}"><meta name="robots" content="noindex">'
                           f'<meta http-equiv="refresh" content="0; url={a["url"]}"></head>'
                           f'<body><p>Dit interview is verhuisd: <a href="{a["url"]}">ga verder</a>.</p></body></html>', encoding="utf-8")
    # Samengevoegde artikelen: oude URL stuurt door naar het artikel dat blijft. Bewust zonder noindex:
    # Google behandelt een directe meta refresh als permanente doorverwijzing.
    urls_by_slug = {a["slug"]: a["url"] for a in arts}
    for old, new in (config.get("article_redirects") or {}).items():
        if new not in urls_by_slug or old in urls_by_slug:
            print(f"Doorverwijzing overgeslagen: {old} -> {new}")
            continue
        target = urls_by_slug[new]
        out = DIST / "artikel" / old / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>Doorverwijzing</title>'
                       f'<link rel="canonical" href="{config["site"]["url"]}{target}">'
                       f'<meta http-equiv="refresh" content="0; url={target}"></head>'
                       f'<body><p>Dit artikel is samengevoegd met een nieuwer bericht: <a href="{target}">ga verder</a>.</p></body></html>', encoding="utf-8")
    # Bevestigingspagina's nieuwsbrief (Brevo dubbele opt-in); niet in sitemap
    site.page("/nieuwsbrief/bijna-klaar/", "nieuwsbrief_status.html", stap="bijna", kop="Bijna klaar: bevestig je aanmelding",
              intro="We hebben je een mail gestuurd. Klik op de link daarin om je aanmelding te bevestigen.")
    site.page("/nieuwsbrief/welkom/", "nieuwsbrief_status.html", stap="welkom", kop="Welkom! Je bent aangemeld",
              intro="Bedankt voor het bevestigen. De eerstvolgende nieuwsbrief komt naar je toe.")
    site.urls = [u for u in site.urls if u not in ("/nieuwsbrief/bijna-klaar/", "/nieuwsbrief/welkom/")]
    # Productpagina's
    prod_items = []
    for p in config.get("products") or []:
        items = [a for a in arts if product_matches(a, p["match"])]
        prod_items.append((p, items))
        site.listing(f"/product/{p['slug']}/", f"Beveiligingsnieuws over {p['name']}", items, kind="Product", onderwerp=p["name"],
                     **hub(f"product/{p['slug']}", f"Alle kwetsbaarheden, updates en incidenten rond {p['name']}, met per bericht wat je moet doen."))
    site.page("/producten/", "producten.html", prod_items=prod_items)
    # Ransomware-tracker en Patch Tuesday
    rw = [a for a in arts if a["category"] == "ransomware" or "ransomware" in (a["title"] + " " + " ".join(a.get("keywords", []))).lower()]
    site.page("/ransomware-tracker/", "ransomware.html", rw=[a for a in rw if a.get("type") != "gids"], guides_rw=[a for a in rw if a.get("type") == "gids"])
    pt = [a for a in arts if "patch tuesday" in (a["title"] + " " + " ".join(a.get("keywords", []))).lower()]
    site.listing("/patch-tuesday/", "Patch Tuesday", pt, kind="Maandelijks",
                 intro="Elke tweede dinsdag van de maand brengen Microsoft, Adobe en anderen hun beveiligingsupdates uit. Hier vind je per maand wat je moet installeren en wat al wordt misbruikt.")
    site.page("/over/", "about.html", labels=config["labels"])
    site.page("/404.html", "404.html")

    # Zoekindex, RSS, sitemap, robots
    (DIST / "search.json").write_text(json.dumps([
        {"t": a["title"], "u": a["url"], "d": a["tldr"], "c": config["categories"].get(a["category"], ""),
         "l": a["all_labels"] + a["cves"], "p": a["published"][:10]} for a in arts], ensure_ascii=False))
    write_rss(config, arts[:40])
    write_linkedin_feed(config, arts)
    url = config["site"]["url"].rstrip("/")
    lastmod = {a["url"]: (a.get("updated") or a["published"])[:10] for a in arts}
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{url}{escape(u)}</loc>" + (f"<lastmod>{lastmod[u]}</lastmod>" if u in lastmod else "")
                                                + "</url>\n" for u in site.urls) + "</urlset>\n")
    write_llms_txt(config, arts)
    write_news_sitemap(config, arts)
    key = (config.get("zoekmachines") or {}).get("indexnow_key")
    if key:  # IndexNow-sleutelbestand in de hoofdmap
        (DIST / f"{key}.txt").write_text(key)
    (DIST / "CNAME").write_text(config["site"]["domain"] + "\n")  # eigen domein op GitHub Pages
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {url}/sitemap.xml\nSitemap: {url}/news-sitemap.xml\n")
    print(f"Site gebouwd: {len(arts)} artikelen, {len(site.urls)} pagina's -> dist/")


def write_news_sitemap(config: dict, arts: list[dict]) -> None:
    """Google Nieuws-sitemap: nieuwsartikelen van de laatste 48 uur."""
    url, name = config["site"]["url"].rstrip("/"), config["site"]["name"]
    recent = [a for a in arts if a.get("type") == "nieuws" and a["dt"] > datetime.now(timezone.utc) - timedelta(hours=48)]
    items = "".join(
        f"<url><loc>{url}{a['url']}</loc><news:news><news:publication><news:name>{escape(name)}</news:name>"
        f"<news:language>nl</news:language></news:publication><news:publication_date>{a['published']}</news:publication_date>"
        f"<news:title>{escape(a['title'])}</news:title></news:news></url>\n" for a in recent)
    (DIST / "news-sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                           'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + items + "</urlset>\n", encoding="utf-8")


def write_llms_txt(config: dict, arts: list[dict]) -> None:
    """llms.txt: een overzicht voor AI-zoekmachines (GEO) van wat er op de site staat."""
    s, url = config["site"], config["site"]["url"].rstrip("/")
    lines = [f"# {s['name']}", "", f"> {s['description']}", "",
             "Nederlandstalige cybersecuritysite. Elk artikel heeft een TL;DR, concrete stappen ('Wat moet je doen?') en bronvermelding.", ""]
    guides = [a for a in arts if a.get("type") == "gids"]
    if guides:
        lines += ["## Gidsen", ""] + [f"- [{a['title']}]({url}{a['url']}): {a['tldr']}" for a in guides] + [""]
    lines += ["## Laatste nieuws", ""] + [f"- [{a['title']}]({url}{a['url']}): {a['tldr']}" for a in arts if a.get("type") != "gids"][:50]
    lines += ["", "## Over", "", f"- [Werkwijze en AI-transparantie]({url}/over/)", f"- [RSS-feed]({url}/rss.xml)", ""]
    (DIST / "llms.txt").write_text("\n".join(lines), encoding="utf-8")


def write_linkedin_feed(config: dict, arts: list[dict]) -> None:
    """linkedin.xml: alleen topberichten (veld `linkedin: true`, max. 2 per dag) voor automatisch posten via Make.
    Beschrijving = `linkedin_tekst` (eigen LinkedIn-tekst) of de TL;DR; afbeelding als enclosure."""
    s, url = config["site"], config["site"]["url"].rstrip("/")
    def item(a):
        img = (a.get("image") or {}).get("og") or f"{url}{a['cover']}"
        return (f"<item><title>{escape(a['title'])}</title><link>{url}{a['url']}</link><guid>{url}{a['url']}</guid>"
                f"<pubDate>{format_datetime(a['dt'])}</pubDate><description>{escape(a.get('linkedin_tekst') or a['tldr'])}</description>"
                f'<enclosure url="{escape(img)}" type="image/{"jpeg" if ".jpg" in img else "png"}" length="0"/></item>\n')
    items = "".join(item(a) for a in arts if a.get("linkedin") and a.get("type") == "nieuws")
    (DIST / "linkedin.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{escape(s["name"])} (LinkedIn)</title>'
        f"<link>{url}/</link><description>Topberichten voor LinkedIn</description><language>nl</language>\n{items}</channel></rss>\n",
        encoding="utf-8")


def write_rss(config: dict, arts: list[dict]) -> None:
    s, url = config["site"], config["site"]["url"].rstrip("/")
    items = "".join(
        f"<item><title>{escape(a['title'])}</title><link>{url}{a['url']}</link><guid>{url}{a['url']}</guid>"
        f"<pubDate>{format_datetime(a['dt'])}</pubDate><category>{escape(config['categories'].get(a['category'], ''))}</category>"
        f"<description>{escape(a['tldr'])}</description></item>\n" for a in arts)
    (DIST / "rss.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{escape(s["name"])}</title>'
        f"<link>{url}/</link><description>{escape(s['description'])}</description><language>nl</language>\n{items}</channel></rss>\n",
        encoding="utf-8")
