"""Sketch-reel cadeaukaart: gegenereerde clip (15 s) + captions + emoji + eindkaart + eigen geluid."""
import subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "/home/user/cybersecuritynieuws.com")
import tools.nieuwsreel as nr

S = Path(sys.argv[1]); clip = S / "clip.mp4"; out = Path(sys.argv[2]); tiktok = "--tiktok" in sys.argv
T = S / "tmp"; T.mkdir(exist_ok=True)
W, H, SR = 1080, 1920, 48000
SEGS = [(12.3, 14.0), (0.6, 2.2), (3.8, 5.6), (6.25, 7.2), (7.6, 11.6)]  # koude opening: eerst het drama
CLIP = round(sum(b - a for a, b in SEGS), 2); END_A = 3.2; END_B = 4.0; DUR = CLIP + END_A + END_B
_fc = ";".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[s{i}]" for i, (a, b) in enumerate(SEGS)) + ";" + "".join(f"[s{i}]" for i in range(len(SEGS))) + f"concat=n={len(SEGS)}:v=1:a=0[v]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(S / "clip.mp4"), "-filter_complex", _fc, "-map", "[v]", "-c:v", "libx264", "-crf", "16", "-preset", "fast", str(T / "recut.mp4")], check=True)
clip = T / "recut.mp4"
BLUE = (10, 126, 232); DARK = (6, 22, 48)
F = lambda n, s: ImageFont.truetype(f"/home/user/cybersecuritynieuws.com/assets/fonts/{n}", s)
HANDLE = "@cybersecuritynieuws.com" if tiktok else "@cybersecuritynieuws"

# --- captions (wit op blauw, kernwoorden geel)
CAPS = [(0.0, 1.7, "Rekening *leeg*.\nDoor één klik."),
        (1.7, 3.3, "*10 minuten* eerder..."),
        (3.3, 5.1, "\"Uw bankgegevens moeten\n*vandaag* worden bijgewerkt\""),
        (5.1, 6.6, "Even inloggen,\ncode invullen... *klaar*"),
        (6.6, CLIP, "Zijn geld is *weg*.\nAlles kwijt.")]
for i, (_, _, t) in enumerate(CAPS):
    nr.subtitle_png(t, T / f"cap{i}.png", big=True)

# --- emoji-pops
EF = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
def emoji_mov(ch, path, secs, size=230):
    base = Image.new("RGBA", (160, 160)); ImageDraw.Draw(base).text((8, 8), ch, font=EF, embedded_color=True)
    base = base.crop(base.getbbox()).resize((size, size), Image.LANCZOS); C = int(size * 1.4)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{C}x{C}", "-r", "30", "-i", "-", "-c:v", "qtrle", str(path)], stdin=subprocess.PIPE)
    for fi in range(int(secs * 30)):
        t = fi / 30
        sc = 1.25 * nr._ease(t / 0.18) if t < 0.18 else (1.25 - 0.25 * nr._ease((t - 0.18) / 0.14) if t < 0.32 else 1.0)
        a = 1 - max(0.0, (t - (secs - 0.2)) / 0.2)
        fr = Image.new("RGBA", (C, C))
        if sc > 0.02:
            e = base.resize((max(1, int(size * sc)),) * 2, Image.LANCZOS)
            if a < 1: e.putalpha(e.getchannel("A").point(lambda v: int(v * a)))
            fr.alpha_composite(e, ((C - e.width) // 2, (C - e.height) // 2))
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
EMO = []
for i, (ch, _, d, _, _) in enumerate(EMO):
    emoji_mov(ch, T / f"emo{i}.mov", d)

# --- eindkaart (2 delen)
def grad():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H; d.line([(0, y), (W, y)], fill=tuple(int(DARK[j] * (1 - k) + (8, 70, 160)[j] * k) for j in range(3)))
    return im.convert("RGBA")
def centered(d, y, text, f, fill, lh):
    for line in text.split("\n"):
        w = d.textlength(line, font=f); d.text(((W - w) / 2, y), line, font=f, fill=fill); y += lh
    return y
def logo(path, box=230):
    lg = Image.open(path).convert("RGBA"); lg.thumbnail((box - 50, box - 50))
    tile = Image.new("RGBA", (box, box)); ImageDraw.Draw(tile).rounded_rectangle([0, 0, box - 1, box - 1], 36, fill=(255, 255, 255))
    tile.alpha_composite(lg, ((box - lg.width) // 2, (box - lg.height) // 2)); return tile
def pill(im, text, y):
    d = ImageDraw.Draw(im); f = F("Carlito-Bold.ttf", 52); w = d.textlength(text, font=f)
    d.rounded_rectangle([(W - w) / 2 - 34, y, (W + w) / 2 + 34, y + 86], 43, fill=BLUE); d.text(((W - w) / 2, y + 14), text, font=f, fill=(255, 255, 255))
from tools.reel_eindkaart import kaart
kaart([("label", "Zo gaat het echt"),
       ("kop", "Een mail of sms\n'van je bank'\nmet een inloglink"),
       ("tekst", "Je logt in op een nepsite.\nOplichters halen je rekening leeg."),
       ("bron", "Phishing was in 2025 de grootste\noorzaak van betaalfraude (DNB)")],
      T / "endA.png", handle=HANDLE, volg=False)
kaart([("label", "Onthoud"),
       ("kop", "Je bank vraagt nooit\nvia een link\nom in te loggen"),
       ("accent", "Twijfel?\nOpen zelf je bankapp."),
       ("cta", "Stuur dit naar iemand\ndie erin kan trappen"),
       ("vraag", "Heb jij zo'n mail gehad?\nLaat het weten in de reacties.")],
      T / "endB.png", handle=HANDLE)

# --- audio: vrolijk loopje, foutpiep, plaat-stop, paniek-tikken, eindakkoord
buf = np.zeros(int((DUR + 1) * SR))
def put(x, at, g=1.0):
    i = int(at * SR); n = min(len(x), len(buf) - i); buf[i:i + n] += g * x[:n]
def tone(f, d, dec=6, wave_="sin"):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f * t) if wave_ == "sin" else np.sign(np.sin(2 * np.pi * f * t))
    return x * np.exp(-t * dec) * np.minimum(1, t / 0.005)
t = 0.0; k = 0
put(nr._boom(1.0) if hasattr(nr, "_boom") else tone(50, 1.0, 4), 0.0, 0.7)  # klap bij de opening
for j in range(4): put(tone(58, 0.16, 14), 0.25 + j * 0.42, 0.55); put(tone(58, 0.16, 14), 0.41 + j * 0.42, 0.35)
n = int(0.45 * SR); tt = np.arange(n) / SR  # 'terugspoelen' naar 10 minuten eerder
put(np.sin(2 * np.pi * (300 * tt + 1400 * tt ** 2)) * np.minimum(1, tt / 0.05) * np.exp(-tt * 2), 1.5, 0.25)
put(tone(1318.5, 0.25, 9), 3.35, 0.3); put(tone(1760.0, 0.4, 7), 3.5, 0.3)  # notificatie
for j in range(5): put(tone(2200, 0.02, 120), 5.15 + j * 0.16, 0.14)  # typen
put(tone(2600, 0.03, 90), 6.0, 0.25)
n = int(1.4 * SR); tt = np.arange(n) / SR  # onheilspellende val
put(np.sin(2 * np.pi * (180 * tt - 50 * tt ** 2)) * np.exp(-tt * 1.2), 6.55, 0.5)
for j in range(8):  # hartslag
    put(tone(58, 0.16, 14), 6.9 + j * 0.42, 0.55); put(tone(58, 0.16, 14), 7.06 + j * 0.42, 0.35)
put(nr._boom(1.0) if hasattr(nr, "_boom") else tone(50, 1.0, 4), CLIP, 0.5)  # eindkaart A
buf = buf[: int(DUR * SR)]
def _mus(start, lengte):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(lengte), "-i", str(Path(__file__).parent / "muziek.mp3"), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2") / 32768.0
mus = np.concatenate([_mus(24.0, 1.7), _mus(22.0 - (6.6 - 1.7), DUR)])
mus = np.pad(mus, (0, max(0, len(buf) - len(mus))))[: len(buf)]
buf = buf / max(1e-9, np.max(np.abs(buf))) * 0.6 + mus / max(1e-9, np.max(np.abs(mus))) * 0.55
buf = buf / np.max(np.abs(buf)) * 0.85
fd = int(0.3 * SR); buf[-fd:] *= np.linspace(1, 0, fd)
with wave.open(str(T / "audio.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([buf, buf], 1) * 32767).astype("<i2").tobytes())

# --- ffmpeg
inp = ["-i", str(clip), "-loop", "1", "-t", str(END_A), "-i", str(T / "endA.png"), "-loop", "1", "-t", str(END_B), "-i", str(T / "endB.png")]
for i in range(len(CAPS)): inp += ["-i", str(T / f"cap{i}.png")]
for i in range(len(EMO)): inp += ["-itsoffset", str(EMO[i][1]), "-i", str(T / f"emo{i}.mov")]
inp += ["-i", str(T / "audio.wav")]
fc = [f"[0:v]trim=0:{CLIP},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1[c]",
      f"[1:v]scale={W}:{H},fps=30,setsar=1,format=yuv420p[ea]", f"[2:v]scale={W}:{H},fps=30,setsar=1,format=yuv420p,fade=in:st=0:d=0.15[eb]",
      "[c][ea][eb]concat=n=3:v=1:a=0[v0]"]
last = "v0"
for i, (a, b, _) in enumerate(CAPS):
    fc.append(f"[{last}][{3 + i}:v]overlay=0:1230:enable='between(t,{a},{b})'[v{i + 1}]"); last = f"v{i + 1}"
base = 3 + len(CAPS)
for i, (_, at, d, x, y) in enumerate(EMO):
    fc.append(f"[{last}][{base + i}:v]overlay={x}:{y}:eof_action=pass:enable='between(t,{at},{at + d})'[e{i}]"); last = f"e{i}"
ai = base + len(EMO)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", f"{ai}:a",
                "-t", str(DUR), "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
print("ok", out, DUR)
