"""Independent CPU projection, two-sided high-contrast emission, no GPU."""
from drawing import *
from layout import *
from PIL import Image
import ctypes
dll=ctypes.CDLL(str(here/'proof.dll'))
q=np.load(here/'piano.npz')
v=q['verts'].astype(float);tri=q['tris'];val=q['value'];parts=q['part']
roll=np.load(here/'notes.npz')['press']
def proof(name,eye,target,width=302,exclude=(),closed=False,frame=0,px=1250,py=760,ss=2,camera_up=(0,0,1),perspective=True):
    xyz=v.copy()
    for i,x in enumerate(roll[frame]):
        if x<=0:continue
        k=(parts==21+i)
        xyz[k]=(xyz[k]-pivots[i])@rx(x*angle).T+pivots[i]
    if closed:
        for num,n,rot in [(2,'lid',ry),(3,'rod',ry),(4,'rack',rx)]:
            k=parts==num;a=q[n+'_pivot']
            xyz[k]=(xyz[k]-a)@rot(q[n+'_close']).T+a
    eye=np.asarray(eye,float);target=np.array(target,float)
    f=unit(target-eye);r=unit(np.cross(f,camera_up));u=unit(np.cross(r,f))
    proj=(xyz-eye)@np.array([r,-u,f]).T
    w=ss*px;h=ss*py
    depth=proj[:,2]
    scale=(np.linalg.norm(target-eye)/np.maximum(.1,depth) if perspective else np.ones_like(depth))*w/width
    proj[:,:2]=proj[:,:2]*scale[:,None]+np.array([w/2,h/2])
    proj[:,2]=1/depth
    proj=np.ascontiguousarray(proj,dtype='f')
    indices=np.ascontiguousarray(tri[~np.isin(parts[tri[:,0]],exclude)])
    buf=np.full((h,w),255,'uint8')
    ptr=lambda x:ctypes.c_void_p(x.ctypes.data)
    dll.draw(ptr(buf),w,h,ptr(proj),ptr(indices),ptr(val),len(indices))
    im=Image.fromarray(buf).resize((px,py),Image.Resampling.LANCZOS)
    im.save(here/'proofs'/(name+'.png'))
    return im
if __name__=='__main__':
    (here/'proofs').mkdir(exist_ok=True)
    proof('stage',(-470,164,199),(0,-92,75),442)
    proof('hero',(288,370,122),(0,-85,78),443)
    proof('chord',(-35,104,140),(-10,-7,81),120,[1],frame=175)
    proof('front',(-34,366,294),(0,-68,83),476)
    proof('silhouette',(-450,-18,103),(0,-103,87),385,perspective=False)
    proof('interior',(-58,-73,252),(0,-126,86),189,[2,3],camera_up=(0,-1,0))
    proof('keys',(-35,31,91),(-12,-4,74),49,[1],frame=175)
    proof('lyre',(-44,92,27),(0,-18,21),74,[1])
    proof('closed',(282,302,226),(0,-83,54),407,closed=True)
    proof('overhead',(0,-103,588),(0,-103,91),367,[2,3],camera_up=(0,-1,0),px=1250,py=1230,perspective=False)
