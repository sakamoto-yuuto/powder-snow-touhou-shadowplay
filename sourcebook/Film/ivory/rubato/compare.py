"""Examine the 48 local correction frames in the cut, with set lights and real cameras."""
import sys
from pathlib import Path
import cv2 as cv, numpy as np
cv.setNumThreads(2)
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
import show,core,portal,gpu
packs=[dict(np.load(here/n)) for n in ('Q.npz','Q2.npz')]
g=gpu.GPU(1920,1080,2)
film=show.Film(g)
F=np.flatnonzero(np.any(packs[0]['q']!=packs[1]['q'],axis=(1,2)))
ids={6879,6880,7424,7425,7426,11041}
cells=[]
for f in F:
    pair=[]
    for take in packs:
        portal.seats=lambda:take
        film.frame(int(f))
        pair.append(np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1,:,:3].copy())
    diff=cv.absdiff(*pair).max(axis=2)
    y,x=np.where(diff>4)
    print(int(f),core.cueof(f).name,len(x),int(diff.max()), 'bbox',([x.min(),y.min(),x.max(),y.max()] if len(x) else []),flush=True)
    if int(f) in ids:
        cx,cy=(int(np.median(x)),int(np.median(y))) if len(x) else (int(g.w*.6),int(g.h*.65))
        row=[]
        for name,I in zip(['Q','Q2','delta'],[*pair,cv.cvtColor(diff,cv.COLOR_GRAY2BGR)]):
            A=I[max(0,cy-45):cy+45,max(0,cx-100):cx+100]
            A=cv.resize(A,(400,180),interpolation=cv.INTER_NEAREST)
            cv.rectangle(A,(4,4),(115,22),(16,16,16),-1)
            cv.putText(A,f'{name}  {int(f)}',(9,17),cv.FONT_HERSHEY_SIMPLEX,.46,(245,245,245),1,cv.LINE_AA)
            row.append(A)
        cells.append(np.hstack(row))
cv.imwrite(str(here/'Q2_delta.jpg'),np.vstack(cells))
