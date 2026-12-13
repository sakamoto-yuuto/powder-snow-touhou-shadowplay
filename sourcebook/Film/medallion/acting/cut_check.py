"""Decode the delivered film and inspect the motion at the critical contact frames."""
import cv2, sys, os
from datetime import datetime
from pathlib import Path
import numpy as np
cv2.setNumThreads(1)
here=Path(__file__).resolve().parent
shot=here.parent.parent/'out'/sys.argv[1]
def note(msg):
    with (here/'HANDOFF.md').open("a",encoding="utf8") as f:
        print(datetime.now().astimezone().isoformat(timespec="seconds"),msg,file=f)
    print(msg,flush=True)
note(f"回读 {shot}。PID {os.getpid()}，{sys.executable} {' '.join(sys.argv)}。仅本机 CPU，请勿中断。")
v=cv2.VideoCapture(str(shot),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
assert v.isOpened()
fps=v.get(cv2.CAP_PROP_FPS)
assert fps==30
boards={
    'walk':[407.2,409.9,410.45,411.88,412.37,413.4,413.9,414.43,414.8,415.43,416.55,416.97,417.4,418.3,419.14,420.17],
    'gift':[426.2,426.61,426.9,427.14,427.55,427.77,428.6,429.8,430.6,431.35,432.2,433.28,433.77,434.07,434.44,435.],
    'turn':[435.26,435.48,435.71,435.91,436.11,436.37,436.57,436.83,437.13,437.48,437.7,437.91,438.21,439.1,439.85,440.42],
    'throw':[440.87,441.09,441.29,441.47,441.58,441.86,442.23,442.36,442.43,442.47,442.5,442.53,442.57,442.63,442.67,442.73],
}
for k,ts in boards.items():
    start=round(ts[0]*fps)
    v.set(cv2.CAP_PROP_POS_FRAMES,start)
    number=start
    seq=[]
    for t in ts:
        while number<round(t*fps):
            assert v.grab()
            number+=1
        ok,frame=v.read()
        assert ok and int(v.get(cv2.CAP_PROP_POS_FRAMES))==number+1
        img=cv2.resize(frame,(368,207),interpolation=cv2.INTER_AREA)
        for col,width in [(235,2),(48,1)]:
            cv2.putText(img,f'{number/fps:.3f}',(5,15),cv2.FONT_HERSHEY_SIMPLEX,.4,(col,)*3,width,cv2.LINE_AA)
        img[0,:]=165;img[:,0]=165
        seq.append(img)
        number+=1
    out=here/(shot.stem+'-'+k+'.jpg')
    assert cv2.imwrite(str(out),np.vstack([np.hstack(seq[i:i+4]) for i in range(0,16,4)]))
    note(f"实片回读 {out}，16 帧。")
v.release()
note(f"PID {os.getpid()} 回读成功，下一步核实 4 张图。")
