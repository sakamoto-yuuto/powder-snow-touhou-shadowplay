"""Run in background Blender, -- version [demo]. Real geometry only."""
import bpy,sys,json,os,numpy as np,bmesh
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector,Matrix
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from fingers import build,build_side,suffix
from fingers.pattern import frame,D
args=sys.argv[sys.argv.index('--')+1:]
ver=args[0]

def log(s):
    print(s,flush=True)

def scan(o,dg):
    ev=o.evaluated_get(dg)
    me=ev.data
    me.calc_loop_triangles()
    verts=np.empty(3*len(me.vertices),np.float32)
    me.vertices.foreach_get('co',verts)
    normals=np.empty_like(verts)
    me.vertices.foreach_get('normal',normals)
    tri=np.empty(3*len(me.loop_triangles),np.int32)
    me.loop_triangles.foreach_get('vertices',tri)
    T=np.array(ev.matrix_world)
    return verts.reshape(-1,3)@T[:3,:3].T+T[:3,3],normals.reshape(-1,3)@T[:3,:3].T,tri.reshape(-1,3)

def check(rig,tag,props=(),save=True):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    ex=suffix(rig['hand_side'])
    ob=next(o for o in rig.children if o.get('part')=='hand')
    v,n,t=scan(ob,dg)
    bm=bmesh.new()
    bm.from_mesh(ob.evaluated_get(dg).data)
    result=dict(verts=len(v),tris=len(t),faces=len(ob.data.polygons),bones=len(rig.pose.bones),
         volume=round(bm.calc_volume(signed=True),4),nonmanifold=sum(not e.is_manifold for e in bm.edges),
         bounds=np.stack((v.min(0),v.max(0))).round(3).tolist(),
         keys=len(ob.data.shape_keys.key_blocks)-1)
    bm.free()
    attr=ob.evaluated_get(dg).data.attributes['digit']
    d=np.empty(len(v),np.int32)
    attr.data.foreach_get('value',d)
    result['digits']={}
    for j,name in enumerate(D+('thumb',)):
        p=v[d==j+1]
        result['digits'][name]=np.array(p[p[:,2].argmin()]).round(3).tolist()
    tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    pairs=[(a,b) for a,b in tree.overlap(tree) if a<b and not (set(t[a])&set(t[b]))]
    result['selfpairs']=len(pairs)
    if pairs:
        pts=v[t[[a for a,b in pairs]]].mean(1)
        result['intersections']=[pts.min(0).round(3).tolist(),pts.max(0).round(3).tolist()]
        result['examples']=pts[::max(1,len(pts)//6)].round(3).tolist()
    log((tag,result['bounds'],result['selfpairs'],result.get('intersections')))
    if save:
        data=[]
        for part in (*rig.children,*props):
            if part.type!='MESH':continue
            x,y,f=scan(part,dg)
            ev=part.evaluated_get(dg).data
            ix=np.empty(len(f),np.int32)
            ev.loop_triangles.foreach_get('material_index',ix)
            material=np.array([m.diffuse_color[:3] for m in ev.materials])[ix]
            data.append((x,y,f,material,part.name))
        pts=[];normal=[];faces=[];colors=[];index=0
        for x,y,f,m,name in data:
            pts.append(x);normal.append(y);faces.append(f+index);index+=len(x)
            colors.append(m)
        np.savez(base/(tag+'.npz'),v=np.vstack(pts).astype('f4'),n=np.vstack(normal).astype('f4'),
                 tri=np.vstack(faces).astype('i4'),rgb=np.vstack(colors).astype('f4'))
    return result


if __name__=='__main__':
    log(('PID',os.getpid(),bpy.app.version_string))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    record={}
    for role in 'YR':
        for rig in build(role):
            tag=ver+role+suffix(rig['hand_side'])[1:]
            record[tag]=check(rig,tag,save=rig['hand_side']==1)
    (base/(ver+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
    assert len(record)==4
    for stats in record.values():
        assert stats['volume']>0 and stats['nonmanifold']==0 and stats['selfpairs']==0
        assert stats['bones']==20 and stats['keys']==10
        assert 68.5<stats['bounds'][0][2]<69.9 and max(abs(v[0]) for v in stats['bounds'])<31.8
    log('PASS')
