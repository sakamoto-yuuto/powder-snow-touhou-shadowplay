"""Palm contacts on the August hill. Mutate the boy's two arms only."""
from math import atan2,cos,sin
from core import V, ax, step
from .contact_curve import knuckle


def place(p,side,offset):
    j=7 if side>0 else 14
    u,v,w=(p.pt(i) for i in (j,j+1,j+2))
    upper,fore,palm=p.skin[j:j+3,:3,:3].copy()
    a,b=v-u,w-v
    # Keep the palm attitude while the shoulder and elbow share the release.
    a1=ax(a,a+.42*offset)@upper
    p.skinrot(j,a1)
    joint=u+a1@upper.T@a
    p.skinrot(j+1,ax(b,w+offset-joint)@fore)
    p.skinrot(j+2,palm)


def guide(t,pose):
    """A single correction after race.run(t,'B'). Returns the same pose."""
    if pose.who!='B' or t>=445.97:return pose
    axis=pose.skin[3,:3,0]
    a=atan2(axis[1],axis[0])
    x=V(cos(a),sin(a),0.)
    f=V(sin(a),-cos(a),0.)
    free=2.84*(1.-step(438.41,439.35,t))
    t60=t*60.
    knees=knuckle(t60) if 26488<=t60<=26757 else (0.,0.)
    if free<=0. and max(knees)<=0.:return pose
    for side,brace in zip((1,-1),knees):
        if free+brace<=0.:continue
        delta=side*x*(free+.244*brace)+f*brace
        place(pose,side,delta)
    return pose.refresh()
