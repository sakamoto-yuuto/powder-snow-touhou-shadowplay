"""Use matching crops around the actual projected grip point on both sides."""
from pathlib import Path
import cv2 as cv
import numpy as np
here=Path(__file__).resolve().parent
cv.setNumThreads(2)
movie=cv.VideoCapture(str(here/'comparison.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
samples=[];tail=[]
for f in range(26455,26559):
    ok,img=movie.read()
    assert ok
    if f in [26465,26480,26490,26498,26508,26520,26525,26540,26547]:
        pair=[]
        for j,title in enumerate(['A','B']):
            x=j*768+384
            a=cv.resize(img[432:,x-256:x+256],(384,180),interpolation=cv.INTER_AREA)
            cv.rectangle(a,(0,0),(108,19),(12,12,12),-1)
            cv.putText(a,title+f' {f/60:.3f}',(6,15),cv.FONT_HERSHEY_SIMPLEX,.47,(255,255,255),1,cv.LINE_AA)
            pair.append(a)
        samples.append(np.hstack(pair))
    if f in [26544,26546,26547,26548,26549,26550,26552,26558]:
        a=cv.resize(img[:432,768:],(420,236),interpolation=cv.INTER_AREA)
        cv.rectangle(a,(0,0),(93,19),(12,12,12),-1)
        cv.putText(a,f'{f/60:.3f}',(6,15),cv.FONT_HERSHEY_SIMPLEX,.47,(255,255,255),1,cv.LINE_AA)
        tail.append(a)
assert not movie.read()[0]
movie.release()
cv.imwrite(str(here/'compare.jpg'),np.vstack(samples),[cv.IMWRITE_JPEG_QUALITY,95])
cv.imwrite(str(here/'cut.jpg'),np.vstack([np.hstack(tail[i:i+2]) for i in range(0,len(tail),2)]),[cv.IMWRITE_JPEG_QUALITY,95])
