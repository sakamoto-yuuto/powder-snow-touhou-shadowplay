"""Static horizontal cuts of the contracted V18 geometry. No posing or timeline."""
from pathlib import Path
import json
import numpy as np
home=Path(__file__).resolve().parent
def slice_z(p,t,h):
    z=p[t,2]-h
    take=(z.min(1)<0)&(z.max(1)>=0)
    u=t[take]
    a,b=u.ravel(),np.roll(u,-1,axis=1).ravel()
    m=(p[a,2]<h)!=(p[b,2]<h)
    x,y=p[a[m]],p[b[m]]
    k=((h-x[:,2])/(y[:,2]-x[:,2]))[:,None]
    return (x+(y-x)*k)[:,:2].reshape(-1,2,2)
def rays(lines):
    a=np.linspace(-np.pi,np.pi,3600,endpoint=False)
    rays=np.c_[np.sin(a),-np.cos(a)]
    vis=np.full(len(a),-np.inf)
    for j in range(0,len(lines),128):
        p=lines[j:j+128,0]; d=lines[j:j+128,1]-p
        den=rays[:,0,None]*d[:,1]-rays[:,1,None]*d[:,0]
        den[abs(den)<1.e-10]=np.nan
        r=(p[:,0]*d[:,1]-p[:,1]*d[:,0])/den
        s=(p[:,0]*rays[:,1,None]-p[:,1]*rays[:,0,None])/den
        vis=np.maximum(vis,np.where((s>=0)&(s<=1),r,-np.inf).max(1))
    return vis
res={}
for role in 'YR':
    with np.load(home/(role+'.npz')) as f:d=dict(f)
    keep=[];leg=[]
    for k,(name,part) in enumerate(zip(d['mesh_names'],d['mesh_parts'])):
        v,w=d['vert_offsets'][k:k+2]
        a,b=d['tri_offsets'][k:k+2]
        p=d['verts'][v:w]
        if 'Leg and instep' in name:
            leg.append(d['tris'][a:b])
        if part==4 and p[:,2].min()<106 and 'ribbon' not in name:
            keep.append(d['tris'][a:b])
        if part==2 and 'Neck,' in name:
            low=float(p[np.abs(p[:,0])<6,2].min())
    gown=np.concatenate(keep)
    legs=np.concatenate(leg)
    p=d['verts'].astype('f8')
    high=p[legs,2].max()
    print(role,'leg max',high,'upper torso min centre',low,'missing',low-high)
    res[role]=dict(leg_top_cm=float(high),torso_centre_bottom_cm=low,measurements={})
    for h in (70.,75.,78.,80.,84.,86.,88.,89.,90.,92.,94.,96.,98.,99.,100.,101.,102.,103.,104.,105.):
        g=slice_z(p,gown,h)
        vis=rays(g)
        top=0.
        if h<high:
            l=slice_z(p,legs,h)
            top=float(np.linalg.norm(l,axis=-1).max())
        val=[round(float(x),3) for x in (vis[1800],vis[0],vis[2700],vis[900],np.mean(vis>0)*100,top)]
        res[role]['measurements'][h]=val
        print(role,h,'front rear left right coverage% legmax',val,flush=True)
(home/'cuts.json').write_text(json.dumps(res,indent=2),encoding='utf8')
