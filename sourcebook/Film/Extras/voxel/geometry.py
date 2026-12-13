"""Geometry from the approved 4 mm grid and Touya quad pairs, in centimetres."""
from pathlib import Path
import sys, math, hashlib
import numpy as np
import moderngl as gl
from scipy.ndimage import gaussian_filter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0, str(ROOT/'look'))
import core, gpu

def field():
    m=core.data('male/Volume')
    u=m['occupancy']
    filled=u!=0
    surface=filled & np.logical_or.reduce([~np.roll(filled,s,i) for s in (1,-1) for i in range(3)])
    a=np.stack(np.where(surface),axis=1)
    assert len(a)==100278 and np.count_nonzero(filled)==1176968
    # Outer shells only. All visible centres remain exactly on their source grid.
    a=a[a[:,2]>=140]
    lookup=tuple(a.T)
    p=m['corner']+(a+.5)*float(m['step_cm'])
    normal=-np.stack([x[lookup] for x in np.gradient(gaussian_filter(filled.astype('f4'),2.1))],axis=1)
    normal/=np.maximum(.001,np.linalg.norm(normal,axis=1,keepdims=True))
    rnd=np.random.default_rng(43491)
    p0=rnd.normal(size=(len(a),3))
    strength=rnd.random(len(a))**2
    p0=p0/np.linalg.norm(p0,axis=1,keepdims=True)
    p0=p0*(4+strength[:,None]*76)*[1.36,.97,.68]
    p0[:,2]+=strength*22
    t=rnd.random((len(a),4))
    # Project little cube instances, never billboards.
    points=[];faces=[]
    for n in range(3):
        for j in (-1,1):
            w,x,y=np.roll(np.eye(3),-n,axis=0)
            if j<0:x,y=y,x
            triangles=[(1,1),(-1,1),(-1,-1),(1,1),(-1,-1),(1,-1)]
            for i,k in triangles:
                points.append((j*w+i*x+k*y)/2)
                faces.append(w*j)
    return core.f32(np.c_[p,normal,u[lookup],p0,t]),core.f32(np.c_[points,faces])

def normals(v,f):
    a,b,c=v[f].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    length=np.maximum(1e-8,np.linalg.norm(n,axis=1,keepdims=True))
    n/=length
    vnorm=np.zeros_like(v)
    for j in range(3):
        r,s,t=(v[f[:,i%3]] for i in (j,j+1,j+2))
        rad=np.arctan2(length,((s-r)*(t-r)).sum(1,keepdims=True))
        np.add.at(vnorm,f[:,j],n*rad)
    return vnorm/np.maximum(1e-8,np.linalg.norm(vnorm,axis=1,keepdims=True))

def ao_bake(ctx,v,f,n,count=112):
    """Cosine-weighted ambient visibility by rasterizing a Fibonacci sphere."""
    key=hashlib.sha256(v.tobytes()+f.tobytes()+str(count).encode()).hexdigest()[:12]
    cache=HERE/f'visibility-{key}.npy'
    if cache.exists():
        q=np.load(cache,allow_pickle=False)
        if q.shape==(len(v),) and np.isfinite(q).all():return q
    shadow=ctx.program(vertex_shader="""#version 430
        in vec3 pos;
        uniform mat4 view;
        void main(){ gl_Position=view*vec4(pos,1.); }
        """,fragment_shader="""#version 430
        void main(){}
        """)
    dotpass=ctx.program(vertex_shader="""#version 430
        in vec3 pos, norm;
        uniform mat4 view;
        uniform sampler2D occlusion;
        uniform vec3 toward;
        out vec2 contrib;
        void main(){
            int i=gl_VertexID;
            vec2 pixel=vec2(i%512,i/512)+.5;
            gl_Position=vec4(pixel/256.-1.,0.,1.);
            vec3 ndc=(view*vec4(pos+norm*.073+toward*.016,1.)).xyz*.5+.5;
            float d=textureLod(occlusion,ndc.xy,0.).x;
            float cf=max(0.,dot(toward,norm));
            float vis=step(ndc.z,d+.000002);
            contrib=vec2(vis*cf,cf);
        }
        """,fragment_shader="""#version 430
        in vec2 contrib;
        out vec2 weight;
        void main(){weight=contrib;}
        """)
    z=ctx.depth_texture((2048,2048));z.compare_func='';z.filter=(gl.NEAREST,gl.NEAREST)
    z.repeat_x=z.repeat_y=False
    depth=ctx.framebuffer(depth_attachment=z)
    light=ctx.simple_framebuffer((512,512),components=2,dtype='f4')
    pts=ctx.buffer(core.f32(v));idx=ctx.buffer(f.copy());nm=ctx.buffer(core.f32(n))
    geom=ctx.vertex_array(shadow,[(pts,'3f','pos')],idx)
    test=ctx.vertex_array(dotpass,[(pts,'3f','pos'),(nm,'3f','norm')])
    light.use();light.clear()
    ctx.blend_func=(gl.ONE,gl.ONE)
    for i in range(count):
        d=1-2*(i+.5)/count
        phi=i*math.pi*(3-math.sqrt(5.))
        w=np.array([math.cos(phi)*math.sqrt(1-d*d),math.sin(phi)*math.sqrt(1-d*d),d])
        u=core.unit(np.cross([0.,0.,1.],w))
        rot=np.array([u,np.cross(w,u),-w])/68.
        view=core.mat(rot,-rot@np.array([0,0,123]))
        ctx.enable_only(gl.DEPTH_TEST)
        depth.use();depth.clear()
        gpu.uniform(shadow,'view',view)
        geom.render()
        light.use();ctx.enable_only(gl.BLEND)
        z.use(0);gpu.uniform(dotpass,'view',view);gpu.uniform(dotpass,'toward',w)
        test.render(gl.POINTS)
    a=np.frombuffer(light.read(components=2,dtype='f4'),np.float32).reshape(-1,2)[:len(v)]
    assert a[:,1].min()>20
    q=(a[:,0]/a[:,1]).copy()
    for obj in (test,geom,light,depth,z,shadow,dotpass,pts,idx,nm):obj.release()
    ctx.enable_only(gl.DEPTH_TEST)
    np.save(cache,q)
    print('visibility',cache.name,np.percentile(q,[1,25,50,95,100]),flush=True)
    return q

def control_edges(tri):
    import json
    groups=json.loads((HERE/'control-edges.json').read_text('utf-8'))
    wanted=('LOOP_chest','LOOP_sleeve_root.L','LOOP_sleeve_root.R','LOOP_hood_turn',
            'LOOP_throat','LOOP_chin','LOOP_hairline','ARC_profile','LOOP_brow','LOOP_nose')
    def key(i,j):
        return np.minimum(i,j).astype('int64')*120000+np.maximum(i,j)
    each=key(np.roll(tri,1,1),np.roll(tri,-1,1))
    mask=np.zeros_like(each,dtype='f4')
    for i,k in enumerate(wanted,1):
        edges=np.array(groups[k])
        hit=np.isin(each,key(*edges.T),kind='sort')
        assert hit.sum()==2*len(edges),(k,hit.sum(),len(edges))
        mask[hit]=i
    return np.repeat(mask,3,axis=0)

def material(s):
    if s=='Neck':return 5
    if s.startswith(('Iris','Upper lid','Limbal','Brow','Lip line','Nostril','Lid fold')):return 1
    if s.startswith(('Eye white','Gleam','Pale jersey','Tee','Crew')):return 2
    if s.startswith(('Folded hood','Collar fold','Hood roll','Turned edge','Hood dart')):return 3
    if s.startswith(('Zip','Toggle','Ferrule','Snap','Drawcord','Pocket opening')):return 4
    return 0

def surf_model(ctx):
    source=core.data('male/T')
    v=source['verts'];tri=source['tris']
    n=normals(v,tri)
    ao=ao_bake(ctx,v,tri,n)
    q=tri.reshape(-1,2,3)
    distinct=np.all(q[:,:,:,None]!=q[:,::-1,None,:],axis=3)
    assert np.all(distinct.sum(axis=2)==1)
    # An interpolation component opposite the shared diagonal stays constant.
    face_map=np.tile(np.eye(3,dtype='f4'),(len(tri),1,1))
    face_map=np.maximum(face_map,distinct.reshape(-1,1,3)).reshape(-1,3)
    material_id=np.repeat(np.array([material(s) for s in source['mesh_names']]),np.diff(source['vert_offsets']))
    tags=gpu.tags(source,'T')
    tags[:,0]=np.repeat(source['mesh_parts'],np.diff(source['vert_offsets']))
    is_neck=np.repeat(source['mesh_names']=='Neck',np.diff(source['vert_offsets']))
    tags[is_neck,0]=1
    ar=core.f32(np.c_[v,n,ao,tags,material_id,source['ids'],source['weights']])
    return core.f32(np.c_[ar[tri.ravel()],face_map,control_edges(tri)])
