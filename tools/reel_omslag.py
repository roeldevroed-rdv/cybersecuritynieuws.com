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


def _masker(beeld):
    """Uitknippen met twee gratis modellen (rembg-releases, eenmalig gedownload naar ~/.cache): isnet voor hoofd en haar,
    human_seg alleen rechtsonder voor de mouw (die pakt elders ook de autostoel mee)."""
    import urllib.request
    import cv2, numpy as np, onnxruntime as ort
    cache = Path.home() / '.cache' / 'rembg'; cache.mkdir(parents=True, exist_ok=True)
    rgb = cv2.cvtColor(beeld, cv2.COLOR_BGR2RGB); h, w = rgb.shape[:2]; r = []
    for naam, s, m, d in (('isnet-general-use', 1024, .5, 1.), ('u2net_human_seg', 320, np.array([.485, .456, .406]), np.array([.229, .224, .225]))):
        f = cache / f'{naam}.onnx'
        if not f.exists():
            tmp = f.with_suffix('.deel'); urllib.request.urlretrieve(f'https://github.com/danielgatis/rembg/releases/download/v0.0.0/{naam}.onnx', tmp); tmp.rename(f)
        k = ort.InferenceSession(str(f), providers=['CPUExecutionProvider'])
        x = ((cv2.resize(rgb, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 - m) / d).transpose(2, 0, 1)[None].astype(np.float32)
        y = k.run(None, {k.get_inputs()[0].name: x})[0][0, 0]; y = (y - y.min()) / (y.max() - y.min())
        r.append(cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1))
    m = np.clip((r[0] - .5) / .4, 0, 1); z = np.zeros_like(m); z[int(h * .625):, int(w * .54):] = 1
    m = np.maximum(m, z * np.clip((r[1] - .5) / .4, 0, 1))
    n, l, st, _ = cv2.connectedComponentsWithStats((m > .4).astype(np.uint8))
    m = np.where(cv2.dilate((l == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((5, 5))) > 0, m, 0)
    m = cv2.GaussianBlur(cv2.erode(m.astype(np.float32), np.ones((3, 3))), (0, 0), 1.1)
    return Image.fromarray((m * 255).clip(0, 255).astype(np.uint8))


def omslag_roel(uit, video, moment, label, kop, accent):
    """Vaste omslag voor eigen video's van Roel (eigenaar 30 dec 2026): zelfde blauwe stijl als omslag(), met Roel
    uitgeknipt. moment = seconde in de liggende opname: ogen open, blik recht in de camera; laat Roel uit 3 momenten kiezen en controleer de randen (een paar honderdsten eerder of later scheelt soms).
    omslag_roel('omslag.jpg', 'ruw.mp4', 34.17, 'Goed voornemen', 'Bescherm je', 'data in 2027.')"""
    import cv2
    from PIL import ImageEnhance, ImageFilter
    f = Path(tempfile.mkdtemp()) / 'p.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(moment), '-i', str(video), '-frames:v', '1', '-vf', 'scale=1280:720', str(f)], check=True)
    b = cv2.imread(str(f))
    g = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml').detectMultiScale(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(170, 170))
    if not len(g): raise SystemExit('Geen gezicht gevonden: kies een ander moment.')
    x, _, w, _ = max(g, key=lambda q: q[2]); k = max(1.45, min(480 / w, 1.95))
    omslag(f, label, kop, accent); c = Image.open(f).convert('RGBA')
    p = ImageEnhance.Contrast(ImageEnhance.Brightness(Image.fromarray(cv2.cvtColor(b, cv2.COLOR_BGR2RGB))).enhance(1.08)).enhance(1.08).convert('RGBA')
    p.putalpha(_masker(b)); p = p.resize((int(1280 * k), int(720 * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    v = Image.new('RGBA', c.size, (0, 0, 0, 0)); v.paste(p, (int(W / 2 - (x + w / 2) * k), H - p.height + 20))
    gl = Image.new('RGBA', c.size, WIT[:3] + (0,)); gl.putalpha(v.split()[3].point(lambda q: int(q * .7)).filter(ImageFilter.GaussianBlur(26)))
    c.alpha_composite(gl); c.alpha_composite(v); c.convert('RGB').save(uit, quality=91)


def plak_achteraan(video, beeld, uit, duur=0.2):
    """Zet de omslag als laatste beelden in de video. Geeft de seconde terug voor thumbnail_at_seconds."""
    lengte = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=duration', '-of', 'csv=p=0', str(video)],
                                  capture_output=True, text=True, check=True).stdout.strip())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-loop', '1', '-t', str(duur), '-i', str(beeld), '-filter_complex',
                    '[0:v]fps=30,format=yuv420p,setsar=1[a];[1:v]scale=1080:1920,fps=30,format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v];[0:a]apad[s]',
                    '-map', '[v]', '-map', '[s]', '-t', str(lengte + duur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', str(uit)], check=True)
    return round(lengte + duur / 2, 2)
