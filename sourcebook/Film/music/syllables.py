from base import *
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d as sm,median_filter
z=np.load(dst/'speech.npz')
t=z['time']; pitch=median_filter(z['tone'],size=9)
v=sm(z['voice'],1.5)
u=sm(z['hf'],1.5)
op=sm(z['colour'][:,0:3].sum(axis=1),1.5)
notes=read(dst/'score.json')['lines']
def show(i,a,b):
    mask=(t>=a-.1)&(t<b+.08)
    x=t[mask]; p=pitch[mask]; amp=v[mask]; f=u[mask]; other=op[mask]
    peaks=find_peaks(amp,prominence=np.max(amp)*.105,distance=11)[0]
    gaps=find_peaks(-amp,prominence=np.max(amp)*.15,distance=14)[0]
    hf=find_peaks(f,prominence=max(.012,np.max(f)*.22),distance=15)[0]
    # pitch labels: one start for each stable new note in the stretch.
    r=np.flatnonzero(np.abs(np.diff(p))>1.0)+1
    print(i,round(a,2),' '.join(f'{x[k]:.2f}/{p[k]:.0f}' for k in peaks))
    print(' gap',' '.join(f'{x[k]:.2f}' for k in gaps),' s',' '.join(f'{x[k]:.2f}' for k in hf))
    print(' pitch',' '.join(f'{x[k]:.2f}/{p[k]:.0f}' for k in r if amp[k]>np.max(amp)*.15))
if __name__=='__main__':
    for r in notes: show(r['id'],r['voice_start'],r['voice_end'])
    for i,(a,b) in enumerate(read(dst/'score.json')['vocalises']):show(i+39,a,b)
