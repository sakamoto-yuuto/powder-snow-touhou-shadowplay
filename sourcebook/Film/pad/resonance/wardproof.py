"""Recheck the actual exported archive; no data are pulled from the generator."""
from ward import *
import json,hashlib
from pressure import read
from sleeve import measure
from clearance import prepare,headroom
from checkward import mesh
def deg(A):return np.degrees(Rot.from_matrix(A.reshape(-1,3,3)).magnitude()).reshape(A.shape[:-2])
def val(a):return float(np.min(a)),float(np.max(a))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def persist(info,name):
    (here/(name+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    log(name+'.json 已导出，下一步确认最小间距。')
    print(name,info,flush=True)
def verify(q,R,G):
    assert set(q)==set(source)
    for k,v in q.items():
        assert source[k].dtype==v.dtype and source[k].shape==v.shape,k
        if v.dtype.kind=='f':assert np.isfinite(v).all(),k
    constant=['loc','jaw','write','drawing','source_time','fps','focus_names']
    for key in constant:assert np.array_equal(q[key],source[key]),key
    for key in ('ink_first','ink_end','sheet','show_paper'):
        assert np.array_equal(q[key][:4408],source[key][:4408])
        assert np.array_equal(q[key][4496:],source[key][4496:])
        assert np.all(q[key][4408:4496]==q[key][4407])
    assert np.all(q['show_pen'][4398:4445])
    assert np.array_equal(q['focus'][:,[0,1,6]],source['focus'][:,[0,1,6]])
    fixed=[*range(6),*range(10,14),*range(17,27),42]
    assert np.array_equal(source['q'][:,fixed],q['q'][:,fixed])
    assert np.array_equal(source['q'][:round(86.23*60),6],q['q'][:round(86.23*60),6])
    a,b=round(264.63*60),round(269.9*60)
    for name in ('q','focus','paper','pen','loc','jaw'):
        assert np.array_equal(q[name][a:b],q[name][np.rint(source['source_time'][a:b]*60).astype(int)]),name
    report=dict(files={str(p):digest(p) for p in (here/'Q.npz',here.parent/'Q.npz',here/'tray.npz')},fields=len(q),unchanged=constant,recall_frames=b-a,performance_frames=N,writing_frames=int(q['drawing'].sum()),clock=int(q['fps']))
    oldR,oldG=one(source)
    for label,r,g in [('original',oldR,oldG),('revised',R,G)]:
        st={}
        for j in (9,16):
            a=angle(axis(coord(g,j-1)),axis(coord(g,j)))
            st[str(j)]={ph:round(float(a[(t>=lo)&(t<hi)].max()),4) for ph,lo,hi in [('total',37.2,91),('pickup',55.2,56.8),('writing',57.1,60.3),('first_page',60.3,66.67),('reply',67.5,70.5),('let_go',72.12,74.1),('shake',74.1,76.65),('press',86.5,90.62)]}
        d=deg(r[:-1].swapaxes(-1,-2)@r[1:])
        st['peak_rotation_deg_per_frame']=float(d.max())
        st['peak_bone']=int(np.argmax(d)%58)
        st['zero_finger_steps_held']=int(np.sum(d[(t[:-1]>=56.35)&(t[:-1]<73.1),27:].max(1)<1e-4))
        st['total_held_steps']=int(np.sum((t[:-1]>=56.35)&(t[:-1]<73.1)))
        st['hand_separation_cm']=val(norm(points(coord(g,9))-points(coord(g,16)))[(t>=74.1)&(t<76.65)])
        report[label]=st
    held=(t>=56.03)&(t<=73.28)
    paper=q['paper'][fr].astype(float);pen=q['pen'][fr].astype(float)
    d=norm(xform(coord(G,16),nib_local)-points(pen))[held]
    report['pen_anchor_delta_cm']=float(d.max())
    heldpage=(t>=55.2)&(t<=73.45)
    d=norm(xform(coord(G,9),edge)-xform(paper,pinch))[heldpage]
    report['paper_anchor_delta_cm']=float(d.max())
    ii=q['drawing']
    def trace(pack):return points(np.linalg.inv(pack['paper'][ii].astype(float))@pack['pen'][ii].astype(float))
    report['stroke_delta_cm']=float(norm(trace(q)-trace(source)).max())
    report['tip_to_ink_cm']=val(abs(trace(q)[:,1])-.187)
    assert report['stroke_delta_cm']<3e-5
    assert report['pen_anchor_delta_cm']<3e-5
    assert report['paper_anchor_delta_cm']<3e-5
    assert report['revised']['peak_rotation_deg_per_frame']<8.
    persist(report,'integrity')

def distbox(p,center,size):
    return np.max(abs(p-center)-size,axis=-1)
def distance_marker(p):
    rings=np.array([(0,.011),(.09,.052),(.40,.079),(.57,.125),(.72,.13),(1.05,.30),(1.18,.36),
            (2,.36),(2.04,.372),(9.66,.372),(9.94,.386),(12.74,.385),(13.64,.38),(13.84,.35),(14.0,.24),(14.03,.13)])
    z=p[...,2]
    radius=np.interp(z,*rings.T)
    for a,b,r in [(1.18,1.32,.37),(9.8,10.04,.4),(13.08,13.3,.405)]:
        radius=np.where((z>=a)&(z<=b),r,radius)
    d=np.maximum(norm(p[...,:2])-radius,np.maximum(-z,z-14.03))
    # The pocket clip projects farther than the cylindrical barrel.
    clip=distbox(p,[.43,0,11.83],[.065,.11,1.30])
    hook=distbox(p,[.47,0,10.56],[.08,.11,.12])
    return np.minimum(d,np.minimum(clip,hook))

def contact(q,R,G,stride=1):
    tray=dict(np.load(here/'tray.npz'))
    invtray=np.linalg.inv(tray['local'])
    pp=q['paper'][fr].astype(float)
    bp=q['pen'][fr].astype(float)
    invp=np.linalg.inv(pp);invb=np.linalg.inv(bp)
    wi=np.arange(3312,4496)-start
    bi=np.arange(3312,4445)-start
    pick=np.arange(3312,3407)-start
    stand=invtray@G[pick].reshape(-1,4,4)
    stand=stand.reshape(len(pick),58,4,4)
    report={'pose_step':1,'vertex_stride_in_hold':stride,'transition_stride':1}
    def subarray(v):
        return float(np.min(v)),float(np.max(v))
    def span(v,i):return [round(float(np.min(v)),7),float(t[i[np.argmin(v)]])]
    for side,b,name in [('L',27,'paper'),('R',43,'pen')]:
        idx=wi if b==27 else bi
        local=(invp if b==27 else invb)[:,None]@G
        vals=[];other=[]
        for ii in np.array_split(idx,1+len(idx)//6):
            step=1 if ii[0]<=at(56.64) or ii[-1]>=at(72.85) else stride
            p,j=mesh('W.Hand.'+side,local[ii],step)
            d=distbox(p,[0.,0.,0.],[W/2,.162,H/2]) if b==27 else distance_marker(p)
            rows=[d.min(1)]
            rows.extend(d[:,(j>=n)&(j<n+3)].min(1) for n in range(b,b+15,3))
            vals.extend(np.stack(rows,1))
            if b==27:
                p2,_=mesh('W.Hand.R',local[ii],step)
                other.extend(distbox(p2,[0.,0.,0.],[W/2,.162,H/2]).min(1))
        v=np.array(vals)
        valid=((t[idx]>=55.2)&(t[idx]<=73.45)) if b==27 else ((t[idx]>=56.03)&(t[idx]<73.14))
        label=['whole_hand','thumb','index','middle','ring','little']
        report[name]={k:{'min_cm_and_time_s':span(v[:,n],idx),'held_range_cm':subarray(v[valid,n])} for n,k in enumerate(label)}
        if other:report['paper_vs_right_cm_and_time_s']=span(np.array(other),idx)
        log(f'{name} 共{len(idx)}帧，最小有向间距{v[:,0].min():.6f}cm。继续检查托板。')
    tip=np.load(here.parent/'pen.npz')['verts'].astype(float)
    v=xform((invp[bi]@bp[bi])[:,None],tip)
    db=distbox(v,[0,0,0],[W/2,.162,H/2]).min(1)
    report['pen_vs_page_cm_and_time_s']=span(db,bi)
    report['pickup_pen_vs_page_cm']=subarray(db[:47])
    pen=xform((invtray@bp[pick])[:,None],tip)
    # Short clearances to the groove are taken in actual tray space.
    traypts=xform(invtray,tray['verts'])
    support=traypts[(traypts[:,0]>=1.3799)&(traypts[:,0]<=1.9701)&(traypts[:,2]>-1.)]
    gaps=distance_marker(xform((invb[pick]@tray['local'])[:,None],support)).min(1)
    report['groove_vs_pen_cm_and_time_s']=span(gaps,pick)
    report['pickup_groove_vs_pen_cm']=subarray(gaps[:47])
    report['rest_pen_origin_range_cm']=np.ptp(points(bp[pick[:47]]),axis=0).tolist()
    for s in ('L','R'):
        base=[];groove=[]
        for ii in np.array_split(np.arange(len(pick)),18):
            h,j=mesh('W.Hand.'+s,stand[ii],1)
            base.extend((h[...,2]-tray['base']).min(1))
            groove.extend(distbox(h,[1.675,0.,-1.88],[.296,1.20,1.92]).min(1))
        report[s+'_over_tabletop_cm']=float(min(base))
        report[s+'_from_support_box_cm']=float(min(groove))
    center=xform(bp[4397-start:4445-start],[0.,0.,7.1])
    report['pen_vertical_accel_cm_s2']=val(np.diff(center[:,2],n=2)*3600)
    persist(report,'objects')
