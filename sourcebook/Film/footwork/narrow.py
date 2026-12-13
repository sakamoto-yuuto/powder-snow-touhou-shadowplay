"""Narrow phase over cross-actor triangles, including auxiliary stage microphone geometry."""
from bounds import *
check=C.CDLL(str(ROOT/'cross.dll'))
check.deform.argtypes=[C.c_int,*([ptr]*4),C.c_float,ptr,ptr,ptr]
check.deform.restype=None
check.extent.argtypes=[C.c_int,ptr,C.c_int,ptr,ptr,ptr];check.extent.restype=None
check.intersections.argtypes=[ptr,ptr,C.c_int,ptr,ptr,C.c_int,ptr];check.intersections.restype=C.c_int
def evaluate(a,m,aux):
    v=np.empty_like(a.v);e=np.empty((2,len(axes)),'f4')
    assert a.v.dtype==a.w.dtype==m.dtype==aux.dtype=='f4'
    assert a.tri.dtype=='u4' and a.ids.dtype=='u2' and a.tag.dtype=='i4'
    check.deform(len(v),ar(a.v),ar(a.ids),ar(a.w),ar(a.tag),a.lip,ar(m),ar(aux),ar(v))
    check.extent(len(v),ar(v),len(axes),ar(axes),ar(e[0]),ar(e[1]))
    return SimpleNamespace(v=v,tri=a.tri,e=e)
def intersect(a,b):
    sep=np.maximum(a.e[0]-b.e[1],b.e[0]-a.e[1])
    gap=float(sep.max())
    if gap>0:return gap,0,None
    lim=np.array([np.maximum(a.e[0,:3],b.e[0,:3]),np.minimum(a.e[1,:3],b.e[1,:3])],dtype='f4')
    n=check.intersections(ar(a.v),ar(a.tri),len(a.tri),ar(b.v),ar(b.tri),len(b.tri),ar(lim))
    return gap,n,lim if n else None
def test():
    a=SimpleNamespace(v=np.asarray([[0,0,0],[1,0,0],[0,1,0]],'f4'),tri=np.asarray([[0,1,2]],'u4'),e=np.zeros((2,len(axes)),'f4'))
    b=SimpleNamespace(v=np.asarray([[.2,.1,-1],[.5,.2,1],[.1,.2,1]],'f4'),tri=a.tri,e=a.e)
    a.e[:]=np.asarray([[-2],[2]])
    assert intersect(a,b)[1]==2,intersect(a,b)
    b.v[:,0]+=1.1
    assert intersect(a,b)[1]==0
    note('单测成立，同箱交叉返回两个边交点，错位返回零。')
def main():
    note(f'PID {os.getpid()} python narrow.py > narrow.log，CPU 1，逐帧实际风、笑、口型、手及裙、麦克风跨人交点检查。')
    test()
    D=dict(np.load(ROOT/'trial'/'bounds.npz'))
    mesh={tag:dict(chunks(tag)) for tag in 'YR'}
    snap={tag:read(tag) for tag in 'YR'}
    gaps={};crossings={};timeline=[[] for _ in range(N-first)];coarse={}
    for x,y in product(parts,repeat=2):
        A=D['Y'+x];B=D['R'+y]
        gap=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        frames=np.flatnonzero(gap<1.)
        gaps[x,y]=gap;coarse[x,y]=len(frames)
        for f in frames:timeline[f].append((x,y))
    nprecise=0;nframes=0
    for f,pairs in enumerate(timeline):
        if not pairs:continue
        cache={}
        def get(tag,name):
            if (tag,name) not in cache:
                m,u=snap[tag]
                a=evaluate(mesh[tag][name],m[f],u[f])
                assert (a.e[0]>=D[tag+name][f,0]-.0001).all() and (a.e[1]<=D[tag+name][f,1]+.0001).all(),(f,tag,name)
                cache[tag,name]=a
            return cache[tag,name]
        for x,y in pairs:
            a=get('Y',x);b=get('R',y)
            gap,count,lim=intersect(a,b);gaps[x,y][f]=gap
            if gap<=0:nprecise+=1
            if count:
                crossings.setdefault(x+' / '+y,[]).append(dict(f=int(f+first),t=round(float(T[f+first]),5),hits=count,box=np.round(lim.astype(float),3).tolist(),span_cm=round(float(norm(np.diff(lim,axis=0)[0])),3)))
        nframes+=1
        if nframes%200==0:print('frame',f+first,'t',T[f+first],nframes,'frames,',nprecise,'box tests, hits',{k:len(v) for k,v in crossings.items()},flush=True)
    path=ROOT/'crossings.json'
    path.write_text(json.dumps(crossings,indent=1))
    tentative={}
    for (x,y),z in gaps.items():
        if not coarse[x,y]:continue
        near=np.flatnonzero(z<=0.)
        label=x+' / '+y
        entries=crossings.get(label,[])
        hits=intervals(np.asarray([d['f']-first for d in entries]))
        biggest=max(entries,key=lambda row:row['span_cm']) if entries else None
        print(label,'axis sep lower bound',float(z.min()),'broad',coarse[x,y],'narrow',len(near),'hits',hits,'largest',biggest)
        tentative[label]=dict(first_axis=coarse[x,y],tested_frames=len(near),min_axial_sep_cm=round(float(z.min()),4),actual=hits,widest_contact=biggest)
    (ROOT/'close.json').write_text(json.dumps(dict(inputs=json.loads((ROOT/'trial'/'snapshot.json').read_text()),times=[251.05,float(T[-1])],total_common_frames=N-first,broadphase_pairs=len(gaps),candidates=sum(coarse.values()),triangle_passes=nprecise,tests=tentative),indent=1))
    note(f'三角交叉检查完成，{N-first} 帧 ×100 部位，候选 {sum(coarse.values())}，进树 {nprecise}，交叉 {[(k,len(v)) for k,v in crossings.items()]}。详见 close.json 及 crossings.json。')
if __name__=='__main__':main()
