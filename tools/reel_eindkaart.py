"""Eindkaarten voor reels in de huisstijl van CyberSecurityNieuws.com.

Merkverloop #00a8ff -> #005bff (zoals op de site), logo bovenaan, IBM Plex Sans,
wit als hoofdkleur, lichtblauw als accent. Rood alleen als de boodschap echt een
waarschuwing is (stijl='waarschuwing' bij een label). Geen geel, geen smileys.

Gebruik:
    from tools.reel_eindkaart import kaart
    kaart([("label", "Zo gaat het echt"),
           ("kop", "Een mail of sms 'van je bank' met een link om in te loggen"),
           ("tekst", "Je logt in op een nepsite. Oplichters halen je rekening leeg."),
           ("bron", "Phishing was in 2025 de grootste oorzaak van betaalfraude (DNB)")],
          "endA.png", handle="@cybersecuritynieuws")

Regelsoorten: label, kop, accent, tekst, bron, cta, vraag. Een kaart van 1080x1920
houdt rekening met de knoppen van TikTok/Instagram (onderste ±400 px en rechterrand vrij).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
W, H = 1080, 1920
TOP, BOTTOM = (0, 168, 255), (0, 91, 255)
WIT = (255, 255, 255)
LICHTBLAUW = (205, 236, 255)
MERK = (0, 91, 255)
ROOD = (225, 38, 48)


def _f(gewicht: int, grootte: int):
    return ImageFont.truetype(str(FONTS / f"IBMPlexSans-{gewicht}.ttf"), grootte)


STIJL = {  # soort: (gewicht, grootte, kleur, regelhoogte-factor, ruimte erna)
    "kop": (700, 84, WIT, 1.12, 40),
    "accent": (700, 64, LICHTBLAUW, 1.15, 44),
    "tekst": (400, 50, WIT, 1.3, 40),
    "bron": (400, 38, LICHTBLAUW, 1.3, 40),
    "cta": (600, 52, WIT, 1.25, 28),
    "vraag": (400, 46, LICHTBLAUW, 1.3, 0),
}


def achtergrond() -> Image.Image:
    """Diagonaal merkverloop met een zachte donkere onderrand voor leesbaarheid."""
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(0, W, 4):
            k = min(1.0, (x / W) * 0.35 + (y / H) * 0.85)
            c = tuple(int(TOP[j] * (1 - k) + BOTTOM[j] * k) for j in range(3))
            if y > H * 0.7:  # iets dieper blauw onderin
                d = (y - H * 0.7) / (H * 0.3) * 0.35
                c = tuple(int(v * (1 - d)) for v in c)
            for dx in range(4):
                px[x + dx, y] = c
    return im.convert("RGBA")


def _wrap(d, tekst, font, maxw):
    regels = []
    for alinea in tekst.split("\n"):
        huidig = ""
        for woord in alinea.split():
            test = (huidig + " " + woord).strip()
            if d.textlength(test, font=font) <= maxw or not huidig:
                huidig = test
            else:
                regels.append(huidig)
                huidig = woord
        regels.append(huidig)
    return regels


def logo_wit() -> Image.Image:
    """Eenkleurige variant van het logo voor op het blauwe verloop: schild wit met uitgespaard slot,
    tekst wit en '.com' lichtblauw. Geen vlak eromheen (eigenaar 19 dec 2026)."""
    import numpy as np
    a = np.array(Image.open(ROOT / "assets" / "logo-origineel.png").convert("RGBA")).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    blauw = (b > 200) & (r < 80)
    wit = (r > 200) & (g > 200) & (b > 200)
    out = np.zeros_like(a)
    icoon = np.zeros(al.shape, bool); icoon[:, :330] = True  # schild + slot staan links van x=330
    out[..., :3] = 255
    out[..., 3] = np.where(icoon, al, 0)                               # schild + slot -> wit
    out[..., 3] = np.where(~icoon & wit, al, out[..., 3])              # woordmerk -> wit
    lb = ~icoon & blauw                                                # '.com' -> lichtblauw
    for j, v in enumerate(LICHTBLAUW): out[..., j] = np.where(lb, v, out[..., j])
    out[..., 3] = np.where(lb, al, out[..., 3])
    im = Image.fromarray(out.clip(0, 255).astype("uint8"), "RGBA")
    # strak sleutelgat uitsparen (het origineel heeft een zacht verloop dat wit-op-wit niet werkt)
    gat = Image.new("L", im.size, 0); gd = ImageDraw.Draw(gat)
    gd.ellipse([152, 250, 178, 276], fill=255); gd.polygon([(158, 268), (172, 268), (176, 302), (154, 302)], fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), 255 - np.array(gat))))
    return im.crop(im.getbbox())


def _logo(im: Image.Image, y: int = 210, breedte: int = 520):
    lg = logo_wit()
    lg = lg.resize((breedte, int(lg.height * breedte / lg.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - breedte) // 2, y))
    return y + lg.height


def _label(d, y, tekst, waarschuwing=False):
    f = _f(700, 46)
    w = d.textlength(tekst.upper(), font=f)
    bg, fg = (ROOD, WIT) if waarschuwing else (WIT, MERK)
    d.rounded_rectangle([(W - w) / 2 - 36, y, (W + w) / 2 + 36, y + 80], 40, fill=bg)
    d.text(((W - w) / 2, y + 12), tekst.upper(), font=f, fill=fg)
    return y + 80 + 50


def kaart(regels, pad, handle="@cybersecuritynieuws", waarschuwing=False, volg=True):
    """Maak een eindkaart. regels = lijst van (soort, tekst)."""
    im = achtergrond()
    d = ImageDraw.Draw(im)
    _logo(im)

    # inhoud verticaal centreren tussen logo en voetregel; te veel tekst -> alles kleiner
    boven, onder = 470, 1400
    for schaal in (1.0, 0.92, 0.85, 0.78, 0.72, 0.66):
        blokken, totaal = [], 0
        for soort, tekst in regels:
            if soort == "label":
                blokken.append((soort, tekst, None, None)); totaal += 130
                continue
            g, s, kleur, lh, na = STIJL[soort]
            s = int(s * schaal); na = int(na * schaal)
            f = _f(g, s)
            lines = _wrap(d, tekst, f, 900)
            blokken.append((soort, lines, f, (kleur, int(s * lh), na)))
            totaal += int(s * lh) * len(lines) + na
        if totaal <= onder - boven:
            break
    y = boven + max(0, (onder - boven - totaal) // 2)

    for soort, lines, f, meta in blokken:
        if soort == "label":
            y = _label(d, y, lines, waarschuwing)
            continue
        kleur, lh, na = meta
        for line in lines:
            w = d.textlength(line, font=f)
            d.text(((W - w) / 2, y), line, font=f, fill=kleur)
            y += lh
        y += na

    # voetregel: website + volg-knop (boven de app-knoppen)
    fw = _f(600, 40)
    site = "cybersecuritynieuws.com"
    w = d.textlength(site, font=fw)
    d.text(((W - w) / 2, 1440), site, font=fw, fill=LICHTBLAUW)
    if volg:
        fp = _f(700, 46)
        t = "Volg " + handle
        w = d.textlength(t, font=fp)
        d.rounded_rectangle([(W - w) / 2 - 40, 1505, (W + w) / 2 + 40, 1595], 45, fill=WIT)
        d.text(((W - w) / 2, 1519), t, font=fp, fill=MERK)
    im.convert("RGB").save(pad)
    return pad
