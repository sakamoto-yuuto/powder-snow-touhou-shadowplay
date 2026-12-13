"""Ink and paper drawing primitives. All distances are in 1920 x 1080 film units."""
from collections import OrderedDict
from functools import lru_cache
from math import cos, sin, pi, hypot, ceil
from random import Random
import skia
import winter_filter as wf

K,W=0,255

@lru_cache(256)
def brush(tone=K,width=0):
    p=skia.Paint(AntiAlias=True,Color=skia.Color(tone,tone,tone))
    if width:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeWidth(width)
    return p

def box(c,x,y,w,h,k=K,r=0,stroke=0):
    b=skia.Rect.MakeXYWH(x,y,w,h)
    if r: c.drawRoundRect(b,r,r,brush(k,stroke))
    else: c.drawRect(b,brush(k,stroke))

def dot(c,x,y,r,k=K,w=0):
    c.drawCircle(x,y,r,brush(k,w))

def oval(c,x,y,rx,ry,k=K,w=0):
    c.drawOval(skia.Rect.MakeXYWH(x-rx,y-ry,rx*2,ry*2),brush(k,w))

def line(c,x1,y1,x2,y2,w=1,k=K):
    c.drawLine(x1,y1,x2,y2,brush(k,w))

def poly(c,*pts,k=K,w=0):
    p=skia.Path().moveTo(*pts[0])
    for q in pts[1:]:p.lineTo(*q)
    if not w:p.close()
    c.drawPath(p,brush(k,w))

def shape(c,*pts,k=K,w=0):
    """Absolute line, quadratic and cubic segments, automatically closed for fills."""
    p=skia.Path().moveTo(*pts[0])
    for q in pts[1:]:
        if len(q)==2:p.lineTo(*q)
        elif len(q)==4:p.quadTo(*q)
        elif len(q)==6:p.cubicTo(*q)
        else:raise ValueError(q)
    if not w:p.close()
    c.drawPath(p,brush(k,w))

def cable(c,a,b,sag,width=1.2,k=K):
    shape(c,a,((a[0]+b[0])*.5,(a[1]+b[1])*.5+2*sag,*b),k=k,w=width)

def place(c,x=0,y=0,sx=1,sy=None,angle=0):
    c.save()
    c.translate(x,y)
    if angle:c.rotate(angle)
    c.scale(sx,sx if sy is None else sy)

def clip(c,x,y,x2,y2):
    c.save()
    c.clipRect(skia.Rect.MakeLTRB(x,y,x2,y2),True)

def snowcap(c,x,y,x2,y2,h,seed=8,edge=0,k=W):
    """A thick, settled layer of snow with softened, irregular upper edges."""
    r=Random(seed)
    n=max(4,int(hypot(x2-x,y2-y)/max(5,1.8*h)))
    p=skia.Path().moveTo(x-2,y)
    for i in range(n):
        t=(i+1)/n
        a=x+(x2-x)*t; b=y+(y2-y)*t
        p.quadTo(a-(x2-x)/n*r.uniform(.15,.95),b-(y2-y)/n*.5-h*r.uniform(.85,1.4),a,b-h*r.uniform(.67,1.1))
    p.quadTo(x2+h*.8,y2-h*.38,x2,y2+h*.25)
    if edge:c.drawPath(p,brush(K,edge*2))
    for i in range(n-1,-1,-1):
        t=i/n
        a=x+(x2-x)*t; b=y+(y2-y)*t
        p.quadTo(a+(x2-x)/n*.45,b+(y2-y)/n*.45+h*r.uniform(.08,.5),a,b+h*r.uniform(.06,.31))
    p.close()
    c.drawPath(p,brush(k))

def hatch(c,x,y,w,depth,r,k=K,amount=26,direction=1):
    """Horizontal dry-brush striations on ice or packed snow."""
    for _ in range(amount):
        u=r.uniform(-1,1)
        v=r.uniform(-1,1)*(1-u*u)
        a=x+u*w; b=y+v*depth
        l=w*r.uniform(.015,.45)*(1-.8*abs(u))*direction
        h=min(max(1.25,depth*.12),6)*r.uniform(.42,1.4)
        poly(c,(a,b),(a+l*.67,b-h*.25),(a+l,b),(a+l*.27,b+h),k=k)

# Bounded CPU cache. Resolution is chosen from the compositor's unzoomed CTM.
# Changing zoom does not invalidate or resample existing plates in-place.
_store=OrderedDict()
_budget=224*1024*1024
_sampling=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kNone)

def reset_cache():
    _store.clear()

def cache_mib():
    return sum(l[1] for l in _store.values())/1048576

def plate(c,painter,bounds,pan,depth,res):
    quick=wf.filtered(c)
    key=(painter,bounds,res,quick)
    x,y,x2,y2=bounds
    if key not in _store:
        iw=ceil((x2-x)*res); ih=ceil((y2-y)*res)
        cost=iw*ih*4
        while _store and cache_mib()*1048576+cost>_budget:
            _store.popitem(last=False)
        def draw(d):
            d.clear(skia.ColorTRANSPARENT)
            d.scale(res,res);d.translate(-x,-y)
            painter(d)
        if quick:
            im=wf.bake(draw,iw,ih)
        else:
            s=skia.Surface(iw,ih)
            draw(s.getCanvas())
            im=s.makeImageSnapshot()
        _store[key]=(im,cost)
    im=_store[key][0];_store.move_to_end(key)
    if quick:return wf.apply(c,im,x-pan*depth,y,res)
    place(c,x-pan*depth,y,1/res)
    c.drawImage(im,0,0,_sampling)
    c.restore()


def wash(c,start,end,stops,mask=True):
    """Ink wash over painted regions only; a stop is (offset, luminance, coverage)."""
    shader=skia.GradientShader.MakeLinear([start,end],
                [skia.Color(y,y,y,alpha) for pos,y,alpha in stops],
                [pos for pos,y,alpha in stops])
    paint=skia.Paint(Shader=shader)
    if mask:paint.setBlendMode(skia.BlendMode.kSrcATop)
    c.drawPaint(paint)

def mist(c,start,end,light,dark=0):
    wash(c,start,end,[(0,W,light),(1,W,dark)])

def halo(c,x,y,r,k=W,opacity=180,mask=False):
    shader=skia.GradientShader.MakeRadial((x,y),r,
            [skia.Color(k,k,k,int(opacity*q)) for q in (1,.64,.22,0)], [0,.17,.51,1])
    p=skia.Paint(Shader=shader)
    if mask:p.setBlendMode(skia.BlendMode.kSrcATop)
    c.drawCircle(x,y,r,p)
