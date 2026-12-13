"""Use the actual movie look shaders to check pose, masks, lips, nib and ink."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from datetime import datetime
import subprocess as sp
import numpy as np,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'look'))
from core import framecam,Pose
from gpu import GPU,Mesh
from cameras import camera_args,notes

def trace(msg):
    with open(here/'HANDOFF.md','a',encoding='utf8') as log: log.write(datetime.now().astimezone().isoformat()+' '+msg+'\n')
def proof(movie=False):
    notes()
    q=dict(np.load(here/'Q.npz'))
    paper=dict(np.load(here/'paper.npz'))
    pen=dict(np.load(here/'pen.npz'))
    w,h=(768,432) if movie else (432,243)
    gpu=GPU(w,h,samples=4)
    gpu.model['paper']=Mesh(gpu,'paper',paper)
    gpu.model['pen']=Mesh(gpu,'pen',pen)
    shots=json.loads((here/'cameras.json').read_text(encoding='utf8'))
    if movie:
        frames=list(range(round(37.2*60),round(90.62*60),5))
        cmd=['-vf','vflip','-vcodec','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(here/'ward.mp4')]
    else:
        frames=[a['f'] for a in shots]
        cmd=['-vf','vflip,tile=4x8:padding=3:color=gray','-frames:v','1',str(here/'shots.png')]
    args=['ffmpeg','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-r','12','-i','-','-y',*cmd]
    pipe=sp.Popen(args,stdin=sp.PIPE)
    trace(f'ffmpeg PID {pipe.pid} {sp.list2cmdline(args)} 流接 ModernGL 原帧，等待完成勿停。')
    for f in frames:
        t=f/60
        p=Pose('W',q['q'][f],q['loc'][f])
        p.jaw=float(q['jaw'][f])
        m=framecam(*camera_args(q,f,p.world))
        gpu.begin()
        gpu.raster.clear(1.,1.,1.,1.,depth=1.)
        gpu.draw(p,m)
        if q['show_paper'][f]:
            gpu.objdraw('paper',m,t,q['paper'][f],count=int(paper['base_count']))
            a,b=map(int,(q['ink_first'][f],q['ink_end'][f]))
            if b>a:gpu.objdraw('paper',m,t,q['paper'][f],first=a,count=b-a)
        if q['show_pen'][f]:gpu.objdraw('pen',m,t,q['pen'][f])
        gpu.end('result')
        pipe.stdin.write(gpu.target('result')[1].read(components=1,alignment=1))
    pipe.stdin.close();rc=pipe.wait()
    trace(f'ffmpeg PID {pipe.pid} 退出 {rc}，{len(frames)} 帧，下一步审片。')
    assert rc==0
    print(len(frames),'frames',flush=True)
if __name__=='__main__':proof('movie' in sys.argv)
