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
from math import sin,cos,radians
import numpy as np
import cv2,json,time,tempfile,moderngl as gl,argparse
CACHE=Path(tempfile.gettempdir())/'PowderStudio/atelier/mesh'
cv2.setNumThreads(1)
def unit(x):
    q=np.asarray(x,'f4')
    return q/np.linalg.norm(q)
def clip(x):
    return np.clip(x,0.,1.)
def f32(x):
    return np.ascontiguousarray(x,dtype='f4')
def program(ctx,vert,frag):
    return ctx.program(vertex_shader=(ROOT/(vert+'.vert')).read_text('utf8'),fragment_shader=(ROOT/(frag+'.frag')).read_text('utf8'))
def look(aim,direction,w,h,depth=320.):
    t=np.asarray(aim)
    facing=unit(direction)
    right=unit(np.cross((0.,0.,1.),facing))
    up=unit(np.cross(facing,right))
    m=np.eye(4,dtype='f4')
    m[:3,:3]=f32([right*2./w,up*2./h,-facing*2./depth])
    m[:3,3]=-m[:3,:3]@t
    return m
def vector(angle,elevation=0):
    a=radians(angle);e=radians(elevation)
    return f32([sin(a)*cos(e),-cos(a)*cos(e),sin(e)])
def uniform(program,**kw):
    for n,v in kw.items():
        if n not in program:continue
        if isinstance(v,np.ndarray):
            if v.ndim>1:program[n].write(f32(v.T));continue
            else:v=tuple(float(i)for i in v)
        program[n].value=v
def pigment(pal):
    ids=dict(skin=1,hair=2,ink=3,metal=4,jewel=5,satin=6,cloth=7,shoe=8,mouth=9,iris=10,white=11,glow=3,cheek=9,shade=9)
    colors=[]
    for m in pal:
        tag=m['tone'];i=ids[tag]
        dark=f32([.579,.535,.619]) if i!=1 else f32([.831,.585,.55])
        col=f32(m['base'])
        line=np.array([.026,.016,.033])+col*.094
        w={1:.933,2:1.06,3:0.,4:.86,5:.76,6:.928,7:.857,8:.943,9:0.,10:0.}.get(i,.9)
        colors.append([list(col)+[i],list(m.get('shadow',col*dark))+[0.],
                       list(m.get('shine',col+(1.-col)*.774))+[0.],
                       list(m.get('line',line))+[w]])
    return f32(colors)
class Stock:
    def __init__(self,file):
        with np.load(file,allow_pickle=False)as inp:
            self.meta=json.loads(str(inp['metadata']))
            self.v=inp['v'];self.f=inp['f']
        self.inks=pigment(self.meta['materials'])
        self.name=file.stem
class Camera:
    def __init__(self,p=(0.,0.,149.6),height=29.,angle=0.,roll=None,elev=0.,sun=(-.438,-.792,.564),line=1.,mode=0,bg=0,shade=1.,model=None):
        self.pos=f32(p);self.height=height;self.angle=angle;self.roll=roll;self.elev=elev
        self.light=unit(sun);self.ink=line;self.mode=mode;self.bg=bg;self.shade=shade
        self.model=np.eye(4,dtype='f4')if model is None else model
class GPU:
    def __init__(self,ns=3072):
        self.ctx=c=gl.create_standalone_context(require=430)
        log('GPU',c.info.get('GL_RENDERER',''),c.version_code)
        self.main=program(c,'lens','light')
        self.shadow=program(c,'key','key')
        self.finish=program(c,'screen','pen')
        self.post=c.vertex_array(self.finish,[])
        self.names=[];self.last=None
        self.shadowTex=c.depth_texture((ns,ns))
        self.shadowTex.compare_func=''
        self.shadowTex.repeat_x=self.shadowTex.repeat_y=False
        self.shadowTex.filter=(gl.NEAREST,gl.NEAREST)
        self.shfbo=c.framebuffer(depth_attachment=self.shadowTex)
        self.dim=ns;self.tiles=None;self.uploaded=[]
    def load(self,stock):
        self.release()
        c=self.ctx
        big=c.buffer(stock.v.tobytes())
        ix=c.buffer(stock.f.tobytes())
        pal=c.texture((4,len(stock.inks)),4,stock.inks.tobytes(),dtype='f4')
        pal.filter=(gl.NEAREST,gl.NEAREST)
        self.obj=c.vertex_array(self.main,[(big,'3f 3f 3f f f f','position','normal','paint','pressure','ink','region')],ix)
        self.src=c.vertex_array(self.shadow,[(big,'3f 28x f f','position','ink','region')],ix)
        self.buffer=big;self.pal=pal
        self.role=stock.meta['role']
        self.invhead=f32(np.linalg.inv(stock.meta.get('head',np.eye(4))))
        self.uploaded=[big,ix,pal,self.obj,self.src];self.last=None
        # When evaluating the unposed sculpt turntable, use exactly the
        # profile dimensions of the corresponding editable corrective.
        self.port=None
        rec=next((p for p in stock.meta['objects'] if p['name']==self.role+'.Face.Oval'),None)
        if rec and stock.meta.get('auto_profile',True):
            from variation import displacement
            a,b=rec['first'],rec['stop']
            base=stock.v[a:b].copy()
            self.port=(a,base,displacement(self.role,base[:,:3]))
        self.profile_value=.0
    def correct(self,s):
        if self.port is None:return
        from variation import amplitude
        k=amplitude(s.angle)
        if abs(k-self.profile_value)<1.e-5:return
        a,base,d=self.port
        vertex=base.copy()
        vertex[:,:3]+=abs(k)*d[int(k>=0.)]
        self.buffer.write(vertex.tobytes(),offset=base.itemsize*base.shape[1]*a)
        self.profile_value=k
        self.last=None
    def release(self):
        for resource in self.uploaded[::-1]:resource.release()
        self.uploaded=[]
    def target(self,size):
        c=self.ctx
        if self.tiles==size:return
        if self.tiles:
            for r in self.fb:self.reclaim(r)
        self.tiles=size
        self.color=c.texture(size,4,dtype='f2')
        self.line=c.texture(size,4,dtype='f2')
        self.info=c.texture(size,4,dtype='f2')
        self.depth=c.depth_renderbuffer(size)
        self.picture=c.framebuffer([self.color,self.line,self.info],self.depth)
        self.result=c.texture(size,4,dtype='f1')
        self.out=c.framebuffer(self.result)
        self.fb=[self.out,self.picture,self.result,self.color,self.line,self.info,self.depth]
    def reclaim(self,x):
        x.release()
    def show(self,camera,width=720,height=720,ss=2,rgba=False):
        s=camera
        w,h=width*ss,height*ss
        self.target((w,h))
        ctx=self.ctx
        self.correct(s)
        self.pal.use(0)
        ctx.enable_only(gl.DEPTH_TEST)
        ctx.depth_func='<'
        lightSize=max(44.,s.height*1.134)
        shadow=look(s.pos,s.light,lightSize,lightSize)
        lightID=(shadow.tobytes(),s.model.tobytes())
        if lightID!=self.last:
            self.shfbo.use();self.shfbo.clear(depth=1.)
            uniform(self.shadow,shadow=shadow,model=s.model,palette=0)
            self.src.render()
            self.last=lightID
        self.picture.use();self.picture.clear(0.,0.,0.,0.,depth=1.)
        self.shadowTex.use(1)
        eye=vector(s.angle,s.elev)
        lens=look(s.pos,eye,s.height*width/height,s.height)
        if s.roll:
            a=radians(s.roll)
            A=np.eye(4,dtype='f4')
            A[:2,:2]=np.array([[cos(a),-sin(a)*h/w],[sin(a)*w/h,cos(a)]])
            lens=A@lens
        uniform(self.main,lens=lens,shadow=shadow,model=s.model,headInv=self.invhead,palette=0,shadowmap=1,sun=s.light,eye=eye,
                bias=(.018+lightSize/self.dim*.94)/320.,unit=1./self.dim,aim=s.pos,mode=s.mode,shade=s.shade,soprano=1. if self.role=='R' else 0.)
        self.obj.render()
        ctx.enable_only(gl.NOTHING)
        self.out.use()
        self.color.use(2);self.line.use(3);self.info.use(4)
        pen=(height/840.)**.72*.0617*840./(s.height**.827*31**.173)
        pen=max(.65,pen)
        uniform(self.finish,color=2,flags=3,data=4,pixels=pen*ss*s.ink,scale=s.height/h,background=s.bg,mode=s.mode,
                paper=(.979,.971,.966),width=.925 if s.ink>0 else .0)
        self.post.render(vertices=3)
        a=np.frombuffer(self.out.read(components=4,alignment=1),dtype='u1').reshape(h,w,4)[::-1]
        a=cv2.cvtColor(a,cv2.COLOR_RGBA2BGRA if rgba else cv2.COLOR_RGBA2BGR)
        if ss>1:a=cv2.resize(a,(width,height),interpolation=cv2.INTER_AREA)
        return a
def save(file,p):
    file=Path(file)
    file.parent.mkdir(exist_ok=True,parents=True)
    if not cv2.imwrite(str(file),p,[cv2.IMWRITE_PNG_COMPRESSION,3] if file.suffix.lower()=='.png' else [cv2.IMWRITE_JPEG_QUALITY,96]):raise IOError(file)
    return file
def contact(f,rows):
    return save(f,np.concatenate([np.concatenate(r,axis=1)for r in rows],axis=0))
def preview():
    parser=argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('result')
    parser.add_argument('--parts',default='face,body')
    parser.add_argument('--role',default='YR')
    parser.add_argument('--ss',type=int,default=2)
    parser.add_argument('--line',type=float,default=1.)
    parser.add_argument('--shade',type=float,default=1.)
    parser.add_argument('--mode',type=int,default=0)
    o=parser.parse_args()
    start=time.perf_counter()
    gpu=GPU()
    parts=o.parts.split(',')
    log('Proof',sys.argv)
    for role in o.role:
        src=Stock(CACHE/(o.tag+'-'+role+'.npz'))
        gpu.load(src)
        path=ROOT/'proof'/o.result
        path.mkdir(exist_ok=True,parents=True)
        def take(angle,p,height,w,h,**kw):
            shot=Camera(p,height,angle,line=o.line,shade=o.shade,mode=o.mode,**kw)
            return gpu.show(shot,w,h,o.ss)
        if 'face'in parts:
            shots=[]
            for j,ang in enumerate((0,34,62,89,-41,166)):
                im=take(ang,(0,0,149.51),31.,644,690)
                save(path/(role+f'-head{j}.png'),im)
                shots.append(cv2.resize(im,(368,394),interpolation=cv2.INTER_AREA))
            contact(path/(role+'-sides.jpg'),[shots[:3],shots[3:]])
        if 'body'in parts:
            views=[take(a,(0,.5,82.5),172.84,434,1062)for a in (0,36,90,180)]
            contact(path/(role+'-body.png'),[views])
        if 'plate'in parts:
            q=[take(a,(0,0.,119.5),46.57,682,658)for a in (0,-34,-78,-176)]
            contact(path/(role+'-bodice.jpg'),[q[:2],q[2:]])
        if 'live'in parts:
            save(path/(role+'-live.png'),take(-16 if role=='R' else 23,(0.,-.06,140.62),52.975,1080,1360,bg=1,elev=2.65))
        log('Proof saved',path,role,'elapsed',round(time.perf_counter()-start,3))
if __name__=='__main__':preview()
