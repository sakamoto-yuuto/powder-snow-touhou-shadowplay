from pathlib import Path
here=Path(__file__).resolve().parent
exec((here/'fit.py').read_text('utf-8-sig').split('ix=np.arange')[0].replace('np.linspace(5.2,-.4,25)','np.linspace(4.12,-.4,23)'))
q=read(here/'strand.npz')
def count(p,i):
    b=(p-plate[i,:3,3])@plate[i,:3,:3]
    ids=[k//2 for j,k in disk.overlap(tree(b,z['cord_tris'])) if 1<=k//2<=62]
    return sorted(set(ids))
for i,p in zip(q['i'],q['cord_verts']):
    if ids:=count(p,i):print('disk',i,ids)
for i in [2107,2108,2109]:
    boy.track(i);v,f,h=R();t=tree(v,f)
    w=W[i].copy();a=u[i].copy()
    for j in [0]+[s*k for k in [.15,.30,.45,.60,.75,1.] for s in [1,-1]]:
        u[i]=U((1-abs(j))*a+abs(j)*u[i+int(np.sign(j))*3])
        if i==2109:W[i]=w+np.array([[0,-.30,0],[0,.30,0]])@plate[i,:3,:3].T
        d=fit(i,t);c,p=arc(i,d);r=tree(p,z['cord_tris'])
        si=sum(abs(a//2-b//2)>1 for a,b in r.overlap(r))//2
        print(i,j,round(d,2),'self',si,'hand',len(t.overlap(r)),'disk',count(p,i),flush=True)
    W[i]=w;u[i]=a
