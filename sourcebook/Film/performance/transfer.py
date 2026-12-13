"""Convert selected capture windows to a common 60 Hz body motion, independent of any set or edit."""
from capture_src import *
from scipy.interpolate import CubicSpline
from types import SimpleNamespace
from functools import lru_cache
RATE=60
WINDOWS={
 'pirouette':('05_11',0,4.9,'侧踏后连续双转，右臂扬至斜上'),
 'arabesque':('05_07',2.1,9.85,'小跳、单足后抬、偏轴回旋后定点'),
 'jete':('05_19',.55,6.5,'交叉步起跳，空中绕转，双臂高举后放下'),
 'unfurl':('05_02',2.65,8.8,'换臂划弧、原地转身后舒展'),
 'fold':('49_13',.85,4.35,'单足重心，双臂从高位收回，躬身垂首'),
 'balance':('49_18',.8,5.85,'从高位徐徐平展双臂，右膝提起'),
 'leap':('49_04',.1,2.05,'助跑，轻跃展臂，单足落地'),
 'reach':('15_07',13.65,16.55,'两臂前上伸展，踮脚，落回脚跟'),
 'pickup':('137_22',3.75,10.8,'小步前移，右手俯身拾取，再捧至胸口'),
 'kneel':('23_03',0,5.8,'右手前探，单膝跪下，再起身'),
 'tears':('80_46',.7,7.95,'双手靠近下颌，低头掩面'),
 'orbit_a':('20_09',0,5.4,'双人环舞 A，跳步绕圈'),
 'orbit_b':('21_09',0,5.4,'双人环舞 B，跳步绕圈'),
 'pivot_a':('20_10',.55,4.25,'双人同心转 A，右手牵引，左臂打开'),
 'pivot_b':('21_10',.55,4.25,'双人同心转 B，右手牵引，左臂打开'),
 'walk':('B03',.15,7.45,'自然连续直行'),
 'arrive':('B02',0,4.85,'走近后合足停下'),
 'retreat':('B08',2.6,9.7,'退步后停顿，再向前走'),
 'about':('B15',2.6,9.7,'行进间转身折返'),
 'pursue':('C05',.55,5.1,'由站立起步，迈步加速成跑'),
 'halt':('C02',0,3.1,'急跑后刹步，身体回稳'),
 'look':('A04',6.65,13.8,'女性回首、低头，再抬起'),
 'stride':('MB3',.15,5.95,'男性平速直行，自然摆臂'),
 'settle':('MB2',1.7,7.45,'男性减速，合步停住'),
 'turnback':('MB15',1.95,8.8,'男性步行中转身折返'),
 'glance':('MA4',9.45,12.1,'男性低头后向左回望，转回正面'),
 'pockets':('PFW',100.5,103.9,'双手揣兜、微低头慢行'),
 'pocket_turn':('PFW',75.5,80.5,'双手揣兜、低头走弧线'),
 'pocket_idle':('PID',5.1,11.45,'手移向口袋，换重心停步低头'),
 'slowstop':('16_33',0,2.35,'缓行收步，视线下垂'),
 'jog':('16_36',.05,1.55,'轻跑直行'),
 'jogstop':('104_09',0,2.85,'小跑减速，落步停稳'),
 'touch':('23_04',.05,3.85,'走近，右臂前伸，手停在对方肩旁'),
 'downcast':('111_14',.7,8.9,'垂首慢行，落肩转向'),
 'medal_throw':('111_33',5,7.82,'右手空掷。CMU 动捕与手工关键姿态'),
 'medal_memory':('111_33',4.79,7.46,'退步、开步、举手、挥出。CMU 动捕与手工关键姿态'),
}
def rx(d):return euler('x',d)
def ry(d):return euler('y',d)
def rz(d):return euler('z',d)
def mix(a,b,t):
    return a+(b-a)*np.asarray(t)[...,None]
def ramp(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def cliprot(m,degrees,amount=1):
    v=Rot.from_matrix(m).as_rotvec()*amount
    q=np.deg2rad(degrees)
    return Rot.from_rotvec(v*np.minimum(1,q/np.maximum(1e-8,norm(v)))[...,None]).as_matrix()
def blendrot(a,b,t):
    v=Rot.from_matrix(tr(a)@b).as_rotvec()
    return a@Rot.from_rotvec(v*np.asarray(t)[...,None]).as_matrix()
def yaw(r):
    return np.unwrap(np.arctan2(r[:,1,0],r[:,0,0]))*180/np.pi
def normalize(slug):
    code,t0,t1,desc=WINDOWS[slug]
    r,hip,leg,fps,p=read(code)
    time=np.arange(len(hip))/fps
    assert time[-1]+.001>=t1 and t0>=0
    grid=np.arange(round(t0*RATE),round(t1*RATE)+1)/RATE
    if slug.startswith('medal_'):
        from release import timing
        clock,grid=timing(slug)
    else:clock=grid-grid[0]
    bvh='_' not in code
    run=slug in ('pursue','halt','leap','orbit_a','orbit_b','jog','jogstop')
    fast=run or code.startswith(('05','20','21')) or slug.startswith('medal_')
    def take(x,width):
        return CubicSpline(time,smooth(x,width*fps),axis=0)(grid)
    for name,x in r.items():
        width=(.029 if fast else .042)
        if name.startswith(('wrist','hand')):width=.067 if fast else .093
        if name.startswith('foot'):width=.047 if fast else .063
        if name.startswith(('thigh','shin','pelvis')):width=.021 if fast else .035
        if name.startswith(('upper_arm','forearm')):width=.037 if fast else .05
        r[name]=matclean(take(x,width),0)
    hip=take(hip,.019 if fast else .03)
    shift=yaw(r['chest'])[:8].mean()
    if slug in ['walk','arrive','retreat','about','pursue','halt','leap','jog','jogstop','stride','settle','turnback','slowstop','pockets']:
        dv=hip[min(len(hip)-1,round(dict(about=1.9,retreat=2.3,halt=1,turnback=1.6,jogstop=1.35).get(slug,3.3)*RATE))]-hip[0]
        if slug=='retreat':dv=-dv
        shift=np.degrees(np.arctan2(dv[0],-dv[1]))
    view=rz(-shift)
    hip=hip@view.T
    for name in r:r[name]=view@r[name]
    ankle={}
    for side,tag in [('L','Left'),('R','Right')]:
        pt=tag+'Foot' if bvh else side.lower()+'tibia'
        ankle['.'+side]=take(p[pt],.023 if fast else .036)@view.T
    return SimpleNamespace(name=slug,code=code,bvh=bvh,hip=hip,ankle=ankle,r=r,leg=leg,fast=fast,run=run,shift=shift,t=clock,source_time=grid,description=desc)

@lru_cache
def rig(tag):
    a=np.load(P.parent/'rig'/(tag+'.rest.npz'))
    names=list(map(str,a['bone_names']))
    R=Rot.from_matrix(a['rest'][:,:3,:3].astype(float)).as_matrix()
    h=a['rest'][:,:3,3].astype(float)
    t=a['tails'].astype(float)
    parents=a['parents']
    return SimpleNamespace(names=names,tag=tag,R=dict(zip(names,R)),parent={b:names[i] for b,i in zip(names,parents)},
        h=dict(zip(names,h)),d=dict(zip(names,t-h)),parents=parents,rest=a['rest'].astype(float),tails=t)
def fk(g,m):
    h={'root':np.zeros(3)}
    for b in g.names[1:20]:
        p=g.parent[b]
        h[b]=h[p]+m[p]@(g.h[b]-g.h[p])
    return h
def bindbasis(g,m):
    n=len(m['pelvis']);q=np.zeros((n,len(g.names),4));q[...,0]=1
    for i,b in enumerate(g.names[1:20],1):
        k=g.parent[b]
        local=g.R[b].T@tr(m[k])@m[b]@g.R[b]
        qs=Rot.from_matrix(local).as_quat(scalar_first=True)
        signs=np.sign(dot(qs[:-1],qs[1:]))
        qs[1:]*=np.cumprod(np.where(signs<0,-1,1))[:,None]
        q[:,i]=qs
    return q.astype('f4')
def arm(g,a,m,s):
    """Use source directions and elbow plane, with shoulder compensation for a narrower rig."""
    r=a.r;sgn=1 if s=='.L' else -1
    T=m['chest']
    up='upper_arm'+s;fore='forearm'+s;hand='hand'+s;clav='clav'+s
    du=-(tr(T)@r[up])[:,:,2]
    df=-(tr(T)@r[fore])[:,:,2]
    # Upper arm separation below waist height, faded completely in front of the torso.
    protect=ramp(-du[:,2],.4,.92)*ramp(np.abs(du[:,1]),.67,.28)
    protect*=ramp(-df[:,1],1.,.45)
    if a.name in ('pickup','kneel','tears','reach'):protect*=.4
    if a.code in ('PFW','PID'):protect*=.025
    corr=np.maximum(0,.26-du[:,0]*sgn)*protect
    du=unit(du+(corr*sgn)[:,None]*X)
    df=unit(df+(.37*corr*sgn)[:,None]*X)
    # Preserve captured collar motion where present, reinforce elevation when lifting.
    shrug=ramp(du[:,2],-.72,.96)
    C=cliprot(tr(r['chest'])@r[clav],16,.66)
    m[clav]=T@rz(sgn*(du[:,1]*14-2))@ry(-sgn*(28*shrug))@C
    # True elbow hinge and palm twist partially relaxed. The upper arm rotates about 
    # the target rest ray, never the forearm or sleeve center.
    for b,d in [(up,du),(fore,df)]:
        basis=orient(g.d[b],-Z)
        target=mv(T,d)
        motion=orient(-r[b][:,:,2],target)@r[b]
        if b==fore:
            tw=Rot.from_matrix(tr(r[b])@r['wrist'+s]).as_rotvec()[:,2]
            motion=motion@rz(np.clip(np.degrees(tw)*.32,-25,25))
        m[b]=motion@basis
    # Bind palm facing inward. Only include filtered real wrist bend, capped to prevent
    # a noisy hand track from breaking the line of the sleeve.
    palm=tr(r['wrist'+s])@r[hand]
    bend=cliprot(palm,26,.53 if not a.bvh else .76)
    basis=orient(g.d[hand],-Z)
    twist=Rot.from_matrix(tr(r[fore])@r['wrist'+s]).as_rotvec()[:,2]
    m[hand]=m[fore]@tr(orient(g.d[fore],-Z))@rz(np.clip(np.degrees(twist)*.25,-18,18))@bend@basis
    wrist=tr(m[fore])@m[hand]
    # Filter the axial component in the parent's frame separately from reach.
    # This avoids twisting sleeves in a pirouette without smoothing away the gesture.
    for b,limit in [(up,110),(fore,88)]:
        parent=m[g.parent[b]]
        local=tr(parent)@m[b]
        ray=unit(g.d[b])
        swing=orient(ray,local@ray)
        axial=Rot.from_matrix(tr(swing)@local).as_rotvec()
        turn=np.unwrap(dot(axial,ray))
        turn-=np.rint(np.median(turn)/(2*np.pi))*2*np.pi
        cap=np.deg2rad(limit)
        angle=cap*np.tanh(smooth(turn,3.4 if a.fast else 3.9)/cap)
        m[b]=parent@swing@Rot.from_rotvec(angle[:,None]*ray).as_matrix()
    m[hand]=m[fore]@wrist

def upper(g,a):
    r=a.r
    cmu5=a.code.startswith('05')
    bias=19 if cmu5 else 11 if a.code.startswith('49') else -3 if a.bvh else 3
    if a.code.startswith('M'):bias=0
    if a.code.startswith('P'):bias=-9
    if a.code.startswith('111'):bias=12
    m=dict(root=I,pelvis=r['pelvis']@rx(-bias))
    m['spine']=blendrot(m['pelvis'],r['spine'],.78)
    m['chest']=r['chest']
    neck=cliprot(tr(m['chest'])@r['neck'],30,.55)
    m['neck']=m['chest']@neck
    head=r['head']@rx(-11 if cmu5 else -7 if not a.bvh else -1)
    m['head']=m['chest']@cliprot(tr(m['chest'])@head,64,.94)
    for s in ['.L','.R']:arm(g,a,m,s)
    return m
