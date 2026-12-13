"""Check basis poses only in a new, unsaved, empty armature. No action or mesh."""
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector,Matrix,Quaternion
import os
from datetime import datetime
home=Path(__file__).resolve().parent
def note(line):
    with (home/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.now().astimezone().isoformat()+' '+line+'\n')
    print(line,flush=True)
note(f'Blender {bpy.app.version_string} PID {os.getpid()} 独立未存盘空骨架抽样回读，日志 blender_probe.log。')
for tag in 'YR':
    data=np.load(home.parent/'rig'/(tag+'.rest.npz'))
    names=list(data['bone_names'])
    heads=data['rest'][:,:3,3].astype(float)
    matrices=data['rest'].astype(float)
    tails=data['tails']
    parents=data['parents']
    rig=bpy.data.armatures.new('Numerical sample '+tag)
    ob=bpy.data.objects.new('Reference armature '+tag,rig)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for i,n in enumerate(names):
        b=rig.edit_bones.new(str(n))
        b.head=Vector(heads[i]);b.tail=Vector(tails[i])
        b.align_roll(Vector(matrices[i,:3,2]))
        if i:b.parent=rig.edit_bones[str(names[parents[i]])]
    bpy.ops.object.mode_set(mode='OBJECT')
    bones=[ob.pose.bones[str(n)] for n in names]
    for b in bones:b.rotation_mode='QUATERNION'
    probes=0
    errs=[]
    for path in sorted((home/'clips').glob('*.npz')):
        sample=np.load(path)
        assert np.array_equal(sample['bone_names'],data['bone_names'])
        q=sample[tag];loc=sample[tag+'_loc']
        assert np.isfinite(q).all() and np.isfinite(loc).all()
        assert np.max(abs(np.linalg.norm(q,axis=2)-1))<.000002
        for frame in np.unique(np.linspace(0,len(q)-1,7).round().astype(int)):
            bones[0].location=Vector(loc[frame])
            targets=[]
            for i,b in enumerate(bones):
                quat=Quaternion(q[frame,i])
                b.rotation_quaternion=quat
                basis=np.eye(4)
                basis[:3,:3]=np.asarray(quat.to_matrix())
                if i==0:
                    basis[:3,3]=loc[frame]
                    tgt=matrices[i]@basis
                else:
                    parent=parents[i]
                    tgt=targets[parent]@np.linalg.inv(matrices[parent])@matrices[i]@basis
                targets.append(tgt)
            bpy.context.view_layer.update()
            for b,tgt in zip(bones,targets):
                errs.append(np.linalg.norm(np.asarray(b.head)-tgt[:3,3]))
            probes+=1
    assert not ob.animation_data and not len(bpy.data.actions)
    note(f'{tag} 空骨架回读 {probes} 帧，全部 {len(errs)} 关节样点最大误差 {max(errs):.6f}cm。未创建动作与网格。')
    assert max(errs)<.01,max(errs)
note('Blender 空骨架核验通过，进程正常退出，下一步最终资料核对。')
