"""Blender scene and local CPU raster proof. Do not save or modify the source stage."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from inspect_fit import *
import ctypes as C, math,zlib,struct
def png(file,a):
    def block(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    head=struct.pack('>IIBBBBB',a.shape[1],a.shape[0],8,2,0,0,0)
    b=b''.join(b'\x00'+line.tobytes() for line in a)
    file.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',head)+block(b'IDAT',zlib.compress(b,3))+block(b'IEND',b''))

draw=C.CDLL(str(HERE/'swatch.dll')).draw
draw.argtypes=[C.c_int,C.c_int,C.c_float,C.c_float,C.c_float,C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p]
draw.restype=None

def layer(obs,dg,ref):
    vs,fs,materials,n=[],[],[],0
    key={}
    m=np.array(ref,dtype='f')
    for o in obs:
        if o.type not in ('CURVE','MESH','SURFACE') or o.hide_render:continue
        data=salon.unpack(o,dg,materials,key)
        if not data:continue
        v,f,info=data
        v[:,:3]=v[:,:3]@m[:3,:3].T+m[:3,3]
        if v[:,2].max()<108:continue
        v[:,3:6]=v[:,3:6]@m[:3,:3].T
        idx=v[:,10].astype('i')
        base=np.asarray([a['base'] for a in materials])
        v[:,6:9]=np.clip(base[idx]*v[:,6:9],0.,1.)**(1./2.22)
        if o.name.endswith('.Port.Yoke'):v[:,11]=1
        elif o.name.endswith('.Face.Oval'):v[:,11]=4
        elif o.get('section')=='hair':v[:,11]=3
        elif o.get('section') in ('gaze','portrait') or '.Clavicle.' in o.name:v[:,11]=2
        else:v[:,11]=0
        vs.append(v)
        fs.append(f+n)
        n+=len(v)
    return np.vstack(vs).astype('f',copy=False),np.vstack(fs).astype('u4',copy=False)

def frame(layers,angle,w=432,h=536,high=57.,z0=139.2):
    w,h=w*2,h*2
    depth=np.full((h,w),-900.,'f')
    col=np.full((h,w,3),[248,246,245],dtype='u1')
    for v,f in layers:
        draw(w,h,z0,high,math.radians(angle),v.ctypes.data,len(v),f.ctypes.data,len(f),col.ctypes.data,depth.ctypes.data)
    line=np.zeros((h,w),bool)
    for axis in (0,1):
        dist=np.roll(depth,1,axis)-depth
        line|=(dist>1.7)|np.roll(dist<-1.7,-1,axis)
    col[line]=.51*col[line]+.49*np.array([87,50,77])
    return col.reshape(h//2,2,w//2,2,3).mean((1,3)).astype('u1')

def proof(role,objects,tag,heights,angles,neutral):
    rig=bpy.data.objects[role+'.Orchestra']
    if neutral:
        rig.data.pose_position='REST'
        objects=[o for o in objects if o.get('section')!='solo']
    moving=[o for o,_ in yoke._targets(role,objects)]
    dg=refresh()
    ref=refmap(role,dg)
    rigid=layer([o for o in objects if o not in moving],dg,ref)
    strips=[]
    for size in heights:
        yoke.attach(role,objects,height=size)
        dg=refresh()
        current=layer(moving,dg,ref)
        strips.append(np.vstack([frame([rigid,current],a)for a in angles]))
        print('Swatch',role,tag,size,flush=True)
    png(HERE/(tag+'-'+role+'.png'),np.hstack(strips))
    if neutral:rig.data.pose_position='POSE'

if __name__=='__main__':
    roles,tag,sizes,frames=sys.argv[sys.argv.index('--')+1:]
    heights=list(map(float,sizes.split(',')))
    stage()
    actors={r:actor(r) for r in roles}
    for f in map(int,frames.split(',')):
        bpy.context.scene.frame_set(max(f,1))
        for role in roles:
            angles=[0,47,90,142] if not f else [0,47 if role=='Y' else -47]
            proof(role,actors[role],tag+str(f),heights,angles,not f)
