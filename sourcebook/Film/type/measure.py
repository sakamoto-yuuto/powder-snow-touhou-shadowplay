import math,time,numpy as np,skia as sk
import snowtype as s
from functools import lru_cache
linear=sk.SamplingOptions(sk.FilterMode.kLinear)

def mask(path,ss):
    b=path.computeTightBounds()
    x=math.floor(b.left())-3
    y=math.floor(b.top())-3
    w=math.ceil(ss*(b.right()-x+3))
    h=math.ceil(ss*(b.bottom()-y+3))
    surf=sk.Surface.MakeRaster(sk.ImageInfo.MakeA8(w,h))
    c=surf.getCanvas(); c.clear(0);c.scale(ss,ss);c.translate(-x,-y)
    c.drawPath(path,s._paint(s.K,1))
    return surf.makeImageSnapshot(),sk.Rect.MakeXYWH(x,y,w/ss,h/ss)

def fast(c,e,alpha):
    im,dst=e.cached
    c.drawImageRect(im,dst,linear,s._paint(e.color,alpha))

def bench():
    from pathlib import Path
    import inspect
    f=inspect.getsource(s._letters).replace('def _letters','def _faster').replace('c.drawPath(e.path,_paint(e.color,alpha))','fast(c,e,alpha)')
    s.fast=fast;exec(f,s.__dict__)
    raw=s._letters
    surf=sk.Surface.MakeRaster(sk.ImageInfo.Make(1920,1080,sk.kRGBA_8888_ColorType,sk.kPremul_AlphaType))
    c=surf.getCanvas()
    ts=[s._build(i).start+s._build(i).d*j/120 for j in range(16,110,3) for i in (0,28,24,31,32,37)]
    for ss in (1.6,2):
        for i in (0,28,29,24,31,32,37):
            p=s._build(i)
            for e in p.letters:e.cached=mask(e.path,ss)
        for n in range(3):
            test=[[],[]]
            for tm in ts:
                for j,method in enumerate([raw,s._faster]):
                    c.clear(0)
                    s._letters=method
                    begin=time.perf_counter()
                    s.draw(c,tm)
                    test[j].append((time.perf_counter()-begin)*1e3)
            print(ss,'mean/median raw/fast',np.mean(test,axis=1),np.median(test,axis=1),flush=True)
        surface=sk.Surface(1460,990);cc=surface.getCanvas();cc.clear(0xffffffff)
        for j,method in enumerate([raw,s._faster]):
            s._letters=method
            cc.save();cc.translate(j*720+6,9)
            s._draw_plate(cc,s._build(0),134.231,(60,0,640,855))
            p=s._build(2)
            cc.restore()
        surface.makeImageSnapshot().save('compare'+str(ss)+'.png',sk.kPNG)

bench()
