"""Render a side-effect-free preview in the native film shader and typography."""
from scorehands import *
from PIL import Image,ImageDraw
from gpu import GPU
import show,duets,subprocess as sp
@lru_cache(None)
def read(name):
    if name.startswith('gesture/') and name.split('/')[-1] in names:
        return dict(np.load(here/(name.split('/')[-1]+'.npz'),allow_pickle=False))
    return data(name)
duets.data=read
times=[[143.78,144.56,146,147.4,148.23],[259,259.8,260.4,261,261.78],[278.98,279.8,280.9,281.38,281.92],
        [312.48,313.9,314.55,315.55,316.59],[316.65,317.52,318.34,319.3,320.32],[362.81,363.78,364.62,365.35,366.44]]
def shot(g,film,t):
    f=round(t*60)
    film.frame(f,False,True)
    im=Image.frombytes('RGBA',(g.w,g.h),g.fetch(),'raw','RGBA',0,-1)
    return im.convert('RGB')
def grid(name,rows=times,w=336):
    h=w*9//16
    g=GPU(768,432,2);film=show.Film(g)
    out=Image.new('RGB',(w*len(rows[0]),(h+18)*len(rows)),(37,37,37))
    label=ImageDraw.Draw(out)
    for j,row in enumerate(rows):
        for i,t in enumerate(row):
            img=shot(g,film,t).resize((w,h),Image.Resampling.LANCZOS)
            x,y=w*i,(h+18)*j
            out.paste(img,(x,y));label.text((x+3,y+h+2),f'{t:.3f}')
    out.save(here/(name+'.jpg'),quality=95)
    log(f'{name}.jpg 真实合成共 {len(rows)*len(rows[0])} 幅。下一步核查。')
def movie(name):
    w,h=768,432
    g=GPU(w,h,2);film=show.Film(g)
    args=['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r','30','-i','-','-y','-vf','vflip','-vcodec','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(here/(name+'.mp4'))]
    proc=sp.Popen(args,stdin=sp.PIPE)
    log(f'本机 ffmpeg PID {proc.pid} {" ".join(args)}。请等编码结束。')
    count=0
    try:
        for n in names:
            c=byname[n]
            for f in range(c.start,c.end,2):
                film.frame(f,False,True)
                proc.stdin.write(g.fetch())
                count+=1
    finally:
        proc.stdin.close()
        rc=proc.wait()
        log(f'ffmpeg PID {proc.pid} 完成 {count} 帧，返回 {rc}。下一步检查解码。')
    assert rc==0
if __name__=='__main__':
    start()
    if sys.argv[1]=='seq':movie(sys.argv[2])
    elif sys.argv[1]=='grid':grid(sys.argv[2])
    else:grid(sys.argv[2],[list(map(float,v.split(','))) for v in sys.argv[3:]],416)
    log('scenes 结束，无遗留进程。下一步审片。')
