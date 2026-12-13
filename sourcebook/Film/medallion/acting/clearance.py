"""Skinned costume point-cloud checks for contact review. Not a fluid simulation."""
from stride import *
from scipy.spatial import cKDTree
from grip import diskdist
from datetime import datetime
import os
def log(msg):
    with open(here/'HANDOFF.md','a',encoding='utf8') as f:
        print(datetime.now().astimezone().isoformat(timespec='seconds'),msg,file=f)
def scene(q,r):
    a=poseq(q,r)
    d=read('summer/couture/'+r+'.npz')
    R=a.world@np.linalg.inv(a.R)
    h=a.pos-mv(R,a.H)
    # Equivalent linear blend skinning as in mesh.vert, with the weighted
    # rest points cached and partitioned by bone for repeated sampling.
    def layer(names,stride=3):
        ids=np.concatenate([np.arange(*d['vert_offsets'][k:k+2],stride) for k,v in enumerate(d['mesh_names']) if v[4:].startswith(names)])
        chunks=[]
        for k in range(4):
            for j in np.unique(d['ids'][ids,k]):
                ii=np.flatnonzero((d['ids'][ids,k]==j)&(d['weights'][ids,k]>0))
                if len(ii):
                    w=d['weights'][ids[ii],k,None]
                    chunks.append((ii,j,d['verts'][ids[ii]]*w,w))
        def deform(i):
            out=np.zeros((len(ids),3))
            for ii,j,p,w in chunks:
                out[ii]+=p@R[i,j].T+h[i,j]*w
            return out
        return deform
    return layer,a
def inspect(q,r):
    layer,a=scene(q,r)
    garment=layer(('Dress','Waist ribbon','Henley · soft','Shorts'),2)
    hands=[layer(('Hand.'+t+'.Skin',),52) for t in 'LR']
    leg=layer(('Legs',),4)
    times=np.unique(np.r_[np.arange(0,870,9),np.arange(1180,1320,2),np.arange(1320,1610,12),np.arange(1610,1860,3),np.arange(1860,1920,6),np.arange(1920,2100,10),np.arange(2100,2204,2)])
    vals=[]
    for i in times:
        t=T[i]; m=q['medal'][i];p=m[:3,3];R=m[:3,:3]
        g=garment(i);k=leg(i);verts=np.vstack([g,k])
        v=(verts-p)@R
        d=diskdist(v)
        near=verts[(norm(verts-p)<33)]
        grip=[h(i) for h in hands]
        dist=[cKDTree(h).query(verts,distance_upper_bound=.32)[0] for h in grip]
        row=[t, d.min(),sum(d<0),*(sum(h<.20) for h in dist)]
        if len(near):
            c=cKDTree(near).query(q['cord'][i])[0]
            row+=[c.min(),(c<.43).sum()]
        else:row+=[66,0]
        vals.append(row)
    vals=np.array(vals)
    np.savetxt(here/(r+'-clear.tsv'),vals,fmt='%.3f',delimiter='\t',header='s\tplategap\tplatesub\tLsub\tRsub\tstrapgap\tstrapsub')
    print(r)
    for col,title in [(2,'plate'),(3,'left'),(4,'right'),(6,'cord')]:
        event=vals[:,col]>0
        for start,stop in np.flatnonzero(np.diff(np.r_[0,event,0])).reshape(-1,2):
            z=vals[start:stop]
            print(title,'%.2f → %.2f peak %d at %.3f'%(z[0,0],z[-1,0],z[:,col].max(),z[z[:,col].argmax(),0]))
if __name__=='__main__':
    log(f'CPU PID {os.getpid()} {sys.executable} {" ".join(sys.argv)} 计算着装接触，请勿中断')
    q=read('medallion/acting/'+sys.argv[1])
    for r in 'GB':inspect(q,r)
    log(f'PID {os.getpid()} 完成 B/G-clear.tsv，下一步核查峰值。')
