from fixtures import *
from cast import *
import subprocess
def grid(g,path,lst,fn,cols=4,label=True,width=448):
    full=path if isinstance(path,Path) else ROOT/'qa'/path
    full.parent.mkdir(parents=True,exist_ok=True)
    h=g.h
    filt='vflip,scale=%d:-2:flags=lanczos'%width
    if label:filt+=r",drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':fontsize=13:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=2:text='%{n}':x=6:y=6"
    filt+=',tile=%dx%d:padding=2:color=0x888888'%(cols,math.ceil(len(lst)/cols))
    c=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{g.w}x{g.h}','-i','-','-vf',filt,'-frames:v','1','-q:v','2','-pix_fmt','yuvj444p','-threads','2','-update','1',str(full)],stdin=subprocess.PIPE)
    try:
        for i,arg in enumerate(lst):
            fn(arg)
            c.stdin.write(g.fetch())
    finally:
        c.stdin.close()
        assert c.wait()==0
    print(full,flush=True)
def actorsheet(g):
    def perform(x):
        w,t,v=x
        p=sing(t,w) if w!='S' else piano(t)
        p.world=eye()
        if v==0:cam=camera([0,0,122],21,1,177,(.48,.48),327)
        elif v in (1,2):cam=camera(center(p),azface(p)+(88 if v==1 else -88),0,78,(.63 if v==1 else .37,.34),220)
        elif v==3:cam=camera([0,-64,78],134,6,441,(.5,.47),771)
        elif v==4:cam=camera([0,0,80],-32,8,342,(.5,.48),827)
        g.begin()
        if w=='S':pianist(g,p,t,cam)
        else:stageperson(g,p,t,cam)
        tex=g.end('person')
        g.plate('probe',dict(ink=tex))
    grid(g,'act.jpg',[(w,t,v) for w,t in [('R',193.5),('R',197.1),('R',200.12),('Y',254.3),('Y',301.95),('R',307),('R',330.),('Y',373.96)] for v in (0,1,2,4)],perform,4,width=376)
    grid(g,'key.jpg',[('S',t,v) for t in [23.,136.,188.42,249.18,250.46] for v in (1,2,3)],perform,3,width=421)
if __name__=='__main__':
    g=GPU(800,450,4)
    actorsheet(g)
