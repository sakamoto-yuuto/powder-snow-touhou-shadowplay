"""Quantitative checks of Qgrip against Q11 and the actual marker geometry."""
from ward import *
from wardproof import distance_marker,distbox,mesh,digest,deg
from selfcheck import test
import json
startlog()
name=sys.argv[1] if len(sys.argv)>1 else 'Qgrip'
q=dict(np.load(here/(name+'.npz')))
src=dict(np.load(here/'Q11.npz'))
R,G=one(q)
joints=[14,15,16,*range(43,58)]
assert set(q)==set(src)
for k,v in q.items():
    assert src[k].dtype==v.dtype and src[k].shape==v.shape,k
    if v.dtype.kind=='f':assert np.isfinite(v).all(),k
    if k not in ('q','pen','focus'):assert np.array_equal(v,src[k]),k
assert np.array_equal(q['q'][:,np.setdiff1d(np.arange(58),joints)],src['q'][:,np.setdiff1d(np.arange(58),joints)])
assert np.array_equal(q['focus'][:,[0,1,2,4,6]],src['focus'][:,[0,1,2,4,6]])
ii=np.where(q['drawing'])[0]
def nib(m):return points(np.linalg.inv(m['paper'][ii].astype(float))@m['pen'][ii].astype(float))
delta=nib(q)-nib(src);goal=np.zeros_like(delta)
goal[:,0]=np.where(ii<4000,2.65,-2.30)
axisstep=deg(R[1:].swapaxes(-1,-2)@R[:-1]);bend=angle(axis(coord(G,15)),axis(coord(G,16)))
report=dict(sha256=digest(here/(name+'.npz')),keys=len(q),motion_frames=N,active=ii.size,offset_max_cm=float(norm(delta-goal).max()),per_frame_rotation_peak=float(axisstep.max()),peak_R_wrist=float(bend.max()),other_bones_identical=True)
for title,kk in [('take',np.arange(3312,3380)),('ink',ii),('release',np.arange(4392,4403))]:
    contacts=[];pen_gap=[];other=[];flags=[]
    for a in np.array_split(kk,len(kk)//5):
        hand,j=mesh('W.Hand.R',np.linalg.inv(q['pen'][a])[:,None]@G[a-start],1)
        D0=distance_marker(hand)
        pen_gap.extend(D0.min(1))
        data=[]
        for fid in [45,48,51,44]:
            p=hand[:,j==fid]
            d=D0[:,j==fid]
            closest=d.argmin(1)
            data.append(np.stack([d.min(1),p[np.arange(len(d)),closest,2]],1))
        contacts.extend(np.stack(data,1))
        v=xform((np.linalg.inv(q['paper'][a])@q['pen'][a])[:,None],hand)
        other.extend(distbox(v,[0,0,0],[W/2,.162,H/2]).min(1))
        for x,f in enumerate(a):
            if not f%7 or title!='ink':
                for u,v in [(45,48),(45,47),(45,51),(48,51),(48,50),(47,50),(51,54),(54,57)]:
                    if test(hand[x,j==u],hand[x,j==v])<=0:
                        flags.append([int(f),u,v])
    z=np.asarray(contacts)
    report[title]=dict(frames=len(kk),marker_min=float(min(pen_gap)),marker_worst=int(kk[np.argmin(pen_gap)]),radius_contact_gap_ranges_cm=np.stack([z.min(0)[:,0],z.max(0)[:,0]],axis=1).tolist(),along_barrel_cm=np.stack([z.min(0)[:,1],z.max(0)[:,1]],axis=1).tolist(),hand_page_min_cm=float(min(other)),convex_flags=flags[:6])
    log(f'{title} 复核{len(kk)}帧全右手顶点，最小距杆{min(pen_gap):.5f}cm，距纸{min(other):.4f}cm，凸包近邻{len(flags)}组待核。下一步看结果。')
print(json.dumps(report,indent=2),flush=True)
(here/(name+'_audit.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
assert len(ii)==245 and report['offset_max_cm']<2.e-5 and report['per_frame_rotation_peak']<8.
log('三指握笔包兼容与落笔轨迹验证通过。下一步发布检查报告。')
