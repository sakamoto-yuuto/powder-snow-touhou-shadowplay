import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));os.chdir(ROOT)
import datetime as dt
def log(*v):
    s=dt.datetime.now().astimezone().isoformat(timespec='seconds')+' PID '+str(os.getpid())+' '+' '.join(map(str,v))
    with (ROOT/'HANDOFF.md').open('a',encoding='utf8')as f:print(s,file=f)
    print(s,flush=True)
import bpy,importlib,json,math,time,tempfile,hashlib
from mathutils import Matrix,Vector
import numpy as np
from atelierkit import linear
import argparse
CACHE=Path(tempfile.gettempdir())/'PowderStudio/atelier/mesh'
CACHE.mkdir(exist_ok=True,parents=True)
def parse():
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--role',default='YR')
    p.add_argument('--parts',default='portrait,gaze,hair,portamento,minuet,fingers')
    p.add_argument('--library',action='store_true')
    p.add_argument('--total',action='store_true')
    p.add_argument('--no-export',action='store_true')
    p.add_argument('--motion',action='store_true')
    p.add_argument('--vocal',action='store_true')
    p.add_argument('--bind',action='store_true')
    p.add_argument('--gesture',type=float)
    p.add_argument('--sway',action='store_true')
    p.add_argument('--mini',action='store_true')
    p.add_argument('--lids',type=float,default=0.)
    p.add_argument('--voice',type=float,default=0.)
    p.add_argument('--round',type=float,default=0.)
    p.add_argument('--warm',type=float,default=0.)
    return p.parse_args(sys.argv[sys.argv.index('--')+1:])
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.01
    sc.unit_settings.length_unit='CENTIMETERS'
    sc.render.engine='BLENDER_EEVEE'
    sc.view_settings.view_transform='Standard'
    sc.render.fps=60
    bpy.context.preferences.filepaths.save_version=0
    return sc
def build(role,o):
    group=bpy.data.collections.new('Yuki'if role=='Y'else 'Rina')
    bpy.context.scene.collection.children.link(group)
    assembly=[];input_files={}
    for item in o.parts.split(','):
        part=item if item!='hair' else ('tsumugi' if role=='Y'else 'kanade')
        mod=importlib.import_module(part)
        chunk=bpy.data.collections.new(role+' · '+part)
        group.children.link(chunk)
        current=set(bpy.data.objects)
        log('Construct',role,part)
        if part=='portrait':mod.build(role,'gaze'in o.parts)
        else:mod.build(role)
        for ob in sorted(set(bpy.data.objects)-current,key=lambda x:x.name):
            for c in list(ob.users_collection):c.objects.unlink(ob)
            chunk.objects.link(ob)
            ob['section']=item
            assembly.append(ob)
        file=Path(mod.__file__)
        input_files[str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    # Set the shoulder and earring clearance before bind matrices and groups are created.
    if 'minuet' in o.parts and role=='Y':
        import brooch
        brooch.attach(role,assembly)
    if 'hair' in o.parts and role=='R':
        from kanade import curl
        curl.apply(role,assembly,version='L')
    if 'portamento' in o.parts or 'minuet' in o.parts:
        from portamento import yoke
        yoke.attach(role,assembly,height=3.12)
    if any(getattr(o,n,False) for n in ('vocal','library','bind','sway','motion')) or getattr(o,'gesture',None) is not None:
        import orchestra
        rig=orchestra.attach(role,assembly)
        rig['section']='orchestra'
        assembly.append(rig)
        if 'gaze' in o.parts:
            from gaze import phrase
            phrase.attach(role,assembly,rig)
        if any('pin'in ob for ob in assembly):
            import pendants
            assembly.extend(pendants.attach(role,assembly,group,rig))
        if getattr(o,'vocal',False):
            import solo
            mic=solo.equip(role,assembly,rig)
            pg=bpy.data.collections.new(role+' · solo')
            group.children.link(pg)
            for ob in mic:
                for c in list(ob.users_collection):c.objects.unlink(ob)
                pg.objects.link(ob)
                ob['section']='solo'
            assembly.extend(mic)
        if getattr(o,'sway',False):
            tail=importlib.import_module('legato' if role=='Y'else 'coda')
            control=tail.attach(role,assembly,rig)
            if control is not None:
                control['section']='motion'
                assembly.append(control)
                from legato.jury import bend
                bend.attach(role,assembly,rig)
        if getattr(o,'gesture',None) is not None:
            if getattr(o,'vocal',False):solo.perform(rig,o.gesture)
            else:orchestra.pose(role,rig,o.gesture)
        log('Rig attached',role,len(rig.pose.bones),'FK',len(assembly),'objects')
    for f in ('atelierkit.py','atlas.py','surface.py','salon.py'):
        input_files[f]=hashlib.sha256((ROOT/f).read_bytes()).hexdigest()
    for loaded in tuple(sys.modules.values()):
        fn=getattr(loaded,'__file__',None)
        if not fn:continue
        src=Path(fn).resolve()
        if src.is_relative_to(ROOT) and src.suffix=='.py':
            input_files[str(src.relative_to(ROOT))]=hashlib.sha256(src.read_bytes()).hexdigest()
    bpy.context.view_layer.update()
    return assembly,group,input_files
def setface(role,lids=0.,voice=0.,roundness=0.,warm=0.,side=0.,down=0.):
    for ob,controls in [('Gaze',dict(Blink=lids,AimX=side,AimZ=down)),('Voice',dict(Open=voice,Round=roundness,Smile=warm))]:
        ctrl=bpy.data.objects.get(role+'.'+ob)
        if ctrl:
            for k,v in controls.items():ctrl[k]=float(v)
            ctrl.update_tag()
    bpy.context.view_layer.update()
def rgb(x):
    return list(linear(x)[:3]) if isinstance(x,str) else list(x[:3])
def style(m):
    d=dict(name=m.name,tone=m.get('tone','cloth'),base=rgb(m.get('base',m.diffuse_color)))
    for key in ('shadow','shine','line'):
        if m.get(key) is not None:d[key]=rgb(m[key])
    return d
def read(arr,name,dtype,count=1):
    a=np.empty(len(arr)*count,dtype)
    arr.foreach_get(name,a)
    return a.reshape((-1,count)) if count!=1 else a
def unpack(ob,dg,palette,keyset,*,binding=None):
    proxy=ob.evaluated_get(dg)
    me=proxy.to_mesh()
    if not me or not me.vertices or not me.polygons:
        proxy.to_mesh_clear();return
    me.calc_loop_triangles()
    move=np.array(proxy.matrix_world,dtype='f4')if binding is None else np.eye(4,dtype='f4')
    m=move[:3,:3].T
    pos=read(me.vertices,'co','f',3)@m+move[:3,3]
    normal=read(me.vertices,'normal','f',3)@np.linalg.inv(m).T
    domain=me.attributes
    wash=np.ones_like(pos)
    extra=me.color_attributes.get('Wash')
    if extra and extra.domain=='POINT':
        wash[:]=read(extra.data,'color','f',4)[:,:3]
    strength=np.ones(len(pos),'f4')
    eff=domain.get('Pressure')
    if eff and eff.domain=='POINT':strength[:]=read(eff.data,'value','f')
    if ob.get('noInk',False)or'.Gaze.'in ob.name:strength[:]=0.
    normal/=np.maximum(1.e-8,np.linalg.norm(normal,axis=1)[:,None])
    idxs=[]
    for mat in me.materials:
        if not mat or (binding is not None and mat.name.startswith('Plume.')):continue
        if mat.name not in keyset:
            keyset[mat.name]=len(palette)
            palette.append(style(mat))
        idxs.append(keyset[mat.name])
    if not idxs:idxs=[0]
    tri=read(me.loop_triangles,'vertices','i',3)
    tmat=np.asarray(idxs,dtype='i4')[np.minimum(len(idxs)-1,read(me.loop_triangles,'material_index','i'))]
    info=dict(name=ob.name,section=ob.get('section',''),strength=float(strength.mean()),pin=list(ob.get('pin',[])))
    nv=len(pos)
    face=ob.name.endswith('.Face.Oval')
    gm=1 if face else 2 if '.Gaze.' in ob.name else 3 if info['section']=='hair' else 4 if '.Ear.' in ob.name else 5 if info['section']=='minuet' else 6 if info['section']=='fingers' else 0
    vertices=np.column_stack((pos,normal,wash,strength)).astype('f4',copy=False)
    if binding is not None:
        binding.update(count=nv,source=None)
        if binding.get('topology',False):
            # Each corner owns the two incident half-edges. Keep the opposite
            # corner for the same four-point diagonal used by the native mesh normal.
            corners=read(me.loops,'vertex_index','i')
            start=read(me.polygons,'loop_start','i')
            stops=np.r_[start[1:]-1,np.int32(len(corners)-1)]
            prev=np.roll(corners,1);prev[start]=corners[stops]
            nxt=np.roll(corners,-1);nxt[stops]=corners[start]
            diag=np.full(len(corners),-1,'i4')
            quads=start[(stops-start)==3]
            ix=(quads[:,None]+np.arange(4)[None,:]).reshape(-1)
            diag[ix]=corners[ix.reshape(-1,4)[:,[2,3,0,1]].ravel()]
            order=np.argsort(corners,kind='stable')
            binding.update(corners=np.bincount(corners,minlength=nv).astype('i'),
                           adjacent=np.column_stack((nxt,prev,diag))[order].astype('i'))
    if len(idxs)>1:
        # Stable indexed seams at changes of pigment. Geometry is still shared everywhere else.
        code=np.reshape(tri.astype('i8')*len(palette)+tmat[:,None],-1)
        u,remap=np.unique(code,return_inverse=True)
        comp=u//len(palette);materials=u%len(palette)
        if binding is not None:binding.update(source=np.asarray(comp,'i'))
        triangles=remap.reshape(-1,3);vertices=vertices[comp]
    else:
        triangles=tri;materials=np.full(nv,idxs[0],dtype='i4')
    if np.linalg.det(m)<0.:triangles=triangles[:,::-1]
    proxy.to_mesh_clear()
    vertices=np.column_stack((vertices,materials,np.full(len(vertices),gm,dtype='i4'))).astype('f4',copy=False)
    return vertices,triangles.astype('u4'),info
def head_transform(role):
    rig=bpy.data.objects.get(role+'.Orchestra')
    if rig is None:return np.eye(4,dtype='f4')
    b=rig.pose.bones['head']
    return np.array(rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted(),dtype='f4')
def capture(role,bundle,o):
    obs,group,hashes=bundle
    dg=bpy.context.evaluated_depsgraph_get()
    result=[];faces=[];matlist=[dict(name='None',tone='cloth',base=[.63,.62,.67])]
    table={};parts=[];nv=0;nt=0
    for ob in obs:
        if ob.type not in {'CURVE','MESH','FONT','SURFACE'} or ob.hide_render:continue
        q=unpack(ob,dg,matlist,table)
        if not q:continue
        v,f,rec=q
        rec.update(first=nv,stop=nv+len(v),triangle_start=nt,triangle_stop=nt+len(f))
        result.append(v);faces.append(f+nv);parts.append(rec)
        nv+=len(v);nt+=len(f)
    v=np.vstack(result);f=np.vstack(faces)
    assert np.isfinite(v).all()and f.max()<len(v)
    report=dict(role=role,group=group.name,objects=parts,source=hashes,
                materials=matlist,points=nv,faces=nt,min=v[:,:3].min(axis=0).tolist(),max=v[:,:3].max(axis=0).tolist())
    head=head_transform(role)
    report.update(head=head.tolist(),auto_profile=getattr(o,'gesture',None) is None and not getattr(o,'motion',False))
    name=o.tag+'-'+role
    meta=json.dumps(report,ensure_ascii=False,indent=1)
    np.savez(CACHE/(name+'.npz'),v=v,f=f,metadata=meta)
    (ROOT/'evidence'/(name+'.json')).write_text(meta,'utf8')
    log('Evaluated',name,len(parts),'drawables',nv,'vertices',nt,'triangles',len(matlist),'inks',CACHE/(name+'.npz'))
def main():
    o=parse()
    if not o.tag.isalnum() or set(o.role)-set('YR'):raise ValueError(o)
    log('Start',sys.argv,'Blender',bpy.app.version_string,'cache',CACHE)
    for role in o.role:
        sc=clear()
        bundle=build(role,o)
        setface(role,o.lids,o.voice,o.round,o.warm)
        if not o.no_export:capture(role,bundle,o)
        if o.library:
            import stagecraft
            stagecraft.finish(role,bundle,o)
        log('Complete',role,o.tag)
if __name__=='__main__':main()
