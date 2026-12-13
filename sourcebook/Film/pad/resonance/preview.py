from ward import *
import show,cast,reelone
from gpu import GPU,Mesh
from PIL import Image, ImageDraw
import subprocess as sp
def pack():return dict(np.load(here/'Q.npz'))
@lru_cache(None)
def fetch(name):
    if name in ('pad/Q','pad/resonance/Q'):return current
    return original(name)
original=cast.data
current=source
base_props=cast.penpaper
def props(g,p,t,cam):
    if current is source:
        return base_props(g,p,t,cam)
    k=cast.fnum(t)
    m=current
    g.draw(p,cam)
    if m['show_paper'][k]:
        M=p.world@m['paper'][k]
        g.objdraw('paper',cam,t,M,count=int(original('pad/paper')['base_count']))
        a,b=int(m['ink_first'][k]),int(m['ink_end'][k])
        if b>a:g.objdraw('paper',cam,t,M,first=a,count=b-a)
    if m['show_pen'][k]:
        g.objdraw('pen',cam,t,p.world@m['pen'][k])
    if current is not source and 3312<=round(t*60)<3407:
        if 'ward_tray' not in g.model:
            g.model['ward_tray']=Mesh(g,'ward_tray',original('pad/resonance/tray'))
        g.objdraw('ward_tray',cam,t,p.world)
def use(q):
    global current
    current=q
    fetch.cache_clear()
    cast.data=reelone.data=fetch
    reelone.penpaper=props
def frame(g,film,f):
    film.frame(f,False,True)
    buf=g.fetch()
    return Image.frombytes('RGBA',(g.w,g.h),buf,'raw','RGBA',0,-1).convert('RGB')
times=[[46.9,47.8,53.5,55.3],[55.72,56.03,56.39,56.69],[57.3,58.6,59.9,60.47],
       [61.11,61.8,62.25,64.64],[66.27,66.98,68.25,69.35],[70.14,70.45,71.29,72.66],
       [73.12,73.28,73.56,73.78],[74.36,74.97,75.66,76.47],[79.7,82.3,85.92,86.76],
       [87.26,87.65,88.51,89.7]]
def grid(g,film,out,rows=times):
    w=352;h=w*9//16
    sheet=Image.new('RGB',(w*len(rows[0]),(h+17)*len(rows)),(32,32,32))
    draw=ImageDraw.Draw(sheet)
    for j,row in enumerate(rows):
        for i,tt in enumerate(row):
            im=frame(g,film,round(tt*60)).resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(im,(i*w,j*(h+17)))
            draw.text((i*w+4,j*(h+17)+h+1),f'{tt:.3f}s',fill='#d9d9d9')
    sheet.save(here/(out+'.jpg'),quality=93)
    log(f'{out}.jpg 实景合成 {sum(len(r) for r in rows)}帧。下一步检查。')
if __name__=='__main__':
    startlog()
    g=GPU(704,396,2);film=show.Film(g)
    if sys.argv[1]=='old':use(source);grid(g,film,'old')
    elif sys.argv[1]=='times':use(pack());grid(g,film,sys.argv[2],[list(map(float,s.split(','))) for s in sys.argv[3:]])
    else:use(pack());grid(g,film,sys.argv[1])
    log('实景静帧导出完成，无遗留进程，下一步复核。')
