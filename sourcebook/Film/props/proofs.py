"""CPU test camera. A moving picture can be bound only to the CRT's glass group."""
from atelier import *
from PIL import Image
import ctypes
dll=ctypes.CDLL(str(here/'chart.dll'))
folder=here/'proofs';folder.mkdir(exist_ok=True)
def photograph(stem,label,eye,target,width,px=860,py=620,ss=2,exclude=(),flip=False,up=(0,0,1),texture=False):
    z=np.load(here/(stem+'.npz'));xyz=z['verts'].astype(float);tri=z['tris'];c=z['inverse' if flip else 'value'];pid=z['part'];uv=z['uv']
    tri=tri[~np.isin(pid[tri[:,0]],exclude)]
    eye=np.array(eye,float);tar=np.array(target,float)
    f=unit(tar-eye);r=unit(np.cross(f,up));u=unit(np.cross(r,f))
    proj=(xyz-eye)@np.array([r,-u,f]).T
    w=ss*px;h=ss*py
    scale=np.linalg.norm(tar-eye)/np.maximum(.1,proj[:,2])*w/width
    proj[:,:2]=proj[:,:2]*scale[:,None]+np.array([w/2,h/2])
    proj[:,2]=1./proj[:,2]
    c=np.ascontiguousarray(c,'f');proj=np.ascontiguousarray(proj,'f');tri=np.ascontiguousarray(tri,'uint32')
    buf=np.full((h,w),0 if flip else 255,'uint8')
    ptr=lambda x:ctypes.c_void_p(x.ctypes.data)
    if not texture: uv=np.full_like(uv,-1.)
    dll.chart(ptr(buf),w,h,ptr(proj),ptr(tri),ptr(c),len(tri),ptr(uv))
    im=Image.fromarray(buf).resize((px,py),Image.Resampling.LANCZOS)
    im.save(folder/(label+'.png'))
    return im
def pair(name,a,b):
    montage=Image.new('L',(a.width+b.width,max(a.height,b.height)),255)
    montage.paste(a,(0,0));montage.paste(b,(a.width,0))
    montage.save(folder/(name+'.png'))
def stage():
    pair('mic',photograph('mic','mic-lit',(17,-40,9),(0,0,1),24,650,700,up=(.51,0,1),ss=3),
         photograph('mic','mic-dark',(-8,-33,9),(0,0,7.2),9.5,650,700,up=(-.65,0,1),ss=3,flip=True))
    pair('tally',photograph('tally','tally-lit',(-59,-66,50),(0,-1,8.3),55,650,505),
         photograph('tally','tally-dark',(37,-48,24),(0,-11,10.3),33,650,505,flip=True))
def award():
    pair('medal',photograph('medal','medal-lit',(0,-39,.1),(0,0,0),20.,680,680,exclude=(2,)),
         photograph('medal','medal-dark',(29,-50,12),(0,0,0),20.,680,680,exclude=(2,),flip=True))
    photograph('medal','medal-chain',(-22,-49,11),(0,0,7),39,650,740)
def television():
    pair('crt',photograph('crt','crt-lit',(-33,-121,27),(0,12,5),103.,710,625),
         photograph('crt','crt-dark',(67,-109,24),(0,11,6),111.,710,625,flip=True))
    photograph('crt','screen',(0,-88,0),(0,0,0),65.,850,650,exclude=(2,),texture=True)
    photograph('crt','screen-angle',(-49,-71,17),(0,0,0),58.,850,650,exclude=(2,),texture=True)
    photograph('crt','rear',(72,110,36),(0,19,7),115.,760,680)
if __name__=='__main__':
    stage()
    if (here/'medal.npz').exists():award()
    if (here/'crt.npz').exists():television()
