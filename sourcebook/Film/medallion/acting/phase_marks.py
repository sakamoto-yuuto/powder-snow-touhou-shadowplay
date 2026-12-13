"""Annotate the production camera with the actual left/right FK positions."""
from pathlib import Path
import sys,os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
import show,core,cast
import tap, cv2,numpy as np

tap.log(f"短 GPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)} 实际镜位标注，勿停。")
master=cast.little(414.)[2]
d=[dict(np.load(here/f'Q{i}.npz')) for i in (3,4)]
g=tap.g=show.GPU(640,360,2)
tap.film=show.Film(g)
views=[]
def record(p,cam):
    if p.who=='G':views.append((p,cam.copy()))
tap.film.record=record
def frame(f,index):
    master.update(d[index])
    views.clear()
    pixels=tap.frame(f,'film')
    p,cam=views[-1]
    def project(j):return tuple(np.rint(core.project(cam,p.pt(j))*[640,360]).astype(int))
    cx=project(1)[0]
    crop=int(np.clip(cx-130,0,380))
    for side,chain,color in [('R',[(14,15,16),(17,18,19)],(45,128,255)),('L',[(7,8,9),(10,11,12)],(255,199,78))]:
        for triple in chain:
            nodes=[project(j) for j in triple]
            for a,b in zip(nodes[:-1],nodes[1:]):
                cv2.line(pixels,a,b,color,1,cv2.LINE_AA)
            for j,(x,y) in enumerate(nodes):
                cv2.circle(pixels,(x,y),4 if j<2 else 6,(36,35,34),-1,cv2.LINE_AA)
                cv2.circle(pixels,(x,y),2 if j<2 else 4,color,-1,cv2.LINE_AA)
    tile=pixels[:,crop:crop+260].copy()
    tile[:23,:]=(42,35,32)
    for x,s,c in [(6,f'Q{index+3}   {f/60:.3f}',(235,)*3),(153,'L',(255,199,78)),(192,'R',(45,128,255))]:
        cv2.putText(tile,s,(x,16),cv2.FONT_HERSHEY_SIMPLEX,.51,c,1,cv2.LINE_AA)
    tile[:,-1]=172
    return tile
def sheet(name,times):
    frames=[np.hstack([frame(round(t*60),i) for i in (0,1)]) for t in times]
    board=np.vstack([np.hstack(frames[j:j+3]) for j in range(0,len(times),3)])
    path=here/f'Q4-{name}.jpg'
    assert cv2.imwrite(str(path),board,[cv2.IMWRITE_JPEG_QUALITY,94])
    tap.log(f"{path} 实景摆臂检查完成。")
sheet('opposition',[435.54,435.72,435.89,436.09,436.32,436.45,436.65,436.78,436.94,437.10,437.30,437.43])
sheet('carrying',[413.58,413.86,414.07,414.36,414.64,415.14,415.65,416.28,416.85,417.33,418.1,418.80])
tap.log(f"PID {os.getpid()} 结束，下一步审图。")
