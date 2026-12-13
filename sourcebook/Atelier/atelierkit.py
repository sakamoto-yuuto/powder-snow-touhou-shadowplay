"""Small Blender stage. All points are given directly in the actor's rest space."""
import bpy
from math import sin,cos,tau,pi
from mathutils import Vector
def linear(rgb):
    if not isinstance(rgb,str):return tuple(rgb)[:3]+(1.,)
    s=rgb.strip().lstrip('#')
    if len(s)==3:s=''.join(x+x for x in s)
    if len(s)!=6:raise ValueError(rgb)
    vals=[int(s[i:i+2],16)/255. for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in vals)+(1.,)
def mat(name,hex,kind='cloth',*,shadow=None,shine=None,line=None):
    current=bpy.data.materials.get(name)
    if current:return current
    m=bpy.data.materials.new(name)
    m.diffuse_color=linear(hex)
    m['tone']=kind
    for key,value in [('base',hex),('shadow',shadow),('shine',shine),('line',line)]:
        if value is not None:m[key]=value
    m.roughness={'metal':.19,'jewel':.14,'iris':.33,'hair':.47,'satin':.38,'shoe':.33}.get(kind,.675)
    m.metallic=.67 if kind=='metal' else .0
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color[:]
    bs.inputs['Roughness'].default_value=m.roughness
    bs.inputs['Metallic'].default_value=m.metallic
    bs.inputs['Specular IOR Level'].default_value=.22
    return m
def skin():
    return mat('Apricot','#FFEAE0','skin',shadow='#EDBDAF',shine='#FFF5EC',line='#794B4D')
def _obj(name,data,m):
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    if m:data.materials.append(m)
    return ob
def mesh(name,verts,faces,material,sub=0,smooth=True):
    me=bpy.data.meshes.new(name)
    me.from_pydata(list(verts),[],list(faces))
    me.update()
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    ob=_obj(name,me,material)
    if sub:
        s=ob.modifiers.new('Porcelain','SUBSURF')
        s.levels=s.render_levels=int(sub)
        s.show_only_control_edges=True
    return ob
def oval(name,center,scale,material,seg=32,rings=20):
    x,y,z=center;a,b,d=scale
    pts=[(x,y,z-d)]
    loops=[]
    for j in range(1,rings):
        t=j*pi/rings
        loops.append(list(range(len(pts),len(pts)+seg)))
        pts.extend((x+a*cos(k*tau/seg)*sin(t),y+b*sin(k*tau/seg)*sin(t),z-d*cos(t))for k in range(seg))
    tip=len(pts)
    pts.append((x,y,z+d))
    faces=[]
    for k in range(seg):
        i=(k+1)%seg
        faces.extend([(0,loops[0][i],loops[0][k]),(tip,loops[-1][k],loops[-1][i])])
        for lower,upper in zip(loops,loops[1:]):
            faces.append((lower[k],lower[i],upper[i],upper[k]))
    return mesh(name,pts,faces,material)
def strand(name,points,radius,material,radii=None):
    points=list(points)
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=radius
    curve.bevel_resolution=2
    curve.resolution_u=6
    curve.use_fill_caps=True
    path=curve.splines.new('BEZIER')
    path.bezier_points.add(len(points)-1)
    for j,q in enumerate(path.bezier_points):
        q.co=points[j]
        q.handle_left_type='AUTO'
        q.handle_right_type='AUTO'
        q.radius=1. if radii is None else radii[j]
    return _obj(name,curve,material)
