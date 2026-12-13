"""Read only the evaluated TrialStage geometry in a private background process."""
import bpy, numpy as np
from pathlib import Path
import sys,os,time,hashlib,json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
start=time.perf_counter()
def log(*args):
    print("STENCIL",os.getpid(),round(time.perf_counter()-start,3),*args,flush=True)
def array(source,name,dtype='i4',width=1):
    out=np.empty(len(source)*width,dtype=dtype)
    source.foreach_get(name,out)
    return out.reshape(-1,width) if width>1 else out
def points(mesh):
    return array(mesh.attributes['position'].data,'vector','f4',3)
def graph():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()
def mode(mods,enabled):
    for ob,m in mods.items():m.show_viewport=enabled
    return graph()
def scene():
    bpy.context.preferences.system.use_gpu_subdivision=False
    sc=bpy.context.scene
    names=json.loads((HERE.parent/'evidence/component-graph.json').read_bytes())
    shells=0
    for ob in sc.objects:
        for m in ob.modifiers:
            if m.name.startswith('Plume') and m.type=='SOLIDIFY':
                m.show_viewport=False
                m.show_render=False
                shells+=1
    mods={}
    for name,n,_,_,settings in names:
        ob=sc.objects[name]
        sub,=[m for m in ob.modifiers if m.type=='SUBSURF' and m.show_viewport]
        assert [sub.levels,sub.use_limit_surface,sub.subdivision_type,sub.quality]==settings[0]
        mods[ob]=sub
    log(len(mods),'targets',shells,'shells disabled',sc.frame_start,sc.frame_end,'current',sc.frame_current)
    return sc,mods
def settings(m):
    return {k:getattr(m,k) for k in ('levels','render_levels','use_limit_surface','quality','subdivision_type',
                                      'boundary_smooth','use_creases','uv_smooth','use_custom_normals')}
def signature(me,sub):
    a=hashlib.sha256(json.dumps([len(me.vertices),settings(sub)],sort_keys=True).encode())
    for item in (array(me.edges,'vertices','i4',2),array(me.polygons,'loop_total'),array(me.loops,'vertex_index')):
        a.update(item.tobytes())
    for field in ('crease_vert','crease_edge'):
        if field in me.attributes:a.update(array(me.attributes[field].data,'value','f4').tobytes())
    return a.hexdigest()
