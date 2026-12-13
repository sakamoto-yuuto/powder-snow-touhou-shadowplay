"""CPU-only orthographic views of the exact triangles checked by the audit."""
from surfaces import *
import cv2
cv2.setNumThreads(1)
from core import Rz,Rx
from race.wood import guide as settle
zbuf=C.CDLL(str(ROOT/'walk/inspect.dll')).zbuffer
zbuf.argtypes=[C.c_int]*3+[C.c_void_p]*5+[C.c_int]
zbuf.restype=None
log('CPU1 & $py -B pictures.py > pictures.log，六格局部正交实模。')
A=Actor('G');B=Actor('B');s=Stick()
def norm(a):return a/np.linalg.norm(a)
def camera(az,el):
    M=Rz(az)@Rx(90+el)
    return M[:,0],M[:,1],-M[:,2]
def palette(name):
    n=name.split('.')[1] if '.' in name else name
    return {'tree':(37,88,179),'skirt':(105,76,64),'arm':(103,93,92),'hand':(182,182,204),
        'legs':(109,86,67),'face':(141,123,112),'hair':(40,31,29),'cap':(134,102,55),
        'tresses':(64,41,38)}.get(n,(81,67,58))
def render(t,choices,center,width,view,title):
    W,H=368,252
    x,y,z=view
    frame=np.column_stack((x*2*W/width,-y*2*W/width,z))
    depth=np.full((2*H,2*W),20000.,dtype='f4')
    labels=np.zeros_like(depth,dtype='u2')
    colors=[(236,243,247)]
    for j,b in enumerate(choices):
        if b is None:continue
        v=np.ascontiguousarray((b.v-center)@frame+[W,H,450.],dtype='f4')
        colors.append(palette(b.key))
        k=np.full(len(b.f),len(colors)-1,dtype='u2')
        zbuf(len(b.f),2*W,2*H,xyz(b.f),xyz(v),xyz(k),xyz(depth),xyz(labels),0)
    img=np.array(colors,dtype='u1')[labels]
    fg=labels>0
    near=cv2.erode(depth,np.ones((3,3),'u1'))
    img[(depth-near>.037*width)&fg]=(47,37,30)
    panel=cv2.resize(img,(W,H),interpolation=cv2.INTER_AREA)
    stripe=np.full((29,W,3),(45,38,30),dtype='u1')
    cv2.putText(stripe,f'{t:8.4f}    '+title,(9,20),cv2.FONT_HERSHEY_SIMPLEX,.49,(230,235,235),1,cv2.LINE_AA)
    return np.vstack([panel,stripe])
def actor(t):
    p=B.pose(t,pose=settle(t,actor_run(t,'B')))
    s.pose(A.pose(t))
    return p
def full(t,az,el,title,width=182.,dy=3.):
    p=actor(t);target=p.pt(1)-origin+[0,0,dy]
    parts=(*B.parts.values(),s.all)
    return render(t,parts,target,width,camera(az,el),title)
def close(t,key,title,width,flip=1):
    actor(t)
    near=(B if key[0]=='B' else A).parts[key]
    row=s.all.query(near,t)
    p,q=np.array(row[4:6])-origin
    x=norm(q-p);y=s.m[:3,2];y=norm(y-x*(x@y))
    z=-np.cross(x,y)*flip
    return render(t,[s.all,near],(p+q)/2,width,(x*flip,y,z),title)
def pair(t):
    p=actor(t)
    target=(p.pt(1)+A.p.pt(1))/2-origin
    target[2]=57.
    return render(t,[*A.parts.values(),*B.parts.values(),s.all],target,204.,camera(47,12),'REACH')
def knee(t):
    p=actor(t)
    a=B.parts['B.hand.L'];b=B.parts['B.legs']
    r=a.query(b,t);x=np.array(r[4])-origin
    return render(t,[a,b,B.parts['B.arm.L']],x,31.,camera(62,7),'HAND ON KNEE')
shots=[
 full(437.4166667,42,5,'COUNTERSTEP',186),
 full(443.4,44,8,'INHALE',172.,-1.),
 pair(445.2833333),
 knee(443.4),
 close(445.2863,'B.hand.R','INDEX / STEM',10.5,-1),
 close(445.2969,'B.cap','PEAK / TIP',14.5,1)]
sheet=np.vstack([np.hstack(shots[:3]),np.hstack(shots[3:])])
assert cv2.imwrite(str(HERE/'contacts.jpg'),sheet,[cv2.IMWRITE_JPEG_QUALITY,95])
log('contacts.jpg 完成，下一步目检与最终复核。')
