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
CLIP = 15.0; END_A = 3.6; END_B = 4.4; DUR = CLIP + END_A + END_B
BLUE = (10, 126, 232); DARK = (6, 22, 48)
F = lambda n, s: ImageFont.truetype(f"/home/user/cybersecuritynieuws.com/assets/fonts/{n}", s)
HANDLE = "@cybersecuritynieuws.com" if tiktok else "@cybersecuritynieuws"

# --- captions (wit op blauw, kernwoorden geel)
CAPS = [(0.3, 4.0, "Even snel een *kerstcadeau*\nvoor mam halen"),
        (4.0, 7.0, "Gelukkig heb ik nog\neen *cadeaukaart*"),
        (7.0, 10.0, "\"Sorry, deze kaart\n*werkt niet*\""),
        (10.0, 15.0, "SHIT. Kerst is over\n*6 dagen*")]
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
EMO = [("🎁", 0.6, 2.2, 760, 300), ("😎", 4.4, 2.0, 120, 330), ("❌", 7.6, 2.0, 760, 300), ("😱", 10.3, 2.4, 110, 300)]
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
A = grad(); d = ImageDraw.Draw(A)
centered(d, 460, "Echt gebeurd:", F("BarlowCondensed-Bold.ttf", 80), (255, 214, 0), 90)
L = Path("/home/user/cybersecuritynieuws.com/assets/merklogos")
for i, n in enumerate(["bol.png", "hema.png", "ah.png"]):
    A.alpha_composite(logo(L / n), (90 + i * 315, 610))
centered(d, 920, "Cadeaukaarten van bol,\nHEMA en Albert Heijn\nwerken nog steeds niet", F("BarlowCondensed-Bold.ttf", 104), (255, 255, 255), 116)
centered(d, 1300, "Oorzaak: een hack bij Intersolve,\nhet systeem achter de kaarten", F("Carlito-Bold.ttf", 54), (200, 222, 255), 66)
pill(A, HANDLE, 1460)
A.convert("RGB").save(T / "endA.png")
B = grad(); d = ImageDraw.Draw(B)
d.rounded_rectangle([110, 430, W - 110, 530], 50, fill=(220, 30, 40))
centered(d, 442, "PAS OP", F("BarlowCondensed-Bold.ttf", 80), (255, 255, 255), 90)
centered(d, 590, "Krijg je een link om je\ntegoed 'terug te zetten'?", F("BarlowCondensed-Bold.ttf", 96), (255, 255, 255), 108)
centered(d, 830, "Niet klikken.", F("BarlowCondensed-Bold.ttf", 130), (255, 214, 0), 140)
centered(d, 1030, "Stuur dit naar iemand\nmet een cadeaukaart 🎁".replace(" 🎁", ""), F("Carlito-Bold.ttf", 62), (255, 255, 255), 76)
centered(d, 1210, "Heb jij er nog een liggen?\nLaat het weten in de reacties.", F("Carlito-Bold.ttf", 58), (200, 222, 255), 72)
pill(B, "Volg " + HANDLE, 1430)
B.convert("RGB").save(T / "endB.png")

# --- audio: vrolijk loopje, foutpiep, plaat-stop, paniek-tikken, eindakkoord
buf = np.zeros(int((DUR + 1) * SR))
def put(x, at, g=1.0):
    i = int(at * SR); n = min(len(x), len(buf) - i); buf[i:i + n] += g * x[:n]
def tone(f, d, dec=6, wave_="sin"):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f * t) if wave_ == "sin" else np.sign(np.sin(2 * np.pi * f * t))
    return x * np.exp(-t * dec) * np.minimum(1, t / 0.005)
bpm = 118; beat = 60 / bpm
mel = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.0, 698.46]
bass = [130.81, 130.81, 174.61, 196.0]
t = 0.0; k = 0
while t < 9.6:  # vrolijk deuntje tot de kaart weigert
    put(tone(55, 0.25, 18), t, 0.55)  # kick
    put(tone(bass[(k // 4) % 4], beat * 0.9, 4), t, 0.25)
    put(tone(mel[k % 8], beat * 0.5, 7), t + beat * 0.5, 0.16)
    put(np.random.default_rng(k).standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / SR * 120), t + beat * 0.5, 0.08)
    t += beat; k += 1
put(tone(880, 0.12, 2), 4.2, 0.25); put(tone(1320, 0.25, 6), 4.32, 0.25)  # 'ta-da' kaart
for j in range(3):  # foutpiep betaalautomaat
    put(tone(220, 0.22, 1, "sq"), 7.4 + j * 0.28, 0.18)
n = int(0.6 * SR); tt = np.arange(n) / SR  # plaat-stop
put(np.sin(2 * np.pi * (700 * tt - 500 * tt ** 2)) * np.exp(-tt * 3) * 0.5 + np.random.default_rng(9).standard_normal(n) * np.exp(-tt * 6) * 0.15, 9.7, 0.6)
for j in range(22):  # paniek: snel tikken + hartslag
    put(tone(2400, 0.03, 80), 10.3 + j * 0.21, 0.18)
    if j % 4 == 0: put(tone(60, 0.18, 14), 10.3 + j * 0.21, 0.5); put(tone(60, 0.18, 14), 10.45 + j * 0.21, 0.35)
put(nr._boom(1.0) if hasattr(nr, "_boom") else tone(50, 1.0, 4), CLIP, 0.5)  # eindkaart A
for f in (523.25, 659.25, 783.99): put(tone(f, 1.5, 2.5), CLIP + 0.05, 0.12)
put(tone(1046.5, 0.5, 5), CLIP + END_A, 0.25)  # 'ding' bij de tip
for f in (392.0, 523.25, 659.25): put(tone(f, 2.5, 1.2), CLIP + END_A + 0.1, 0.07)
buf = buf[: int(DUR * SR)]; buf = buf / np.max(np.abs(buf)) * 0.85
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
