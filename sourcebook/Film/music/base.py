from pathlib import Path
import subprocess as sp,json, numpy as np, wave
from scipy.signal import correlate
root=Path('inputs')
dst=Path(__file__).parent
studio=root/'studio'
mp3=next(root.glob('*.mp3'))
def decode(sr=44100,ch=1):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-threads','1','-i',str(mp3),'-ac',str(ch),'-ar',str(sr),'-f','f32le','-']),np.float32).reshape(-1,ch).squeeze()
def read(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def dump(obj,name):
    p=dst/name
    t=p.with_suffix('.tmp')
    t.write_text(json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False)+'\n',encoding='utf-8')
    t.replace(p)
if __name__=='__main__':
    n=len(decode())
    with wave.open(str(studio/'ear/full.wav')) as wf:
        sr=wf.getframerate()
        f=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)
    x=decode(sr)
    checks=[]
    for sec in [1,11,28,56,75,96,120,130,153,176,195,218,228,251,274,298,320,342,363,387,408,431,439]:
        i=sec*sr; part=x[i:i+5*sr]; window=f[i:i+9*sr]
        peak=np.argmax(correlate(window,part,mode='valid',method='fft'))
        corr=np.corrcoef(part,window[peak:peak+len(part)])[0,1]
        checks.append(dict(t=sec,offset=int(peak)/sr,corr=round(corr,6)))
    dt=np.median([c['offset'] for c in checks])
    print(n,n/44100,sr,dt,checks)
    dump(dict(samples=n,sr=44100,duration=n/44100,dt=dt,sr_match=sr,windows=checks),'sync.json')
