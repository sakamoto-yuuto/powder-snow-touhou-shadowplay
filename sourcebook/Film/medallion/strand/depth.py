"""Optional shot draw pass. Ribbon and hand use the same depth buffer."""
from reelfour import *
from fixtures import rendercord

def hold(d,seat):
    t,u,v=d.t,d.u,d.v
    b,y,m,i=seat(t)
    c=camera((-26.,0.,67.),-12.+34.*v,-9.-3.*v,279.+17.*v,(.443,.496),526.,2.-6*v)
    b0=d.sky(2,at=(.504,.53),args=(1.336-.844*step(442.226,442.495,t),.76,.28,.28))
    with extra(d.g):
        sh=d.raw(lambda g:g.draw(b,c@casting(-.67,-.72),.64))
    b0=d.ink(b0,sh,0.,e=0.,d=0.,o=.61,mode=2)
    def held(g):
        g.draw(b,c,.64)
        rendercord(g,t,c,m,i)
    body=d.raw(held)
    b0=d.ink(b0,body,e=1.77,d=.32)
    pinmask=d.raw(lambda g:token(g,t,m,i,c,False))
    b0=d.ink(b0,pinmask,0.,1.44,.0,.975,mode=2)
    q=project(c,arr(m['medal'][i,:3,3]))
    return d.fx(b0,light=(*q,.36*step(.68,.94,u),.52))
