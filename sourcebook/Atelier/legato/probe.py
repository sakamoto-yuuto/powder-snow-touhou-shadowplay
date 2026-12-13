"""CPU collision tests on evaluated rest or posed actors, in head local space."""
import sys,os,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))


def build(full=True):
    import salon,orchestra,solo
    salon.log=lambda *q:print(*q,flush=True)
    os.chdir(HERE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    config='portrait,gaze,hair,portamento,minuet,fingers' if full else 'hair,portamento,minuet,fingers'
    obs,collection,hashes=salon.build('Y',SimpleNamespace(parts=config))
    rig=orchestra.attach('Y',obs)
    mics=solo.equip('Y',obs,rig)
    return obs,rig,mics


def coords(ob,dg,world=False):
    proxy=ob.evaluated_get(dg)
    me=proxy.data
    v=np.empty((len(me.vertices),3),dtype='f4')
    me.vertices.foreach_get('co',v.ravel())
    if world:
        m=np.asarray(proxy.matrix_world,dtype='f4')
        v=v@m[:3,:3].T+m[:3,3]
    return v


def geometry(obj,dg):
    """Retain a compact triangle array, independent of the evaluated mesh lifetime."""
    ob=obj.evaluated_get(dg)
    tri=ob.data.loop_triangles
    f=np.empty((len(tri),3),dtype='i4')
    tri.foreach_get('vertices',f.ravel())
    return f


def bvh(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


def mesh_bounds(v):
    return v.min(axis=0),v.max(axis=0)


def separated(a,b):
    return (a[1]<b[0]).any() or (b[1]<a[0]).any()


def transform(v,mat):
    a=np.asarray(mat,dtype='f4')
    return v@a[:3,:3].T+a[:3,3]


class Set:
    def __init__(self,obs,mics):
        self.hair=[o for o in obs if o.type=='MESH' and o.get('hair_zone')=='Back']
        self.main=next(o for o in self.hair if o.name.endswith('.Cascade'))
        self.blockers=[o for o in [*obs,*mics] if o.type=='MESH' and
                       o.get('section') in ('minuet','portamento','fingers','solo')]
        judge=bpy.context.evaluated_depsgraph_get()
        self.tri={}
        self.rest={}
        self.original={}
        for o in [*self.hair,*self.blockers]:
            v=coords(o,judge)
            tri=geometry(o,judge)
            if o in self.hair:
                self.original[o.name]=v
                # Root motion is tested separately. With the root influence
                # zeroed, all potentially moving triangles are below 145 cm.
                tri=tri[(v[tri,2]<145.).any(axis=1)]
            self.tri[o.name]=tri
        self.anchor=np.argmin(self.original[self.main.name][:,2])
        self.obstacles=[]

    def pose(self,rig,t):
        import solo
        solo.perform(rig,t)
        self.obstacles=[]
        dg=bpy.context.evaluated_depsgraph_get()
        inv=self.main.evaluated_get(dg).matrix_world.inverted()
        for ob in self.blockers:
            obj=ob.evaluated_get(dg)
            xform=inv@obj.matrix_world
            box=transform(np.array(obj.bound_box,dtype='f4'),xform)
            b=mesh_bounds(box)
            if separated(b,([-16,1.,100.],[16,20,146.])):continue
            v=transform(coords(ob,dg),xform)
            tri=self.tri[ob.name]
            tri=tri[(v[tri,2]>99.).any(axis=1) & (v[tri,1]>.3).any(axis=1)]
            if not len(tri):continue
            self.obstacles.append((ob.name,b,bvh(v,tri)))

    def inspect(self,vertices,deep=False):
        contacts={}
        spans={}
        folded={}
        nearest=float('inf')
        feature=None
        isolated=[]
        body=[]
        for o in self.hair:
            n=o.name
            v=vertices[n]
            tri=self.tri[n]
            bounds=mesh_bounds(v)
            tree=bvh(v,tri)
            body.append((n,tree))
            if deep:
                self_hits=[(i,j) for i,j in tree.overlap(tree)
                           if i<j and not set(tri[i]).intersection(tri[j])]
                if self_hits:folded[n]=self_hits[:4]
            for target,box,other in self.obstacles:
                hits=[] if separated(bounds,box) else tree.overlap(other)
                if hits:
                    contacts[n+' '+target]=len(hits)
                    pts=v[tri[[i for i,j in hits]]].reshape(-1,3)
                    spans[n+' '+target]=[pts.min(axis=0).tolist(),pts.max(axis=0).tolist()]
                if '.Bow.' in target:
                    # Closest-point sampling supplements actual triangle overlap.
                    tip=v[(v[:,2]<109.) & (v[:,1]>5.)]
                    if len(tip):
                        for p in tip[::11]:
                            d=other.find_nearest(p)[3]
                            if d<nearest:nearest,feature=d,[n,target]
        if deep:
            main_tree=next(tree for n,tree in body if n==self.main.name)
            for n,tree in body:
                if n!=self.main.name and not tree.overlap(main_tree):isolated.append(n)
        loc=vertices[self.main.name][self.anchor]
        travel=loc-self.original[self.main.name][self.anchor]
        return dict(hits=contacts,spans=spans,folds=folded,loose=isolated,min_bow=nearest if feature else None,
                    nearest=feature,tip=loc.tolist(),travel=travel.tolist())
