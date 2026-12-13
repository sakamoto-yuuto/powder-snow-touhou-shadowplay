"""A single ward sequence at 60 Hz. All angles are degrees, all lengths centimetres."""
import sys
sys.dont_write_bytecode=True
from geom import *
from stationery import W,H
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
fps=60;total=27072
start,end=round(37.2*fps),round(90.62*fps)
fr=np.arange(start,end+1)
t=fr/fps
N=len(fr)
pen_base=np.array([3.82138,8.97781,0])
nib_axis=unit(np.array([.57843,.22895,1.]))
nib_local=pen_base+6.25*nib_axis
pen_local=tx(basis(np.cross(-nib_axis,[1.,0.,0.]),-nib_axis),nib_local)
edge=np.array([-2.65789,9.2,0.])
normal=unit(np.array([-1.,-.086597,.274624]))
ex=unit(np.array([0,1,0])-normal[1]*normal)
grip_to_paper=np.column_stack((ex,-normal,np.cross(ex,-normal)))
pinch=np.array([-W/2,0.,-1.5])
def seg(a,b,x=t):
    v=np.clip((x-a)/(b-a),0,1)
    return v*v*(3-2*v)
def window(a,b,c,d):
    return seg(a,b)*(1-seg(c,d))
def wave(f,off=0):
    return np.sin(2*np.pi*t*f+off)
def vec(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def channel(keys):
    d=np.array(keys,float)
    return PchipInterpolator(d[:,0],d[:,1:],axis=0)(np.clip(t,d[0,0],d[-1,0])).T
def curve(*keys):return channel(keys)[0]
def vector(*keys):return channel(keys).T
def blend(a,b,s):
    A=np.asarray(a);B=np.asarray(b)
    w=np.reshape(s,(len(s),)+(1,)*(max(A.ndim,B.ndim)-1))
    return A*(1-w)+B*w
def mix(A,B,w):
    d=np.broadcast_to(np.eye(3),(len(w),3,3))
    a=Rot.from_matrix(d@A)
    b=Rot.from_matrix(d@B)
    q=(a.inv()*b).as_quat()
    # Select the same quaternion hemisphere for the whole overlap, even if
    # moving end effectors momentarily span 180 degrees during a release.
    active=(w>0)&(w<1)
    for lo in np.where(active&~np.r_[False,active[:-1]])[0]:
        hi=lo
        while hi<len(w) and active[hi]:hi+=1
        r=q[lo:hi]
        signs=np.where((r[1:]*r[:-1]).sum(1)<0,-1.,1.)
        r*=np.cumprod(np.r_[1.,signs])[:,None]
        if r[len(r)//2,3]<0:r*=-1
    rv=unit(q[:,:3])*(2*np.arctan2(norm(q[:,:3]),q[:,3]))[:,None]
    return (a*Rot.from_rotvec(rv*w[:,None])).as_matrix()
def sweep(keys):
    time=np.array([z[0] for z in keys])
    f=np.clip(t,time[0],time[-1])
    i=np.clip(np.searchsorted(time,f)-1,0,len(time)-2)
    tick=time[i]+(time[i+1]-time[i])*seg(time[i],time[i+1],f)
    return Slerp(time,Rot.from_matrix(np.array([z[1] for z in keys])))(tick).as_matrix()
def global_breath():
    # pitch, yaw, roll of the rib cage, head pitch/yaw/tilt, clavicles, hip lift
    a=channel([
      (37.2,3,-3,-1,1,-12,2,-.3,0),(40.8,4,-4,-1,-1,-14,3,1.5,.1),
      (43.4,5,-3,0,3,-13,3,-1,0),(46.47,4,-4,-1,1,-15,4,.3,0),
      (47.32,2,-4,-1,-5,-17,2,1.9,.33),(48.3,2.6,-5,0,-2,-19,1,.9,.07),
      (49.75,5,-5,0,4,-17,-3,-.5,0),(51.16,4,-5,0,1,-14,-3,0,0),
      (52.1,2,-5,0,-8,-16,1,3.2,.25),(52.56,2.5,-5,0,-5,-16,1,1,.05),
      (53.37,6,-4,-2,8,-14,-4,-1.3,0),(54.21,4.4,-4,-1,-1,-16,-3,1.7,.1),
      (54.63,4.1,-4,-1,-3,-15,-3,1.2,0),(55.17,7,1,4,13,1,5,1.6,-.2),
      (55.86,12,5,7,22,5,6,2,-.4),(56.4,10,3,4,21,2,4,1.1,-.3),
      (57.03,8,1,1,19,0,1,2,-.2),(58.45,10,-2,-2,21,2,0,1,-.2),
      (59.27,11,1,-3,23,-1,-1,1.5,-.2),(59.9,12,1,-3,25,-3,-2,1,-.4),
      (60.24,11,0,-2,20,-4,-1,4,-.2),(60.68,4,-6,1,3,-10,0,6,.35),
      (61.43,1,-8,2,-6,-13,2,4,.6),(61.9,5,-10,1,-10,-12,1,6,1.2),
      (62.28,8,-12,-2,-13,-11,-1,7,1.7),(62.59,7,-11,-2,-11,-12,0,5,1.3),
      (63.9,8,-10,-2,-12,-14,1,4,1.0),(64.68,9,-12,-3,-10,-12,1,6,1.1),
      (65.59,8,-10,-1,-8,-12,2,3,.5),(66.17,6,-9,0,-5,-14,3,2,.05),
      (66.66,7,-4,2,9,1,2,1,0),(67.29,11,3,3,21,3,4,2,-.3),
      (67.68,9,1,-1,19,-2,0,1,-.1),(68.52,12,0,-2,21,0,1,2,-.25),
      (69.19,12,-1,-3,23,2,1,1,-.4),(69.49,11,0,-3,22,2,0,3,-.2),
      (70.19,12,0,-1,23,-1,0,3,-.3),(70.32,10,-2,0,15,-4,-1,5,.2),
      (70.84,2,-8,1,-6,-13,-2,7,1.1),(71.23,10,-10,-3,-12,-12,-2,8,2.1),
      (71.58,8,-9,-3,-10,-11,-2,5,1.7),(72.13,7,-8,-1,-7,-14,-2,3,.8),
      (72.48,11,-5,1,4,-9,-4,2,.1),(73.13,13,0,1,13,0,-6,.9,-.3),
      (73.93,12,-2,1,16,0,-3,-1,-.5),(74.71,11,-5,-1,4,-9,-3,1,-.35),
      (75.52,13,-5,0,7,-12,1,1,-.4),(76.65,11,-4,0,0,-15,-2,3,-.1),
      (77.25,9,-4,-1,-5,-17,-3,6,.25),(77.92,8,-5,-1,-6,-16,-3,3,.25),
      (78.64,10,-5,-2,2,-15,1,3,-.1),(79.44,12,-3,1,7,-11,2,3,.05),
      (80.07,15,-3,1,11,-8,-2,5,.4),(80.63,17,-2,2,16,-6,-1,5,.75),
      (81.25,19,-1,2,22,-4,-4,7,1.4),(81.66,18,-1,0,21,-5,-1,8,1.85),
      (81.91,15,-3,-1,11,-10,0,9,2.5),(82.19,6,-6,-3,-14,-16,-2,9,4.6),
      (82.44,5,-7,-2,-16,-15,-2,8,4.9),(82.84,7,-6,-2,-12,-15,-1,7,4.1),
      (83.32,8,-5,-2,-15,-18,1,7,4.25),(83.83,7,-6,-2,-14,-18,1,7,3.9),
      (84.25,7,-7,-1,-11,-18,1,5,3.55),(84.74,4,-5,0,-10,-16,2,4,2.3),
      (85.16,1,-3,1,-7,-18,4,2,1.9),(85.55,-1,-2,2,-5,-19,5,1,1.25),
      (86.12,-3,-1,1,-4,-16,3,1,.4),(86.61,0,0,0,5,-5,2,3,.1),
      (87.13,2,0,-1,2,-4,-1,2,.1),(87.81,1,-1,-1,-5,-9,-3,1,0),
      (88.31,1,-2,-1,-7,-13,-4,1,.1),(89.19,.7,-3,0,-9,-14,-2,1.2,.2),
      (90.62,1,-2,0,-6,-15,-2,.4,.15)])
    p,y,r,h,hy,tilt,clav,lift=a
    stress=window(54.6,55.3,74,75)+window(76.3,79.1,84.2,85.3)
    br=.37*wave(.292,.17)+.16*wave(.459,.49)+stress*(.3*wave(.81,.17)+.24*wave(1.23))
    shiver=window(76.7,79.4,83.5,84.9)*(.19*wave(6.85)+.09*wave(8.8))
    R=np.broadcast_to(np.eye(3),(N,58,3,3)).copy()
    R[:,1]=euler(.104*p,.08*y,.18*r)
    R[:,2]=euler(.406*p,.37*y,.42*r)
    R[:,3]=euler(.49*p+br,.55*y,.40*r+shiver)
    R[:,4]=euler(h*.31+br*.24,hy*.24,tilt*.24)
    R[:,5]=euler(h*.69+shiver+br*.28,hy*.76,tilt*.76+.33*br)
    flag=window(60.63,62.17,65.51,66.94)+window(70.35,71.14,71.82,72.95)
    for j,s in [(6,1),(13,-1)]:
        R[:,j]=euler(clav+br*.8+shiver+s*flag*5.4,0,0)
    loc=vec(np.zeros(N),0,lift+.065*br)
    return R,loc
def text_state():
    page=dict(np.load(HERE/'paper.npz'))
    t1=curve((57.1,0),(57.36,.112),(58.14,.404),(58.91,.681),(59.12,.71),
             (59.62,.877),(59.88,.95),(59.95,.961),(60.06,1.))
    t2=curve((67.84,0),(67.99,.055),(68.24,.186),(68.98,.56),(69.23,.684),(69.32,.694),
             (69.43,.698),(69.76,.816),(69.96,.887),(70.20,1.))
    sheet=np.where(t<67.43,1,2)
    write=np.where(sheet==1,t1,t2).astype('f4')
    nib=np.zeros((N,3))
    first=np.zeros(N,'i4');last=np.zeros_like(first)
    airborne=np.zeros(N,bool)
    for i in [1,2]:
        data=page['stroke'+str(i)]
        select=sheet==i
        x=write[select]
        j=np.clip(np.searchsorted(data[:,0],x,side='right')-1,0,len(data)-1)
        k=np.minimum(j+1,len(data)-1)
        u=(x-data[j,0])/np.maximum(1e-7,data[k,0]-data[j,0])
        lifted=data[j,4]!=data[k,4]
        airborne[select]=lifted
        nib[select,0]=np.interp(x,data[:,0],data[:,2])
        nib[select,2]=np.interp(x,data[:,0],data[:,3])
        nib[select,1]=-.194-lifted*.28*np.sin(np.pi*u)
        first[select]=data[0,1]
        last[select]=data[j,1]
    return nib,first,last,sheet,write,airborne

def paper_track():
    # The backing turns over at the cut. Keep the exact same contact frame in the hand.
    A=lambda a:euler(0,0,180)@euler(a-90,0,0)
    F=lambda yaw,pitch,bank:euler(pitch,bank,yaw)@euler(0,0,180)
    R=sweep([(55.9,A(6)),(56.81,A(23)),(58.91,A(27)),(60.06,A(30)),
        (60.51,A(48)),(61.06,A(72)),(61.64,F(37,12,-11)),(62.24,F(57,-6,-5)),
        (62.53,F(54,-4,-2)),(64.15,F(52,-7,-3)),(64.65,F(57,-3,-7)),
        (65.89,F(49,3,3)),(66.37,F(39,10,5)),(66.99,A(68)),(67.36,A(19)),
        (67.69,A(30)),(68.02,A(23)),(70.2,A(28)),(70.44,A(62)),(70.87,F(46,6,-6)),
        (71.23,F(60,-10,-4)),(71.68,F(56,-6,-2)),(72.11,F(51,1,3)),(72.80,F(39,23,12)),
        (73.48,F(19,-52,6))])
    held=window(55.92,56.62,73.0,73.44)
    shake=window(62.16,62.23,65.86,66.36)+window(70.83,71.17,72.24,72.38)
    R=R@euler(held*.37*wave(2.1)+.56*shake*wave(6.48),.38*held*wave(.54)+.91*shake*wave(4.1),.74*shake*wave(2.3))
    center=vector((55.9,-.8,-27.5,102.0),(56.8,-.8,-28.,107.),(58.6,-.5,-28.4,106.5),
        (60.07,-.6,-28.2,106.3),(60.57,1.1,-30.9,114.),(61.07,.7,-32.7,119.8),
        (61.54,-.4,-39,124.9),(61.88,-2.9,-47,128.6),(62.26,-5.7,-59.9,137.45),
        (62.55,-4.3,-58.6,135.85),(63.18,-4.8,-58.7,135.18),(64.11,-5.1,-58.13,133.6),
        (64.57,-5.91,-60.5,137.76),(64.93,-5.33,-59.62,136.1),(65.69,-4.82,-57.4,133.73),
        (66.17,-3.8,-53.6,129.68),(66.55,-.59,-43,119.2),(67.08,.31,-30.5,108.28),
        (67.41,-.67,-28.3,105.85),(67.76,-1,-28.5,107.33),(69.15,-.9,-28.34,106.64),
        (70.22,-.71,-28.25,107.26),(70.53,.57,-32.82,119.46),(70.84,-.95,-44.9,128.91),
        (71.26,-5.61,-62.3,140.59),(71.61,-5.2,-60.77,138.58),(72.08,-5.,-58.5,135.5),
        (72.39,-2.8,-50.25,125.7),(72.86,1.65,-34.6,109.9),(73.45,4.84,-25.7,98.35))
    center+=vec(.12*held*wave(.87)+.045*shake*wave(6.),.14*held*wave(.67),.10*held*wave(.91)+.098*shake*wave(5.83))
    reach=window(61.47,62.24,65.4,66.58)+.45*window(70.63,71.24,71.82,72.44)
    center+=vec(-.46*reach,-3.60*reach,1.59*reach)
    paper0=tx(R,center)
    face=(t>=61.29)&(t<66.77)|(t>=70.68)
    page=tx(R@euler(0,0,np.where(face,180,0)),center)
    left=R@grip_to_paper.T
    wrist=xform(paper0,pinch)-mul(left,edge)
    return paper0,page,tx(left,wrist)
def marker(page,nib):
    # Hand orientation tracks the page. The rest-space index and thumb straddle the barrel.
    hbase=basis(np.array([-.28,.89,.37]),np.array([-.865,0,.5]))@basis(nib_axis,[0,1,0]).T
    nib=nib.copy()
    nib[(t>66.35)&(t<67.43)]=nib[np.searchsorted(t,67.5)]
    plane=page[:,:3,:3]
    lift=curve((56.54,3.38),(57.06,.0),(60.07,.0),(60.33,3.2),
                 (67.45,2.5),(67.82,0),(70.2,0),(70.37,3.6))
    point=nib.copy()
    point[:,1]-=lift
    R=plane@euler(.91*wave(2.81)+.20*nib[:,2],1.39*wave(1.73),1.48*wave(1.48))@hbase
    # Let the fingers steer short strokes. Keep the nib stationary in page
    # coordinates while reducing high-frequency motion at the wrist.
    target=xform(page,point)
    armvec=mul(R,nib_local)
    raw=target-armvec
    wanted=target-gaussian_filter1d(raw,3.45,axis=0)
    ax=np.cross(armvec,wanted)
    turns=np.arctan2(norm(ax),np.sum(armvec*wanted,axis=1))
    R=Rot.from_rotvec(unit(ax)*np.minimum(.30,turns*.73)[:,None]).as_matrix()@R
    center=target-mul(R,nib_local)
    # Physical pick-up. The pen lies on the far right corner of the bed tray.
    pickR=basis([.91,-.38,-.04],np.cross([.1,.1,-1.],[.91,-.38,-.04]))
    pick_axis=pickR@nib_axis
    delta=Rot.align_vectors([unit(pick_axis*[1.,1.,0])],[pick_axis])[0].as_matrix()
    pickR=delta@pickR
    pick=np.array([-18.,-26.,103.3])-pickR@pen_base
    idleR=basis([1.,-.58,-.25],[-.1,-.8,-.5])
    liftR=basis([1.,-.56,.4],[-.1,-.8,-.6])
    free=sweep([(56.08,pickR),(56.57,liftR),(60.27,liftR),(61.21,idleR),
       (62.7,idleR),(65.7,idleR),(66.67,liftR),(67.53,liftR),(70.38,liftR),
       (71.24,idleR),(72.48,idleR),(73.24,pickR)])
    freehand=vector((56.08,*pick),(56.63,-17,-23.5,114.86),(60.09,-12,-19.8,115.56),
       (60.59,-13.6,-17.4,119.3),(61.16,-14.8,-18.9,112.8),(62.42,-14.2,-20.7,106.98),
       (64.83,-14.4,-19.84,105.6),(65.95,-14,-20.83,108.63),(66.61,-16.21,-23.97,116.81),
       (67.69,-13.71,-24.45,116.5),(70.17,-14.41,-20.77,114.74),(70.66,-14.82,-18.96,119.3),
       (71.29,-15.43,-20.75,107.9),(72.31,-15.36,-22.93,105.27),(73.24,*pick))
    w1=window(56.47,56.99,60.14,60.48)
    w2=window(67.30,67.67,70.20,70.38)
    w=w1+w2
    right=tx(mix(free,R,w),blend(freehand,center,w))
    pen=right@pen_local
    return pen,right
def target_pose(R,loc,page,left,pen,right):
    G=fk(R,loc)
    stage=window(54.77,55.54,73.44,74.42)
    marker=window(54.82,56.03,73.24,74.32)
    touch=seg(85.81,87.39)
    tight=curve((73.47,0),(74.39,.53),(75.06,.43),(75.74,.81),(76.18,.995),(77.22,.70),(78.67,.79),
       (79.63,.85),(80.42,1.),(81.72,.96),(82.35,.81),(83.3,.92),(84.56,.52),(85.77,.22),(87.37,.13))
    wrist=[];axes=[];pole=[];fing=[]
    for side,s in [('L',1),('R',-1)]:
        wrist0=vector((37.2,8.4,-19.75,99.17),(41.94,8.15,-19.68,99.26),
          (46.46,8.03,-19.89,99.26),(47.41,9.10,-20.63,101.16),(49.88,8.48,-20.13,99.30),
          (52.01,8.52,-20.49,99.88),(53.17,8.36,-20.57,99.61),(54.55,8.75,-20.51,100.03),
          (55.41,13.87,-21.47,108.18),(73.88,13.66,-23.2,105.8),(74.65,8.83,-21.,98.5),
          (76.36,8.21,-21.47,97.75),(78.31,8.58,-22.32,97.4),(79.62,8.36,-23.56,97.68),
          (80.7,8.51,-23.47,97.25),(81.7,8.35,-23.85,97.04),(82.4,8.26,-24.1,97.55),
          (84.45,8.72,-23.9,97.47),(85.63,9.43,-22.32,98.8),(86.93,11.4,-20.48,100.36),
          (90.62,9.26,-20.08,99.38))
        wrist0[:,0]=s*wrist0[:,0]+.17*wave(.39,s)
        wrist0[:,2]+=s*.68+wave(.53,s)*.085
        wrist0[:,1]+=s*.75+.12*wave(.38,s)
        anticipate=window(46.58,47.72,48.26,50.19)
        if side=='R':
            wrist0+=vec(-2.7*anticipate,-6*anticipate,5.85*anticipate)
        point=vec(-s*(.54-.25*tight),-.87+.08*wave(.32,s),-.28-.18*tight+.26*anticipate)
        restrot=basis(point,np.cross(np.array([0.,.07,s]),point))
        prop,w=(left,stage) if s>0 else (right,marker)
        target=blend(wrist0,prop[:,:3,3],w)
        target[:,2]+=6.3*w*(1-w)
        if s==1:
            target-=page[:,:3,0]*window(54.71,55.19,55.61,56.09)[:,None]*8.15
        else:
            target[:,0]-=5.37*window(54.7,55.17,55.31,55.89)
        armrot=mix(restrot,prop[:,:3,:3],w)
        if s==1:
            throat_tip=xform(G[:,4],[.21,-2.01,137.2])
            throat_wrist=xform(G[:,3],[1.9,-14.16,128.65])
            target=blend(target,throat_wrist,touch)
            target+=vec(19*touch*(1-touch),-8*touch*(1-touch),0)
            # Match the wrist frame to the actual terminal index phalanx.
            local=xform(Mi[9],T[32])
            dest=throat_tip-throat_wrist
            handrot=basis(dest,np.broadcast_to([-.75,-.25,.2],dest.shape))@basis(local,[0.,0.,1.]).T
            armrot=mix(armrot,handrot,touch)
        q=blend(np.broadcast_to(GRIPS['soft'],(N,5,3)),GRIPS['fist'],tight)
        f0=window(54.3,55.11,55.72,56.15)
        q=blend(q,GRIPS['reach'],f0)
        lock=window(55.11,55.58,73.46,73.88) if s==1 else window(55.79,56.12,73.19,73.57)
        q=blend(q,GRIPS['pinch' if s>0 else 'write'],lock)
        if s==1:q=blend(q,GRIPS['touch'],seg(85.61,87.20))
        f=fingers(side,q)
        k=27 if s==1 else 43
        R[:,k:k+15]=f[:,k:k+15]
        # Anatomical elbow pole, kept outside the torso and in front of the bed.
        lift=window(60.64,61.83,66.26,67.44)+window(70.32,71.,72.45,73.25)
        po=vec(s*(.98-.57*lift),-.12-.02*wave(.67),-1.07+0*t)
        if s==1:
            po[:,0]+=.44*window(54.98,55.38,55.99,56.38)
        if s==1:po=blend(po,np.array([.91,-.88,-.84]),touch)
        wrist.append(target);axes.append(armrot);pole.append(po)
    return wrist,axes,pole
def limbs(R,loc,wrist,axes,pole):
    G=fk(R,loc)
    stats=[]
    for n,U in enumerate((7,14)):
        F,H=U+1,U+2
        shoulder=xform(G[:,U],M[U,:3,3])
        a=norm(T[U]-M[U,:3,3]);b=norm(T[F]-M[F,:3,3])
        vec0=wrist[n]-shoulder;d=unit(vec0);l=norm(vec0)
        h=np.clip(l,abs(a-b)+.1,a+b-.2)
        goal=shoulder+h[:,None]*d
        reach=(a*a-b*b+h*h)/(2*h)
        axis=unit(pole[n]-np.sum(d*pole[n],axis=1)[:,None]*d)
        E=shoulder+d*reach[:,None]+axis*(np.sqrt(np.maximum(0,a*a-reach**2)))[:,None]
        u=unit(E-shoulder);v=unit(goal-E)
        x=unit(np.cross(v,u))
        Urot=np.stack([x,u,np.cross(x,u)],-1)
        Frot=np.stack([x,v,np.cross(x,v)],-1)
        # Distribute wrist pronation along the forearm.
        hr=axes[n]
        hx=hr[:,:,0]
        xn=unit(hx-np.sum(hx*v,axis=1)[:,None]*v)
        roll=np.unwrap(np.arctan2(np.sum(np.cross(x,xn)*v,axis=1),np.sum(x*xn,axis=1)))
        roll-=np.round(np.median(roll)/(2*np.pi))*2*np.pi
        twist=np.clip(roll,-1.33,1.33)*.65
        Frot=Frot@euler(0,np.degrees(twist),0)
        parent=G[:,U-1,:3,:3]
        for j,A in [(U,Urot),(F,Frot),(H,hr)]:
            R[:,j]=np.swapaxes(parent@M[j,:3,:3],1,2)@A
            parent=A@Mi[j,:3,:3]
        stats.append(np.stack([l,norm(goal-wrist[n]),np.degrees(np.arccos(np.clip(np.sum(hr[:,:,1]*v,axis=1),-1,1)))],-1))
    return np.array(stats)

def vocal():
    return curve((46.9,0),(47.22,.135),(47.41,.03),(47.53,.165),(47.94,.03),(48.4,0),
           (51.41,0),(51.84,.18),(52.17,.26),(52.39,.05),(52.59,.13),(52.91,.0),
           (53.7,0),(54.04,.19),(54.3,.11),(54.45,.2),(54.71,0),
           (60.27,0),(61.1,.14),(61.41,.07),(62.17,.21),(62.86,.14),(63.43,.08),(64.2,.035),
           (64.62,.18),(65.51,.02),(66.52,0),(70.35,0),(70.63,.19),(71.31,.29),(71.88,.18),
           (72.41,.09),(73.4,0),(76.61,0),(77.25,.24),(77.49,.16),(77.91,.04),
           (78.84,.015),(79.93,.05),(80.88,.035),(81.29,.14),(81.77,.32),(81.93,.52),
           (82.15,.9),(82.36,1.),(82.58,.54),(82.71,.77),(82.91,.37),(83.09,.93),(83.31,.51),
           (83.49,.72),(83.67,1.),(84.08,.77),(84.23,.38),(84.49,.085),(84.81,.017),
           (85.39,.17),(86.28,.24),(86.73,.08),(87.26,.15),(88.08,.11),(89.21,.125),(90.51,.01))
def export():
    R,loc=global_breath()
    nib,first,last,sheet,write,air=text_state()
    paper,paper_view,left=paper_track()
    pen,right=marker(paper,nib)
    wrist,axes,pole=target_pose(R,loc,paper,left,pen,right)
    stats=limbs(R,loc,wrist,axes,pole)
    G=fk(R,loc)
    for label,k in [('L',0),('R',1)]:
        for tag,a,b in [('all',37.2,90.62),('grab',55,57.1),('write',57.1,60.1),('flag',60.4,66.2),
           ('second',67.83,70.2),('secondflag',70.34,72.42),('clench',74.34,85.),('throat',86.54,90.62)]:
            ok=(t>=a)&(t<=b)
            print(label,tag,'max',stats[k,ok].max(0).round(3),'worst',t[ok][stats[k,ok].argmax(0)].round(3))
    valid=(t>=55.19)&(t<73.46)
    pv=(t>=55.19)&(t<73.29)
    first=np.where(valid,first,0)
    last=np.where(valid,last,0)
    sheet=np.where(valid,sheet,0)
    write=np.where(valid,write,0.)
    drawing=(~air)&(((t>=57.1)&(t<60.07))|((t>=67.84)&(t<70.21)))
    quat=Rot.from_matrix(R.reshape(-1,3,3)).as_quat().reshape(N,58,4)[:,:,[3,0,1,2]]
    sign=np.r_[np.ones((1,58)),np.sign(np.sum(quat[1:]*quat[:-1],axis=2))]
    quat*=np.cumprod(np.where(sign==0,1,sign),axis=0)[...,None]
    focus=np.stack([xform(G[:,5],[0,-7.9,143.5]),xform(G[:,4],[0,-1.6,137.05]),paper[:,:3,3],
                    pen[:,:3,3],xform(G[:,9],T[9]),xform(G[:,16],T[16]),xform(G[:,5],[0,-4,150])],axis=1)
    # First take and the later recollection share the same pose samples.
    out=dict(q=quat,loc=loc,paper=paper,paper_view=paper_view,pen=pen,show_paper=valid,show_pen=pv,write=write,sheet=sheet.astype('i4'),
             ink_first=first,ink_end=last,drawing=drawing,jaw=vocal(),focus=focus,source_time=t)
    ind=np.clip(np.arange(total)-start,0,N-1)
    recall=(np.arange(total)>=round(264.63*fps))&(np.arange(total)<round(269.9*fps))
    ind[recall]=np.rint(np.linspace(85.55,90.49,recall.sum())*60).astype(int)-start
    for k,v in out.items():
        assert np.isfinite(v).all(),k
        if v.dtype.kind=='f':v=v.astype('f4')
        out[k]=v[ind]
    out.update(focus_names=np.array(['mouth','throat','page','nib','hand.L','hand.R','eyes']),fps=np.int32(fps))
    np.savez_compressed(HERE/'working.npz',**out)
    (HERE/'working.npz').replace(HERE/'Q.npz')
    print('saved',out['q'].shape)
if __name__=='__main__':export()
