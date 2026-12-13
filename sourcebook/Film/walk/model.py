"""Read only the captured trajectories and the approved T control mesh."""
from pathlib import Path
import os,sys,json,datetime,hashlib
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent/'performance'))
from transfer import *
import support,release
from scipy.interpolate import PchipInterpolator
from scipy.spatial import ConvexHull
def note(s):
    with (ROOT/'HANDOFF.md').open('a',encoding='utf-8') as f:f.write(datetime.datetime.now().astimezone().isoformat()+' '+s+'\n')
    print(s,flush=True)
def inp(f):
    return (ROOT.parent/'male'/f)
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
MESH=np.load(inp('T.npz'))
@lru_cache(None)
def model():
    a=np.load(inp('T.rest.npz')); names=list(map(str,a['bone_names']))
    for k in a.files:assert np.array_equal(a[k],MESH[k]),k
    R=Rot.from_matrix(a['rest'][:,:3,:3].astype(float)).as_matrix()
    h=a['rest'][:,:3,3].astype(float); t=a['tails'].astype(float)
    parents=a['parents']
    return SimpleNamespace(names=names,tag='T',R=dict(zip(names,R)),parent={b:names[i] for b,i in zip(names,parents)},
        h=dict(zip(names,h)),d=dict(zip(names,t-h)),parents=parents,rest=a['rest'].astype(float),tails=t)
def subset(n):
    i=list(MESH['mesh_names']).index(n)
    return slice(*MESH['vert_offsets'][i:i+2])
@lru_cache(None)
def vertices(n):return MESH['verts'][subset(n)].astype(float)
@lru_cache(None)
def supportpoints(s):
    p=vertices('Rubber sole'+s)
    j=ConvexHull(p)
    ids=np.unique(j.simplices[j.equations[:,2]<0])
    return p[ids]-model().h['foot'+s]
def outsole(g,s):return supportpoints(s)
support.sole=outsole
NAMES={'intro':('MB2',6.38,17.70),'lane':('PFW',159.77,165.67),'snow':('MB3',178.367,183.19),'throw':('111_33',442.567,445.367),'idle':('PID',0,5)}
def clocks(slug):
    c,t0,t1=NAMES[slug]
    t=np.arange(int(np.ceil((t1-t0)*60-1e-6))+1)/60.
    if slug=='throw':return release.timing('medal_throw')
    curves={'intro':[(0,.02),(2.1,1.74),(5.17,4.235),(6.03,4.865),(6.99,5.55),(7.52,5.98),(8.25,6.30),(11.34,7.52)],
        'lane':[(0,100.31),(1.6,101.48),(3.4,102.79),(4.26,103.26),(5.04,103.54),(5.9,103.68)],
        'snow':[(0,.25),(2.45,3.15),(4.84,5.94)],'idle':[(0,12.25),(5.,17.25)]}
    return t,release.signal(t,curves[slug])[:,0]
def capture(slug):
    t,times=clocks(slug)
    if slug=='throw':a=normalize('medal_throw')
    else:
        code=NAMES[slug][0]
        name={'intro':'settle','snow':'stride','lane':'pockets','idle':'pocket_idle'}[slug]
        old=WINDOWS[name]
        WINDOWS[name]=(code,np.floor(times[0]*60)/60,np.ceil(times[-1]*60)/60,slug)
        a=normalize(name)
        WINDOWS[name]=old
        def take(v):return CubicSpline(a.source_time,v,axis=0)(times)
        a.r={n:matclean(take(x),0) for n,x in a.r.items()}
        a.hip=take(a.hip)
        a.ankle={n:take(x) for n,x in a.ankle.items()}
        a.source_time=times;a.t=t
        if slug!='idle':
            delta=a.hip[-1]-a.hip[0];shift=np.degrees(np.arctan2(delta[0],-delta[1]))
            view=rz(-shift)
            a.hip=a.hip@view.T
            for n in a.r:a.r[n]=view@a.r[n]
            for n in a.ankle:a.ankle[n]=a.ankle[n]@view.T
            a.shift+=shift
    a.slug=slug
    return a
def base(slug):
    g=model();a=capture(slug)
    m,loc=support.solve(g,a)
    return g,a,m,loc
def feet(g,m,loc):
    h=fk(g,m)
    p=np.stack([h['foot'+s]+loc for s in ('.L','.R')],axis=1)
    pts=support.groundpoints(g,m,loc)
    d,f,zone=support.steps(pts)
    return p,pts,d,f,zone
def diag(slug):
    g,a,m,loc=base(slug)
    p,pts,d,f,zone=feet(g,m,loc);v=norm(d[:,:,:2])*60
    print(slug,len(loc),'end',loc[-1].round(1),'support',np.round(np.percentile(v[(f[1:]<.25)&(f[:-1]<.25)],[50,95,100]),2),'max z',np.round(f.min(1).max(),3),'ankles',p[-1].round(2))
    for j,s in enumerate(('.L','.R')):
        hits=support.runs((f[:,j]<.5))
        print(s,[(u,e-1) for u,e in hits],'yaw',np.round(np.percentile(yaw(m['foot'+s]),[1,50,99]),1))
        if slug=='intro':
            print('311th',[(i,round(f[i,j],1),round(p[i,j,1]),round(pts[i,j,:,:][:,2].max(),1)) for i in range(300,334,3)])
    if slug=='throw':
        g0='hand.R';h=fk(g,m)
        o=h['head']+m['head']@(Z*9.)
        palm=h[g0]+m[g0]@(g.d[g0]*.67)
        print('palm',np.round((palm-o)[76],2))
if __name__=='__main__':
    note(f'PID {os.getpid()} python model.py > model.log，直接读男主原始鞋底与源动捕。')
    assert len(supportpoints('.L'))==len(supportpoints('.R'))
    for s in NAMES:diag(s)
    note('五段初始转接测量结束，下一步校准触地、转头与衣袋。')
