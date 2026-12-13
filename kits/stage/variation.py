"""Facial turn correctives. Rotate the labial arc by reparameterising each
latitude on the actual cheek instead of sliding the rendered image.
"""
import numpy as np
from math import radians,sin,cos
from atlas import front,section
def ease(a):
    t=np.clip(a,0.,1.)
    return t*t*(3.-2.*t)
def amplitude(yaw):
    a=abs(yaw)
    return (1. if yaw>=0 else -1.)*float(ease((a-39.)/47.)*ease((131.-a)/37.))
def profile(role,points,amount=.41,ref=None):
    out=points.copy()
    if ref is None:ref=points
    x,y,z=ref.T
    mask=(z>140.22)&(z<145.49)&(y<-2.74)
    p=points[mask]
    x=p[:,0].astype('f8');y=p[:,1].astype('f8');z=p[:,2].astype('f8')
    r=np.array([section(role,float(q))[0]for q in z])
    w=ease((z-140.22)/1.72)*ease((145.49-z)/1.739)*ease((-2.78-y)/2.67)
    u=np.clip(x/r,-1.,1.)
    strength=w*amount
    d=r*((u+strength)/(1.+strength*u)-u)
    a=x+d
    ydiff=np.fromiter((front(role,b,q)-front(role,c,q) for b,c,q in zip(a,x,z)),dtype='f8',count=len(z))
    p[:,0]=a
    p[:,1]=y+ydiff
    out[mask]=p
    return out
def factor(role):
    return .348 if role=='Y' else .362
def corrected(role,points,sign=1):
    return profile(role,points,float(sign)*factor(role))
def rig(profile_object,controller,poses,role,control,channel):
    channel(controller,'Profile',0.,-1.,1.,'正侧镜头的口部弧度修形。正视 0，望向人物左侧＋1，右侧−1。')
    # The two endpoints are computed for each vowel separately. Recombination stays convex.
    for i,coef in enumerate(('(1-a)*(1-s)','a*(1-r)','a*r','(1-a)*s')):
        for sign,target in [(-1,'Left'),(1,'Right')]:
            k=profile_object.shape_key_add(name=target+' · '+('Rest','A','U','Smile')[i],from_mix=False)
            delta=corrected(role,poses[i],sign)-poses[i]
            k.data.foreach_set('co',(poses[0]+delta).astype('f4').ravel())
            scale='max(0,v)' if sign>0 else 'max(0,-v)'
            control(k,controller,dict(a='Open',r='Round',s='Smile',v='Profile'),scale+'*'+coef)
def displacement(role,points):
    return np.stack([corrected(role,points,sg)-points for sg in [-1,1]],axis=0).astype('f4')
