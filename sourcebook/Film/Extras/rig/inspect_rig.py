"""Recorded 60 Hz body transforms and source prop meshes, rendered as a rig inspection pass."""
import os, sys, subprocess
from datetime import datetime
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path[:0]=[str(root/"look"), str(here)]
import numpy as np
from PIL import Image
import moderngl as gl
from core import Pose, actors, data, f32, unit
from gpu import tags, screenprogram, source, uniform

def mark(s):
    t=datetime.now().astimezone().isoformat(timespec='seconds')
    print(t,s,flush=True)
    with open(here/'HANDOFF.md','a',encoding='utf-8') as v:v.write(f'{t} {s}\n')

def normals(m):
    # Area-weighted smoothing limited to vertices shared within the original part.
    v=f32(m['verts']); ind=m['tris'].astype('i4')
    out=np.zeros_like(v,dtype='f8')
    for n in range(0,len(ind),380000):
        i=ind[n:n+380000]
        a,b,c=(v[j] for j in i.T)
        ns=np.cross(b-a,c-a)
        for j in range(3):
            out[:,j]+=np.bincount(i.ravel(),np.repeat(ns[:,j],3),minlength=len(out))
    return f32(out/(1.e-12+np.linalg.norm(out,axis=1)[:,None]))

def material(m,who,tag):
    attrs=[]
    for part,accent in tag[m['vert_offsets'][:-1]]:
        value={1:.97,2:.97,3:.53,4:.66,5:.86,6:.82,7:.6,8:.77,9:.65,10:.45,11:.82,12:.57,15:.76}.get(part,.8)
        attrs.append(value if accent not in (1,2) else .9)
    for i,name in enumerate(m['mesh_names']):
        name=name.lower()
        if any(t in name for t in ('lash','brow arch','pupil','ball | iris','iris','brow taper','half smile','nostril','dimple')):attrs[i]=.27
        if 'eye white' in name or 'sclera' in name:attrs[i]=1.03
        if 'nail' in name:attrs[i]=1.02
        if any(k in name for k in ('sclera','corneal','pupil','iris','reflection 0','reflection 1')):attrs[i]=6.
        if 'glove' in name:attrs[i]=.75
        if 'ribbon' in name or 'bow |' in name:attrs[i]=.88
    mat=np.repeat(attrs,np.diff(m['vert_offsets']))
    # Reproduce iris pigment on the solid corneal surface, with the rest-mesh pupil as anchor.
    if who in 'BG':
        for i,n in enumerate(m['mesh_names']):
            if 'orbital cavities' in n:
                a,b=m['vert_offsets'][i:i+2]
                mat[a:b]=11.
            if 'Quiet arc' in n:
                a,b=m['vert_offsets'][i:i+2]
                mat[a:b]=12.
    eye=(mat==6.)
    if eye.any():
        idx=next(i for i,t in enumerate(m['mesh_names']) if 'L · Iris' in t)
        a,b=m['vert_offsets'][idx:idx+2]
        v=m['verts'][a:b]
        x,_,z=(v.max(0)+v.min(0))*.5
        w,_,h=np.ptp(v,0)
        ex,ey,ez=m['verts'][eye].T
        u=(abs(ex)-x)*2./w
        v=(ez-z)*2./h
        r=np.hypot(u,v)
        a=.195-.081*v+.027*np.cos(np.arctan2(v,u)*17.)
        a=np.where(r<.42,.064,a)
        a=np.where((r>.83)&(r<.98),.084,a)
        a=np.where(r>.98,.95,a)
        a=np.where(np.hypot((u*np.sign(ex))+.38,v-.32)<.155,1.24,a)
        a=np.where(np.hypot(u*np.sign(ex)-.26,v+.39)<.085,.86,a)
        mat[eye]=6.+a
    return mat

def viewrot(cam):
    z=-unit(cam[2,:3] if cam[3,3]==1 and not np.any(cam[3,:3]) else cam[3,:3])
    x=unit(np.cross(cam[1,:3],z)); y=unit(np.cross(z,x))
    return np.stack((x,y,z))

bodyvs=source('mesh.vert').replace('in vec3 seatform;','in vec3 normal; in float material; uniform mat3 basis; out vec3 N; flat out float kind;').replace('pos-unseat*seatform','pos').replace('gl_Position=mvp*(b*vec4(p,1.));','''gl_Position=mvp*(b*vec4(p,1.));
    N=basis*mat3(b)*normal;
    kind=material;''')
propvs="""#version 430
in vec3 pos;
in vec3 normal;
in float material;
uniform mat4 mvp;
uniform mat3 basis;
out vec3 N;
flat out float kind;
void main(){
    gl_Position=mvp*vec4(pos,1.);
    N=basis*normal; kind=material;
}
"""
geomfs="""#version 430
in vec3 N;
flat in float kind;
out vec4 geometry;
void main(){
    vec3 n=normalize(N+vec3(0.,0.,1e-7));
    if(n.z<0.)n=-n;
    geometry=vec4(n.xy,kind,1./gl_FragCoord.w);
}
"""

class Figure:
    def __init__(self,ctx,prog,who,m):
        self.prog=prog
        self.who=who
        self.buffers=[]
        def buf(d):
            b=ctx.buffer(np.ascontiguousarray(d))
            self.buffers.append(b)
            return b
        tri=m['tris']
        if who in actors:
            fg=tags(m,who)
            mat=material(m,who,fg)
            attr=[(buf(f32(np.column_stack([m['verts'],normals(m),mat,fg]))),'3f 3f 1f 2f','pos','normal','material','tag'),
                  (buf(np.array(m['ids'],'u1')),'4u1','idx'),(buf(f32(m['weights'])),'4f','wei')]
        else:
            if who=='medal':
                tri=tri[(m['part'][tri[:,0]]!=2)]
                mat=np.where(m['part']==1,3.,2.+m['value']*.75)
            elif who=='paper':mat=np.where(m['part']>=2,8.,7.+m['value']*.75)
            elif who=='pen':mat=np.where(m['part']==1,9.7,9.)
            elif who=='cord':mat=np.full(len(m['verts']),5.)
            else:mat=4.+m['value']*.75
            attr=[(buf(f32(np.column_stack([m['verts'],normals(m),mat]))),'3f 3f 1f','pos','normal','material')]
        self.va=ctx.vertex_array(prog,attr,buf(tri.astype('u4')))
    def draw(self,cam,model,p=None,close=False,cord=None,count=-1):
        u=self.prog
        if cord is not None:
            self.buffers[0].write(f32(np.column_stack([cord['verts'],normals(cord),np.full(len(cord['verts']),5.)])))
        uniform(u,'mvp',cam@model)
        uniform(u,'basis',viewrot(cam)@model[:3,:3])
        if 'orthoDist' in u:uniform(u,'orthoDist',float(2./np.linalg.norm(cam[2,:3])))
        if p:
            uniform(u,'skin',p.skin)
            uniform(u,'mouth',(p.jaw,p.round,p.smile))
            uniform(u,'breeze',getattr(p,'breeze',(0.,0.,0.)))
            uniform(u,'cull',sum(1<<k for k in (1,3,4,7,8,11,12,13,20)) if p.who=='W' else (65535-4-32 if close else 0))
            uniform(u,'lip',143.0 if p.who=='Y' else (143.38 if p.who=='R' else -1.))
        self.va.render(vertices=count*3 if count>=0 else -1)

class Studio:
    def __init__(self,ctx):
        self.ctx=ctx
        self.body=ctx.program(vertex_shader=bodyvs,fragment_shader=geomfs)
        self.prop=ctx.program(vertex_shader=propvs,fragment_shader=geomfs)
        self.models={}
        self.poses=data('edition/poses')
        self.M=data('medallion/final/souvenir')
        self.breezes={}
        self.size=(2880,1620)
        self.geo=ctx.texture(self.size,4,dtype='f4')
        self.geo.filter=gl.NEAREST,gl.NEAREST
        self.geo.repeat_x=self.geo.repeat_y=False
        self.buffer=ctx.framebuffer([self.geo],ctx.depth_renderbuffer(self.size))
        self.canvas=ctx.texture(self.size,4)
        self.canvas.repeat_x=self.canvas.repeat_y=False
        self.paint=ctx.framebuffer([self.canvas])
        self.screen=ctx.simple_framebuffer((1920,1080),components=4)
    def load(self,who,cord=None):
        if who not in self.models:
            assets=dict(paper='pad/fold/sheet',pen='pad/pen')
            model=cord if cord is not None else data(actors.get(who,assets.get(who,'props/'+who)))
            prog=self.body if who in actors else self.prop
            if who in ('W','paper','pen'):
                fragment=geomfs.replace('in vec3 N;', 'uniform float orthoDist; in vec3 N;').replace('1./gl_FragCoord.w','200.+gl_FragCoord.z*orthoDist')
                if who=='W':fragment=fragment.replace('in vec3 N;', 'flat in vec2 code; in vec3 N;').replace('vec3 n=normalize','if(code.x<-.5)discard; vec3 n=normalize')
                prog=self.ctx.program(vertex_shader=bodyvs if who=='W' else propvs,fragment_shader=fragment)
            self.models[who]=Figure(self.ctx,prog,who,model)
        return self.models[who]
    def recorded(self,f,who):
        m=self.poses
        i=np.searchsorted(m[who+'_f'],f)
        def track(k):return m[who+'_'+k][i]
        assert track('f')==f
        p=Pose(who,track('q'),track('l'))
        p.world=track('world').astype(float)
        p.jaw,p.round,p.smile=track('voice')
        if who in 'YR':
            if (f,who) not in self.breezes:
                from cast import sing
                self.breezes[f,who]=sing(f/60.,who).breeze
            p.breeze=self.breezes[f,who]
            p.mic=track('mic').astype(float)
        return p,track('cam').astype(float)
    def reload(self):
        self.light,self.quad=screenprogram(self.ctx,(here/'shade.frag').read_text('utf-8-sig'))
        self.finish,self.down=screenprogram(self.ctx,(here/'resample.frag').read_text('utf-8-sig'))
        import controls
        self.lines=controls.Controls(self.ctx)
    def frame(self,f):
        kid=f>=24900
        writing=f<4000
        close=26012<=f<26080
        self.buffer.use()
        self.buffer.clear(0.,0.,0.,0.,depth=1.)
        self.ctx.enable_only(gl.DEPTH_TEST)
        self.ctx.depth_func='<='
        lineup=[]
        for who in ('W' if writing else ('BG' if kid else 'YR')):
            p,cam=self.recorded(f,who)
            lineup.append((p,cam))
            self.load(who).draw(cam,p.world,p,close)
            if p.mic is not None:self.load('mic').draw(cam,p.world@p.mic)
        assert len(lineup)==1 or np.array_equal(lineup[0][1],lineup[1][1])
        token=None
        if writing:
            m=data('pad/fold/B')
            assert m['show_pen'][f] and m['show_paper'][f]
            self.load('paper').draw(cam,p.world@m['paper'][f],count=int(m['ink_end'][f]))
            token=p.world@m['pen'][f]
            self.load('pen').draw(cam,token)
        if kid:
            m=self.M
            i=f-int(m['start_frame'])
            token=m['medal'][i]
            self.load('medal').draw(cam,token)
            cord=dict(verts=m['cord_verts'][i],tris=m['cord_tris'])
            self.load('cord',cord).draw(cam,np.eye(4),cord=cord)
        self.paint.use()
        self.ctx.enable_only(0)
        self.geo.use(0)
        self.light['geo'].value=0
        focal=float(np.linalg.norm(cam[0,:3]@viewrot(cam)[:2].T)*self.size[0]*.5)
        if writing:focal*=219.
        uniform(self.light,'focal',focal)
        self.quad.render(vertices=3)
        self.lines.draw(lineup,f,token,focal/1.5)
        self.screen.use()
        self.ctx.enable_only(0)
        self.canvas.use(0)
        self.finish['plate'].value=0
        self.down.render(vertices=3)
        return self.screen.read(components=3,alignment=1)

def still(studio,f):
    img=Image.frombytes('RGB',(1920,1080),studio.frame(f)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    path=output/f'rig-{f}.png'
    img.save(path,compress_level=2)
    mark(f'图像 {path} {path.stat().st_size}B 已输出。下一步目测与原片比对。')

def movie(studio,name,a,b):
    dst=output/(name+'.mp4')
    if dst.exists():raise FileExistsError(dst)
    args=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','vflip,scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','4','-preset','fast','-crf','12','-g','30','-movflags','+faststart',str(dst)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as out:
        mark(f'ffmpeg PID={out.pid} [f{a},f{b}) {subprocess.list2cmdline(args)}。日志 {here}/rig.log，运行中勿停。')
        for f in range(a,b):
            out.stdin.write(studio.frame(f))
            if (f-a+1)%60==0:mark(f'{name} 已拍至 f{f}，后续连续至 {b-1}。')
        out.stdin.close()
        if out.wait()!=0:raise RuntimeError(f"Encoding failed for {dst}")
    mark(f'{dst} 完成 {b-a} 帧 {dst.stat().st_size} B。编码器已退。下一步 ffprobe。')

shots=dict(hand=(25990,26117),stage=(22138,22369),pen=(3420,3630),walk=(26117,26278))
output=here/'replay'

def main():
    commands=sys.argv[1:] or ["26049","22315"]
    for command in commands:
        if command not in shots and not any(a<=int(command)<b for a,b in shots.values()):
            raise ValueError(f"Frame {command} is outside the four supported shots")
    output.mkdir(exist_ok=True)
    mark(f'本机 PID={os.getpid()} render/SnowProjector.exe -B -u Extras/rig/inspect_rig.py {commands}。仅复拍到 {output}。')
    ctx=gl.create_standalone_context(require=430)
    try:
        mark(f"GL {ctx.info['GL_RENDERER']} 已就绪。下一步挂载资源。")
        s=Studio(ctx)
        s.reload()
        for command in commands:
            if command in shots:movie(s,'rig-'+command,*shots[command])
            else:still(s,int(command))
    finally:
        ctx.release()
        mark('本次 GL 进程已释放。下一步独立核验文件。')

if __name__=='__main__':main()
