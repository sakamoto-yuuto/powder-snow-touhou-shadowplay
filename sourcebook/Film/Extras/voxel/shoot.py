"""Touya / From 4 mm voxels to the silhouette. Run from this directory."""
from pathlib import Path
import sys, os, time, subprocess, argparse
sys.dont_write_bytecode=True
from geometry import core, gpu, field, surf_model, gl, np, HERE
from core import mix, play, step, Rz, Rx, Pose, camera
from gpu import uniform
from math import sin, pi

SEQ=(0,56,122,169,223,298,368,479)
FPS=60
FRAMES=480
TEX='''#version 430
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);
}'''
PAINT='''#version 430
flat in vec3 pigment;
out vec4 col;
void main(){col=vec4(pigment,1.);}
'''
def read(n):return (HERE/n).read_text('utf-8-sig')

def frame(t):
    az,pitch,height,x=play(t,
        (0., -91., 7.2,95.,.563),
        (1.35,-64.,5.1,84.,.563),
        (2.2,-42.,3.5,73.,.57),
        (3.35,-14.,2.,63.,.582),
        (4.56,18.,1.0,54.,.593),
        (5.73,55.,-.25,46.,.604),
        (6.86,83.,-.93,42.8,.61),
        (7.99,89.5,-1.,41.5,.615))
    target=179.-height*.436
    # Source film pose and mono film camera use centimetres, Z upward.
    pose=Pose('T')
    if t>3.82:
        m=core.data('walk/idle')
        f=(t-3.82)*FPS
        j=int(f)
        q=core.qmix(m['q'][j],m['q'][j+1],f-j)
        loc=mix(m['loc'][j],m['loc'][j+1],f-j)
        mv=Pose('T',q,loc)
        mv.add(5,-7.8+step(5.55,7.82,t)*6.2)
        mv.refresh()
        pose.blend(mv,step(3.82,5.98,t))
    z=pose.pt(5,(0.,0.,177.))
    target+=.62*(z[2]-177.)
    y=z[1]*.68
    view=(Rz(az)@Rx(90.+pitch)).T
    mv=camera((0.,y,target),az,pitch,height*16/9,(x,.5),height*3.86,near=8.,far=980.)
    return mv,view,pose,height

class Studio:
    def __init__(self,width,ss,shutter):
        ctx=self.ctx=gl.create_standalone_context(require=430)
        print('studio',os.getpid(),ctx.info['GL_RENDERER'],width,'ss',ss,flush=True)
        self.resolution=width,width*9//16
        self.shutter=shutter
        size=tuple(q*ss for q in self.resolution)
        data,cube=field()
        data2=surf_model(ctx)
        self.p=ctx.program(vertex_shader=read('field.vert'),fragment_shader=PAINT)
        self.va=ctx.vertex_array(self.p,[
            (ctx.buffer(cube),'3f 3f','vertex','face'),
            (ctx.buffer(data),'3f 3f 1f 3f 4f /i','origin','macro','label','motion','fate')])
        self.count=len(data)
        self.pb=ctx.program(vertex_shader=read('surface.vert'),fragment_shader=read('surface.frag'))
        self.pb['height'].value=float(size[1])
        self.vb=ctx.vertex_array(self.pb,[(ctx.buffer(data2),'3f 3f 1f 3f 4f 4f 3f 3f',
                      'position','normal','ao','tags','idx','weights','bary','loops')])
        self.pc=ctx.program(vertex_shader=TEX,fragment_shader=read('finish.frag'))
        self.vc=ctx.vertex_array(self.pc,[])
        self.pc['field'].value=0;self.pc['sculpt'].value=1
        self.pc['ss'].value=ss;self.pc['resolution'].value=self.resolution
        depth=ctx.depth_renderbuffer(size)
        def target():
            x=ctx.texture(size,4)
            x.filter=(gl.NEAREST,gl.NEAREST)
            return ctx.framebuffer([x],depth)
        self.raw=target();self.surface=target()
        self.raw.use();self.raw.clear();self.surface.use();self.surface.clear()
        self.image=ctx.framebuffer([ctx.texture(self.resolution,4,dtype='f4')])
        ctx.blend_func=(gl.ONE,gl.ONE)
    def subframe(self,f,weight,lens):
        c=self.ctx
        t=f/FPS
        mv,view,pose,height=frame(t)
        if t<1.91:
            # Off-axis thin lens. Samples converge at the target distance.
            aperture=2.66*(1.-step(.64,1.91,t))
            shift=aperture*np.asarray(lens)*2./(height*np.array([16./9.,1.]))
            mv[:2,:]+=shift[:,None]*mv[3:4,:]
            mv[:2,3]-=shift*(height*3.86)
        c.enable_only(gl.DEPTH_TEST | gl.CULL_FACE)
        if t<3.95:
            self.raw.use();self.raw.clear()
            uniform(self.p,'mvp',mv);uniform(self.p,'view',view);uniform(self.p,'t',t)
            self.va.render(instances=self.count)
        if t>2.19:
            self.surface.use();self.surface.clear()
            uniform(self.pb,'mvp',mv);uniform(self.pb,'view',view);uniform(self.pb,'t',t)
            uniform(self.pb,'skin',pose.skin)
            self.vb.render()
        c.enable_only(gl.BLEND)
        self.image.use()
        uniform(self.pc,'weight',weight)
        self.raw.color_attachments[0].use(0)
        self.surface.color_attachments[0].use(1)
        uniform(self.pc,'t',t)
        self.vc.render(vertices=3)
    def at(self,f):
        self.image.use();self.image.clear()
        taps=self.shutter
        if f>121:taps=1+(taps-1)//3
        if f>419:taps=1+(taps-1)//2
        exposure=.47 if f<125 else .37
        for j in range(taps):
            df=((j+.5)/taps-.5)*exposure
            radius=(((j*7)%taps+.5)/taps)**.5 if taps>1 else 0.
            angle=j*pi*(3.-5**.5)
            lens=(radius*sin(angle+.5*pi),radius*sin(angle))
            self.subframe(float(f)+df,1./taps,lens)
        return self.image.read(components=4,alignment=1,dtype='f1')

def run():
    p=argparse.ArgumentParser()
    p.add_argument('--size',type=int,default=1920)
    p.add_argument('--ss',type=int,default=2)
    p.add_argument('--shutter',type=int,default=1,help='Temporal samples for moving field')
    p.add_argument('--frames',type=int,nargs='+',default=SEQ)
    p.add_argument('--out',default='proof.png')
    p.add_argument('--cols',type=int,default=4)
    p.add_argument('--width',type=int,default=640)
    p.add_argument('--render',action='store_true')
    args=p.parse_args()
    assert args.size%16==0 and args.ss in [1,2,3]
    assert args.shutter>=1
    studio=Studio(args.size,args.ss,args.shutter)
    w,h=studio.resolution
    frames=range(FRAMES) if args.render else args.frames
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-threads','2','-filter_threads','2',
         '-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r','60','-i','-','-an']
    if args.render:
        cmd+=['-vf','vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
              '-c:v','libx264','-threads','3','-preset','medium','-crf','13',
              '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
              '-movflags','+faststart','-g','120','-x264-params','bframes=3:aq-mode=3']
    else:
        rows=(len(frames)+args.cols-1)//args.cols
        cmd+=['-vf',f'vflip,scale={args.width}:-1:flags=lanczos,tile={args.cols}x{rows}:nb_frames={len(frames)},format=rgb24','-frames:v','1','-threads','2','-update','1']
    cmd+=[str(HERE/args.out)]
    print('command',subprocess.list2cmdline(cmd),flush=True)
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    print('ffmpeg',proc.pid,flush=True)
    start=time.monotonic()
    try:
        for i,f in enumerate(frames):
            proc.stdin.write(studio.at(f))
            if i%30==0 or i+1==len(frames):
                print(f'{i+1}/{len(frames)} frame {f} elapsed {time.monotonic()-start:.2f}s',flush=True)
    finally:
        proc.stdin.close()
        code=proc.wait()
    if code:raise SystemExit(code)
    print('complete',args.out,round(time.monotonic()-start,2),flush=True)

if __name__=='__main__':run()
