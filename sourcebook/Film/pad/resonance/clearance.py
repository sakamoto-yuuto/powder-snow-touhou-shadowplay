"""Clear a path between side locks and above the blouse on the way to the bandage."""
from ward import *
from checkward import mesh
from scipy.ndimage import minimum_filter
from pressure import gauge
from performance import palmframe
def prepare(A):
    layers=[]
    for side,s in [('L',1.),('R',-1.)]:
        surface=np.full((355,280),100.)
        for n in D['mesh_names'][58:]:
            if n.startswith('W.Hair.'+side) or n.startswith('W.Bow.'+side):
                p=skinmesh(n,A)[0]
                y,z=indices(p)
                valid=(y>=0)&(z>=0)&(y<280)&(z<355)
                np.minimum.at(surface,(z[valid],y[valid]),s*p[valid,0])
        layers.append(minimum_filter(surface,5))
    return np.stack(layers,axis=0)
def indices(h):
    return np.rint((h[...,1]+24.)*10).astype(int),np.rint((h[...,2]-105.)*10).astype(int)
def headroom(layers,h):
    y,z=indices(h)
    valid=(y>=0)&(z>=0)&(y<280)&(z<355)
    room=np.full((2,len(h)),100.)
    room[:,valid]=layers[:,z[valid],y[valid]]-np.array([[1.],[-1.]])*h[valid,0]
    return room
def haircheck(q,G,stride=6,step=5):
    own=cache('W.Skin')[2]
    findings=[]
    for i in range(at(86.65),len(t),stride):
        A=np.linalg.inv(G[i,4])@G[i]
        layers=prepare(A)
        hand,j=mesh('W.Hand.L',A,step)
        arm,_=mesh('W.Skin',A,step,(own==8)|(own==9))
        r=headroom(layers,hand)
        a=headroom(layers,arm)
        v=np.unravel_index(r.argmin(),r.shape)
        u=np.unravel_index(a.argmin(),a.shape)
        findings.append([float(t[i]),float(r[0].min()),float(r[1].min()),float(a[0].min()),float(a[1].min())])
        print(round(t[i],3),'sides',r.min(1).round(2),'worst',j[v[1]],hand[v[1]].round(1),'arm',a.min(1).round(2),arm[u[1]].round(1))
    return np.array(findings)
def survey(q,G):
    i=at(87.57)
    G0=np.linalg.inv(G[i,4])@G[i]
    layers=prepare(G0)
    hand,j=mesh('W.Hand.L',np.linalg.inv(coord(G0,9))@G0,13)
    tip=xform(np.linalg.inv(coord(G0,9))@G0[32],T[32])
    A=G0[7]@M[7]
    wrap,_=skinmesh('W.Bandage | Gauze',G0)
    out=[]
    for aimx in (-.55,-.39,-.23,-.08,.04,.16,.29):
        for aimy in (.75,.91,1.07,1.23):
            for turnx in (-.34,-.17,-.04,.13):
                for aimcx in (.7,1.27,1.75):
                    aimed=vec(aimx,aimy,.9);turn=vec(turnx,1.,.025)
                    r=palmframe(aimed,turn,1)
                    wrist=np.array([aimcx,-1.49,136.95])-r@tip
                    h=hand@r.T+wrist
                    touch=gauge(h,j,wrap,True)
                    wrist[1]+=min(touch)-.02;h[:,1]+=min(touch)-.02
                    a=headroom(layers,h)
                    mc=a.min(1)
                    bend=minbend(G0,wrist,r[:,1],9)
                    if bend>49.:continue
                    cost=min(mc)-abs(touch[1]-touch[0])*.5-.015*bend
                    out.append((cost,aimx,aimy,turnx,aimcx,mc,bend,wrist,touch))
    for item in sorted(out,key=lambda x:-x[0])[:8]:
        print([np.round(u,2) for u in item])
if __name__=='__main__':
    startlog()
    q=dict(np.load('Q.npz'));_,G=one(q)
    if 'options' in sys.argv:survey(q,G)
    else:haircheck(q,G,int(sys.argv[1]),int(sys.argv[2]))
    log('clearance.py 双束头发与蝴蝶结净空检测完成。下一步检查腕臂路线。')
