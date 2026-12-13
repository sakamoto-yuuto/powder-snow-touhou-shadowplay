"""Measure the gap between fingertip vertices and the outer face of the actual gauze triangles."""
from ward import *
@lru_cache(None)
def faces(name):
    j=D['mesh_names'].tolist().index(name)
    l,r=D['tri_offsets'][j:j+2]
    return D['tris'][l:r].astype('i4')-D['vert_offsets'][j]

def signed_gap(h,x,k=12):
    if not len(h) or not len(x):return np.empty(0)+999
    # Project the nearby front-facing triangles along neck local Y, then interpolate the actual Y.
    tree=cKDTree(x.mean(1)[:,[0,2]])
    _,i=tree.query(h[:,[0,2]],k=min(len(x),k))
    if i.ndim<2:i=i[:,None]
    a,b,c=x[i].transpose(2,0,1,3)
    e1=b-a;e2=c-a
    n=np.cross(e1,e2)[:,:,1]
    p=h[:,None]-a
    valid=abs(n)>1e-11
    n=np.where(valid,n,1.)
    u=np.cross(p,e2)[:,:,1]/n
    v=np.cross(e1,p)[:,:,1]/n
    valid&=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1.+1e-8)
    depth=u*e1[:,:,1]+v*e2[:,:,1]-p[:,:,1]
    return np.where(valid,depth,999.).min(1)
def near_triangles(points,name,lo,hi):
    tri=faces(name)
    valid=np.all((points>=lo)&(points<=hi),axis=1)
    return points[tri[np.any(valid[tri],axis=1)]]
def gauge(hand,bones,wrap,thorough=False):
    surface=near_triangles(wrap,'W.Bandage | Gauze',[-3.7,-4,134.6],[3.7,.2,139.9])
    scores=[]
    step=1 if thorough else 5
    for j in [32,35,38][:3 if thorough else 2]:
        p=hand[(bones==j)&(hand[:,2]>134.9)&(hand[:,1]>-3.6)][::step]
        if not len(p):scores.append(999.);continue
        p=p[p[:,1]>p[:,1].max()-(.4 if thorough else .15)]
        scores.append(signed_gap(p,surface).min())
    return np.array(scores)

def fit(wrist,r,G):
    ii=np.arange(at(87.33),len(t),3)
    hm,bones,ids=cache('W.Hand.L')
    keep=(ids==32)|(ids==35)
    hm=hm[keep];ids=ids[keep]
    geo=np.linalg.inv(G[ii,4])[:,None]@G[ii]
    wrap,_=skinmesh('W.Bandage | Gauze',geo)
    shift=tx(r[ii],wrist[ii])@np.linalg.inv(coord(G[ii],9))
    local=(shift[:,None]@G[ii])[:,bones,:3,:].swapaxes(-1,-2).reshape(len(ii),-1,3)
    delta=[]
    for k,i in enumerate(ii):
        p=hm@local[k]
        delta.append(min(gauge(p,ids,wrap[k]))-.026)
    tweak=np.interp(t,t[ii],smooth(delta,.67))
    wrist[:,1]+=tweak*seg(87.23,87.55)
    return wrist

def read(G,i,verbose=True):
    geo=np.linalg.inv(G[i,4])@G[i]
    wrap,_=skinmesh('W.Bandage | Gauze',geo)
    hand,bones=skinmesh('W.Hand.L',geo)
    gap=gauge(hand,bones,wrap,True)
    torso=[]
    for name in ('W.Skin','W.Cotton | Crew binding'):
        shape,_=skinmesh(name,geo)
        torso.append(near_triangles(shape,name,[-6,-10,126],[8,.4,137]))
    tris=np.vstack(torso)
    h=hand[(bones>=27)&(bones<30)&(hand[:,2]>128)&(hand[:,1]>-6.)]
    body=signed_gap(h,tris).min() if len(h) else 999.
    if verbose:print(round(t[i],3),'index, middle, ring',gap.round(4),'thumb/torso',round(body,4))
    return [t[i],*map(float,gap),float(body)]
if __name__=='__main__':
    startlog()
    q=dict(np.load('Q.npz'));_,G=one(q)
    result=np.array([read(G,i) for i in range(at(87.3),N,int(sys.argv[1]) if len(sys.argv)>1 else 21)])
    print('min',result.min(0))
    log('pressure.py 绷带三角形表面插值已运行，下一步检查极值。')
