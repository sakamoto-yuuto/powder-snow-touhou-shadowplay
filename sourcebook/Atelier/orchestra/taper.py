"""Inspect the effect of sleeve skinning topology at rest and during wrist flexion."""
import sys,bpy,bmesh
from types import SimpleNamespace
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent)]
import salon,solo,orchestra
from atlas import blend
salon.log=lambda *a:None
obs,_,_=salon.build('Y',SimpleNamespace(parts='portamento,fingers'))
rig=orchestra.attach('Y',obs)
solo.equip('Y',obs,rig)
arm=bpy.data.objects['Y.Port.Yoke']
band=bpy.data.objects['Y.Cuff.Rose.L']
def bvh(ob):
    ob=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bm.transform(ob.matrix_world)
    bm.normal_update()
    return bm,BVHTree.FromBMesh(bm)

def code(label):
    m,t=bvh(band)
    n,v=bvh(arm)
    selfhit=sum(1 for i,j in t.overlap(t) if i<j and not set(m.faces[i].verts).intersection(m.faces[j].verts))
    hit=len(t.overlap(v))
    low=[]
    for f in m.faces:
        p=f.calc_center_median()
        q,no,_,dist=v.find_nearest(p)
        if f.normal.dot(no)<.25:continue
        low.append(no.dot(p-q))
    m.free()
    n.free()
    print(label,selfhit,hit,round(min(low),4),sum(i<-.015 for i in low),flush=True)

def field(ob,func):
    hand=ob.vertex_groups['hand.L']
    armgroup=ob.vertex_groups['forearm.L']
    for v in ob.data.vertices:
        if v.co.x<0 or v.co.z>95.:continue
        w=func(v.co.z)
        hand.add([v.index],w,'REPLACE')
        armgroup.add([v.index],1.-w,'REPLACE')
    bpy.context.view_layer.update()

below=bpy.data.objects['Y.Cuff.Below.L']
above=bpy.data.objects['Y.Cuff.Above.L']
hand=bpy.data.objects['Y.Hand.L']
def contacts(t):
    solo.perform(rig,t)
    data=[bvh(ob) for ob in (band,below,above,hand,arm)]
    values=[len(data[a][1].overlap(data[b][1])) for a,b in
        [(0,3),(1,3),(0,4),(1,4),(2,4),(0,1),(0,2)]]
    for m,_ in data:m.free()
    return values
for t in (.08,.2,.32,.44,.56,.68,.8,.92,1.):
    for ob in (band,below,above):
        field(ob,lambda z:t)
    field(arm,lambda z:t*blend((97.-z)/7.3)+(1.-t)*blend((86.89-z)/2.20))
    print(t,*[contacts(ti) for ti in (.4,.5,.6)],flush=True)
