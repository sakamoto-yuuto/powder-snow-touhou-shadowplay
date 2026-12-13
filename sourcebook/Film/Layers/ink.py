"""Render only type, never animation. Inputs are timeline, envelopes and (for inverted ink) a luma proxy.
Output is an ordinary QuickTime Animation lossless straight ARGB or PNG-in-MOV without sound.
"""
from unit import *
from types import SimpleNamespace
import argparse
from bisect import bisect_right
import numpy as np
from gpu import screenprogram,uniform,raster
import show,telecast,windowwords,tvlines,aria
from telecast import cut
from projector import Display
class Reference:
    def __init__(self,picture,w,h):
        self.picture=picture;self.w=w;self.h=h;self.origin=0
        self.proc=None;self.next=-1;self.count=0
    def finish(self):
        if self.proc is not None:
            self.proc.stdout.close()
            if self.proc.poll() is None:self.proc.terminate()
            self.proc.wait()
            self.proc=None
    def gray(self,i):
        if self.proc is None or not self.next<=i<=self.next+28:
            self.finish()
            cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-ss',f'{(i-self.origin)/60:.9f}',
              '-i',str(self.picture),'-an','-map','0:v','-filter_threads','1','-vf','extractplanes=y',
              '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-']
            self.proc=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL,bufsize=self.w*self.h*2)
            self.next=i
        while self.next<=i:
            data=self.proc.stdout.read(self.w*self.h)
            if len(data)!=self.w*self.h:raise ValueError((i,self.next,len(data),self.picture))
            self.next+=1;self.count+=1
        return data
class Typesetter:
    def __init__(self,ed,picture):
        self.ed=ed
        w,h,self.end,self.version=props(ed)
        self.w,self.h,self.size=w,h,(w,h)
        self.ctx=c=raster()
        self.output=Display(self)
        self.reader=Reference(picture,w,h)
        self.gray=c.texture(self.size,1)
        self.gray.repeat_x=self.gray.repeat_y=False
        self.zero=c.texture((1,1),4,bytes(4))
        self.clear=bytes(w*h*4)
        self.buff=[]
        for i in range(2):
            stamp=c.texture(self.size,4)
            stamp.repeat_x=stamp.repeat_y=False
            self.buff.append((stamp,c.framebuffer([stamp])))
        self.shaders={'speech':True,'dialogueTV':True}
        program=(HERE/'emulsion.frag').read_text('utf8').replace('#include "common.glsl"',(ROOT/'look/common.glsl').read_text('utf8'))
        self.effect=screenprogram(c,program)
        self.total=0;self.marked=0;self.two=0
        self.mo=__import__('tvpoem')
    def plate(self,name,tx,out=None,**values):
        # Intercept just the last stage of the two projectors. No body rigs or camera draws.
        assert name in ('print','speech','dialogueTV')
        if not values['eligible']:return
        p,v=self.effect
        if values['typelight']<0. and self.sampled!=self.f:
            self.gray.write(self.reader.gray(self.f),alignment=1)
            self.sampled=self.f
        assert self.count<2
        dest,fb=self.buff[self.count]
        fb.use();self.ctx.enable_only(0)
        for i,(key,tex) in enumerate([('negative',self.gray),('letters',tx['letters']),('lower',self.buff[0][0]if self.count else self.zero)]):
            tex.use(i);p[key].value=i
        values['backing']=self.count
        for k,value in values.items():
            if k in p:uniform(p,k,value)
        v.render(vertices=3)
        self.count+=1
        return dest
    def concert(self,f):
        t=f/60.
        if windowwords.active(t):
            windowwords.composite(self,None,t)
        else:
            self.output.show(None,t,*show.typography(show.cueof(f).name,t))
    def frame(self,f):
        self.f=f;self.sampled=-1;self.count=0;self.total+=1
        if self.version=='E':
            self.concert(f)
        else:
            t=f/60.;s=cut.locate(f)
            if s.name=='stage':
                self.concert(cut.songframe(f))
            elif s.name=='frost':
                self.output.show(None,.29+t*.655)
            else:
                d=SimpleNamespace(g=self,t=t,f=cut.songframe(f))
                if 128.7<d.f/60.<373.:self.mo.expose(self,d,None)
                tvlines.subtitle(d,None)
        if self.count==0:return self.clear
        self.marked+=1
        if self.count>1:self.two+=1
        return self.buff[self.count-1][1].read(components=4,alignment=1)
def enc(w,h,codec,src='-'):
    opts=['ffmpeg','-nostdin','-loglevel','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgba','-video_size',f'{w}x{h}','-framerate','60','-i',src,'-an','-map','0:v:0','-filter_threads','2']
    if codec=='animation':
        opts+=['-c:v','qtrle','-g','30','-pix_fmt','argb']
    elif codec=='png':
        opts+=['-c:v','png','-threads','4','-pix_fmt','rgba','-pred','none','-compression_level','6']
    else:raise ValueError(codec)
    return opts+['-fps_mode','passthrough','-video_track_timescale','60000','-metadata','title=POWDER SNOW  ·  Type  ·  Straight RGBA']
def render(o):
    w,h,n,ed=props(o.ed)
    a,b=o.first,o.last or n
    assert 0<=a<b<=n
    picture=o.picture or output(o.ed,'plate')
    dest=o.out or output(o.ed,'type')
    dest.parent.mkdir(parents=True,exist_ok=True)
    assert not dest.exists(),dest
    local=getattr(o,'slice_picture',False)
    if local and (o.picture is None or o.out is None):
        raise ValueError('A local shot requires an explicit picture and separate destination.')
    quickvideo(picture,w,b-a if local else n,'yuv420p')
    space(dest.parent,4.)
    t0=time.perf_counter()
    writer=Typesetter(o.ed,picture)
    if local:writer.reader.origin=a
    stage=dest.with_name(dest.stem+'.writing.mov')
    cmd=enc(w,h,o.codec)+[str(stage)]
    marks=[];times=[]
    bodyhash=hashlib.sha256()
    with sp.Popen(cmd,stdin=sp.PIPE,bufsize=2*w*h*4) as p:
        journal('type',o.ed,a,b,'encoder PID',p.pid,'command',sp.list2cmdline(cmd))
        try:
            for f in range(a,b):
                buf=writer.frame(f)
                if f%30==0 or f in [a,a+1,b-2,b-1]:
                    pxa=np.frombuffer(buf,np.uint8).reshape(h,w,4)[...,3]
                    marks.append([f,writer.count,int(np.count_nonzero(pxa)),round(float(np.mean(pxa))/255.,7),hashlib.md5(buf).hexdigest()])
                if f%60==0:bodyhash.update(buf)
                p.stdin.write(buf)
                if getattr(o,'progress',None) and (f==b-1 or (f-a)%15==0):o.progress((f-a+1)/(b-a))
                if (f+1-a)%600==0:
                    now=time.perf_counter()-t0
                    journal(o.ed,'ink',a,f+1,'of',b,'seconds',round(now,2),'fps',round((f+1-a)/now,2),
                            'inked',writer.marked,'dual',writer.two,'luma',writer.reader.count,'MB',round(stage.stat().st_size/1e6,1))
                    space(stage.parent,3.)
        finally:
            p.stdin.close()
            writer.reader.finish()
        rc=p.wait()
    assert rc==0,rc
    v=quickvideo(stage,w,b-a,'argb' if o.codec=='animation'else 'rgba')
    os.replace(stage,dest)
    record(dest,frames=b-a,start=a,end=b,width=w,stream=v,inked=writer.marked,dual=writer.two,gray=writer.reader.count,frames_sample=marks,sample_sha256=bodyhash.hexdigest(),voices_sha=sha(aria.SOURCE),codec=o.codec)
    journal('ink printed',dest,a,b,writer.marked,writer.two,writer.reader.count,round(time.perf_counter()-t0,2),'s',sha(dest),dest.stat().st_size)
    writer.ctx.release()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('ed',choices=EDITIONS)
    p.add_argument('--picture',type=Path)
    p.add_argument('--slice-picture',action='store_true',help='Frame zero in this isolated shot represents --first of the real cut.')
    p.add_argument('--first',type=int,default=0);p.add_argument('--last',type=int)
    p.add_argument('--out',type=Path)
    p.add_argument('--codec',choices=('animation','png'),default='animation')
    render(p.parse_args())
