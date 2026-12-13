"""Reconstruct every actor and accessory at the actual TV display timestamps."""
from surfaces import *
from collections import defaultdict

def digest():
    src=['look/tvhill.py','look/gpu.py','look/mesh.vert','look/fixtures.py','Telecast/race/acting.py','Telecast/race/steps.py',
         'Telecast/august/tailor.py','Telecast/august/__init__.py','Telecast/august/wind.npz','summer/couture/G.npz','summer/couture/B.npz']
    return {f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in src}

def sweep(tag):
    tests()
    sha=digest()
    log('启动单线程 '+str(sys.argv)+'，日志 '+tag+'.log。')
    mode='fingers' if tag=='fingers' else ('grasp' if tag=='grasp' else 'full')
    a,b=Actor('G',mode),Actor('B',mode)
    tree=Stick()
    totals=defaultdict(int)
    best={};crossings=defaultdict(list);samples=[]
    def check(key,x,y,limit=1.e4):
        totals[key]+=1
        if key in best:limit=min(limit,max(best[key][1],1.e-7))
        row=x.query(y,t,limit)
        if row is None:return
        if x is tree.all or x is tree.fork:row.append(tree.tolocal(row[4]).round(6).tolist())
        if row[1]<1.e-7:crossings[key].append(row)
        if key not in best or row[1]<best[key][1]:best[key]=row
    def save():
        d=dict(hash=sha,counts=totals,minima=best,hits=crossings,samples=samples)
        (HERE/(tag+'.json')).write_text(json.dumps(d,indent=1),encoding='utf8')

    if tag=='grasp':
        frames=np.arange(445122,445443)/1000.
    elif tag=='pin':
        frames=(np.arange(445000,445501,5)/1000.)
    else:
        f0=round(445.28333*60)
        frames=np.arange(25869,26806)/60.
        if tag!='fingers':
            rng=np.random.default_rng(522)
            k=np.arange(len(frames));rng.shuffle(k)
            frames=frames[np.argsort(np.where(abs(frames-f0/60)<.28,abs(frames-f0/60),k+1.))]
    pairs=list(product(a.parts.values(),b.parts.values()))
    thumbs=[]
    for actor in (a,b):
        for side in ('R','L'):
            tips=[q for q in actor.tips.values() if '.hand.'+side+'.' in q.key]
            thumbs.extend(combinations(tips,2))
    log(f'网格准备完毕，共 {len(frames)} 帧，角色部件组合 {len(pairs)}，四手指面组合 {len(thumbs)}。')
    for j,t in enumerate(frames):
        if tag=='fingers':
            a.pose(t);b.pose(t)
            for x,y in thumbs:check(x.key+'/'+y.key,x,y,.0005)
        elif tag=='grasp':
            g=run(t,'G');tree.pose(g);b.pose(t)
            x=b.parts['B.hand.R']
            row=tree.all.query(x,t,2.)
            if row:
                row.append(tree.tolocal(row[4]).round(6).tolist())
                samples.append(row)
            check('tree/B.hand.R',tree.all,x)
            for key,z in b.tips.items():check('tree/'+key,tree.all,z)
        else:
            tree.pose(a.pose(t))
            b.pose(t)
            for body in (*a.parts.values(),*b.parts.values()):
                check('tree/'+body.key,tree.all,body)
                check('fork/'+body.key,tree.fork,body)
            for x,y in pairs:
                check('G/B',x,y)
                if '.hand.' in x.key and '.hand.' in y.key:
                    check('hands/'+x.key+'/'+y.key,x,y)
            if tag=='pin':
                row=[t]
                for name in ('B.face','B.cap','B.hair','B.hand.R','B.arm.R'):
                    part=b.parts[name]
                    row.append(tree.all.query(part,t,25.))
                samples.append(row)
        if j==0 or (j+1)%75==0 or j==9:
            print('frames',j+1,'elapsed',round(time.perf_counter()-start,2),'hits',{k:len(v) for k,v in crossings.items()},flush=True)
            save()
    assert sha==digest()
    save()
    for k,v in best.items():print(k,round(v[0],6),round(v[1],6),v[2:4],flush=True)
    log(f'{tag}.json 验完 {len(frames)} 帧，{sum(totals.values())} 组求交；命中 '+str({k:len(v) for k,v in crossings.items()})+'，已核依赖哈希。下步复核近距帧。')

if __name__=='__main__':sweep(sys.argv[1])
