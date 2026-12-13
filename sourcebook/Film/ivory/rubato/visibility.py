"""Real-shot visibility of residual contacts. Temporary in-memory shader marks; no asset edits."""
from pathlib import Path
import sys,csv
import numpy as np
import cv2 as cv
cv.setNumThreads(2)
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
import show,core,portal,gpu
final='Q2' in sys.argv
prefix='Q2_' if final else ''
take=dict(np.load(here/('Q2.npz' if final else 'Q.npz')));portal.seats=lambda:take
probes=np.load(here/('skin_edit2.npz' if final else 'skin_edit.npz'))['result']
lookup=gpu.source
def local(name):
    s=lookup(name)
    if name=='mesh.vert':
        s=s.replace('out float aspectSide;', 'out float aspectSide;out vec3 probePosition;')
        s=s.replace('gl_Position=mvp*(b*vec4(p,1.));','probePosition=(b*vec4(p,1.)).xyz;gl_Position=mvp*(b*vec4(p,1.));')
        assert 'probePosition=' in s
    if name=='mesh.frag':
        s=s.replace('in float aspectSide;','in float aspectSide;in vec3 probePosition;uniform vec4 markRegion;')
        s=s.replace('frag=vec4(q,code.x/32.,0.,1.);','if(distance(probePosition,markRegion.xyz)<markRegion.w)q=1.-q;frag=vec4(q,code.x/32.,0.,1.);')
        assert 'distance(probePosition' in s
    return s
gpu.source=local
W=int(sys.argv[1]) if len(sys.argv)>1 else 1152
g=gpu.GPU(W,W*9//16,2)
film=show.Film(g)
draw=g.draw
def instrumented(p,cam,*args,**kwargs):
    active=p.who=='S'
    if active:
        screen=core.project(cam@p.world,centre)
        projections.append([round(float(n),3) for n in screen])
    g.person['markRegion'].value=(*centre,(radius if active else -1.))
    return draw(p,cam,*args,**kwargs)
g.draw=instrumented
views=[]
with (here/f'{prefix}sight_{W}.csv').open('w',newline='',encoding='utf-8-sig') as file:
    writer=csv.writer(file)
    writer.writerow(['frame','sec','hand','key','bone','penetration_mm','scene','seated_draws','xy','pixels_r3mm','pixels_r12mm','pixels_r40mm','peak_r3mm','peak_r12mm','peak_r40mm'])
    for f,h in sorted((int(f),int(h)) for h,f in np.argwhere(probes[:,:,0]>.1)):
        rec=probes[h,f];centre=tuple(float(x) for x in rec[3:6])
        count=[];peak=[]
        for radius in (-1.,.30,1.20,4.):
            projections=[]
            film.frame(f)
            I=np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1,:,:3].copy()
            if radius<0:normal=I
            else:
                diff=cv.absdiff(normal,I).max(axis=2)
                peak.append(int(diff.max()))
                count.append(int((diff>4).sum()))
        scene=core.cueof(f).name
        row=[f,round(f/60,3),'LR'[h],int(rec[1]),int(rec[2]),round(10*float(rec[0]),3),scene,len(projections),projections,*count,*peak]
        writer.writerow(row);file.flush();print(row,flush=True)
        V=cv.resize(normal,(384,216),interpolation=cv.INTER_AREA)
        if count[-1]:
            y,x=np.where(diff>4)
            cv.circle(V,(round(384*x.mean()/g.w),round(216*y.mean()/g.h)),12,(42,42,213),1,cv.LINE_AA)
        cv.rectangle(V,(3,4),(281,22),(23,23,23),-1)
        cv.putText(V,f'{f} {scene} 3/12/40mm {count}',(8,17),cv.FONT_HERSHEY_SIMPLEX,.39,(235,235,235),1,cv.LINE_AA)
        views.append(V)
cv.imwrite(str(here/f'{prefix}sight_{W}.jpg'),np.vstack([np.hstack(views[n:n+3]) for n in range(0,len(views),3)]))
