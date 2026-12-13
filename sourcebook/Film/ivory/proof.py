"""Independent CPU forward kinematics and full-mesh z-buffer contact views."""
from pose import *
from PIL import Image,ImageDraw
import ctypes
z=dict(np.load(here/'Q.npz'))
dll=ctypes.CDLL(str((here/'../artkeys/proof.dll').resolve()))
pr=dict(piano)
rig=dict(rig)
M_inv=np.linalg.inv(m)
def FK(F):
 Q=z['q'][F]
 B=np.broadcast_to(np.eye(4),Q.shape[:-1]+(4,4)).copy()
 B[...,:3,:3]=Rot.from_quat(np.roll(Q.reshape(-1,4),-1,axis=1)).as_matrix().reshape(Q.shape[:-1]+(3,3))
 B[...,0,:3,3]=z['loc'][F]
 A=m@B@M_inv
 for i,j in enumerate(parent):
  if j!=-1:A[...,i,:,:]=A[...,j,:,:]@A[...,i,:,:]
 return A
def projected(v,ids,weights,P):
 out=np.zeros_like(v)
 for i in range(4):
  w=weights[:,i]
  good=w>0
  T=P[ids[good,i]]
  out[good]+=w[good,None]*(mat(T[:,:3,:3],v[good])+T[:,:3,3])
 return out
def skin(P,sel=slice(None)):
 return projected(rig['verts'][sel],rig['ids'][sel],rig['weights'][sel],P)
def body(F,only=None):
 P=FK(F);v=skin(P)
 tris=rig['tris'];lum=np.zeros(len(v),dtype='f')
 filtparts=[]
 for j,n in enumerate(rig['mesh_names']):
  g=rig['mesh_parts'][j]
  value=[0,.65,.57,.105,.21,.15,.13][g]
  if j in [150,159]:value=.55 if j==150 else .68
  if j in [0,5,24,37,56]:value=.67
  if j in [29,61,27,28,59,60,127,130,123,124,132,121,142,143,151,152] or 'Nail' in n:value=.96
  if j in [3,7,15,26,39,47,58,31,32,63,64]:value=.04
  if j in [69,70,71,72,73,74,75,133,134,135,136]:value=.43
  if j in [164,171,166,173]:value=.38
  lum[slice(*rig['vert_offsets'][j:j+2])]=value
  if not only or g in only:filtparts.append(tris[slice(*rig['tri_offsets'][j:j+2])])
 tri=np.vstack(filtparts)
 pv=pr['verts'].copy()
 for i,d in enumerate(press[F]):
  if d==0:continue
  idx=pr['part']==i+21
  pv[idx]=mat(rx(np.degrees(d*pr['angle'])),pv[idx]-piv[i])+piv[i]
 if 'pedal' in z:
  pv[z['pedal_vid']]+=z['pedal'][F]*z['pedal_displacement']
 return np.vstack([v,pv]),np.vstack([tri,pr['tris']+len(v)]),np.r_[lum,pr['value']].astype('f')
def shot(scene,eye,target,width=120,up=(0,0,1),px=820,py=520,ss=1):
 v,t,val=scene
 eye=np.asarray(eye,float);target=np.array(target,float)
 f=unit(target-eye);r=unit(np.cross(f,up));u=unit(np.cross(r,f))
 proj=(v-eye)@np.array([r,-u,f]).T
 w=ss*px;h=ss*py
 depth=proj[:,2]
 scale=np.linalg.norm(target-eye)/np.maximum(.2,depth)*w/width
 proj[:,:2]=proj[:,:2]*scale[:,None]+np.array([w/2,h/2])
 proj[:,2]=1/np.where(depth>1,depth,-1)
 proj=np.ascontiguousarray(proj,dtype='f')
 tri=np.ascontiguousarray(t,dtype=np.uint32)
 buf=np.full((h,w),244,'uint8')
 ptr=lambda x:ctypes.c_void_p(x.ctypes.data)
 dll.draw(ptr(buf),w,h,ptr(proj),ptr(tri),ptr(val),len(tri))
 return Image.fromarray(buf).resize((px,py),Image.Resampling.LANCZOS)
def collage(items,name='proof',nx=2,w=720,h=420,ss=1):
 im=Image.new('L',(nx*w,h*((len(items)+nx-1)//nx)),255)
 oldF=-1
 for i,(sec,eye,target,width) in enumerate(items):
  F=round(60*sec)
  if F!=oldF: scene=body(F);oldF=F
  a=shot(scene,eye,target,width,px=w,py=h,ss=ss)
  d=ImageDraw.Draw(a)
  d.rectangle((6,6,118,26),fill=15)
  d.text((10,10),f'{F/60:7.3f}s  {F:05d}',fill=249)
  im.paste(a,(i%nx*w,i//nx*h))
 im.save(here/(name+'.png'))
if __name__=='__main__':
 collage([(2.90,(-26,3,134),(-25,-1,76),36),
 (2.90,(-81,10,91),(-25,-1,76),41),
 (2.90,(151,1,102),(-5,20,84),147),
 (2.90,(-11,-51,158),(-11,22,89),101),
 (6.38,(-12,5,141),(-10,1,76),37),
 (31.8,(0,7,137),(0,2,76),56),
 (116.25,(-130,35,103),(-5,21,88),138),
 (126.90,(22,3,173),(17,0,76),78)],'first')
