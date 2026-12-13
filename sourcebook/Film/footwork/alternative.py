"""Local pose overrides for verification. Does not write to the calling project."""
from narrow import *
choices={
    'front':{302.7:'rain',307.33:'trust',309.88:'touch',311.36:'snow'},
    'lift':{302.7:'rain',307.33:'offer',309.88:'snow',311.36:'rain'},
}
def propose(name):
    edits=choices[name]
    cast.YLINE=[(t,edits.get(t,v)) for t,v in cast.YLINE]
    frames=np.r_[np.arange(round(301.20*60),round(304.70*60)+1),np.arange(round(306.32*60),round(312.90*60)+1)]
    seek=frames-first
    mats,aux=read('Y');mats=mats[seek].copy();aux=aux[seek].copy()
    active=[6,7,8,9,*range(27,42)]
    for i,f in enumerate(frames):
        p=cast.sing(float(T[f]),'Y')
        mats[i,active]=(p.world@p.skin[active])[:,:3,:4]
    np.savez(ROOT/'trial'/(name+'.npz'),frames=frames,mats=mats,aux=aux)
    return frames,mats,aux
def update():
    A,B=read('Y')
    name=sys.argv[1] if len(sys.argv)>1 else 'front'
    note(f'PID {os.getpid()} python alternative.py {name}，验证 {choices[name]}，仅子进程重定义 YLINE。')
    D=dict(np.load(ROOT/'trial'/'bounds.npz'))
    frames,mats,aux=propose(name)
    tag='Y';search=frames-first
    every=np.zeros(len(frames),dtype=bool)
    orders={};stats={}
    mesh={k:dict(chunks(k)) for k in 'YR'}
    snap={k:read(k) for k in 'YR'}
    for part,a in mesh['Y'].items():
        # Include any category sharing left-arm weights with the arm or hand triangle group.
        if not (np.isin(a.ids,[6,7,8,9,*range(27,42)])&(a.w>0)).any():continue
        X=bounds(a,mats,aux)
        for other,kind in [('R',y) for y in parts]+[('Y',y) for y in ('mic','hand.R','arm.R')]:
            Z=D[other+kind][search]
            ga=np.maximum(X[:,0]-Z[:,1],Z[:,0]-X[:,1]).max(1)
            if part=='torso' and other=='Y':continue
            f=np.flatnonzero(ga<1)
            if not len(f):continue
            label=part+' / '+other+kind
            stats[label]=dict(first=len(f),narrow=0,hits=[],min_gap=999.)
            for t in f:orders.setdefault(t,[]).append((part,other,kind,label))
    for j in sorted(orders):
        cache={}
        def get(tag,x):
            if (tag,x) not in cache:
                v=mats[j] if tag=='Y' else snap[tag][0][search[j]]
                u=aux[j] if tag=='Y' else snap[tag][1][search[j]]
                cache[tag,x]=evaluate(mesh[tag][x],v,u)
            return cache[tag,x]
        for part,other,kind,label in orders[j]:
            gap,count,lim=intersect(get('Y',part),get(other,kind))
            stats[label]['min_gap']=min(stats[label]['min_gap'],gap)
            if gap<=0:stats[label]['narrow']+=1
            if count:stats[label]['hits'].append(int(search[j]))
    for label,d in stats.items():
        d['hits']=intervals(np.array(d['hits']))
        print(label,d,flush=True)
    (ROOT/(name+'.json')).write_text(json.dumps(stats,indent=1))
    note(f'{name} 局部替代测试 {len(frames)} 帧完成，实际穿插 {[(k,d["hits"]) for k,d in stats.items() if d["hits"]]}。')
if __name__=='__main__':update()
