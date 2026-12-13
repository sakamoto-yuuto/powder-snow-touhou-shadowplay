from pathlib import Path
from scipy import signal, ndimage, fft
import numpy as np
import subprocess, json
base=Path(__file__).resolve().parent
F=Path(r'inputs/telecast.flv')
E=next(Path('inputs').glob('*Live Ver.*.flv'))
def audio(p=F,sr=12000,st=0,length=448):
    a=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-ss',str(st),'-i',str(p),'-t',str(length),'-ar',str(sr),'-ac','2','-vn','-f','f32le','-'])
    return np.frombuffer(a,'<f4').reshape(-1,2)

def stft(a,n=384,step=36):
    x=np.lib.stride_tricks.sliding_window_view(a,n)[::step]
    return fft.rfft(x*np.hanning(n).astype('f'))

def rank(a,sr=12000,n=384,step=36):
    m=stft(a.mean(axis=1),n,step)
    side=abs(stft((a[:,0]-a[:,1])*.5,n,step))
    mid=abs(m)
    r=np.maximum(mid-side*1.4,0)
    avg=ndimage.uniform_filter1d(mid,83,axis=0)
    pre=ndimage.uniform_filter1d(mid,28,axis=0,origin=12)
    b=np.maximum(r-pre*.8-avg*.4,0)
    f=np.arange(mid.shape[1])*sr/n
    def energy(v,lo,hi):
        return np.linalg.norm(v[:,(f>=lo)&(f<hi)],axis=1)
    frame_t=(np.arange(len(mid))*step+n/2)/sr
    vals={}
    for lo,hi in [(100,400),(400,1200),(1200,4500),(120,5000)]:
        vals[lo]=energy(b,lo,hi)
    for lo,v in vals.items():
        ids=signal.find_peaks(v,distance=.09*sr/step)[0]
        ids=ids[np.argsort(v[ids])[::-1]]
        print('global',lo,' '.join(f'{frame_t[i]:.3f}:{v[i]:.1f}' for i in ids[:21]))
        for t in (320.1,374.5):
            print('at',t,lo,' '.join(f'{frame_t[i]:.3f}:{v[i]:.1f}' for i in ids[abs(frame_t[ids]-t)<.9][:8]))
    return frame_t, vals
if __name__=='__main__':
    rank(audio())
