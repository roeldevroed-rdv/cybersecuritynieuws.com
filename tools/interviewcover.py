"""Vaste cover (1200x675) voor interviews: links logo, label, naam, quote en functie; rechts een rond portret
met daaronder het bedrijfslogo. Eén opmaak voor alle interviews (wens eigenaar 7 dec 2026).

  python -m tools.interviewcover <slug-naam> "<Naam>" "<quote>" "<functie>" <foto> [--logo pad] [--crop x,y,w]
  → static/img/interviews/<slug-naam>-cover.jpg

--crop: vierkante uitsnede uit de foto (linksboven x,y en breedte w), standaard het midden.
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
         crop: tuple[int, int, int] | None = None) -> None:
    W, H = 1200, 675
    img = Image.new("RGBA", (W, H), BG + (255,))
    # rond portret rechts met blauwe gloed en ring
    D, cx, cy = 360, 945, 285
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - 230, cy - 230, cx + 230, cy + 230], fill=BLUE + (80,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(70)))
    src = Image.open(foto).convert("RGB")
    if crop:
        x, y, w = crop
    else:
        w = min(src.size); x, y = (src.width - w) // 2, (src.height - w) // 2
    p = src.crop((x, y, x + w, y + w)).resize((D, D), Image.LANCZOS)
    mask = Image.new("L", (D * 4, D * 4), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, D * 4 - 1, D * 4 - 1], fill=255)
    mask = mask.resize((D, D), Image.LANCZOS)
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([cx - D // 2 - 8, cy - D // 2 - 8, cx + D // 2 + 8, cy + D // 2 + 8], fill=BLUE + (255,))
    img.alpha_composite(ring)
    img.paste(p, (cx - D // 2, cy - D // 2), mask)
    if logo:
        lg = Image.open(logo).convert("RGBA")
        lh = 40
        lw = int(lg.width * lh / lg.height)
        if lw > 300:
            lw, lh = 300, int(lg.height * 300 / lg.width)
        img.alpha_composite(lg.resize((lw, lh), Image.LANCZOS), (cx - lw // 2, cy + D // 2 + 42))

    d = ImageDraw.Draw(img)
    draw_logo(img, 56, 56, 0.75)
    pf = _font("Carlito-Bold.ttf", 24)
    tw = d.textlength("INTERVIEW", font=pf)
    d.rounded_rectangle([56, 160, 56 + tw + 28, 198], radius=19, fill=BLUE)
    d.text((70, 164), "INTERVIEW", font=pf, fill="white")
    d.text((56, 222), "In gesprek met", font=_font("Carlito-Regular.ttf", 32), fill=LIGHT)
    nf = _font("Caladea-Bold.ttf", 58)
    y = 262
    for ln in _wrap(d, naam, nf, 620):
        d.text((56, y), ln, font=nf, fill=INK)
        y += 64
    qf = _font("Caladea-Bold.ttf", 34)
    y += 18
    for ln in _wrap(d, f"“{quote}”", qf, 600):
        d.text((56, y), ln, font=qf, fill=QUOTE)
        y += 42
    ff = _font("Carlito-Regular.ttf", 26)
    for ln in _wrap(d, functie, ff, 600):
        d.text((56, y + 14), ln, font=ff, fill=LIGHT)
        y += 32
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
