"""Vaste cover (1200x675) voor interviews in de opmaak van het interview met Patrick Goedhart: links logo, label,
naam, quote, functie en bedrijfslogo (wit); rechts de foto groot, met verloop. Eén opmaak voor alle interviews
(wens eigenaar 7 dec 2026).

  python -m tools.interviewcover <slug-naam> "<Naam>" "<quote>" "<functie>" <foto> [--logo pad] [--crop x,y,w,h]
  → static/img/interviews/<slug-naam>-cover.jpg

--crop: uitsnede uit de foto (linksboven x,y, breedte w, hoogte h), standaard de hele foto.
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


def make(out: Path, naam: str, quote: str, functie: str, foto: Path, logo: Path | None = None,
         crop: tuple[int, ...] | None = None) -> None:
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
    px = W - pw + 20
    img.alpha_composite(p.convert("RGBA"), (px, 0))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(grad)
    for xx in range(px, px + 260):
        g.line([(xx, 0), (xx, H)], fill=BG + (int(255 * (1 - (xx - px) / 260)),))
    img.alpha_composite(grad)

    d = ImageDraw.Draw(img)
    draw_logo(img, 56, 56, 0.75)
    pf = _font("Carlito-Bold.ttf", 24)
    tw = d.textlength("INTERVIEW", font=pf)
    d.rounded_rectangle([56, 170, 56 + tw + 28, 208], radius=19, fill=BLUE)
    d.text((70, 174), "INTERVIEW", font=pf, fill="white")
    d.text((56, 232), "In gesprek met", font=_font("Carlito-Regular.ttf", 32), fill=LIGHT)
    nf = _font("Caladea-Bold.ttf", 62)
    if d.textlength(naam, font=nf) > min(560, px + 60):
        nf = _font("Caladea-Bold.ttf", 52)
    d.text((56, 270), naam, font=nf, fill=INK)
    qf = _font("Caladea-Bold.ttf", 36)
    lines = _wrap(d, f"“{quote}”", qf, 560)
    if len(lines) > 3:
        qf = _font("Caladea-Bold.ttf", 31)
        lines = _wrap(d, f"“{quote}”", qf, 560)
    y = 362
    for ln in lines:
        d.text((56, y), ln, font=qf, fill=QUOTE)
        y += qf.size + 8
    d.text((56, y + 12), functie, font=_font("Carlito-Regular.ttf", 26), fill=LIGHT)
    if logo:
        lg = Image.open(logo).convert("RGBA")
        lh = 34
        lw = int(lg.width * lh / lg.height)
        if lw > 260:
            lw, lh = 260, int(lg.height * 260 / lg.width)
        img.alpha_composite(lg.resize((lw, lh), Image.LANCZOS), (56, y + 62))
    d.text((56, 622), "cybersecuritynieuws.com", font=_font("Carlito-Regular.ttf", 22), fill=MUTED)
    img.convert("RGB").save(out, quality=90)


def main() -> None:
    args = [a for a in sys.argv[1:]]
    logo = crop = None
    if "--logo" in args:
        i = args.index("--logo"); logo = Path(args[i + 1]); del args[i:i + 2]
    if "--crop" in args:
        i = args.index("--crop"); crop = tuple(int(v) for v in args[i + 1].split(",")); del args[i:i + 2]
    slug, naam, quote, functie, foto = args
    out = ROOT / "static" / "img" / "interviews" / f"{slug}-cover.jpg"
    make(out, naam, quote, functie, Path(foto), logo, crop)
    print(out)


if __name__ == "__main__":
    main()
