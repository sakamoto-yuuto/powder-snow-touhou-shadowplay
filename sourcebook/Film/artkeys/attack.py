"""Refine beat candidates from the original waveform, reject taps below local noise."""
from probe import *
from scipy.ndimage import gaussian_filter1d
d=np.load(here.parent/'music/measurement.npz')
fx=d['flux'];ct=d['contrast'];gr=d['growth']
def normalized(v): return v/np.maximum(np.percentile(v,95,axis=-1,keepdims=True),1e-6)
pulse=gaussian_filter1d(normalized(fx)[2:8].mean(0)+normalized(ct)[1:8].mean(0)*.45+normalized(gr)[2:8].mean(0)*.25,1)
def nearest(s,r=.062):
    pos=round(s*200);w=round(r*200)
    region=np.arange(max(0,pos-w),min(len(pulse),pos+w+1))
    peak=region[np.argmax(pulse[region]*np.exp(-.35*((region-pos)/w)**2))]
    return round(peak/200,3)
def show(a,b):
    for i in find_peaks(pulse,distance=18,height=.15)[0]:
        if a<i/200<b:
            h=round(i/200*hz)
            p=n[:,h:h+11].max(0).mean(0)
            up=p-n[:,h-11:h-2].max(0).mean(0)
            k=o[:,h-5:h+5].max((0,1))
            w=.35*k+.4*p+.25*up
            chosen=[c for c in np.argsort(-w)[:7] if p[c]>.18 and w[c]>.39]
            print(f'{i/200:7.3f} {pulse[i]:4.2f}',*(m+21 for m in chosen))
if __name__=='__main__':show(73.6,132);show(433,444.1)
