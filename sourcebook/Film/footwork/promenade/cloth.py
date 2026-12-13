"""Separate the intentionally stitched inner lining from the visible skirt, lace and hem."""
from views import *
def group(tag,special='external'):
    m=st.array(tag);parts=m['mesh_parts'];ispart=(parts==6 if special=='skin' else parts==4)
    def include(name):
        if special=='skin':return 'Leg and instep' in name
        if special=='inner':return 'Inner skirt' in name
        if special=='external':return not ('Inner skirt' in name)
        if special=='petticoat':return 'petticoat' in name or 'Crinoline' in name
        if special=='dress':return not any(k in name for k in ['Inner skirt','petticoat','Crinoline'])
        return special in name
    allowed=np.array([include(n) for n in m['mesh_names']])&ispart
    use=np.repeat(allowed,np.diff(m['vert_offsets']))
    a=m['tris'];mask=use[a[:,0]]
    t=a[mask]
    t=t[(m['verts'][t,2].min(1)<94.)&(m['verts'][t,2].max(1)>48.)]
    ids,u=np.unique(t,return_inverse=True)
    return SimpleNamespace(v=np.ascontiguousarray(m['verts'][ids]),ids=np.ascontiguousarray(m['ids'][ids]),w=np.ascontiguousarray(m['weights'][ids]),tag=np.ascontiguousarray(gpu.tags(m,tag)[ids,0],dtype='i4'),tri=u.reshape(-1,3).astype('u4'),lip=0.)
def intervals(values):
    v=np.array(values)
    return [(float(x[0].round(3)),float(x[-1].round(3)),len(x)) for x in np.split(v,np.where(np.diff(v)>.025)[0]+1) if len(x)>0]
def review():
    log(f'PID {os.getpid()} python cloth.py。CPU 1，对腰内以外的各层面分别检验。')
    cast.feet=candidate
    for tag in 'YR':
        check=json.loads((HERE/'trial'/'checks.json').read_text())
        hist=check['geometry']['hits']
        rows=hist.get(tag+'skirt/'+tag+'legs')
        if rows is None:
            assert check['hash'][tag]==digest(HERE/'trial'/(tag+'.npz'))
            rows=hist.get(tag+'dress/'+tag+'upperlegs',[])
            if not rows:
                log(f'{tag} 已核对本版外裙及衬裙所有受检帧，未见表面交线。')
                continue
        g=rig(tag);print(tag,[(k,g.h[k].round(1)) for k in ['skirt.01','skirt.02','thigh.L','shin.L']])
        parts={k:group(tag,k) for k in ['dress','petticoat','skin']}
        seen={k:[] for k in parts}
        for t,c,area in rows:
            if area[0][2]>82:continue
            pose=sample(t,tag)
            a=narrow.evaluate(parts['skin'],*pose)
            for name in ['dress','petticoat']:
                b=narrow.evaluate(parts[name],*pose);gap,n,box=narrow.intersect(a,b)
                if n:
                    seen[name].append(t)
                    mid=np.mean(box,axis=0)
                    if n>150:print(tag,name,round(t,4),n,mid.round(1))
        for name in ['dress','petticoat']:
            log(f'{tag} {name} 交线 {len(seen[name])} 帧，{intervals(seen[name])}')
if __name__=='__main__':review()
