"""Validate independent capture clips by decoding the exact Blender basis convention."""
from support import *
from studies import sheet
from gather import log
import os,sys,json
def decode(g,q,loc):
    mats={};p={}
    for i,n in enumerate(g.names[:20]):
        b=Rot.from_quat(q[:,i],scalar_first=True).as_matrix()
        if i==0:
            p[n]=loc
            mats[n]=g.R[n]@b
        else:
            k=g.parent[n]
            u=mats[k]@g.R[k].T
            p[n]=p[k]+u@(g.h[n]-g.h[k])
            mats[n]=u@g.R[n]@b
    m={n:v@g.R[n].T for n,v in mats.items()}
    return p,m
def proxy(g,h,m):
    d=h.copy()
    d['crown']=d['head']+m['head']@(Z*9.)
    d['face']=d['crown']+m['head']@(-Y*11.)
    for s in ('.L','.R'):
        d['fingertip'+s]=d['hand'+s]+m['hand'+s]@(g.tails[g.names.index('middle.03'+s)]-g.h['hand'+s])
        d['toe'+s]=d['foot'+s]+m['foot'+s]@g.d['foot'+s]
    return d
def check(g,q,loc,expected):
    assert np.all(np.isfinite(q)) and np.all(np.isfinite(loc))
    assert abs(norm(q)-1).max()<1e-5 and np.min(dot(q[:-1],q[1:]))>0
    assert (q[:,20:,0]==1).all() and (q[:,20:,1:]==0).all()
    h,m=decode(g,q.astype(float),loc.astype(float))
    err=max(norm(h[k]-x-loc).max() for k,x in fk(g,expected).items())
    assert err<.001,err
    pts=groundpoints(g,m,loc)
    d,f,zone=steps(pts)
    speed=norm(d[:,:,:2])*RATE
    j=(.5*(f[:-1]+f[1:])).argmin(axis=1)
    t=np.arange(len(j));raw=speed[t,j]
    safe=raw[(f[t,j]<.25)&(f[t+1,j]<.25)]
    active=(f[:-1]<.25)&(f[1:]<.25)
    both=speed[active]
    ang=np.degrees(2*np.arccos(np.clip(dot(q[1:,:20].astype(float),q[:-1,:20].astype(float)),-1,1)))*RATE
    dest=np.ptp(loc,axis=0)
    gaits={k:[(round(l/RATE,2),round((r-1)/RATE,2)) for l,r in runs((f[:,j]<.5))] for j,k in enumerate(['L','R'])}
    heights=np.percentile(f.min(axis=1),[0,50,90,100])
    gaps=np.minimum(np.abs(f[:-1]-f[1:]),100)
    bones=sorted(((float(col.max()),b) for col,b in zip(ang.T,g.names)),reverse=True)[:3]
    assert len(safe)>0
    stats={
        'frames':len(q),'span_s':(len(q)-1)/RATE,'err_cm':float(err),
        'bounds_root_cm':dest.round(2).tolist(),'end_root_cm':loc[-1].round(2).tolist(),
        'yaw_chest_deg':np.percentile(yaw(m['chest']),[0,100]).round(1).tolist(),
        'min_ground_cm':round(float(heights[0]),5),'highest_flight_cm':round(float(heights[-1]),2),
        'support_intervals':len(safe),'all_intervals':len(both),
        'support_slip_cm_s':np.percentile(safe,[50,95,100]).round(3).tolist(),
        'ground_slip_cm_s':np.percentile(both,[50,95,100]).round(3).tolist(),
        'max_speed_deg_s':{k:round(x,1) for x,k in bones},'contacts':gaits}
    print(g.tag, 'end',np.round(loc[-1],1),'yaw',stats['yaw_chest_deg'],'slip',stats['support_slip_cm_s'],stats['ground_slip_cm_s'],'air',stats['highest_flight_cm'],'omega',stats['max_speed_deg_s'],flush=True)
    return stats,proxy(g,h,m),f,speed

def create(slug):
    a=normalize(slug)
    export={'bone_names':np.array(rig('Y').names),'fps':np.array(RATE),
            'source':np.array(a.code),'source_window':np.array(WINDOWS[slug][1:3]),
            'source_angle_deg':np.array(a.shift),'source_hip_cm':np.array(a.hip[0]@rz(-a.shift)),
            'source_leg_cm':np.array(a.leg)}
    if slug.startswith('medal_'):
        adult=slug=='medal_throw'
        export.update(source_time_s=a.source_time,reference_start_s=np.array(442+17/30 if adult else 441.5),release_frame=np.array(76 if adult else 62),edit=np.array('CMU 111_33 | hand-keyed arms, shoulders, torso, gaze and timing'))
    print(slug,a.code,flush=True)
    m={}
    for tag in 'YR':
        g=rig(tag);m[tag],loc=solve(g,a)
        export[tag]=bindbasis(g,m[tag]);export[tag+'_loc']=loc.astype('f4')
    tmp=P/'proof'/(slug+'.tmp.npz')
    np.savez_compressed(tmp,**export)
    stats={};proxies={}
    with np.load(tmp) as data:
        for tag in 'YR':
            g=rig(tag)
            q,loc=data[tag],data[tag+'_loc']
            stats[tag],proxies[tag],fl,vel=check(g,q,loc,m[tag])
            export[tag+'_sole_cm']=fl.astype('f4')
            export[tag+'_slip_cm_s']=vel.astype('f4')
    sheet([(slug,proxies['Y'],RATE),('R',proxies['R'],RATE)],slug+'.png',views=(0.,1.25),w=131,h=184,cols=13)
    np.savez_compressed(tmp,**export)
    tmp.replace(P/'clips'/(slug+'.npz'))
    meta={'id':slug,'title':a.description,'source':a.code,'source_window':list(WINDOWS[slug][1:3]),'fps':RATE,'seconds':round(a.t[-1],4),**stats}
    (P/'proof'/(slug+'.json')).write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf8')
    log(f'clips/{slug}.npz 双骨架回读 {len(a.t)} 帧，误差 {max(stats[t]["err_cm"] for t in "YR"):.6f} cm，Y主支撑滑动中位/p95/峰值 cm/s {stats["Y"]["support_slip_cm_s"]}，proof/{slug}.png 已写，抽验后方可选用。')
def catalog():
    docs=[]
    for slug in WINDOWS:
        p=P/'proof'/(slug+'.json')
        if p.exists():docs.append(json.loads(p.read_text(encoding='utf8')))
    (P/'clips.json').write_text(json.dumps(docs,indent=2,ensure_ascii=False),encoding='utf8')
    for i,n in enumerate(range(0,len(docs),7)):
        rows=[]
        for d in docs[n:n+7]:
            with np.load(P/'clips'/(d['id']+'.npz')) as a:
                g=rig('Y')
                h,m=decode(g,a['Y'].astype(float),a['Y_loc'].astype(float))
                ang=.06 if i==0 else 1.37
                v=proxy(g,h,m)
                rows.append((d['id'],{k:x@rz(-np.degrees(ang)).T for k,x in v.items()},RATE))
        sheet(rows,'index_%d.png'%i,cols=12,w=128,h=163)
    log(f'合计 {len(docs)} 条动捕候选 clips.json，预览 proof/index_*.png。下一步人工复核。')
if __name__=='__main__':
    log(f'PID {os.getpid()} python build.py {" ".join(sys.argv[1:])} CPU 限 3，不触及真实网格与时间线。')
    for slug in sys.argv[1:] or WINDOWS:
        if slug!='catalog':create(slug)
    catalog()
