"""Omslag (cover) per reel in de huisstijl: merkverloop, wit logo, label als witte pil, grote kop,
onderin de presentator of een groot teken. Alle tekst staat in het middelste 3:4-vlak (y 240-1680),
want het profielraster van Instagram en TikTok snijdt boven en onder af.

    from tools.reel_omslag import omslag, plak_achteraan
    omslag('omslag.jpg', 'Datalek', 'Efteling gehackt.', 'Jouw gegevens ook?', persoon='kort.mp4', moment=1.2)
    omslag('omslag.jpg', 'Top 5 van 2026', 'De grootste hacks', 'van het jaar', groot='#1?')
    t = plak_achteraan('tiktok.mp4', 'omslag.jpg', 'tiktok-omslag.mp4')   # -> thumbnail_at_seconds voor TikTok

Instagram: upload de jpg als asset en geef thumbnail_asset_id (max. 2 MB, JPEG).
TikTok: neemt alleen een moment uit de video; daarom staat de omslag 0,2 s achteraan."""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
if __package__ in (None, ''): sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.reel_eindkaart import achtergrond, logo_wit, _f, _wrap, _label, W, H, WIT, LICHTBLAUW


def omslag(uit, label, kop, accent='', persoon=None, moment=1.0, groot=None, waarschuwing=False):
    im = achtergrond()
    if persoon:  # foto of beeld uit de video, onderin, met zachte overgang naar het blauw
        if str(persoon).endswith('.mp4'):
            f = Path(tempfile.mkdtemp()) / 'p.png'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(moment), '-i', str(persoon), '-frames:v', '1', str(f)], check=True)
            persoon = f
        p = Image.open(persoon).convert('RGBA'); p = p.resize((W, int(p.height * W / p.width)), Image.LANCZOS)
        y0 = 920; p = p.crop((0, 60, W, 60 + H - y0))
        m = Image.new('L', p.size, 255); md = ImageDraw.Draw(m)
        for i in range(170): md.line([(0, i), (W, i)], fill=int(255 * i / 170))
        p.putalpha(m); im.alpha_composite(p, (0, y0))
    d = ImageDraw.Draw(im)
    lg = logo_wit(); lg = lg.resize((380, int(lg.height * 380 / lg.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - 380) // 2, 280))
    y = _label(d, 430, label, waarschuwing) - 14
    for s in range(136, 60, -4):  # zo groot mogelijk binnen het vlak
        f = _f(700, s); r = [(x, WIT) for x in _wrap(d, kop, f, 940)] + ([(x, LICHTBLAUW) for x in _wrap(d, accent, f, 940)] if accent else [])
        if len(r) * s * 1.08 <= 960 - y and all(d.textlength(x, font=f) <= 940 for x, _ in r): break
    for x, k in r:
        d.text((W / 2, y), x, font=f, fill=k, anchor='mt', stroke_width=2, stroke_fill=(0, 60, 180)); y += int(s * 1.08)
    if groot:
        for s in range(560, 100, -20):
            f = _f(700, s)
            if d.textlength(groot, font=f) <= 900: break
        d.text((W / 2, 1300), groot, font=f, fill=WIT, anchor='mm')
    im.convert('RGB').save(uit, quality=90)


def omslag_roel(uit, video, moment, groot, regels, midden=590, schaal=1.62):
    """Vast ontwerp voor eigen video's van Roel (eigenaar 30 dec 2026): donkerblauw, logo, 1 groot geel woord of
    getal, max. 2 korte witte regels, en onderin een echt beeld uit de opname (niet uitgeknipt).
    video = liggende opname 1280x720, midden = x van het gezicht daarin. Kies een moment met open ogen, blik in de camera.
    omslag_roel('omslag.jpg', 'ruw.mp4', 10.4, '2027', ['Dit moet je', 'gewoon doen'])"""
    from PIL import ImageEnhance, ImageFilter
    f = Path(tempfile.mkdtemp()) / 'p.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(moment), '-i', str(video), '-frames:v', '1', '-vf', 'scale=1280:720', str(f)], check=True)
    c = Image.new('RGBA', (W, H), (6, 16, 38, 255))
    p = ImageEnhance.Contrast(ImageEnhance.Brightness(Image.open(f).convert('RGB')).enhance(1.08)).enhance(1.08)
    p = p.resize((int(1280 * schaal), int(720 * schaal)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2)).convert('RGBA')
    m = Image.new('L', p.size, 255); d = ImageDraw.Draw(m)
    for i in range(330): d.line([(0, i), (p.width, i)], fill=int(255 * (i / 330) ** 1.4))
    p.putalpha(m); v = Image.new('RGBA', c.size, (0, 0, 0, 0)); v.paste(p, (int(W / 2 - midden * schaal), H - p.height + 45)); c.alpha_composite(v)
    lg = logo_wit(); lg = lg.resize((360, int(lg.height * 360 / lg.width)), Image.LANCZOS); c.alpha_composite(lg, ((W - 360) // 2, 275))
    d = ImageDraw.Draw(c)
    for s in range(340, 120, -10):
        if d.textlength(groot, font=_f(700, s)) <= 940: break
    d.text((W / 2, 375 + (340 - s) // 2), groot, font=_f(700, s), fill=(255, 214, 51), anchor='mt')
    for i, r in enumerate(regels[:2]):
        g = next(g for g in range(108, 40, -4) if d.textlength(r, font=_f(700, g)) <= 940)
        d.text((W / 2, 670 + i * 110), r, font=_f(700, g), fill=WIT, anchor='mt')
    c.convert('RGB').save(uit, quality=91)


def plak_achteraan(video, beeld, uit, duur=0.2):
    """Zet de omslag als laatste beelden in de video. Geeft de seconde terug voor thumbnail_at_seconds."""
    lengte = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=duration', '-of', 'csv=p=0', str(video)],
                                  capture_output=True, text=True, check=True).stdout.strip())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-loop', '1', '-t', str(duur), '-i', str(beeld), '-filter_complex',
                    '[0:v]fps=30,format=yuv420p,setsar=1[a];[1:v]scale=1080:1920,fps=30,format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v];[0:a]apad[s]',
                    '-map', '[v]', '-map', '[s]', '-t', str(lengte + duur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', str(uit)], check=True)
    return round(lengte + duur / 2, 2)
