"""Recheck proposed free-arm local poses across the duet, without affecting any other process."""
from ward import *
from images import render,assemble
def dressed(tag):
    st,mat,aux=active(tag)
    m=np.load(ROOT/'trial'/(tag+'_tailor.npy'),mmap_mode='r')
    assert len(m)==len(mat)
    return st,m,aux
def rehearse():
    note(f'PID {os.getpid()} python final_stage.py，试衣后全同台段逐帧复验，含肩部与双臂。')
    mesh={k:dict(chunks(k)) for k in 'YR'}
    A={k:dressed(k) for k in 'YR'}
    snap={k:(m[first-st:],u[first-st:]) for k,(st,m,u) in A.items()}
    D={}
    for tag in 'YR':
        m,u=snap[tag]
        for name,a in mesh[tag].items():D[tag+name]=bounds(a,m,u)
    jobs={};data={}
    pairs=[('Y',a,'R',b) for a,b in product(parts,repeat=2)]
    pairs.extend([(k,'arm.L',k,b) for k in 'YR' for b in ['hand.R','arm.R','mic']])
    for x,a,y,b in pairs:
        z=D[x+a];w=D[y+b]
        gap=np.maximum(z[:,0]-w[:,1],w[:,0]-z[:,1]).max(1)
        hits=np.flatnonzero(gap<0.01)
        for f in hits:jobs.setdefault(f,[]).append((x,a,y,b))
        data[x+a+'/'+y+b]=dict(coarse=len(hits),narrow=0,hits=[])
    for i,j in enumerate(sorted(jobs)):
        cache={}
        def get(tag,name):
            if (tag,name) not in cache:
                m,u=snap[tag]
                cache[tag,name]=evaluate(mesh[tag][name],m[j],u[j])
            return cache[tag,name]
        for x,a,y,b in jobs[j]:
            z,c,l=intersect(get(x,a),get(y,b))
            d=data[x+a+'/'+y+b]
            if z<=0:d['narrow']+=1
            if c:d['hits'].append(dict(f=int(j+first),t=round(float(T[j+first]),5),span_cm=round(float(norm(l[1]-l[0])),3)))
    clean={k:dict(coarse=d['coarse'],narrow=d['narrow'],ranges=timegroups(d['hits'])) for k,d in data.items() if d['coarse']}
    (ROOT/'fit.json').write_text(json.dumps(dict(changes=settings,ylines=choices['front'],tests=clean,frames=N-first,groups_per_frame=len(pairs)),indent=1))
    note(f'试衣后完整同台逐面检查，{len(pairs)} 组/帧 × {N-first}，交叉 {[(k,d["ranges"]) for k,d in clean.items() if d["ranges"]]}，详见 fit.json。')
    tiles=[]
    for t in [251.25,253.2,295.43,297.9,301.8,302.7,309.88,311.36,315.9,327.8,329.3,331.53,334.5,337.5,362.85,372.5,377.21,379.53,380.35,381.17,382.48,384.3,389.52,446.87]:
        j=round(t*60)-first
        center=(snap['Y'][0][j,0,:,3]+snap['R'][0][j,0,:,3])*.5;center[2]=83.
        if t==251.25:el=6;az=-10;span=199.
        elif t==380.35:el=46;az=-13;span=183.
        else:el=6;az=0;span=183.
        img=render(mesh,{k:(m[j],u[j]) for k,(m,u) in snap.items()},center,w=333,h=202,span=span,az=az,el=el)
        tiles.append((f'{t:.3f}',img))
    assemble(tiles,4,'sing.jpg')
    examples=[('Y',258.5),('Y',361.8),('Y',349.42),('Y',401.4),('R',204.46),('R',367.2),('R',396.1),('R',418.05)]
    compare=[]
    one={k:active(k) for k in 'YR'}
    for row in [examples[:4],examples[4:]]:
        for label,acting in [('original',one),('fitted',A)]:
            for k,t in row:
                st,m,u=acting[k];j=round(t*60)-st
                center=m[j,0,:,3].copy();center[2]=103.
                tile=render(mesh,{k:(m[j],u[j])},center,w=233,h=278,span=121.,az=np.rad2deg(np.arctan2(m[j,0,1,0],m[j,0,0,0]))-21,el=9)
                compare.append((f'{k} {t:.3f}   {label}',tile))
    assemble(compare,4,'fitting.jpg')
if __name__=='__main__':rehearse()
