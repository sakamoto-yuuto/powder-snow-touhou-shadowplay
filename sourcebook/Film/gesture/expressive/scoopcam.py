from scorehands import *
from atlas import frame as render
from PIL import Image,ImageDraw
from gpu import GPU
def study(output,poses):
    w,h=320,180
    g=GPU(w,h,samples=2)
    full=Image.new('L',(w*5,(h+18)*len(poses)),35)
    label=ImageDraw.Draw(full)
    for j,(az,el,near,width) in enumerate(poses):
        for i,u in enumerate([0,.25,.5,.73,.98]):
            p,m,uv=scoop(u)
            cent=.5*(palm(p,1,[-1.2,6.8,.4])+palm(p,-1,[1.2,6.8,.4]))
            m=camera(cent,az=az,el=el,width=width+8*(1-step(.075,.48,u)),xy=(.504,.42),near=near,far=2217)
            src=render(g,p,m)
            x,y=i*w,j*(h+18)
            full.paste(src,(x,y));label.text((x+4,y+h+3),f'{az}deg {el}deg f{width} nc{near} u={u}',fill=240)
    full.save(output)
    log(f'{output} 接雪机位测试完成，无遗留进程。下一步定机位。')
if __name__=='__main__':
    start()
    study("cams.png",[(158,-23,2183,45),(132,-28,2183,45),(108,-24,2184,46),(108,-15,2184,46),(85,-11,2183,46),(24,-32,2183,46),(0,34,2183,45)])
