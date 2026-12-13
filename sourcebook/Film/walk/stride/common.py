import os,sys,datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from inspect_pose import *
def log(s):
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.datetime.now().astimezone().isoformat()+' '+s+'\n')
    print(s,flush=True)
def ang(M):return Rot.from_matrix(M).as_euler('xyz',degrees=True)
def knee(p,j):
    i=(10,17)[j]
    a,b,c=p.h[:,i:i+3].transpose(1,0,2)
    return np.rad2deg(np.arccos(dot(unit(b-a),unit(c-b))))
def report(sl,base):
    p=Study(sl,base);g=model()
    print(sl,'leg cm',g.h['thigh.L'],g.d['thigh.L'],g.d['shin.L'],g.h['foot.L'],supportpoints('.L').min(0),supportpoints('.L').max(0))
    pts=p.a['foot_cm']
    h=p.h;m=p.m;root=h[:,0];toe=p.a['sole_cm']
    poses=[ang(m[:,i]) for i in (12,19,1,3,5)]
    knees=[knee(p,j) for j in (0,1)]
    turn=[yaw(m[:,j]) for j in (1,3,5)]
    uv=np.gradient(root,axis=0)*60
    for j,x in enumerate(knees):
        print('knee',j,'swing',support.runs(toe[:,j]>.15),'z',toe[:,j].max(),'angles',np.percentile(x,[0,5,50,95,100]).round(1),'rate',abs(np.diff(x)).max()*60)
    print('root',root.min(0).round(2),root.max(0).round(2),'speed',np.percentile(uv,[0,50,100],axis=0).round(2),'pelvis pitch/roll/yaw ranges',np.percentile(poses[2],[0,100],axis=0).round(2))
    J=slice(None,None,5)
    cols=np.column_stack([np.arange(len(root)),root,uv[:,1],*turn,*knees,poses[0][:,0],poses[1][:,0],toe,pts[:,:,1]-root[:,1,None],pts[:,:,0]])
    print('   f   rx   ry   rz   vy  hip  chs  yaw   kL   kR   pL   pR   zL   zR   yL   yR   xL   xR')
    for row in cols[J]:print(''.join('%5.0f'%x for x in row))
if __name__=='__main__':
    for s in ['intro','lane','snow','idle']:report(s,Path(sys.argv[1]))
