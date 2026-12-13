"""Independent readback of a saved .blend. Call after loading with --disable-autoexec."""
from pathlib import Path
import os,sys,json,argparse
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from stagecraft import signature,ROOT,log,read
opts=argparse.ArgumentParser()
opts.add_argument('--frame',type=int,nargs='+',default=[1])
opts.add_argument('--width',type=int,default=0)
opts.add_argument('--name',default='')
opt=opts.parse_args(sys.argv[sys.argv.index('--')+1:])
p=Path(bpy.data.filepath)
sc=bpy.context.scene
tag=opt.name or p.stem
out=ROOT/'proof'/'Blender';out.mkdir(exist_ok=True,parents=True)
obs=[ob for ob in sc.objects if ob.type!='CAMERA']
record=dict(version=bpy.app.version_string,file=str(p),broken=[],frames=[],summary=signature(sc,obs))
for ob in obs:
    for slot in ob.material_slots:
        m=slot.material
        if m and m.get('paint'):
            if ob.type!='MESH' or not ob.data.color_attributes.get(m['paint']):record['broken'].append([ob.name,m.name,m['paint']])
if opt.width:
    sc.render.resolution_y=round(sc.render.resolution_y*opt.width/sc.render.resolution_x)
    sc.render.resolution_x=opt.width
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
for frame in opt.frame:
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    proof={}
    for role in 'YR':
        b=bpy.data.objects.get(role+'.Orchestra')
        if not b:continue
        control={}
        for part in ('Voice','Gaze','Legato','Coda'):
            ctrl=bpy.data.objects.get(role+'.'+part)
            if ctrl:control.update({k:round(float(v),6)for k,v in ctrl.items()if isinstance(v,(int,float))})
        face=bpy.data.objects[role+'.Face.Oval']
        v=read(face.evaluated_get(dg).data.vertices,'co','f',3)
        assert np.isfinite(v).all() and len(v)>1000
        lip=face.data.shape_keys.key_blocks
        assert abs(lip['A'].value+lip['U'].value-control['Open'])<.0001
        proof[role]=dict(controls=control,head=[round(f,5) for f in b.pose.bones['head'].head],mouth=round(float(lip['A'].value+lip['U'].value),4))
    invalid=signature(sc,obs)['invalid']
    assert not invalid,(frame,invalid)
    record['frames'].append(dict(frame=frame,poses=proof,camera=sc.camera.name))
    if opt.width:
        img=out/(tag+'-'+str(frame)+'.png')
        sc.render.filepath=str(img)
        bpy.ops.render.render(write_still=True)
        assert img.stat().st_size>4000
    log('Readback',tag,frame,'render',opt.width,'camera',sc.camera.name)
assert not record['broken'],record['broken'][:3]
assert record['summary']['bones']>=60 and record['summary']['drivers']>70
(ROOT/'evidence'/(tag+'-readback.json')).write_text(json.dumps(record,ensure_ascii=False,indent=1),'utf8')
log('Readback passed',record['summary'])
