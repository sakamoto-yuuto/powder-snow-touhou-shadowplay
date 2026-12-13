"""Single static pose, translated bench and collision cuts. No animation."""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home))
sys.dont_write_bytecode=True
from y_seat import apply_shape,apply_lower_body
bpy.ops.wm.open_mainfile(filepath=str(home.parent/'Rig.blend'),load_ui=False,use_scripts=False)
arm=bpy.data.objects['Y.Rig']
arm.parent.location=(0,0,0)
for o in bpy.data.objects['R.Rig'].children:o.hide_render=True
apply_shape(1)
apply_lower_body()
with np.load(home/'Y_seat.npz') as f:d=dict(f)
names=d['mesh_names'].tolist()
dg=bpy.context.evaluated_depsgraph_get()
M=d['rest'].astype('f8')
inv=np.linalg.inv(M)
T=np.zeros_like(M)
for i,parent in enumerate(d['parents']):
    T[i]=(np.eye(4) if parent<0 else T[parent])@M[i]@d['seat_basis'][i]@inv[i]
expected=np.zeros(d['verts'].shape,'f8')
for k in range(4):
    sel=d['weights'][:,k]>0
    p=d['verts'][sel]
    A=T[d['ids'][sel,k]]
    expected[sel]+=d['weights'][sel,k,None]*(np.einsum('ijk,ik->ij',A[:,:3,:3],p)+A[:,:3,3])
def tree(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
coords={};tris={};trees={}
error=0.
for i,n in enumerate(names):
    o=bpy.data.objects[n].evaluated_get(dg)
    a,b=d['vert_offsets'][i:i+2]
    e,h=d['tri_offsets'][i:i+2]
    p=np.empty((b-a,3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    error=max(error,float(np.linalg.norm(expected[a:b]-p,axis=1).max()))
    if n not in d['seat_meshes'] and 'Leg and' not in n:continue
    t=d['tris'][e:h].astype('i')-a
    coords[n]=p;tris[n]=t;trees[n]=tree(p,t)
def box(x,y,z,dx,dy,dz):
    p=np.array([(x+a*dx,y+b*dy,z+c*dz) for a in [-1,1] for b in [-1,1] for c in [-1,1]])
    tri=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,2,6],[0,6,4],[1,5,7],[1,7,3],[0,4,5],[0,5,1],[2,3,7],[2,7,6]])
    return tree(p,tri)
bench=box(0,45,46,31,18,3)
keys=box(0,-17,68.5,75,17,5.5)
for n,tr in trees.items():
    print('bench/keys',n,len(tr.overlap(bench)),len(tr.overlap(keys)))
print('LBS error',error,flush=True)
assert error<.0003
for n in d['seat_meshes']:
    p=coords[n];t=tris[n]
    m=(p[:,1]>=27)&(p[:,1]<=63)&(abs(p[:,0])<=31)
    print(n,'bench min',round(float(p[m,2].min()-49),3))
    for leg in ('Y / L / Leg and instep','Y / R / Leg and instep'):
        cross=trees[n].overlap(trees[leg])
        if not cross:continue
        q=p[t[np.array(cross)[:,0]]].mean(1)
        print(' CROSS',leg,len(cross),q.min(0).round(2),q.max(0).round(2))
    if 'Inner skirt' in n:
        for layer in ('Y • Gathered overskirt','Y • Lower flounce','Y • Gathered white petticoat'):
            cross=trees[n].overlap(trees[layer])
            if cross:
                q=p[t[np.array(cross)[:,0]]].mean(1)
                print(' lining vs',layer,len(cross),q.min(0).round(2),q.max(0).round(2))
    cross=trees[n].overlap(trees[n])
    if cross:
        ij=np.array(cross);ij=ij[ij[:,0]<ij[:,1]]
        a,b=t[ij[:,0]],t[ij[:,1]]
        nonadj=~np.any(a[:,:,None]==b[:,None,:],axis=(1,2))
        if nonadj.sum():
            q=p[a[nonadj]].mean(1)
            print(' self',nonadj.sum(),q.min(0).round(2),q.max(0).round(2))
print('leg vs leg',len(trees['Y / L / Leg and instep'].overlap(trees['Y / R / Leg and instep'])),flush=True)
if 'preview' in sys.argv:
    scene=bpy.context.scene
    scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
    scene.cycles.samples=2;scene.cycles.max_bounces=2
    scene.render.resolution_x=640;scene.render.resolution_y=570
    scene.render.resolution_percentage=100
    scene.render.use_persistent_data=True
    scene.render.image_settings.file_format='PNG'
    cam=scene.camera
    cam.data.ortho_scale=94.
    cam.data.clip_end=1500
    bpy.ops.mesh.primitive_cube_add(location=(0,45,46))
    bench=bpy.context.active_object
    bench.scale=(31,18,3)
    mat=bpy.data.materials.new('Bench test');mat.diffuse_color=(.18,.19,.25,1)
    bench.data.materials.append(mat)
    for tag,degrees in [('side',90),('oblique',48),('front',0),('back',155)]:
        if not tag in sys.argv and not 'all' in sys.argv:continue
        theta=np.deg2rad(degrees)
        target=Vector((0,31,62))
        cam.location=target+Vector((np.sin(theta)*460,-np.cos(theta)*460,18))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(home/f'{tag}.png')
        bpy.ops.render.render(write_still=True)
