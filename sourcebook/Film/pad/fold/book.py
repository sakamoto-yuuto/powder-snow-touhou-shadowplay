"""Single-sided, spiral-bound pad. Ink is part of the real front face, in two vertical columns."""
from pathlib import Path
from datetime import datetime
import sys,os,json
import numpy as np
p=Path(__file__).resolve().parent
root=p.parents[1]
sys.path[:0]=[str(p.parent),str(p.parent/'resonance')]
from ward import *
from stationery import Mesh,W,H
from snapshot10 import solve
def note(*args):
    line=' '.join(map(str,args))
    print(line,flush=True)
    with (root/'HANDOFF.md').open('a',encoding='utf8') as f:print(datetime.now().astimezone().isoformat(timespec='seconds'),line,file=f)
def savepack(path,**kwargs):
    tmp=path.with_suffix('.next.npz')
    np.savez_compressed(tmp,**kwargs)
    os.replace(tmp,path)
def make():
    m=Mesh()
    m.box(0,0.,0,W,.261,H,0,0.)
    # Front leaf and the dark cloth on the reverse; the reinforced top-right corner is unique.
    m.box(0,-.139,-.03,W-.54,.046,H-.61,1,1.)
    m.box(0,.139,-.03,W-.52,.046,H-.58,1,.985)
    m.box(0,.165,-.03,W-.738,.027,H-.78,0,.135)
    for f in (-1.,1.):
        m.box(0,.174*f,H/2-.94,W-.44,.024,.071,1,float(f>0))
        for x in (-6.,-4.,-2.,0.,2.,4.,6.):
            m.box(x,0,H/2+.15,.18,.49,.18,0,0.)
            m.box(x,0,H/2-.18,.184,.483,.8,0,0.)
            m.box(x,.253*f,H/2-.5,.39,.023,.244,0,float(f>0))
    a,b=7.795,9.911
    for f in (-1.,1.):
        m.piece([(x,.206*f,z) for x,z in [(a-1.42,b),(a,b),(a,b-1.42)]],[(0,1,2)],0,0. if f<0 else 1.)
    # Discard the entire second set of glyphs. Two previous lines are now two columns.
    source=dict(np.load(p.parent/'paper.npz'))
    start0=int(source['base_count'])
    offset=len(m.t)
    for j in range(start0,len(source['tris']),4):
        tr=source['tris'][j:j+2]
        vv=source['verts'][int(tr.min()):int(tr.max())+1].astype(float)
        assert (vv[:,1]<-.18).all()
        vv[:,0]+=2.65 if j<1168 else -2.30
        m.piece(vv,tr-tr.min(),2 if j<1168 else 3,0.)
    out=dict(verts=np.asarray(m.p,'f4'),tris=np.asarray(m.t,'u4'),part=np.asarray(m.id,'i4'),value=np.asarray(m.v,'f4'),
             base_count=np.int32(offset),sep=np.int32(offset+(1168-60)//2))
    savepack(p/'sheet.npz',**out)
    return offset
def warp(q,angleZ=48.,dx=11.,dy=-1.,test=False):
    R,G=one(q)
    sl=slice(start,end+1)
    wrist=coord(G,9)
    page0=q['paper'][sl].astype(float)
    neutral=np.linalg.inv(wrist)@page0
    # Keep the near corner under the same thumb. Swing from the elbow, rotate the forearm,
    # and place the man obliquely to her right, outside the bed.
    a=window(60.35,61.89,65.65,67.225)+window(70.32,71.14,72.21,73.245)
    z=curve((60.32,0.),(61.03,14.),(61.49,37.),(61.94,angleZ+2.),(62.48,angleZ),(64.52,angleZ-1.),(65.63,angleZ+2.),(66.27,36.),(66.84,9.),(67.28,0.),
            (70.29,0.),(70.63,19.),(71.15,angleZ),(71.67,angleZ+1.),(72.12,angleZ),(72.43,32.),(72.99,8.),(73.22,0.))
    orig=points(wrist)
    aim=orig+vec(dx*a,dy*a,-.5*a)
    orientation=euler(0,0,z)@rot(wrist)
    page=tx(orientation,aim)@neutral
    pose=R.copy()
    stats=solve(pose,G,[(aim,orientation)])[0]
    bend=stats[:,2]
    hit=stats[:,1]
    diff=Rot.from_matrix((pose[1:,7:10]@pose[:-1,7:10].swapaxes(-1,-2)).reshape(-1,3,3)).magnitude().reshape(-1,3)*(180/np.pi)
    inx=np.flatnonzero(z>.01)
    h=stats[inx,3]
    if test==True:
        print(angleZ,dx,dy,'pos/bend/roll',round(hit[inx].max(),2),round(bend[inx].max(),1),round(bend[inx].mean(),1),np.round([h.min(),h.max()],1),'delta',diff[inx].max(0).round(2),'worst',t[inx[bend[inx].argmax()]])
        return
    R[:,7:10]=pose[:,7:10]
    # Layout-only proof, before the tripod grip data is available.
    if test=='old':
        rh=coord(G,16)
        shift=axis(page,0)*(2.65*window(56.58,57.,60.09,60.41)-2.3*window(67.38,67.72,70.20,70.38))[:,None]
        fix=R.copy()
        solve(fix,G,[(points(wrist),rot(wrist)),(points(rh)+shift,rot(rh))])
        f=norm(shift)>.00001
        q['q'][fr[f],14:17]=rots(fix)[f,14:17]
        q['pen'][fr[f],:3,3]+=shift[f]
        q['focus'][fr[f],3]+=shift[f]
        q['focus'][fr[f],5]+=shift[f]
    G2=fk(R,q['loc'][sl])
    page=coord(G2,9)@neutral
    f0=(z>0)
    out=rots(R)
    k=fr[f0]
    q['q'][k,7:10]=out[f0,7:10]
    q['paper'][k]=page[f0]
    q['focus'][k,2]=points(page)[f0]
    q['focus'][k,4]=points(coord(G2,9))[f0]
    if 'paper_view' in q:q['paper_view'][:]=q['paper']
    base=make()
    q['ink_first'][:]=base
    # On the next line the whole previous column remains in the index buffer.
    q['ink_end'][:]=base+np.maximum(0,q['ink_end'].astype('i4')-60)//2
    a=np.arange(3314,4480)
    assert np.all(np.diff(q['ink_end'][a][q['show_paper'][a]>0])>=0)
    check={'front_z_frame':[-page[at(tt),:3,1].round(3).astype(float) for tt in (57.5,62.33,65.44,67.77,69.12,71.57)],'peak_wrist':bend[inx].max(),'mean_wrist':bend[inx].mean(),'peak_extend':hit[inx].max(),'delta_rotation':diff[inx].max(0)}
    check={n:np.asarray(k).round(4).tolist() for n,k in check.items()}
    print(check)
    return q,check
def run(name,out,trial):
    note('本机',os.getpid(),'pad/fold/book.py',name,out,'试算' if trial else '实作')
    q=dict(np.load(p.parent/'resonance'/(name+'.npz')))
    if trial:
        for dz,dx,dy in [(55,10,0),(61,13,-1),(64,14,-1),(68,16,2),(69,20,3),(74,20,5),(72,18,4),(78,23,5)]:
            warp(q,dz,dx,dy,True)
        return
    r,check=warp(q,test=('old' if name=='Q11' else False))
    savepack(p/(out+'.npz'),**r)
    (p/(out+'.json')).write_text(json.dumps(check,indent=2))
    note('新单面纸'+out,'写入',p,'完成，下一步看实拍片。')
if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],'trial' in sys.argv)
