"""Voorbereiding voor tools/sophie_split.py: pauzes inkorten, 1,1x sneller, woordtijden meten.

Gebruik: python3 tools/sophie_split_voorbereiden.py <map>   (map bevat heygen.mp4)
Maakt kort.mp4, voice.wav en words.json. Controleer daarna words.json tegen het script
(Whisper hoort soms 'op lichters' of 'wel eens') en schrijf spec.py
(voorbeeld: tools/sophie_split_spec_voorbeeld.py). Nodig: pip install faster-whisper."""
import json, re, subprocess, sys, wave
from pathlib import Path

D = Path(sys.argv[1]); SRC = D / 'heygen.mp4'
TEMPO, PAUZE = 1.1, 0.12  # snelheid; stilte die aan elke kant van een knip blijft staan

log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(SRC), '-af', 'silencedetect=n=-35dB:d=0.3', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
h, m, s = re.search(r'Duration: (\d+):(\d+):([\d.]+)', log).groups()
dur = int(h) * 3600 + int(m) * 60 + float(s)
st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
en += [dur] * (len(st) - len(en))
segs, pos = [], 0.0
for a, b in zip(st, en):
    if a + PAUZE > pos + 0.1: segs.append((pos, min(a + PAUZE, dur)))
    pos = max(0.0, b - PAUZE)
if dur - pos > 0.3: segs.append((pos, dur))

f = ''
for i, (a, b) in enumerate(segs):
    f += (f'[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,'
          f'afade=t=in:d=0.03,afade=t=out:st={b - a - 0.04:.3f}:d=0.04[a{i}];')
f += ''.join(f'[v{i}][a{i}]' for i in range(len(segs)))
f += f'concat=n={len(segs)}:v=1:a=1[v][a];[v]setpts=PTS/{TEMPO}[vv];[a]atempo={TEMPO}[aa]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(SRC), '-filter_complex', f, '-map', '[vv]', '-map', '[aa]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', str(D / 'kort.mp4')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(D / 'kort.mp4'), '-vn', '-ac', '2', '-ar', '48000', str(D / 'voice.wav')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(D / 'kort.mp4'), '-vn', '-ac', '1', '-ar', '16000', str(D / 'k.wav')], check=True)

import numpy as np
from faster_whisper import WhisperModel
w = wave.open(str(D / 'k.wav'))
audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype('float32') / 32768
res, _ = WhisperModel('small', compute_type='int8').transcribe(audio, language='nl', word_timestamps=True)
ws = [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for s in res for x in s.words]
json.dump(ws, open(D / 'words.json', 'w'), ensure_ascii=False)
print(f'{len(segs)} stukken, {len(audio) / 16000:.1f} s'); print(' '.join(f'{x[0]}[{x[1]}]' for x in ws))
