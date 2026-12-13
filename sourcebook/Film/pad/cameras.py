"""Shot suggestions. Render with look.core.framecam(*camera_args(Q, f, pose.world))."""
from math import sin,cos,radians
import numpy as np

def unit(v):return v/max(float(np.linalg.norm(v)),1e-8)
def step(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def camera_args(Q,f,world=None):
    """Return r, c, w, xy, d, near, far for look/core.py. Width is horizontal."""
    mat=np.eye(4) if world is None else np.asarray(world,dtype=float)
    f=int(f)
    t=float(Q['source_time'][f])
    mouth,throat,page,nib,l,r,eyes=np.asarray(Q['focus'][f],float)
    def result(aim,look,up,width,x=.5,y=.5,near=1.):
        z=unit(np.asarray(look,float))
        a=unit(np.cross(up,z))
        b=unit(np.cross(z,a))
        u=np.stack((a,b,z),axis=1)
        return (mat[:3,:3]@u,mat[:3,:3]@np.asarray(aim)+mat[:3,3],float(width),np.array([x,y]),0.,near,6500.)
    def orbit(aim,az,el,width,x=.5,y=.5,near=1.):
        a=radians(az);e=radians(el)
        return result(aim,np.array([sin(a)*cos(e),-cos(a)*cos(e),sin(e)]),[0,0,1],width,x,y,near)
    def insert(width,aim=(0,0,0),show=True):
        P=np.asarray(Q['paper_view' if show else 'paper'][f],float)
        ctr=P[:3,:3]@np.array(aim)+page
        if show:return result(ctr,-P[:3,1]-.14*P[:3,0],P[:3,2],width,.48,.49)
        # A low top-left view keeps the writing hand clear of the new stroke.
        return result(ctr,-P[:3,1]-.41*P[:3,0]+.43*P[:3,2],P[:3,2],width,.44,.5,2186.)
    if t<46.495:return orbit((0,-8,124),78,5,164,.69,.52)
    if t<51.16:return orbit((0,-11,127),61-6*step(t,46.5,51),4,143,.65)
    if t<55.19:
        a=step(t,51.16,55.19)
        return orbit(.63*throat+.37*mouth,33+5*a,5,41-7*a,.58)
    if t<56.78:
        a=step(t,55.19,56.78)
        return orbit((.55*nib+.45*r)+[0,0,2.0],38+7*a,17,46-4*a,.46,.51)
    if t<59.92:
        a=step(t,56.82,59.92)
        z=6.9-4.9*step(t,57.1,58.93)-7.38*step(t,58.69,59.94)
        return insert(26-4*a,(.35,0,z),False)
    if t<60.37:return insert(21,(.3,0,-5.88),False)
    if t<62.22:
        a=step(t,60.37,61.81)
        return orbit(page+[5.5,2.,0.],47+9*a,4,70-22*a,.46)
    if t<66.19:return orbit([0,-28,126],59,3,161,.56)
    if t<67.73:return orbit(.43*page+.57*mouth,52,9,119,.54)
    if t<69.20:
        a=step(t,67.74,69.22)
        return insert(23,(.2,0,7.35-6*a),False)
    if t<70.43:
        a=step(t,69.2,70.22)
        return insert(26,(.1,0,1.1-7.4*a),False)
    if t<70.96:return orbit(page+[5.5,3.,1.5],54,6,61,.44)
    if t<72.12:return insert(42.0)
    if t<73.28:return orbit(.51*r+.49*l+[0,0,3.6],62,7,82-14*step(t,72.12,73.28),.46)
    if t<76.65:return orbit(.5*r+.5*l+[0,-1,-.75],53,15,76-35*step(t,73.28,74.8),.45,.53)
    if t<81.96:
        a=step(t,76.65,81.86)
        return orbit(.65*mouth+.35*throat,63-20*a,-6,53-8*a,.58,.51)
    if t<85.55:
        a=step(t,81.96,85.33)
        return orbit(.8*mouth+.2*throat,64-5*a,-4,42+8*a,.64,.55)
    if t<88.23:
        a=step(t,85.55,88.23)
        return orbit(.75*throat+.25*l,39-17*a,3,108-43*a,.56)
    return orbit(throat,12-9*step(t,88.23,90.62),0,44-26*step(t,88.23,90.62),.52)

def notes():
    from pathlib import Path
    import json
    home=Path(__file__).resolve().parent
    q=dict(np.load(home/'Q.npz'))
    shots=[]
    for s in [37.2,46.8,51.68,53.12,55.67,56.2,57.33,58.82,59.96,60.82,61.69,62.44,64.58,66.42,67.97,68.68,69.44,70.19,71.26,72.26,73.62,75.3,77.12,81.34,82.36,83.72,85.66,87.56,88.63,90.13,264.64,268.3]:
        f=round(s*60);r,c,w,xy,d,near,far=camera_args(q,f)
        shots.append(dict(t=s,f=f,r=r.round(6).tolist(),c=c.round(3).tolist(),w=round(w,2),xy=xy.tolist(),d=d,near=near,far=far))
    (home/'cameras.json').write_text(json.dumps(shots,indent=2),encoding='utf8')
if __name__=='__main__':notes()
