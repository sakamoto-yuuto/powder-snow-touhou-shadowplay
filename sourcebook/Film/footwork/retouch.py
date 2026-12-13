"""Verify a single shared armline key replacement in process, using all affected frames at 60 Hz."""
from selftest import *
variants={
 'open':((11.7,-18.4,123),(-.25,.12,.88),(-.28,.97,-.06),(25,-14,96),17,1,3),
 'small':((10,-18.0,122.5),(-.35,.12,.86),(-.28,.97,-.06),(25,-14,96),17,1,3)}
def planfix(tag,variant,start,mat,aux):
    target=variants[variant]
    cast.LINES['hand']=target
    cast.armline.cache_clear()
    seq=cast.RLINE if tag=='R' else [(t,choices['front'].get(t,key)) for t,key in cast.YLINE]
    frames=np.zeros(len(mat),dtype='bool')
    for j,(t,k) in enumerate(seq):
        if k!='hand':continue
        lo=seq[max(0,j-1)][0];hi=seq[min(j+1,len(seq)-1)][0]
        frames|=(T[start:]>=lo)&(T[start:]<=hi)
    bone=[6,7,8,9,*range(27,42)]
    p=core.Pose(tag)
    indices=np.flatnonzero(frames)
    out=mat[indices].copy()
    for ii,j in enumerate(indices):
        cast.ribbon(float(T[start+j]),p,seq)
        out[ii,bone]=(out[ii,3]@p.skin[bone])
    return indices,out,aux[indices]
def scan(tag,variant):
    start,mat,aux=active(tag)
    idx,edits,u=planfix(tag,variant,start,mat,aux)
    np.savez(ROOT/'trial'/(tag+'_'+variant+'.npz'),idx=idx,edits=edits,u=u)
    mesh={k:a for k,a in chunks(tag)}
    A=bounds(mesh['hand.L'],edits,u)
    B=bounds(mesh['arm.L'],edits,u)
    results={}
    for k in ['mic','hand.R','arm.R','face']:
        D=bounds(mesh[k],edits,u)
        for name,prev in [('hand.L',A),('arm.L',B)]:
            if name=='arm.L' and k=='face':continue
            gap=np.maximum(D[:,0]-prev[:,1],prev[:,0]-D[:,1]).max(1)
            todo=np.flatnonzero(gap<.3)
            hits=[]
            for j in todo:
                a=evaluate(mesh[name],edits[j],u[j]);b=evaluate(mesh[k],edits[j],u[j])
                z,c,l=intersect(a,b)
                gap[j]=z
                if c:hits.append(dict(f=int(idx[j]+start),t=round(float(T[idx[j]+start]),5),span_cm=round(float(norm(l[1]-l[0])),3)))
            label=name+' / '+k
            results[label]=dict(checked=len(todo),min_gap_cm=round(float(gap.min()),4),hits=timegroups(hits))
            print(tag,variant,len(idx),label,results[label],flush=True)
    (ROOT/(tag+'_'+variant+'.json')).write_text(json.dumps(dict(actor=tag,target=variants[variant],frames=len(idx),results=results),indent=1))
    note(f'{tag} 本地替代 {variant} 核验 {len(idx)} 帧，交叉 {[(k,v["hits"]) for k,v in results.items() if v["hits"]]}。')
if __name__=='__main__':
    name=sys.argv[1] if len(sys.argv)>1 else 'open'
    note(f'PID {os.getpid()} python retouch.py {name}，仅内存试验将 hand 腕位放到 ({variants[name][0]})，CPU 1。')
    for tag in 'YR':scan(tag,name)
