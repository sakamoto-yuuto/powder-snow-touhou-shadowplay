"""Two-cut reassessment through the current camera and the same fixed profile."""
from pathlib import Path
import sys,os,subprocess
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
import show,core,cast
import tap
import cv2
import numpy as np

name=sys.argv[1]
tap.log(f"短 GPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)}，比较 Q 与 {name}，勿停。")
master=cast.little(414.)[2]
extra='sleeves' in sys.argv
solo='solo' in sys.argv
q1=dict(np.load(here/('Q3.npz' if solo else ('Q2.npz' if extra else 'Q.npz'))))
q2=dict(np.load(here/name))
g=tap.g=show.GPU(448,252,2)
tap.film=show.Film(g)
def pair(f,mode='film'):
    rows=[]
    for q,title in [(q1,'Q3' if solo else ('Q2' if extra else 'Q1')),(q2,'Q4' if solo else ('Q3' if extra else 'Q2'))]:
        master.update(q)
        if mode=='film':
            panels=tap.frame(f,'film')
        elif mode=='two':
            panels=np.vstack([tap.frame(f,'film'),tap.frame(f,'plain')])
        else:
            panels=tap.frame(f,mode)
        rows.append(tap.label(panels,f'{title}  {f/60.0:.3f}'))
    pair=np.hstack(rows);pair[:,447]=185;pair[0,:]=185
    return pair
prefix=Path(name).stem
shots=[('walk',[413.41,413.92,414.42,414.88,415.36,416.3,417.48,418.22]),('hand',[433.26,433.4,433.54,433.67,433.77,433.85,433.98,434.39]),('rear',[407.,410.2,413.,414.96,416.1,418.,419.34,420.33])]
if extra:
    shots=[('idle',[407.,410.3,412.4,416.93,417.42,418.35,419.48,420.36]),('receive',[427.3,433.58,433.89,434.04,434.31,435.33,435.63,439.22]),('plain',[427.29,427.47,433.61,433.94,435.55,439.17,439.93,441.45])]
if solo:
    fallback=tap.stillcam
    def stillcam(t,mode,pin):
        if mode=='front':
            _,_,q,i=cast.little(t)
            return (*q['g_loc'][i,:2],58.),(-90. if t<435 else 90.),-1.,232.
        return fallback(t,mode,pin)
    tap.stillcam=stillcam
    shots=[('walk',[413.47,413.98,414.31,414.9,415.11,415.47,416.29,416.64]),('near',[416.97,417.39,417.82,418.13,418.41,418.88,419.6,420.23]),('reveal',[426.13,426.43,426.66,426.92,427.26,427.42,427.67,427.93]),('away',[435.48,435.72,435.95,436.21,436.43,436.72,437.11,437.41]),('rear',[407.,410.19,414.,416.47,418.91,426.03,426.44,426.82])]
    shots.append(('front',[413.53,414.08,414.44,414.62,415.35,416.33,418.17,419.24]))
for mode,ts in shots:
    panels=[pair(round(t*60),'back' if mode=='rear' else (mode if mode in ('plain','front') else 'film')) for t in ts]
    board=np.vstack([np.hstack(panels[j:j+2]) for j in range(0,8,2)])
    out=here/(prefix+'-'+mode+'.jpg')
    assert cv2.imwrite(str(out),board)
    tap.log(f"对照八帧 {out}。")
if 'video' in sys.argv:
    out=here/(prefix+'-compare.mp4')
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','896x504','-r','30','-i','pipe:','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-threads','2','-crf','17','-movflags','+faststart',str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    tap.log(f"PID {p.pid} {' '.join(cmd)}，勿停。")
    try:
        frames=[*range(24796,25228,2),*range(25976,26110,2)]
        if extra:
            frames=[*range(24992,25228,2),*range(25590,25714,2),*range(25994,26190,2),*range(26313,26442,2)]
        if solo:
            frames=[*range(24796,25228,2),*range(25568,25754,2),*range(26106,26278,2)]
        for f in frames:p.stdin.write(pair(f,'two').tobytes())
    finally:
        p.stdin.close()
        rc=p.wait()
        tap.log(f"PID {p.pid} 返回 {rc}。")
        assert not rc
tap.log(f"PID {os.getpid()} 重看结束，下一步查看 {prefix} 对比。")
