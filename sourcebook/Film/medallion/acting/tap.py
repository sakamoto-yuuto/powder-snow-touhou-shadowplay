"""Frozen film cameras and fixed side-by-side visual audit, at the same frame."""
from pathlib import Path
import sys,os,subprocess
from datetime import datetime
here=Path(__file__).resolve().parent
base=here.parent.parent
def log(msg):
    with open(here/'HANDOFF.md','a',encoding='utf8') as f:
        print(datetime.now().astimezone().isoformat(timespec='seconds'),msg,file=f)
    print(msg,flush=True)
sys.path.insert(0,str(base/'qa'/'motion-base'))
import show as sh
import core,cast,gpu
import numpy as np
import cv2
cv2.setNumThreads(1)
def index(t):
    return int(np.rint(t*60))
times={
'wait':[406.9,408.13,409.4,409.98,410.48,410.91,411.3,411.63,411.95,412.25,412.57,412.87,413.12,413.43,413.75,414.01],
'walk':[413.32,413.48,413.62,413.92,414.12,414.32,414.51,414.72,415.19,415.42,415.64,415.85,416.11,416.31,416.54,416.71],
'meet':[416.84,417.16,417.42,417.62,417.89,418.12,418.4,418.65,418.95,419.1,419.36,419.68,419.87,420.1,420.32,420.51],
'show':[426.12,426.37,426.55,426.78,426.95,427.17,427.41,427.6,427.9,428.28,428.6,429.37,429.75,430.21,430.8,431.25],
'gift':[431.53,432.14,432.81,433.21,433.4,433.55,433.76,433.94,434.16,434.32,434.45,434.57,434.69,434.85,435.,435.2],
'turn':[435.31,435.5,435.68,435.91,436.08,436.25,436.41,436.58,436.75,436.91,437.1,437.22,437.37,437.5,437.65,437.84],
'read':[438.02,438.29,438.51,438.89,439.2,439.59,439.81,440.16,440.49,440.68,440.83,441,441.15,441.27,441.38,441.49],
'throw':[441.53,441.79,442.,442.12,442.24,442.33,442.4,442.45,442.47,442.49,442.5,442.52,442.54,442.56,442.6,442.68]}
def stillcam(t,mode,pin):
    if mode=='plain':
        if t<413.25:return (96,0,59),0,0,378
        if t<416.8:return (151,0,59),0,0,249
        if t<435.3:return (16,0,59),0,0,243
        if t<438:return (63,0,59),0,0,313
        return (-31,0,66),0,0,281
    if mode=='palm':return pin,-29,-5,77
    if mode=='back':return pin,155,-16,102
    if mode=='shoes':
        if t<416.8:return (151,0,25),-4,-8,207
        return (37,0,24),-6,-15,177
    if mode=='front':return (26,0,59),-90,-7,240
    if mode=='top':return (35,0,55),-6,-75,207

def frame(f,mode='film'):
    if mode=='film':
        film.frame(f,False,False)
    else:
        u=sh.Unit(g,sh.cueof(f),f); t=f/60.
        b,y,m,i=cast.little(t)
        pin=m['medal'][i,:3,3]
        c0,az,el,w=stillcam(t,mode,pin)
        cam=sh.camera(c0,az,el,w,(.5,.50),1180.)
        def draw(dev):
            if mode!='front':dev.draw(b,cam,.69)
            if t<438:dev.draw(y,cam,.72)
            cast.token(dev,t,m,i,cam,not(429.7<t<433.17))
        img=u.ink(u.sky(),u.raw(draw),e=1.45,d=.78,line=.21,tint=.7,rim=.30)
        sh.settled(g,img,None)
    pixels=np.frombuffer(g.fetch(),dtype=np.uint8).reshape(g.h,g.w,4)
    return cv2.cvtColor(pixels[::-1],cv2.COLOR_RGBA2BGR)
def label(img,txt):
    cv2.putText(img,txt,(6,16),cv2.FONT_HERSHEY_SIMPLEX,.44,(255,)*3,3,cv2.LINE_AA)
    cv2.putText(img,txt,(6,16),cv2.FONT_HERSHEY_SIMPLEX,.44,(64,)*3,1,cv2.LINE_AA)
    return img
def board(suffix,seq,mode,fn):
    rows=[]
    for i,t in enumerate(seq):
        f=index(t)
        v=label(frame(f,mode),f'{f/60:.3f}')
        v[0,:]=180;v[:,0]=180
        if i%4==0:rows.append([])
        rows[-1].append(v)
    image=np.vstack([np.hstack(row) for row in rows])
    cv2.imwrite(str(fn),image,[cv2.IMWRITE_JPEG_QUALITY,90])
    log(f'样片 {fn} 16 帧 {mode} 完成')
def video(package,src):
    name=here/(src+'-compare.mp4')
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{g.w*2}x{g.h*2}','-r','20','-i','pipe:','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-threads','2','-crf','17','-movflags','+faststart',str(name)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    log(f'ffmpeg PID {proc.pid} 写 {name}，勿停。命令 {" ".join(cmd)}')
    original=core.load('medallion/Q.npz')
    try:
        for j,f in enumerate([*range(index(406.8),index(420.48),3),*range(index(426.15),index(442.7),3)]):
            panels=[]
            for source,c in [(original,'Q0'),(package,'Q1')]:
                master.update(source)
                panels.append(np.vstack([label(frame(f,'film'),f'{c}  {f/60:.3f}'),label(frame(f,'plain'),c+'   profile')]))
            proc.stdin.write(np.hstack(panels).tobytes())
            if j%150==0:log(f'{name.name} 已写 {j+1} 帧，当前 {f/60:.2f} 秒')
    finally:
        proc.stdin.close();rc=proc.wait()
        log(f'ffmpeg PID {proc.pid} 退出 {rc}。')
    assert not rc
if __name__=='__main__':
    pkg=Path(sys.argv[1]);src=pkg.stem
    log(f'本机短 GPU PID {os.getpid()} {sys.executable} {" ".join(sys.argv)}，预演 {pkg.name}。')
    master=core.data('medallion/Q')
    package=dict(np.load(here/pkg));master.update(package)
    if '--new' in sys.argv:
        for r in 'BG':
            gpu.actors[r]='summer/couture/'+r
        src+='-fit'
    w=448 if 'movie' in sys.argv else 384
    g=sh.GPU(w,w*9//16,2)
    film=sh.Film(g)
    for item in sys.argv[2:]:
        if item=="--new":continue
        if item=='movie':
            video(package,src);continue
        mode,group=item.split(':')
        for k in (times if group=='all' else group.split(',')):
            board(src,times[k],mode,here/f'{src}-{mode}-{k}.jpg')
    log(f'GPU PID {os.getpid()} 即将退出。下一步检查目录下 {src}-*.jpg 或 mp4。')
