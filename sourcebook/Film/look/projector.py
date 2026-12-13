"""Plate compositing, lighting and the original typographic overlays. All uv are screen normalized."""
from cast import *
from fixtures import *
from portal import playportal
import skia as sk, winter, snowtype as typeart
from contextlib import contextmanager

def native(g):
    dest=g.ctx.texture(g.size,4)
    dest.repeat_x=dest.repeat_y=False
    pixels=np.zeros((g.h,g.w,4),dtype='u1')
    return (dest,pixels)
def page(g,name,fn):
    if not hasattr(g,'artboards'):g.artboards={}
    if name not in g.artboards:g.artboards[name]=native(g)
    dest,pixels=g.artboards[name]
    c=sk.Canvas(pixels,colorType=sk.ColorType.kRGBA_8888_ColorType)
    c.clear(0)
    c.scale(g.w/1920,g.h/1080)
    fn(c)
    dest.write(pixels)
    return dest
def canvasmat(quad):
    a=[];b=[]
    for (x,y),(u,v) in zip(arr(quad)/[1920,1080],[(0,0),(1,0),(1,1),(0,1)]):
        a.extend([[x,y,1.,0.,0.,0.,-u*x,-u*y],[0.,0.,0.,x,y,1.,-v*x,-v*y]])
        b.extend([u,v])
    return np.append(np.linalg.solve(arr(a),arr(b)),1.).reshape(3,3)
def mflip(cam):
    c=cam.copy();c[0]*=-1;return c
def shiftcam(cam,offset):
    c=cam.copy();c[0]+=offset[0]*2*c[3];c[1]-=offset[1]*2*c[3];return c
def refl(z=0,tilt=0.):
    m=eye();m[2,2]=-1;m[2,3]=2*z;m[0,2]=tilt;return m
def casting(x,y,z=0):
    m=eye();m[:3,2]=[x,y,.0001];m[:3,3]=[-x*z,-y*z,z]
    return m
def eyed(eye_,focus,width,xy=(.5,.5),up=(0,0,1),near=.5):
    z=unit(arr(eye_)-arr(focus));x=unit(np.cross(up,z));y=unit(np.cross(z,x))
    return framecam(np.stack([x,y,z],axis=1),arr(focus),width,xy,float(np.linalg.norm(arr(eye_)-arr(focus))),near)
def timevars(g,t,u):
    return dict(t=float(t),u=float(u),energy=sound(t),kick=sound(t,'kick'),phase=beat(t),px=(1./g.w,1./g.h))
@contextmanager
def extra(g):
    rec=getattr(g,'record',None);g.record=None
    try:yield
    finally:g.record=rec
def plate(g,name,tx,dest,t,u,args):
    d=timevars(g,t,u)
    d.update(args)
    return g.plate(name,tx,dest,**d)
class Unit:
    def __init__(self,g,k,f,branch=0):
        self.g=g;self.k=k;self.n=k.name
        self.f=f;self.t=t=f/60;self.s=t-k.a
        self.u=clamp((f-k.start)/max(1,k.duration-1))
        self.v=ease(self.u);self.a=arc(self.u);self.z=swing(self.u)
        self.id=0;self.key=branch;self.amp=sound(t);self.phase=beat(t)
    def tmp(self):
        self.id+=1
        if self.id>28:raise RuntimeError('Too many plates')
        return 'f'+str(self.id)
    def scene(self,name,m,**vals):
        return plate(self.g,name,m,self.tmp(),self.t,self.u,vals)
    def raw(self,fn):
        g=self.g;g.begin();fn(g);return g.end(self.tmp())
    def actor(self,p,cam,trim=.82,mic=True):
        if p.mic is not None and mic:
            return self.raw(lambda g:stageperson(g,p,self.t,cam,trim))
        return self.raw(lambda g:g.draw(p,cam,trim))
    def keys(self,p,cam,hide=0,boom=True):
        return self.raw(lambda g:pianist(g,p,self.t,cam,True,boom,hide))
    def house(self,cam,hide=0):
        return self.raw(lambda g:g.objdraw('theatre',cam,self.t,hide=hide))
    def sky(self,code=0,base=1.,at=(.5,.5),args=(0,0,0,0),flip=0.,size=1.,pan=0.,rot=0.,drape=0.,arch=None,city=None,feed=None,panel=None,gel=1.,veil=0.,trim=(0,0,0,0),alpha=1.):
        return self.scene('sky',dict(city=city,house=arch,feed=feed),code=code,paper=float(base),focus=at,args=args,reversal=float(flip),scale=float(size),
             pan=float(pan),rot=float(rot),curtain=float(drape),panel=np.eye(3) if panel is None else panel,gel=float(gel),veil=float(veil),trim=trim,alpha=float(alpha))
    def art(self,name,pan=0.,zoom=1.,prog=None,flip=0.,feed=None,veil=0.,trim=(0,0,0,0),glass=0.,base=1):
        u=self.u if prog is None else prog
        tex=page(self.g,'art',lambda c:winter.draw(c,name,u,self.t,pan,zoom))
        panel=canvasmat(winter.screen_quad(name,u,pan,zoom)) if feed is not None else None
        return self.sky(1,base=base,city=tex,flip=flip,pan=pan,feed=feed,panel=panel,args=(1 if feed is not None else 0,glass,0,0),veil=veil,trim=trim)
    def ink(self,bg,mask,w=0.,e=1.42,d=.51,o=1.,mode=0,sub=0.,inner=None,mix=1.,crop=(0,0,0,0),eff=(0,0,0,0),shift=(0,0),tint=0.,line=.07,rim=.46,sweep=0.):
        if inner is not None:mode=1
        return self.scene('ink',dict(under=bg,mask=mask,inside=inner),light=float(w),edge=float(e),detail=float(d),mode=mode,
            offset=shift,opacity=float(o),crop=crop,eff=eff,sub=float(sub),overlay=float(mix),tint=float(tint),outline=float(rim),glint=float(line),streak=float(sweep))
    def fx(self,img,snow=0.,style=0,prop=(.5,.5,0.,0.),wind=.28,speed=1.,light=(.5,.5,0.,0.),ripple=(0.,0.,0.,0.),flare=0.,reverse=0.,fade=0.,frame=(0.,0.,0.,0.),frost=0.,powder=0.,vignette=0.):
        return self.scene('light',dict(film=img),style=style,sw=float(snow),wind=float(wind),velocity=float(speed),prop=prop,lamp=light,mist=ripple,shimmer=float(flare),
                 reverse=float(reverse),fade=float(fade),frame=frame,mute=.5,frost=float(frost),powder=float(powder),vignette=float(vignette))
    def ray(self,p,cam,func,flip,**kw):
        bg=self.sky(**kw)
        with extra(self.g):floor=func(refl())
        bg=self.ink(bg,floor,flip,e=0.,d=0.,o=.18,line=0.,crop=(0.,.843,0.,-.22))
        return self.ink(bg,func(eye()),flip)
    def single(self,who,mir=False):
        p=isolate(sing(self.t,who))
        return p
    def solution(self,scene):
        return self.scene('print',dict(film=scene,letters=None),eligible=0)
def settled(g,img,key):
    return g.plate('print',dict(film=img,letters=None),key,eligible=0)

class Display:
    def __init__(self,g):
        self.g=g
        self.cols={}
    def show(self,screen,t,light=-1.,edge=.73,base=0.,boxes=None,out=None,debug=False):
        g=self.g
        active=[k for k,l in enumerate(typeart.LINES) if l['start']<=t<l['end']]
        titles=.38<t<2.97
        # Clearance follows the corresponding vocal line. Do not switch on a whole fog strip on its first frame.
        power=max((gate(t,l['start'],l['start']+.215,l['end']-.239,l['end']) for l in (typeart.LINES[i] for i in active)),default=0.)
        base*=power
        zones=[]
        for i in active:
            x,y,a,b=(boxes or {}).get(i,typeart.BOXES[i])
            zones.append(((x+a)/3840,(y+b)/2160,(a-x)/3840,(b-y)/2160))
        zones.extend([(0,0,0,0)]*2)
        def ink(c):
            if active:typeart.draw(c,t,boxes=boxes)
            if titles:
                from letters import title
                title(c,t)
        letter=page(g,'type',ink) if active or titles else None
        if letter is not None and base>0. and active:
            letter.build_mipmaps(0,6)
        if t<3:
            light=1.;edge=0.
        return plate(g,'print',dict(film=screen,letters=letter),out,t,0.,dict(eligible=int(letter is not None),zone=zones[0],zone2=zones[1],typelight=float(light),halo=float(edge),clean=float(base),proscenium=.902*gate(t,328.29,328.63,331.26,331.56)))
