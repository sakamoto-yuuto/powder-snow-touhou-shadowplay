"""Read the complete proof movie back from disk and inspect both sides."""
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
here=Path(__file__).resolve().parent
cap=cv.VideoCapture(str(here/'hands.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
fps=cap.get(cv.CAP_PROP_FPS)
print('fps',fps)
prev=None;count=0;values=[];cells=[]
while True:
    ok,img=cap.read()
    if not ok:break
    assert img.shape==(324,1152,3)
    thumb=cv.resize(img,(576,162),interpolation=cv.INTER_AREA)
    lum=cv.cvtColor(thumb,cv.COLOR_BGR2GRAY)
    if count in (0,10,40,268,343,400,542,584,673,690):cells.append(thumb)
    sides=np.hsplit(lum,2)
    step=np.array([cv.absdiff(a,b).mean() for a,b in zip(sides,prev)]) if prev is not None else [0,0]
    values.append([x.mean() for x in sides]+[x.std() for x in sides]+list(step))
    prev=sides
    count+=1
cap.release()
x=np.array(values)
print('decoded',count,'luma minima',x[:,:2].min(0),'sd minima',x[:,2:4].min(0))
print('p50,99,100 absd excluding cuts',np.percentile(np.delete(x[:,4:],[0,219,486,649],axis=0),[50,99,100],axis=0))
assert fps==60 and count==691 and (x[:,:4]>5).all()
cv.imwrite(str(here/'proof.jpg'),np.vstack([np.hstack(cells[k:k+2]) for k in range(0,len(cells),2)]))
