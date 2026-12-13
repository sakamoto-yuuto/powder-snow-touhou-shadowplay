"""Wrist-to-elbow clearance against the original blouse and low locks."""
from ward import *
from checkward import mesh
from pressure import near_triangles,signed_gap
def envelope(shape):
    front=np.full((400,400),100.)
    x,z=np.rint((shape[:,[0,2]]-[-15.,97.])*10.).astype(int).T
    valid=(x>=0)&(z>=0)&(x<400)&(z<400)
    np.minimum.at(front,(z[valid],x[valid]),shape[valid,1])
    from scipy.ndimage import minimum_filter
    return minimum_filter(front,5)
def distance(points,front):
    x,z=np.rint((points[:,[0,2]]-[-15.,97.])*10.).astype(int).T
    valid=(x>=0)&(z>=0)&(x<400)&(z<400)
    d=np.full(len(x),100.)
    d[valid]=front[z[valid],x[valid]]-points[valid,1]
    return d
def measure(G,i,dense=False):
    A=np.linalg.inv(G[i,4])@G[i]
    arm,bi=mesh('W.Skin',A,1 if dense else 4,cache('W.Skin')[2]==8)
    hand,bj=mesh('W.Hand.L',A,1 if dense else 4)
    shirt='W.Cotton | Short open sleeves'
    clothing,b=mesh(shirt,A,1)
    hair=[n for n in D['mesh_names'][58:] if n.startswith('W.Hair.L | Tail') or n.startswith('W.Bow.L') or n=='W.Hair.L | Flyaway']
    lock=np.vstack([skinmesh(n,A)[0] for n in hair])
    d=distance(arm,envelope(lock))
    h=distance(np.vstack((arm,hand)),envelope(clothing[b<=6]))
    k=d.argmin();l=h.argmin()
    # Closest approach on the forearm. Ignore same-arm topology at the short sleeve.
    pts=np.vstack((arm,hand))
    bounds=(pts[:,0]>=-10.)&(pts[:,0]<=14.)&(pts[:,2]>=107.)
    body=near_triangles(clothing,shirt,[-9.,-17.,103.],[14.,-1.,135.])
    test=pts[bounds&(h<1.1)]
    depth=signed_gap(test,body).min() if len(test) else 1.1
    return [float(t[i]),float(d[k]),float(depth),*arm[k].round(1),*pts[l].round(1),*points(coord(A,8)).round(2)]
if __name__=='__main__':
    startlog();q=dict(np.load('Q.npz'));_,G=one(q)
    for i in range(at(86.54),N,int(sys.argv[1])):
        print(np.round(measure(G,i,'dense' in sys.argv),3))
    log('sleeve.py 已测前臂与发尾和病服，下一步应根据最小有向距离核实。')
