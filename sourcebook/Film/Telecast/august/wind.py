"""Deterministic 60 Hz damped tracking in world space, solved in the chest frame."""
from pathlib import Path
import sys,os,datetime
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import lfilter
from scipy.signal import bilinear
from tailor import COUNT,RINGS,normalized,hair_vertices,hair_triangles

HERE=Path(__file__).resolve().parent
FILM=HERE.parents[1]
def note(msg):
    with (HERE/'HANDOFF.md').open('a',encoding='utf-8') as out:
        print(datetime.datetime.now().astimezone().isoformat(),msg,file=out)
    print(msg,flush=True)
def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def damp(v,frequency,zeta):
    # Stable discretisation of x'' + 2 zeta w x' + w² x = w² target.
    w=2*np.pi*frequency
    b,a=bilinear([w*w],[1,2*zeta*w,w*w],fs=60.)
    pad=np.concatenate([np.repeat(v[:1],120,axis=0),v],axis=0)
    return lfilter(b,a,pad,axis=0)[120:]
def pose_stream():
    source=HERE.parent/'race/G-check.npz'
    with np.load(source) as d:return d['time'].astype('f8'),d['skin'].astype('f8')

def guides(times,skin):
    n=len(times)
    head=skin[:,5]
    body=skin[:,3]
    rel=np.linalg.inv(body)@head
    hdir=head[:,:3,1]
    yaw=np.unwrap(np.arctan2(-hdir[:,0],hdir[:,1]))
    spin=gaussian_filter1d(np.gradient(yaw)*60.,1.8)
    swing=damp(spin,2.1,.59)
    nape=head[:,:3]@[0.,13.,103.,1.]
    base=body[:,:3]@[0.,0.,75.,1.]
    vel=gaussian_filter1d(np.gradient(base,axis=0)*60.,3.,axis=0)
    speed=np.linalg.norm(vel[:,:2],axis=1)
    run=smooth(24.,184.,speed)
    # Acceleration when pushing off a foot travels down the lengths, with a little
    # more delay in the long centre than the short temple locks.
    t=(times-times[0])[:,None]
    u=np.linspace(0.,1.,RINGS)[None,:]
    strands=[]
    for i,(phi,length,sweep,tip) in enumerate([
      (-67,32.4,-1.31,.72),(-50,35.8,.72,.79),(-31,37.4,-.64,.78),
      (-15,35.95,1.15,.84),(0,39.15,.55,.82),(16,37.3,-.36,.75),
      (31,38.5,1.12,.80),(49,35.32,.52,.73),(67,33.54,1.54,.75)]):
        a=np.deg2rad(phi)
        band=np.sin(a)
        lag=damp(nape,1.54+.22*abs(band)+.053*np.sin(i),.617+.04*np.sin(i))
        inertia=np.einsum('fji,fj->fi',body[:,:3,:3],lag-nape)
        # A fast change of facing winds the free ends around the outside of the turn.
        drift=17.5*np.tanh((.82*inertia[:,0]+2.54*swing)/17.5)
        drag=15.2*np.tanh((.78*inertia[:,1]+2.16*np.abs(swing))/15.2)
        drag=np.maximum(-1.22,drag)
        wind=(.94*np.sin(2.91*t-u*2.91+.24*i)+.49*np.sin(5.64*t-u*4.1+.4*i))
        breeze=wind*(.70+.50*run[:,None])
        flutter=.67*np.sin(9.41*t-u*5.62+.484*i)*run[:,None]
        # The top of each sweep sits within the existing bob, clear of the skull.
        rootx=10.31*np.sin(a)
        rooty=1.29+11.58*np.cos(a)
        hz=105.55-length*u
        xx=rootx*(1.+.041*smooth(0,.25,u))
        yy=rooty+(1.46-.47*abs(band))*smooth(.02,.24,u)
        xyz=np.stack(np.broadcast_arrays(xx,yy,hz,np.ones_like(hz)),axis=-1)
        roots=np.einsum('nij,nsj->nsi',rel[:,:3],xyz)
        # A curved, broad curtain behind the neck, opening into distinct tips.
        tail_x=(10.03*band+.37*np.sin(i))*(1.+.088*run[:,None]+.095*np.abs(swing[:,None])/5.)
        tail_x=tail_x+u**1.84*(drift[:,None]+breeze+flutter+sweep*1.35)
        tail_y=(11.58-2.76*band**2+.51*np.cos(i*2.04)
              +u**1.42*(drag[:,None]+.73*np.sin(t*5.2-3.4*u+.42*i))
              +1.01*smooth(.66,1.,u))
        release=smooth(.166,.556,u)
        x=roots[:,:,0]*(1.-release)+tail_x*release
        y=roots[:,:,1]*(1.-release)+tail_y*release
        # Preserve length as the lowest point flares out under acceleration.
        lift=(.52*drift**2+.62*drag**2)/length
        rise=u**2.04*(lift[:,None]+.70*flutter+.52*breeze+np.clip(inertia[:,2,None]*.58,-2.1,2.1))
        z=roots[:,:,2]*(1.-release)+(hz+rise)*release
        # Leave room for the actual waist ribbon when the torso straightens and the
        # pelvis still leans forward after the step. Its highest loop is at 72.6.
        waist=(np.linalg.inv(body)@skin[:,1])[:,:3]@[5.,10.03,70.,1.]
        y+=np.maximum(0.,waist[:,1,None]+3.18-y)*smooth(84.,72.,z)
        mid=np.stack([x,y,z],axis=2)
        root=mid[:,:1]
        mid=gaussian_filter1d(mid,1.36,axis=1,mode='nearest')
        mid+=root-mid[:,:1]
        # Reparameterise by arc length, so lag can change curvature but cannot
        # stretch the tips. Linear extrapolation covers the few flat, still poses.
        arc=np.cumsum(np.linalg.norm(np.diff(mid,axis=1),axis=2),axis=1)
        arc=np.concatenate((np.zeros((n,1)),arc),axis=1)
        wanted=length*u[0]
        ids=np.array([np.searchsorted(row,wanted,side='right')-1 for row in arc]).clip(0,RINGS-2)
        fi=np.arange(n)[:,None]
        q=(wanted-arc[fi,ids])/(arc[fi,ids+1]-arc[fi,ids])
        mid=mid[fi,ids]+(mid[fi,ids+1]-mid[fi,ids])*q[:,:,None]
        # Wide near the crown, tightly converging curved tips below the shoulders.
        breadth=(1.73+.35*np.cos(2.5*a)+.72*smooth(.05,.4,u))*((1.-.9998*smooth(tip,1,u))**(.31+.065*np.sin(i)))
        thickness=(.51+1.52*smooth(.01,.38,u))*((1.-.9998*smooth(tip-.05,1,u))**.385)
        basis=rel[:,:3,:3]@np.array([np.cos(a),-1.14*np.sin(a),0.])
        tangent=normalized(np.gradient(mid,axis=1))
        width=basis[:,None,:]*(1.-release[:,:,None])+np.array([1.,-.48*band,0.])[None,None,:]*release[:,:,None]
        deep=normalized(np.cross(width,tangent))
        span=normalized(np.cross(tangent,deep))
        strands.append(np.stack((mid,breadth[...,None]*span,thickness[...,None]*deep),axis=-2))
    return np.stack(strands,axis=1)

def main():
    t,skin=pose_stream()
    note(f'PID{os.getpid()} python -B wind.py，wind.log。读取 ../race/G-check.npz 共 {len(t)} 姿态，烘焙发束。')
    g=guides(t,skin)
    assert g.shape==(len(t),COUNT,RINGS,3,3) and np.isfinite(g).all()
    out=HERE/'wind.npz'
    np.savez(out,guide=g.astype('f4'),time=t,tris=hair_triangles())
    tips=g[:,4,-1,0]
    note(f'{out} {out.stat().st_size} bytes，发梢中央胸部局部最小 {tips.min(0).round(2)} 最大 {tips.max(0).round(2)}。即将退出，下步镜头与碰撞验证。')
if __name__=='__main__':main()
