"""Film-mesh inspection. Positions are kept in a common translated frame."""
import sys,os,time,json,hashlib
import ctypes as C
import numpy as np
from datetime import datetime
from pathlib import Path
from itertools import combinations,product
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'look'),str(ROOT/'Telecast')]
from core import actors,load
from tvhill import sycamore,twig,shoot
from race import run as actor_run
def run(t,who):
    p=actor_run(t,who)
    if who=='B' and os.environ.get('CHECK_GUIDE')=='1':
        from race.wood import guide as palm_guide
        return palm_guide(t,p)
    return p
from august import trim_vertices,trim_faces,guide,cap

start=time.perf_counter()
def log(message):
    msg=f'{datetime.now().astimezone().isoformat()} PID{os.getpid()} {message} ({time.perf_counter()-start:.2f}s)'
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as fp:fp.write('- '+msg+'\n')
    print(msg,flush=True)

dllpath=os.add_dll_directory('tool-bin')
lib=C.CDLL(str(HERE/'distance.dll'))
p=C.c_void_p
for name,restype,args in [('create',p,[p,p,C.c_int]),('update',None,[p,p]),('dispose',None,[p]),('nearest',C.c_double,[p,p,C.c_double,p]),('skin',None,[C.c_int,p,p,p,p,p])]:
    f=getattr(lib,name);f.argtypes=args;f.restype=restype

origin=np.array([0.,-1000.,0.])
digits=('thumb','index','middle','ring','little')
def xyz(v):
    assert v.flags.c_contiguous
    return v.ctypes.data

class Body:
    def __init__(self,key,vertices,faces,idx=None):
        self.key=key
        self.v=vertices
        self.f=np.ascontiguousarray(faces,dtype='u4')
        self.idx=idx
        assert self.v.dtype=='f8' and self.f.ndim==2 and self.f.shape[1]==3
        self.ptr=lib.create(xyz(self.v),xyz(self.f),len(self.f))
    def refit(self):
        lib.update(self.ptr,xyz(self.v))
    def pose(self,verts,m):
        self.v[:]=verts@m[:3,:3].T+(m[:3,3]-origin)
        self.refit()
    def query(self,other,t,limit=1.e4):
        points=np.empty(8)
        distance=lib.nearest(self.ptr,other.ptr,float(limit),points.ctypes.data)
        if distance<0.:return
        i,j=(int(x) for x in points[:2])
        def label(b,i):
            return b.key if b.idx is None else b.key+'.'+str(b.idx[i])
        return [round(float(t),8),distance,label(self,i),label(other,j),(points[2:5]+origin).round(7).tolist(),(points[5:]+origin).round(7).tolist(),i,j]
    def __del__(self):
        if hasattr(self,'ptr'):lib.dispose(self.ptr)

def tests():
    xy=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    a=Body('A',xy,[[0,1,2]])
    b=Body('B',xy.copy(),[[0,1,2]])
    for z,d in (([.21,.21,1.73],1.73),([.2,.1,0.],0.),([2.,0.,0.],1.),([.8,.8,0.],.6/np.sqrt(2))):
        b.v[:]=xy+z;b.refit();r=a.query(b,0);assert abs(r[1]-d)<1.e-10,(r,d)
    b.v[:]=[[.19,.23,-1],[.19,.23,1],[.2,.4,-1]];b.refit()
    assert a.query(b,0)[1]==0.
    b.v[:]=[[.5,-.5,.1],[.5,.5,.1],[.5,-.4,1.]];b.refit()
    assert abs(a.query(b,0)[1]-.1)<1.e-10 and a.query(b,0,.09) is None
    log('BVH 6 组单测通过，平行、边边、穿过、共面、限长。')

class Actor:
    def __init__(self,who,mode='full'):
        self.who=who
        m=load(actors[who]+'.npz');self.base=m['verts'].astype('f8')
        self.points=self.base.copy()
        self.bones=m['ids'].astype('u2')
        self.weights=m['weights'].astype('f8')
        self.weights/=self.weights.sum(1)[:,None]
        self.parts={};self.tips={};self.nails={}
        hands={'hand.L':list(range(25,31)),'hand.R':list(range(31,37))}
        anatomy={'face':list(range(25)),**hands}
        if who=='G':
            anatomy.update({'torso':[37,38,39,57,61], 'arm.L':[40,56], 'arm.R':[47,60],
                     'skirt':[54,55,58,59,62,63,64],'legs':[*range(41,47),*range(48,54),*range(65,71)],'hair':list(range(71,len(m['mesh_names'])))})
        else:
            anatomy.update({'torso':list(range(37,45)),'arm.L':[45,46,47],'arm.R':[56,57,58],
                      'legs':[*range(48,56),*range(59,79)],'hair':list(range(79,len(m['mesh_names'])))})
        assert sorted(k for seq in anatomy.values() for k in seq)==list(range(len(m['mesh_names'])))
        count=0
        for name,keys in anatomy.items():
            faces=np.concatenate([m['tris'][slice(*m['tri_offsets'][k:k+2])] for k in keys])
            count+=len(faces)
            if mode=='brief' and name not in ('hand.R','face'):continue
            if mode=='grasp' and name!='hand.R': continue
            if mode=='fingers' and not name.startswith('hand'):continue
            labels=None
            if name in hands:
                first=43 if name.endswith('R') else 27
                dom=self.bones[np.arange(len(self.bones)),self.weights.argmax(axis=1)].astype(int)
                groups=np.maximum(-1,(dom-first)//3)
                groups[(dom<first)|(dom>=first+15)]=-1
                fg=groups[faces]
                # Unique inward polygons only when measuring adjacent fingers.
                labels=np.array(('palm',)+digits)[fg[:,0]+1]
                if mode in ('fingers','grasp','probe'):
                    for i,digit in enumerate(digits):
                        key=who+'.'+name+'.'+digit
                        ff=faces[np.all(fg==i,axis=1)]
                        self.tips[key]=Body(key,self.points,ff)
            if mode!='fingers':
                key=who+'.'+name
                self.parts[key]=Body(key,self.points,faces,labels)
        assert count==len(m['tris'])
        if mode not in ('grasp','fingers'):
            a,faces=(cap()['verts'],cap()['tris']) if who=='B' else (trim_vertices(guide(442.)),trim_faces()[0])
            self.ext=Body(who+('.cap' if who=='B' else '.tresses'),a.astype('f8'),faces)
            self.parts[self.ext.key]=self.ext
    def pose(self,t,ref=None,pose=None):
        p=pose if pose is not None else run(t,self.who)
        assert not hasattr(p,'breeze') and not hasattr(p,'cull')
        mat=p.world@p.skin
        if ref is not None:mat=ref@mat
        m=np.ascontiguousarray(mat[:,:3,:4])
        m[:,:,3]-=origin
        lib.skin(len(self.points),xyz(self.base),xyz(self.bones),xyz(self.weights),xyz(m),xyz(self.points))
        if hasattr(self,'ext'):
            if self.who=='B':self.ext.pose(cap()['verts'],mat[5])
            else:self.ext.pose(trim_vertices(guide(t)),mat[3])
        for shape in (*self.parts.values(),*self.tips.values()):
            if shape is not getattr(self,'ext',None):shape.refit()
        self.p=p
        return p

class Stick:
    def __init__(self):
        self.source=sycamore().literal()
        self.v=self.source['verts'].astype('f8')
        self.all=Body('tree',self.v,self.source['tris'],np.repeat(np.arange(7),40))
        self.fork=Body('fork',self.v,self.source['tris'][160:],np.repeat(np.arange(4,7),40))
    def pose(self,p):
        self.m=twig(p)
        self.all.pose(self.source['verts'],self.m)
        self.fork.refit()
    def tolocal(self,w):
        return (np.array(w)-self.m[:3,3])@self.m[:3,:3]

if __name__=='__main__':
    tests()
    t=445.28333333333336
    a,b=Actor('G','probe'),Actor('B','probe')
    s=Stick();s.pose(a.pose(t));b.pose(t)
    for part in [*a.parts.values(),*b.parts.values(),*a.tips.values(),*b.tips.values()]:
        row=s.all.query(part,t)
        print(part.key,round(row[1],5),row[2:4],s.tolocal(row[4]).round(3),flush=True)
    for actor in [a,b]:
        for side in ('R','L'):
            hand=[q for q in actor.tips.values() if '.hand.'+side+'.' in q.key]
            print('finger spacing',actor.who,side,[(x.key[9:],y.key[9:],round(x.query(y,t)[1],4)) for x,y in combinations(hand,2)])
    log('关键 F445.2833 实模初测完成，见 probe.log。下一步整段外部碰撞。')
