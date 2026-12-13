"""Compare candidate sleeve and knee fits over the real hand surfaces."""
from surfaces import *
from race.wood import guide
def setup():
    b=Actor('B')
    b.parts={k:v for k,v in b.parts.items() if k in ('B.hand.L','B.hand.R','B.torso','B.legs')}
    del b.ext
    return b

def sweep(tag,ts,limit=.45):
    log(f'CPU1 & $py -B fit.py {tag}，对男孩跑步、扶膝和起身校正试片，日志 {tag}.log。')
    b=setup()
    out=[]
    for t in ts:
        p=run(t,'B')
        old=p.skin.copy()
        guide(t,p)
        assert np.allclose(old[:7],p.skin[:7])
        diff=np.linalg.norm(p.pt(16)-(old[16]@np.r_[p.r.h[16],1])[:3])
        b.pose(t,pose=p)
        row=[float(t),diff]
        for hand in ('B.hand.L','B.hand.R'):
            for part in ('B.legs','B.torso'):
                r=b.parts[hand].query(b.parts[part],t,limit)
                row.append(r[1] if r else limit)
        out.append(row)
    a=np.array(out)
    np.savetxt(HERE/(tag+'.csv'),a,fmt='%.7f',delimiter=',',header='time,r_delta,L_leg,L_top,R_leg,R_top')
    for i in range(2,6):
        x=a[a[:,i]<1.e-6,0]
        print('hits',i,len(x),[(round(float(z[0]),4),round(float(z[-1]),4)) for z in np.split(x,np.where(np.diff(x)>.022)[0]+1) if len(z)],flush=True)
    print('knees',a[(a[:,0]>=442.1)&(a[:,0]<=445.)][::30,:].round(4))
    log(f'{tag}.csv 完成 {len(ts)} 帧，最小距离 {a[:,2:].min(0)}，逐腿查看。')

if __name__=='__main__':
    ts=np.arange(25869,26806)/60.
    if len(sys.argv)>2:
        hits=json.loads((HERE/'selfhands.json').read_text())['B']['hits']
        times=np.array([r[0] for v in hits.values() for r in v])
        ts=np.unique(np.r_[times[times<441.9],ts[(ts>441.68)&(ts<442.4)],ts[(ts>=442.4)&(ts<445.)][::15],ts[(ts>445.)&(ts<445.84)]])
    sweep(sys.argv[1],ts,1.5)
