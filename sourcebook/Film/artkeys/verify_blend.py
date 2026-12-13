from pathlib import Path
import os,bpy,numpy as np
here=Path(__file__).resolve().parent
z=np.load(here/'piano.npz')
press=np.load(here/'notes.npz')['press']
scene=bpy.context.scene
objects=list(scene.objects)
print('Reopen',bpy.data.filepath,'PID',os.getpid(),flush=True)
meshes=[o for o in objects if o.type=='MESH']
keys=[o for o in meshes if o.get('part',0)>=21]
assert len(meshes)==115 and len(keys)==88 and scene.render.fps==60 and scene.frame_end==27071
samples=np.arange(27072)
errors=[]
for o in keys:
    m=o['part']-21
    curves=o.animation_data
    if curves is None:
        assert press[:,m].max()==0
        continue
    act=curves.action
    fc=act.fcurve_ensure_for_datablock(o,'rotation_euler',index=0)
    times=np.fromiter((fc.evaluate(int(i)) for i in samples),float,len(samples))
    errors.append(np.max(np.abs(times-press[:,m]*z['angle'])))
print('All sounding keys x 27,072, maximum absolute angular error',max(errors))
assert max(errors)<1e-6
for frame in [0,164,166,170,174,388,566,1245,2530,7601,20667,26088,26440,26630,27071]:
    scene.frame_set(frame)
    for o in keys:
        m=o['part']-21
        assert abs(o.rotation_euler.x-press[frame,m]*z['angle'])<1e-6
    if frame in [174,27071]:
        print(frame,'active',[(o['part'],int(o.rotation_euler.x*1000)) for o in keys if abs(o.rotation_euler.x)>.002])
        for o in meshes:
            if o['part'] in [2,3,4]:
                a=o.rotation_euler[0 if o['part']==4 else 1]
                assert abs(a-(0 if frame==174 else o['closed_angle_rad']))<1.e-6
                print(o.name,a)
scene.cycles.samples=2
scene.cycles.use_adaptive_sampling=False
scene.render.resolution_percentage=50
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.cycles.device='CPU'
for camera,frame in [('A',174),('B',179),('C',418),('A',27071)]:
    scene.frame_set(frame)
    scene.camera=next(o for o in objects if o.type=='CAMERA' and o.name.startswith(camera))
    scene.render.filepath=str(here/'proofs'/('Blender_%s_%d.png'%(camera,frame)))
    bpy.ops.render.render(write_still=True)
print('Reopen, curve verification, CPU previews OK')
