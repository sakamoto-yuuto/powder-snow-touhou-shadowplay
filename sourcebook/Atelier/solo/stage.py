"""Build in memory only. Optional preview uses the existing single-thread mesh raster."""
import sys,os,bpy,json
from pathlib import Path
import importlib
from math import pi,cos,sin,radians
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import orchestra,solo
args=sys.argv[sys.argv.index('--')+1:]
tag=args[0]
ROLE='R' if 'R' in args else 'Y'
SIDE=-1 if ROLE=='R' else 1
SUFFIX='.L' if ROLE=='Y' else '.R'
HAIR='tsumugi' if ROLE=='Y' else 'kanade'
HAND=ROLE+'.Hand'+SUFFIX
def say(*args):print(*args,flush=True)

def create(full=True):
    say('PID',os.getpid(),'build',tag)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01
    obs=[]
    for name in ((['portrait','gaze',HAIR] if full else [])+['portamento','minuet','fingers']):
        m=importlib.import_module(name)
        before=set(bpy.data.objects)
        m.build(ROLE)
        for ob in sorted(set(bpy.data.objects)-before,key=lambda o:o.name):
            ob['section']='hair' if name==HAIR else name
            obs.append(ob)
    bpy.context.view_layer.update()
    arm=orchestra.attach(ROLE,obs)
    mic=solo.equip(ROLE,obs,arm)
    assert len(mic)==11
    assert len(solo.equip(ROLE,obs,arm))==11
    if full:
        voice=bpy.data.objects.get(ROLE+'.Voice')
        if voice:
            voice['Open']=.52;voice['Smile']=.3;voice.update_tag()
    say('objects',len(obs),'mic',len(mic),sum(len(o.data.polygons) for o in mic if o.type=='MESH'))
    return arm,obs,mic


def data(ob,dg,allattr=False):
    ev=ob.evaluated_get(dg)
    me=ev.data if ev.type=='MESH' else ev.to_mesh()
    me.calc_loop_triangles()
    m=np.array(ev.matrix_world,dtype='f4')
    v=np.empty(len(me.vertices)*3,'f4')
    f=np.empty(len(me.loop_triangles)*3,'i4')
    me.vertices.foreach_get('co',v)
    me.loop_triangles.foreach_get('vertices',f)
    x=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    tri=f.reshape(-1,3)
    if not allattr:return x,tri
    n=np.empty_like(v)
    me.vertices.foreach_get('normal',n)
    ix=np.empty(len(tri),'i4')
    me.loop_triangles.foreach_get('material_index',ix)
    rgb=np.array([m.diffuse_color[:3] for m in me.materials],dtype='f4')[ix]
    wash=me.color_attributes.get('Wash')
    if wash is not None and wash.domain=='POINT':
        tone=np.empty(len(me.vertices)*4,'f4')
        wash.data.foreach_get('color',tone)
        rgb*=tone.reshape(-1,4)[tri[:,0],:3]
    if ev.type!='MESH':ev.to_mesh_clear()
    return x,tri,n.reshape(-1,3)@m[:3,:3].T,rgb


def png(image,name):
    import zlib,struct
    h,w=image.shape[:2]
    def chunk(label,data):
        return struct.pack('>I',len(data))+label+data+struct.pack('>I',zlib.crc32(label+data))
    lines=b''.join(b'\0'+row.tobytes() for row in image)
    dest=here/(name+'.png')
    dest.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
        +chunk(b'IDAT',zlib.compress(lines,6))+chunk(b'IEND',b''))


def card(objs,views,name):
    import ctypes as c
    dll=c.CDLL(str(here/'quick.dll' if 'quick' in args else here.parent/'fingers'/'raster.dll'))
    raster=dll.raster
    raster.argtypes=[c.c_int]*3+[c.c_void_p]*5+[c.c_int,c.c_float]
    raster.restype=None
    verts=[];normals=[];faces=[];colors=[]
    count=0
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        if ob.type not in ('MESH','CURVE') or ob.hide_render:continue
        v,f,n,rgb=data(ob,dg,True)
        if not len(f):continue
        verts.append(v);normals.append(n);faces.append(f+count);colors.append(rgb);count+=len(v)
    v=np.vstack(verts)
    n=np.vstack(normals)
    indices=np.vstack(faces)
    rgb=np.vstack(colors)
    imgs=[]
    for w,h,center,span,dist,yaw,pitch,style in views:
        W,H=w*2,h*2
        a=radians(yaw);p=radians(pitch)
        X=np.array([cos(a),sin(a),0.])
        Z=np.array([sin(a)*cos(p),-cos(a)*cos(p),sin(p)])
        Y=np.cross(X,Z)
        m=np.stack([X,Y,Z]).T.astype('f4')
        q=(v-np.array(center,'f4'))@m
        q[:,:2]*=dist/np.maximum(dist-q[:,2:],.1)
        q*=H/span
        q[:,:2]+=[W/2,H/2]
        visible=(q[:,0]>-32)&(q[:,1]>-32)&(q[:,0]<W+32)&(q[:,1]<H+32)
        which=visible[indices].any(axis=1)
        items=[np.ascontiguousarray(x) for x in [indices[which],q,n@m,rgb[which]]]
        img=np.full((H,W,3),[229,232,237] if style else [250,247,245],np.uint8)
        raster(W,H,len(items[0]),*(a.ctypes.data for a in items+[img]),style,H/span)
        imgs.append(img.reshape(h,2,w,2,3).mean((1,3)).astype('u1'))
    if name is None:return np.hstack(imgs)
    png(np.hstack(imgs),name)


def metric(rig,mic,t):
    solo.perform(rig,t)
    m=mic[0].matrix_world
    pb=rig.pose.bones
    hand=bpy.data.objects[ROLE+'.Fingers'+SUFFIX]
    a=pb['hand'+SUFFIX].head
    delta=(hand.matrix_world@hand.pose.bones['wrist'+SUFFIX].head-a).length
    pos=m@Vector((0.,0.,7.87))
    head=pb['head'].matrix@pb['head'].bone.matrix_local.inverted()
    lip=head@Vector((0,-9.0,142.79))
    say('t',t,'mic',np.array(pos).round(2),'lip',np.array(lip).round(2),'wrist delta',round(delta,6))
    return dict(t=t,head=list(pos),mouth=list(lip),wrist=list(a),elbow=list(pb['forearm'+SUFFIX].head),error=delta)


if __name__=='__main__':
    full='full' in args
    arm,obs,mic=create(full)
    record=[]
    for t in ([0.,.20,.31,.5] if full else [.5,.22,0.]):
        record.append(metric(arm,mic,t))
        if t==.5:
            views=[(465,680,(0.,-8.,134.0),66.,164.,0,0,1),(470,680,(4.,-8.,132.),70.,170.,36,4,1),
                   (470,680,(9.,-14.,127.),60.,174.,89,0,0)]
        else:
            views=[(495,640,(1.,-8.,114.),108.,230.,0,0,1),(540,640,(5.,-8.,114.),108.,230.,62,3,1)]
        if SIDE<0:views=[(w,h,(-x,y,z),span,dist,-yaw,pitch,style) for w,h,(x,y,z),span,dist,yaw,pitch,style in views]
        card(obs+mic,views,tag+str(round(t*100)))
        if t in (.2,.5):
            center=mic[0].matrix_world.translation
            close=[(545,565,center,24.,68.,-46*SIDE,-5,1),(555,565,center,24.,68.,61*SIDE,13,1)]
            card([o for o in obs if (o.get('section')=='fingers' or '.Yoke' in o.name)]+mic,close,tag+'-grip'+str(round(t*100)))
    (here/(tag+'.json')).write_text(json.dumps(record,indent=2),encoding='utf8')
