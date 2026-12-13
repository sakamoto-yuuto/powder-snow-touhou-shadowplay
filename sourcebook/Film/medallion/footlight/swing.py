"""Continuous ACCAD walk, matched to G's leg length, camera and a fixed final mark."""
from motion import *
from scipy.ndimage import maximum_filter1d
from scipy.integrate import cumulative_trapezoid
from scipy.spatial import ConvexHull
def ramp(t,a,b):
    z=np.clip((t-a)/(b-a),0.,1.)
    return z*z*z*(10.-15.*z+6.*z*z)
def window(a,b,c,d,t=T):return ramp(t,a,b)*(1-ramp(t,c,d))
def pulse(t,mid,width):
    return (1.-np.clip((t-mid)/width,-1.,1.)**2)**3
def smooth(a,s=1.5):return gf(a,s,axis=0,mode='nearest')
def timecurve(t,keys,vals,blur=1.1):
    return smooth(PchipInterpolator(keys,vals,axis=0)(np.clip(t,keys[0],keys[-1])),blur)
def stations():
    # Contact schedule, world ankle XY, shoe heading, corresponding frames of the recorded step.
    lines=[
       (413.55,414.06,203.,11.86,-2.,108,137),
       (414.172,414.605,179.,3.38,1.,139,182),
       (414.700,415.13,153.,12.01,0.,184,216),
       (415.225,415.69,126.,3.31,1.5,219,257),
       (415.785,416.24,99.,11.29,2.,258,295),
       (416.345,416.80,73.,.67,3.9,296,331),
       (416.902,417.36,46.,7.71,5.,332,368),
       (417.495,418.025,24.,-5.3,1.,370,404),
       (418.380,418.91,31.,5.7,3.,207,234)]
    current=np.array([[221.,1.8,-1.],[238.,12.,1.]])
    seq=[]
    for i,(a,b,x,y,yaw,l,r) in enumerate(lines):
        j=(i+1)%2
        rec='walk' if i!=8 else 'arrive';key='.L' if j==0 or i==8 else '.R'
        ev=SimpleNamespace(i=i,j=j,start=a,land=b,D=b-a,A=current[j].copy(),B=np.array([x,y,yaw]),C=current[1-j].copy(),
                           l=l,r=r,source=rec,key=key)
        seq.append(ev);current[j]=ev.B
    return seq
@lru_cache(None)
def surface(j):
    d=geo();k=(12,19)[j];sign='LR'[j]
    i=list(d['mesh_names']).index('G · Slip-on · sole.'+sign)
    sl=slice(*d['vert_offsets'][i:i+2])
    p=d['verts'][sl].astype(float)-human().H[k]
    assert np.all(d['ids'][sl][d['weights'][sl]>.001]==k)
    hull=p[ConvexHull(p).vertices]
    yz=hull[ConvexHull(hull[:,1:]).vertices,1:]
    angles=np.linspace(-25.,55.,2401)
    h=-(yz@rx(angles)[:,2,1:].T).min(0)
    shift=-cumulative_trapezoid(h,np.deg2rad(angles),initial=0)
    shift-=np.interp(0.,angles,shift)
    return SimpleNamespace(hull=hull,yz=yz,angles=angles,shift=shift,neutral=-p[:,2].min())
def remap(v,n=201):
    return PchipInterpolator(np.linspace(0,1,len(v)),v,axis=0)(np.linspace(0,1,n))
def swing(e):
    d=state(e.source);j=e.j;i=e.i;ss=surface(j)
    pre=.182 if i==0 or i==8 else .227
    post=.148 if i<7 else .117
    ix=slice(ind(e.start-pre)-4,ind(e.land+post)+4);tt=T[ix]
    f=np.clip((tt-e.start)/e.D,0.,1.)
    u=np.linspace(0.,1.,201);sl=slice(e.l,e.r+1)
    S=d.ankle[e.key][sl]
    mov=np.maximum.accumulate(np.clip((S[0,1]-S[:,1])/(S[0,1]-S[-1,1]),0.,1.))
    progress=smooth(remap(mov),2.0)
    def get(value,arg=f):return np.interp(arg,u,value)
    pad=.081 if i!=8 else .103;v=np.clip((f-pad)/(1.-2.*pad),0.,1.)
    vraw=get(progress,v)
    blendphase=window(.0,.23,.76,1.,v)
    travel=v*v*(3.-2.*v)+(vraw-v*v*(3.-2.*v))*blendphase*.69
    travel+=window(.07,.24,.76,.93,f)*(smooth(travel,1.73)-travel)
    yaw=e.A[2]+(e.B[2]-e.A[2])*(v*v*(3.-2.*v))
    xy=e.A[:2]+travel[:,None]*(e.B[:2]-e.A[:2])
    # A small outward path around the planted shoe, following the recorded circumduction.
    lateral=remap(S[:,0]-np.linspace(S[0,0],S[-1,0],len(S)))
    side=(-1 if j==0 else 1)
    xy[:,1]+=(side*.86-.22*get(lateral,v))*np.sin(np.pi*travel)**2
    # Measure the timing and magnitude before adapting the push to the rigid sole.
    curve=remap(d.pitch[e.key][sl])
    knee=remap(d.knee[e.key][sl])
    peak=float(np.clip(.58*curve.max(),24.,30.))
    if i==0:peak=15.3
    if i==7:peak=24.
    if i==8:peak=11.
    tip=(8.6 if i not in (0,7,8) else 6.4 if i!=8 else 1.7)
    push=peak*(.43 if i==0 else .665 if i<7 else .5)
    angles=timecurve(tt,[e.start-pre,e.start-.09,e.start,e.start+.185*e.D,e.start+.38*e.D,e.start+.615*e.D,e.start+.826*e.D,e.land,e.land+post],
               [0.,push*.38,push,peak,peak*.764,peak*.073,-tip*1.14,-tip,0.],.91)
    actual=get(curve)*peak/max(1.,curve.max())
    pitch=angles+window(.015,.19,.72,.957,f)*(actual-angles)*(.39 if i!=8 else .27)
    pitch*=window(e.start-pre,e.start-pre+.105,e.land+post-.04,e.land+post,tt)
    settling=-tip*(1-ramp(tt,e.land-.043,e.land+post))
    pitch+=ramp(tt,e.land-.091,e.land-.019)*(settling-pitch)
    pitch=smooth(pitch,.72)
    pitch*=window(e.start-pre,e.start-pre+.056,e.land+post-.052,e.land+post,tt)
    theta=rz(-90.+yaw)
    roll=np.interp(pitch,ss.angles,ss.shift)
    xy+=theta[:,:2,1]*roll[:,None]
    # A planted toe turns into a flying heel, with the captured vertical swing delayed from the ankle rise.
    measured_z=remap(d.floor[sl,0 if e.key=='.L' else 1])
    lift0=get(measured_z)/measured_z.max()
    target=2.75 if i not in (0,7,8) else 2.24 if i==0 else 2.20 if i==7 else 1.47
    height=np.sin(np.pi*(f-.019*np.sin(np.pi*f)))**1.63
    arc=smooth(target*(height+.39*window(.0,.17,.78,1.,f)*(lift0-height)),.68)
    floor=-(rx(pitch)[:,2,1:]@ss.yz.T).min(1)
    # In the air no corner of the sole is a pivot. Round the ankle track through
    # the heel / toe switch instead of passing the support-function cusp into the knees.
    air=window(.028,.205,.735,.969,f)
    center=floor+arc
    arc+=air*(smooth(center,2.09)-center)
    arc=np.maximum(0,arc)
    R=theta@rx(pitch)
    return SimpleNamespace(ix=ix,pos=np.column_stack([xy,floor+arc]),R=R,pitch=pitch,gap=arc,knee=get(knee),phase=f)
def footprints(seq):
    x=np.empty((N,2,3));r=np.empty((N,2,3,3));gap=np.zeros((N,2));pitch=gap.copy()
    for j,(x0,y0,yaw) in enumerate([(221.,1.8,-1.),(238.,12.,1.)]):
        x[:,j]=[x0,y0,surface(j).neutral];r[:,j]=rz(-90.+yaw)
    for e in seq:
        s=swing(e);j=e.j;ix=s.ix
        x[ix,j]=s.pos;x[ix.stop:,j]=s.pos[-1]
        r[ix,j]=s.R;r[ix.stop:,j]=s.R[-1]
        pitch[ix,j]=s.pitch;gap[ix,j]=s.gap
    return x,r,gap,pitch
def landmarks(seq):
    d=state('walk')
    anchors=[413.13,413.55]+[v.land for v in seq[:-1]]+[418.71]
    frames=[77,108]+[v.r for v in seq[:-1]]+[437]
    refs=PchipInterpolator(anchors,frames)(np.clip(T,anchors[0],anchors[-1]))
    def convert(u):return CubicSpline(np.arange(len(u)),u,axis=0)(refs)
    scale=sum(human().length[[10,11]])/d.leg
    hip=convert(d.hip)
    vel=convert(d.hip[:,1]-smooth(d.hip[:,1],15.))*scale
    lateral=convert(d.hip[:,0]-smooth(d.hip[:,0],26.))*scale
    height=convert(d.hip[:,2]-smooth(d.hip[:,2],23.))*scale
    local=convert(fk.rotvec(d.r['pelvis']))
    return SimpleNamespace(lateral=lateral,vertical=height,hip=hip,turn=local,velocity=vel,refs=refs)
if __name__=='__main__':
    log(f'PID {os.getpid()} python swing.py，拟合九个接触的滚动与原始动捕时钟。')
    seq=stations();x,r,z,a=footprints(seq);u=landmarks(seq)
    for e in seq:
        print('LR'[e.j],e.start,e.land,e.B.round(2),'hip',u.hip[ind(e.land)].round(2),'peak gap',z[ind(e.start):ind(e.land),e.j].max().round(2))
    log('swing.py 鞋滚动和接触求解完成，下一步拟合 G 身体和髋膝姿势。')
