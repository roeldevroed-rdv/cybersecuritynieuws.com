import subprocess,json,wave,numpy as np,cv2
SEG=[(4.20,11.56),(11.68,16.25),(16.60,21.22),(21.52,23.30),(23.60,27.42),(27.55,28.30),(28.55,30.62),(79.88,83.80),(84.26,85.50),(86.02,89.66),(90.05,91.46),(91.74,92.80)]
TEMPO=1.1; CW,CH=816,650; OW,OH=1080,860
# gezicht per fragment (mediaan) zodat Roel steeds op dezelfde plek staat
cc=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
cap=cv2.VideoCapture('ruw.mp4'); f=''; pos=[]
for a,b in SEG:
    P=[]
    for t in np.linspace(a+.1,b-.1,6):
        cap.set(cv2.CAP_PROP_POS_MSEC,t*1000); ok,im=cap.read()
        if not ok: continue
        r=cc.detectMultiScale(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),1.1,6,minSize=(90,90))
        if len(r): x,y,w,h=max(r,key=lambda q:q[2]); P.append((x+w/2,y+h/2,w))
    pos.append(np.median(P,axis=0) if P else None)
print([None if p is None else [int(v) for v in p] for p in pos], im.shape)
good=[p for p in pos if p is not None]; med=np.median(good,axis=0)
lst=open('lijst.txt','w')
for i,(a,b) in enumerate(SEG):
    p=pos[i]; x=int(max(0,min(1280-CW,p[0]-CW/2))); y=int(max(0,min(720-CH,p[1]-CH*0.40))); d=b-a
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(a),'-t',str(d),'-i','ruw.mp4','-threads','2',
      '-vf',f'crop={CW}:{CH}:{x}:{y},scale={OW}:{OH}:flags=lanczos,setsar=1,setpts=PTS/{TEMPO},fps=30,eq=contrast=1.06:brightness=0.03:saturation=1.12,unsharp=5:5:0.5',
      '-af',f'afade=t=in:d=0.03,afade=t=out:st={d-0.05:.3f}:d=0.05,atempo={TEMPO}','-c:v','libx264','-preset','veryfast','-crf','17','-c:a','pcm_s16le','-ar','48000',f's{i:02d}.mov'],check=True)
    lst.write(f"file 's{i:02d}.mov'\n")
lst.close(); cap.release()
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','lijst.txt','-c:v','libx264','-preset','veryfast','-crf','17','-threads','2',
  '-af','highpass=f=80,afftdn=nf=-32,acompressor=threshold=-20dB:ratio=3:attack=8:release=120,loudnorm=I=-15:TP=-1.5','-c:a','aac','-ar','48000','kort.mp4'],check=True)
subprocess.run('ffmpeg -v error -y -i kort.mp4 -vn -ac 2 -ar 48000 voice.wav; ffmpeg -v error -y -i kort.mp4 -vn -ac 1 -ar 16000 k2.wav; ffmpeg -v error -y -i kort.mp4 -vf "fps=8/32,scale=240:-1,tile=8x1" -frames:v 1 sheet2.jpg',shell=True,check=True)
from faster_whisper import WhisperModel
w=wave.open('k2.wav');a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype('float32')/32768
r,_=WhisperModel('small',compute_type='int8').transcribe(a,language='nl',word_timestamps=True,initial_prompt='Oplichters. Zet tweestapsverificatie aan, doe je updates. Kan gewoon met je luie reet op de bank. Volg CyberSecurityNieuws. Laters.')
ws=[[x.word.strip(),round(float(x.start),2),round(float(x.end),2)] for s in r for x in s.words]
json.dump(ws,open('words.json','w'),ensure_ascii=False);print(len(a)/16000,' '.join(f'{x[0]}[{x[1]}]' for x in ws))
