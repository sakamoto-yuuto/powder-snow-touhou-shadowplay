"""Silhouette checks through the real Pose path, independently of the final film."""
import ctypes as C
import cv2
import numpy as np
cv2.setNumThreads(1)
from audit import *
sys.path.insert(0,str(ROOT.parent/'look'))
import core
lib=C.CDLL(str(ROOT.parent/'walk'/'inspect.dll'))
ptr=C.c_void_p
lib.skin.argtypes=[C.c_int]+5*[ptr]
lib.skin.restype=None
lib.zbuffer.argtypes=[C.c_int]*3+[ptr]*5+[C.c_int]
lib.zbuffer.restype=None
def ar(x):
    assert x.flags.c_contiguous
    return ptr(x.ctypes.data)
def rigdata(tag):
    m=array(tag)
    m['layers']=np.repeat(m['mesh_parts'].astype('u2'),np.diff(m['tri_offsets']))
    m['pixels']=np.empty_like(m['verts'])
    return m
def point(a,m,j):
    obj=core.Pose(a.tag,a.d['q'][j],a.d['loc'][j]);obj.world=a.world[j]
    b=obj.world@obj.skin
    err=max(norm(core.at(b[i],a.g.h[a.g.names[i]])-a.h[i][j]) for i in KEY)
    assert err<.001,err
    af=np.ascontiguousarray(b[:,:3,:],dtype='f4')
    V=m['verts'];ids=m['ids'];weights=m['weights']
    assert V.dtype==weights.dtype=='f4' and m['tris'].dtype=='u4' and ids.dtype=='u2'
    lib.skin(len(V),ar(V),ar(ids),ar(weights),ar(af),ar(m['pixels']))
    return m['pixels']
def drawpair(actors,meshes,t,w,h,mode='full'):
    j=min(core.END-1,round(t*60))
    sel=list('YR') if t>=251 else ['R']
    if mode=='Y':sel=['Y']
    if mode=='R':sel=['R']
    world=np.mean([actors[k].world[j,:3,3] for k in sel],axis=0)
    sep=abs(actors['Y'].world[j,0,3]-actors['R'].world[j,0,3])
    center=world.copy();center[2]=82.
    az=0;el=6
    visHeight=max(184.,(sep+89.)*h/w)
    if mode=='lower':center[2]=44;visHeight=max(104.,(sep+66)*h/w);el=3
    elif mode in ['Y','R']:
        center[2]=49;visHeight=109.;az=52 if mode=='Y' else 36;el=5
    elif mode=='above':el=64;az=-20
    if len(sel)==1 and mode=='full':visHeight=183.;az=22.
    right=rz(az)@X;forward=rz(az)@Y*np.cos(np.deg2rad(el))-Z*np.sin(np.deg2rad(el));up=np.cross(right,forward)
    scale=h*2/visHeight
    cam=np.column_stack([scale*right,-scale*up,forward]).astype('f4')
    shift=(np.array([w,h,450.])-center@cam).astype('f4')
    img=np.full((2*h,2*w,3),(241,243,245),np.uint8)
    depth=np.full((2*h,2*w),20000.,dtype='f4')
    layers=np.zeros_like(depth,dtype='u2')
    for name in sel:
        m=meshes[name]
        v=point(actors[name],m,j)
        proj=v@cam+shift
        layers.fill(0)
        lib.zbuffer(len(m['tris']),2*w,2*h,ar(m['tris']),ar(proj),ar(m['layers']),ar(depth),ar(layers),0)
        color=(49,38,35) if name=='Y' else (98,75,35)
        img[layers>0]=color
        shoes=(layers==6)
        img[shoes]=np.array(color)+[21,22,22]
        if mode!='full':
            for k in [12,19]:
                c=actors[name].h[k][j].copy()
                c[2]=0.;x,y,z=c@cam+shift
                cv2.ellipse(img,(int(x),int(y)),(max(3,int(scale*4.)),1),(0.),0,360,(110,130,150),1)
    far=cv2.dilate(depth,np.ones((3,3),np.uint8))
    img[(far-depth>3.8)&(far<5000.)]=(228,232,234)
    return cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
def mosaic(actors,meshes,tiles,file,cols,w,h):
    board=np.full((((len(tiles)+cols-1)//cols)*(h+20),cols*w,3),(42,34,32),np.uint8)
    for k,(t,mode) in enumerate(tiles):
        tile=drawpair(actors,meshes,t,w,h,mode)
        x=k%cols*w;y=k//cols*(h+20)
        board[y+20:y+20+h,x:x+w]=tile
        cv2.putText(board,f'{t:07.3f}    {mode}',(x+5,y+14),cv2.FONT_HERSHEY_SIMPLEX,.40,(217,227,236),1,cv2.LINE_AA)
    cv2.imwrite(str(ROOT/file),board,[cv2.IMWRITE_JPEG_QUALITY,91])
    note(f'{file} 通过 core.Pose 生成 {len(tiles)} 格实网格缩略预演。')
def run():
    note(f'PID {os.getpid()} python proof.py > proof.log，CPU 单线程，预览取Y/R 的完整矩阵，不写入共享状态。')
    acts={k:load(k) for k in 'YR'};meshes={k:rigdata(k) for k in 'YR'}
    times=[192.65,193.50,195.1,196.2,197.58,245.8,251.05,251.85,252.4,253.1,254.19,293.,296.82,298.8,301.,326.35,328.9,334.17,337.3,339.5,345.,363.6,366.9,376.8,379.3,380.03,380.80,381.5,382.35,386.9,397.2,446.8]
    mosaic(acts,meshes,[(t,'full') for t in times],'stages.jpg',4,352,186)
    tiles=[(t,k) for k,row in [('R',[192.67,193.43,194.05,194.21,194.5,194.99,196.36,197.6]),('Y',[251.36,251.92,252.33,252.6,252.86,253.2,253.84,254.1]),('Y',[379.23,379.78,380.1,380.51,380.8,381.27,381.75,382.49]),('R',[379.9,380.26,380.7,381.08,381.32,381.8,382.25,382.9])] for t in row]
    mosaic(acts,meshes,tiles,'shoes.jpg',8,185,226)
    mosaic(acts,meshes,[(t,'lower') for t in [298.5,301.,326.,329.,332.,335.,336.8,339.,362.45,374.,379.3,379.75,380.,380.4,380.75,381.2,381.57,381.92,382.23,387.]],'duet.jpg',4,326,183)
if __name__=='__main__':run()
