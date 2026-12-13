"""Wrist and hand diagnostic in real posed coordinates. Units cm and degrees."""
import numpy as np,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parent.parent
sys.path.insert(0,str(R/('qa/motion-base' if '--base' in sys.argv else 'look')))
from show import *
from check import grid
from scipy.spatial.transform import Rotation
def anatomy(p,arm):
    a,b,k,start=(7,8,9,27) if arm==1 else (14,15,16,43)
    def norm(x):return np.linalg.norm(x)
    def tip(i):return p.pt(i,p.r.tail[i])
    def angle(x,y):return round(math.degrees(math.acos(clamp(unit(x)@unit(y),-1.,1.))),3)
    S,E,W=p.pt(a),p.pt(b),p.pt(k)
    I=p.pt(start+3);M=p.pt(start+6);P=p.pt(start+12)
    palm=-arm*unit(np.cross(I-W,P-W))
    finger=unit(.5*(M+p.pt(start+9))-W)
    f=unit(W-E)
    width=unit(np.cross(finger,palm))
    bend=angle(finger,f)
    elbows=angle(W-E,E-S)
    deviation=np.degrees(np.arcsin(np.clip(f@width,-1.,1.)))
    flex=np.degrees(np.arcsin(np.clip(f@palm,-1.,1.)))
    roll=Rotation.from_matrix(p.B[k,:3,:3]).magnitude()*180/pi
    what=angle(p.pt(start+5)-I,p.pt(start+14)-P)
    ts=np.array([tip(i) for i in range(start+2,start+15,3)])
    gaps=np.linalg.norm(np.diff(ts,axis=0),axis=1)
    return np.array([bend,flex,deviation,roll,elbows,what,*gaps])
def batch(who,times):
    return np.array([[t,*anatomy(p,1),*anatomy(p,-1)] for t in times for p in [sing(t,who)]])
def scan():
    for w,st in [('R',187.3),('Y',251.05)]:
        d=batch(w,np.arange(st,394.5,.09))
        np.save(HERE/(w+('-old' if '--base' in sys.argv else '-new')),d)
        print(w,flush=True)
        for start,label in [(1,'free'),(11,'grip')]:
            x=d[:,start:start+10]
            print(label,'bend flexion sideDeviation fullRotation elbow fingerfan tipGapsCm')
            print(np.round(np.percentile(x,[5,50,95,100],0),1))
            print('maxima seconds',d[x.argmax(0),0].round(2))
def samples(tag,poses,camera_index,base=False,cols=6,width=299):
    g=GPU(768,432,4)
    def frame(args):
        t,w,s=args
        p=sing(t,w); p.world=eye()
        c=camera((0,-7,117),s,-1.,172.,(.49,.51),363.)
        if camera_index>0:
            i=9 if camera_index==1 else 16
            c=camera(.42*p.pt(i)+.58*p.pt(i+24 if i==9 else 49),s,-11.,38.,(.5,.51),102.)
        d=Unit(g,cueof(fnum(t)),fnum(t));z=d.ink(d.sky(),d.actor(p,c,.63),e=1.44,d=.48)
        settled(g,z,None)
    grid(g,HERE/(tag+'.jpg'),poses,frame,cols,width=width)
if __name__=='__main__':
    if '--sketch' in sys.argv:
        samples('before' if '--base' in sys.argv else 'after',[(t,w,3) for w,L in [('R',[193.,195.3,197.16,198.83,199.96,204.4,206.,212.9,225.9,228.24,253.8,257.4,262.2,273.84,275.53,277.01,290.,298.11]),('Y',[292.66,295.,299.66,301.8,302.9,307.36,322.8,324.14,325.73,335.12,351.38,354.79,367.92,370.53,374.22,376.95,379.1,383.45])] for t in L],0)
    else:scan()
