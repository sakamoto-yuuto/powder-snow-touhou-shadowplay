"""Independent numerical checks on the serialized sample schedule."""
from common import *
z=dict(np.load(here/'Q.npz'))
mount=dict(np.load(here/'fixed.npz'))
a=int(z['start_frame']);b=int(z['end_frame'])
fr=np.arange(a,b+1);t=fr/60
assert (a,b)==(14724,15063)
assert z['q'].shape==(340,58,4) and z['loc'].shape==(340,3) and z['mic'].shape==(340,4,4)
for name,v in z.items():
 assert np.isfinite(v).all()
 print(name,v.shape,v.dtype)
assert np.array_equal(z['q'][0],iv['q'][a])
assert np.array_equal(z['loc'][0],iv['loc'][a])
assert np.array_equal(z['mic'][0],mount['mic'])
assert np.all(z['press'][t>249.08]==0)
assert np.all(np.diff(z['seat'])<=0)
assert z['seat'][0]==1 and z['seat'][-1]==0
Q=z['q'];T=FK(Q,z['loc'])
ang=np.rad2deg(2*np.arccos(np.clip(dot(Q[1:],Q[:-1]),-1,1)))
print('norm error',max(abs(norm(Q)-1).ravel()),'consecutive dot',dot(Q[1:],Q[:-1]).min())
print('largest angular step deg pelvis, trunk, neck and arms, legs',ang[:,:20].max())
iv_delta=norm(z['loc']-iv['loc'][fr])+norm((Q-iv['q'][fr]).reshape(len(fr),-1))
print('first change from seated animation',fr[np.flatnonzero(iv_delta>1.e-4)[0]])
static=fr<=int(z['release']);lock=fr>=int(z['attach'])
W=T[:,16]@grip['mic']
assert np.max(np.abs(W[lock]-z['mic'][lock]))<.00004
assert np.max(np.abs(z['mic'][static]-mount['mic']))<.000001
print('maximum hand to mic matrix element deviation',np.max(np.abs(W[lock]-z['mic'][lock])))
print('distance between lip line and grille centre',np.percentile(norm(z['lip']-transform(z['mic'],prop['head'])),[0,50,100]))
print('held orientation determinants',np.percentile(np.linalg.det(z['mic'][:,:3,:3]),[0,100]))
for k in (12,19):
 cloud=rig['verts'][np.isin(rig['ids'][:,0],k)&(rig['weights'][:,0]>.999)]
 zz=cloud@T[:,k,2,:3].T+T[:,k,2,3]
 if k==12:left=zz.min(axis=0)
 else:right=zz.min(axis=0)
lowest=np.minimum(left,right)
print('lowest shoe vertex z minimum maximum',lowest.min(),lowest.max(),'max unsupported frame',fr[lowest.argmax()])
assert np.max(np.abs(lowest))<.005
print('root at exit',z['loc'][-1], 'yaw',R.from_matrix(T[-1,0,:3,:3]).as_euler('xyz',degrees=True)[-1])
print('PASS')
