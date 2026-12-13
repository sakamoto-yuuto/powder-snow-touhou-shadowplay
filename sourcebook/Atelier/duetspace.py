"""Measure two articulated hands in one world space. A guide for detailed geometry review."""
import json,sys
from pathlib import Path
import numpy as np
from directions import START,FRAMES
ROOT=Path(__file__).resolve().parent
def check(tag):
    inp=np.load(ROOT/'score'/(tag+'.npz'))
    pieces=('index','middle','thumb','little','knuckle','forearm','mic','pole')
    def obj(r):return np.stack([inp['actor_'+r+'_'+s]for s in pieces],axis=1)
    y=obj('Y');r=obj('R')
    d=np.linalg.norm(y[:,:,None,:]-r[:,None,:,:],axis=3)
    idx=np.argmin(d.reshape(FRAMES,-1),axis=1);z=np.min(d,axis=(1,2))
    starts=np.flatnonzero(np.r_[True,z[1:]<z[:-1]]&np.r_[z[:-1]<=z[1:],True]&(z<12.2))
    def extract(i):
        a,b=divmod(int(idx[i]),len(pieces))
        return dict(i=int(i),time=round(START+i/60.,3),cm=round(float(z[i]),3),Y=pieces[a],R=pieces[b])
    contacts=[extract(i) for i in starts]
    least=extract(z.argmin())
    dual=extract(4030+z[4030:4345].argmin())
    print('Minimum',least,'Duet',dual,'Frames<5cm',sum(z<5.),'Count',len(contacts))
    print(str(sorted(contacts,key=lambda o:o['cm'])[:5]))
    (ROOT/'evidence'/(tag+'-hands.json')).write_text(json.dumps(dict(overall=least,duet=dual,local=contacts),indent=1),'utf8')
if __name__=='__main__':check(sys.argv[1])
