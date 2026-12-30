# Roel: 'Het enige wat je in 2027 gewoon moet doen' (30 dec 2026)
import math, random
NAAM, FUNCTIE, UITSNEDE_Y = 'Roel de Vroed', 'CyberSecurityNieuws', 0
KEY = {'2027','data','beschermen','voornemen','miljoenen','straat','jou','oplichters','echt','beveilig','tweestapsverificatie','updates','niet','luie','reet','cybersecuritynieuws','reacties','laters'}

def meng(c, p): return tuple(int(c[i]*p + NAVY[i]*(1-p)) for i in range(3))
def chip(d, t, t0, s, y=165, kleur=None):
    p = ease((t-t0)/.25); f = F(700,34); w = d.textlength(s,font=f)+48; x=(W-w)/2; yy=y+int((1-p)*30)
    d.rounded_rectangle([x,yy,x+w,yy+62],31,fill=kleur or WHITE); d.text((W/2,yy+31),s,font=f,fill=WHITE if kleur else DBLUE,anchor='mm')
def kop(d, t, t0, s, y=255, size=80, kleur=WHITE):
    p = ease((t-t0-.05)/.3); d.text((W/2,y+int((1-p)*25)),s,font=F(700,size),fill=meng(kleur,p),anchor='mt')
def zoomin(layer, im, cx, cy, p):
    if p <= 0.02: return
    s = im.resize((max(1,int(im.width*p)),max(1,int(im.height*p))),Image.BICUBIC); layer.alpha_composite(s,(max(0,int(cx-s.width/2)),max(0,int(cy-s.height/2))))
def stempel(layer, t, t0, s, y, hoek=-7):
    if t < t0: return
    p=min(1,(t-t0)/.16); f=F(700,100); w=int(ImageDraw.Draw(layer).textlength(s,font=f))+80
    st=Image.new('RGBA',(w,150),(0,0,0,0)); sd=ImageDraw.Draw(st); sd.rounded_rectangle([0,0,w-1,149],22,fill=RED+(245,),outline=WHITE,width=6); sd.text((w/2,72),s,font=f,fill=WHITE,anchor='mm')
    st=st.rotate(hoek,expand=True,resample=Image.BICUBIC); zoomin(layer,st,W/2,y,1.6-.6*p)

def _slot(dicht):  # schild met slot, 2x getekend
    im=Image.new('RGBA',(840,960),(0,0,0,0)); d=ImageDraw.Draw(im)
    pts=[(420,20),(800,150),(800,470)]+[(420+380*math.cos(a),470+460*math.sin(a)*1.0) for a in [i*math.pi/40 for i in range(1,40)]]+[(40,470),(40,150)]
    d.polygon(pts,fill=BLUE); 
    k=[(420+(x-420)*.88,470+(y-470)*.88) for x,y in pts]; d.polygon(k,fill=(8,60,160))
    dy=0 if dicht else -70
    d.arc([300,250+dy,540,510+dy],180,360,fill=WHITE,width=44); d.rectangle([300,378+dy,343,470],fill=WHITE)
    d.rectangle([497,378+dy,540,470 if dicht else 400+dy],fill=WHITE)
    d.rounded_rectangle([250,440,590,700],40,fill=WHITE); d.ellipse([385,520,455,590],fill=(8,60,160)); d.rectangle([405,570,435,640],fill=(8,60,160))
    return im.resize((420,480),Image.LANCZOS)
SLOT_O,SLOT_D=_slot(False),_slot(True)

random.seed(7)
VONK=[(random.uniform(0,2*math.pi),random.uniform(180,520),random.choice([YEL,BLUE,WHITE,LBLUE,RED]),random.uniform(6,15)) for _ in range(70)]
def vuurwerk(d,t,t0,cx=540,cy=470,duur=1.1):
    q=(t-t0)/duur
    if not 0<q<1: return
    for a,r,c,s in VONK:
        rr=r*ease(q)*1.1; x=cx+math.cos(a)*rr; y=cy+math.sin(a)*rr*.75+140*q*q; g=s*(1-q)
        d.ellipse([x-g,y-g,x+g,y+g],fill=c)

def s_hook(layer,t,t0):
    d=ImageDraw.Draw(layer)
    if t<2.75:
        kop(d,-9,-10,'Het enige wat je',y=190,size=74); 
        d.text((W/2,790),'gewoon moet doen',font=F(700,74),fill=WHITE,anchor='mm')
        f=F(700,300); q=ease((t-.55)/.55)   # 2026 klapt om naar 2027
        d.text((W/2-90,520),'202',font=f,fill=YEL,anchor='mm'); x=W/2+255
        cel=Image.new('RGBA',(230,340),(0,0,0,0)); cd=ImageDraw.Draw(cel)
        cd.text((115,170-int(q*340)),'6',font=f,fill=WHITE,anchor='mm'); cd.text((115,510-int(q*340)),'7',font=f,fill=YEL,anchor='mm')
        layer.alpha_composite(cel,(int(x-115),350)); vuurwerk(d,t,1.0)
    else:
        kop(d,t,2.75,'Je data beschermen',y=190,size=88,kleur=YEL); zoomin(layer,SLOT_D if t>3.25 else SLOT_O,W/2,590,back((t-2.75)/.35))

def s_voornemen(layer,t,t0):
    d=ImageDraw.Draw(layer); p=back((t-t0)/.4); y0=int(210-(1-p)*400)
    k=Image.new('RGBA',(800,600),(0,0,0,0)); kd=ImageDraw.Draw(k)
    kd.rounded_rectangle([0,20,799,599],30,fill=(255,253,244)); kd.rounded_rectangle([0,20,799,130],30,fill=DBLUE); kd.rectangle([0,90,799,130],fill=DBLUE)
    for x in (180,400,620): kd.rounded_rectangle([x-12,0,x+12,56],12,fill=(200,215,240))
    kd.text((400,80),'GOED VOORNEMEN 2027',font=F(700,44),fill=WHITE,anchor='mm')
    kd.rounded_rectangle([70,250,170,350],18,outline=(30,40,60),width=8); kd.text((210,300),'Mijn data',font=F(700,66),fill=(20,28,45),anchor='lm'); kd.text((210,385),'beschermen',font=F(700,66),fill=(20,28,45),anchor='lm')
    q=ease((t-5.0)/.35)
    if q>0:
        a,b,c=(85,300),(118,340),(190,225); u=min(1,q*2.5); kd.line([a,(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)],fill=GRN,width=20)
        if q>.4: v=(q-.4)/.6; kd.line([b,(b[0]+(c[0]-b[0])*v,b[1]+(c[1]-b[1])*v)],fill=GRN,width=20)
    if t>5.7: kd.text((400,510),'cadeautje van Roel',font=F(600,38),fill=DBLUE,anchor='mm')
    k=k.rotate(-3+1.0*math.sin(t*3),expand=True,resample=Image.BICUBIC); layer.alpha_composite(k,(int((W-k.width)/2),max(0,y0)) if y0>=0 else (int((W-k.width)/2),0),(0,max(0,-y0)))

def s_lek(layer,t,t0):
    d=ImageDraw.Draw(layer); chip(d,t,t0,'2026',kleur=RED)
    if t<9.64:
        n=int(6000000*ease((t-6.95)/1.7)); s=f'{n:,}'.replace(',','.')+('+' if n>=5990000 else '')
        d.text((W/2,380),s,font=F(700,170),fill=WHITE,anchor='mm'); d.text((W/2,500),'klanten, alleen al bij Odido',font=F(600,44),fill=LBLUE,anchor='mm')
    else: kop(d,t,9.64,'En jij?',y=300,size=170,kleur=YEL)
    m=int(24*ease((t-7.3)/1.9))
    for i in range(24):
        x=120+(i%12)*76; y=600+(i//12)*130; jij=(i==17 and t>=9.64); c=YEL if jij else (RED if i<m else (60,85,135)); g=1.35 if jij else 1
        d.ellipse([x-17*g,y-17*g,x+17*g,y+17*g],fill=c); d.pieslice([x-30*g,y+20,x+30*g,y+20+70*g],180,360,fill=c)

def s_nep(layer,t,t0):
    d=ImageDraw.Draw(layer); chip(d,t,t0,'OPLICHTERS',kleur=RED)
    R=[(12.46,(37,170,90),'Appje','Hoi, dit is mijn nieuwe nummer'),(13.1,DBLUE,'Mailtje','Uw rekening wordt geblokkeerd'),(13.6,(120,80,220),'Telefoontje','"U spreekt met uw bank"')]
    if t<12.4: 
        d.text((W/2,480),'gebruiken jouw data',font=F(700,int(84*back((t-11.55)/.3)) if t>11.56 else 1),fill=WHITE,anchor='mm')
    for i,(ts,c,a,b) in enumerate(R):
        if t<ts: continue
        p=back((t-ts)/.3); x=int(110+(1-p)*(700 if i%2 else -700)); y=270+i*180
        d.rounded_rectangle([x,y,x+860,y+150],30,fill=WHITE); d.rounded_rectangle([x+26,y+27,x+122,y+123],26,fill=c)
        if i==0: d.rounded_rectangle([x+46,y+50,x+102,y+88],14,fill=WHITE); d.polygon([(x+56,y+84),(x+56,y+104),(x+76,y+86)],fill=WHITE)
        elif i==1: d.rectangle([x+44,y+52,x+104,y+98],fill=WHITE); d.line([(x+44,y+52),(x+74,y+80),(x+104,y+52)],fill=c,width=6)
        else: d.rounded_rectangle([x+54,y+42,x+94,y+108],8,fill=WHITE); d.rectangle([x+60,y+52,x+88,y+92],fill=c)
        d.text((x+155,y+30),a,font=F(700,42),fill=(20,28,45)); d.text((x+155,y+86),b,font=F(400,34),fill=(80,92,115))
    stempel(layer,t,14.6,'NEP',540)

def s_slot(layer,t,t0):
    d=ImageDraw.Draw(layer); kop(d,t,t0,'Beveilig je data',y=180,size=90); k=16.2; dx=int(14*math.sin((t-k)*60)*max(0,1-(t-k)*4)) if t>k else 0
    zoomin(layer,SLOT_D if t>k else SLOT_O,W/2+dx,590,back((t-t0)/.35)); vuurwerk(d,t,k,cy=560,duur=.7)

def s_lijst(layer,t,t0):
    d=ImageDraw.Draw(layer); L=[('Tweestapsverificatie aan',17.3),('Updates doen',18.6),('Niet zomaar klikken',19.4)]; n=sum(t>=b for _,b in L)
    chip(d,t,t0,'DOE DIT'); d.text((W-90,196),f'{n}/3',font=F(700,60),fill=GRN if n==3 else WHITE,anchor='rm')
    for i,(s,b) in enumerate(L):
        y=280+i*185; on=t>=b; pop=int(8*max(0,1-(t-b)/.2)) if on else 0
        d.rounded_rectangle([90-pop,y-pop,W-90+pop,y+150+pop],30,fill=(228,250,238) if on else (20,38,78),outline=GRN if on else (60,90,150),width=5)
        d.ellipse([125,y+35,205,y+115],fill=GRN if on else (40,60,105))
        if on: d.line([(145,y+76),(160,y+92),(187,y+58)],fill=WHITE,width=11)
        d.text((240,y+75),s,font=F(700,52),fill=(15,50,35) if on else (150,170,210),anchor='lm')

def _bank():
    im=Image.new('RGBA',(1720,900),(0,0,0,0)); d=ImageDraw.Draw(im); Z=(35,95,215); Z2=(20,65,165); H1=(245,200,165); T=(16,28,62)
    d.rounded_rectangle([120,260,1600,700],90,fill=Z2); d.rounded_rectangle([200,300,850,600],50,fill=Z); d.rounded_rectangle([870,300,1520,600],50,fill=Z)
    d.rounded_rectangle([60,400,280,800],80,fill=Z); d.rounded_rectangle([1440,400,1660,800],80,fill=Z); d.rounded_rectangle([180,590,1540,800],50,fill=Z)
    for x in (200,1460): d.rounded_rectangle([x,790,x+60,880],16,fill=(150,110,70))
    d.line([(900,560),(1200,500),(1420,560)],fill=(70,84,120),width=100,joint='curve'); d.ellipse([1370,505,1500,620],fill=WHITE)   # benen + sok
    d.rounded_rectangle([420,440,980,640],95,fill=T); 
    for k in (0,34,68): d.line([(470+k,452),(560+k,628)],fill=WHITE,width=11)
    d.ellipse([280,370,480,570],fill=H1); d.pieslice([265,345,480,560],150,330,fill=(62,40,28)); d.arc([360,480,440,530],20,160,fill=(120,60,50),width=8); d.ellipse([400,440,420,462],fill=(40,30,30))
    d.line([(640,520),(720,390),(640,330)],fill=T,width=62,joint='curve'); d.ellipse([595,285,675,365],fill=H1)
    d.rounded_rectangle([560,190,650,340],16,fill=(15,18,28),outline=WHITE,width=6); d.rectangle([574,210,636,318],fill=BLUE)
    d.rounded_rectangle([1010,430,1130,560],12,fill=RED); 
    for x,y in ((1015,415),(1050,400),(1085,412),(1118,422)): d.ellipse([x-26,y-26,x+26,y+26],fill=(255,244,205))
    return im.resize((860,450),Image.LANCZOS)
BANK=_bank()
def s_bank(layer,t,t0):
    d=ImageDraw.Draw(layer)
    kop(d,t,t0,'Dat is alles.' if t<20.94 else 'Kan gewoon vanaf hier',y=175,size=84,kleur=WHITE)
    p=back((t-t0)/.4); layer.alpha_composite(BANK,(110,int(430+(1-p)*150+4*math.sin(t*5))))
    if t>21.7:
        q=back((t-21.76)/.3); s=Image.new('RGBA',(520,130),(0,0,0,0)); sd=ImageDraw.Draw(s); sd.rounded_rectangle([0,0,519,104],52,fill=YEL); sd.polygon([(110,100),(170,100),(100,129)],fill=YEL)
        sd.text((260,52),'Wel veilig, hè',font=F(700,52),fill=(20,28,45),anchor='mm'); zoomin(layer,s,620,390,q)

def s_volg(layer,t,t0):
    d=ImageDraw.Draw(layer); chip(d,t,t0,'ELKE DAG HET NIEUWS'); p=back((t-t0)/.4); y=int(290+(1-p)*200); klik=24.3; aan=t>=klik
    d.rounded_rectangle([110,y,W-110,y+470],44,fill=WHITE); d.ellipse([160,y+50,320,y+210],fill=DBLUE); s=SLOT_D.resize((98,112),Image.LANCZOS); layer.alpha_composite(s,(191,y+74))
    d.text((350,y+72),'CyberSecurityNieuws',font=F(700,50),fill=(20,28,45)); d.text((350,y+140),HANDLE,font=F(400,33),fill=(100,112,135))
    d.text((160,y+242),'Hacks, datalekken en oplichting',font=F(600,38),fill=(50,60,85))
    g=6 if klik<=t<klik+.12 else 0; d.rounded_rectangle([160+g,y+325+g,W-160-g,y+425-g],50,fill=GRN if aan else DBLUE); d.text((W/2,y+375),'Volgend' if aan else 'Volgen',font=F(700,50),fill=WHITE,anchor='mm')
    q=ease((t-23.4)/.8); cx=900-q*230; cy=y+640-q*245; d.polygon([(cx,cy),(cx,cy+84),(cx+20,cy+64),(cx+36,cy+98),(cx+52,cy+90),(cx+36,cy+58),(cx+62,cy+56)],fill=(20,28,45),outline=WHITE)

def s_vraag(layer,t,t0):
    d=ImageDraw.Draw(layer); chip(d,t,t0,'JOUW BEURT'); kop(d,t,t0,'Ga jij het doen?',y=255,size=96,kleur=YEL)
    for i,(ts,s,x,c) in enumerate(((28.3,'Ja, nu meteen',90,GRN),(28.8,'Morgen…',470,(120,135,170)),(29.4,'Betrapt',90,BLUE))):
        if t<ts: continue
        f=F(700,50); w=int(d.textlength(s,font=f))+90; b=Image.new('RGBA',(w,110),(0,0,0,0)); bd=ImageDraw.Draw(b); bd.rounded_rectangle([0,0,w-1,109],50,fill=c); bd.text((w/2,54),s,font=f,fill=WHITE,anchor='mm')
        zoomin(layer,b,x+w/2+(0 if i!=1 else 60),470+i*145,back((t-ts)/.3))

def s_laters(layer,t,t0):
    d=ImageDraw.Draw(layer)
    if t<32.2: kop(d,t,t0,'Ik zou het wel doen',y=340,size=88); kop(d,t,31.5,'als ik jou was',y=470,size=88,kleur=LBLUE)
    else:
        s=Image.new('RGBA',(1000,340),(0,0,0,0)); ImageDraw.Draw(s).text((500,170),'Laters!',font=F(700,250),fill=YEL,anchor='mm'); zoomin(layer,s.rotate(6,resample=Image.BICUBIC),W/2,480,back((t-32.2)/.25)); vuurwerk(d,t,32.25)

SCENES=[(0,s_hook),(4.0,s_voornemen),(6.8,s_lek),(11.04,s_nep),(15.28,s_slot),(16.94,s_lijst),(20.38,s_bank),(22.98,s_volg),(27.55,s_vraag),(30.9,s_laters)]
EIND=[('label','Goed voornemen 2027'),('kop','Bescherm je data.\nGewoon doen.'),('accent','Tweestapsverificatie aan, updates doen, niet zomaar klikken.'),('vraag','Ga jij het doen? Laat het weten in de reacties.')]
MUZIEK=0.05
SFX=([.5,4.0,6.8,11.04,20.38,22.98,27.55],[1.0,3.25,5.0,12.46,13.1,13.6,17.3,18.6,19.4,21.76,24.3,28.3,28.8,29.4],[14.6,16.2,32.2])
