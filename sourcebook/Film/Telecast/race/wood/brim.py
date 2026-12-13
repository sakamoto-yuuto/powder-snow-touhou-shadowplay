"""Subframe arc against the live cap. Units cm, all poses in the local bark basis."""
from surfaces import *
log('单核 & $py -B brim.py > brim.log，复核帽檐和缩短方案。')
origin[:]=0.
s=Stick()
visor=Body('B.cap',cap()['verts'].astype('f8'),cap()['tris'])
def trim(n):
    v=s.v.copy()
    ray=v[86]-v[87];ray/=np.linalg.norm(ray)
    v[76:86]+=n*ray;v[87]+=n*ray
    return Body(str(n),v,s.source['tris'][120:160])
other=[trim(x) for x in (.125,.25,.4,.6,.8,1.,1.4,2.,2.5)]
rows=[]
for t in np.arange(445120,445500)/1000.:
    g=run(t,'G');b=run(t,'B')
    axis=np.linalg.inv(twig(g))
    visor.pose(cap()['verts'],axis@b.world@b.skin[5])
    row=[float(t)]
    for shape in [s.all,s.fork,*other]:
        x=shape.query(visor,t,5.)
        row.append(float(x[1]) if x else 5.)
    rows.append(row)
np.savetxt(HERE/'brim.csv',np.array(rows),delimiter=',',fmt='%.6f',header='F,original,fork,'+','.join(x.key for x in other))
for shape,dist in zip([s.all,s.fork,*other],np.array(rows).T[1:]):
    hits=np.asarray(rows)[:,0][dist<1.e-6]
    print(shape.key,'min',dist.min(),'at',rows[dist.argmin()][0],'hits',len(hits),hits[:1],hits[-1:],flush=True)
log('已完成 brim.csv F445.12–445.499 帽沿和候选末段。下一步向主剪报数。')
