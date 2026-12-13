"""Local staging marks. cm, +Z up, -Y faces spectators, positive yaw turns toward +X."""
from pathlib import Path
import sys,datetime,json,os,hashlib
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent/'performance'))
from transfer import *
from build import decode
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import maximum_filter1d
from scipy.spatial import ConvexHull
FPS=60;N=27072;T=np.arange(N)/FPS
def note(line):
    with (ROOT/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.datetime.now().astimezone().isoformat()+' '+line+'\n')
    print(line,flush=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def angle(x):return (x+180.)%360.-180.
def smoothstep(x):
    x=np.clip(x,0.,1.)
    return x*x*x*(10+x*(-15+x*6))
def key(t,rows):
    a=np.asarray(rows,float)
    x=PchipInterpolator(a[:,0],a[:,1:],axis=0)(np.clip(t,a[0,0],a[-1,0]))
    return x[:,0] if x.shape[-1]==1 else x
def poly(t,x,y):
    return PchipInterpolator(x,y,axis=0)(np.clip(t,x[0],x[-1]))
def array(tag):
    with np.load(ROOT.parent/'rig'/(tag+'.npz')) as a:return {k:a[k] for k in a.files}
@lru_cache(None)
def shoes(tag):
    a=array(tag);g=rig(tag);sides=[]
    for s in ['.L','.R']:
        K=12 if s=='.L' else 19
        vals=[]
        for i,name in enumerate(a['mesh_names']):
            if f'/ {s[1]} /' not in name or 'Leg and instep' in name:continue
            sl=slice(*a['vert_offsets'][i:i+2])
            assert np.all(a['ids'][sl][a['weights'][sl]>.0001]==K)
            vals.append(a['verts'][sl])
        v=np.vstack(vals).astype(float)-g.h['foot'+s]
        edges=ConvexHull(v[:,1:]);profile=v[edges.vertices,:]
        ball=profile[(profile[:,1]<-6)&(profile[:,2]<-10.3)]
        heel=profile[(profile[:,1]>0)&(profile[:,2]<-10.3)]
        front=ball[np.argmin(ball[:,1])]
        back=heel[np.argmax(heel[:,1])]
        sides.append(dict(profile=profile,front=front,back=back,mesh=v,hull=v[ConvexHull(v).vertices]))
    return sides
# entry, exit, number of landing targets, world x, y, yaw, lead, motion, xy arc, bow, comment
START={'R':(270,187,-39),'Y':(-150,15,48)}
ROUTE={
'R':[
(192.65,197.58,7,108,30,-10,'R','walk',-9,0,-19,'从画右后沿弧入台'),
(245.4,248.29,3,94,-5,-16,'L','walk',2,0,-3,'离开话筒架，两步踏平'),
(251.05,253.38,3,72,-56,-9,'R','walk',2,0,-8,'走到前区，转向由绮'),
(293.17,295.8,2,67,-67,-14,'R','walk',0,0,-2,'迎向第二声部'),
(297.40,301.2,4,36,-83,-19,'R','side',0,-2,-4,'靠近，脚尖向左'),
(325.14,329.07,4,31,-82,89,'L','pivot',0,0,0,'同向镜头转到背对背'),
(335.96,338.46,2,65,-85,73,'L','walk',0,0,3,'向右前方踏出'),
(339.16,342.37,3,68,-90,8,'R','pivot',0,0,0,'重回正面'),
(361.79,366.47,4,46,-114,-5,'R','side',1,0,-9,'并排向前'),
(376.67,378.58,2,48,-119,6,'L','walk',0,0,1,'错开重心，准备踏转'),
(379.20,382.95,8,62,-112,357,'L','spin',12,-3,0,'外侧整周踏转，晚半拍'),
(383.72,386.9,2,55,-110,355,'R','side',0,0,-3,'回稳，听见余音')],
'Y':[
(251.05,254.19,4,-65,-55,12,'L','walk',1,-3,19,'离开琴前向右斜走'),
(292.43,296.82,3,-51,-88,19,'L','walk',0,1,0,'向空座前方两步'),
(297.10,300.85,2,-36,-87,17,'L','side',0,0,3,'向理奈收半步'),
(324.92,328.82,4,-31,-82,-90,'R','pivot',0,0,0,'朝画左转到背对背'),
(334.57,337.5,2,-61,-87,-70,'R','walk',0,0,-2,'跟着裙角向外移'),
(338.57,341.90,3,-64,-93,-6,'L','pivot',0,0,0,'收回，面向观众'),
(361.28,365.86,4,-46,-114,5,'L','side',-1,0,8,'并排前移'),
(376.10,378.05,2,-48,-119,-6,'R','walk',0,0,-1,'转身前压步'),
(378.64,382.46,8,-62,-112,-357,'R','spin',-12,-3,0,'让高音带出整周踏转'),
(383.46,386.55,2,-55,-110,-355,'L','side',0,0,3,'回稳，面向台下')]
}
def printplan():
    stage={tag:[dict(time=0,x=xyz[0],y=xyz[1],yaw=xyz[2],note='初始静止')]+[
        dict(start=t0,time=t1,x=x,y=y,yaw=angle(yaw),yaw_continuous=yaw,steps=n,lead=lead,note=cap)
        for t0,t1,n,x,y,yaw,lead,mode,dx,dy,turn,cap in ROUTE[tag]] for tag,xyz in START.items()}
    (ROOT/'marks.json').write_text(json.dumps(stage,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    printplan()
    for name in 'YR':
        print(name,[(len(x['profile']),x['front'].round(2),x['back'].round(2),len(x['hull'])) for x in shoes(name)])
    note('marks.json 与 staging.py 已登记初始舞台路径和真实鞋底支持轮廓。下一步按每组动作拟合步相、重心与驻足。')
