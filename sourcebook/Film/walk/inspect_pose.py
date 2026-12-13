"""Compositional, mesh-accurate silhouette proof. No video, camera object or scene."""
from produce import *
import ctypes
import cv2
cv2.setNumThreads(1)
lib=ctypes.CDLL(str(ROOT/'inspect.dll'))
ptr=ctypes.c_void_p
def arr(a):
    assert a.flags.c_contiguous
    return ptr(a.ctypes.data)
lib.skin.argtypes=[ctypes.c_int]+5*[ptr]
lib.skin.restype=None
lib.zbuffer.argtypes=[ctypes.c_int]*3+[ptr]*5+[ctypes.c_int]
lib.zbuffer.restype=None
V=MESH['verts'];ids=MESH['ids'];weights=MESH['weights'];tri=MESH['tris']
assert V.dtype==weights.dtype=='f4' and tri.dtype=='u4' and ids.dtype=='u2'
layers=np.repeat(np.arange(len(MESH['mesh_names']),dtype='u2'),np.diff(MESH['tri_offsets']))
def shape(aff):
    aff=np.ascontiguousarray(aff,dtype='f4')
    out=np.empty_like(V);assert aff.shape==(58,3,4)
    lib.skin(len(V),arr(V),arr(ids),arr(weights),arr(aff),arr(out))
    return out
def depth(screen,width,height,perspective=False):
    screen=np.ascontiguousarray(screen,dtype='f4')
    z=np.full((height,width),10000.,dtype='f4')
    l=np.full_like(z,65535,dtype='u2')
    lib.zbuffer(len(tri),width,height,arr(tri),arr(screen),arr(layers),arr(z),arr(l),int(perspective))
    return z,l
class Study:
    def __init__(self,slug,out=ROOT/'trial'):
        g=model()
        self.sl=slug
        with np.load(out/(slug+'.npz')) as a:self.a={k:a[k] for k in a.files}
        self.h,self.m=decode(g,self.a['q'],self.a['loc'])
        self.aff=np.concatenate([self.m,(self.h-mv(self.m,g.rest[:,:3,3]))[...,None]],axis=-1)
    def vertices(self,j):return shape(self.aff[j])
    def project(self,j,v,w,h,mode='front'):
        center=self.h[j,1].copy()
        center[2]=88.
        yaw0,pitch,width=0,0,h/191.
        if mode=='throw':
            c=self.a
            a=v-c['eye'][j]
            z=a@c['forward'][j]
            scale=h*c['focal'][j]/z
            return np.column_stack([w/2+scale*(a@c['right'][j]),h/2-scale*(a@c['up'][j]),z])
        if mode=='back':yaw0=177
        elif mode=='three':yaw0=-37
        elif mode=='side':yaw0=87
        elif mode=='above':
            yaw0,pitch=144,-58
        elif mode=='sneaker':
            yaw0,pitch=113,2
            center=self.h[j,12].copy();center[2]=13
            width=h/42.
        elif mode=='corner':
            yaw0,pitch=147,0
            center=self.h[j,3].copy();center[2]=140
            width=h/84.
        elif mode in ['coat','coat2','coat3']:
            yaw0={'coat':0,'coat2':70,'coat3':154}[mode]
            center=self.h[j,2].copy();center[2]=111.;width=h/72.
        elif mode=='hand':
            yaw0,pitch=-10,3
            center=self.h[j,16].copy();center[2]+=3;center[:]+=self.m[j,16]@model().d['hand.R']*.7;width=h/34.
        right=rz(yaw0)@X
        fwd=(rz(yaw0)@Y)*np.cos(np.radians(pitch))+Z*np.sin(np.radians(pitch))
        up=np.cross(right,fwd);a=v-center
        return np.column_stack([w/2+width*(a@right),h/2-width*(a@up),250.+a@fwd])
    def tile(self,j,w,h,mode,SS=2,variant='rim'):
        v=self.vertices(j)
        pts=self.project(j,v,w*SS,h*SS,mode)
        z,l=depth(pts,w*SS,h*SS,mode=='throw')
        img=np.full((*z.shape,3),(236,241,245),np.uint8)
        img[z<9000]=(26,24,24)
        if variant=='color':
            for i,col in [(25,(122,94,0)),(41,(78,87,170)),(164,(192,177,87)),(170,(108,138,213)),(137,(197,175,130)),(146,(197,175,130))]:
                hi=i+(16 if i in (25,41) else 5 if i in (164,170) else 2)
                img[(l>=i)&(l<=hi)]=col
        if variant!='flat':
            zfar=cv2.dilate(z,np.ones((3,3),np.uint8))
            znear=cv2.erode(z,np.ones((3,3),np.uint8))
            ix=(zfar-z>2.5)&(zfar<9000)
            if mode in ('sneaker','coat','coat2','coat3','hand','throw'):ix|=((zfar-z)>1.8)&(zfar<9000)
            img[ix]=(196,202,200)
        return cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA),l,z
def sheet(file,tiles,w,h,ncol,var='rim'):
    out=np.full((((len(tiles)+ncol-1)//ncol)*(h+23),ncol*w,3),(48,44,41),np.uint8)
    for n,(p,j,mode) in enumerate(tiles):
        x=n%ncol*w;y=n//ncol*(h+23)
        img,_,_=p.tile(j,w,h,mode,3 if w<240 else 2,var)
        out[y+23:y+23+h,x:x+w]=img
        cv2.putText(out,f'{p.sl} {j:03} {mode}',(x+5,y+16),cv2.FONT_HERSHEY_SIMPLEX,.41,(210,230,231),1,cv2.LINE_AA)
    cv2.imwrite(str(ROOT/'proof'/(file+'.png')),out)
    note(f'proof/{file}.png 深度剪影 {len(tiles)} 幅，CPU 单线程。')
def board():
    intro,lane,snow,throw,idle=[Study(s) for s in NAMES]
    (ROOT/'proof').mkdir(exist_ok=True)
    sheet('walk',[(intro,j,'back') for j in (0,42,93,168,235,292,321,362)]+[(intro,j,'three') for j in (308,334,378,412,455,520,578,666)]+[(lane,j,'side') for j in (2,50,76,128,168,215,256,344)]+[(snow,j,'above') for j in (3,37,74,109,136,169,206,256)],170,283,8)
    sheet('coat',[(i,j,k) for i,j in [(intro,44),(intro,236),(idle,65),(lane,290),(snow,170)] for k in ['coat','coat2','coat3']],343,282,3,'color')
    sheet('sneaker',[(intro,j,'sneaker') for j in (297,302,306,310,314,316,318,322,326,334,358,387)],332,182,4)
    sheet('turn',[(intro,j,'corner') for j in (442,455,467,483,501,517,538,553,573,593,624,675)],332,203,4)
    sheet('throw',[(throw,j,'throw') for j in (0,8,16,24,30,38,46,50,58,66,70,74,75,76,77,78,80,88,94,106,116,124,130,148,166)],320,180,5)
    sheet('throw_body',[(throw,j,'three') for j in (0,25,38,50,58,66,70,76,80,88,94,116,130,148,160,168)],202,274,8)
    sheet('throw_hand',[(throw,j,'hand') for j in (50,67,71,73,74,75,76,77,79)],294,233,3,'color')
if __name__=='__main__':
    note(f'PID {os.getpid()} python inspect_pose.py > inspect_pose.log，单核 CPU 剪影和掌心诊断。')
    board()
