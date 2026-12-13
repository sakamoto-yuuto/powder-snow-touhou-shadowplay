from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd().parent/'look'))
from core import *
for who in 'YRT':
    p=Pose(who);d=rig(who)
    print(who,[(j,d.name[j]) for j in (7,8,9,16,27,28,29,39,40,41,43,57)],d.h[7:10].round(2))
    v=data(actors[who])
    print('meshes',[(x,int(b-a)) for x,a,b in zip(v['mesh_names'].tolist(),v['vert_offsets'],v['vert_offsets'][1:]) if any(y in x.lower() for y in ('glove','hand','palm','finger','sleeve','wrist','cuff'))])
    for j,k,s in [(9,27,1),(16,43,-1)]:
        print('hand',j,d.axes[j].round(2),'elbow',at(d.inv[j],d.h[j-1]).round(2))
        for mode in [(0,0),(0,8),(25,0)]:
            p.curl(s,*mode).refresh()
            print(mode,np.array([at(d.inv[j],p.pt(l,d.tail[l])) for l in range(k+2,k+15,3)]).round(2))
for i,x in enumerate(score['lines']):
    print(i,str(x)[:64])
for name in 'catch rcarry shared fingers drop wish'.split():
    c=byname[name]
    print(name,c.start,c.end,c.duration)
