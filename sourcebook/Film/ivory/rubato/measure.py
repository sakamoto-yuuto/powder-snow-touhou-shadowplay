"""Independent FK, pad and frame step checks on the saved motion files."""
from rubato import *
from scipy.spatial import ConvexHull
which=BASE/('candidate.npz' if (BASE/'candidate.npz').exists() else 'Q.npz')
if 'Q2' in sys.argv:which=BASE/'Q2.npz'
Z=dict(np.load(which))
assert set(ORIG)==set(Z)
for name in Z:
    assert ORIG[name].shape==Z[name].shape and ORIG[name].dtype==Z[name].dtype
    if name not in ('q','tips','wrist','targets'):assert np.array_equal(ORIG[name],Z[name])
bones=np.r_[6:10,13:17,27:42,43:58]
print('unchanged metadata, root, timing, pedal, fingers, handoff')
assert np.array_equal(Z['q'][:,np.setdiff1d(np.arange(58),bones)],ORIG['q'][:,np.setdiff1d(np.arange(58),bones)])
assert np.array_equal(Z['q'][mix==0],ORIG['q'][mix==0])
print('changed',np.any(Z['q']!=ORIG['q'],axis=(1,2)).sum(),'last',np.flatnonzero(mix)[-1])
windows={'first':(164,383),'flykeys':(1754,2021),'forearm':(6948,7111),'hit1':(7612,7654)}
for name in ['base','edit2' if 'Q2' in sys.argv else 'edit']:
    z=ORIG if name=='base' else Z
    J=np.array([[29,32,35,38,41],[45,48,51,54,57]])
    book.z=z
    active=z['active']>0
    for n in notes:
        i,h,j=n['frame'],'LR'.index(n['hand']),n['finger']-1
        assert active[i,h,j] and z['midi'][i,h,j]==n['midi']
    print(name,len(notes),'onsets',active.sum(),'held frames')
    K=book.rig
    cloud={}
    for k in J.ravel():
        mask=(K['ids'][:,0]==k)&(K['weights'][:,0]>.999)
        P=K['verts'][mask]-tail[k]
        cloud[k]=P[ConvexHull(P).vertices]
    pad=np.full(active.shape,np.nan)
    pos=np.empty_like(z['tips'],dtype=float)
    for a in range(0,N,600):
        I=slice(a,a+600)
        P=book.FK(I)[:,J]
        pos[I]=mat(P[...,:3,:3],tail[J])+P[...,:3,3]
        for h in range(2):
            for j,k in enumerate(J[h]):
                t=np.flatnonzero(active[I,h,j])
                if len(t)==0:continue
                f=t+a
                ix=z['midi'][f,h,j]-21
                A=P[t,h,j,:3,:3]
                normal=mat(rx(np.degrees(piano['angle']*press[f,ix])),ez)
                local=mat(tr(A),normal)
                bottom=(cloud[k]@local.T).min(axis=0)
                pad[f,h,j]=dot(pos[f,h,j]-piv[ix],normal)-(keys[ix,2]-piv[ix,2])+bottom
    err=norm(pos-z['targets'])
    print('Independent FK max cm',err[active].max(),'tips cache',norm(pos-z['tips']).max())
    print('Pad to moving key plane mm, P0,1,50,99,100',np.percentile(pad[active]*10,[0,1,50,99,100]).round(4))
    assert err[active].max()<.001
    q=unit(z['q'].astype(float))
    vel=np.degrees(2*np.arccos(np.clip(dot(q[1:],q[:-1]),-1,1)))
    jerk=norm(np.diff(pos,n=3,axis=0))
    same=norm(np.diff(pos,axis=2))
    inter=np.min(norm(pos[:,0,:,None]-pos[:,1,None]),axis=(1,2))
    skin=np.load(BASE/('skin_'+name+'.npz'))['result'][:,:,0].T
    X=np.arange(N)
    masks={key:np.arange(a,b) for key,(a,b) in windows.items()}
    masks['close']=np.concatenate(list(masks.values()))
    masks['changed']=np.flatnonzero(mix)
    for k,I in masks.items():
        digit=vel[I][:,bones[8:]];W=vel[I][:,[9,16]]
        print(k,'N',len(I),'adjacent/interhand min cm',np.round([same[I].min(),inter[I].min()],3),
             'wrist step max, finger step P99/max deg',np.round([W.max(),np.percentile(digit,99),digit.max()],3),
             'tip 3rd diff P99,peak',np.round([np.percentile(jerk[I],99),jerk[I].max()],3),
             'skin inactive key at >0.05mm, >1mm, peak mm',int((skin[I]>.005).sum()),int((skin[I]>.10).sum()),round(float(skin[I].max()*10),3))
    for a,b in [(174,255),(268,374),(1927,1944),(7613,7648)]:
        wrist=z['wrist'][a:b]
        fingers=pos[a:b,:,1:4,2]
        print(a,b,'wrist z travel cm',np.ptp(wrist[:,:,2],axis=0).round(3),'inner fingers z spread cm, median L/R',np.median(np.ptp(fingers,axis=2),axis=0).round(3))
