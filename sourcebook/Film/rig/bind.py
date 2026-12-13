"""Write the exact exported four influences to Blender's per-mesh vertex groups."""
from pathlib import Path
import time,sys
import bpy,numpy as np
home=Path(__file__).resolve().parent
start=time.perf_counter()
bpy.ops.wm.open_mainfile(filepath=str(home/'Base.blend'),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
for r in 'YR':
    arm=bpy.data.objects[r+'.Rig']
    arm.data.bones['root'].use_deform=False
    arm['rig']='58 FK joints • vertex groups • linear skin • no constraints'
    arm['axes']='+X left limbs • local +X curls every finger'
    with np.load(home/f'{r}.npz') as loaded:
        d=dict(loaded)
    for k,name in enumerate(d['mesh_names']):
        a,b=d['vert_offsets'][k:k+2]
        ob=bpy.data.objects[name]
        assert ob.parent==arm and not ob.modifiers and not ob.vertex_groups
        ids=d['ids'][a:b].reshape(-1)
        weights=d['weights'][a:b].reshape(-1)
        active=np.flatnonzero(weights>0)
        order=active[np.lexsort((weights[active],ids[active]))]
        vals=weights[order]
        bones=ids[order]
        verts=order//4
        splits=np.flatnonzero((np.diff(vals)!=0)|(np.diff(bones)!=0))+1
        bounds=np.concatenate(([0],splits,[len(order)])).tolist()
        groups={j:ob.vertex_groups.new(name=str(d['bone_names'][j])) for j in np.unique(bones)}
        keys=bones.tolist();vi=verts.tolist();w=vals.tolist()
        for i,j in zip(bounds[:-1],bounds[1:]):
            groups[keys[i]].add(vi[i:j],w[i],'REPLACE')
        m=ob.modifiers.new('V18  ·  Skin','ARMATURE')
        m.object=arm
        m.use_vertex_groups=True
        m.use_bone_envelopes=False
        m.use_deform_preserve_volume=False
        if k%40==0:print(r,k,round(time.perf_counter()-start,2),'s',flush=True)
    print('wrote',r,round(time.perf_counter()-start,2),'s',flush=True)
scene=bpy.context.scene
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type!='VIEW_3D':continue
        space=ar.spaces.active
        space.overlay.show_overlays=True
        space.overlay.show_floor=False
        space.overlay.show_cursor=False
        space.overlay.show_relationship_lines=False
        space.overlay.show_extras=False
        space.overlay.show_axis_x=space.overlay.show_axis_y=False
        space.clip_end=2000;space.clip_start=.1
        reg=space.region_3d;reg.view_perspective='ORTHO'
        reg.view_rotation=scene.camera.rotation_euler.to_quaternion()
        reg.view_distance=263;reg.view_location=(0,0,84)
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.cavity_type='WORLD'
        space.shading.show_specular_highlight=False
for t in bpy.data.texts:
    if 'README' in t.name:
        t.clear()
        t.write("""POWDER SNOW   /   V18 双人动作骨架
01 Yuki 森川由绮   •   Y.Rig
02 Rina 绪方理奈   •   R.Rig

选 Y.Rig 或 R.Rig，Ctrl+Tab 进入姿态模式。Alt+R 清旋转，Alt+G 清位移。
计量单位为厘米。两侧空物体只分开显示人物，所有网格均为各自骨架的直接子级。
每人 58 根骨骼。选中根骨 root 平移人物，pelvis 从髋部带动重心。
头发 hair.01 至 hair.04 由上到下，耳坠 ear.L / ear.R，裙摆 skirt.01 和 skirt.02。
手指以各自局部 X 轴正转逐节弯曲。所有关节均为 FK，使用线性顶点组权重。
每个部件使用 V18 展示分辨率下的可编辑网格。原版的细分、加厚、曲线在该副本中转为网格。
使用材质预览或 F12 查看原工作室着色。""")
bpy.context.view_layer.objects.active=bpy.data.objects['Y.Rig']
bpy.data.objects['Y.Rig'].select_set(True)
bpy.context.view_layer.update()
tmp=home/'Skin.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True)
tmp.replace(home/'Rig.blend')
print('saved rig',round(time.perf_counter()-start,2),flush=True)
