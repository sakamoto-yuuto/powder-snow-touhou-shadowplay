"""Renew high-speed checks after the crop. Retain exact mesh hashes and closest points."""
from surfaces import *
import inspect
origin[:]=0.
s=Stick()
skin=cap()
visor=Body('B.cap',skin['verts'].astype('f8'),skin['tris'])
log('CPU1 & $py -B micro.py > micro.log。按定稿实物逐毫秒复核帽檐、握柄和腰边，极值区间细化至0.1毫秒。')
def hashbuf(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
assert np.allclose(s.v[87],[.182424,-.376675,33.832156])
report={'sycamore':hashlib.sha256(inspect.getsource(sycamore).encode('utf8')).hexdigest(),'verts':hashbuf(s.v),'tri':hashbuf(s.all.f),
         'cap':hashbuf(skin['verts']),'tip':s.v[87].tolist(),'hat':[],'hip':[],'grip':[],'touch':[]}
for t in np.unique(np.r_[np.arange(445120,445451)/1000.,np.arange(4452900,4453051)/10000.]):
    me=run(t,'B')
    axis=np.linalg.inv(twig(run(t,'G')))
    visor.pose(skin['verts'],axis@me.world@me.skin[5])
    report['hat'].append([t,s.all.query(visor,t,4.),s.fork.query(visor,t,4.)])
a=Actor('G','probe')
for t in np.arange(443535,443831)/1000.:
    pose=run(t,'G')
    m=np.linalg.inv(twig(pose))
    # Only the full dress, ribbon and hem are needed at these timestamps.
    if t<443.536:
        a.parts={'G.skirt':a.parts['G.skirt'],'G.hand.R':a.parts['G.hand.R']}
        a.tips={k:v for k,v in a.tips.items() if k.startswith('G.hand.R')}
        del a.ext
    a.pose(t,m,pose)
    report['hip'].append([t,s.all.query(a.parts['G.skirt'],t,2.)])
    if abs(t-443.683)<1e-7:
        for x in (a.parts['G.hand.R'],*a.tips.values()):
            report['grip'].append(s.all.query(x,t,.7))
b=Actor('B','grasp')
for t in np.arange(4452810,4452921)/10000.:
    m=np.linalg.inv(twig(run(t,'G')));b.pose(t,m)
    report['touch'].append([t,s.all.query(b.parts['B.hand.R'],t,1.)])
for key,col in [('hat',1),('hat',2),('hip',1),('touch',1)]:
    v=min((row[col] for row in report[key] if row[col]),key=lambda x:x[1])
    print(key,col,len(report[key]),v[:4],flush=True)
    assert v[1]>.0001
for row in report['grip']:print('grip',row[:4] if row else 'far',flush=True)
(HERE/'micro.json').write_text(json.dumps(report),encoding='utf8')
log('micro.json 验完，留存定稿 154 点及帽子实模指纹。下一步输出报告。')
