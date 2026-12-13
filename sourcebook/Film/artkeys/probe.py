from layout import *
from scipy.ndimage import maximum_filter1d,minimum_filter1d
from scipy.signal import find_peaks
from scipy.fft import rfft,rfftfreq
import json,sys
q=np.load(here/'analysis.npz')['q'].astype('f')/255
n,o=q
hz=22050/256
t=np.arange(len(o[0]))/hz
score=json.loads((here.parent/'music/score.json').read_text('utf-8-sig'))
def pname(m):
    return 'C Db D Eb E F Gb G Ab A Bb B'.split()[m%12]+str(m//12-1)
def reprblock(a,b,threshold=.38,channel=0):
    p=o[channel]
    x=n[channel]
    m0=np.searchsorted(t,a);m1=np.searchsorted(t,b)
    heard=(p>=maximum_filter1d(p,7,axis=0)) & (p>=threshold)
    j,k=np.where(heard[m0:m1]); seq=[]
    for f,m in zip(j+m0,k):
        s=t[f]
        if not seq or s-seq[-1][0]>.065: seq.append((s,[]))
        seq[-1][1].append((m+21,p[f,m],x[f:f+10,m].max()))
    for a,items in seq: print(f'{a:6.3f}',*(f'{m}={pname(m)} {round(100*p):02}/{round(100*x):02}' for m,p,x in items))
if __name__=='__main__':reprblock(float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else .38,int(sys.argv[4]) if len(sys.argv)>4 else 0)
