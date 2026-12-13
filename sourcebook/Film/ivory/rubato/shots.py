"""Optional camera-only handoff. Import instead of editing the main look modules."""
import sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent.parent/'look'))
from theatre import *
SCENES=('first','flykeys','forearm','hit1')
def view(d):
    t,n,u,v,a=d.t,d.n,d.u,d.v,d.a
    if n=='first':
        # Give both hands a clear silhouette before moving with the free wrist.
        release=step(4.15,6.34,t)
        target=V(-24.65+16.95*release,-4.5+3.3*v,76.15+1.58*a)
        c=eyed(target+V(17.-35.5*v,18.-5.*a,24.+16.*a+5.1*v),
                target,42.+8.4*a+5.*v,(.491,.518))
    elif n=='flykeys':
        target=V(15.97+.63*v,-3.6,76.7)
        c=eyed(target+V(39.-51*v,21.+5*u,17.6+19*v),target,70.-7.*a,(.483,.518))
    elif n=='forearm':
        target=V(1.9+4.3*v,2.45-4.1*v,78.46-1.77*v)
        c=eyed(target+V(-48.+29*v,18.+6*v,25.+5*v),target,72.-23.*v,(.52,.48))
    elif n=='hit1':
        target=V(39.-1.55*u,-3.9,76.11)
        c=eyed(target+V(16.+8.*v,18.-5.*v,39.8-8.5*v),target,35.-5.*u,(.5,.485))
    else:raise ValueError(n)
    return target,c
def keys_close(d):
    t,n,u=d.t,d.n,d.u
    target,c=view(d)
    score=piano(t)
    invert=float(n=='forearm')
    background=d.sky(base=1.-invert)
    board=d.raw(lambda g:g.objdraw('piano',c,t,hide=14))
    background=d.ink(background,board,w=.059+.835*invert,e=1.06,d=.21,line=.025)
    body=d.actor(score,c,trim=.65,mic=False)
    background=d.ink(background,body,w=invert,e=1.89,d=.47,line=.09,rim=.48)
    glint=clamp(sound(t,'sparkle')+.15)*.40
    spot=project(c,target)
    return d.fx(background,0.,light=(spot[0]-.28+.5*u,spot[1]-.186,glint,.55))
