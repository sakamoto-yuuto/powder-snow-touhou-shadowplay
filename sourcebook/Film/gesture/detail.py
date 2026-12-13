"""1080p spot checks of negative space between gloved and bare fingertips."""
from make import *
from gpu import GPU
from scipy.spatial import cKDTree
w,h=1920,1080
gpu=GPU(w,h,samples=4)
rows=[]
for t in [279.78,280.7667,280.9,281.18,281.37,314.85,315.33,315.55,316.60,316.61667,316.98,317.52,318.34,319.9]:
    f=round(t*60)
    n=cueof(f)
    z=dict(np.load(here/(n.name+'.npz')))
    k=f-n.start
    point=z['point'][k]*[w,h]
    edges=[]
    for who,key,s in [(str(z['who']),'',1),('T','t',-1)]:
        gpu.begin()
        gpu.draw(Pose(who,z[key+'q'][k],z[key+'loc'][k]),z[key+'cam'][k])
        gpu.end('detail')
        a=np.frombuffer(gpu.target('detail')[1].read(components=4,alignment=1),'u1').reshape(h,w,4)
        iy,ix=np.where(a[::-1,:,3]>127)
        side=ix*s
        keep=(side.max()-side)<170
        edges.append(np.column_stack([ix[keep],iy[keep]]))
    left,right=edges
    dx=cKDTree(right).query(left,k=1)[0].min()-1
    atpoint=[np.linalg.norm(e-point,axis=1).min() for e in edges]
    gap=int(right[:,0].min()-left[:,0].max()-1)
    row=dict(f=f,t=round(f/60,5),name=n.name,point_px=point.round(2).tolist(),horizontal_gap_px=gap,
             gap_px=round(dx,2),point_to_hands_px=np.round(atpoint,2).tolist())
    print(row,flush=True)
    assert gap>0 and dx>0 and min(atpoint)>0
    rows.append(row)
(here/'detail.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
log(f'1080p {len(rows)} 帧双人分层检查，见 detail.json。下一步核对预期。')
