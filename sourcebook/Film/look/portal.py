from gpu import *
import skia as sk
import winter
from subprocess import Popen,PIPE,run
from time import perf_counter

@lru_cache(None)
def seats():
    return data('ivory/rubato/Q2')
def atkeys(t):
    m=seats()
    if m:
        k=fnum(t)
        return Pose('S',m['q'][k],m['loc'][k])
    p=Pose('S')
    p.set(2,6).set(3,4).refresh()
    for sign in [1,-1]:
        p.ik(sign,(sign*16,6.5,81.4),[sign*27,40,68],Rx(-54)).curl(sign,9)
    return p.refresh()
def playportal(g,t,mode,target=None):
    a=g.w/1920
    if mode==0:
        u=clamp((t-21.5)/5.)
        v=swing((u-.29)/.71)
        k=mix(.39,1.,v)
        who=Pose('T').set(5,4.3-9*step(.05,.54,u),7-6*u,1.4).set(4,3.-7*u,-2,0).refresh()
        focus=who.pt(5,[0,-1.5,161.43])
        g.begin()
        g.draw(who,camera(focus,82.5+7*u,2-u*3,49./(1.+.36*u+5.3*v),(.54+.015*u,.522),146),trim=0)
        m=g.end('man')
        p=atkeys(t)
        p.set(5,6.+6*sin(u*6),6*sin(7*u),-3+4*u).set(4,2,-5,0)
        p.set(20,14+3*sin(5*u),0,-1).set(21,4,2,0).set(22,-4,0,0).set(23,-3,0,0)
        p.refresh()
        g.begin()
        y=camera([0,-81,80],111+31*swing(u),1+5*u,439/k,(.53-.028*v,.49),693)
        y[0]*=-1; y[0]+=.09*(1.-v)*y[3]
        g.draw(p,y,.89)
        g.objdraw('piano',y,t)
        b=g.end('concert')
        memo=None
    else:
        u=clamp((t-401.74)/5.)
        man=Pose('T').set(5,-2-13*step(.01,.44,u),-4+14*u,-1).set(4,-4,-3).refresh()
        g.begin()
        g.draw(man,camera([0,0,160],87-5*u,0,88/(1.+.98*u+2.6*u*u),(.5,.488),305),trim=0)
        m=g.end('man')
        if not hasattr(g,'memTex'):
            g.memTex=g.ctx.texture(g.size,4);g.memTex.repeat_x=False;g.memTex.repeat_y=False
            g.memArray=np.zeros((g.h,g.w,4),'u1')
        c=sk.Canvas(g.memArray,colorType=sk.ColorType.kRGBA_8888_ColorType)
        c.scale(a,a)
        winter.draw(c,'memory',u,t,pan=-.55+.34*u,zoom=1.+.11*u)
        g.memTex.write(g.memArray)
        b=None;memo=g.memTex
    return g.plate('portal',dict(m1=m,m2=b,memo=memo),out=target,t=t,u=u,way=mode)
def save(g,name):
    r=run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-video_size',str(g.w)+'x'+str(g.h),'-i','-','-vf','vflip','-frames:v','1','-update','1',str(name)],input=g.fetch())
    r.check_returncode()
def trial(g,mode,video=False):
    start=[21.5,401.74][mode]
    name=['aperture','sunlight'][mode]
    if video:
        out=ROOT/('trial/'+name+'.mp4')
        enc=Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',str(g.w)+'x'+str(g.h),'-r','60','-i','-','-vf','vflip,format=yuv420p','-an','-c:v','libx264','-threads','5','-preset','fast','-crf','13','-movflags','+faststart',str(out)],stdin=PIPE)
    tick=perf_counter()
    for i in (range(300) if video else (0,65,155,211,299)):
        t=start+i/60
        playportal(g,t,mode)
        if i in (0,65,155,211,299):save(g,ROOT/('trial/'+name+str(i)+'.png'))
        if video: enc.stdin.write(g.fetch())
    if video:
        enc.stdin.close()
        assert enc.wait()==0
    print(name,perf_counter()-tick)
if __name__=='__main__':
    w=int(sys.argv[1]); g=GPU(w,w*9//16,4)
    for n in sys.argv[2]:
        trial(g,int(n),'mov' in sys.argv)
