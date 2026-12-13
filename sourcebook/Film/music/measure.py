"""Analyse the original live track without writing an audio copy."""
from base import *
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, median_filter
from scipy.signal import find_peaks
import sys
live,=root.glob('*interlude*.flv')
sr=48000
hop=240
hz=200
count=90240
def openlive():
    return sp.Popen(['ffmpeg','-v','error','-nostdin','-threads','1','-filter_threads','1','-i',str(live),'-map','0:a:0','-f','f32le','-ac','2','-ar','48000','-'],stdout=sp.PIPE)
def score():
    ff=openlive()
    t=np.arange(count)/hz
    attrs=dict(time=t)
    edges=np.array([25,60,110,180,330,690,1400,2800,4800,9000,15200])
    narrow=3840 # 80 ms full, weighted
    wide=1440 # 30 ms full
    w1=np.hanning(narrow).astype('f')
    w2=np.hanning(wide).astype('f')
    out={k:np.zeros((len(edges)-1,count),dtype='f') for k in ('level','growth','flux','contrast')}
    rms=np.zeros(count,dtype='f')
    peak=np.zeros(count,dtype='f')
    piano=np.zeros((count,130),dtype='f')
    center=np.zeros(count,dtype='f')
    # Each frame i centred at i/200. Six frames of extra left context for novelty.
    r=narrow//2
    pad=6*hop
    y=np.zeros((r+pad,2),dtype='f')
    samples=0
    for pos in range(0,count,800):
        size=min(count-pos,800)
        want=size*hop+r*(pos==0)
        x=np.frombuffer(ff.stdout.read(want*8),dtype='f').reshape(-1,2)
        samples+=len(x)
        if len(x)<want: x=np.pad(x,((0,want-len(x)),(0,0)))
        y=np.concatenate((y,x))
        mono=y.mean(axis=1)
        frames=np.lib.stride_tricks.sliding_window_view(mono,narrow)[::hop][:size+6]
        lo=frames*w1
        hi=frames[:,r-wide//2:r+wide//2]*w2
        s1=np.abs(rfft(lo,axis=1,workers=1))*(2/w1.sum())
        s2=np.abs(rfft(hi,axis=1,workers=1))*(2/w2.sum())
        piano[pos:pos+size]=s1[6:,:130]
        xy=y[r+pad-hop//2:r+pad-hop//2+size*hop].reshape(-1,hop,2)
        peak[pos:pos+size]=np.abs(xy).max(axis=(1,2))
        rms[pos:pos+size]=np.mean(xy**2,axis=(1,2))**.5
        center[pos:pos+size]=np.mean(xy.mean(axis=-1)**2,axis=1)**.5
        for i,(a,b) in enumerate(zip(edges,edges[1:])):
            spec=s1 if a<690 else s2
            n=narrow if a<690 else wide
            band=spec[:,int(np.ceil(a*n/sr)):int(np.ceil(b*n/sr))]
            env=(band**2).sum(axis=1)**.5
            out['level'][i,pos:pos+size]=env[6:]
            pre=maximum_filter1d(band[:-6],3 if a>=180 else 1,axis=1)
            out['growth'][i,pos:pos+size]=np.maximum(env[6:]-env[:-6],0)
            out['flux'][i,pos:pos+size]=np.maximum(band[6:]-band[:-6],0).sum(axis=1)
            out['contrast'][i,pos:pos+size]=np.maximum(np.log1p(band[6:]*10000)-np.log1p(pre*10000),0).mean(axis=1)
        y=y[-narrow-pad:]
        if pos%20000==0: print('seconds processed',pos/hz,flush=True)
    samples+=len(ff.stdout.read())//8
    assert ff.wait()==0
    print('samples',samples,'duration',samples/sr,flush=True)
    np.savez_compressed(dst/'measurement.npz',time=t,level=out['level'],growth=out['growth'],flux=out['flux'],contrast=out['contrast'],rms=rms,peak=peak,piano=piano,center=center,samples=samples,sr=sr,edges=edges)
    for a,b in [(0,1),(1,2.34),(2.34,2.6),(2.6,3),(443,444),(444,445),(445,446),(446,447),(447,448),(448,449),(449,450),(450,451.2)]:
        sl=slice(int(a*hz),int(b*hz)); print(a,b,'rms/peak',20*np.log10([np.maximum((rms[sl]**2).mean()**.5,1e-8),np.maximum(peak[sl].max(),1e-8)]))
if __name__=='__main__': score()
