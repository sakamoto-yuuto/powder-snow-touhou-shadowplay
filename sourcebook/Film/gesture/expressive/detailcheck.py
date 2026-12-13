from checkhands import *
from PIL import ImageDraw
def inspect(t,g):
    f=round(t*60)
    n=cueof(f).name
    z=read('gesture/'+n)
    i=f-int(z['start_frame'])
    result=dict(frame=f,t=round(f/60,3),name=n)
    px=z['point'][i]*[g.w,g.h]
    result['point_px']=np.round(px,2).tolist()
    pair='tq' in z
    masks=[]
    edges=[]
    nearest=[]
    dirs=[(1,'',str(z['who']))]+([(-1,'t','T')] if pair else [])
    probe=px.copy()
    if n=='drop':
        i0=round(317.52*60)-int(z['start_frame'])
        dt=max(0.,t-317.52)
        probe=z['point'][min(i,i0)]*[g.w,g.h]+V(.034*sin(dt*4)*g.w,(.08*dt+.495*dt*dt)*g.h)
    if n=='wish':
        i0=round(365.35*60)-int(z['start_frame'])
        dt=max(0.,t-365.35)
        probe=z['point'][min(i,i0)]*[g.w,g.h]+V(.028*sin(dt*4.2)*g.w,.76*dt**1.85*g.h)
    for s,key,who in dirs:
        p=Pose(who,z[key+'q'][i],z[key+'loc'][i])
        m=z[key+'cam'][i]
        mask=tiles(g,p,m)
        y,x=np.where(mask)
        pick=(x*s).max()-x*s<230
        edges.append(np.column_stack([x[pick],y[pick]])+.5)
        d=np.hypot(x+.5-probe[0],y+.5-probe[1])
        nearest.append(round(float(d.min()),2))
        masks.append(mask)
    if pair:
        a,b=masks;right=cKDTree(edges[1])
        dist,idx=right.query(edges[0],k=1)
        match=dist.argmin()
        contact=.5*(edges[0][match]+edges[1][idx[match]])
        result.update(overlap=int((a&b).sum()),gap_px=round(float(dist[match]-1.),2),contact_px=contact.tolist(),
                      delta=round(float(np.linalg.norm(contact-px)),2))
    result['light_dist_px']=nearest
    return result
if __name__=='__main__':
    start()
    title=sys.argv[1]
    g=GPU(1920,1080,4)
    times=list(map(float,sys.argv[2:])) or [146.,260.4,279.95,280.61,280.9,281.18,281.39,314.76,315.22,315.55,315.91,316.28,316.60,316.617,316.95,317.2,317.33,317.52,317.62,317.83,318.04,318.24,364.84,365.12,365.35,365.44,365.56,365.66,365.79]
    rows=[]
    for t in times:
        row=inspect(t,g)
        print(t,row['name'],row.get('gap_px'),row.get('overlap'),row['light_dist_px'],row.get('delta'),flush=True)
        rows.append(row)
    (here/(title+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf8')
    log(f'{title}.json 1080p MSAA4 分层探测{len(rows)}次，结束无遗留。下一步核发光点和液滴。')
