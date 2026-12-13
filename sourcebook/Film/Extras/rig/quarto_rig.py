"""Extra chapter for the four-page revision. No changes to the first release."""
import hashlib,os,sys,subprocess,time
from types import SimpleNamespace
import inspect_rig as base
from inspect_rig import Figure,Studio,bodyvs,propvs,geomfs,f32,normals,viewrot,uniform,here,root,data,gl,np,mark
from controls import Controls
from quarto_lens import flatleaf,peel
from paperiris import corner
from PIL import Image

ranges={'pen4':(3420,3630),'note2':(3794,3946),'turn':(3978,4120),'note4':(4297,4447)}
def orthographic(cam):return not np.any(cam[3,:3])
def mask(f):
    t=f/60.
    return sum(1<<k for k in (1,3,4,7,8,11,12,13,20)) if (
        t<64.65 or 67.62<=t<71.28 or 71.6<t<73.15) else 0
def distance(cam):
    return float(2./np.linalg.norm(cam[2,:3])) if orthographic(cam) else 0.
def flexible(fragment):
    return fragment.replace('in vec3 N;','uniform float orthoDist; in vec3 N;').replace(
        '1./gl_FragCoord.w','orthoDist>0.?200.+gl_FragCoord.z*orthoDist:1./gl_FragCoord.w')
class LiveLines(Controls):
    def project(self,v):
        tmp=self.ortho
        self.ortho=orthographic(self.camera)
        q=super().project(v)
        self.ortho=tmp
        return q
    def draw(self,p,cam,f,pen):
        self.marks=[]
        self.actor(p,cam,f)
        # At the start of the page-turn the frame still includes the actress's torso.
        xy=self.project(p.world[:3,:3]@p.pt(16)+p.world[:3,3])
        magnify=np.linalg.norm(cam[0,:3])*960/(1. if orthographic(cam) else max(xy[2],1.))
        amount=np.clip(.43+magnify*.013,.49,1.)
        self.color=(.26,.815,.772)
        if not 4297<=f<4309:self.ring(self.project(pen[:3,3]),8.6,1.65,.91,dot=1.5)
        indices=np.asarray(self.marks,dtype='f4')
        indices[:,10]*=amount
        indices[:,11]*=np.sqrt(amount)
        self.ctx.enable_only(gl.BLEND)
        self.ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
        self.prog['geo'].value=0
        self.vbo.write(indices)
        self.va.render(mode=gl.TRIANGLE_STRIP,vertices=4,instances=len(indices))

class Turning:
    """Supply the original peel() with a thin vertex sink and use its in-flight coordinates."""
    def __init__(self,studio,n):
        leaf=flatleaf(n)
        src=np.column_stack([leaf['verts'],leaf['value'],leaf['part'],leaf['verts'][:,:2]]).astype('f4')
        self.grid=leaf
        self.model=Figure(studio.ctx,studio.paperprog,'paper',leaf)
        self.buffers=[None,self]
        self.p=SimpleNamespace(leafsrc=src,leafwork=src.copy(),leafmesh=self,turn_id=n)
    def write(self,v):
        self.grid['verts']=v[:,:3]
        ink=np.where(v[:,3]==0.,8.,7.+v[:,3]*.75)
        self.model.buffers[0].write(f32(np.column_stack([v[:,:3],normals(self.grid),ink])))
    def hard(self,mvp,t):self.mvp=mvp
    def draw(self,cam,model,t):
        peel(self.p,cam@model,t)
        u=self.model.prog
        uniform(u,'mvp',self.mvp)
        uniform(u,'basis',viewrot(cam)@model[:3,:3])
        uniform(u,'orthoDist',distance(cam))
        self.model.va.render()

class Quarto(Studio):
    def __init__(self,ctx):
        super().__init__(ctx)
        self.reload()
        self.lines=LiveLines(ctx)
        self.book=data('pad/leaves/fan')
        self.leaves=data('pad/leaves/sheet')
        self.flips={}
        self.paperprog=ctx.program(vertex_shader=propvs,fragment_shader=flexible(geomfs))
        figfs=flexible(geomfs).replace('in vec3 N;','flat in vec2 code; in vec3 N;').replace(
            'vec3 n=normalize','if(code.x<-.5)discard; vec3 n=normalize')
        self.figprog=ctx.program(vertex_shader=bodyvs,fragment_shader=figfs)
        self.w=Figure(ctx,self.figprog,'W',data('costume/W'))
        self.pen=Figure(ctx,self.paperprog,'pen',data('pad/pen'))
        self.pages={}
        self.boy=None
    def page(self,f,mvp,cam):
        n=int(self.book['leaf'][f])
        edges=self.leaves['edges']
        if n not in self.pages:
            m=dict(self.leaves)
            # Only the visible leaf's ink is attached to the static book.
            m['tris']=np.vstack((m['tris'][:edges[0]],m['tris'][edges[n-1]:edges[n]]))
            self.pages[n]=Figure(self.ctx,self.paperprog,'paper',m)
        count=int(edges[0]+self.book['ink_end'][f]-edges[n-1])
        assert edges[0]<=count<=edges[0]+edges[n]-edges[n-1]
        self.propdraw(self.pages[n],cam,mvp,count*3)
        if 3978<=f<4049:self.flip(2,cam,mvp,f/60.)
    def flip(self,i,cam,model,t,overlay=False):
        if i not in self.flips:self.flips[i]=Turning(self,i)
        if overlay:self.ctx.enable_only(0)
        self.flips[i].draw(cam,model,t)
    def propdraw(self,obj,cam,model,size=-1):
        uniform(obj.prog,'mvp',cam@model)
        uniform(obj.prog,'basis',viewrot(cam)@model[:3,:3])
        uniform(obj.prog,'orthoDist',distance(cam))
        obj.va.render(vertices=size)
    def person(self,obj,p,cam,hide):
        u=self.figprog
        uniform(u,'skin',p.skin)
        uniform(u,'mouth',(p.jaw,p.round,p.smile))
        uniform(u,'breeze',(0.,0.,0.))
        uniform(u,'cull',hide)
        uniform(u,'lip',143.38 if p.who=='W' else 155.5)
        self.propdraw(obj,cam,p.world)
    def frame(self,f):
        self.buffer.use()
        self.buffer.clear(0.,0.,0.,0.,depth=1.)
        self.ctx.enable_only(gl.DEPTH_TEST)
        self.ctx.depth_func='<='
        p,cam=self.recorded(f,'W')
        self.person(self.w,p,cam,mask(f))
        book=self.book
        assert book['show_pen'][f] and book['show_paper'][f]
        self.page(f,p.world@book['paper'][f],cam)
        pen=p.world@book['pen'][f]
        self.propdraw(self.pen,cam,pen)
        if 3978<=f<4014:
            if self.boy is None:
                m=dict(data('male/T'))
                m['mesh_names']=[str(n).replace('Iris.L','L · Iris') for n in m['mesh_names']]
                self.boy=Figure(self.ctx,self.figprog,'T',m)
            visitor,camera=self.recorded(f,'T')
            self.person(self.boy,visitor,camera,0)
        if 4297<=f<4309:
            # This layer follows the original paperiris.flight() camera, 12 frames after the cut.
            dt=(f-4296)/60.
            c=corner(71.6).copy()
            shift=-1.79*dt-60.2*dt*dt
            c[1,:]-=shift*c[3,:]
            c[0,:]+=.61*shift*c[3,:]
            self.flip(3,c,book['paper'][4296].astype(float),71.6+.18*dt,True)
        self.paint.use()
        self.ctx.enable_only(0)
        self.geo.use(0)
        self.light['geo'].value=0
        focal=float(np.linalg.norm(cam[0,:3]@viewrot(cam)[:2].T)*self.size[0]*.5)
        if orthographic(cam):focal*=219.
        uniform(self.light,'focal',focal)
        self.quad.render(vertices=3)
        self.lines.draw(p,cam,f,pen)
        self.screen.use()
        self.ctx.enable_only(0)
        self.canvas.use(0)
        self.finish['plate'].value=0
        self.down.render(vertices=3)
        return self.screen.read(components=3,alignment=1)

def run():
    assert hashlib.sha256((root/'edition/poses.npz').read_bytes()).hexdigest()=='36632d763f71573885d47abf60c1fd8d12a87e6d6780939a780e971bffc85631'
    commands=sys.argv[1:]
    mark(f'本机 PID={os.getpid()} render/SnowProjector.exe -B -u Extras/rig/quarto_rig.py {commands}，日志 quarto.log。单GL上下文。')
    ctx=gl.create_standalone_context(require=430)
    try:
        mark(f"GL {ctx.info['GL_RENDERER']} 正在装入四页模型。")
        s=Quarto(ctx)
        base.output=here
        for command in commands:
            if command in ranges:base.movie(s,'rig-'+command,*ranges[command])
            elif command=='proof':
                ids=[3484,3820,3920,3986,4002,4019,4035,4085,4302,4337,4402,4440]
                img=Image.new('RGB',(1248,936))
                for i,f in enumerate(ids):
                    src=Image.frombytes('RGB',(1920,1080),s.frame(f)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    img.paste(src.resize((416,234),Image.Resampling.LANCZOS),(i%3*416,i//3*234))
                img.save(here/'quarto.jpg',quality=94)
                mark('quarto.jpg 轻量12格动态校样，需复核纸面、手及片中另一人物。')
            else:
                f=int(command)
                assert any(a<=f<b for a,b in ranges.values())
                if (here/f'rig-{f}.png').exists():raise FileExistsError(f)
                base.still(s,f)
    finally:
        ctx.release()
        mark('四页GL已退，下一步独立核验解码与投影。')
if __name__=='__main__':run()
