"""Frozen upper cast + selected shoe data. Narrow phase with jaw deformation."""
from cloth import *
from narrow import bounds,parts,product,evaluate,intersect
def scan(live=False):
    if not live:cast.feet=candidate
    log(f'PID {os.getpid()} python {Path(sys.argv[0]).name}，实装上身与配饰，live={live}，CPU 1，检验所有重排区间。')
    ids=np.unique(np.r_[affected_frames('R'),affected_frames('Y')])
    times=T[ids];snap={}
    for tag in 'YR':
        pose=np.empty((len(times),59,3,4),'f4');aux=np.empty((len(times),6),'f4')
        for j,t in enumerate(times):
            pose[j],aux[j]=sample(t,tag)
        snap[tag]=pose,aux
        log(f'{tag} {len(times)} 帧实装骨骼回读。')
    mesh=scenery()
    for tag in 'YR':
        mesh[tag]['dress']=group(tag,'external')
        mesh[tag]['upperlegs']=group(tag,'skin')
        # Separate both calves and knees below the fitted upper thigh. The shoe hulls are independently checked.
        a=mesh[tag]['legs']
        for sign,name in [(1,'calf.L'),(-1,'calf.R')]:
            t=a.tri[(a.v[a.tri[:,0],0]*sign>0)&(a.v[a.tri,2].min(1)<70)&(a.v[a.tri,2].max(1)>6)]
            ix,j=np.unique(t,return_inverse=True)
            mesh[tag][name]=SimpleNamespace(tri=j.reshape(-1,3).astype('u4'),**{s:np.ascontiguousarray(getattr(a,s)[ix]) for s in ['v','ids','w','tag']},lip=0.)
    report={'ids':ids.tolist(),'hash':{tag:digest(HERE/'trial'/(tag+'.npz')) for tag in 'YR'}}
    D={}
    for k in 'YR':
        for name,a in mesh[k].items():
            D[k+name]=bounds(a,*snap[k])
            if name=='face':
                D[k+name][:,0]-=1.1
                D[k+name][:,1]+=1.1
    tests=[('Y',x,'R',y) for x,y in product(parts,repeat=2)]
    tests.extend([(tag,'hand.L',tag,y) for tag in 'YR' for y in ['face','hair','torso','skirt','mic','arm.R','hand.R']])
    tests.extend([(tag,'arm.L',tag,y) for tag in 'YR' for y in ['hand.R','mic','arm.R']])
    tests.extend([(tag,'skirt',tag,y) for tag in 'YR' for y in ['mic','hand.R']])
    tests.extend([(tag,'dress',tag,'upperlegs') for tag in 'YR'])
    tests.extend([(tag,'calf.L',tag,'calf.R') for tag in 'YR'])
    todo={};hits={};narrowphase=0;total=0
    for x,a,y,b in tests:
        A=D[x+a];B=D[y+b]
        gap=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        valid=(times>=251.05) if x=='Y' or y=='Y' else np.ones_like(times,dtype=bool)
        total+=int(valid.sum())
        for i in np.flatnonzero((gap<.01)&valid):todo.setdefault(i,[]).append((x,a,y,b))
    log(f'{total} 组粗筛，{sum(map(len,todo.values()))} 组进入逐顶点测试。')
    for j,rows in sorted(todo.items()):
        cache={}
        def get(tag,name):
            if (tag,name) not in cache:
                sk,u=snap[tag]
                cache[tag,name]=evaluate(mesh[tag][name],sk[j],u[j])
            return cache[tag,name]
        for x,a,y,b in rows:
            gap,c,lim=intersect(get(x,a),get(y,b))
            if gap<=0:narrowphase+=1
            if c:hits.setdefault(x+a+'/'+y+b,[]).append([float(times[j]),int(c),lim.tolist()])
        if j%900==0:log(f'三角验算覆盖至 {times[j]:.4f}，当前帧 {j}，窄相 {narrowphase} 次，交线 {[(k,len(v)) for k,v in hits.items()]}。')
    report['geometry']=dict(frames=len(times),pairs=len(tests),total=total,full_mesh=sum(map(len,todo.values())),triangles=narrowphase,hits=hits)
    if live:
        report['cast']=digest(FILM/'look'/'cast.py')
        report['phrasing']=digest(FILM/'look'/'phrasing.py')
    path=HERE/'mainline.json' if live else HERE/'trial'/'checks.json'
    path.write_text(json.dumps(report,indent=1))
    log(f'完成 {total} 组同台/自身检验，{narrowphase} 组三角交线，结果 {[(k,len(v)) for k,v in hits.items()]}。下一步诊断离群点与原轨。')
if __name__=='__main__':scan()
