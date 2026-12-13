"""Skia-only diagnostic plates and checks for the lyric compositor."""
from pathlib import Path
from time import perf_counter
import argparse,json
import numpy as np
import snowtype as s
import skia as sk

def check():
    src=json.loads(Path('inputs/studio/words/lines.json').read_text('utf-8-sig'))
    for i,(a,b) in enumerate(zip(s.LINES,src,strict=True)):
        assert (a['jp'],a['zh'],a['start'],a['end'])==(b['ja'],b['zh'],b['start'],b['end'])
        assert 0<a['start']<a['end']<451.2
    t0=perf_counter()
    s.warmup()
    print('Verified all %d lyric pairs and in/out cues. Warmup %.3fs'%(len(src),perf_counter()-t0))
    print('Outline cache:',s._glyph.cache_info())
    print('Overlaps:',[(i,i+1) for i,a in enumerate(s.LINES[:-1]) if s.LINES[i+1]['start']<a['end']])
    x=sk.Surface(1920,1080);c=x.getCanvas()
    for t in (0,131,243,414,451.2):
        c.clear(0)
        s.draw(c,t)
        assert not x.makeImageSnapshot().toarray().any()
    print('Silent areas are transparent.')

def sheet(indices,name,cols=3,cell=(690,465),timed=False):
    w,h=cell
    rows=(len(indices)+cols-1)//cols
    surface=sk.Surface(w*cols,h*rows);c=surface.getCanvas()
    c.clear(0xffced6dc)
    font=sk.Font(sk.Typeface.MakeFromFile('local-fonts/consola.ttf'),16)
    for j,m in enumerate(indices):
        i,phase=m if isinstance(m,tuple) else (m,.63)
        plate=s._build(i)
        t=plate.start+phase*plate.d
        x=j%cols*w; y=j//cols*h
        c.save();c.translate(x,y)
        c.clipRect(sk.Rect.MakeXYWH(1,1,w-2,h-2))
        c.drawColor(0xffffffff)
        c.drawString('%02d  %0.2f'%(i,t),7,19,font,s._paint(0xff8593a7,1.))
        if timed:
            c.scale(w/1920,h/1080);s.draw(c,t)
        else:
            s._draw_plate(c,plate,t,(16,17,w-18,h-11))
        c.restore()
    surface.makeImageSnapshot().save(name+'.png',sk.kPNG)

def sheets():
    for i in range(4):
        sheet(range(10*i,min(10*i+10,38)),'sheet_%d'%i,cols=2,cell=(744,428))
    sheet([(8,.93),(21,.855),(23,.076),(28,.71),(29,.38),(37,.73)],'duet',cols=2,cell=(816,459),timed=True)
    sheet([(i,t) for i in (0,14,24,31,37) for t in (.08,.38,.69,.91)],'timing',cols=4,cell=(535,330))

def collisions(offset=0):
    from math import radians,cos,sin,ceil,floor
    issues={}
    shapes=frames=tests=0
    pixels=np.zeros((2,720,720),np.uint8)
    layers=[sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeA8(720,720),a) for a in pixels]
    c0,c1=(surf.getCanvas() for surf in layers)
    paint=s._paint(s.K,1)
    def tested(c,e,box,x,y,w,h):
        c.save()
        c.clipRect(sk.Rect.MakeWH(w,h));c.clear(0)
        g,px,py,th,k,alpha=e
        c.translate(px-x,py-y);c.rotate(th);c.scale(k,k);c.drawPath(g.path,paint)
        c.restore()
    for f in range(int(131*60),int(373*60)):
        t=f/60
        layers_now=[s._build(i) for i,line in enumerate(s.LINES) if line['start']<=t<line['end']]
        if not layers_now: continue
        frames+=1
        quads=[]
        for p in layers_now:
            age=t-p.start
            phase=age/p.d
            x0,y0,x1,y1=s.BOXES[p.i]
            for j,g in enumerate(p.letters):
                if age<=g.start: continue
                x,y,th,k,alpha=s._pose(g,p,age,phase,p.end-t)
                bx,by,hw,hh=g.bounds
                cs=k*cos(radians(th));sn=k*sin(radians(th))
                ex=abs(cs)*hw+abs(sn)*hh
                ey=abs(sn)*hw+abs(cs)*hh
                px=x0+x+cs*bx-sn*by
                py=y0+y+sn*bx+cs*by
                a,b,c,d=floor(px-ex),floor(py-ey),ceil(px+ex),ceil(py+ey)
                assert a>=x0 and b>=y0 and c<=x1 and d<=y1,(p.i,j,f,a,b,c,d,x0,y0,x1,y1)
                shapes+=1
                if alpha<.4: continue
                element=g,x0+x,y0+y,th,k,alpha
                for key0,old,(i0,j0,k0,l0) in quads:
                    q=max(i0,a);r=max(j0,b)
                    w=min(c,k0)-q;h=min(d,l0)-r
                    if w<=0 or h<=0:continue
                    assert w<=720 and h<=720
                    tests+=1
                    tested(c0,old,None,q,r,w,h)
                    tested(c1,element,None,q,r,w,h)
                    hit=np.count_nonzero((pixels[0,:h,:w]>100)&(pixels[1,:h,:w]>100))
                    if hit>=3:
                        key=f'{key0}-{p.i}.{j}'
                        record=issues.setdefault(key,{'count':0,'peak':0})
                        record['count']+=1
                        if record['peak']<hit:
                            record.update({'peak':int(hit),'t':round(t,3),'age':round(age,3)})
                quads.append((f'{p.i}.{j}',element,(a,b,c,d)))
    report={'all_active_frames':frames,'contained_elements':shapes,'pixel_tests':tests,'ink_overlaps':issues}
    print(report)
    if not offset: Path('geometry.json').write_text(json.dumps(report,indent=2),'utf-8')
    return report

def speed(full=False):
    rng=np.random.default_rng(0)
    surf=sk.Surface.MakeRaster(sk.ImageInfo.Make(1920,1080,sk.kRGBA_8888_ColorType,sk.kPremul_AlphaType))
    c=surf.getCanvas()
    times=[]
    active=[]
    for frame in range(int(131*60),int(373*60),1 if full else 13):
        tm=frame/60
        cur=tuple(i for i,l in enumerate(s.LINES) if l['start']<=tm<l['end'])
        if not cur: continue
        c.clear(0)
        start=perf_counter()
        s.draw(c,tm)
        times.append(1000*(perf_counter()-start))
        active.append(cur)
        assert c.getSaveCount()==1
    a=np.array(times)
    print('RGBA | active frames',len(times),'mean %.3f ms | median %.3f | p95 %.3f | p99 %.3f | max %.3f'%(a.mean(),*np.percentile(a,[50,95,99]),a.max()))
    p={str(i):round(float(a[[i in v for v in active]].mean()),3) for i in range(38)}
    print('line means:',p)
    report={'active':len(times),'mean_ms':a.mean(),'percentile_50_95_99_ms':list(np.percentile(a,[50,95,99])),'line_mean_ms':p}
    Path('full.json' if full else 'sample.json').write_text(json.dumps(report,indent=2),'utf-8')

def contrast():
    # A proof with alternate reversed inks for the title artist. The composite
    # renderer supplies the actual per-pixel adaptation to the moving shadows.
    normal=s._paint
    night={s.K:0xfffaf9f7,s.R:0xffff9db7,s.B:0xffa0d9f3,s.G:0xffffcb84}
    def dark(ink,alpha,stroke=0):
        return normal(night[ink],alpha,stroke)
    samples=[(0,.56),(2,.71),(3,.61),(4,.52),(7,.63),(8,.96),
             (10,.68),(11,.53),(13,.65),(14,.48),(16,.62),(18,.65),
             (21,.90),(24,.54),(26,.73),(28,.77),(32,.69),(37,.688)]
    w,h=640,360
    surf=sk.Surface(3*w,6*h)
    c=surf.getCanvas()
    c.clear(0xffcaccce)
    try:
        for n,(i,t) in enumerate(samples):
            isdark=(n%2)==0
            c.save()
            c.translate(n%3*w,n//3*h)
            c.clipRect(sk.Rect.MakeXYWH(1,1,w-2,h-2))
            c.scale(1/3,1/3)
            c.drawColor(0xff0c0c0f if isdark else 0xffffffff)
            s._paint=dark if isdark else normal
            p=s._build(i)
            s.draw(c,p.start+p.d*t)
            c.restore()
    finally:
        s._paint=normal
    surf.makeImageSnapshot().save('contrast.png',sk.kPNG)
    sheet([(37,t) for t in (.44,.51,.57,.65,.72,.79,.85,.88)],'crane',cols=2,cell=(870,310))

def canvas_checks():
    cbuf=np.zeros((540,960,4),np.uint8)
    surf=sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(960,540,sk.kRGBA_8888_ColorType,sk.kPremul_AlphaType),cbuf)
    c=surf.getCanvas()
    c.scale(.5,.5)
    ident=c.getTotalMatrix().get9()
    for i in range(38):
        c.clear(0)
        p=s._build(i)
        t=p.start+p.d*.62
        s.draw(c,t,{i:(290,130,1570,961)})
        assert c.getSaveCount()==1 and c.getTotalMatrix().get9()==ident
        assert (cbuf[:,:,:3]<=cbuf[:,:,3:]).all()
        assert (cbuf[:,:,3]>200).sum()>300
        if i==24:
            surf.makeImageSnapshot().save('box_override.png',sk.kPNG)
    print('38 box overrides on a half-scale RGBA canvas verified. Premultiplied alpha and matrix intact.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('checks',nargs='*')
    args=parser.parse_args()
    check()
    if 'sheets' in args.checks: sheets()
    if 'contrast' in args.checks: contrast()
    if 'canvas' in args.checks: canvas_checks()
    if 'speed' in args.checks: speed()
    if 'allframes' in args.checks: speed(True)
    if 'collisions' in args.checks:
        measured=collisions()
        if measured['ink_overlaps']: raise AssertionError(measured['ink_overlaps'])
    if 'stress' in args.checks:
        original=[(e,e.hit) for i in range(38) for e in s._build(i).letters if e.hit is not None]
        stress={}
        for offset in (-.6,-.3,.3,.6):
            for e,t in original: e.hit=t+offset
            stress[str(offset)]=collisions(offset)
        Path('timing_stress.json').write_text(json.dumps(stress,indent=2),'utf-8')
