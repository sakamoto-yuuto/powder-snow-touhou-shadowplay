from base import *
from scipy.ndimage import gaussian_filter1d as smooth, maximum_filter1d
from scipy.signal import find_peaks
data=np.load(dst/'measurement.npz')
t=data['time']
rms=data['rms']
peak=data['peak']
g=data['growth']
e=data['level']
c=data['contrast']
f=data['flux']
p=data['piano']
def norm(x,axis=-1,q=99.5): return x/(np.percentile(x,q,axis=axis,keepdims=True)+1e-7)
low=norm(g)[:3].mean(axis=0)
kick=norm(g)[:2].mean(axis=0)
mid=norm(f)[3:7].mean(axis=0)
high=norm(f)[7:].mean(axis=0)
bright=norm(c)[6:].mean(axis=0)
pulse=norm(c).mean(axis=0)
energy=np.maximum(20*np.log10(np.maximum(smooth(rms**2,10)**.5,1e-8)),-100)
def pick(sig,a,b,d=.15,maxn=10):
    q=find_peaks(sig,distance=d*200)[0]; q=q[(t[q]>=a)&(t[q]<b)]
    return sorted(q[np.argsort(-sig[q])[:maxn]])
def top(sig,a,b,d=.15,maxn=10):
    return ' '.join(f'{t[i]:.3f}/{sig[i]:.1f}' for i in pick(sig,a,b,d,maxn))
if __name__=='__main__':
    for level in [-200,-95,-80,-70,-60,-50,-40,-30]:
        ii=np.where(peak>10**(level/20))[0]
        print(level,t[ii[0]],t[ii[-1]])
    for a in range(0,450,10):
        b=a+10; seg=energy[a*200:b*200]
        print(f'{a:3d}  {np.percentile(seg,[15,90]).round(1)} low',top(kick,a,b,.23,4),'high',top(bright,a,b,.21,4),'pulses',top(pulse,a,b,.18,4))
