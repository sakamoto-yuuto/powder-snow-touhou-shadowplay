"""Additional hand/finger/forearm contact and motion regression checks."""
from surfaces import *
from collections import defaultdict
from race.wood import guide as corrected
log('CPU1 & $py -B review.py，服装与手指、前臂、躯干重心独立回归。')
a=Actor('B','probe')
pairs=[]
for side in ('L','R'):
    key='B.hand.'+side
    own_arm='B.arm.'+side
    for n,b in a.parts.items():
        if n in (key,own_arm) or (side=='R' and n.endswith('hand.L')):continue
        pairs.append((a.parts[key],b))
    dom=a.bones[np.arange(len(a.bones)),a.weights.argmax(axis=1)]
    faces=a.parts[own_arm].f
    subset=faces[(dom[faces]==(8 if side=='L' else 15)).all(axis=1)]
    forearm=Body('B.forearm.'+side,a.points,subset)
    a.tips[forearm.key]=forearm
    for part in ('B.legs','B.torso','B.face','B.cap'):
        pairs.append((forearm,a.parts[part]))
    tips=[q for q in a.tips.values() if '.hand.'+side+'.' in q.key]
    pairs.extend(combinations(tips,2))
unchanged=np.array([k for k in range(58) if k not in (7,8,9,14,15,16)])
unmoved=[0,1,2,3,4,5,6,10,11,12,13,17,18,19,20,21,22,23,24,25,26,42]
hits=defaultdict(list)
arms=[]
for j,t in enumerate(np.arange(25869,26806)/60.):
    base=actor_run(t,'B')
    old,new=base.skin.copy(),base.B.copy()
    q=corrected(t,base)
    assert np.allclose(q.B[unchanged],new[unchanged],atol=1.e-12)
    assert np.max(abs(q.skin[unmoved]-old[unmoved]))<1.e-10
    if t>=445.18:
        # The cubic easing extends by two sub-millimetre settling frames.
        palm_delta=np.linalg.norm(q.skin[16,:3,3]-old[16,:3,3])
        assert palm_delta<.0072
        if j+25869>=26713:assert np.max(abs(q.skin[[14,15,16,*range(43,58)]]-old[[14,15,16,*range(43,58)]]))<1.e-10
    a.pose(t,pose=q)
    for x,y in pairs:
        row=x.query(y,t,1.e-6)
        if row:hits[x.key+'/'+y.key].append(row)
    arms.append(q.q()[[7,8,9,14,15,16]])
    if j%120==0:print(j,t,{k:len(v) for k,v in hits.items()},flush=True)
angles=np.degrees(2.*np.arccos(np.minimum(1.,abs((np.asarray(arms)[1:]*np.asarray(arms)[:-1]).sum(-1)))))
peak=angles.max(0)
(HERE/'review.json').write_text(json.dumps(dict(pairs=[(x.key,y.key) for x,y in pairs],hits=hits,peak_per_frame=peak.tolist()),indent=1))
log(f'回归完 {len(pairs)*len(arms)} 组，碰撞 '+str({k:len(v) for k,v in hits.items()})+f'，原躯干和第26713帧起伸手不变，角峰 {peak}。下一步交图。')
