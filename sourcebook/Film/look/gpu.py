from core import *
import moderngl as gl
from functools import lru_cache

def source(n):
    q=(ROOT/'look'/n).read_text('utf-8-sig')
    if '#include "common.glsl"' in q:q=q.replace('#include "common.glsl"',(ROOT/'look/common.glsl').read_text('utf-8-sig'))
    return q
def uniform(p,name,v):
    if isinstance(v,np.ndarray) and v.ndim>=2:
        p[name].write(f32(v.swapaxes(-2,-1)))
    elif isinstance(v,(tuple,list,np.ndarray)):
        p[name].value=tuple(float(x) for x in v)
    else:p[name].value=v
def tags(m,who):
    parts=m['mesh_parts'].astype(float); nums=np.diff(m['vert_offsets'])
    values=np.zeros(len(parts))
    for i,name in enumerate(m['mesh_names']):
        name=name.lower()
        if any(y in name for y in ('crescent','golden halo','gold finial','pearl glow','pendant cap','bail','ear drop','star charm','pearl pin','alice | piping','jewel','swing chain','dangle','ear stud')):values[i]=1
        if any(y in name for y in ('rose silk','piping -1','piping 1','drawcord','cuff.satin','folded loop','breast ribbon','hood rim','cord.','shoelace')):values[i]=2
        if 'smile' in name or 'dimple' in name or 'lower lip' in name:parts[i]=1
        if parts[i] in (7,8):values[i]=3
        if 'alice |' in name:parts[i]=15
        if 'w.bandage' in name:
            parts[i]=13
            if 'clip' in name:values[i]=0
        if 'skirt' in name: parts[i]=7
        if 'sleeve' in name:parts[i]=8
        if 'glove' in name:parts[i]=5
        if 'waist ribbon' in name:parts[i]=9
        if 'shoe' in name or 'sole' in name or 'heel' in name:parts[i]=10
        if 'ear.' in name or 'earring' in name:parts[i]=11
        if 'fringe |' in name or 'forelock |' in name:parts[i]=12
        if any(k in name for k in ('lace shell edge','pearl yoke seam','satin belt edging','bow | rolled edge','satin glove | silk piping','hood roll','rib cuff','court shoe bow')): values[i]=2
    return np.repeat(f32(np.column_stack([parts,values])),nums,axis=0)

class Mesh:
    def __init__(self,dev,who,m):
        self.a=dev.ctx
        self.n=who
        self.dev=dev
        self.buffers=[]
        def buf(d):
            b=self.a.buffer(np.ascontiguousarray(d)); self.buffers.append(b); return b
        ib=buf(np.asarray(m['tris'],'u4'))
        if who in actors:
            self.prog=dev.person
            a=tags(m,who)
            self.va=self.a.vertex_array(self.prog,[
                (buf(f32(np.column_stack([m['verts'],a]))),'3f 2f','pos','tag'),
                (buf(f32(m['seat_delta'] if who=='S' else np.zeros_like(m['verts']))),'3f','seatform'),
                (buf(np.array(m['ids'],'u1')),'4u1','idx'),
                (buf(f32(m['weights'])),'4f','wei')], ib)
        else:
            self.prog=dev.obj
            uv=m.get('uv',m['verts'][:,:2])
            if who=='piano':
                times=data('ivory/Q')
                uv=np.zeros((len(m['verts']),2),'f4')
                uv[times['pedal_vid']]=times['pedal_displacement'][:,1:]
            x=f32(np.column_stack([m['verts'],m['value'],m['part'],uv]))
            self.va=self.a.vertex_array(self.prog,[(buf(x),'3f 2f 2f','pos','tag','uv')], ib)
        self.count=m['tris'].size
    def actor(self,pose,cam,trim=.75):
        p=self.prog
        uniform(p,'mvp',cam@pose.world)
        uniform(p,'skin',pose.skin)
        uniform(p,'mouth',(pose.jaw,pose.round,pose.smile))
        p['trim'].value=trim
        p['unseat'].value=1.-float(getattr(pose,'seat',1.))
        p['cull'].value=int(getattr(pose,'cull',0))
        p['breeze'].value=tuple(getattr(pose,'breeze',(0.,0.,0.)))
        p['lip'].value=143.0 if pose.who in 'YS' else (143.38 if pose.who in 'RW' else (155.5 if pose.who=='T' else -1.))
        self.va.render()
    def hard(self,mvp,t,hidden=0,reverse=False,source=None,first=0,count=-1):
        p=self.prog
        p['iskeys'].value=int(self.n=='piano')
        p['treatment'].value={'crt':1 if source is not None else 0,'medal':2,'tally':3}.get(self.n,0)
        p['inv'].value=float(reverse)
        p['tick'].value=t
        p['hide'].value=int(hidden)
        if self.n=='piano':
            press=data('artkeys/notes')['press'][fnum(t)]
            k=fnum(t)
            if 14724<=k<=15063:
                exit=data('depart/Q')
                press=exit['press'][k-14724];ped=float(exit['pedal'][k-14724])
            elif k>=15064:
                press=np.zeros(88);ped=0.
            else:ped=float(data('ivory/Q')['pedal'][k])
            p['keys'].write(f32(press*-.049))
            p['pedal'].value=ped
        (source if source is not None else self.dev.white).use(6)
        uniform(p,'mvp',mvp)
        self.va.render(vertices=(count*3 if count>=0 else self.count-3*first),first=first*3)
    def drop(self):
        self.va.release()
        for b in self.buffers:b.release()

def raster():
    ctx=gl.create_standalone_context(require=430)
    print('GL',ctx.info['GL_RENDERER'],ctx.info['GL_VERSION'],flush=True)
    return ctx
def screenprogram(ctx,body):
    s=ctx.program(vertex_shader="""#version 430
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(2.*uv-1.,0.,1.);
}""",fragment_shader=body)
    return s,ctx.vertex_array(s,[])
class GPU:
    def __init__(self,w=1280,h=720,samples=4):
        self.ctx=c=raster()
        self.w=w;self.h=h;self.size=(w,h)
        self.samples=samples if samples>1 else 0
        self.person=c.program(vertex_shader=source('mesh.vert'),fragment_shader=source('mesh.frag'))
        self.obj=c.program(vertex_shader=source('hard.vert'),fragment_shader=source('hard.frag'))
        self.obj['television'].value=6
        self.model={}
        self.targets={}
        self.white=c.texture((1,1),4,bytes([255]*4))
        self.empty=c.texture((1,1),4,bytes([0]*4))
        self.raster=c.framebuffer([c.renderbuffer(self.size,4,samples=self.samples)],c.depth_renderbuffer(self.size,samples=self.samples))
        self.screen=c.simple_framebuffer(self.size,components=4)
        self.shaders={}
    def get(self,n):
        if n not in self.model:
            db=actors.get(n,'artkeys/piano' if n=='piano' else 'props/'+n)
            if n in ['pen','paper']:db='pad/'+n
            if n=='folio':db='pad/leaves/sheet' if pages4 else 'pad/fold/sheet'
            if n=='ward_tray':db='pad/resonance/tray'
            if n=='theatre':db='house/theatre'
            m=load(db+'.npz')
            self.model[n]=Mesh(self,n,m)
            if n=='piano':
                self.obj['hinge'].write(f32(m['pivots']))
                uniform(self.obj,'special',np.repeat(eye()[None],5,axis=0))
        return self.model[n]
    def target(self,n):
        if n not in self.targets:
            t=self.ctx.texture(self.size,4);t.repeat_x=False;t.repeat_y=False
            self.targets[n]=(t,self.ctx.framebuffer([t]))
        return self.targets[n]
    def begin(self):
        self.raster.use()
        self.raster.clear(0.,0.,0.,0.,depth=1.)
        self.ctx.enable_only(gl.DEPTH_TEST)
        self.ctx.depth_func='<='
    def draw(self,p,cam,trim=.75):
        if hasattr(self,'record') and self.record:self.record(p,cam)
        self.get(p.who).actor(p,cam,trim)
    def objdraw(self,n,cam,t,m=None,hide=0,inv=False,src=None,first=0,count=-1):
        self.get(n).hard(cam if m is None else cam@m,t,hide,inv,src,first,count)
    def end(self,n):
        tex,fb=self.target(n)
        self.ctx.copy_framebuffer(fb,self.raster)
        return tex
    def plate(self,name,tx,out=None,**values):
        if name not in self.shaders:
            self.shaders[name]=screenprogram(self.ctx,source(name+'.frag'))
        p,vao=self.shaders[name]
        if out is None:dest=self.screen
        else:z,dest=self.target(out)
        dest.use()
        self.ctx.enable_only(0)
        for j,(key,tex) in enumerate(tx.items()):
            if key in p:
                (tex if tex is not None else self.empty).use(j)
                p[key].value=j
        for k,v in values.items():
            if k in p:uniform(p,k,v)
        vao.render(vertices=3)
        if out is not None:return z
    def fetch(self):
        return self.screen.read(components=4,alignment=1)
