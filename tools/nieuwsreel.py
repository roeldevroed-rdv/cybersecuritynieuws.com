"""Maakt van een presentatorvideo (bijv. HeyGen-avatar) een nieuwsreel in huisstijl.

  python -m tools.nieuwsreel <video.mp4> <slug> <script.txt> [--uit pad.mp4] [--social --haak "Korte haak?"]

--tiktok: afsluiter "Volg @cybersecuritynieuws.com" (TikTok-handle) i.p.v. @cybersecuritynieuws (Instagram).
--social (Instagram/TikTok): geen opener, begroeting ("Hoi, ik ben ...") eruit geknipt, grote haak-tekst
de eerste 2,8 s, grotere ondertitels hoger in beeld (*kernwoorden* in script.txt worden geel), geluidseffecten
(whoosh bij de haak, pop bij tussenbeelden, klap bij een stempel), cover <uit>-cover.jpg; afsluiter blijft. Met --zoom: vloeiende zooms per zin.
--broll spec.json: eigen bewegende cyber-graphics als tussenbeeld over een regel van het script, bijv.
  [{"regel": 4, "type": "getal", "tekst": "18 TB", "sub": "aan data gestolen?"},
   {"regel": 6, "tot": 7, "type": "stempel", "tekst": "Claim niet\nbevestigd", "sub": "..."},  (rood, over de presentator)
   {"regel": 5, "type": "lijst", "kop": "Wat zou er buit zijn?", "items": ["..."], "badge": "Niet bevestigd"},
   {"regel": 4, "type": "logos", "kop": "Tijdelijk onbruikbaar", "items": [{"logo": "bol.png", "woord": "bol"}, ...]}]
  (logos: witte kaarten over de presentator; elk logo verschijnt als het merk in die regel genoemd wordt)
   {"regel": 2, "tot": 3, "type": "bericht", "afzender": "Hotel Reserveringen", "tekst": "...", "link": "boeking-check.example"}
  (bericht: nagemaakt chatbericht op telefoonscherm voor 'Echt of nep?'; nooit echte namen/nummers)

- Opener (±4 s): logo, rubriek, korte kop met blauw gemarkeerde woorden, eigen nieuwstune (tikkende puls + akkoordslagen).
- Ondertiteling in huisstijl (wit op merkblauw), getimed op de pauzes in de spraak: elke zin uit
  script.txt (één regel of zin per spraakblok) hoort bij één spraakblok; binnen een regel kun je met ' | ' deelzinnen scheiden die op kortere pauzes worden getimed. Klopt het aantal niet, dan wordt per tekenaantal verdeeld.
- Logo linksboven; naambalk met de presentator (PRESENTATOR) in de eerste seconden. AI-vermelding staat in het bijschrift en via het AI-label van Instagram (niet in beeld).
- Afsluiter (±3,5 s): slotakkoorden van de tune, logo, "Lees het hele artikel op cybersecuritynieuws.com", "Volg @cybersecuritynieuws".
Een eventueel watermerk van de videodienst blijft zichtbaar (wordt niet afgedekt).
Uitvoer: 1080x1920, 30 fps, AAC; standaard content/instagram/<slug>/reel.mp4.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from pipeline.covers import BG, BLUE, DANGER, _font, draw_logo

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, SR = 1080, 1920, 30, 48000
WIT = (255, 255, 255)


# ---------- timing ----------

def speech_blocks(video: Path, pauze: float = 0.35, noise: int = -35) -> list[tuple[float, float]]:
    out = subprocess.run(["ffmpeg", "-i", str(video), "-af", f"silencedetect=noise={noise}dB:d={pauze}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    dur = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).group(3)) + \
        60 * float(re.search(r"Duration: (\d+):(\d+)", out).group(2))
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    blocks, t = [], 0.0
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s - t > 0.15:
            blocks.append((t, s))
        t = e
    if dur - t > 0.15:
        blocks.append((t, dur))
    return blocks


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text.strip()))
    return [p for p in parts if p]


def align(sents: list[str], blocks: list[tuple[float, float]]) -> list[tuple[float, float, str]]:
    if len(sents) == len(blocks):
        return [(a, b, s) for (a, b), s in zip(blocks, sents)]
    # anders: totale spraaktijd evenredig verdelen naar tekenaantal
    t0, t1 = blocks[0][0], blocks[-1][1]
    total = sum(len(s) for s in sents)
    out, t = [], t0
    for s in sents:
        d = (t1 - t0) * len(s) / total
        out.append((t, t + d, s)); t += d
    return out


def chunks(text: str, max_chars: int = 30) -> list[str]:
    """Zin in ondertitelregels van max. 2 regels (*kernwoorden* per woord markeren)."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur.replace("*", "")) + 1 + len(w.replace("*", "")) > max_chars:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return [" \n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]


# ---------- beeld ----------

GEEL = (255, 214, 0)


def subtitle_png(text: str, path: Path, big: bool = False) -> None:
    """Ondertitel wit op merkblauw; in de social-versie (big) worden woorden tussen *sterretjes* geel
    (kernwoorden, Instagram/TikTok). Zonder big (LinkedIn-versie) alles wit."""
    if not big:
        text = text.replace("*", "")
    f = _font("Carlito-Bold.ttf", 66 if big else 58)
    lh = 94 if big else 84
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines = [l.strip() for l in text.split("\n")]
    img = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 240 - len(lines) * lh
    for l in lines:
        plain = l.replace("*", "")
        tw = probe.textlength(plain, font=f)
        x = (W - tw) / 2
        d.rounded_rectangle([x - 22, y, x + tw + 22, y + lh - 10], radius=10, fill=BLUE + (235,))
        geel = False
        for k, part in enumerate(l.split("*")):
            if k:
                geel = not geel
            if part:
                d.text((x, y + 5), part, font=f, fill=GEEL if geel else WIT)
                x += probe.textlength(part, font=f)
        y += lh
    img.save(path)


VOLG = "@cybersecuritynieuws"  # --tiktok: "@cybersecuritynieuws.com" (TikTok-handle)
ZOOM = False  # --zoom: vloeiende zooms in de social-versie (standaard uit, op verzoek eigenaar)
PAUZE, NOISE = 0.35, -35  # aan te passen met --pauze 0.15 (fijnere zinsdelen)
PRESENTATOR = "Sophie Carter"  # vaste (fictieve) AI-presentator van CyberSecurityNieuws


def naambalk_png(path: Path, naam: str = PRESENTATOR, sub: str = "CyberSecurityNieuws") -> None:
    """Naambalk (lower third) zoals bij tv-nieuws: naam op merkblauw, kanaal eronder."""
    f1, f2 = _font("Carlito-Bold.ttf", 52), _font("Carlito-Regular.ttf", 34)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    w1, w2 = probe.textlength(naam, font=f1), probe.textlength(sub, font=f2)
    img = Image.new("RGBA", (W, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 60
    d.rectangle([x, 10, x + w1 + 56, 84], fill=BLUE + (245,))
    d.rectangle([x, 10, x + 10, 84], fill=WIT)
    d.text((x + 32, 18), naam, font=f1, fill=WIT)
    d.rectangle([x, 84, x + w2 + 56, 136], fill=(17, 19, 23, 230))
    d.text((x + 32, 90), sub, font=f2, fill=(220, 226, 234))
    img.save(path)


def label_png(path: Path) -> None:
    f = _font("Carlito-Bold.ttf", 30)
    txt = "AI-PRESENTATOR"
    tw = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f))
    img = Image.new("RGBA", (tw + 40, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, tw + 39, 51], radius=26, fill=(17, 19, 23, 200))
    d.ellipse([16, 20, 28, 32], fill=BLUE)
    d.text((34, 9), txt[0:], font=f, fill=WIT)
    big = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    draw_logo(big, 48, 60, 1.25)
    big.save(path)  # geen AI-label in beeld (op verzoek eigenaar): vermelding in bijschrift + Instagram-AI-label


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _kop(d, words, hl, f, x0, y, maxw, alpha):
    sp = d.textlength(" ", font=f)
    lines, cur = [], []
    for i, w in enumerate(words):
        if cur and d.textlength(" ".join(x for _, x in cur + [(i, w)]), font=f) > maxw:
            lines.append(cur); cur = []
        cur.append((i, w))
    lines.append(cur)
    lh = int(f.size * 1.2)
    for line in lines:
        x = x0
        for i, w in line:
            tw = d.textlength(w, font=f)
            if i in hl:
                ext = sp if (i + 1) in hl and line[-1][0] != i else 0
                d.rectangle([x - 10, y + 0.12 * f.size, x + tw + ext + 10, y + 1.14 * f.size], fill=BLUE + (alpha,))
            x += tw + sp
        x = x0
        for i, w in line:
            d.text((x, y), w, font=f, fill=WIT + (alpha,))
            x += d.textlength(w, font=f) + sp
        y += lh
    return y


def card_frames(a: dict, kind: str, secs: float):
    """Opener of afsluiter als reeks frames (RGB-bytes)."""
    from tools.instagram import _background, _highlights
    bg = _background(W, H, a["slug"] + kind)
    cats = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["categories"]
    n = int(secs * FPS)
    title = a.get("ig_title") or a["title"]
    words = title.split()
    hl = _highlights(a, words)
    for fi in range(n):
        t = fi / FPS
        img = bg.copy()
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        # horizontale "nieuwsbalk" die binnen schuift
        p = _ease(t / (1.45 if kind == "open" else 0.6))
        d.rectangle([0, 0, int(W * p), 14], fill=BLUE)
        if kind == "open":
            # beeld valt samen met de akkoordslagen van de tune (1,5 / 2,0 / 2,5 s)
            pl = _ease((t - 1.45) / 0.35)
            logo = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
            draw_logo(logo, 0, 0, 3.2)
            bb = logo.getbbox()
            logo = logo.crop(bb)
            al = logo.getchannel("A").point(lambda v: int(v * pl)); logo.putalpha(al)
            layer.alpha_composite(logo, ((W - logo.width) // 2, int(560 - 30 * (1 - pl))))
            pc = _ease((t - 1.95) / 0.3)
            cat = (cats.get(a.get("category"), "") or "").upper()
            if a.get("exploited"):
                cat = "ACTIEF MISBRUIKT"
            if cat and pc > 0:
                fc = _font("Carlito-Bold.ttf", 40)
                tw = d.textlength(cat, font=fc)
                d.rounded_rectangle([96, 860, 96 + tw + 44, 922], radius=31,
                                    fill=(DANGER if a.get("exploited") else BLUE) + (int(255 * pc),))
                d.text((118, 866), cat, font=fc, fill=WIT + (int(255 * pc),))
            pk = _ease((t - 2.45) / 0.4)
            if pk > 0:
                _kop(d, words, hl, _font("Caladea-Bold.ttf", 92), 96, int(960 + 40 * (1 - pk)), W - 192, int(255 * pk))
        else:
            pl = _ease((t - 0.7) / 0.35)
            logo = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
            draw_logo(logo, 0, 0, 3.2)
            logo = logo.crop(logo.getbbox())
            al = logo.getchannel("A").point(lambda v: int(v * pl)); logo.putalpha(al)
            layer.alpha_composite(logo, ((W - logo.width) // 2, 640))
            p2 = _ease((t - 1.2) / 0.4)
            f1, f2 = _font("Caladea-Bold.ttf", 66), _font("Carlito-Regular.ttf", 46)
            for txt, f, y in ((SLOT, f1, 960), ("cybersecuritynieuws.com", f1, 1040)):
                tw = d.textlength(txt, font=f)
                d.text(((W - tw) / 2, y), txt, font=f, fill=WIT + (int(255 * p2),))
            p3 = _ease((t - 1.6) / 0.4)
            txt = "Volg " + VOLG
            fv = _font("Carlito-Bold.ttf", 46)
            tw = d.textlength(txt, font=fv)
            d.rounded_rectangle([(W - tw) / 2 - 34, 1200, (W + tw) / 2 + 34, 1280], radius=40, fill=BLUE + (int(255 * p3),))
            d.text(((W - tw) / 2, 1212), txt, font=fv, fill=WIT + (int(255 * p3),))
        img.alpha_composite(layer)
        fade = _ease((t - (secs - 0.35)) / 0.35) if kind == "open" else 0
        if t < 0.3 and kind == "dicht":
            fade = 1 - _ease(t / 0.3)
        if fade > 0:
            img = Image.blend(img, Image.new("RGBA", (W, H), BG + (255,)), fade)
        yield img.convert("RGB").tobytes()


# ---------- geluid ----------
# Eigen gecomponeerde nieuwstune (synthese met numpy; geen samples of melodieën van derden).

def _saw(f, t, n=14):
    import numpy as np
    out = np.zeros_like(t)
    for k in range(1, n + 1):
        if f * k > 12000:
            break
        out += np.sin(2 * np.pi * f * k * t) / k
    return out


def _brass(freqs, dur, sr=SR):
    import numpy as np
    from scipy.signal import butter, sosfilt
    t = np.arange(int(dur * sr)) / sr
    x = sum(_saw(f * d, t) for f in freqs for d in (0.997, 1.0, 1.004)) / (3 * len(freqs))
    env = np.minimum(1, t / 0.012) * np.exp(-t * 2.2)
    # filter-"blaas": helder bij de aanslag, daarna donkerder
    a = sosfilt(butter(2, 4200, fs=sr, output="sos"), x)
    b = sosfilt(butter(2, 900, fs=sr, output="sos"), x)
    mix = np.exp(-t * 9)
    return (a * mix + b * (1 - mix)) * env


def _boom(dur, sr=SR):
    import numpy as np
    t = np.arange(int(dur * sr)) / sr
    f = 38 + 70 * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / sr
    noise = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 40) * 0.35
    return (np.sin(ph) * np.exp(-t * 3.5) + noise)


def _tick(dur, sr=SR, bright=7000):
    import numpy as np
    from scipy.signal import butter, sosfilt
    t = np.arange(int(dur * sr)) / sr
    n = np.random.default_rng(2).standard_normal(len(t)) * np.exp(-t * 90)
    return sosfilt(butter(2, bright, btype="high", fs=sr, output="sos"), n)


def _bell(f, dur, sr=SR):
    import numpy as np
    t = np.arange(int(dur * sr)) / sr
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 2.5) * np.minimum(1, t / 0.004)


def _place(buf, x, at, gain=1.0):
    i = int(at * SR)
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += gain * x[:n]


def _reverb(x):
    import numpy as np
    from scipy.signal import fftconvolve
    t = np.arange(int(1.6 * SR)) / SR
    ir = np.random.default_rng(3).standard_normal(len(t)) * np.exp(-t * 3.2)
    wet = fftconvolve(x, ir)[: len(x)]
    return x + 0.12 * wet / (np.max(np.abs(wet)) + 1e-9) * np.max(np.abs(x))


def _write(path, buf):
    import numpy as np
    buf = buf / (np.max(np.abs(buf)) + 1e-9) * 0.89
    fade = int(0.25 * SR)
    buf[-fade:] *= np.linspace(1, 0, fade)
    st = np.stack([buf, buf], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def sfx_track(path: Path, dur: float, whoosh: list[float], pops: list[float], impacts: list[float]) -> None:
    """Geluidseffecten (eigen synthese): whoosh bij de haak, 'pop' bij tussenbeelden, 'impact' bij een stempel."""
    import numpy as np
    buf = np.zeros(int(dur * SR) + SR)
    rng = np.random.default_rng(3)
    for at in whoosh:  # gefilterde ruis die aanzwelt en wegsterft, met stijgende toon
        n = int(0.55 * SR); t = np.arange(n) / SR
        noise = rng.standard_normal(n)
        k = np.ones(24) / 24; noise = np.convolve(noise, k, mode="same")
        env = np.sin(np.pi * np.clip(t / 0.55, 0, 1)) ** 2
        sweep = np.sin(2 * np.pi * (300 * t + 900 * t ** 2))
        _place(buf, 0.6 * env * noise + 0.12 * env * sweep, at, 0.5)
    for at in pops:  # korte 'pop'
        n = int(0.12 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * (900 - 2500 * t) * t) * np.exp(-t * 38)
        _place(buf, x, at, 0.35)
    for at in impacts:  # doffe klap + korte hoge tik
        n = int(0.5 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 9) + 0.3 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 60)
        _place(buf, x, at, 0.55)
    buf = buf[: int(dur * SR)]
    st = np.stack([buf, buf], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())


# akkoorden (Hz): D-mineur, Bes, C, D-mineur hoog
DM = (146.83, 174.61, 220.00, 293.66)
BES = (116.54, 174.61, 233.08, 293.66)
C = (130.81, 196.00, 261.63, 329.63)
DM2 = (146.83, 220.00, 293.66, 349.23, 440.00)


def tune_open(path: Path, secs: float) -> None:
    """Opener: tikkende puls (nieuws-'klok'), opbouw, vier krachtige akkoordslagen, nagalm."""
    import numpy as np
    buf = np.zeros(int(secs * SR))
    beat = 0.125  # 16e noten op 120 bpm
    for i in range(int(1.5 / beat)):
        _place(buf, _tick(0.08), i * beat, 0.18 + (0.12 if i % 4 == 0 else 0))
    t = np.arange(int(1.5 * SR)) / SR
    riser = np.random.default_rng(4).standard_normal(len(t)) * (t / 1.5) ** 2
    from scipy.signal import butter, sosfilt
    _place(buf, sosfilt(butter(2, [800, 5000], btype="band", fs=SR, output="sos"), riser), 0, 0.35)
    _place(buf, _saw(73.42, t, 6) * np.minimum(1, t / 0.05) * 0.25, 0, 1)  # lage D-puls eronder
    for at, ch, g in ((1.5, DM, 1.0), (2.0, BES, 0.85), (2.5, C, 0.9), (3.0, DM2, 1.1)):
        _place(buf, _brass(ch, secs - at + 0.2), at, g)
        _place(buf, _boom(1.2), at, 0.9 if at in (1.5, 3.0) else 0.55)
        _place(buf, _tick(0.15, bright=3000), at, 0.5)
    _place(buf, _bell(587.33, 1.2), 3.0, 0.35)
    _place(buf, _bell(880.0, 1.2), 3.06, 0.25)
    _write(path, _reverb(buf))


def tune_close(path: Path, secs: float) -> None:
    """Afsluiter: kort tikken, dan C -> D-mineur slot met lange nagalm."""
    import numpy as np
    buf = np.zeros(int(secs * SR))
    for i in range(6):
        _place(buf, _tick(0.08), i * 0.125, 0.2 + (0.1 if i % 4 == 0 else 0))
    for at, ch, g in ((0.75, C, 0.9), (1.25, DM2, 1.1)):
        _place(buf, _brass(ch, secs - at + 0.2), at, g)
        _place(buf, _boom(1.4), at, 0.8)
    _place(buf, _bell(587.33, 1.6), 1.25, 0.3)
    _write(path, _reverb(buf))


# ---------- samenstellen ----------

def haak_png(text: str, path: Path) -> None:
    """Grote haak-tekst (social-opening): wit op merkblauw, gecentreerd, max. 3 regels."""
    f = _font("Caladea-Bold.ttf", 92)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and probe.textlength(cur + " " + w, font=f) > W - 160:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    img = Image.new("RGBA", (W, 130 * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 20
    for l in lines:
        tw = probe.textlength(l, font=f)
        x = (W - tw) / 2
        d.rounded_rectangle([x - 26, y, x + tw + 26, y + 116], radius=14, fill=BLUE + (245,))
        d.text((x, y + 6), l, font=f, fill=WIT)
        y += 130
    img.save(path)


def _netwerk(seed: int, n: int = 26):
    import random
    r = random.Random(seed)
    return [(r.uniform(0, W), r.uniform(0, H), r.uniform(-18, 18), r.uniform(-14, 14)) for _ in range(n)]


def broll_frames(spec: dict, secs: float, seed: int = 1):
    """Eigen bewegende cyber-graphic als tussenbeeld (geen stockmateriaal):
    type 'getal' (groot getal dat optelt) of 'lijst' (punten die één voor één verschijnen)."""
    import random
    nodes = _netwerk(seed)
    r = random.Random(seed + 7)
    cols = [(r.randrange(0, W, 36), r.uniform(0, H), r.uniform(140, 320)) for _ in range(34)]
    fb = _font("IBMPlexMono-Regular.ttf", 30) if (ROOT / "assets" / "fonts" / "IBMPlexMono-Regular.ttf").exists() else _font("Carlito-Regular.ttf", 30)
    n = int(secs * FPS)
    for fi in range(n):
        t = fi / FPS
        img = Image.new("RGBA", (W, H), BG + (255,))
        d = ImageDraw.Draw(img)
        # vallende datakolommen (0/1), heel subtiel
        for x, y0, v in cols:
            y = (y0 + v * t) % (H + 400) - 200
            for k in range(6):
                ch = "01"[(int(t * 8) + k + x) % 2]
                d.text((x, y - k * 34), ch, font=fb, fill=(10, 141, 255, max(0, 70 - k * 12)))
        # bewegend netwerk
        pts = [((x + vx * t) % W, (y + vy * t) % H) for x, y, vx, vy in nodes]
        for i, (x1, y1) in enumerate(pts):
            for x2, y2 in pts[i + 1:]:
                dd = math.hypot(x1 - x2, y1 - y2)
                if dd < 300:
                    d.line([x1, y1, x2, y2], fill=(10, 141, 255, int(90 * (1 - dd / 300))), width=2)
            d.ellipse([x1 - 6, y1 - 6, x1 + 6, y1 + 6], fill=(0, 168, 255, 200))
        # langzame gloed
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        if spec.get("type") == "getal":
            m = re.match(r"([^\d]*)([\d.,]+)(.*)", spec["tekst"])
            p = _ease(min(1, t / 1.1))
            if m:
                pre, num, rest = m.groups()
                duizend = bool(re.fullmatch(r"\d{1,3}(\.\d{3})+", num))
                val = float(num.replace(".", "")) if duizend else float(num.replace(",", "."))
                cur_v = val * p
                if duizend:
                    txt_n = f"{int(round(cur_v)):,}".replace(",", ".")
                elif val >= 10 or val == int(val):
                    txt_n = f"{cur_v:.0f}"
                else:
                    txt_n = f"{cur_v:.1f}".replace(".", ",")
                shown = pre + txt_n + rest
            else:
                shown = spec["tekst"]
            f = _font("Caladea-Bold.ttf", 230 if len(spec["tekst"]) <= 6 else 190)
            tw = dl.textlength(shown, font=f)
            sc = 0.9 + 0.1 * _ease(min(1, t / 0.5))
            dl.text(((W - tw) / 2, 560), shown, font=f, fill=WIT + (int(255 * _ease(min(1, t / 0.3))),))
            if spec.get("sub"):
                fs = _font("Carlito-Bold.ttf", 58)
                ps = _ease((t - 0.6) / 0.4)
                for j, line in enumerate(spec["sub"].split("\n")):
                    lw = dl.textlength(line, font=fs)
                    dl.text(((W - lw) / 2, 860 + j * 72), line, font=fs, fill=(200, 226, 255, int(255 * ps)))
        elif spec.get("type") == "lijst":
            fk = _font("Caladea-Bold.ttf", 76)
            pk = _ease(min(1, t / 0.35))
            dl.text((96, 300 - 20 * (1 - pk)), spec.get("kop", ""), font=fk, fill=WIT + (int(255 * pk),))
            fi_ = _font("Carlito-Bold.ttf", 60)
            items = spec.get("items", [])
            step = max(0.5, (secs - 1.2) / max(1, len(items)))
            for j, it in enumerate(items):
                pj = _ease((t - 0.5 - j * step) / 0.35)
                if pj <= 0:
                    continue
                y = 470 + j * 130
                x = 96 + int(60 * (1 - pj))
                dl.rounded_rectangle([x, y, x + 90, y + 90], radius=20, fill=(DANGER if spec.get("rood") else BLUE) + (int(255 * pj),))
                dl.text((x + 27, y + 4), "!", font=_font("Caladea-Bold.ttf", 76), fill=WIT + (int(255 * pj),))
                dl.text((x + 120, y + 12), it, font=fi_, fill=WIT + (int(255 * pj),))
            if spec.get("badge"):
                pb = _ease((t - 0.5 - len(items) * step) / 0.35)
                if pb > 0:
                    fbg = _font("Carlito-Bold.ttf", 46)
                    bw = dl.textlength(spec["badge"], font=fbg)
                    y = 470 + len(items) * 130 + 20
                    dl.rounded_rectangle([96, y, 96 + bw + 48, y + 74], radius=37, fill=DANGER + (int(255 * pb),))
                    dl.text((120, y + 10), spec["badge"], font=fbg, fill=WIT + (int(255 * pb),))
        img.alpha_composite(layer)
        yield img.convert("RGB").tobytes()


def stempel_frames(spec: dict, secs: float):
    """Waarschuwing als 'stempel' over de presentator (transparant, RGBA): rood vlak met tekst dat
    met een kleine 'bounce' in beeld komt, licht schuin, en zacht pulseert."""
    tekst = spec.get("tekst", "Claim niet bevestigd")
    sub = spec.get("sub", "")
    f, fs = _font("Caladea-Bold.ttf", 104), _font("Carlito-Bold.ttf", 50)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines = tekst.upper().split("\n")
    tw = max([probe.textlength(l, font=f) for l in lines] + ([probe.textlength(sub, font=fs) - 40] if sub else []))
    bw, bh = int(tw + 150), 130 * len(lines) + (80 if sub else 0) + 60
    card = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([20, 20, 20 + bw, 20 + bh], radius=26, fill=DANGER + (240,), outline=WIT + (255,), width=8)
    y = 44
    for l in lines:
        lw = probe.textlength(l, font=f)
        d.text((20 + (bw - lw) / 2, y), l, font=f, fill=WIT)
        y += 130
    if sub:
        sw = probe.textlength(sub, font=fs)
        d.text((20 + (bw - sw) / 2, y + 6), sub, font=fs, fill=(255, 225, 225))
    card = card.rotate(-4, resample=Image.BICUBIC, expand=True)
    n = int(secs * FPS)
    for fi in range(n):
        t = fi / FPS
        p_in = min(1.0, t / 0.35)
        sc = (0.4 + 0.75 * _ease(p_in)) if p_in < 1 else 1.0 + 0.03 * math.sin((t - 0.35) * 6)
        if 0.25 < t < 0.45:
            sc = max(sc, 1.12 - 0.12 * (t - 0.25) / 0.2)
        a = min(1.0, t / 0.15) * (1 - max(0.0, (t - (secs - 0.25)) / 0.25))
        c = card.resize((max(1, int(card.width * sc)), max(1, int(card.height * sc))), Image.BICUBIC)
        if a < 1:
            c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img.alpha_composite(c, ((W - c.width) // 2, int(spec.get("y", 860) - c.height / 2)))
        yield img.tobytes()


def bericht_frames(spec: dict, secs: float):
    """Nagemaakt chatbericht op een telefoonscherm (transparant, RGBA) voor 'Echt of nep?'-reels.
    Altijd generiek: afzender zonder echte naam/nummer. spec: afzender, tekst, link (optioneel), tijd."""
    afz = spec.get("afzender", "Onbekend nummer")
    tekst = spec.get("tekst", "")
    link = spec.get("link", "")
    tijd = spec.get("tijd", "10:42")
    pw, ph = 760, int(spec.get("hoogte", 680))
    phone = Image.new("RGBA", (pw + 40, ph + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(phone)
    d.rounded_rectangle([20, 20, 20 + pw, 20 + ph], radius=70, fill=(20, 22, 28, 250), outline=(70, 74, 84, 255), width=6)
    sx0, sy0, sx1, sy1 = 44, 44, pw - 4, ph - 4
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=52, fill=(236, 229, 221, 255))
    kop = tuple(spec.get("kleur", (7, 94, 84))) + (255,)
    d.rounded_rectangle([sx0, sy0, sx1, sy0 + 150], radius=52, fill=kop)
    d.rectangle([sx0, sy0 + 100, sx1, sy0 + 150], fill=kop)
    d.ellipse([sx0 + 30, sy0 + 45, sx0 + 110, sy0 + 125], fill=(200, 205, 210, 255))
    fh, fsm = _font("Carlito-Bold.ttf", 40), _font("Carlito-Regular.ttf", 28)
    d.text((sx0 + 130, sy0 + 48), afz, font=fh, fill=WIT)
    d.text((sx0 + 130, sy0 + 92), spec.get("sub", "online"), font=fsm, fill=(210, 235, 230))
    fb, fl = _font("Carlito-Regular.ttf", 40), _font("Carlito-Bold.ttf", 38)
    maxw = sx1 - sx0 - 140
    lines = []
    for par in tekst.split("\n"):
        cur = ""
        for w in par.split():
            test = (cur + " " + w).strip()
            if d.textlength(test, font=fb) > maxw and cur:
                lines.append(cur); cur = w
            else:
                cur = test
        lines.append(cur)
    lh = 50
    bh = len(lines) * lh + (60 if link else 0) + 80
    bx0, by0 = sx0 + 36, sy0 + 210
    bx1 = sx1 - 60
    d.rounded_rectangle([bx0, by0, bx1, by0 + bh], radius=24, fill=WIT + (255,))
    y = by0 + 26
    for l in lines:
        d.text((bx0 + 28, y), l, font=fb, fill=(25, 25, 25)); y += lh
    if link:
        d.text((bx0 + 28, y + 6), link, font=fl, fill=(30, 110, 220)); y += 60
    tw = d.textlength(tijd, font=fsm)
    d.text((bx1 - 24 - tw, by0 + bh - 42), tijd, font=fsm, fill=(130, 130, 130))
    n = int(secs * FPS)
    for fi in range(n):
        t = fi / FPS
        p_in = _ease(min(1.0, t / 0.45))
        a = min(1.0, t / 0.2) * (1 - max(0.0, (t - (secs - 0.25)) / 0.25))
        c = phone
        if a < 1:
            c = phone.copy(); c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img.alpha_composite(c, ((W - c.width) // 2, int(spec.get("y", 260) + 120 * (1 - p_in))))
        yield img.tobytes()


def logos_frames(spec: dict, secs: float, ats: list[float]):
    """Merklogo's als witte kaarten over de presentator (transparant, RGBA), elk logo verschijnt
    op het moment dat het merk wordt genoemd (ats = starttijd per logo, in s vanaf begin van dit tussenbeeld)."""
    items = spec.get("items", [])
    n_it = len(items)
    cols = int(spec.get("cols", min(4, max(1, n_it))))
    gap = 22
    cw = min(400, (W - 60 - (cols - 1) * gap) // cols)
    ch = int(cw * 0.6)
    y0 = int(spec.get("y", 1080 - ch - 60))  # onder het gezicht, boven de ondertitels
    cards = []
    for it in items:
        logo = Image.open(it["logo"]).convert("RGBA")
        logo.thumbnail((int(cw * 0.8), int(ch * 0.7)), Image.LANCZOS)
        card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([24, 30, 20 + cw, 26 + ch], radius=24, fill=(0, 0, 0, 90))
        from PIL import ImageFilter
        card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        ImageDraw.Draw(card).rounded_rectangle([20, 20, 20 + cw, 20 + ch], radius=24, fill=(255, 255, 255, 250))
        card.alpha_composite(logo, (20 + (cw - logo.width) // 2, 20 + (ch - logo.height) // 2))
        cards.append(card)
    kop = spec.get("kop", "")
    pill = None
    if kop:
        fk = _font("Carlito-Bold.ttf", 50)
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        kw = int(probe.textlength(kop.upper(), font=fk))
        pill = Image.new("RGBA", (kw + 70, 84), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pill)
        dp.rounded_rectangle([0, 0, kw + 70, 84], radius=42, fill=(DANGER if spec.get("rood") else BLUE) + (245,))
        dp.text((35, 12), kop.upper(), font=fk, fill=WIT)
    total_w = cols * cw + (cols - 1) * gap
    n = int(secs * FPS)
    for fi in range(n):
        t = fi / FPS
        out_a = 1 - max(0.0, (t - (secs - 0.3)) / 0.3)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if pill is not None:
            pa = _ease(min(1, t / 0.3)) * out_a
            pc = pill.copy()
            pc.putalpha(pc.getchannel("A").point(lambda v: int(v * pa)))
            img.alpha_composite(pc, ((W - pill.width) // 2, y0 - 84 + int(20 * (1 - pa))))
        for j, card in enumerate(cards):
            at = ats[j] if j < len(ats) else 0.2 + j * 0.4
            lt = t - at
            if lt <= 0:
                continue
            p_in = min(1.0, lt / 0.28)
            sc = 0.5 + 0.5 * _ease(p_in)
            if 0.2 < lt < 0.4:
                sc *= 1.06 - 0.06 * (lt - 0.2) / 0.2
            a = min(1.0, lt / 0.12) * out_a
            c = card.resize((max(1, int(card.width * sc)), max(1, int(card.height * sc))), Image.BICUBIC)
            if a < 1:
                c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
            r_, k_ = divmod(j, cols)
            in_row = min(cols, n_it - r_ * cols)
            row_w = in_row * cw + (in_row - 1) * gap
            cx = (W - row_w) // 2 + k_ * (cw + gap) + cw // 2 + 20
            cy = y0 + r_ * (ch + gap) + ch // 2 + 20
            img.alpha_composite(c, (cx - c.width // 2, cy - c.height // 2))
        yield img.tobytes()


HAAK_Y = 700  # hoogte van de haak-tekst (lager/hoger zetten als hij over een gezicht valt)
SLOT = "Lees het hele artikel op"  # afsluiter-tekst; aan te passen met --slot


def build(video: Path, slug: str, script: str, out: Path, social: bool = False, haak: str = "", broll: list | None = None) -> None:
    from tools.instagram import _article
    a = _article(slug)
    a.setdefault("exploited", bool(a.get("kev")))
    blocks = speech_blocks(video, PAUZE, NOISE)
    cues = []
    lines = [l.strip() for l in script.splitlines() if l.strip()]
    units = lines if len(lines) == len(blocks) else sentences(script)
    print(f"{len(blocks)} spraakblokken, {len(units)} zinnen/regels" + ("" if len(units) == len(blocks) else " -> verdeeld naar lengte"))
    fine = None
    aligned = []
    unit_times = [(s, e) for s, e, _ in align(units, blocks)]
    for s, e, sent in align(units, blocks):
        parts_ = [x.strip() for x in sent.split("|") if x.strip()]
        if len(parts_) > 1:  # regel met " | ": deelzinnen op fijnere pauzes binnen dit spraakblok
            fine = fine or speech_blocks(video, 0.15, -32)
            sub = [(a, b) for a, b in fine if a >= s - 0.05 and b <= e + 0.05]
            if len(sub) == len(parts_):
                aligned += [(a, b, t) for (a, b), t in zip(sub, parts_)]
                continue
            print(f"  ! {len(sub)} fijne blokken voor {len(parts_)} deelzinnen: verdeeld naar lengte")
            aligned += align(parts_, [(s, e)])
            continue
        aligned.append((s, e, sent))
    for s, e, sent in aligned:
        parts = chunks(sent)
        tot = sum(len(p) for p in parts)
        t = s
        for p in parts:
            d = (e - s) * len(p) / tot
            cues.append((t, t + d + 0.15, p)); t += d
    trim = 0.0
    if social:  # begroeting ("Hoi, ik ben ...") eruit: video start bij het eerste nieuws
        groet = [e for s0, e, t in aligned if re.match(r"(hoi|ik ben)\b", t.strip(), re.I)]
        if groet:
            nxt = [s0 for s0, e, t in aligned if s0 > max(groet)]
            trim = max(0.0, (nxt[0] if nxt else max(groet)) - 0.12)
        cues = [(a0 - trim, b0 - trim, t) for a0, b0, t in cues if a0 >= trim - 0.05]
        starts = [a0 - trim for a0, b0, t in aligned if a0 >= trim - 0.05]
    # geen overlap: een ondertitel stopt zodra de volgende begint
    cues = [(s0, min(e0, cues[i + 1][0] - 0.02) if i + 1 < len(cues) else e0, txt) for i, (s0, e0, txt) in enumerate(cues)]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        o_secs, d_secs = 4.2, 3.6
        for kind, secs in (("open", o_secs), ("dicht", d_secs)):
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                  "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                  "-crf", "19", str(tmp / f"{kind}.mp4")], stdin=subprocess.PIPE)
            for fr in card_frames(a, kind, secs):
                p.stdin.write(fr)
            p.stdin.close(); p.wait()
            (tune_open if kind == "open" else tune_close)(tmp / f"{kind}.wav", secs)
        label_png(tmp / "label.png")
        naambalk_png(tmp / "naam.png")
        inputs, filt = (["-ss", f"{trim:.2f}"] if trim else []) + ["-i", str(video), "-i", str(tmp / "label.png")], []
        if social and ZOOM:  # vloeiende zoom (alleen met --zoom): start ingezoomd, daarna per zin zacht in/uit (smoothstep, 0,9 s)
            def ss(a0):
                return f"(clip((t-{a0:.2f})/0.9,0,1)*clip((t-{a0:.2f})/0.9,0,1)*(3-2*clip((t-{a0:.2f})/0.9,0,1)))"
            z = "1.0+0.10*(1-" + ss(0) + ")"
            for i, a0 in enumerate(starts[1:], 1):
                z += ("+" if i % 2 else "-") + "0.06*" + ss(a0)
            filt.append(f"[0:v]scale={2 * W}:{2 * H}:flags=lanczos,fps={FPS},setsar=1,"
                        f"scale=w='{2 * W}*({z})':h='{2 * H}*({z})':eval=frame:flags=bicubic,"
                        f"crop={2 * W}:{2 * H},scale={W}:{H}:flags=lanczos,setsar=1[v0]")
        else:
            filt.append(f"[0:v]scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1[v0]")
        filt.append("[v0][1:v]overlay=0:0[v1]")
        cur = "v1"
        pops, impacts = [], []
        for k, spec in enumerate(broll or []):
            r_i = int(spec["regel"]) - 1
            if not 0 <= r_i < len(unit_times):
                continue
            r_j = min(int(spec.get("tot", spec["regel"])) - 1, len(unit_times) - 1)
            b0, b1 = unit_times[r_i][0], unit_times[r_j][1]
            b0, b1 = b0 - trim + 0.05, b1 - trim + 0.25
            if b1 <= 0:
                continue
            b0 = max(b0, 0.0)
            dur = b1 - b0
            stempel = spec.get("type") in ("stempel", "logos", "bericht")
            ats = []
            if spec.get("type") == "logos":  # logo verschijnt als het merk genoemd wordt (positie in de regel)
                plain = re.sub(r"[*|]", "", units[r_i]).replace("  ", " ")
                u0, u1 = unit_times[r_i]
                for it in spec.get("items", []):
                    pos = plain.lower().find(it.get("woord", "").lower())
                    frac = (pos / max(1, len(plain))) if pos >= 0 else 0.0
                    ats.append(max(0.0, u0 + frac * (u1 - u0) - trim - b0 - 0.05))
                pops.extend(b0 + x for x in ats)
            else:
                (impacts if spec.get("type") == "stempel" else pops).append(b0)
            bfile = tmp / (f"broll{k}.mov" if stempel else f"broll{k}.mp4")
            enc = ["-c:v", "qtrle"] if stempel else ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19"]
            bp = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba" if stempel else "rgb24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *enc, str(bfile)], stdin=subprocess.PIPE)
            gen = (logos_frames(spec, dur, ats) if spec.get("type") == "logos" else
                   bericht_frames(spec, dur) if spec.get("type") == "bericht" else
                   stempel_frames(spec, dur) if stempel else broll_frames(spec, dur, seed=k + 3))
            for fr in gen:
                bp.stdin.write(fr)
            bp.stdin.close(); bp.wait()
            idx = len([x for x in inputs if x == "-i"])
            inputs += ["-i", str(bfile)]
            filt.append(f"[{idx}:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={max(0, dur - 0.3):.2f}:d=0.3:alpha=1,"
                        f"setpts=PTS-STARTPTS+{b0:.2f}/TB[br{k}]")
            filt.append(f"[{cur}][br{k}]overlay=0:0:eof_action=pass[vb{k}]")
            cur = f"vb{k}"
        inputs += ["-i", str(tmp / "naam.png")]
        naam_i = len([x for x in inputs if x == "-i"]) - 1
        filt.append(f"[{cur}][{naam_i}:v]overlay=0:{1560 if social else 1080}:enable='between(t,0.4,4.4)'[v2]")
        last = "v2"
        for i, (s, e, txt) in enumerate(cues):
            png = tmp / f"sub{i}.png"
            subtitle_png(txt, png, big=social)
            inputs += ["-i", str(png)]
            si = len([x for x in inputs if x == "-i"]) - 1
            filt.append(f"[{last}][{si}:v]overlay=0:{1120 if social else 1290}:enable='between(t,{s:.2f},{e:.2f})'[s{i}]")
            last = f"s{i}"
        if social and haak:
            haak_png(haak, tmp / "haak.png")
            inputs += ["-i", str(tmp / "haak.png")]
            hi = len([x for x in inputs if x == "-i"]) - 1
            filt.append(f"[{last}][{hi}:v]overlay=0:{HAAK_Y}:enable='between(t,0,2.8)'[hk]")
            last = "hk"
        amap = "0:a"
        if social:  # geluidseffecten onder de stem
            vdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                                        capture_output=True, text=True).stdout.strip()) - trim
            sfx_track(tmp / "sfx.wav", vdur, [0.0] if haak else [], pops, impacts)
            inputs += ["-i", str(tmp / "sfx.wav")]
            xi = len([x for x in inputs if x == "-i"]) - 1
            filt.append(f"[0:a]aresample={SR}[av];[av][{xi}:a]amix=inputs=2:normalize=0:duration=first[aout]")
            amap = "[aout]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt),
                        "-map", f"[{last}]", "-map", amap, "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", str(tmp / "midden.mkv")], check=True)
        if social:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp / "midden.mkv"),
                            "-i", str(tmp / "dicht.mp4"), "-i", str(tmp / "dicht.wav"), "-filter_complex",
                            "[0:v][0:a][1:v][2:a]concat=n=2:v=1:a=1[v][a];[a]loudnorm=I=-16:TP=-1.5:LRA=11[an]",
                            "-map", "[v]", "-map", "[an]", "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                            "-movflags", "+faststart", str(out)], check=True)
        else:
          subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                        "-i", str(tmp / "open.mp4"), "-i", str(tmp / "open.wav"),
                        "-i", str(tmp / "midden.mkv"),
                        "-i", str(tmp / "dicht.mp4"), "-i", str(tmp / "dicht.wav"),
                        "-filter_complex",
                        "[0:v][1:a][2:v][2:a][3:v][4:a]concat=n=3:v=1:a=1[v][a];[a]loudnorm=I=-16:TP=-1.5:LRA=11[an]",
                        "-map", "[v]", "-map", "[an]", "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                        "-movflags", "+faststart", str(out)], check=True)
    if social:  # cover voor Instagram/TikTok: beeld met de haak-tekst
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.2", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                        str(out.with_name(out.stem + "-cover.jpg"))], check=True)
    (out.parent / "ondertitels.json").write_text(json.dumps(cues, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Klaar: {out}")


def main() -> None:
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(args) < 3:
        sys.exit(__doc__)
    global PAUZE, NOISE, ZOOM, VOLG
    ZOOM = "--zoom" in sys.argv
    if "--tiktok" in sys.argv:
        VOLG = "@cybersecuritynieuws.com"
    if "--pauze" in sys.argv:
        PAUZE, NOISE = float(sys.argv[sys.argv.index("--pauze") + 1]), -32
        args = [a for a in args if a != sys.argv[sys.argv.index("--pauze") + 1]]
    global SLOT
    if "--slot" in sys.argv:
        SLOT = sys.argv[sys.argv.index("--slot") + 1]
        args = [a for a in args if a != SLOT]
    video, slug, script = Path(args[0]), args[1], Path(args[2]).read_text(encoding="utf-8")
    out = Path(sys.argv[sys.argv.index("--uit") + 1]) if "--uit" in sys.argv else ROOT / "content" / "instagram" / slug / "reel.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    haak = sys.argv[sys.argv.index("--haak") + 1] if "--haak" in sys.argv else ""
    args = [a for a in args if a != haak]
    broll = json.loads(Path(sys.argv[sys.argv.index("--broll") + 1]).read_text(encoding="utf-8")) if "--broll" in sys.argv else None
    if broll is not None:
        args = [a for a in args if a != sys.argv[sys.argv.index("--broll") + 1]]
    build(video, slug, script, out, social="--social" in sys.argv, haak=haak, broll=broll)


if __name__ == "__main__":
    main()
