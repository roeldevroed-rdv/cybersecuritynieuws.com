"""Splitscreen-reel met Sophie (eigen CyberSecurityNieuws-stijl).
Boven: bewegende graphics in huisstijl. Midden: ondertitels van 1-2 woorden (kernwoord geel).
Onder: Sophie (HeyGen-opname, bijgesneden). Daarna de vaste eindkaart.

Gebruik: python3 tools/sophie_split.py <map> <uit.mp4> [handle]
<map> bevat: kort.mp4 (Sophie, 1080x1920), voice.wav, words.json ([[woord, start, eind], ...]),
spec.py met KEY (set kernwoorden), SCENES (lijst (start, functie)), EIND (kaartregels), SFX (whoosh, pops, impacts).
Voorbeeld van spec.py: tools/sophie_split_spec_voorbeeld.py."""
import json, runpy, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO))
from tools.reel_eindkaart import kaart, logo_wit
from tools.nieuwsreel import sfx_track

D = Path(sys.argv[1]); OUT = Path(sys.argv[2])
HANDLE = sys.argv[3] if len(sys.argv) > 3 else '@cybersecuritynieuws'
W, H, FPS = 1080, 1920, 30
TOP, MID, BOT = 880, 985, 1060          # graphics tot TOP, ondertitels rond MID, Sophie vanaf BOT
NAVY = (6, 16, 38); NAVY2 = (10, 35, 80); BLUE = (10, 141, 255); DBLUE = (0, 91, 255); LBLUE = (190, 228, 255)
YEL = (255, 210, 60); RED = (235, 55, 70); GRN = (40, 200, 120); WHITE = (255, 255, 255)
F = lambda w, s: ImageFont.truetype(str(REPO / f'assets/fonts/IBMPlexSans-{w}.ttf'), s)
G = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)  # symbolen (✉ ➜)
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def back(x):  # overshoot
    x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------- achtergrond bovenin: merkverloop + raster + gloed
bg = Image.new('RGB', (W, H), NAVY)
dd = ImageDraw.Draw(bg)
for y in range(H):
    k = y / TOP
    c = tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * max(0, 1 - abs(k - 0.45) * 1.6)) for i in range(3))
    dd.line([(0, y), (W, y)], fill=c)
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
for x in range(0, W, 60): od.line([(x, 0), (x, TOP + 200)], fill=(80, 140, 255, 16))
for y in range(0, TOP + 200, 60): od.line([(0, y), (W, y)], fill=(80, 140, 255, 16))
glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([140, 200, 940, 900], fill=(10, 141, 255, 60))
bg = Image.alpha_composite(Image.alpha_composite(bg.convert('RGBA'), ov), glow.filter(ImageFilter.GaussianBlur(130)))
lg = logo_wit(); lg = lg.resize((260, int(lg.height * 260 / lg.width)), Image.LANCZOS)
bg.alpha_composite(lg, (60, 60))

spec = runpy.run_path(str(D / 'spec.py'), init_globals=dict(
    W=W, TOP=TOP, F=F, G=G, ease=ease, back=back, NAVY=NAVY, BLUE=BLUE, DBLUE=DBLUE, LBLUE=LBLUE,
    YEL=YEL, RED=RED, GRN=GRN, WHITE=WHITE, HANDLE=HANDLE, Image=Image, ImageDraw=ImageDraw, ImageFilter=ImageFilter))
KEY, SCENES, EIND, SFX = spec['KEY'], spec['SCENES'], spec['EIND'], spec['SFX']

# ---------- ondertitels: 1-2 woorden, groot, kernwoord geel
words = json.load(open(D / 'words.json'))
groups, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 2 or w[0][-1] in '.,?!' or len(w[0]) > 9: groups.append(cur); cur = []
if cur: groups.append(cur)
def caption(im, t):
    g = None
    for gr in groups:
        if gr[0][1] - 0.04 <= t: g = gr
    if g is None or t > g[-1][2] + 0.35: return
    d = ImageDraw.Draw(im)
    txt = [w[0].rstrip('.,?!') for w in g]
    p = back((t - g[0][1] + 0.04) / 0.18)
    f = F(700, int(96 * (0.85 + 0.15 * p)))
    tot = d.textlength(' '.join(txt), font=f)
    while tot > W - 120: f = F(700, f.size - 4); tot = d.textlength(' '.join(txt), font=f)
    x = (W - tot) / 2; y = MID - f.size / 2 - 10
    for w, s in zip(g, txt):
        key = w[0].rstrip('.,?!').lower() in KEY
        d.text((x + 4, y + 5), s, font=f, fill=(0, 0, 0))
        d.text((x, y), s, font=f, fill=YEL if key else WHITE, stroke_width=6, stroke_fill=(0, 30, 90))
        x += d.textlength(s + ' ', font=f)

# ---------- Sophie onderin
SH = H - BOT
mask = Image.new('L', (W, SH), 255); md = ImageDraw.Draw(mask)
for i in range(70): md.line([(0, i), (W, i)], fill=int(255 * i / 70))
def sophie_reader():
    cy = spec.get('UITSNEDE_Y', 70)  # bovenkant uitsnede; 0 als kort.mp4 al 1080x860 is
    cmd = ['ffmpeg', '-v', 'error', '-i', str(D / 'kort.mp4'), '-vf', f'crop={W}:{SH}:0:{cy},fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = W * SH * 3; last = None
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        last = Image.frombytes('RGB', (W, SH), b); yield last
    while True: yield last

dur = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(D / 'kort.mp4')],
                                capture_output=True, text=True).stdout)['format']['duration']
MAIN = float(dur); END = 3.2; DUR = MAIN + END

def frame(t, soph):
    im = bg.copy()
    s = soph.convert('RGBA'); s.putalpha(mask); im.alpha_composite(s, (0, BOT))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, BOT + 30, 40 + 300, BOT + 102], 14, fill=(10, 126, 232))
    d.text((60, BOT + 36), spec.get('NAAM', 'Sophie Carter'), font=F(700, 30), fill=WHITE)
    d.text((60, BOT + 72), spec.get('FUNCTIE', 'AI-presentator'), font=F(600, 20), fill=LBLUE)
    i = max(k for k, sc in enumerate(SCENES) if sc[0] <= t)
    layer = Image.new('RGBA', (W, TOP + 60), (0, 0, 0, 0))
    SCENES[i][1](layer, t, SCENES[i][0])
    im.alpha_composite(layer, (0, 0))
    caption(im, t)
    return im.convert('RGB')

T = D / f'tmp-{OUT.stem}'; T.mkdir(exist_ok=True)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(T / 'main.mp4')], stdin=subprocess.PIPE)
rd = sophie_reader()
for n in range(int(MAIN * FPS)): p.stdin.write(frame(n / FPS, next(rd)).tobytes())
p.stdin.close(); p.wait()
kaart(EIND, T / 'eind.png', handle=HANDLE)
sfx_track(T / 'sfx.wav', DUR, SFX[0] + [MAIN - 0.15], SFX[1], SFX[2])
muz = REPO / 'assets' / 'muziek-spanning.mp3'
inputs = ['-i', str(T / 'main.mp4'), '-loop', '1', '-t', str(END), '-i', str(T / 'eind.png'), '-i', str(D / 'voice.wav'), '-i', str(T / 'sfx.wav')]
fc = f'[1:v]scale={W}:{H},fps={FPS},format=yuv420p[e];[0:v][e]concat=n=2:v=1:a=0[v];[2:a]apad[vo];'
if muz.exists():
    inputs += ['-ss', '2', '-i', str(muz)]
    fc += f'[4:a]volume={spec.get('MUZIEK', 0.11)},afade=t=out:st={DUR-1.5}:d=1.5[m];[vo][3:a][m]amix=inputs=3:duration=first:normalize=0,atrim=0:{DUR}[a]'
else:
    fc += f'[vo][3:a]amix=inputs=2:duration=first:normalize=0,atrim=0:{DUR}[a]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', str(DUR),
                '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', str(OUT)], check=True)
print('klaar', OUT)
