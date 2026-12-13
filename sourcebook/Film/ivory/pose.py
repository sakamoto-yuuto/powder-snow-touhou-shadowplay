"""Continuous per-note player for the seated Y rig, in centimetres and seconds."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial.transform import Rotation as Rot
here=Path(__file__).resolve().parent
rig=np.load(here/'../rig/seat/Y_seat.npz')
piano=np.load(here/'../artkeys/piano.npz')
N=15205
frames=np.arange(N)
time=frames/60.
notes=[a for a in json.loads((here/'../artkeys/notes.json').read_text('utf8')) if a['frame']<N]
press=np.load(here/'../artkeys/notes.npz')['press'][:N]
keys=piano['anchors'].astype(float)
piv=piano['pivots'].astype(float)
m=rig['rest'].astype(float)
p=m[:,:3,3]; axis=m[:,:3,:3]; tail=rig['tails'].astype(float)
root=rig['seat_root'].astype(float)
parent=rig['parents']
eye=np.eye(3);ex,ey,ez=eye
out=np.broadcast_to(rig['seat_quat_wxyz'],(N,58,4)).copy()
loc=np.broadcast_to(root,(N,3)).copy()
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1.e-10,norm(x))[...,None]
def dot(a,b):return np.sum(a*b,axis=-1)
def mat(a,v):return np.einsum('...ij,...j->...i',a,v)
def tr(a): return np.swapaxes(a,-1,-2)
def rot(a,x):
 x=np.asarray(x);return Rot.from_rotvec((a*np.deg2rad(x[...,None])).reshape(-1,3)).as_matrix().reshape(x.shape+(3,3))
def rx(x):return rot(ex,x)
def ry(x):return rot(ey,x)
def rz(x):return rot(ez,x)
def basis(a,b):
 a=unit(a);c=unit(np.cross(a,b));return np.stack([a,np.cross(c,a),c],axis=-1)
def align(a,b):
 a=unit(a);b=unit(b);d=np.cross(a,b); r=np.concatenate([d,(1+dot(a,b))[...,None]],axis=-1)
 return Rot.from_quat(r.reshape(-1,4)).as_matrix().reshape(r.shape[:-1]+(3,3))
def store(i,old,new):
 B=axis[i].T@tr(old)@new@axis[i]
 q=np.roll(Rot.from_matrix(B).as_quat(),1,axis=-1)
 if q.ndim==2: q*=np.cumprod(np.r_[1,np.where(dot(q[1:],q[:-1])>0,1,-1)])[:,None]
 out[:,i]=q
def blend(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def ease(a,b):return blend((time-a)/(b-a))
def filt(x,s):return gaussian_filter1d(x,s,axis=0,mode='nearest',truncate=3.2)
def gapfill(x,keep):
 idx=np.flatnonzero(keep);return np.array([np.interp(frames,idx,col[idx]) for col in x.T]).T
def arm2(start,end,a,b,pole):
 d=end-start;u=unit(d);dist=np.clip(norm(d),abs(a-b)+0.01,a+b-.015)
 l=(a*a-b*b+dist**2)/2/dist;off=np.sqrt(np.maximum(0,a*a-l*l))
 v=unit(pole-u*dot(u,pole)[...,None])
 mid=start+u*l[...,None]+off[...,None]*v
 return mid,start+u*dist[...,None]
def arm(note):
 side=note
 sign=1 if side=='L' else -1
 hand=9 if sign==1 else 16
 finger=np.arange(27 if sign==1 else 43,42 if sign==1 else 58,3)
 vec=p[finger]-p[hand]
 palm=basis(-ey,-sign*ex)@basis(vec[1:].mean(axis=0),vec[1]-vec[4]).T
 lens=norm((tail-p)[finger[:,None]+np.arange(3)])
 midi=np.zeros((N,5),int)
 wt=np.zeros((N,5));force=wt.copy();impact=np.zeros(N)
 for n in notes:
  if n['hand']!=side: continue
  start=n['frame']; end=n['end_frame']; j=n['finger']-1
  # Two legato hand-offs on the same key, plus the long bass jump.
  if side=='R' and (start,n['midi']) in ((2013,58),(6505,61)):end=2062 if start==2013 else 6541
  if side=='L' and start==7583:end=7585
  if (side,start) in [('L',3543),('R',14560)]:end-=1
  if (side,start) in [('R',7604),('R',14728)]:end-=2
  interval=slice(max(0,start-13),min(N,end+10))
  f=frames[interval]
  w=blend((f-start+12)/10)*blend((end+9-f)/7)
  sub=wt[interval,j]
  use=w>sub
  midi[interval,j][use]=n['midi']
  sub[use]=w[use]
  force[interval,j][use]=((f[use]>=start)&(f[use]<=end)).astype(float)
  impact[interval]+=n['vel']*np.exp(-((f-start-2)/4.8)**2)
 ix=np.maximum(0,midi-21)
 target=keys[ix]
 black=target[...,2]>74.5
 active=(force>0)
 wid=target[:,:,0]
 span=np.maximum(0,np.max(np.where(active,wid,-1.e4),axis=1)-np.min(np.where(active,wid,1.e4),axis=1))
 spread=filt(maximum_filter1d(blend((span-9.7)/6.6),size=6),2.5)
 ebony=filt(maximum_filter1d(np.any(active&black,axis=1).astype(float),size=6),1.95)
 bias=wt**3
 count=np.maximum(.0001,bias.sum(axis=1))
 def avg(x):return ((x*bias).sum(axis=1))/count
 # Weight the short outside fingers more heavily when reaching an octave.
 offset=np.array([-4.70,-2.62,-.35,1.57,3.95])
 wish=wid-sign*offset
 wx=avg(wish)
 wy=np.min(np.where(wt>.52,np.where(black,0,2.95)+np.array([2.55,5.65,5.98,5.55,4.35]),12.),axis=1)
 demand=gapfill(np.stack([wx,wy],axis=1),wt.max(axis=1)>.52)
 # The opening arc and drop are independent of the first played chord.
 rest=1-filt(np.clip(wt.max(axis=1)*1.4,0,1),7.)
 swing=np.sin(time*3.81+sign*.93)+.56*np.sin(time*2.56+1.1)
 z=78.38+.35*swing+1.45*rest-.40*filt(impact,2)-1.16*spread
 y=filt(demand[:,1],5.2)-(1.09+1.02*ebony)*spread+1.05*rest
 wrist=np.stack([filt(demand[:,0],4.1),y,z],axis=1)
 wrist[:,0]+=sign*.35*np.sin(time*2.8)*rest
 wrist[:,2]+=np.clip(filt(np.abs(np.gradient(wrist[:,0])),3)*1.2,0,3.6)
 wrist[:,:]+= (1-ease(1.1,2.69))[:,None]*np.array([5.2,3.4,2.35])
 yaw=sign*(2.1+1.62*swing+15.7*spread)
 bend=1.30+(1.25-3.25*ebony)*spread-.6*swing
 D=rz(yaw)@rx(bend)@ry(sign*(1.3+1.35*swing))@palm
 base=mat(D[:,None],vec)
 # Use the playable face rather than the geometric centre of a key.
 target[:,:,1]+=np.where(black,0.22,.36)+np.array([.91,0.,-.33,-.1,.42])
 target[:,:,1]+=spread[:,None]*np.array([.17,-.3,-.6,-.88,-1.85])
 target[:,0,1]+=(1-ebony)*spread*.85
 target[:,:,0]+=sign*spread[:,None]*np.where(black,.36,.66)*np.array([1,0,0,0,-1])
 dep=press[frames[:,None],ix]
 target=mat(rx(np.rad2deg(piano['angle'])*dep),target-piv[ix])+piv[ix]
 target[:,:,2]+=np.array([.021,0.,0.,0.,.018])+spread[:,None]*np.array([.055,0.,0.,0.,.077])
 # Fit smooth wrist paths to every active contact sphere with a small reach reserve.
 strength=(wt**4)*(.5+.5*force)
 reach=lens.sum(axis=1)-.15
 for it in range(23):
  delta=target-(wrist[:,None,:]+base); d=norm(delta)
  err=np.maximum(0,d-reach)
  step=unit(delta)*(err*strength)[...,None]
  step=step.sum(axis=1)/np.maximum(1.,strength.sum(axis=1))[:,None]
  wrist+=filt(step,2.2 if it<7 else (1.45 if it<14 else 1.23))*[1.22,1.09,.76]
  wrist[:,2]=np.maximum(wrist[:,2],76.2+.74*ebony)
  # At large spans avoid driving the underside of the hand into the raised keys.
  floor=76.37+np.maximum(0,bend)*.119
  wrist[:,2]=np.maximum(wrist[:,2],floor+.30*blend((5.7-wrist[:,1])/1.1)-.67*(1-ebony))
 # Supplemental arpeggio lift for the upper arm.
 return dict(side=side,sign=sign,hand=hand,finger=finger,lens=lens,mat=D,base=base,wrist=wrist,
             target=target,midi=midi,wt=wt,force=force,spread=spread,impact=impact,dep=dep,palm=palm)
def torso(L,R):
 a,b=L['wrist'],R['wrist']
 prox=a[:,0]-b[:,0]
 print('wrist margin',np.percentile(prox,[0,1,5,50]),time[prox.argmin()])
 clash=filt(np.maximum(0,12.80-prox),1.75)
 tightL=filt(L['wt'].max(axis=1),3.2);tightR=filt(R['wt'].max(axis=1),3.2)
 slackL=1-tightL;slackR=1-tightR
 a[:,0]+=clash*slackL*(1-.5*slackR);b[:,0]-=clash*slackR*(1-.5*slackL)
 clash*=.34*tightL*tightR
 a[:,0]+=.5*clash;b[:,0]-=.5*clash
 sing=ease(127.9,131.3)
 # Sway leads the hands, settling to a smaller amplitude at the vocal mic.
 centre=(a[:,0]+b[:,0])*.5
 travel=filt(centre[np.minimum(frames+8,N-1)],18)
 extremes=filt(np.maximum(0,a[:,0]-29)-np.maximum(0,-b[:,0]-29),9)
 lean_y=(.47*travel+.35*extremes+1.05*np.sin(time*1.8))*(1-.86*sing)
 yaw=(.34*travel+.51*np.sin(time*2.56+.3))*(1-.93*sing)
 breath=np.sin(time*1.72-.8)+.44*np.sin(time*3.64+.5)
 reach=np.maximum(norm(a-[10.,31.,101.]),norm(b-[-10.,31.,101.]))
 lean_x=15.7+(1-.69*sing)*(1.34*breath+.8*np.sin(time*3.1)+filt(np.maximum(0,reach-39),12)*.72)
 lean_x+=1.1*sing-2.2*(1-ease(1.1,2.68))
 spine=rz(.35*yaw)@ry(.65*lean_y)@rx(.59*lean_x)
 chest=rz(yaw)@ry(lean_y)@rx(lean_x)
 pivot=p[2]+root
 C=pivot+mat(spine,p[3]-p[2])
 store(2,eye,spine);store(3,spine,chest)
 return C,chest
def limb(H,C,chest):
 s=H['sign'];hand=H['hand'];wrist=H['wrist']
 clav=hand-3;up=hand-2;lo=hand-1
 A=C+mat(chest,p[clav]-p[3])
 wish=A+mat(chest,p[up]-p[clav])
 stretch=filt(np.maximum(0,norm(wrist-wish)-35),6.0)
 forward=12.5+np.minimum(22.,stretch*2.12)+1.8*np.sin(time*2.8+s*.32)
 lift=1.25+filt(wrist[:,2]-77.,7)*1.14-.27*stretch
 Q=chest@rz(-s*forward)@ry(-s*lift)
 B=A+mat(Q,p[up]-p[clav])
 upper=norm(p[lo]-p[up]);lower=norm(p[hand]-p[lo])
 print(H['side'],'shoulder distances',np.percentile(norm(wrist-B),[0,5,50,95,99,100]),'capacity',upper+lower)
 print('worst',time[np.argmax(norm(wrist-B))])
 # Elbow travels in an outward/downward arc. Blend some pronation into forearm.
 pole=np.zeros_like(wrist)
 pole[:,0]=s*(.41+.11*np.sin(time*1.43+s));pole[:,1]=.41;pole[:,2]=-1.
 elbow,W=arm2(B,wrist,upper,lower,pole)
 u=unit(elbow-B);v=unit(W-elbow); hinge=unit(np.cross(v,u))
 UA=basis(u,hinge)@basis(axis[up,:,1],axis[up,:,0]).T
 roll=mat(H['mat'],axis[hand,:,0])
 FA=basis(v,.44*hinge+.56*roll)@basis(axis[lo,:,1],axis[lo,:,0]).T
 store(clav,chest,Q);store(up,Q,UA);store(lo,UA,FA);store(hand,FA,H['mat'])
 H['actual']=W
def digits(H):
 W=H['actual'];D=H['mat'];s=H['sign'];mcp=W[:,None,:]+H['base']
 spread=H['spread'];delta=H['target']-mcp
 # Aim longer fingers further up the same key to keep the middle joint open.
 black=keys[np.maximum(H['midi']-21,0),2]>74.5
 total=H['lens'].sum(axis=1)
 ideal=np.sqrt(np.maximum(0,(total*np.array([.81,.79,.78,.79,.83]))**2-delta[...,0]**2-delta[...,2]**2))
 want_y=np.minimum(mcp[...,1]-ideal,H['target'][...,1])
 # When the thumb is on a raised accidental, the long fingers can use the
 # recessed white-key tongue. Centre the pad between its two neighbouring sharps.
 ix=np.maximum(0,H['midi']-21)
 center=keys[ix,0]
 low=keys[np.minimum(ix+1,87)]; high=keys[np.maximum(ix-1,0)]
 lower=np.where(low[...,2]>74.5,low[...,0]+.58,center-1.12)
 upper=np.where(high[...,2]>74.5,high[...,0]-.58,center+1.12)
 corridor=.5*(lower+upper)
 inner=np.zeros_like(black)
 for n in notes:
  if n['hand']!=H['side'] or n['finger']==1:continue
  a,b,j=n['frame'],min(n['end_frame']+1,N),n['finger']-1
  if keys[n['midi']-21,2]>74.1:continue
  # Keep the same white-key lane throughout the attack and release.
  short_white_octave=(j==4 and np.max(spread[a:b])>.65 and not np.any((H['force'][a:b]>0)&black[a:b]))
  probe=mcp[a:b,j]-np.array([corridor[a,j],-6.60,73.15])
  can_reach=np.max(norm(probe))<total[j]-.08
  if (np.min(W[a:b,1])<4.98 and np.mean(W[a:b,1])<5.85 and not short_white_octave and can_reach):
   r=slice(max(0,a-12),min(b+9,N))
   inner[r,j]|=(H['midi'][r,j]==n['midi'])&(((frames[r]>=a)&(frames[r]<b))|(H['force'][r,j]==0))
 inner[:,0]=False
 y=np.maximum(want_y,np.where(black,-11.8,np.where(inner,-8.60,-3.92)))
 y=np.where(inner,np.minimum(y,-6.6),y)
 H['target'][...,0]=np.where(inner,corridor,H['target'][...,0])
 y[:,0]=H['target'][:,0,1]
 shift=y-H['target'][...,1]
 H['target'][...,1]=y
 H['target'][...,2]-=.049*shift*H['dep']
 delta=H['target']-mcp
 reach=total-.105
 exty=np.sqrt(np.maximum(.01,reach**2-delta[...,0]**2-delta[...,2]**2))
 dy=np.minimum(np.maximum(0,-delta[...,1]-exty),np.where(black,-5.59,np.where(inner,-6.6,-1.27))-H['target'][...,1])
 delta[...,1]+=dy;delta[...,2]-=.049*dy*H['dep']
 extx=np.sqrt(np.maximum(.01,reach**2-delta[...,1]**2-delta[...,2]**2))
 dx=-np.sign(delta[...,0])*np.clip(np.maximum(0,np.abs(delta[...,0])-extx),0,.30)
 limit=np.where(black,.385,np.where(inner,.07,.79))
 center=np.where(inner,corridor,center)
 delta[...,0]=np.clip(delta[...,0]+mcp[...,0]+dx,center-limit,center+limit)-mcp[...,0]
 # The last F3 in the first inter-hand exchange starts near the lip.
 # As the thumb reaches B-flat the index rolls into the far side of this white key.
 if s==1:
  region=(frames>=2047)&(frames<=2073)&(H['midi'][:,1]==53)
  move=blend((frames-2055.)/7.)
  xx=15.68+.33*move
  yy=-5.53-2.43*move
  local=np.column_stack([xx,yy,np.full(N,74.)])-piv[53-21]
  contact=mat(rx(np.degrees(piano['angle']*H['dep'][:,1])),local)+piv[53-21]
  delta[region,1]=contact[region]-mcp[region,1]
  inner[region,1]=True
 H['target']=delta+mcp
 tip=np.empty_like(mcp)
 relax=np.zeros_like(mcp)
 relax[...,0]=s*np.array([-2.55,-.42,.12,.64,1.44])*(1+.38*spread[:,None])
 relax[...,1]=np.array([-6.18,-5.32,-5.59,-5.18,-4.30])+spread[:,None]*np.array([0,.58,.61,.71,.19])
 relax[...,2]=np.array([-1.32,-2.21,-2.41,-2.12,-1.68])+.21*np.sin(time[:,None]*4.6+.62*np.arange(5))
 relax=mat((D@H['palm'].T)[:,None],relax)
 relax[...,2]=np.maximum(relax[...,2],75.98-.21*spread[:,None]-mcp[...,2])
 wt=H['wt']
 tar=delta*wt[...,None]+(1-wt[...,None])*relax
 tar[...,2]+=.46*np.sin(wt*np.pi)
 lock=H['force']
 # Ease into nearby attacks, including the transfer between two adjacent notes.
 ref=tar.copy()
 for it in range(8):
  v=filt(tar,1.13)
  tar=(.93*v+.07*ref)*(1.-lock[...,None])+delta*lock[...,None]
  # Keep each released finger on its side of the active fingertip.
  px=mcp[...,0]+tar[...,0]
  for j in (0,1,2,3,2,1,0):
   live1=lock[:,j];live2=lock[:,j+1]
   gap=(px[:,j+1]-px[:,j])*s
   fix=s*np.clip((1.78 if j==0 else 1.43)-gap,0,8)
   px[:,j]-=.5*(1-live1)*(1+live2)*fix
   px[:,j+1]+=.5*(1-live2)*(1+live1)*fix
  tar[...,0]=px-mcp[...,0]
 # Lift over black-key caps on transfers rather than sliding through them.
 cap=blend((-4.25-(tar[...,1]+mcp[...,1]))/1.2)
 clear=74.22+1.21*cap-H['dep']*(1.-.2*cap)
 clear=np.where(inner,74.19-H['dep'],clear)
 clear=np.minimum(clear,np.where(black|inner,99.,74.4+1.18*blend((-4.62-(tar[...,1]+mcp[...,1]))/1.3)-H['dep']))
 tar[...,2]=np.where(lock>0,tar[...,2],np.maximum(tar[...,2],clear-mcp[...,2]))
 # Let the idle fingers glide through the release, maintaining the bent arch.
 vel=filt(tar,1.18)
 tar=tar*lock[...,None]+(1-lock[...,None])*(.57*vel+.43*tar)
 # Space the two thumbs in the two shared-note hand-offs.
 for exchange in (2068,6547):
  bell=np.exp(-((frames-(exchange-3.5))/2.45)**2)
  tar[:,0,0]+=s*.67*bell*(1-lock[:,0])
  tar[:,0,2]+=.56*bell*(1-lock[:,0])
 for j,f in enumerate(H['finger']):
  a,b,c=H['lens'][j]
  goal=tar[:,j]
  if s==1 and j==1:
   bell=blend((frames-2064.)/3.)*blend((2074.-frames)/4.)
   goal[:,0]+=bell*np.maximum(0,16.08-(mcp[:,j,0]+goal[:,0]))
   goal[:,2]+=.47*bell+1.12*np.exp(-((frames-2054.)/2.8)**2)*(1-lock[:,1])
  # Three-link arc, solving a compound PIP/DIP chord exactly in the bend plane.
  length=np.clip(norm(goal),1.95,a+b+c-.03)
  distal=np.deg2rad(np.minimum(31 if j else 18,22*np.sqrt(np.maximum(0,a+b+c-length))))
  comb=np.sqrt(b*b+c*c+2*b*c*np.cos(distal))
  aa=np.arccos(np.clip((a*a+length**2-comb**2)/(2*a*length),-1,1))
  bb=np.arccos(np.clip((length**2+comb**2-a*a)/(2*length*comb),-1,1))
  cc=np.arcsin(c*np.sin(distal)/comb)
  normal=unit(goal);pole=np.array([0.,-.96,.68]) if j else np.array([-.68*s,-.18,.91])
  arc=unit(pole-normal*dot(normal,pole)[:,None])
  if j:
   arc=unit(np.stack([np.zeros(N),normal[:,2],-normal[:,1]],axis=1)+.6*arc)
  if s==1 and j==1:
   swing=blend((frames-2058.)/6.)*blend((2073.-frames)/4.)
   arc=unit(arc+.56*swing[:,None]*(ex-normal*normal[:,:1]))
  def ray(x):return normal*np.cos(x[:,None])+arc*np.sin(x[:,None])
  old=D
  endpoint=mcp[:,j].copy()
  for k,ang,seg in zip(range(f,f+3),[aa,cc-bb,cc-bb-distal],[a,b,c]):
   vec=ray(ang)
   turn=align(mat(D,axis[k,:,1]),vec)@D
   store(k,old,turn)
   old=turn; endpoint+=vec*seg
  # Dampen unconstrained digit oscillation without changing an active press.
  sel=out[:,f:f+3].astype(float);refq=sel.copy();free=1-lock[:,j,None,None]
  for _ in range(4):
   sel=unit(refq*(1-.86*free)+.86*free*filt(sel,1.17))
  out[:,f:f+3]=sel
  turn=D
  endpoint=mcp[:,j].copy()
  for l,k in enumerate(range(f,f+3)):
   B=Rot.from_quat(np.roll(sel[:,l],-1,axis=1)).as_matrix()
   turn=turn@axis[k]@B@axis[k].T
   endpoint+=mat(turn,tail[k]-p[k])
  tip[:,j]=endpoint
 H['tip']=tip
 err=norm(tip-H['target']);hit=H['force']>0
 print(H['side'],'error median p90 p99 maximum',np.percentile(err[hit],[50,90,99,100]))
 for start,stop in [(0,21.5),(21.5,33.68),(33.68,105),(105,131.9),(131.9,253.41)]:
  mask=hit&((time>=start)&(time<stop))[:,None];a,j=np.unravel_index(np.argmax(err*mask),err.shape)
  print(start,round(np.mean(err[mask]<.65),4),np.percentile(err[mask],[95,100]).round(3),'worst t',round(a/60,3),'finger',j+1,'midi',H['midi'][a,j])
def save(L,R,**kw):
 Q=np.ascontiguousarray(out,dtype='f')
 data=dict(q=Q,loc=loc.astype('f'),fps=np.int32(60))
 for label,prop in [('targets','target'),('wrist','actual'),('tips','tip'),('midi','midi'),('active','force')]:
  data[label]=np.stack([H[prop] for H in (L,R)],axis=1).astype('uint8' if label in ('active','midi') else 'f')
 np.savez(here/'Q.tmp.npz',**data,**kw)
 (here/'Q.tmp.npz').replace(here/'Q.npz')
 print('saved',Q.shape,'finite',np.isfinite(Q).all(),'peak per step',np.degrees(2*np.arccos(np.clip(dot(Q[1:],Q[:-1]),-1,1))).max(axis=0).round(1))
def sustain():
 # Catch the resonance just after bass attacks and renew it at harmonic changes.
 strokes=[]
 for n in notes:
  if n['hand']!='L' or n['start']>=245.3:continue
  t=n['start']
  if t<6.0 and strokes:continue
  if 126.5<=t<=129.1:
   if t<126.87:continue
   if strokes and t-strokes[-1][0]<.20:continue
  elif strokes:
   last=strokes[-1][0]
   if (t-last<.53 or (t-last<1.28 and n['midi']>53) or (n['vel']<.67 and t-last<.82)):continue
  strokes.append((t,n['vel']))
 x=np.zeros(N)
 for i,(t,vel) in enumerate(strokes):
  nxt=strokes[i+1][0] if i+1<len(strokes) else 245.48
  end=min(nxt-.13,t+2.1) if t<5 else min(nxt-.13,t+2.7)
  if i==len(strokes)-1:end=245.43
  x+=ease(t-.041,t+.108)*(1-ease(end,end+.127))*(.73+.27*vel)
 x=filt(np.clip(x,0,1),.77)
 i=list(piano['names']).index('Lyre | polished pedals')
 a,b=piano['ranges'][i:i+2,1]
 ids=np.arange(a,b,dtype=np.int32)
 ids=ids[piano['verts'][ids,0]<-2.85]
 pts=piano['verts'][ids].astype(float)
 hinge=np.array([-5.7,-24.,6.42])
 move=mat(rx(-5.71),pts-hinge)+hinge-pts
 move[136:]=0
 # Establish a stationary heel and solve the ankle pitch against the actual pedal mesh.
 heel0=np.array([-3.76,3.40659,0.])
 heel1=np.array([-5.67,.35,.005])
 heel2=np.array([1.35,11.39664,10.65])+mat(rz(3),heel0-p[19])
 off=ease(245.57,246.47); drop=ease(245.83,246.73)
 heel=heel1+(heel2-heel1)*off[:,None]
 heel[:,2]+=1.06*4*off*(1-off)
 pad=pts[56:136]
 dy=heel1[1]-pad[:,1]-x[:,None]*move[56:136,1]
 dz=pad[:,2]+x[:,None]*move[56:136,2]-heel1[2]
 pitch=np.degrees(np.arctan2(dz,dy).max(axis=1))
 pitch=(pitch+1.62*ease(245.48,245.72))*(1-drop)
 foot=rz(off*3.)@rx(-pitch)
 ankle=heel+mat(foot,p[19]-heel0)
 hip=p[17]+root
 a=norm(p[18]-p[17]);b=norm(p[19]-p[18])
 # Preserve the original knee direction and derive the remaining two coordinates.
 kx=-2.05
 ak=np.sqrt(a*a-(hip[0]-kx)**2);bk=np.sqrt(b*b-(ankle[:,0]-kx)**2)
 d=ankle[:,1:]-hip[1:]; u=unit(d);orth=np.stack([u[:,1],-u[:,0]],axis=1)
 l=(ak*ak-bk*bk+norm(d)**2)/(2*norm(d))
 yz=hip[1:]+l[:,None]*u+np.sqrt(ak*ak-l*l)[:,None]*orth
 knee=np.column_stack([np.full(N,kx),yz])
 thigh=align(p[18]-p[17],knee-hip)
 shin=align(p[19]-p[18],ankle-knee)
 store(17,eye,thigh);store(18,thigh,shin);store(19,shin,foot)
 print('pedal',len(strokes),'knees',knee.min(0).round(3),knee.max(0).round(3),'ankles',ankle.min(0).round(3),ankle.max(0).round(3))
 return dict(pedal=x.astype('f'),pedal_vid=ids,pedal_displacement=move.astype('f'))
if __name__=='__main__':
 L,R=map(arm,'LR')
 C,chest=torso(L,R)
 for H in (L,R):
  limb(H,C,chest);digits(H)
 save(L,R,**sustain())
