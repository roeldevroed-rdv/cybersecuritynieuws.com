"""Voorbeeld: stem van Roel opschonen (keuze eigenaar 30 dec 2026: versie C, 'ontgalmd, vol en helder').

Eerst: deep-filter 0.5.6 (binary uit github.com/Rikorose/DeepFilterNet/releases) op de originele opname
als 48 kHz mono wav: ./deep-filter -D -o uit2 roel.wav. Daarna dit script (kopieer naar scratchpad, pas SEG aan).
Eigen WPE-ontgalming en afftdn klonken slechter: niet gebruiken. Bij twijfel eerst een A/B/C-fragment laten horen.
"""
import numpy as np,subprocess
from scipy.io import wavfile
S='../roel-2027/'
SEG=[(4.20,11.56),(11.68,16.25),(16.60,21.22),(21.52,23.30),(23.60,27.42),(27.55,28.30),(28.55,30.62),(79.88,83.80),(84.26,85.50),(86.02,89.66),(90.05,91.46),(91.74,92.80)]
r,o=wavfile.read('roel.wav'); _,d=wavfile.read('uit2/roel.wav'); o=o/32768; d=d/32768; n=min(len(o),len(d)); o,d=o[:n],d[:n]
a,b=o[5*r:9*r],d[5*r:9*r]; c=np.correlate(b[::4],a[2000:-2000:4],'valid'); k=(int(np.argmax(c))*4-2000); print('vertraging samples',k)
if k>0: d=np.r_[d[k:],np.zeros(k)]
elif k<0: d=np.r_[np.zeros(-k),d[:k]]
EQ={'A':'highpass=f=60','B':'highpass=f=70,equalizer=f=400:t=q:w=0.8:g=-3.5,equalizer=f=3000:t=q:w=0.8:g=3,treble=g=3:f=8000','C':'highpass=f=70,equalizer=f=140:t=q:w=0.9:g=3,equalizer=f=420:t=q:w=0.8:g=-6,equalizer=f=3500:t=q:w=0.8:g=5,treble=g=5:f=8000,deesser=i=0.3,acompressor=threshold=-24dB:ratio=2.5:attack=15:release=150:makeup=2'}
for v,x in (('A',o),('B',d),('C',d)):
    u=[]
    for i,(s,e) in enumerate(SEG):
        y=x[int(s*r):int(e*r)].copy(); f=int(.015*r); y[:f]*=np.linspace(0,1,f); y[-f:]*=np.linspace(1,0,f)
        t=float(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=duration','-of','csv=p=0',S+f's{i:02d}.mov'],capture_output=True,text=True).stdout); m=int(t*1.1*r); u.append(np.pad(y,(0,max(0,m-len(y))))[:m])
    wavfile.write(f'in{v}.wav',r,(np.clip(np.concatenate(u),-1,1)*32767).astype(np.int16))
    # vaste versterking (geen pompende loudnorm)
    g=subprocess.run(['ffmpeg','-hide_banner','-i',f'in{v}.wav','-af',f'rubberband=tempo=1.1:formant=preserved:pitchq=quality,{EQ[v]},loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True).stderr
    L=float(g.split('"input_i" : "')[1].split('"')[0])
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'in{v}.wav','-af',f'rubberband=tempo=1.1:formant=preserved:pitchq=quality,{EQ[v]},volume={-16-L}dB,alimiter=limit=0.84:attack=3:release=60:level=0','-ac','2','-ar','48000',f'stem{v}.wav'],check=True)
from PIL import Image,ImageDraw,ImageFont
F='/home/user/cybersecuritynieuws.com/assets/fonts/IBMPlexSans-700.ttf'
for v,t in (('A','Origineel, onbewerkt'),('B','Ontgalmd, natuurlijk'),('C','Ontgalmd, vol en helder')):
    im=Image.new('RGBA',(1080,860),(0,0,0,0));q=ImageDraw.Draw(im);q.rounded_rectangle([30,30,250,250],40,fill=(0,91,255));q.text((140,140),v,font=ImageFont.truetype(F,190),fill='white',anchor='mm');q.rounded_rectangle([270,150,270+34*len(t)*.72+60,240],30,fill='white');q.text((300,195),t,font=ImageFont.truetype(F,42),fill=(0,60,180),anchor='lm');im.save(f'l{v}.png')
    subprocess.run(['ffmpeg','-v','error','-y','-t','6.7','-i',S+'kort.mp4','-i',f'l{v}.png','-t','6.7','-i',f'stem{v}.wav','-filter_complex','[0:v][1:v]overlay[v]','-map','[v]','-map','2:a','-t','6.7','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',f'c{v}.mp4'],check=True)
open('l.txt','w').write(''.join(f"file 'c{v}.mp4'\n" for v in 'ABC'))
subprocess.run('ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy vergelijk.mp4',shell=True,check=True)
