"""Test left arm and hand against the microphone and the holding arm for the visible solos and duet."""
from alternative import *
def active(tag):
    mat,aux=read(tag)
    if tag=='Y':
        mat=mat.copy()
        with np.load(ROOT/'trial'/'front.npz') as q:mat[q['frames']-first]=q['mats']
        return first,mat,aux
    start=core.fnum(192.65)
    path=ROOT/'trial'/'entry.npz'
    if not path.exists():
        m=np.empty((first-start,59,3,4),'f4');a=np.empty((first-start,6),'f4')
        for j,f in enumerate(range(start,first)):
            p=cast.sing(float(T[f]),'R')
            m[j,:58]=(p.world@p.skin)[:,:3,:4]
            m[j,58]=(p.world@p.mic)[:3,:4]
            a[j]=[*p.breeze,p.jaw,p.round,p.smile]
        np.savez(path,m=m,a=a)
        note(f'理奈单唱 {first-start} 帧已保存于 trial/entry.npz。')
    with np.load(path) as q:return start,np.concatenate([q['m'],mat]),np.concatenate([q['a'],aux])
def timegroups(entries):
    if not entries:return []
    ff=np.asarray([e['f'] for e in entries],int)
    groups=[]
    for g in np.split(np.arange(len(ff)),np.flatnonzero(np.diff(ff)>1)+1):
        big=max([entries[i] for i in g],key=lambda e:e['span_cm'])
        groups.append([round(float(T[ff[g[0]]]),4),round(float(T[ff[g[-1]]]),4),len(g),big['span_cm'],big['t']])
    return groups
def selftest(tag,mode='mic',override=None):
    if override is None: start,mat,aux=active(tag)
    else:start,mat,aux=override
    firsts=['hand.L','arm.L']
    seconds=['mic','hand.R','arm.R']
    if mode=='sleeve':firsts=['hand.L'];seconds=['torso','hair','skirt']
    if mode=='voice':firsts=['mic'];seconds=['face','hair','torso']
    if mode=='right':firsts=['hand.R'];seconds=['torso','hair','skirt']
    mesh={k:a for k,a in chunks(tag) if k in firsts+seconds}
    D={k:bounds(a,mat,aux) for k,a in mesh.items()}
    schedule={};meta={}
    for x,y in product(firsts,seconds):
        A=D[x];B=D[y]
        z=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        rows=np.flatnonzero(z<.1)
        meta[x+' / '+y]=dict(coarse=len(rows),narrow=0,hits=[])
        for j in rows:schedule.setdefault(j,[]).append((x,y))
    for j in sorted(schedule):
        cache={}
        def pose(name):
            if name not in cache:cache[name]=evaluate(mesh[name],mat[j],aux[j])
            return cache[name]
        for x,y in schedule[j]:
            gap,hits,lim=intersect(pose(x),pose(y))
            d=meta[x+' / '+y]
            if gap<=0:d['narrow']+=1
            if hits:d['hits'].append(dict(f=int(j+start),t=round(float(T[j+start]),5),hits=hits,box=np.round(lim.astype(float),3).tolist(),span_cm=round(float(norm(lim[1]-lim[0])),3)))
    out={}
    for k,d in meta.items():
        out[k]=timegroups(d['hits'])
        print(tag,k,d['coarse'],d['narrow'],len(d['hits']),out[k],flush=True)
    if override is None:
        (ROOT/'trial'/(tag+'_'+mode+'_hits.json')).write_text(json.dumps(meta))
        (ROOT/(tag+'_'+mode+'.json')).write_text(json.dumps(out))
        note(f'{tag} 自身 {mode} 检验完成，交点帧 {[(k,len(v["hits"])) for k,v in meta.items()]}。')
    return out
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'mic'
    note(f'PID {os.getpid()} python selftest.py {mode}，CPU 1，含所提替代组合，理奈从 192.65s 起，由绮从 251.05s 起。')
    for k in 'YR':selftest(k,mode)
