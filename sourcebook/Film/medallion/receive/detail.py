"""Point-of-view insert. The boy catches the lower rim before the girl lets go."""
from theatre import *
def deliver(d,seat):
    n,t,u,v,a=d.n,d.t,d.u,d.v,d.a
    b,y,m,i=seat(t)
    pin=arr(m['medal'][i,:3,3])
    if t<433.53:
        cam=camera((-3.,0.,66.+2.*step(433.17,433.54,t)),-38.+3.*step(433.17,433.54,t),-9.,97.-3.*step(433.17,433.54,t),(.5,.485),252.,-.6)
    elif t<434.66:
        rise=step(433.17,433.94,t);hold=step(433.74,434.66,t)
        target=pin+V(0.,0.,-1.8+hold*.94)
        b.cull=y.cull=0xffff-4-32
        cam=camera(target,-90.+4.*hold,-30.-19.*rise-3.*hold,40.2-4.2*rise+5.2*hold,(.496,.489),91.,0.,near=71.+3.*rise)
    else:
        wide=step(434.66,435.3,t)
        cam=camera((-5.,0.,73.+5.*wide),-20.+6.*wide,-8.+4*wide,109.+36.*wide,(.5,.485),252.,0.)
    def draw(g):
        g.draw(b,cam,.64)
        g.draw(y,cam,.68)
        token(g,t,m,i,cam,True)
    bg=d.ink(d.sky(),d.raw(draw),0.,e=1.79,d=.27,tint=.66,rim=.34)
    return d.fx(bg,light=(.429,.666,.27*a,.45))
