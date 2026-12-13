"""Reconstruct four turns of the conversation on the surface of the V18 pad.

The page is single-sided. Breaks in time are edits across closeups. The reverse is
never a writing surface. 1 & 3 are visible in their entirety, 2 & 4 enter at the
last kana. Shadow & dressing live with the shot, not with this rig.
"""
from pathlib import Path
from math import pi
import sys,datetime,os,json,hashlib
outdir=Path(__file__).resolve().parent
film=outdir.parents[1]
sys.path[0:0]=[str(outdir.parent),str(outdir.parent/'resonance')]
from snapshot10 import solve
from ward import *
from stationery import Mesh,W,H
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as SO
from checkward import mesh
from wardproof import distbox,distance_marker
def note(*args):
    s=datetime.now().astimezone().isoformat(timespec='seconds')+'  PAD/4  '+' '.join(map(str,args))
    for p in (outdir,film):
        with (p/'HANDOFF.md').open('a',encoding='utf8') as f:print(s,file=f)
    print(s,flush=True)
def keep(name,d):
    p=outdir/(name+'.npz')
    tmp=p.with_suffix('.new.npz');np.savez_compressed(tmp,**d);os.replace(tmp,p)
    return hashlib.sha256(p.read_bytes()).hexdigest()
def norm0(v):return float(np.linalg.norm(v))
F1,F2,F3,F4=3312,3794,3978,4297
# F2 and F4 are cuts on the contact of a pen, never a dissolve between unconnected poses.
OFFSET2=366
OFFSET4=134
def pagegeometry():
    raw=dict(np.load(outdir.parent/'fold/sheet.npz'))
    cut=int(raw['base_count']);mid=int(raw['sep'])
    book=Mesh()
    def copy(a,b,dx,tag):
        tri=raw['tris'][a:b]
        first=int(tri.min());last=int(tri.max())+1
        p=raw['verts'][first:last].copy()
        p[:,0]+=dx
        n=len(book.t); idx=len(book.p)
        book.p.extend(p);book.t.extend(tri-first+idx)
        book.v.extend(raw['value'][first:last])
        if tag<0:book.id.extend(raw['part'][first:last])
        else:book.id.extend([tag]*len(p))
        return n
    copy(0,cut,0,-1)
    paths=json.loads((outdir/'paths/paths.json').read_text('utf-8-sig'))
    milestones=[]
    traces={}
    def line(page):
        strokes=paths[str(page)]
        record=[]
        # Pressure follows each character. Segments overlap a little at every joint.
        for j,path in enumerate(strokes):
            p=np.asarray(path,dtype=float)
            assert len(p)>=2 and np.max(np.abs(p[:,0]))<6.2 and np.max(np.abs(p[:,1]))<9.55
            dp=np.linalg.norm(np.diff(p,axis=0),axis=1)
            p=p[np.r_[True,dp>.0001]]
            if len(p)<2:continue
            L=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            rec=[(0.,len(book.t),*p[0])]
            for k,(v,w) in enumerate(zip(p,p[1:])):
                d=w-v;length=norm0(d);u=d/length;side=np.array([-u[1],u[0]])
                n=max(1,int(np.ceil(length/.063)))
                for h in range(n):
                    a=v+d*h/n;b=v+d*(h+1)/n
                    f0=(L[k]+length*h/n)/L[-1];f1=(L[k]+length*(h+1)/n)/L[-1]
                    def radius(v):
                        return (.064 if page==2 else .069)*(.69+.43*np.sin(pi*min(1.,max(0.,v)))**.45+.08*np.sin(j+5*v)+.1*(.5-v))
                    r=radius(f0);s=radius(f1)
                    verts=(a-r*(side+.59*u),b+s*(.69*u-side),b+s*(.69*u+side),a+r*(side-.59*u))
                    book.piece([(x,-.187,z) for x,z in verts],[(0,1,2),(0,2,3)],1+page,0.)
                    rec.append((L[k]+length*(h+1)/n,len(book.t),*b))
            record.append(np.asarray(rec))
        traces[page]=record
    milestones.append(len(book.t))
    copy(cut,mid,-2.36,2)
    milestones.append(len(book.t));line(2)
    milestones.append(len(book.t));copy(mid,len(raw['tris']),2.13,4)
    milestones.append(len(book.t));line(4)
    milestones.append(len(book.t))
    shape=dict(verts=np.asarray(book.p,'f4'),tris=np.asarray(book.t,'u4'),part=np.asarray(book.id,'i4'),value=np.asarray(book.v,'f4'),
               base_count=np.int32(cut),sep=np.int32(mid),edges=np.asarray(milestones,'i4'))
    note('folio',milestones,'final strokes',[(k,len(v),[vv[-1,[0,2,3]].round(3).tolist() for vv in v[-4:]])for k,v in traces.items()])
    return shape,milestones,traces
def time_map():
    # Preserve every original contact time on visible strokes of 1 and 3.
    # Mid-sentence time elisions occur on 63.233.. and 71.616.. .
    at=np.arange(27072)
    at[F2:3946]+=OFFSET2
    at[F4:4630]-=OFFSET4
    return at
def path_for_letters(strokes,length,nb):
    r=strokes[-nb:]
    # Lift between strokes, following a shallow curve over each non-writing gap.
    du=np.array([x[-1,0] for x in r])
    air=np.array([max(5,min(10,round(2.7*norm0(x[-1,2:]-y[0,2:])))) for x,y in zip(r,r[1:])],dtype=int)
    remaining=length-int(air.sum())-1
    spans=np.maximum(3,np.rint((remaining*(du**.85)/(du**.85).sum())).astype(int))
    spans[np.argmax(spans)]+=remaining-int(spans.sum())
    assert np.min(spans)>=3
    outputs=[]
    for j,(trace,n) in enumerate(zip(r,spans)):
        if j:
            for h in np.arange(1,air[j-1])/air[j-1]:
                pt=r[j-1][-1,2:]*(1-h)+trace[0,2:]*h
                pt+=np.array((.025,.083))*np.sin(pi*h)
                outputs.append((*pt,-.187-.35*np.sin(pi*h),int(trace[0,1]),False))
        ease=np.linspace(0,1,n+1)
        s=(ease-.79*np.sin(2*pi*ease)/(2*pi))*trace[-1,0]
        for v in s:
            i=int(np.argmin(abs(trace[:,0]-v)))
            x,z=trace[i,2:]
            outputs.append((x,z,-.187,int(trace[i,1]),True))
    assert len(outputs)==length
    return np.array(outputs)
def bcurve(t,lo,hi):
    n=np.clip((t-lo)/(hi-lo),0.,1.);return n*n*(3.-2*n)
def performance(edges,tracks):
    before=dict(np.load(outdir.parent/'fold/B.npz',allow_pickle=False))
    take={k:v.copy() for k,v in before.items()}
    idx=time_map()
    for k,v in take.items():
        if v.ndim and v.shape[0]==len(idx):take[k][:]=before[k][idx]
    frames=np.arange(len(idx));secs=frames/60.
    # As she releases the book, recover the earlier head motion before the first vocal attempt.
    section=np.arange(4630,4810)
    mapped=section-OFFSET4*(1.-bcurve(section,4630,4810))
    a=mapped.astype(int);b=a+1;p=mapped-a
    for k in ('q','loc','focus','jaw'):
        data=before[k];v=data[a];w=data[b]
        if k=='q':
            w=w*np.where(np.sum(v*w,axis=-1,keepdims=True)<0,-1,1)
        blend=p.reshape((len(a),)+(1,)*(v.ndim-1))
        val=v*(1-blend)+w*blend
        if k=='q':val/=np.linalg.norm(val,axis=-1,keepdims=True)
        take[k][section]=val
    take['show_pen'][:]=before['show_pen'][idx]
    take['show_paper'][:]=before['show_paper'][idx]
    # Time settling above is outside the final visible pen and paper interval.
    assert not take['show_pen'][section].any() or np.all(mapped[np.flatnonzero(take['show_pen'][section])]<4446.)
    leaf=1+(frames>=F2).astype('i4')+(frames>=F3).astype('i4')+(frames>=F4).astype('i4')
    take['leaf']=np.where(take['show_paper'],leaf,0).astype('i4')
    take['index']=idx
    take['ink_first'][:]=np.take(edges,leaf-1)
    take['ink_end'][:]=np.take(edges,leaf)
    one_mask=leaf==1
    take['ink_end'][one_mask]=np.minimum(edges[1],before['ink_end'][one_mask])
    m=leaf==3
    take['ink_end'][m]=edges[2]+np.maximum(0,before['ink_end'][m]-edges[1])
    take['drawing'][(leaf==2)|(leaf==4)]=False
    # Solve the hand from the target in the instantaneous frame of the page.
    change=np.zeros((len(frames),3))
    change[:,0]=-2.36*window_all(secs,56.47,56.95,60.1,60.55)+2.13*window_all(secs,67.28,67.76,70.21,70.5)
    change[take['drawing'],1]=.007 # f32 face is -.187 cm. Old nib was at -.194 cm.
    for j,k,l,sz in [(2,F2,4212-OFFSET2,2),(4,F4,4212+OFFSET4,3)]:
        motion=path_for_letters(tracks[j],l-k+1,sz)
        s=slice(k,l+1)
        inv=np.linalg.inv(take['paper'][s].astype('f8'))
        target=motion[:,[0,2,1]]
        actual=(inv@take['pen'][s])[:,:3,3]
        change[s]=target-actual
        extra=17
        fade=1.-bcurve(np.arange(1,extra+1),0,extra)
        change[l+1:l+1+extra]=change[l]*fade[:,None]
        take['drawing'][s]=motion[:,4].astype(bool)
        take['ink_end'][s]=motion[:,3].astype('i4')
        note('insert',j,k,l,'ink',int(motion[0,3]),int(motion[-1,3]),'path change',norm(change[s]).max())
    take['ink_end'][~take['show_paper']]=edges[0]
    take['ink_first'][~take['show_paper']]=edges[0]
    r,G=one(take)
    live=np.flatnonzero(norm(change[fr])>1.e-7)
    left=coord(G,9);right=coord(G,16)
    shift=mul(take['paper'][fr,:3,:3],change[fr])
    res=solve(r,G,[(points(left),rot(left)),(points(right)+shift,rot(right))])
    assert np.max(res[1,live,1])<.005
    q=rots(r)
    k=fr[live]
    local=q[live,14:17]
    vals=np.where((take['q'][k,14:17]*local).sum(-1,keepdims=True)<0,-local,local)
    take['q'][k,14:17]=vals
    take['pen'][k,:3,3]+=shift[live]
    take['focus'][k,3]+=shift[live]
    take['focus'][k,5]+=shift[live]
    note('IK max reach error cm',res[1,live,1].max(),'bend',res[1,live,2].max())
    return take
def window_all(v,a,b,c,d):return bcurve(v,a,b)*(1-bcurve(v,c,d))
def verify(take,shape):
    r,G=one(take)
    test=[]
    for page in range(1,5):
        kk=np.flatnonzero(take['leaf']==page)
        dz=take['drawing'][kk];draw=kk[dz]
        assert len(draw)>0 and np.min(np.diff(take['ink_end'][kk]))>=0
        tip=(np.linalg.inv(take['paper'][draw])@take['pen'][draw])[:,:3,3]
        error=np.max(np.abs(tip[:,1]+.187))
        assert error<.002
        i=draw-start
        W0=np.linalg.inv(take['pen'][draw])[:,None]@G[i]
        v,joint=mesh('W.Hand.R',W0,7)
        d=distance_marker(v)
        dots=[np.round(10*d[:,joint==i].min(axis=1).max(),3) for i in (45,48,51)]
        p=xform((np.linalg.inv(take['paper'][draw])@take['pen'][draw])[:,None],v)
        paper_gap=distbox(p,[0.,0.,0.],[W/2,.162,H/2]).min()
        interval=SO.from_matrix((r[i[1:],14:17]@r[i[:-1],14:17].swapaxes(-1,-2)).reshape(-1,3,3)).magnitude().reshape(-1,3)
        delta=np.degrees(interval)/(np.diff(i))[:,None]
        item=dict(page=page,first=int(kk[0]),last=int(kk[-1]),draw=[int(draw[0]),int(draw[-1])],inked=len(draw),
                  grip_max_mm=np.array(dots).tolist(),nib_error_mm=round(float(10*error),6),min_clearance_mm=round(float(paper_gap*10),4),degrees_per_f=delta.max(axis=0).round(2).tolist())
        note(item)
        test.append(item)
    return test
if __name__=='__main__':
    note('begin',os.getpid(),sys.executable,'-B pad/leaves/quarto.py')
    sh,ed,tr=pagegeometry()
    take=performance(ed,tr)
    stats=verify(take,sh)
    stats={'pages':stats,'sheet':keep('sheet',sh),'take':keep('take',take),'edges':ed}
    (outdir/'verified.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
    note('ready',stats['sheet'],stats['take'],'next projected review')
