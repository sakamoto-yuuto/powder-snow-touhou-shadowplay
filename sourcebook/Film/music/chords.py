from meter import *
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks
import wave
from scipy.fft import rfft
with wave.open(str(studio/'ear/full.wav')) as wf:
    ss=np.frombuffer(wf.readframes(wf.getnframes()),dtype='i2').astype('f')/32768
names='C Db D Eb E F Gb G Ab A Bb B'.split()
n=16384
notes=np.arange(28,79)
freq=440*2**((notes-69)/12)
def chord(ts,d=.63):
    ix=(ts*12000).astype(int)
    pre = np.arange(0,int(12000*d))
    win=np.hanning(len(pre))
    xa=np.abs(rfft(ss[ix[:,None]+pre[None,:]]*win,n=n,axis=1,workers=1))[:,:1500]
    return xa[:,np.round(freq/12000*n).astype(int)]
def metric():
    ts=nom-.016
    z=chord(ts+.015)
    previous=chord(ts-.675)
    similarity=[]
    for reg in (slice(None,17),slice(16,None),slice(None)):
        a=z[:,reg]**.75
        b=previous[:,reg]**.75
        d=1-np.sum(a*b,axis=1)/(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)+1e-7)
        similarity.append(d)
    for i in range(0,len(ts),4):
        if not 115<ts[i]<431: continue
        key=' '.join(f"{names[notes[j]%12]}{notes[j]//12-1:1d}".ljust(3) for j in np.argmax(z[i:i+4,:17],axis=1))
        print(f'{ts[i]:7.3f}',key,' '.join(''.join(f'{min(9,round(k*10)):1d}' for k in y[i:i+4]) for y in similarity))
    for a,b in [(73,118),(118,132),(132,172),(172,203),(203,231),(231,253.4),(253.4,275.8),(275.8,301),(301,323),(323,344.5),(344.5,366.7),(366.7,390.4),(390.4,433)]:
        print(a,b,*[np.round([np.mean(s[(ts>=a)&(ts<b)&(np.arange(len(ts))%4==j)]) for j in range(4)],2) for s in similarity])
if __name__=='__main__': metric()
