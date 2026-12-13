"""Local skinned surface clearance probe for left little finger abduction."""
from focus import *
from scipy.spatial import cKDTree
B=np.arange(7424,7427)
qbase=Z['q'][B,36:39].copy()
tbase=Z['tips'][B,0,3].copy()
o=Z['q'][B,39].copy()
t=Z['tips'][B,0,4].copy()
shape=gate(7415,7423,7426,7435)[B]
slide(36,B,shape[:,None]*[.31,1.28,0.],0.*shape)
aside=gate(7415,7420,7425,7434)[B]
def skin(k):
    i=(ids[:,0]>=k)&(ids[:,0]<k+3)
    M=book.FK(B)
    m=ids[i];w=weights[i];v=pts[i]
    A=np.zeros((len(B),i.sum(),3))
    for j in range(4):
        q=M[:,m[:,j]]
        A+=w[None,:,j,None]*(mat(q[:,:,:3,:3],v)+q[:,:,:3,3])
    return A
ring=skin(36);trees=[cKDTree(V) for V in ring]
def query(x,y,z,deg):
    import io,contextlib
    Z['q'][B,39]=o;Z['tips'][B,0,4]=t
    with contextlib.redirect_stdout(io.StringIO()):manual(39,B,aside[:,None]*[x,y,z],deg*aside)
    small=skin(39)
    sep=[]
    for i,(tree,a) in enumerate(zip(trees,small)):
        d,j=tree.query(a,workers=1,distance_upper_bound=.3)
        close=np.argmin(d)
        sep.append(min(.3,d[close]))
        if x==1.38 and deg==0:print('nearest',B[i],a[close].round(4),float(d[close]))
    return np.array(sep)
def swivel_fit():
    query(1.38,-.15,.24,0.)
    before=Z['q'][B].copy()
    val=[]
    for r in np.arange(-30.,32.,3):
        Z['q'][B]=before
        swivel(36,B,shape*r)
        ring=skin(36)
        trees=[cKDTree(v) for v in ring]
        for s in np.arange(-30.,32.,3):
            Z['q'][B,39:41]=before[:,39:41]
            swivel(39,B,shape*s)
            small=skin(39)
            dist=[tree.query(v,workers=1,distance_upper_bound=.3)[0].min() for v,tree in zip(small,trees)]
            val.append([min(dist)-.001*np.hypot(r,s),r,s,*dist])
    print('best swivel',np.array(sorted(val,reverse=True)[:12]).round(4))
if __name__=='__main__' and 'turn' in sys.argv:
    swivel_fit()
    sys.exit()
if True:
    import io,contextlib
    query(1.0,0.,.6,-8.)
    small=skin(39)
    trees=[cKDTree(v) for v in small]
    def rank(x,y,r):
        Z['q'][B,36:39]=qbase;Z['tips'][B,0,3]=tbase
        with contextlib.redirect_stdout(io.StringIO()):slide(36,B,shape[:,None]*[x,y,0.],r*shape)
        d=check(book.FK(B),B)[:,0].max()
        if d>.002:return
        dist=[tree.query(v,workers=1,distance_upper_bound=.3)[0].min() for v,tree in zip(skin(36),trees)]
        score=min(dist)-np.sqrt(x*x+y*y+.006*r*r)*.023
        return [score,x,y,r,*dist]
    v=[a for x in np.arange(-.16,.68,.10) for y in np.arange(.5,1.61,.10) for r in np.arange(-8.,9.,4) if (a:=rank(x,y,r))]
    print('optimal candidates',np.array(sorted(v,reverse=True)[:12]).round(4))
    sys.exit()
print('ref',query(1.38,-.15,.24,0).round(3))
for a in np.arange(-24,25,4):
    print('rotate',a,query(1.12,-.1,.24,a).round(3))
for x,y,z in ((.65,.25,.5),(1.2,.55,.9),(1.45,.3,.7),(1.6,0.,.4),(1.7,0.,0.),(1.7,0.,-.4),(1.4,.2,-.45)):
    print('offset',x,y,z,query(x,y,z,0).round(3))
