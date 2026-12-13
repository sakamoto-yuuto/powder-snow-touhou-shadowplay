"""One free-finger clearance iteration. Run after contacts.py on a matching solve."""
from rubato import *
R=np.load(BASE/'skin_edit.npz')['result']
path=BASE/'clearance.npz'
y=np.load(path)['lift'].astype(float) if path.exists() else np.zeros((N,2,5))
u=np.zeros_like(y)
for h,f in enumerate([27,43]):
    for i in np.flatnonzero(R[h,:,0]>.0015):
        depth,key,bone=R[h,i,:3]
        j=(int(bone)-f)//3
        if j<0 or j>4 or ORIG['active'][i,h,j] or mix[i]<.14:continue
        neighborhood=np.arange(max(0,i-6),min(i+7,N))
        height=min(.92,(2.34*depth+.075)/np.sqrt(mix[i]))
        extra=height*np.exp(-.5*((neighborhood-i)/1.49)**2)
        u[neighborhood,h,j]=np.maximum(u[neighborhood,h,j],extra)
y+=u
y=np.minimum(1.92,y)
print('correcting',np.sum(u>.01),'samples','maximum',u.max())
np.savez_compressed(path,lift=y.astype('f'))
