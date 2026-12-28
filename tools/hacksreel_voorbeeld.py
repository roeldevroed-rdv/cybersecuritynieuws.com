"""Eigen CyberSecurityNieuws-stijl: donker, telefoon als vast element, dreigingsmeter,
witte ondertitels op blauw met gele kernwoorden, camerabeeld onderin met naambalk.
Gebruik: python3 maak2.py <map> <uit.mp4> [handle] [camvideo]"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = Path('/home/user/cybersecuritynieuws.com'); sys.path.insert(0, str(REPO))
from tools.reel_eindkaart import kaart, logo_wit
from tools.nieuwsreel import sfx_track

D = Path(sys.argv[1]); OUT = Path(sys.argv[2])
HANDLE = sys.argv[3] if len(sys.argv) > 3 else '@cybersecuritynieuws'
CAM = Path(sys.argv[4]) if len(sys.argv) > 4 else None
W, H, FPS = 1080, 1920, 30
NAVY = (6, 16, 38); NAVY2 = (10, 35, 80); BLUE = (10, 141, 255); LBLUE = (120, 190, 255)
YEL = (255, 210, 60); RED = (235, 55, 70); ORA = (255, 140, 40); GRN = (40, 200, 120); WHITE = (255, 255, 255)
F = lambda w, s: ImageFont.truetype(str(REPO / f'assets/fonts/IBMPlexSans-{w}.ttf'), s)
MONO = lambda s: ImageFont.truetype(str(REPO / 'assets/fonts/JetBrainsMono-Bold.ttf'), s)
words = json.load(open(D / 'words.json'))
MAIN, END = 30.0, 3.2; DUR = MAIN + END
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3

# ---------- achtergrond: donker verloop + raster + gloed
bg = Image.new('RGB', (W, H))
for y in range(H):
    k = y / H; c = tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * max(0, 1 - abs(k - 0.35) * 1.5)) for i in range(3))
    ImageDraw.Draw(bg).line([(0, y), (W, y)], fill=c)
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
for x in range(0, W, 60): od.line([(x, 0), (x, H)], fill=(80, 140, 255, 18))
for y in range(0, H, 60): od.line([(0, y), (W, y)], fill=(80, 140, 255, 18))
glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([100, 250, 980, 1050], fill=(10, 141, 255, 55))
glow = glow.filter(ImageFilter.GaussianBlur(120))
bg = Image.alpha_composite(Image.alpha_composite(bg.convert('RGBA'), ov), glow)
lg = logo_wit(); lg = lg.resize((330, int(lg.height * 330 / lg.width)), Image.LANCZOS)
bg.alpha_composite(lg, ((W - 330) // 2, 70))

# ---------- telefoon
PX, PY, PW, PH = 90, 330, 400, 720       # buitenmaat
SX, SY, SW, SH = PX + 18, PY + 18, PW - 36, PH - 36
def phone_shell(im):
    d = ImageDraw.Draw(im)
    sh = Image.new('RGBA', (PW + 80, PH + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 50, PW + 40, PH + 40], 60, fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(25)), (PX - 40, PY - 40))
    d.rounded_rectangle([PX, PY, PX + PW, PY + PH], 60, fill=(20, 24, 32), outline=(90, 110, 150), width=3)
def screen_mask():
    m = Image.new('L', (SW, SH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, SW - 1, SH - 1], 44, fill=255); return m
SMASK = screen_mask()

def wrap(d, text, f, maxw):
    out, line = [], ''
    for w in text.split():
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) > maxw and line: out.append(line); line = w
        else: line = t
    return out + [line]

shots = [Image.open(D / f'shots/a{i}.png').convert('RGB') for i in range(3)]
TITLES = ['Hack bij bpost: gegevens van identiteitskaarten van 292.000 Belgen gestolen',
          'Datalek bij Roompot: gegevens van gasten uit 2022 tot 2025 gestolen',
          'Hackers stelen creditcardgegevens via gehackte scripts op webwinkels']
PHOTO_Y = [(290, 940), (290, 940), (330, 1000)]

def scr_news(i, t, t0):
    s = Image.new('RGBA', (SW, SH), (250, 250, 252, 255)); d = ImageDraw.Draw(s)
    d.rectangle([0, 0, SW, 90], fill=(10, 126, 232)); d.text((SW // 2, 58), 'CyberSecurityNieuws', font=F(700, 26), fill='white', anchor='mm')
    y0, y1 = PHOTO_Y[i]; ph = shots[i].crop((0, y0, shots[i].width, y1))
    ph = ph.resize((SW, int(ph.height * SW / ph.width)), Image.BILINEAR)
    p = ease((t - t0) / 4); s.paste(ph.crop((0, 0, SW, min(ph.height, 230))), (0, 90))
    d.text((24, 345), 'DATALEKKEN' if i < 2 else 'AANVALLEN', font=F(700, 20), fill=(10, 126, 232))
    y = 380
    for ln in wrap(d, TITLES[i], F(700, 32), SW - 48): d.text((24, y), ln, font=F(700, 32), fill=(17, 19, 24)); y += 40
    for k in range(4): d.rounded_rectangle([24, y + 24 + k * 30, SW - 24 - (k % 2) * 60, y + 40 + k * 30], 6, fill=(225, 228, 233))
    return s

def scr_lock(t, t0):
    s = Image.new('RGBA', (SW, SH), (12, 30, 70, 255)); d = ImageDraw.Draw(s)
    d.text((SW // 2, 110), '22:41', font=F(400, 84), fill='white', anchor='mm')
    d.text((SW // 2, 175), 'woensdag 23 december', font=F(400, 22), fill=(200, 215, 240), anchor='mm')
    items = [('bpost', 'Gegevens van 292.000 Belgen gestolen'), ('Roompot', 'Datalek: gasten 2022-2025'), ('Webwinkels', 'Creditcards gestolen via scripts')]
    for k, (a, b) in enumerate(items):
        q = ease((t - t0 - 0.3 - 0.45 * k) / 0.3)
        if q <= 0: continue
        y = 250 + k * 120 + int((1 - q) * 40)
        box = Image.new('RGBA', (SW - 30, 105), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
        bd.rounded_rectangle([0, 0, SW - 31, 104], 22, fill=(255, 255, 255, int(225 * q)))
        bd.rounded_rectangle([14, 18, 54, 58], 10, fill=RED); bd.text((34, 38), '!', font=F(700, 28), fill='white', anchor='mm')
        bd.text((66, 16), a, font=F(700, 24), fill=(17, 19, 24)); bd.text((66, 50), b, font=F(400, 20), fill=(60, 66, 76))
        s.alpha_composite(box, (15, y))
    return s

def scr_chat(t, t0, afz, tekst, link, stempel=None, t_st=0):
    s = Image.new('RGBA', (SW, SH), (236, 229, 221, 255)); d = ImageDraw.Draw(s)
    d.rectangle([0, 0, SW, 100], fill=(245, 245, 245)); d.ellipse([18, 40, 62, 84], fill=(190, 195, 205))
    d.text((76, 62), afz, font=F(700, 22), fill=(17, 19, 24), anchor='lm')
    q = ease((t - t0) / 0.3)
    if q > 0:
        f = F(400, 24); lines = wrap(d, tekst, f, SW - 90); bh = 40 + 32 * (len(lines) + 1)
        y = 150 + int((1 - q) * 30)
        d.rounded_rectangle([18, y, SW - 30, y + bh], 18, fill='white')
        for k, ln in enumerate(lines): d.text((36, y + 18 + 32 * k), ln, font=f, fill=(17, 19, 24))
        d.text((36, y + 18 + 32 * len(lines)), link, font=F(600, 24), fill=(20, 110, 220))
    if stempel and t >= t_st:
        r = ease((t - t_st) / 0.2); sc = 1.6 - 0.6 * r
        fst = F(700, 58 if len(stempel) < 6 else 40); sw_ = int(ImageDraw.Draw(s).textlength(stempel, font=fst)) + 60
        st = Image.new('RGBA', (sw_, 120), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, sw_ - 6, 114], 16, outline=RED, width=10); sd.text((sw_ // 2, 60), stempel, font=fst, fill=RED, anchor='mm')
        st = st.rotate(-10, expand=True, resample=Image.BICUBIC); st = st.resize((int(st.width * sc), int(st.height * sc)))
        st.putalpha(st.split()[3].point(lambda v: int(v * r)))
        s.alpha_composite(st, ((SW - st.width) // 2, 470 - st.height // 2))
    return s

def scr_checkout(t, t0):
    s = Image.new('RGBA', (SW, SH), (255, 255, 255, 255)); d = ImageDraw.Draw(s)
    d.rectangle([0, 0, SW, 90], fill=(245, 246, 248)); d.text((24, 60), 'Afrekenen', font=F(700, 28), fill=(17, 19, 24), anchor='lm')
    for k, (lab, val) in enumerate([('Kaartnummer', '4821 •••• 1093'), ('Vervaldatum', '08/28'), ('CVC', '•••')]):
        y = 120 + k * 100
        d.text((24, y), lab, font=F(600, 20), fill=(100, 106, 118))
        d.rounded_rectangle([24, y + 28, SW - 24, y + 78], 10, outline=(205, 210, 220), width=2); d.text((40, y + 53), val, font=F(400, 24), fill=(17, 19, 24), anchor='lm')
    q = ease((t - t0 - 0.4) / 0.35)
    if q > 0:
        y = 440 + int((1 - q) * 120)
        d.rounded_rectangle([18, y, SW - 18, y + 190], 14, fill=(25, 28, 36))
        for k, ln in enumerate(['<script src="vertaal.js">', 'stuur(kaart, cvc)', '→ criminelen']):
            d.text((34, y + 24 + k * 50), ln, font=MONO(21), fill=(255, 120, 120) if k else (150, 200, 255))
    return s

def scr_home(t, t0):
    s = Image.new('RGBA', (SW, SH), (6, 16, 38, 255)); d = ImageDraw.Draw(s)
    l2 = logo_wit(); l2 = l2.resize((SW - 80, int(l2.height * (SW - 80) / l2.width)), Image.LANCZOS)
    s.alpha_composite(l2, (40, 180))
    d.text((SW // 2, 380), 'Elke week de hacks', font=F(700, 28), fill='white', anchor='mm')
    d.text((SW // 2, 420), 'die ertoe doen', font=F(700, 28), fill=LBLUE, anchor='mm')
    fw = F(700, 22); w = d.textlength('Volgen', font=fw)
    q = ease((t - t0 - 0.3) / 0.3)
    d.rounded_rectangle([(SW - w) / 2 - 40, 480, (SW + w) / 2 + 40, 540], 30, fill=(255, 255, 255) if q > 0.5 else (10, 141, 255))
    d.text((SW // 2, 510), 'Volgen', font=fw, fill=(10, 126, 232) if q > 0.5 else (255, 255, 255), anchor='mm')
    return s

# ---------- rechterpaneel: feit + dreigingsmeter
RX = 530
def panel(d, t, t0, kop, groot, sub, niveau, chip=None, count=None):
    p = ease((t - t0 - 0.15) / 0.35)
    col = lambda c: tuple(int(c[i] * p + NAVY[i] * (1 - p)) for i in range(3))
    d.text((RX, 380), kop.upper(), font=F(700, 30), fill=col(LBLUE))
    g = groot
    if count:
        q = ease((t - count[0]) / 1.2) if t >= count[0] else 0
        g = f'{int(count[1] * q):,}'.replace(',', '.')
    f = F(700, 104)
    while d.textlength(g, font=f) > W - RX - 50: f = F(700, f.size - 6)
    d.text((RX, 420), g, font=f, fill=col(WHITE))
    y = 420 + f.size + 20
    for ln in wrap(d, sub, F(600, 38), W - RX - 60): d.text((RX, y), ln, font=F(600, 38), fill=col((210, 222, 240))); y += 48
    if chip:
        y += 18; fc = F(700, 28); w = d.textlength(chip, font=fc)
        d.rounded_rectangle([RX, y, RX + w + 40, y + 52], 26, fill=col(WHITE)); d.text((RX + 20, y + 26), chip, font=fc, fill=col((10, 126, 232)), anchor='lm')
    if niveau is not None:
        ym = 900
        d.text((RX, ym - 50), 'DREIGING', font=F(700, 24), fill=col(LBLUE))
        kl = [GRN, (170, 210, 60), YEL, ORA, RED]
        n = niveau * ease((t - t0 - 0.6) / 0.8)
        for k in range(5):
            x = RX + k * 92
            on = k < n
            d.rounded_rectangle([x, ym, x + 80, ym + 34], 8, fill=kl[k] if on else (40, 55, 85))
        lab = ['', 'Laag', 'Laag', 'Middel', 'Hoog', 'Kritiek'][niveau]
        d.text((RX, ym + 50), lab, font=F(700, 36), fill=col(kl[niveau - 1]))

# ---------- camerabeeld onderin
CX, CY, CW, CH = 70, 1215, 940, 400
def cam_box(im, t):
    d = ImageDraw.Draw(im)
    if CAM:
        pass
    box = Image.new('RGBA', (CW, CH), (14, 26, 52, 255)); bd = ImageDraw.Draw(box)
    bd.ellipse([CW // 2 - 70, 70, CW // 2 + 70, 210], fill=(40, 60, 100)); bd.rounded_rectangle([CW // 2 - 150, 230, CW // 2 + 150, 420], 90, fill=(40, 60, 100))
    bd.text((CW // 2, 40), 'HIER KOM JIJ IN BEELD', font=F(700, 26), fill=(120, 150, 200), anchor='mm')
    m = Image.new('L', (CW, CH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], 28, fill=255); box.putalpha(m)
    im.alpha_composite(box, (CX, CY))
    d.rounded_rectangle([CX - 3, CY - 3, CX + CW + 3, CY + CH + 3], 30, outline=BLUE, width=6)
    # naambalk
    fn = F(700, 30); fs = F(600, 22)
    d.rounded_rectangle([CX + 24, CY + CH - 92, CX + 24 + 380, CY + CH - 24], 14, fill=(10, 126, 232))
    d.text((CX + 44, CY + CH - 84), 'Roel de Vroed', font=fn, fill='white')
    d.text((CX + 44, CY + CH - 48), 'CyberSecurityNieuws', font=fs, fill=(210, 230, 255))
    # live-stip
    if int(t * 2) % 2 == 0: d.ellipse([CX + CW - 120, CY + 26, CX + CW - 100, CY + 46], fill=RED)
    d.text((CX + CW - 90, CY + 36), 'LIVE', font=F(700, 22), fill='white', anchor='lm')

# ---------- ondertitels: wit op blauw, gele kernwoorden
KEY = {'hacks', 'bpost.', '292.000', 'identiteitskaart', 'Roompot.', 'oplichters', 'webwinkels.', 'creditcardgegevens', 'nooit', 'link', 'ertoe', 'doen.', 'gestolen.'}
groups, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w[0][-1] in '.:?,': groups.append(cur); cur = []
if cur: groups.append(cur)
def caption(d, t):
    g = None
    for gr in groups:
        if gr[0][1] - 0.05 <= t: g = gr
    if g is None or t > g[-1][2] + 0.5: return
    shown = [w for w in g if w[1] - 0.05 <= t]; txt = [w[0].rstrip('.,:?') for w in shown]
    f = F(700, 62); tot = d.textlength(' '.join(txt), font=f)
    if tot > 900: f = F(700, int(62 * 900 / tot)); tot = d.textlength(' '.join(txt), font=f)
    x = (W - tot) / 2; y = 1120
    d.rounded_rectangle([x - 28, y - 12, x + tot + 28, y + f.size + 22], 22, fill=(10, 126, 232))
    for w, s in zip(shown, txt):
        d.text((x, y), s, font=f, fill=YEL if w[0] in KEY else WHITE); x += d.textlength(s + ' ', font=f)

# ---------- scènes
def chipkop(d, t, t0, chip, titel):
    p = ease((t - t0) / 0.3); fc = F(700, 34); ft = F(700, 58)
    wc = d.textlength(chip, font=fc) + 44; wt = d.textlength(titel, font=ft)
    x = (W - (wc + 20 + wt)) / 2; y = 215 + int((1 - p) * 20)
    d.rounded_rectangle([x, y, x + wc, y + 60], 30, fill=WHITE); d.text((x + wc / 2, y + 30), chip, font=fc, fill=(10, 126, 232), anchor='mm')
    d.text((x + wc + 20, y + 30), titel, font=ft, fill=tuple(int(255 * p + NAVY[i] * (1 - p)) for i in range(3)), anchor='lm')

SC = [  # start, chip, titel, scherm, paneel
    (0.0, 'DEZE WEEK', '3 hacks', lambda t, s: scr_lock(t, s), lambda d, t, s: panel(d, t, s, 'Deze week', '3', 'hacks die jou kunnen raken', None)),
    (2.75, 'HACK 1', 'bpost', lambda t, s: scr_news(0, t, s), lambda d, t, s: panel(d, t, s, 'Gestolen', '292.000', 'identiteitskaarten van Belgen', 4, 'Sign4Me', (4.7, 292000))),
    (9.40, 'HACK 2', 'Roompot', lambda t, s: scr_news(1, t, s) if t < 14.9 else scr_chat(t, 14.9, 'Vakantiepark Service', 'U heeft te veel betaald voor uw verblijf. Vraag uw geld terug via:', 'terugbetaling-verblijf.nep', 'NEP', 15.9),
        lambda d, t, s: panel(d, t, s, 'Gasten', '2022–2025', 'naam, adres en verblijf gestolen', 4, 'Pas op voor nepberichten')),
    (17.15, 'HACK 3', 'Webwinkels', lambda t, s: scr_news(2, t, s) if t < 20.0 else scr_checkout(t, 20.0),
        lambda d, t, s: panel(d, t, s, 'Gestolen', 'Creditcards', 'via gehackte scripts op betaalpagina\'s', 5, 'Je merkt niets')),
    (24.05, 'TIP', 'Wat je doet', lambda t, s: scr_chat(t, s, 'Onbekend nummer', 'Je pakket kan niet worden bezorgd. Bevestig je adres:', 'pakket-bezorgen.nep', 'NIET KLIKKEN', 25.0),
        lambda d, t, s: panel(d, t, s, 'Onthoud', 'Klik nooit', 'op een link in een onverwacht bericht', None)),
    (27.10, 'VOLG', 'ons', lambda t, s: scr_home(t, s), lambda d, t, s: panel(d, t, s, 'Elke week', HANDLE, 'de hacks die ertoe doen', None)),
]

def frame(t):
    im = bg.copy(); d = ImageDraw.Draw(im)
    i = max(k for k, s in enumerate(SC) if s[0] <= t); s0, chip, titel, scr, pan = SC[i]
    chipkop(d, t, s0, chip, titel)
    phone_shell(im)
    sc = scr(t, s0); sc.putalpha(SMASK); im.alpha_composite(sc, (SX, SY))
    pan(d, t, s0)
    cam_box(im, t)
    caption(d, t)
    return im.convert('RGB')

T = D / 'tmp2'; T.mkdir(exist_ok=True)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(T / 'main.mp4')], stdin=subprocess.PIPE)
for n in range(int(MAIN * FPS)): p.stdin.write(frame(n / FPS).tobytes())
p.stdin.close(); p.wait()
kaart([('label', 'Onthoud'), ('kop', 'Klik nooit op een link\nin een onverwacht bericht'),
       ('accent', 'Twijfel? Ga zelf naar de site of app.'),
       ('vraag', 'Welke hack raakt jou? Laat het weten in de reacties.')], T / 'eind.png', handle=HANDLE)
starts = [s[0] for s in SC]
sfx_track(T / 'sfx.wav', DUR, starts[1:] + [14.9, 20.0, MAIN - 0.15], [0.3, 0.75, 1.2, 4.7, 26.0], [15.9, 25.0])
muz = D.parent / 'sketch-voetbal/muziek.mp3'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(T / 'main.mp4'), '-loop', '1', '-t', str(END), '-i', str(T / 'eind.png'),
    '-i', str(D / 'voice.wav'), '-i', str(T / 'sfx.wav'), '-ss', '2', '-i', str(muz), '-filter_complex',
    f'[1:v]scale={W}:{H},fps={FPS},format=yuv420p[e];[0:v][e]concat=n=2:v=1:a=0[v];[2:a]apad[vo];[4:a]volume=0.09,afade=t=out:st={DUR-1.5}:d=1.5[m];'
    f'[vo][3:a][m]amix=inputs=3:duration=first:normalize=0,atrim=0:{DUR}[a]',
    '-map', '[v]', '-map', '[a]', '-t', str(DUR), '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', str(OUT)], check=True)
print('klaar', OUT)
