"""The projector. Replays the saved actors through a perspective camera at 60fps."""
from pathlib import Path
from math import sin,cos,pi,radians,exp
import sys,os,argparse,time,subprocess,json
sys.dont_write_bytecode=True
from gallery import GPU,Camera,Stock,program,uniform,look,f32,unit,save,contact,ROOT,log,np,cv2,gl
from coupling import Connection
import crystal
from directions import projection,CUTS,section,ease,START,FRAMES,A
from relay import PAD,LIMIT
def src(p):return (ROOT/p).read_text('utf8')
def anim_program(c):
    shader=src('light.frag')
    shader=shader.replace('uniform float soprano;','''uniform float soprano;
uniform float level;
uniform float macro;
uniform float pair;
uniform float solo;
uniform float burst;
uniform float shut;
uniform vec4 opal;
uniform float warmth;
uniform float cue;
uniform vec3 viewer;''')
    shader=shader.replace('vec3 V=normalize(eye);','vec3 V=normalize(viewer-wp);')
    shader=shader.replace('    if(mode==1) {',src('concert.glsl')+'\n    if(mode==1) {')
    return c.program(vertex_shader=src('actor.vert'),fragment_shader=shader)
def ntex(c,size,kind='f2',linear=True):
    p=c.texture(size,4,dtype=kind)
    p.repeat_x=p.repeat_y=False
    p.filter=(gl.LINEAR,gl.LINEAR) if linear else (gl.NEAREST,gl.NEAREST)
    return p
class Actor:
    def __init__(self,renderer,skin):
        self.g=renderer;ctx=renderer.ctx;self.skin=skin
        v=skin.src.v;self.role=skin.role
        self.m=ctx.buffer(reserve=PAD)
        self.w=ctx.buffer(f32(v[:,:3]),dynamic=True)
        self.n=ctx.buffer(f32(v[:,3:6]),dynamic=True)
        count=len(v)
        d=np.empty((count,7),'f4');d[:,:6]=v[:,6:]
        for j,o in enumerate(skin.src.meta['objects']):d[o['first']:o['stop'],6]=j
        self.attr=ctx.buffer(d)
        self.idx=ctx.buffer(skin.src.f)
        self.pigment=ctx.texture((4,len(skin.src.inks)),4,skin.src.inks,dtype='f4')
        self.pigment.filter=(gl.NEAREST,gl.NEAREST)
        self.vis=ctx.vertex_array(renderer.main,[(self.w,'3f','position'),(self.n,'3f','normal'),
                                             (self.attr,'3f f f f f','paint','pressure','ink','region','objectid')],self.idx)
        self.depth=ctx.vertex_array(renderer.shadow,[(self.w,'3f','position'),(self.attr,'16x f f f','ink','region','objectid')],self.idx)
        self.model=skin.mark.copy()
        self.head=np.eye(4,dtype='f4')
        self.cc=None
        if skin.cc:
            from rebuild import Subdivide
            self.cc=Subdivide(ctx,skin,self.w,self.n)
    def upload(self):
        s=self.skin
        if self.cc:self.cc.run()
        else:
            self.w.write(s.p)
            self.n.write(s.n)
        self.m.write(s.transforms[:LIMIT])
        self.head[:]=s.head
    def send(self,light=False):
        self.pigment.use(0);self.m.bind_to_uniform_block(0)
        if light:
            uniform(self.g.shadow,model=self.model,palette=0)
            self.depth.render()
        else:
            uniform(self.g.main,model=self.model,headInv=self.head,palette=0,soprano=1. if self.role=='R' else .0)
            self.vis.render()
def stage(c,shader):
    array=np.load(ROOT/'hall/House.npz')
    v=array['v'].astype('f4');f=array['f'].astype('u4')
    foot=np.array([[-2800,-4150],[2800,-4150],[2800,2150],[-2800,2150]],'f')
    extra=np.zeros((4,12),'f')
    extra[:,:2]=foot;extra[:,2]=-.03;extra[:,5]=1.;extra[:,11]=6
    b=c.buffer(np.vstack([v,extra]));i=c.buffer(np.vstack([f,np.asarray([[0,1,2],[2,3,0]],'u4')+len(v)]))
    return c.vertex_array(shader,[(b,'3f 3f 3f 3f','point','normal','lacquer','trim')],i),b,i
def lamps(i,cam):
    t=START+i/60.
    def walk(a,b):return ease((t-a)/(b-a))
    def rising(a,b,c,d):return walk(a,b)*(1.-walk(c,d))
    def hit(x,w):return exp(-((t-x)/w)**2)
    # Softboxes on the faces remain physically steady through the refrains.
    chorus=.64*rising(300.44,301.91,305.5,306.82)+.72*rising(312.16,315.,317.19,318.76)
    chorus+=.98*rising(320.08,322.66,331.49,335.6)+.55*rising(338.11,341.,342.61,344.54)
    chorus+=.68*rising(356.,359.,361.,362.2)+.995*rising(366.11,367.47,370.58,373.44)
    chorus+=.77*rising(379.,382.1,385.1,386.87)+.87*rising(387.56,389.87,391.44,394.48)
    # Alternating rose/blue pools. A broad follow spot joins the two singers twice.
    mix=.32+.109*sin((t-295.)*.44)
    mix+=.47*rising(304.62,306.71,308.13,309.7)-.27*rising(309.22,309.97,311.45,312.72)
    mix+=.23*rising(312.,313.,314.,315.12)+.44*rising(320.,322.6,324.39,326.61)
    mix+=.56*rising(337.,338.64,341.8,343.69)-.41*rising(343.79,345.93,349.25,350.59)
    mix+=.76*rising(349.9,351.9,354.26,355.53)+.713*rising(356.,357.41,360.74,362.35)
    mix+=.32*rising(366.13,368.46,371.54,373.3)+.625*rising(375.7,376.95,380.6,384.42)
    mix+=.374*rising(386.61,388.9,391.68,394.68)
    warm=max(.02,min(.99,mix))
    pair=.84*rising(300.33,301.45,305.5,307.47)+.86*rising(318.46,320.61,322.,324.31)
    pair+=.75*rising(330.32,331.51,333.21,335.41)+.59*rising(341.91,343.2,344.4,345.43)
    pair+=.31*rising(355.99,357.59,360.,361.76)+rising(366.02,367.22,371.3,373.85)
    pair+=.847*rising(382.11,383.72,384.34,386.88)+rising(387.27,390.59,391.44,395.46)
    pair+=.61*rising(395.86,397.26,398.06,398.4)
    burst=hit(301.28,.321)+.735*hit(320.46,.5)+.53*hit(331.13,.321)+.392*hit(342.49,.31)
    burst+=.992*hit(366.95,.592)+.77*hit(383.78,.69)+hit(390.57,.643)
    dawn=walk(300.13,301.255)
    shut=walk(398.046,398.487)
    opening=walk(299.65,299.925)
    dim=1.-walk(399.27,401.19)
    intensity=.81+.082*sin(.531*t)+.13*chorus+.13*hit(301.31,.358)+.14*hit(390.61,.576)
    intensity*=.18+.82*walk(299.79,301.22)
    intensity*=1.-.7*walk(395.23,400.31)
    key=unit((-.428+.113*sin(t*.167),-.83,.649+.08*cos(t*.226)))
    return dict(fill=intensity,cue=chorus,warmth=warm,opening=opening,dim=dim,sun=key,
                solo=(warm-.5)*2.,pair=min(1.,pair),burst=burst,dawn=dawn,shut=shut)
class Projector(GPU):
    def __init__(self,sources,width=1280,ss=2,quality=2):
        super().__init__(ns=3072 if quality>=2 else 2048)
        self.main.release();self.shadow.release();self.post.release();self.finish.release()
        c=self.ctx;self.quality=quality
        self.main=anim_program(c)
        self.shadow=program(c,'umbra','key')
        ink=src('pen.frag').replace('outputpixel=vec4(bg,background==2?0.:1.);','outputpixel=vec4(0.);')
        self.finish=c.program(vertex_shader=src('screen.vert'),fragment_shader=ink)
        self.post=c.vertex_array(self.finish,[])
        self.actors=[Actor(self,sources[r]) for r in 'YR']
        self.stage=program(c,'house','house')
        self.hall,self.hb,self.hi=stage(c,self.stage)
        self.w=width;self.h=round(width/A);self.ss=ss
        self.base=(self.w,self.h)
        self.target((self.w*ss,self.h*ss))
        self.result.filter=(gl.LINEAR,gl.LINEAR);self.result.repeat_x=False;self.result.repeat_y=False
        self.info.filter=(gl.NEAREST,gl.NEAREST)
        for name,frag in [('shafts','haze'),('mix','combine'),('glow','soften'),('grade','print')]:
            p=program(c,'screen',frag)
            setattr(self,name,p);setattr(self,'quad_'+name,c.vertex_array(p,[]))
        self.bg=ntex(c,self.base)
        self.d=c.depth_renderbuffer(self.base)
        self.bgf=c.framebuffer([self.bg],self.d)
        self.mist=ntex(c,self.base)
        self.mistf=c.framebuffer([self.mist])
        self.img=ntex(c,self.base)
        self.imgf=c.framebuffer([self.img])
        self.bloom=[]
        for div in (3,8):
            dim=(max(16,self.w//div),max(16,self.h//div))
            a,b=ntex(c,dim),ntex(c,dim)
            self.bloom.append((dim,c.framebuffer([a]),a,c.framebuffer([b]),b))
        self.prism=program(c,'gem','gem')
        self.prismbuf=c.buffer(crystal.gem()[-1])
        self.cutglass=c.vertex_array(self.prism,[(self.prismbuf,'3f 3f f','p','n','tint')])
        self.after=program(c,'screen','afterglow')
        self.refraction=c.vertex_array(self.after,[])
        self.confetti=program(c,'snow','snow')
        self.flakes=c.vertex_array(self.confetti,[])
        self.srgb=ntex(c,self.base,'f1')
        self.done=c.framebuffer([self.srgb])
    def upload(self):
        for actor in self.actors:actor.upload()
    def plate(self,cm,view,light):
        t=cm['i']/60.
        c=self.ctx;c.enable_only(gl.DEPTH_TEST);c.depth_func='<'
        self.bgf.use();self.bgf.clear(.024,.035,.082,4500.,depth=1.)
        for shader in (self.stage,self.shafts,self.mix,self.grade,self.main):
            uniform(shader,pair=light['pair'],burst=light['burst'],dawn=light['dawn'],shut=light['shut'],solo=light['solo'])
        uniform(self.stage,view=view,viewer=cm['eye'],normalCamera=cm['normal'],clock=t,chorus=light['cue'],focus=float(cm['distance']),fill=light['fill'],frost=.64)
        self.hall.render()
        c.enable_only(gl.NOTHING)
        self.mistf.use();self.bg.use(0)
        uniform(self.shafts,sheet=0,focus=cm['distance'],height=cm['height'],iris=1.035,time=t,O=cm['eye'],front=cm['normal'],
                right=cm['right'],up=cm['up'],fov=cm['height']/cm['distance'],fill=light['fill'],chorus=light['cue'],warmth=light['warmth'])
        self.quad_shafts.render(vertices=3)
    def foreground(self,cm,view,light):
        ctx=self.ctx
        ctx.enable_only(gl.DEPTH_TEST);ctx.depth_func='<'
        h=cm['height'];sun=light['sun']
        span=max(73.,h*1.56)
        if cm['subject']=='B':span=max(138.7,span)
        shift=look(cm['aim'],sun,span,span,depth=430.)
        self.shfbo.use();self.shfbo.clear(depth=1.)
        uniform(self.shadow,shadow=shift)
        for actor in self.actors:actor.send(True)
        self.picture.use();self.picture.clear(0.,0.,0.,0.,depth=1.)
        self.shadowTex.use(1)
        jew=cm.get('jewel')
        stone=(0.,0.,200.,0.) if jew is None else (*jew[:3],jew[12])
        uniform(self.main,macro=1.-ease((h-27.)/3.2),opal=stone)
        uniform(self.main,lens=view,shadow=shift,shadowmap=1,sun=sun,eye=cm['normal'],viewer=cm['eye'],
                level=light['fill'],warmth=light['warmth'],cue=light['cue'],
                bias=(.027+span/self.dim*.83)/430.,unit=1./self.dim,aim=cm['aim'],mode=0,shade=.80)
        for actor in self.actors:actor.send()
        jew=cm.get('jewel')
        if jew is not None and jew[12]>.005:
            uniform(self.prism,view=view,pose=jew[3:12].reshape(3,3).T,centre=jew[:3],radius=jew[12],aim=cm['aim'],eye=cm['normal'],
                    observer=cm['eye'],lift=jew[13],temperature=jew[15],clock=cm['i']/60.)
            self.cutglass.render()
        ctx.enable_only(gl.NOTHING)
        self.out.use()
        self.color.use(2);self.line.use(3);self.info.use(4)
        pen=max(.673,(self.h/840.)**.72*.0687*840./(h**.827*31**.173))
        uniform(self.finish,color=2,flags=3,data=4,pixels=pen*self.ss,scale=h/(self.h*self.ss),background=2,mode=0,paper=(.979,.971,.966),width=.917)
        self.post.render(vertices=3)
    def compose(self,cm,light):
        self.imgf.use()
        self.result.use(0);self.mist.use(1);self.info.use(2)
        uniform(self.mix,art=0,set=1,info=2,height=cm['height'],focus=cm['distance'],seconds=cm['i']/60.,brightness=light['fill'],fade=1.,warmth=light['warmth'],chorus=light['cue'],
                target=self.base,viewer=cm['eye'],forward=cm['normal'],right=cm['right'],up=cm['up'],rate=self.ss)
        self.quad_mix.render(vertices=3)
    def snow(self,cm,view,light):
        i=cm['i'];t=i/60.
        show=(.29+.69*ease((t-1.)/5.2))*(1.-.23*ease((t-32.)/12.2))
        show*=.89+.11*sin(t*.49)+.1*light['cue']
        macro=1. if CUTS[cm['cut']].label not in ('指先','願う')else .38
        c=self.ctx
        c.enable_only(gl.BLEND);c.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        self.imgf.use()
        self.result.use(0);self.info.use(1);self.mist.use(2)
        uniform(self.confetti,view=view,resolution=self.base,frameTime=t,
                distanceToEye=cm['distance'],height=cm['height'],cue=light['cue'],force=light['fill'],wind=sin(t*.33),
                density=.897,eye=cm['eye'],normal=cm['normal'],art=0,info=1,screen=2,sparse=show*macro)
        self.flakes.render(vertices=5616*6)
        jew=cm.get('jewel')
        if jew is not None and (jew[12]>.005 or .001<jew[14]<.999):
            pos=view@np.r_[jew[:3],1.]
            uv=pos[:2]/pos[3]*.5+.5
            if pos[3]>1. and min(uv)>-.65 and max(uv)<1.65:
                c.blend_func=gl.ONE,gl.ONE
                uniform(self.after,screen=self.base,plate=0,info=1,focus=cm['distance'],origin=(*uv,pos[3]),radius=jew[12],
                        cm=cm['height']*pos[3]/cm['distance'],intensity=jew[13],clock=t,melt=jew[14],tint=jew[15],
                        aperture=.95+.39*ease((cm['height']-32.)/60.))
                self.refraction.render(vertices=3)
        c.enable_only(gl.NOTHING)
    def glowpass(self,cm,light):
        glare=self.img
        for j,(size,dest,inter,out,blit) in enumerate(self.bloom):
            dest.use();glare.use(0)
            r=1.17 if j==0 else 2.16
            uniform(self.glow,source=0,axis=(r/size[0],.0),size=size,cut=1.-j)
            self.quad_glow.render(vertices=3)
            out.use();inter.use(0)
            uniform(self.glow,source=0,axis=(.0,r/size[1]),size=size,cut=.0)
            self.quad_glow.render(vertices=3)
            glare=blit
        self.done.use()
        self.img.use(1);self.bloom[0][-1].use(2);self.bloom[1][-1].use(3)
        uniform(self.grade,scene=1,bloom=2,wide=3,clock=cm['i']/60.,size=self.base,cue=light['cue'],warmth=light['warmth'],force=light['fill'],opening=light['opening'],dim=light['dim'])
        self.quad_grade.render(vertices=3)
    def render(self,cm):
        view=projection(cm,self.w/self.h)
        light=lamps(cm['i'],cm)
        self.plate(cm,view,light)
        self.foreground(cm,view,light)
        self.compose(cm,light)
        self.snow(cm,view,light)
        self.glowpass(cm,light)
        return self.done.read(components=4,alignment=1)
    def still(self,raw):
        p=np.frombuffer(raw,dtype='u1').reshape(self.h,self.w,4)[::-1]
        return cv2.cvtColor(p,cv2.COLOR_RGBA2BGR)
def frames(args):
    todo=[]
    for word in args:
        if word in ('all','centers'):
            for c in CUTS:
                for a in ([.075,.5,.915]if word=='all'else [.515]):todo.append(c.i+round((c.last-c.i-1)*a))
        elif word.startswith('s'):
            todo.append(round((float(word[1:])-START)*60))
        elif '..'in word:
            x,y,*z=map(int,word.split('..'));todo.extend(range(x,y,z[0]if z else 1))
        else:todo.append(int(word))
    assert todo and min(todo)>=0 and max(todo)<FRAMES
    return todo
def showcase(o):
    folder=ROOT/'proof'/o.result;folder.mkdir(parents=True,exist_ok=True)
    todo=frames(o.frames)
    with Connection(o.tag,todo[0],o.threads,fast=not o.regular)as link:
        render=Projector(link.sources,o.width,o.ss,o.quality)
        tick=time.perf_counter();events=[]
        link.ask(todo[0])
        for k,i in enumerate(todo):
            cm,evt=link.wait()
            render.upload()
            if k+1<len(todo):link.ask(todo[k+1])
            raw=render.render(cm);name=folder/('%04d.png'%i)
            image=render.still(raw);save(name,image)
            events.append(evt)
            if k%24==0:log('Still',name,'shot',cm['cut']+1,'elapsed',round(time.perf_counter()-tick,3))
        span=time.perf_counter()-tick
        log('Proof',folder,len(todo),'fps',round(len(todo)/span,3),'ms mean',round(1000*np.mean([e['total']for e in events]),3),'max camera error',np.max([e['error']for e in events],axis=0).round(6).tolist())
        (folder/'index.json').write_text(json.dumps(events,indent=1),'utf8')
def parse():
    p=argparse.ArgumentParser()
    p.add_argument('tag');p.add_argument('result')
    p.add_argument('frames',nargs='+')
    p.add_argument('--regular',action='store_true')
    p.add_argument('--width',type=int,default=1024);p.add_argument('--ss',type=int,default=2)
    p.add_argument('--threads',type=int,default=6);p.add_argument('--quality',type=int,default=2)
    return p.parse_args()
if __name__=='__main__':showcase(parse())
