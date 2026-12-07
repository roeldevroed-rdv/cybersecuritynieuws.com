"""Vaste cover (1200x675) voor interviews in de opmaak van het interview met Patrick Goedhart: links logo, label,
naam, quote, functie en bedrijfslogo (wit); rechts de foto groot, met verloop. Eén opmaak voor alle interviews
(wens eigenaar 7 dec 2026).

  python -m tools.interviewcover <slug-naam> "<Naam>" "<quote>" "<functie>" <foto> [--logo pad] [--crop x,y,w,h] [--focus 0-1]
  → static/img/interviews/<slug-naam>-cover.jpg

--crop: uitsnede uit de foto (linksboven x,y, breedte w, hoogte h), standaard de hele foto.
--focus: horizontale positie van het gezicht in de foto (0 = links, 1 = rechts); standaard automatisch via
         gezichtsherkenning (OpenCV), zodat de persoon midden in het fotovlak staat.
--logo: bedrijfslogo voor donkere achtergrond (wit/licht, transparant PNG).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from pipeline.covers import BG, BLUE, INK, MUTED, _font, _wrap, draw_logo

ROOT = Path(__file__).resolve().parent.parent
LIGHT = (205, 210, 218)
QUOTE = (120, 190, 255)
FOTO_X = 640   # foto begint hier (verloop loopt nog 200 px door)
TEKST_B = 540  # maximale tekstbreedte links (56 + 540 < FOTO_X)


def _gezicht_x(img: Image.Image) -> float:
    """Horizontale positie (0-1) van het grootste gezicht, zodat de persoon midden in het fotovlak staat.
    Gebruikt OpenCV als dat geïnstalleerd is (pip install opencv-python-headless); anders het midden."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("OpenCV niet gevonden: persoon wordt niet automatisch gecentreerd (gebruik --focus).")
        return 0.5
    grijs = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2GRAY)
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cascade.detectMultiScale(grijs, scaleFactor=1.1, minNeighbors=6, minSize=(60, 60))
    if len(faces) == 0:
        print("Geen gezicht gevonden: midden van de foto gebruikt (gebruik --focus om bij te sturen).")
        return 0.5
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return (x + w / 2) / img.width


def make(out: Path, naam: str, quote: str, functie: str, foto: Path, logo: Path | None = None,
         crop: tuple[int, ...] | None = None, focus: float | None = None) -> None:
    W, H = 1200, 675
    img = Image.new("RGBA", (W, H), BG + (255,))
    src = Image.open(foto).convert("RGB")
    if crop:
        x, y, w, h = crop
        src = src.crop((x, y, x + w, y + h))
    # grote foto rechts, met verloop naar de donkere achtergrond (opmaak interview Patrick Goedhart)
    pw = round(src.width * H / src.height)
    p = src.resize((pw, H), Image.LANCZOS)
    if src.height < H / 2:  # kleine foto: iets verscherpen na vergroten
        p = p.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    if focus is None:
        focus = _gezicht_x(p)
    # foto begint nooit vóór FOTO_X, zodat naam en quote volledig op de donkere achtergrond staan
    if pw > W - FOTO_X:
        keep = W - FOTO_X
        left = min(max(0, round(focus * pw - keep / 2)), pw - keep)
        p = p.crop((left, 0, left + keep, H))
        pw = keep
    px = W - pw
    img.alpha_composite(p.convert("RGBA"), (px, 0))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(grad)
    for xx in range(px, px + 200):
        g.line([(xx, 0), (xx, H)], fill=BG + (int(255 * (1 - (xx - px) / 200)),))
    img.alpha_composite(grad)

    d = ImageDraw.Draw(img)
    draw_logo(img, 56, 56, 0.75)
    pf = _font("Carlito-Bold.ttf", 24)
    tw = d.textlength("INTERVIEW", font=pf)
    d.rounded_rectangle([56, 170, 56 + tw + 28, 208], radius=19, fill=BLUE)
    d.text((70, 174), "INTERVIEW", font=pf, fill="white")
    d.text((56, 232), "In gesprek met", font=_font("Carlito-Regular.ttf", 32), fill=LIGHT)
    size = 62
    nf = _font("Caladea-Bold.ttf", size)
    while d.textlength(naam, font=nf) > TEKST_B and size > 40:
        size -= 2
        nf = _font("Caladea-Bold.ttf", size)
    d.text((56, 270), naam, font=nf, fill=INK)
    qf = _font("Caladea-Bold.ttf", 36)
    lines = _wrap(d, f"“{quote}”", qf, TEKST_B)
    if len(lines) > 3:
        qf = _font("Caladea-Bold.ttf", 31)
        lines = _wrap(d, f"“{quote}”", qf, TEKST_B)
    y = 362
    for ln in lines:
        d.text((56, y), ln, font=qf, fill=QUOTE)
        y += qf.size + 8
    d.text((56, y + 12), functie, font=_font("Carlito-Regular.ttf", 26), fill=LIGHT)
    if logo:
        lg = Image.open(logo).convert("RGBA")
        # alle logo's even breed (zoals Mimecast), hoge logo's begrensd op 52 px
        lw = 210
        lh = round(lg.height * lw / lg.width)
        if lh > 52:
            lh, lw = 52, round(lg.width * 52 / lg.height)
        img.alpha_composite(lg.resize((lw, lh), Image.LANCZOS), (56, min(y + 56, 612 - lh)))
    d.text((56, 622), "cybersecuritynieuws.com", font=_font("Carlito-Regular.ttf", 22), fill=MUTED)
    img.convert("RGB").save(out, quality=90)


def main() -> None:
    args = [a for a in sys.argv[1:]]
    logo = crop = None
    if "--logo" in args:
        i = args.index("--logo"); logo = Path(args[i + 1]); del args[i:i + 2]
    focus = None
    if "--focus" in args:
        i = args.index("--focus"); focus = float(args[i + 1]); del args[i:i + 2]
    if "--crop" in args:
        i = args.index("--crop"); crop = tuple(int(v) for v in args[i + 1].split(",")); del args[i:i + 2]
    slug, naam, quote, functie, foto = args
    out = ROOT / "static" / "img" / "interviews" / f"{slug}-cover.jpg"
    make(out, naam, quote, functie, Path(foto), logo, crop, focus)
    print(out)


if __name__ == "__main__":
    main()
