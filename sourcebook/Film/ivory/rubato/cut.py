from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
here=Path(__file__).resolve().parent
cap=cv.VideoCapture(str(here.parent.parent/'out/Cut01.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
frames=[[164,166,170,174,192,220,248,256,266,272,302,332,360,378,380,382],[1476,1600,1756,1768,1790,1810,1850,1890,1930,1956,1980,2006,5880,5920,5972,6002],[6948,6964,6980,7020,7052,7086,7110,7350,7540,7594,7614,7620,7630,7640,7650,7652]]
for a,row in enumerate(frames):
    grid=[]
    for n in row:
        if n//2<cap.get(1) or n//2>cap.get(1)+55:cap.set(1,n//2)
        while n//2>cap.get(1):assert cap.grab()
        ok,I=cap.read()
        assert ok
        M=cv.resize(I,(416,234),interpolation=cv.INTER_AREA)
        cv.rectangle(M,(4,4),(90,24),(20,20,20),-1)
        cv.putText(M,f'{n/60:7.3f}',(9,19),cv.FONT_HERSHEY_SIMPLEX,.53,(244,244,244),1,cv.LINE_AA)
        grid.append(M)
    cv.imwrite(str(here/f'cut01_{a}.jpg'),np.vstack([np.hstack(grid[j:j+4]) for j in range(0,16,4)]))
cap.release()
