"""Separation tests from the complete singing poses. Degrees of detail increase near contact."""
from snapshot import *
import gpu
from itertools import product,groupby
parts=['face','hair','torso','skirt','arm.L','arm.R','hand.L','hand.R','legs','mic']
axes=unit(np.asarray([[1,0,0],[0,1,0],[0,0,1],[1,1,0],[1,-1,0],[1,0,1],[1,0,-1],[0,1,1],[0,1,-1],[1,1,1],[1,1,-1],[1,-1,1],[1,-1,-1]],float)).astype('f4')
def chunks(tag):
    m=array(tag)
    tags=gpu.tags(m,tag)[:,0].astype(int)
    base=np.repeat(m['mesh_parts'],np.diff(m['vert_offsets']))
    x,y,z=m['verts'].T
    categories=np.full(len(x),2,dtype=int)
    categories[base==1]=0
    categories[base==3]=1
    categories[(base==4)&(z<97)]=3
    arm=((base==2)&(abs(x)>13))|(tags==8)|((base==4)&(abs(x)>14)&(z>111))
    categories[arm]=4+(x[arm]<0)
    hand=base==5;categories[hand]=6+(x[hand]<0)
    categories[base==6]=8
    tri_categories=categories[m['tris'][:,0]]
    assert m['weights'].min()>=0 and abs(m['weights'].sum(1)-1).max()<1e-6
    for g,name in enumerate(parts):
        if name=='mic':
            mic=core.data('props/mic')
            v=np.ascontiguousarray(mic['verts'],dtype='f4')
            ids=np.zeros((len(v),4),dtype='u2');ids[:,0]=58
            w=np.zeros((len(v),4),dtype='f4');w[:,0]=1
            yield name,SimpleNamespace(v=v,ids=ids,w=w,tag=np.zeros(len(v),'i4'),tri=np.ascontiguousarray(mic['tris'],dtype='u4'),lip=0.)
        else:
            t=m['tris'][tri_categories==g]
            ind,u=np.unique(t,return_inverse=True)
            yield name,SimpleNamespace(v=np.ascontiguousarray(m['verts'][ind]),ids=np.ascontiguousarray(m['ids'][ind]),w=np.ascontiguousarray(m['weights'][ind]),tag=np.ascontiguousarray(tags[ind],dtype='i4'),tri=u.reshape(-1,3).astype('u4'),lip=143. if tag=='Y' else 143.38)
def read(tag):
    return [np.load(ROOT/'trial'/(tag+'_'+name+'.npy'),mmap_mode='r') for name in ['sing','aux']]
def bounds(a,skin,aux):
    # Bound each triangle using positive bone weights, the exact maximum wind and a mouth bound.
    hi=np.full((len(skin),len(axes)),-np.inf,'f4');lo=-hi
    wind=np.column_stack([1.28*abs(aux[:,0]),1.28*abs(aux[:,1]),.19*abs(aux[:,1])])
    lips=np.column_stack([np.zeros(len(aux)),.42*abs(aux[:,3])+.23*abs(aux[:,4]),1.05*abs(aux[:,3])+.79*abs(aux[:,5])])
    for bone in np.unique(a.ids[a.w>0]):
        flag=((a.ids==bone)&(a.w>0)).any(axis=1)
        v=a.v[flag];mx=v.max(0);mn=v.min(0)
        c=(mx+mn)*.5;r=(mx-mn)*.5+.0005
        tag=a.tag[flag]
        if np.isin(tag,[3,7,9,12]).any():r=r+wind
        if (tag==1).any():r=r+lips
        m=skin[:,bone]
        proj=axes@m
        center=proj[:,:,:3]@c + proj[:,:,3]
        clip=abs(proj[:,:,:3])
        radii=clip@r if r.ndim==1 else (clip@r[:,:,None])[:,:,0]
        hi=np.maximum(hi,center+radii);lo=np.minimum(lo,center-radii)
    return np.stack([lo,hi],axis=1)
def intervals(frames):
    if not len(frames):return []
    return [[round(float(T[first+z[0]]),4),round(float(T[first+z[-1]]),4),len(z)] for z in np.split(frames, np.flatnonzero(np.diff(frames)>1)+1)]
def main():
    note(f'PID {os.getpid()} python bounds.py > bounds.log，13 组分离轴，含手、双臂、头发、话筒、裙、脸、身体、鞋；CPU 单线程。')
    d={}
    for tag in 'YR':
        skin,aux=read(tag)
        for name,a in chunks(tag):
            print(tag,name,len(a.v),len(a.tri),flush=True)
            d[tag+name]=bounds(a,skin,aux)
    np.savez(ROOT/'trial'/'bounds.npz',**d)
    for x,y in product(parts,repeat=2):
        A=d['Y'+x];B=d['R'+y]
        gap=np.maximum(A[:,0]-B[:,1],B[:,0]-A[:,1]).max(1)
        frames=np.flatnonzero(gap<1.)
        if len(frames):print(x,y,len(frames),gap.min(),intervals(frames))
    note('第一层轴分离检验完成，trial/bounds.npz。再对候选组合执行真实顶点检验。')
if __name__=='__main__':main()
