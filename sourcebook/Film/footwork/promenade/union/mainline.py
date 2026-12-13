"""Read the main cast, compare exact current shots, and test the actual hem around the two steps."""
from two import *
from views import sample,scenery
from cloth import group
import subprocess
sys.path.insert(0,str(FILM/'look'))
import show
assert Path(show.__file__).parent==Path(cast.__file__).parent==FILM/'look'
@lru_cache(None)
def base():
    return release()
@lru_cache(None)
def tab(name):
    if name=='base':return base()
    return dict(np.load(FOLDER/(name+'.npz')))
def install(name):
    m=cast.feet('Y')
    for key in ('q','loc'):
        m[key][S]=base()[key][S] if name=='base' else tab(name)[key]
def tile(cells,cols,name):
    grid(cells,cols,'union/'+name,94)
def see():
    log(f'PID {os.getpid()} python union/mainline.py see，用 look 真实镜位和灯光，短 GPU 验算，1 CPU 线程。')
    w,h=768,432
    g=show.GPU(w,h,2);film=show.Film(g,None)
    def grab(f,name):
        install(name)
        film.frame(f,True,False)
        return cv2.cvtColor(np.frombuffer(g.fetch(),dtype=np.uint8).reshape(h,w,4)[::-1],cv2.COLOR_RGBA2BGR)
    for i,times in enumerate([[297.858,297.95,298.05,298.143,298.28,298.36],[298.80,298.875,298.96,299.04,299.18,299.26]]):
        cells=[]
        for t in times:
            f=round(t*60)
            for name in ['base','lean','breath','accent']:
                x=grab(f,name)
                frame=cv2.resize(x,(352,198),interpolation=cv2.INTER_AREA)
                cells.append((f'{t:.3f}    {name}',frame))
        tile(cells,4,'variants'+str(i+1))
    c=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{2*w}x{h}','-r','30','-i','-','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','14','-threads','1',str(FOLDER/'take.mp4')],stdin=subprocess.PIPE)
    log(f'FFmpeg PID {c.pid} 本地 union/take.mp4，左原版右 breath，含 1 倍与 0.5 倍速。')
    small=[]
    try:
        for skip in [2,1]:
            for f in range(A,B,skip):
                row=np.hstack([grab(f,'base'),grab(f,'breath')])
                for j,label in enumerate(('before','after')):
                    xx=j*w
                    cv2.rectangle(row,(xx,0),(xx+233,24),(28,29,28),-1)
                    cv2.putText(row,f'{f/60:.3f}    {label}    x{skip/2:.1f}',(xx+6,17),cv2.FONT_HERSHEY_SIMPLEX,.5,(218,229,235),1,cv2.LINE_AA)
                if skip==2 and f in [A+32,A+40,A+46,A+52,A+90,A+98,A+102,A+108]:
                    small.append((f'{f/60:.3f}',cv2.resize(row,(704,198),interpolation=cv2.INTER_AREA)))
                c.stdin.write(row.tobytes())
    finally:c.stdin.close();assert c.wait()==0
    tile(small,2,'before-after')
    log('实拍对照完成，下一步全量逐顶点与相位复核。')
if __name__=='__main__' and sys.argv[1]=='see':see()
def validate(name):
    log(f'PID {os.getpid()} python union/mainline.py check，CPU 1，逐帧实际主线、衬裙、膝踝、双人验算。')
    from narrow import evaluate,intersect,bounds,parts
    from itertools import product
    install(name)
    d=tab(name);out=release()
    for key in ('q','loc','ankle_world_cm'):
        assert np.array_equal(out[key][A:A+3],d[key][:3])
        assert np.array_equal(out[key][B-3:B],d[key][-3:])
        out[key][S]=d[key]
    other=[k for k in range(58) if k not in (10,11,12,17,18,19)]
    assert np.array_equal(base()['q'][:,other],out['q'][:,other])
    assert np.array_equal(base()['world'],out['world'])
    assert np.array_equal(out['q'],cast.feet('Y')['q'])
    assert np.array_equal(out['loc'],cast.feet('Y')['loc'])
    result=analyze(out)
    mesh=scenery()
    snap={}
    for tag in 'YR':
        poses=[sample(t,tag) for t in U]
        snap[tag]=[np.stack(a) for a in zip(*poses)]
        for a in mesh[tag].values():
            sel=a.tag==15
            if not sel.any():continue
            v=a.v[sel]
            u=np.clip((v[:,2]-150.)/7.,0.,1.)
            a.v[sel]=v+unit(v-np.array([0.,.65,151.]))*(.29+.42*(u*u*(3-2*u)))[:,None]
    mesh['Y']['dress']=group('Y','external')
    mesh['Y']['thighs']=group('Y','skin')
    a=mesh['Y']['legs']
    for sign,label in [(1,'leg.L'),(-1,'leg.R')]:
        tria=a.tri[(a.v[a.tri[:,0],0]*sign>0)&(a.v[a.tri,2].min(1)<70.)]
        ix,ids=np.unique(tria,return_inverse=True)
        mesh['Y'][label]=SimpleNamespace(tri=ids.reshape(-1,3).astype('u4'),**{k:np.ascontiguousarray(getattr(a,k)[ix]) for k in ['v','ids','w','tag']},lip=0.)
    cond={}
    for tag,obj in mesh.items():
        for label,p in obj.items():
            b=bounds(p,*snap[tag])
            if label=='face':b[:,0]-=1.25;b[:,1]+=1.25
            cond[tag,label]=b
    tests=[('Y',x,'R',y) for x,y in product(parts,repeat=2)]
    tests.extend([('Y','dress','Y','thighs'),('Y','leg.L','Y','leg.R')])
    tests.extend([('Y','hand.L','Y',y) for y in ['face','hair','torso','arm.R','hand.R','mic','skirt']])
    tests.extend([('Y','mic','Y',y) for y in ['face','hair','torso','arm.L','arm.R','skirt']])
    todo=[[] for k in U]
    for x,a,y,b in tests:
        aa=cond[x,a];bb=cond[y,b]
        gap=np.maximum(aa[:,0]-bb[:,1],bb[:,0]-aa[:,1]).max(1)
        for i in np.flatnonzero(gap<.01):todo[i].append((x,a,y,b))
    hits={};narrowcount=0
    for j,rows in enumerate(todo):
        cache={}
        def get(tag,k):
            if (tag,k) not in cache:cache[tag,k]=evaluate(mesh[tag][k],snap[tag][0][j],snap[tag][1][j])
            return cache[tag,k]
        for x,a,y,b in rows:
            gap,c,lim=intersect(get(x,a),get(y,b))
            if gap<=0:narrowcount+=1
            if c:hits.setdefault(x+a+'/'+y+b,[]).append([float(U[j]),int(c),lim.tolist()])
    result.update(coverage=[A,B],count=len(U),mesh_combinations=len(tests)*len(U),narrowcount=narrowcount,hits=hits,candidate=name,sha256=digest(FOLDER/(name+'.npz')),original=digest(HERE/'Y.npz'),cast=digest(FILM/'look'/'cast.py'),mesh=digest(FILM/'look'/'mesh.vert'))
    (FOLDER/(name+'_proof.json')).write_text(json.dumps(result,indent=1))
    log(f'{name} 几何 {len(tests)*len(U)} 组，实际近距 {narrowcount}，交线 {[(x,len(y)) for x,y in hits.items()]}。脚底峰速 {result["loaded_speed_cm_s"]:.6f}cm/s。')
    assert not hits and not result['shoe_overlaps'] and result['loaded_speed_cm_s']<.005
if __name__=='__main__' and sys.argv[1]=='check':validate(sys.argv[2] if len(sys.argv)>2 else 'breath')
