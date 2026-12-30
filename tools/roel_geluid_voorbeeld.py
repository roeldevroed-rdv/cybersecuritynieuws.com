import numpy as np,subprocess
from scipy.io import wavfile
from scipy.signal import stft,istft
from nara_wpe.wpe import wpe
SEG=[(4.20,11.56),(11.68,16.25),(16.60,21.22),(21.52,23.30),(23.60,27.42),(27.55,28.30),(28.55,30.62),(79.88,83.80),(84.26,85.50),(86.02,89.66),(90.05,91.46),(91.74,92.80)]
r,x=wavfile.read('raw48.wav'); x=x.astype(np.float64)/32768
uit=[]
def ontgalm(y):
    f,t,Y=stft(y,r,nperseg=1536,noverlap=1152); Z=wpe(Y[:,None,:],taps=12,delay=3,iterations=4,statistics_mode='full')[:,0,:]
    # rest-galm: onderdruk frames die alleen uit nagalm van eerdere frames bestaan
    P=np.abs(Z)**2; R=np.zeros_like(P); a=np.exp(-13.8*(384/r)/0.45)
    for k in range(4,P.shape[1]): R[:,k]=np.maximum(R[:,k-1]*a,P[:,k-4]*a**4*0.35)
    G=np.sqrt(np.clip(1-R/(P+1e-12),0.12,1)); G=(G+np.roll(G,1,1)+np.roll(G,-1,1))/3; G=(G+np.roll(G,1,0)+np.roll(G,-1,0))/3
    return istft(Z*G,r,nperseg=1536,noverlap=1152)[1][:len(y)]
for i,(a,b) in enumerate(SEG):
    p=max(0,a-0.8); y=ontgalm(x[int(p*r):int(b*r)])[int((a-p)*r):]; n=int(.02*r); y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n); 
    v=float(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=duration','-of','csv=p=0',f's{i:02d}.mov'],capture_output=True,text=True).stdout)
    m=int(v*1.1*r); uit.append(np.pad(y,(0,max(0,m-len(y))))[:m])
y=np.concatenate(uit); wavfile.write('droog.wav',r,(np.clip(y,-1,1)*32767).astype(np.int16))
eq=("highpass=f=75,equalizer=f=130:t=q:w=1:g=1.5,equalizer=f=420:t=q:w=0.9:g=-6,equalizer=f=900:t=q:w=1.2:g=1,"
    "equalizer=f=3200:t=q:w=0.9:g=5,treble=g=5:f=8000,deesser=i=0.25,"
    "agate=threshold=0.012:ratio=1.8:range=0.3:attack=5:release=180,acompressor=threshold=-22dB:ratio=2:attack=20:release=200:makeup=2,")
subprocess.run(['ffmpeg','-v','error','-y','-i','droog.wav','-af',f'rubberband=tempo=1.1:formant=preserved:pitchq=quality,{eq}loudnorm=I=-15:TP=-1.5:LRA=11','-ac','2','-ar','48000','voice2.wav'],check=True)
