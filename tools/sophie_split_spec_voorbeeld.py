# Scènes Efteling-hack (30 dec 2026). Tijden uit words.json.
KEY = {'efteling', 'hackers', 'namen', 'adressen', 'e-mailadressen', 'oplichters', 'gekopieerd', 'echte', 'mail', 'klik', 'niet', 'zelf', 'stuur', 'reacties'}

def chip(d, t, t0, tekst, y=170, kleur=None):
    p = ease((t - t0) / 0.25); f = F(700, 34); w = d.textlength(tekst, font=f) + 48
    x = (W - w) / 2; yy = y + int((1 - p) * 30)
    d.rounded_rectangle([x, yy, x + w, yy + 62], 31, fill=kleur or WHITE)
    d.text((x + w / 2, yy + 31), tekst, font=f, fill=WHITE if kleur else DBLUE, anchor='mm')

def kop(d, t, t0, tekst, y=260, size=84, kleur=WHITE):
    p = ease((t - t0 - 0.08) / 0.3); f = F(700, size)
    d.text((W / 2, y + int((1 - p) * 25)), tekst, font=f, fill=tuple(int(kleur[i] * p + NAVY[i] * (1 - p)) for i in range(3)), anchor='mt')

def mailkaart(layer, t, t0, y, afz, onderwerp, link, schaal=1.0):
    p = back((t - t0) / 0.45)
    w, h = int(840 * schaal), int(300 * schaal)
    card = Image.new('RGBA', (w + 60, h + 60), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([30, 40, w + 30, h + 40], 34, fill=(0, 0, 0, 120))
    card = card.filter(ImageFilter.GaussianBlur(16)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([30, 30, w + 30, h + 30], 34, fill=WHITE)
    cd.ellipse([60, 62, 132, 134], fill=(230, 236, 248)); cd.text((96, 98), '✉', font=G(40), fill=DBLUE, anchor='mm')
    cd.text((152, 66), afz, font=F(700, 32), fill=(20, 28, 45))
    cd.text((152, 106), 'nu', font=F(400, 24), fill=(120, 130, 150))
    cd.text((60, 160), onderwerp, font=F(600, 30), fill=(30, 40, 60))
    cd.text((60, 212), link, font=F(600, 28), fill=DBLUE)
    x = (W - w - 60) // 2; yy = int(y - (1 - p) * 420)
    layer.alpha_composite(card, (x, yy))

def stempel(layer, t, t0, tekst, y, sub=None):
    if t < t0: return
    p = min(1.0, (t - t0) / 0.16); sc = 1.6 - 0.6 * p
    f = F(700, 92); tmp = ImageDraw.Draw(layer)
    tw = max(tmp.textlength(r, font=f) for r in tekst.split('\n')) + 80; th = 110 * len(tekst.split('\n')) + (60 if sub else 30)
    st = Image.new('RGBA', (int(tw), int(th)), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([0, 0, tw - 1, th - 1], 22, fill=RED + (240,), outline=WHITE, width=6)
    yy = 18
    for r in tekst.split('\n'): sd.text((tw / 2, yy), r, font=f, fill=WHITE, anchor='mt'); yy += 104
    if sub: sd.text((tw / 2, yy + 4), sub, font=F(600, 32), fill=(255, 225, 225), anchor='mt')
    st = st.rotate(-7, expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * sc), int(st.height * sc)), Image.LANCZOS)
    a = st.split()[3].point(lambda v: int(v * p)); st.putalpha(a)
    layer.alpha_composite(st, (int((W - st.width) / 2), int(y - st.height / 2)))

def s_hook(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'DATALEK', kleur=RED)
    kop(d, t, t0, 'Efteling gehackt', y=262, size=96)
    mailkaart(layer, t, t0 + 0.25, 470, 'Klantenservice pretpark', 'Uw ticket is dubbel afgeschreven…', 'terugbetaling-ticket.nep')

def s_lijst(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'GEKOPIEERD')
    items = [('Namen', 4.16), ('Adressen', 4.8), ('E-mailadressen', 5.54)]
    n = sum(1 for _, ts in items if t >= ts)
    f = F(700, 44)
    d.text((W - 90, 200), f'{n}/3', font=F(700, 56), fill=YEL if n == 3 else WHITE, anchor='rm')
    for k, (txt, ts) in enumerate(items):
        y = 300 + k * 140; on = t >= ts; q = ease((t - ts) / 0.25)
        d.rounded_rectangle([110, y, W - 110, y + 112], 26, fill=(255, 235, 238) if on else (20, 38, 78), outline=RED if on else (60, 90, 150), width=4)
        d.text((260, y + 56), txt, font=f, fill=(40, 20, 30) if on else (150, 170, 210), anchor='lm')
        cx, cy = 180, y + 56; r = int(34 * (0.6 + 0.4 * q)) if on else 30
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED if on else (40, 60, 105))
        if on: d.text((cx, cy), '!', font=F(700, 44), fill=WHITE, anchor='mm')
    if t >= 7.06:
        q = ease((t - 7.06) / 0.3); fb = F(700, 36); tx = 'van bezoekers én medewerkers'
        w = d.textlength(tx, font=fb) + 56; x = (W - w) / 2; y = 750 + int((1 - q) * 20)
        d.rounded_rectangle([x, y, x + w, y + 70], 35, fill=WHITE); d.text((W / 2, y + 35), tx, font=fb, fill=DBLUE, anchor='mm')

def s_nep(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'OPLICHTERS')
    kop(d, t, t0, 'Een heel echte mail', y=262, size=74)
    mailkaart(layer, t, t0 + 0.15, 400, 'Klantenservice pretpark', 'Vraag hier je terugbetaling aan', 'tickets-terugbetaling.nep')
    stempel(layer, t, 10.3, 'NEP', 600, 'Ziet er echt uit')

def s_klik(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'ONTHOUD')
    if t < 14.46:
        mailkaart(layer, t, t0 - 1, 300, 'Klantenservice pretpark', 'Vraag hier je terugbetaling aan', 'tickets-terugbetaling.nep')
        stempel(layer, t, t0 + 0.05, 'NIET\nKLIKKEN', 560)
    else:
        q = ease((t - 14.46) / 0.3)
        kop(d, t, 14.46, 'Ga zelf naar de site', y=270, size=76)
        bx0, by = 120, 470 + int((1 - q) * 30)
        d.rounded_rectangle([bx0, by, W - bx0, by + 110], 55, fill=WHITE)
        d.rounded_rectangle([bx0+50, by+50, bx0+88, by+80], 6, fill=GRN); d.arc([bx0+56, by+28, bx0+82, by+70], 180, 360, fill=GRN, width=6)
        typed = 'website zelf intypen'[: int(max(0, t - 14.6) * 22)]
        d.text((bx0 + 120, by + 55), typed + ('|' if int(t * 3) % 2 else ''), font=F(600, 40), fill=(30, 40, 60), anchor='lm')
        d.text((W / 2, by + 180), 'of open de officiële app', font=F(600, 40), fill=LBLUE, anchor='mm')

def s_deel(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'DEEL DIT')
    kop(d, t, t0, 'Stuur dit door', y=262, size=84)
    for k in range(3):
        q = ease((t - t0 - 0.2 - k * 0.25) / 0.4)
        if q <= 0: continue
        x = 180 + k * 260; y = 560 - int(q * 60)
        d.rounded_rectangle([x, y, x + 220, y + 120], 30, fill=WHITE if k != 1 else BLUE)
        d.text((x + 110, y + 60), '➜', font=G(60), fill=DBLUE if k != 1 else WHITE, anchor='mm')

def s_vraag(layer, t, t0):
    d = ImageDraw.Draw(layer)
    chip(d, t, t0, 'JOUW BEURT')
    q = back((t - t0) / 0.4)
    f = F(700, int(260 * max(0.2, q)))
    d.text((W / 2, 470), '?', font=f, fill=YEL, anchor='mm')
    if t >= 19.1:
        r = ease((t - 19.1) / 0.3); y = 650 + int((1 - r) * 30)
        tx = 'Was jij er dit jaar?'; fb = F(700, 46); w = d.textlength(tx, font=fb) + 70
        d.rounded_rectangle([(W - w) / 2, y, (W + w) / 2, y + 96], 48, fill=WHITE)
        d.text((W / 2, y + 48), tx, font=fb, fill=DBLUE, anchor='mm')

SCENES = [(0.0, s_hook), (1.96, s_lijst), (8.52, s_nep), (13.08, s_klik), (15.58, s_deel), (17.9, s_vraag)]
EIND = [('label', 'Efteling gehackt'), ('kop', 'Namen, adressen en\ne-mailadressen gekopieerd'),
        ('accent', 'Mail over tickets of terugbetaling? Klik niet, ga zelf naar de site.'),
        ('vraag', 'Was jij er dit jaar? Laat het weten in de reacties.')]
SFX = ([0.0, 1.96, 8.52, 13.08, 15.58, 17.9], [0.3, 4.16, 4.8, 5.54, 7.06, 14.46, 19.1], [10.3, 13.13])
