"""Measured articulation for the TV cut, 60 Hz. The wave itself stays untouched."""
from pathlib import Path
import os,json,hashlib,datetime
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d,percentile_filter
here=Path(__file__).resolve().parent
def log(*items):
    line=datetime.datetime.now().astimezone().isoformat(timespec='seconds')+'  '+' '.join(map(str,items))
    print(line,flush=True)
    for dest in (here,here.parent):
        with open(dest/'HANDOFF.md','a',encoding='utf8') as f:print(line,file=f)
def main():
    log('Telecast/envelopes.py pid',os.getpid(),'from music/room/voices.wav')
    f=here.parent/'music/room/voices.wav'
    with f.open('rb') as fd:assert hashlib.file_digest(fd,'sha256').hexdigest().startswith('590d7ef7')
    hz,z=wavfile.read(f);assert hz==48000
    v=z.mean(axis=1)
    size=3200
    b=np.lib.stride_tricks.sliding_window_view(np.pad(v,(1600,1600)),size)[::800]
    bands=[]
    for i in range(0,len(b),512):
        s=b[i:i+512]*np.hanning(size)
        e=np.abs(np.fft.rfft(s,axis=-1))**2/size**2
        bands.append(np.array([np.sqrt(e[:,a:d].sum(axis=1)) for a,d in [(4,22),(22,66),(66,154),(154,361),(361,720)]]))
    lo,mid,hi,bite,air=np.concatenate(bands,axis=1)
    vol=np.sqrt(lo**2+mid**2+hi**2)
    db=-20*np.log10(np.maximum(1e-6,vol))
    # Aperture is led by vowel weight, not by consonants, music, clothes or sibilants.
    busy=np.minimum(1.,bite/(vol+.001))
    opening=np.maximum(.02,np.clip((52-db)/21.,0.,1.)**1.32*(.84+.31*mid/(lo+mid+.003))*(1-.45*busy))
    rounding=np.clip(lo/(lo+mid+.002)*1.3-.32,0,1)
    secs=np.arange(len(lo))/60
    for a,d in [(5,6.24),(7.77,11.2),(11.58,16.82),(17.45,18.39),(18.8,20.3),(20.7,24.25),(24.78,27.94),(29.91,30.5),(31.03,32.5),(32.52,34.),(34.32,36.35),(36.94,38.34),(39.4,40.02),(40.26,41.32),(41.58,43.06),(43.38,45.06),(45.72,48.46),(48.85,51.13),(51.92,52.63),(52.98,53.82),(54.05,55.97),(81.30,83.48),(84.02,84.24)]:
        pos=(secs>a)&(secs<d)
        w=.99 if a>80 else .67
        if a==84.02:w=.36
        piece=opening[pos]
        opening[pos]=np.clip(piece*w/max(.14,np.percentile(piece,94)),0.,1.0)
    m=np.zeros((len(lo),3),np.float32)
    for j,(a,d) in enumerate([(4.97,55.99),(81.22,84.39)]):
        active=(secs>a)&(secs<d)
        k=0 if j==0 else 2
        m[:,k]=gaussian_filter1d(np.where(active,opening,0),1.32)
        if j==0:m[:,1]=gaussian_filter1d(rounding*(m[:,k]>.07),1.85)
    for a,b in [(6.18,7.82),(11.,11.62),(16.84,17.34),(18.46,18.74),(20.23,20.67),(24.2,24.74),(27.84,29.88),(38.37,39.21),(45.09,45.65),(48.39,48.8),(51.13,51.8),(52.55,53.03),(53.87,54.08),(83.47,83.95)]:
        m[:,[0,2]]*=(1.-np.clip((secs-a)*17,0,1)*np.clip((b-secs)*17,0,1))[:,None]
    m[:,2]=np.clip(m[:,2]*1.16,0,1)
    m=np.roll(m,-1,axis=0)
    assert np.all(np.isfinite(m))
    np.save(here/'mouth.npy',m,allow_pickle=False)
    log('Telecast/mouth.npy 60Hz',m.shape,'peaks',m.max(axis=0),'active frames',(m>.14).sum(axis=0),'next TV reaction plates')
if __name__=='__main__':main()
