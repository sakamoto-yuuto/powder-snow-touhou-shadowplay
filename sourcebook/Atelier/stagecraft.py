"""Native Blender presentation, normal-driven cel palette and readback checks."""
from pathlib import Path
from math import sin,cos,radians
import os,sys,math,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from salon import log,ROOT,style,read
from atelierkit import linear

def ease(q):
    q=np.clip(q,0.,1.)
    return q*q*(3.-2.*q)

def complexion(ob):
    me=ob.data
    xy=read(me.vertices,'co','f',3)
    x,y,z=xy.T
    a=abs(x)
    wash=read(me.color_attributes['Wash'].data,'color','f',4)
    r=ob.name[0]=='R'
    # Fixed makeup stays on the sculpt. Its surrounding light still follows the normals.
    q=np.clip((a-1.52)/(2.12 if r else 1.978),0.,1.)
    arch=(149.886 if r else 150.15)+.166*np.sin(q*np.pi)+.15*q+(-.052 if r else .113*(1.-q))
    height=(.157 if r else .201)*np.maximum(0.,np.sin(q*np.pi))**.54*(1.48-q)+.062*np.exp(-((q-.25)/.14)**2)
    accent=(1.-ease((np.abs(z-arch)-height+.02)/.12))*ease((a-1.41)/.26)*(1.-ease((a-3.11)/.67))*(1.-ease((y+7.1)/1.69))
    d=(z-145.335)/.314
    tip=(1.-ease((np.maximum(abs(x-.044+.043*d)-.12*(1.-.72*abs(d)),abs(d)-.98)+.033)/.086))*(1.-ease((y+9.68)/.54))
    shade=.035*(a/7.4)**2+.30*ease((z-150.65)/.56)
    wash[:,:3]*=1.-(.78*accent[:,None]+.979*tip[:,None]+shade[:,None])*np.array([.391,.55,.569])
    lay=me.color_attributes.get('Porcelain') or me.color_attributes.new(name='Porcelain',type='FLOAT_COLOR',domain='POINT')
    lay.data.foreach_set('color',wash.ravel())

def colorize(m,pigment,head=False):
    d=style(m);t=d['tone']
    m.use_nodes=True
    nodes=m.node_tree.nodes;nodes.clear();link=m.node_tree.links.new
    def node(kind,x,y,mark=''):
        n=nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        if mark:n.label=mark
        return n
    col=np.asarray(d['base'])
    low=np.array(d['shadow'])if 'shadow'in d else col*np.array([.579,.535,.619])
    shine=np.array(d['shine'])if 'shine'in d else col+(1.-col)*.74
    shaded=t not in ('iris','ink','glow','cheek','shade','mouth','white')
    if head and t=='skin':
        low=.43*low+.57*col
    stylized=t in ('jewel','metal','satin','shoe','hair')
    a=None
    if shaded:
        g=node('NewGeometry',-1060,340)
        light=node('VectorMath',-850,340,'上手柔光')
        light.operation='DOT_PRODUCT';link(g.outputs['Normal'],light.inputs[0])
        light.inputs[1].default_value=Vector((-.438,-.792,.564)).normalized()
        bias=node('Math',-650,340)
        bias.operation='MULTIPLY_ADD';link(light.outputs['Value'],bias.inputs[0])
        bias.inputs[1].default_value=.5;bias.inputs[2].default_value=.5
        ramp=node('ValToRGB',-440,340,'两级阴影和柔边')
        link(bias.outputs[0],ramp.inputs[0])
        r=ramp.color_ramp;r.interpolation='EASE';e=r.elements
        cross=.288 if head and t=='skin'else .414 if t=='skin'else .522
        e[0].position=cross-.046;e[0].color=(*low,1.)
        e[1].position=cross+.044;e[1].color=(*(.938*col+.062*low),1.)
        q=e.new(.878);q.color=(*col,1.)
        if stylized:
            gl={'metal':.59,'jewel':.41,'satin':.098,'shoe':.151,'hair':.068}[t]
            q=e.new(.991);q.color=(*(col+gl*(shine-col)),1.)
        a=ramp.outputs[0]
    if pigment:
        mark=node('VertexColor',-418,25,'手绘色层')
        mark.layer_name=pigment
        multiply=node('MixRGB',-76,229,'着色')
        multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1.
        if a is None:multiply.inputs[1].default_value=(*col,1.)
        else:link(a,multiply.inputs[1])
        link(mark.outputs[0],multiply.inputs[2])
        a=multiply.outputs[0]
    if shaded and (stylized or (t=='skin' and not head)):
        rim=node('LayerWeight',-445,-310)
        rim.inputs['Blend'].default_value=.5
        curve=node('ValToRGB',-181,-268,'轮廓反射')
        link(rim.outputs['Facing'],curve.inputs[0])
        e=curve.color_ramp.elements
        e[0].position=.759;e[1].position=.959
        mix=node('MixRGB',139,228)
        link(curve.outputs[0],mix.inputs[0])
        link(a,mix.inputs[1])
        v=.115 if t in ('satin','hair')else .46 if t in ('metal','jewel')else .067
        mix.inputs[2].default_value=(*(col*(1.-v)+shine*v),1.)
        a=mix.outputs[0]
    emit=node('Emission',360,212,'赛璐璐')
    if a is not None:link(a,emit.inputs[0])
    else:emit.inputs[0].default_value=(*col,1.)
    output=node('OutputMaterial',594,209);link(emit.outputs[0],output.inputs[0])
    m['paint']=pigment or ''
    nodes.active=output
def nape(ob):
    """Graphic shadow under the jaw and on the sides of the clavicle stays in skin space."""
    me=ob.data
    x,y,z=read(me.vertices,'co','f',3).T
    color1=me.color_attributes.get('Wash')
    wash=read(color1.data,'color','f',4)if color1 else np.ones((len(x),4),'f')
    h=137.64+.586*np.sqrt((x-.47)**2+.044)-1.77*ease((y+2.8)/6.27)
    q=ease((z-h+.255)/.41)
    q*=.692+.308*ease((-y+.51)/2.11)
    wash[:,:3]*=1.-q[:,None]*np.asarray([.334,.433,.416])
    layer=me.color_attributes.get('Nape')or me.color_attributes.new(name='Nape',type='FLOAT_COLOR',domain='POINT')
    layer.data.foreach_set('color',wash.ravel())
def silhouettes(obs):
    """Inverted hull for EEVEE. Disabled by the separate geometry reader, which renders its own strokes."""
    from atelierkit import mat
    inks={}
    for ob in obs:
        if ob.type!='MESH' or not ob.data.materials or ob.get('noInk') or ob.get('section')=='gaze':continue
        if ob.name.endswith(('.Script','.Crown.Wind')):continue
        mat0=ob.data.materials[0]
        if not mat0:continue
        kind=mat0.get('tone')
        if kind in ('ink','mouth','glow','cheek','shade','white','iris'):continue
        if ob.get('section')=='solo' and not ob.name.endswith(('Grip','End','Basket','Shoulder','Signet')):continue
        oval=ob.name.endswith('.Face.Oval')
        weight={'skin':.049,'satin':.047,'cloth':.048,'metal':.028,'hair':.043,'shoe':.053,'jewel':.024}.get(kind,.039)
        if ob.get('section')=='fingers':
            if '.Hand.'not in ob.name and '.Cuff.'not in ob.name:continue
            weight=.039
        if oval:weight=.046
        if '.Port.Yoke' in ob.name:weight=.053
        if '.Port.Hosiery.'in ob.name:weight=.057
        if '.Ear.' in ob.name:weight=.026
        mname={'skin':'Blush','satin':'Blue' if ob.name.startswith('R.') else 'Rose','hair':'Wine' if ob.name.startswith('Y.')else 'Tea','metal':'Pewter','jewel':'Pewter'}.get(kind,'Charcoal')
        if mname not in inks:
            m=mat('Plume.'+mname,{'Blush':'855452','Blue':'50506E','Rose':'774C62','Wine':'302134','Tea':'623A38','Pewter':'59445C','Charcoal':'403245'}[mname],'ink')
            colorize(m,None)
            m.use_backface_culling=True
            inks[mname]=m
        g=''
        if 'Pressure' in ob.data.attributes:
            values=read(ob.data.attributes['Pressure'].data,'value','f')
            if values.max()<.024:continue
            if values.min()<.98:
                index=np.clip(np.rint(values*16),0,16).astype('i')
                vg=ob.vertex_groups.new(name='Plume')
                for u in range(1,17):
                    ids=np.flatnonzero(index==u)
                    if len(ids):vg.add(ids.tolist(),u/16,'REPLACE')
                g=vg.name
        slot=len(ob.data.materials)
        ob.data.materials.append(inks[mname])
        mod=ob.modifiers.new('Plume · ink','SOLIDIFY')
        mod.thickness=weight;mod.offset=1.;mod.use_flip_normals=True
        mod.material_offset=slot;mod.material_offset_rim=slot
        mod.use_rim=False
        if g:mod.vertex_group=g
    return len(inks)
def materials(obs):
    raw={};seen={}
    for ob in obs:
        if ob.type not in ('MESH','CURVE','SURFACE'):continue
        oval=ob.name.endswith('.Face.Oval')
        if oval:complexion(ob)
        if '.Port.Yoke' in ob.name:nape(ob)
        head=oval or '.Gaze.' in ob.name
        pigment='Porcelain' if oval else 'Nape' if '.Port.Yoke' in ob.name else 'Wash' if ob.type=='MESH' and ob.data.color_attributes.get('Wash') else None
        for slot in ob.material_slots:
            src=slot.material
            if not src:continue
            key=(src.name,pigment,head)
            if key not in seen:
                if src.name not in raw:
                    raw[src.name]=src
                    seen[key]=src
                else:
                    seen[key]=src.copy()
                    seen[key].name=src.name+('.'+pigment if pigment else '.Plain')+('.Face'if head else '')
                colorize(seen[key],pigment,head)
            slot.material=seen[key]
    return len(seen)
def camera(group,name,aim,h,az,el,aspect,distance=415.):
    ca=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,ca)
    group.objects.link(ob)
    ca.type='ORTHO';ca.ortho_scale=max(1.,aspect)*h
    ca.clip_start=.1;ca.clip_end=4000.;ca.passepartout_alpha=1.
    eye=Vector((sin(radians(az))*cos(radians(el)),-cos(radians(az))*cos(radians(el)),sin(radians(el))))
    ob.location=Vector(aim)+distance*eye
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=(-eye).to_track_quat('-Z','Y')
    return ob
def window(sc,camera):
    sc.camera=camera
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.show_gizmo=False
            space.clip_end=3000
            space.clip_start=.1
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=5.0
            space.region_3d.view_camera_offset=(0,0)
            space.region_3d.view_distance=100
            space.region_3d.view_location=(0,0,107)
            space.region_3d.view_rotation=camera.rotation_quaternion
            space.shading.type='MATERIAL'
            space.shading.use_scene_world=True
            space.shading.use_scene_lights=True
            space.shading.color_type='MATERIAL'
        if area.type=='PROPERTIES':
            try:area.spaces.active.context='OBJECT'
            except Exception:pass
def configure(sc,rgb='#E2E3EB',w=1080,h=1350):
    sc.render.engine='BLENDER_EEVEE'
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//frames/'
    sc.render.fps=60;sc.render.fps_base=1.
    sc.sync_mode='FRAME_DROP'
    world=sc.world or bpy.data.worlds.new('Winter')
    sc.world=world;world.color=linear(rgb)[:3]
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    if bg:bg.inputs[0].default_value=linear(rgb)
    if getattr(sc,'eevee',None):
        for k,v in dict(taa_samples=8,taa_render_samples=12,use_raytracing=False).items():
            if hasattr(sc.eevee,k):setattr(sc.eevee,k,v)
    sc.render.film_transparent=False
def signature(sc,obs):
    data=dict(objects=len(obs),meshes=0,quad=0,tri=0,ngon=0,bones=0,shapes=0,drivers=0,complex=0,invalid=0,paint=0,frames=[sc.frame_start,sc.frame_end])
    for ob in obs:
        if ob.type=='ARMATURE':data['bones']+=len(ob.data.bones)
        if ob.type!='MESH':continue
        data['meshes']+=1
        data['paint']+=int(ob.data.color_attributes.get('Wash') is not None)
        ar=read(ob.data.polygons,'loop_total','i')
        for key,u in [('quad',ar==4),('tri',ar==3),('ngon',ar>4)]:
            data[key]+=int(np.sum(u))
        sk=ob.data.shape_keys
        if sk:
            data['shapes']+=len(sk.key_blocks)-1
            if sk.animation_data is not None:
                for fc in sk.animation_data.drivers:
                    data['drivers']+=1
                    data['invalid']+=int(not fc.driver.is_valid)
                    data['complex']+=int(fc.driver.type=='SCRIPTED' and not fc.driver.is_simple_expression)
    return data
def native(sc,obs,tag,group):
    dest=ROOT/'library';dest.mkdir(parents=True,exist_ok=True)
    path=dest/(tag+'.blend')
    report=signature(sc,obs)
    report.update(file=path.name,version=bpy.app.version_string)
    sc.render.filepath='//frames/'+tag+'-'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)
    report['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    report['bytes']=path.stat().st_size
    (ROOT/'evidence'/(tag+'-native.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
    log('Native',tag,report)
    return path
def show_control(role):
    active=bpy.data.objects[role+'.Voice']
    for ob in list(bpy.context.selected_objects):ob.select_set(False)
    active.select_set(True);bpy.context.view_layer.objects.active=active
def guide(ob,extra):
    note=bpy.data.texts.new('读我 · POWDER SNOW')
    note.write('''角色在这个文件里就可以独立编辑。模型采用厘米制。打开右上叠加层可看见骨骼和控制器。
在大纲里按对象名搜索，选中后打开对象属性下的自定义属性。
• Orchestra 是身体，.L 在演员本人的左手。另一对骨架联动到手腕，手指可单独旋转。
• Gaze 的 Blink、AimX、AimZ 控制眨眼和视线。Voice 的 Open、Round、Smile、Profile 依次控制开口、圆唇、笑意与侧面口角。Profile 左右正负须与镜头方向一致。
• Legato 或 Coda 控制发尾，side 从 −1 到 +1，back 从 0 到 1。耳环以耳垂为摆心。
• 材质预览和 F12 由 Blender 节点直接生成。精细描线、投影与舞台光效在单独的 GPU 投影程序中生成，详见上层 README.md。
'''+extra)
def finish(role,bundle,o):
    obs,group,hashes=bundle
    sc=bpy.context.scene
    configure(sc)
    name='Yuki'if role=='Y' else 'Rina'
    sc.name='森川由绮'if role=='Y' else '绪方理奈'
    n=materials(obs)
    n+=silhouettes(obs)
    log('Stage materials',name,n)
    views=bpy.data.collections.new('Camera · '+name);sc.collection.children.link(views)
    angle=(21. if role=='Y' else -19.)
    sc.frame_start=1
    sc.frame_end=300
    for frame,label,p,h,ang,el in [
        (1,'01 · Portrait',(0,-.8,139.53),56.,angle,1.5),
        (61,'02 · Front',(0,0,82.6),174.5,0.,0.),
        (121,'03 · Side',(0,.5,82.6),174.5,90.,0.),
        (181,'04 · Back',(0,.5,82.6),174.5,180.,0.),
        (241,'05 · Eyes',(0,-3.,150.73),31.52,0.,.0)]:
        view=camera(views,label,p,h,ang,el,1080/1350)
        sc.timeline_markers.new(label,frame=frame).camera=view
        if frame==1:hero=view
    guide(obs,'原始角色稿可自由摆姿势。时间轴 1、61、121、181、241 帧可切换近景、三视图与面部特写。\n')
    show_control(role)
    sc.frame_set(1);window(sc,hero)
    bpy.context.view_layer.update()
    return native(sc,obs,o.tag+'-'+name,group)
