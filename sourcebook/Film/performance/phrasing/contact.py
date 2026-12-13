"""Physical contact check on both actors, using their real skinned triangles and microphone."""
from diagnose import *
sys.path.insert(0,str(R/'footwork'))
import narrow as d
from collections import defaultdict
PAIRS=[
('hand.L',b) for b in ('face','hair','torso','arm.R','hand.R','mic','skirt')]+[
('hand.R',b) for b in ('face','hair','torso','skirt','arm.L')]+[
('mic',b) for b in ('face','hair','torso','arm.L','arm.R','skirt')]+[
('arm.L',b) for b in ('arm.R','skirt','face')]+[('arm.R','skirt')]
def chunks(who):
    return dict(d.chunks(who))
def skin(p):
    return f32((p.world@np.vstack([p.skin,p.mic[None]]))[:,:3,:4]),f32([*p.breeze,p.jaw,p.round,p.smile])
def evaluate(mesh,p):
    m,aux=skin(p)
    return {k:d.evaluate(v,m,aux) for k,v in mesh.items()}
def test(who,dt,ts=None,save=True):
    if ts is None:ts=np.r_[np.arange(187.33 if who=='R' else 251.,399,dt),np.arange(421,426.2,dt),np.arange(445,451.2,dt)]
    mesh=chunks(who);data=defaultdict(list);turns=[];qs=[]
    for t in ts:
        p=sing(t,who)
        m,u=skin(p)
        data['m'].append(m);data['u'].append(u)
        turns.append([*p.marks,p.griproll,np.linalg.norm(p.lip()-at(p.mic,(0,0,10.95)))])
        qs.append(p.q())
    m=f32(data['m']);u=f32(data['u'])
    bounds={k:d.bounds(a,m,u) for k,a in mesh.items() if k!='legs'}
    timeline=defaultdict(list)
    for x,y in PAIRS:
        A=bounds[x];B=bounds[y]
        sep=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        for i in np.flatnonzero(sep<=0):timeline[i].append((x,y))
    report=defaultdict(list)
    for i,pairs in timeline.items():
        views={k:d.evaluate(mesh[k],m[i],u[i]) for k in set(a for b in pairs for a in b)}
        for x,y in pairs:
            gap,n,box=d.intersect(views[x],views[y])
            if n:report[x+'~'+y].append([round(float(ts[i]),4),n,round(gap,3)])
    turns=np.array(turns)
    print(who,len(ts),'poses. left roll/join/right roll/lip distance full',np.percentile(turns,[0,50,100],0).round(1),flush=True)
    q=np.array(qs)
    angles=np.degrees(2*np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(2)),0.,1.)))
    bad=(np.diff(ts)<dt+.001)
    for i in [6,7,8,9,13,14,15,16]:
        j=(angles[:,i]*bad).argmax()
        print(i,round(float(ts[j]),3),round(angles[j,i],2),end='; ')
    print('',flush=True)
    for k,v in report.items():
        v.sort()
        u=np.array(v)
        t=u[:,0]
        blocks=np.split(t,np.flatnonzero(np.diff(t)>dt+.005)+1)
        print(k,len(v),'peak',u[u[:,1].argmax()].round(2), ' '.join(f'{z[0]:.2f}-{z[-1]:.2f}' for z in blocks)[:340])
    if save:
        (HERE/f'{who}-collisions.json').write_text(json.dumps(report,indent=1))
        np.savez(HERE/f'{who}-wrist.npz',t=ts,turns=turns,q=q)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--who',default='YR')
    p.add_argument('--dt',type=float,default=.27)
    args=p.parse_args()
    import os
    from datetime import datetime
    def note(s):
        with open(R/'HANDOFF.md','a',encoding='utf-8') as f:print(datetime.now().astimezone().isoformat(),s,file=f)
    note(f'本机 PID {os.getpid()} performance/phrasing/contact.py --who {args.who} --dt {args.dt}；逐帧麦/手/躯体相交验证，等进程结束。')
    for w in args.who:
        test(w,args.dt)
        note(f'{w} 碰撞筛查完成，见 performance/phrasing/{w}-collisions.json 和 {w}-wrist.npz。')
