from inspectshots import *
sys.path.insert(0,str(here.parent))
import make as old
from make import *
from gpu import GPU
from inspectshots import here,log
def diag(deg,who,s,rotangle,tilt=0.):
    p,view=reach(who,s,rotangle if s==1 else 180-rotangle,s*8,s*deg,tilt,117,1.,36)
    fan(p,s,V(-5,-3,-2,0),V(3,1,0,-2),(-22,3,1),9)
    c=palm(p,s,[-1.1*s,6.2,.2])
    return p,lens(view,c,32,(.45 if s==1 else .55,.54))
def frame(g,p,m):
    g.begin();g.draw(p,m,trim=.3);g.end('actor')
    data=np.frombuffer(g.target('actor')[1].read(components=4,alignment=1),'u1').reshape(g.h,g.w,4)
    return Image.fromarray(255-data[::-1,:,3]+data[::-1,:,0])
if __name__=='__main__':
    log(f'本机 PID {os.getpid()} {sys.executable} -B atlas.py，GPU短时离屏，无端口。下一步核指尖投影。')
    w,h=288,162
    g=GPU(w,h,samples=2)
    full=Image.new('L',(w*6,(h+18)*6),35)
    label=ImageDraw.Draw(full)
    for j,(who,s,tilt) in enumerate([('Y',1,0.),('Y',1,.25),('R',1,-.3),('T',-1,0.),('T',-1,.25),('T',-1,-.3)]):
        for i,a in enumerate([-75,-45,-15,20,48,76]):
            p,m=diag(a,who,s,7,tilt)
            src=frame(g,p,m)
            x,y=i*w,j*(h+18)
            full.paste(src,(x,y));label.text((x+4,y+h+3),f'{who}  {a:+d}deg     tilt {tilt:+.2f}',fill=240)
    full.save('angles.png')
    log('angles.png 原模型左右手转向对照完成，无运行。下一步设计每镜掌腕和骨节。')
