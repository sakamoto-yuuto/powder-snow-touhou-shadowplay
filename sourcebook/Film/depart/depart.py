"""Seated release and hand-off in piano-local centimetres."""
from common import *
from scipy.interpolate import PchipInterpolator
start=14724;last=15063
fr=np.arange(start,last+1);t=fr/60.;n=len(t)
def curve(*pairs):
 a=np.array([r[0] for r in pairs]);v=np.array([r[1:] for r in pairs],float)
 v=PchipInterpolator(a,v,axis=0)(np.clip(t,a[0],a[-1]))
 return v[:,0] if v.shape[1]==1 else v
def ease(a,b):
 x=np.clip((t-a)/(b-a),0,1);return x*x*(3-2*x)
def lerp(a,b,u):
 a,b=np.broadcast_arrays(a,b);w=u.reshape((len(t),)+(1,)*(a.ndim-1))
 return a*(1-w)+b*w
def blendrot(a,b,u):
 a,b=np.broadcast_arrays(a,b);d=tr(a)@b
 x=R.from_matrix(d.reshape(-1,3,3)).as_rotvec().reshape(a.shape[:-2]+(3,))
 w=u.reshape((len(t),)+(1,)*(x.ndim-1))
 return a@R.from_rotvec((x*w).reshape(-1,3)).as_matrix().reshape(a.shape)
def align(a,b):
 a=unit(a);b=unit(b)
 v=np.cross(a,b);q=np.column_stack([1+dot(a,b),v])
 return q2r(q)
def bend(A,E,B,C,D,pole,name):
 a=norm(C-B);b=norm(D-C)
 u=unit(E-A);d=norm(E-A)
 print(name,'extent',np.percentile(d,[0,50,100]).round(3),'limit',round(a+b,3),'peak',round(t[np.argmax(d)],3))
 dd=np.clip(d,abs(a-b)+.01,a+b-.012)
 h=(dd**2+a*a-b*b)/(2*dd)
 l=np.sqrt(np.maximum(0,a*a-h*h))
 v=unit(pole-u*dot(u,pole)[:,None])
 return A+u*h[:,None]+v*l[:,None],A+u*dd[:,None]
def write(i,old,new):
 q[:,i]=r2q(ax[i].T@tr(old)@new@ax[i])
q=iv['q'][np.minimum(fr,14936)].astype(float)
loc=iv['loc'][fr].astype(float)
src=FK(q,loc)
P=transform(src,p)
def body():
 global loc
 x=curve((248.96,0),(249.25,-.42),(249.75,.91),(250.16,4.25),(250.55,12.45),(250.83,22.68),(251.05,31.7))
 y=curve((249.18,42.),(249.46,41.65),(249.82,37.6),(250.18,31.38),(250.58,30.42),(251.05,30.18))
 y+=.78*ease(249.62,249.81)*(1-ease(249.93,250.08))
 z=curve((249.20,61.55),(249.38,61.89),(249.70,66.92),(250.08,78.23),(250.47,84.82),(250.66,83.61),(250.88,83.30),(251.05,85.68))
 yaw=curve((249.36,0),(249.65,2.7),(250.05,11.5),(250.37,29.1),(250.72,54.3),(251.05,76.5))
 rr=rz(yaw)
 u=ease(248.96,249.32)
 sx=curve((249.27,14.4),(249.52,20.7),(249.73,26.2),(249.93,22.8),(250.27,10.2),(250.63,4.2),(250.92,6.7),(251.05,6.55))
 sy=curve((249.23,-1.),(249.67,-2.5),(250.17,-1.1),(250.53,1.5),(250.93,-1.4),(251.05,.6))
 twist=curve((249.26,0.),(249.63,2.),(250.09,8.8),(250.66,10.75),(251.05,4.55))
 hip=np.stack([x,y,z],axis=1)
 loc=hip-mv(rr,np.array([0.,.5,87.4]))
 loc[t<=248.96]=iv['loc'][fr[t<=248.96]]
 q[:,0]=r2q(rr)
 spine=rr@rz(twist*.43)@ry(sy*.52)@rx(sx*.64)
 chest=rr@rz(twist)@ry(sy)@rx(sx)
 Ds=blendrot(src[:,2,:3,:3],spine,u);Dc=blendrot(src[:,3,:3,:3],chest,u)
 write(2,rr,Ds);write(3,Ds,Dc)
 # Hold the front hem under the key slip during the first weight transfer.
 drape=curve((249.37,0.),(249.54,3.5),(249.72,8.1),(249.86,6.31),
             (250.10,0.),(250.39,-1.12),(250.63,-5.0),(250.81,-3.64),(251.05,-.5))
 q[:,24]=r2q(rx(drape))
 q[:,25]=r2q(rx(-(.80+.30*ease(249.72,249.85))*np.maximum(0.,drape)))
 seat=1-ease(249.55,250.38)
 return rr,Dc,yaw,seat
def leg(s,yaw):
 j=10 if s==1 else 17
 foot=j+2
 if s==1:
  # Plant the bass-side shoe, then step around the front corner of the bench.
  walk=ease(250.23,250.795)
  u=ease(247.93,248.55)
  A=lerp(P[:,foot],np.array([11.3,18.2,10.65]),u)
  A=lerp(A,np.array([41.,26.2,10.65]),walk)
  A[:,2]+=.88*4*u*(1-u)+3.9*4*walk*(1-walk)
  heading=7+7*u+57*walk
  roll=5.5*np.sin(2*np.pi*walk)*np.sin(np.pi*walk)
  turn=ease(250.29,250.98)
  begin=247.93
 else:
  # The sustain foot returns first, then slides under the centre of mass.
  u=ease(247.10,247.91)
  walk=ease(250.80,251.36)
  A=lerp(P[:,foot],np.array([.90,19.2,10.65]),u)
  A=lerp(A,np.array([41.,18.9,10.65]),walk)
  A[:,2]+=.79*4*u*(1-u)+4.32*4*walk*(1-walk)
  heading=3+5*u+18*ease(249.99,250.56)+53*walk
  roll=4.0*np.sin(2*np.pi*walk)*np.sin(np.pi*walk)
  turn=ease(249.89,251.2)
  begin=247.1
 thigh_head=loc+mv(rr,p[j])
 d=unit(P[:,foot]-P[:,j]);v=P[:,j+1]-P[:,j]
 pole0=unit(v-d*dot(d,v)[:,None])
 dirL=curve((249.85,-2.),(250.18,3.1),(250.50,15.),(250.78,27.),(251.05,60.))
 pole1=mv(rz(dirL if s==1 else .55*yaw+.45*heading),np.array([s*.043,-1.,.08]))
 pole=lerp(pole0,pole1,ease(249.34,249.94))
 knee,ankle=bend(thigh_head,A,p[j],p[j+1],p[j+2],pole,'leg '+str(s))
 base=rz(.6*yaw+.4*heading*turn)
 upper=align(mv(base,p[j+1]-p[j]),knee-thigh_head)@base
 lower=align(mv(base,p[j+2]-p[j+1]),ankle-knee)@base
 shoe=rz(heading)@rx(roll)
 old=q[:,j:j+3].copy()
 write(j,rr,upper);write(j+1,upper,lower);write(j+2,lower,shoe)
 q[t<=begin,j:j+3]=old[t<=begin]
 return A,ankle
rr,chest,yaw,seat=body()
al,bl=leg(1,yaw);ar,br=leg(-1,yaw)
bodymat=FK(q,loc)
pj=transform(bodymat,p)
mouth0=rig['verts'][slice(*rig['vert_offsets'][3:5])].mean(0)
lips=transform(bodymat[:,5],mouth0)
def microphone():
 # Off the cradle, towards the player's body and then out around the shoulder.
 turn=curve((249.23,0.),(249.56,-9.0),(249.96,4.),(250.25,8.),(250.66,4.8),(251.05,1.9))
 pitch=curve((249.23,0.),(249.63,5.),(249.92,1.8),(250.34,-8.),(250.89,-3.8),(251.05,-4.))
 rot_body=rz(yaw+turn)
 D=rot_body@rx(pitch)@fixed[:3,:3]
 head0=transform(fixed,prop['head'])
 off=curve((249.20,0,0,0),(249.37,-5.45,2.14,2.95),(249.61,-10.3,-2.6,3.2))
 carry=curve((249.29,-9.20,-6.80,-3.7),(249.65,-11.0,-7.2,-4.8),
             (249.97,-9.52,-6.84,-7.6),(250.29,-7.12,-6.96,-8.4),
             (250.72,-4.42,-6.1,-7.9),(251.05,-3.50,-6.3,-7.8))
 center=lerp(head0+off,lips+mv(rot_body,carry),ease(249.36,249.65))
 M=np.broadcast_to(fixed,(n,4,4)).copy()
 M[:,:3,:3]=D
 M[:,:3,3]=center-mv(D,prop['head'])
 M[t<=249.20]=fixed
 return M
mic=microphone()
grasp=mic@np.linalg.inv(grip['mic'])
def arm(s):
 j=6 if s==1 else 13;h=j+3
 cut=249.0 if s==1 else 248.5
 A=pj[:,j]
 u=ease(cut,cut+.52)
 cr=blendrot(q2r(q[:,j]),q2r(grip['q'][j]),u)
 clav=chest@ax[j]@cr@ax[j].T
 B=A+mv(clav,p[j+1]-p[j])
 frozen=min(round(cut*60),14936)-start
 f=np.minimum(np.arange(n),frozen)
 old=P[f,h];R0=src[f,h,:3,:3]
 if s==-1:
  hand=blendrot(R0,grasp[:,:3,:3],ease(248.52,248.97))
  goal=transform(grasp,p[h])
  # Clear the keyboard, roll the palm onto the microphone, then close the grip.
  mid=curve((248.50,*old[frozen]),(248.61,-17.92,7.93,81.16),(248.80,-16.78,13.76,93.55),
            (248.95,-12.12,17.36,101.65),(249.10,-7.12,17.91,100.58),(249.18,-6.42,17.82,100.39))
  W=lerp(mid,goal,ease(248.98,249.14))
  W[t<=cut]=old[t<=cut]
  pole1=mv(rr,np.array([-.46,-.13,-1.]))
  join=ease(248.55,248.99)
  ids=np.arange(43,58)
  finish=q2r(grip['q'][ids])
  frot=np.array([-19,-5,-1, -15,-23,-13, -19,-24,-16, -19,-25,-15, -12,-25,-12])
  prepare=finish@rx(frot)
  # The thumb passes around the far side of the cylinder before closing.
  off=fixed[:3,:3]@rz(35.)@fixed[:3,:3].T
  D=stand[16,:3,:3]
  prepare[0]=ax[43].T@D.T@off@D@ax[43]@finish[0]
  prepare[1:3]=finish[1:3]
  openHand=blendrot(q2r(q[f][:,ids]),prepare,ease(248.505,248.97))
  q[:,ids]=r2q(blendrot(openHand,finish,ease(249.035,249.175)))
  q[t>=249.175,43:58]=grip['q'][43:58]
 else:
  hand=blendrot(R0,rr@rx(-14.)@ry(-5.),ease(249.07,250.21))
  # The bass hand floats over the key lip before opening to the side.
  cc=curve((249.0,*old[frozen]),(249.15,33.1,6.55,80.9),(249.34,32.6,12.92,84.37),
           (249.6,31.28,16.2,83.4))
  follow=curve((249.3,19.8,-17.,-21.4),(249.69,21.2,-13.9,-27.5),(250.13,21.,-8.4,-33.8),
               (250.53,19.7,-5.,-38.5),(250.91,18.4,-10.,-38.6),(251.05,18.3,-11.,-38.1))
  W=lerp(cc,B+mv(rr,follow),ease(249.33,249.66))
  W[t<=cut]=old[t<=cut]
  pole1=mv(rr,np.array([.30,.69,-.61]))
  join=ease(249.03,249.79)
  ids=np.arange(27,42)
  relaxed=rx(np.array([3,3,1,3,6,4,5,9,4,6,12,5,6,13,5]))
  q[:,ids]=r2q(blendrot(q2r(q[f][:,ids]),relaxed,ease(249.,249.5)))
 q[t<=cut,j]=iv['q'][fr[t<=cut],j]
 d=unit(P[f,h]-P[f,j+1]);v=P[f,j+2]-P[f,j+1]
 pole0=unit(v-d*dot(d,v)[:,None])
 pole=lerp(pole0,pole1,join)
 elbow,w=bend(B,W,p[j+1],p[j+2],p[h],pole,'arm '+str(s))
 print('wrist error',norm(W-w).max())
 for i,vec in [(j+1,elbow-B),(j+2,w-elbow)]:
  ref=blendrot(src[f,i,:3,:3],rr@stand[i,:3,:3],join)
  world=align(mv(ref,p[i+1]-p[i]),vec)@ref
  write(i,clav,world)
  clav=world
 write(j, chest,chest@ax[j]@cr@ax[j].T)
 write(h,clav,hand)
 for k in range(j,h+1):
  q[t<=cut,k]=iv['q'][fr[t<=cut],k]
 return W,w
WL,wL=arm(1);WR,wR=arm(-1)
def save():
 q[fr<=14898,2:10]=iv['q'][fr[fr<=14898],2:10]
 q[t<=247.10]=iv['q'][fr[t<=247.10]]
 # One integration channel per basis component, no discontinuous quaternion signs.
 q[1:]*=np.cumprod(np.where(dot(q[1:],q[:-1])>0,1,-1),axis=0)[...,None]
 T=FK(q,loc)
 actual=T[:,16]@grip['mic']
 err=norm((actual-mic).reshape(n,-1))
 print('attach max',err[t>=249.15].max(),'static exact',np.max(abs(mic[t<=249.2]-fixed)))
 ang=np.degrees(2*np.arccos(np.clip(dot(unit(q[1:]),unit(q[:-1])),-1,1)))
 print('peak angle',ang.max(axis=0).round(1))
 print('first difference',np.max(abs(q[0]-iv['q'][start])),np.max(abs(loc[0]-iv['loc'][start])))
 print('detach lip distance min',norm(lips-transform(mic,prop['head'])).min())
 hand=transform(T[:,16],p[16])
 print('jump wrist',norm(np.diff(hand,axis=0)).max())
 press=np.load(here/'../artkeys/notes.npz')['press'][fr].copy()
 press[:,78-21]*=1.-ease(248.50,248.59)
 press*=1.-ease(249.,249.08)[:,None]
 np.savez(here/'Q.tmp.npz',press=press,start_frame=np.int32(start),end_frame=np.int32(last),fps=np.int32(60),
          q=q.astype('f'),loc=loc.astype('f'),mic=mic.astype('f'),seat=seat.astype('f'),lip=lips.astype('f'),
          release=np.int32(round(249.2*60)),attach=np.int32(round(249.18*60)),pedal=iv['pedal'][fr])
 (here/'Q.tmp.npz').replace(here/'Q.npz')
if __name__=='__main__':save()
