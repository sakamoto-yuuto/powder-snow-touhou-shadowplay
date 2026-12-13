"""Blender 5.2.2 background entry. All output paths are confined to edition."""
from pathlib import Path
import os,sys,bpy,json,time,shutil,datetime
from mathutils import Vector,Matrix
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracks import *
def record(msg):
    line=datetime.datetime.now().astimezone().isoformat(timespec='seconds')+' '+msg
    print(line,flush=True)
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(line+'\n')
def dump(p,v):
    stage=p.with_suffix('.tmp')
    stage.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    os.replace(stage,p)
def filename(name):
    p=(HERE/name).resolve()
    if HERE not in p.parents:raise ValueError('only edition/ destinations')
    return p
def scene(label):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.name=label
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.01
    sc.frame_start=0;sc.frame_end=END-1
    sc.render.fps=FPS;sc.render.fps_base=1.
    sc.render.engine='CYCLES';sc.cycles.device='CPU'
    sc.render.filepath='//preview/'
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    bpy.context.preferences.filepaths.save_version=0
    return sc
def setup_view(sc,start,p,span,arm=None):
    sc.frame_set(int(start))
    bpy.context.view_layer.update()
    if arm:
        arm.select_set(True);bpy.context.view_layer.objects.active=arm
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            v=area.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID';v.shading.color_type='MATERIAL'
            v.clip_end=100000.;v.clip_start=.25
            view=v.region_3d;view.view_distance=span;view.view_location=p
            view.view_rotation=Vector((0,1,0)).to_track_quat('-Z','Y')
            view.view_perspective='ORTHO'
def append_assets(tag,meta,group):
    desired=[meta['rig'],*meta['meshes']]
    with bpy.data.libraries.load(str(meta['file']),link=False) as (a,b):
        missing=set(desired)-set(a.objects)
        if missing:raise KeyError((tag,sorted(missing)[:3]))
        b.objects=desired
    objects=b.objects
    arm=bpy.data.objects[meta['rig']]
    root=arm.parent
    for ob in [root,*objects]:
        group.objects.link(ob)
        ob.animation_data_clear()
        ob.hide_viewport=False;ob.hide_render=False
    assert root.type=='EMPTY' and root.parent is None
    root.matrix_world=Matrix.Identity(4)
    arm.name=tag+'.Rig';arm.data.name=tag+'.Skeleton'
    arm.matrix_parent_inverse=Matrix.Identity(4)
    arm.matrix_basis=Matrix.Identity(4)
    arm.show_in_front=True
    arm.data.pose_position='POSE'
    assert set(arm.data.bones.keys())==set(meta['bone_names']),(tag,'bone list')
    for n,r,j in zip(meta['bone_names'],meta['rest'],meta['parents']):
        parent=arm.data.bones[n].parent
        assert (parent.name if parent else None)==(meta['bone_names'][j] if j>=0 else None),(tag,n,'parent')
        assert np.allclose(arm.data.bones[n].matrix_local,r,atol=.00001),n
    mesh=list(arm.children)
    counts=dict(zip(meta['meshes'],meta['vertex_counts']))
    assert {ob.name for ob in mesh}==set(counts),(tag,'mesh list')
    if tag=='S':
        sys.path.insert(0,str(ROOT/'rig'/'seat'))
        import y_seat
        assert len(y_seat.apply_shape(1.,arm))==7
    for ob in mesh:
        assert ob.type=='MESH'
        assert len(ob.data.vertices)==counts[ob.name],(tag,ob.name,len(ob.data.vertices),counts[ob.name])
        assert any(m.type=='ARMATURE' and m.object==arm and not m.use_deform_preserve_volume for m in ob.modifiers),ob.name
    root.name=tag+'.World'
    return arm,root,mesh
def empty(name,group,parent=None):
    ob=bpy.data.objects.new(name,None)
    group.objects.link(ob);ob.parent=parent;ob.empty_display_size=4.
    return ob
def microphone(tag,group,parent):
    with np.load(ROOT/'props'/'mic.npz') as a:
        p,t,v=a['verts'],a['tris'],a['value']
    mesh=bpy.data.meshes.new(tag+'.MicMesh')
    mesh.from_pydata(p.tolist(),[],t.tolist())
    values,fac=np.unique(v[t[:,0]],return_inverse=True)
    for x in values:
        m=bpy.data.materials.new('Nickel %.3f'%x)
        c=(.012+.23*x*x,.016+.27*x*x,.021+.33*x*x,1.)
        m.diffuse_color=c;m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=c
        bs.inputs['Metallic'].default_value=.33;bs.inputs['Roughness'].default_value=.38
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',fac.astype('i4'));mesh.update()
    o=bpy.data.objects.new(tag+'.Mic',mesh)
    group.objects.link(o);o.parent=parent
    return o
class Curves:
    def __init__(self,obj,label):
        self.obj=obj
        self.act=a=bpy.data.actions.new(label)
        self.slot=s=a.slots.new('KEY' if isinstance(obj,bpy.types.Key) else 'OBJECT',label)
        self.bag=a.layers.new('Keys').strips.new(type='KEYFRAME').channelbags.new(s)
        self.assign(obj)
        self.total=0;self.raw=0;self.metrics={}
    def assign(self,ob):
        ad=ob.animation_data_create();ad.action=self.act;ad.action_slot=self.slot
    def channel(self,path,i,frames,values,modes,group):
        fc=self.bag.fcurves.new(data_path=path,index=i,group_name=group)
        co=np.column_stack((frames,values)).astype('f4',order='C')
        kp=fc.keyframe_points;kp.add(len(co));kp.foreach_set('co',co.ravel())
        kp.foreach_set('interpolation',np.array(modes,dtype='i4'))
        fc.extrapolation='CONSTANT';fc.update()
        self.total+=len(co)
    def show(self,frames):
        k,v=visibility(frames)
        for path in ('hide_viewport','hide_render'):
            self.channel(path,0,k,v,np.zeros(len(k),'i4'),'On screen')
    def track(self,part,path,group,f,x,c,kind):
        rot=path=='rotation_quaternion'
        if rot:x=continuity(x)
        default=np.asarray(getattr(part,path),dtype='f8')
        if hasattr(part,'bone'):rna=part.path_from_id(path)
        else:rna=path
        self.raw+=len(f)*x.shape[1]
        if np.array_equal(default,x[0]) and np.all(x==x[:1]):return
        idx,err=reduce_keys(f,x,c,TOL[kind],rot)
        assert err<=TOL[kind]+1.e-9
        setattr(part,path,x[0].tolist())
        stops=np.r_[c[1:],True]
        modes=(~stops[idx]).astype('i4')
        for j in range(x.shape[1]):self.channel(rna,j,f[idx],x[idx,j],modes,group)
        self.metrics[rna]={'in':len(f),'out':len(idx),'error':float(err),'kind':kind}
    def describe(self):return {'keys':self.total,'dense':self.raw,'tracks':self.metrics}
def animate_transform(obj,tag,f,matrices,group,kind):
    pos,q,scale,p,dual=factor(matrices)
    obj.rotation_mode='QUATERNION'
    anim=Curves(obj,tag+' • '+kind)
    cuts=cutmask(f)
    anim.track(obj,'location','Placement',f,pos,cuts,'position')
    anim.track(obj,'rotation_quaternion','Placement',f,q,cuts,kind)
    anim.track(obj,'scale','Placement',f,scale,cuts,'scale')
    result=[anim]
    if dual:
        # Keep genuine shear as two editable rotation channels around a scale.
        obj.name=tag+('.WorldAffine' if kind=='world' else '.MicAffine')
        node=empty(tag+('.World' if kind=='world' else '.MicSpace'),group,obj)
        node.rotation_mode='QUATERNION'
        child=Curves(node,tag+' • '+kind+' basis')
        child.track(node,'rotation_quaternion','Placement',f,p,cuts,kind)
        result.append(child);obj=node
    return obj,result
def save_candidate(path):
    if shutil.disk_usage(HERE).free<650*1024**2:raise OSError('Low disk space on edition volume')
    result=bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    assert 'FINISHED' in result
def build(tag,dest,take,digest):
    start=time.monotonic()
    src=actor(tag)
    d=loadtake(take,tag);f=d['f']
    if not len(f):
        record(f'{tag} 无出镜帧，不导出空角色。')
        return {'name':tag,'frames':0,'file':None}
    sc=scene(tag+' · '+LABELS[tag])
    sc['poses_sha256']=digest
    assets=asset_hashes(src)
    sc['models_sha256']=json.dumps(assets,sort_keys=True)
    group=bpy.data.collections.new(tag+' • Performer');sc.collection.children.link(group)
    arm,world,mesh=append_assets(tag,src,group)
    record(f'{tag} 已只读追加 {src["file"]}，{len(mesh)} 个可编辑网格、{len(f)} 帧。下一步写入动作。')
    node,acts=animate_transform(world,tag,f,d['world'],group,'world')
    arm.parent=node;arm.matrix_parent_inverse=Matrix.Identity(4)
    sk=Curves(arm,tag+' • Pose')
    acts.append(sk)
    cuts=cutmask(f)
    for j,n in enumerate(src['bone_names']):
        b=arm.pose.bones[n]
        b.rotation_mode='QUATERNION';b.matrix_basis=Matrix.Identity(4)
        sk.track(b,'rotation_quaternion',str(n),f,d['q'][:,j],cuts,'bone')
        if j==0:sk.track(b,'location',str(n),f,d['l'],cuts,'position')
    sk.show(f)
    shown=Curves(mesh[0],tag+' • Visibility')
    shown.show(f)
    for ob in mesh[1:]:shown.assign(ob)
    acts.append(shown)
    mask=d['show']
    if mask.any():
        mf=f[mask]
        pivot=empty(tag+'.MicAnchor',group,node)
        child,ac=animate_transform(pivot,tag,mf,d['mic'][mask],group,'mic')
        ob=microphone(tag,group,child)
        vm=Curves(ob,tag+' • Mic visibility');vm.show(mf)
        acts.extend([*ac,vm])
    if tag=='S':
        keys=[o.data.shape_keys for o in mesh if o.data.shape_keys and 'Piano • Seat' in o.data.shape_keys.key_blocks]
        assert len(keys)==7
        arr=d['seat'][:,None]
        shape=Curves(keys[0],'S • Seat')
        for key in keys[1:]:shape.assign(key)
        idx,loss=reduce_keys(f,arr,cuts,TOL['seat'])
        keypath=keys[0].key_blocks['Piano • Seat'].path_from_id('value')
        shape.raw+=len(f)
        shape.channel(keypath,0,f[idx],arr[idx,0],(~np.r_[cuts[1:],True][idx]).astype('i4'),'Piano')
        shape.metrics[keypath]={'in':len(f),'out':len(idx),'error':loss,'kind':'seat'}
        acts.append(shape)
    # An identity world requires no F-Curves. Leave it directly editable.
    for a in acts:
        if not a.total:a.obj.animation_data_clear()
    details={a.act.name:a.describe() for a in acts if a.total}
    samples=spans(f);mic_spans=spans(f[mask])
    for i,(a,b) in enumerate(samples):sc.timeline_markers.new(f'{tag}   {a} – {b}',frame=a)
    main=d['world'][0]
    mid=main[:3,:3]@(d['l'][0]+[0.,0.,78.])+main[:3,3]
    span=265*max(.5,float(np.linalg.norm(main[:3,0])))
    sc['shot_count']=len(samples);sc['performer']=tag
    setup_view(sc,int(f[0]),mid,span,arm)
    stage=dest/(tag+'.new.blend')
    save_candidate(stage)
    report={'name':tag,'label':LABELS[tag],'frames':len(f),'file':tag+'.blend','group':group.name,'source':str(src['file']),
          'assets':assets,'bones':len(arm.data.bones),'vertices':int(sum(src['vertex_counts'])),
          'mesh_count':len(mesh),'visible':samples,'mic':mic_spans,'keys':sum(a.total for a in acts),
          'dense':sum(a.raw for a in acts),'source_hash':digest,'tracks':details,
          'bytes':stage.stat().st_size,'seconds':round(time.monotonic()-start,2),'mid':mid.tolist(),'span':span}
    record(f'{tag} 暂存 {stage}，{report["keys"]} 控制点，{report["bytes"]} 字节。下一步独立重开验证。')
    import verify
    report['check']=verify.single(stage,tag,d,src,report)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    final=dest/report['file']
    os.replace(stage,final)
    report['sha256']=sha(final)
    dump(dest/(tag+'.json'),report)
    record(f'{tag} 回读通过，发布 {final}，指标 {report["check"]}。')
    return report
def main():
    args=sys.argv[sys.argv.index('--')+1:]
    mode=args[0] if args else 'sample'
    if mode not in ('sample','film','empty','check'):raise ValueError('sample, empty or film')
    file=filename({'sample':'sample/poses.npz','empty':'sample/empty.npz','check':'check/poses.npz','film':'poses.npz'}[mode])
    output=next((v[4:] for v in args if v.startswith('out=')),mode)
    assert output and all(c.isalnum() or c in '_-' for c in output)
    dest=filename(output)
    tags=args[1] if len(args)>1 else TAGS
    assert len(set(tags))==len(tags)>0 and all(t in TAGS for t in tags)
    dest.mkdir(exist_ok=True)
    if 'exact' in args:TOL.update({k:0. for k in TOL})
    digest=sha(file)
    for k in tags:loadtake(file,k)
    record(f'预检 {file} {digest} 通过，演员 {tags}，误差预算 {TOL}。')
    reports=[]
    # Protect artist edits. A user-edited source remains selectable by OverviewOnly.
    if 'overview' not in args:
        for k in tags:
            p=dest/(k+'.blend');doc=dest/(k+'.json')
            if p.exists() and (not doc.exists() or json.loads(doc.read_text(encoding='utf8'))['sha256']!=sha(p)):
                raise RuntimeError('Edited character exists: '+str(p)+' . Select a new -Folder name.')
    for k in tags:
        if 'overview' in args and len(loadtake(file,k)['f']):
            result=json.loads((dest/(k+'.json')).read_text(encoding='utf-8'))
            assert result['source_hash']==digest and (dest/result['file']).exists()
            if result.get('assets')!=asset_hashes(actor(k)):
                raise RuntimeError(f'Outdated model for {k}. Rebuild it with -Actors {k} before -OverviewOnly.')
        else:result=build(k,dest,file,digest)
        reports.append(result)
    if tags==TAGS:
        if sha(file)!=digest:raise RuntimeError('input changed during import')
        import master
        master.combine(dest,reports,digest)
if __name__=='__main__':main()
