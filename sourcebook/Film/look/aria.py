"""Spoken rubato. The same engraved glyphs, gestures and falling particles as the sung score.
The Live recording only carries the music. E plates are edited memories. F follows the TV voice.
All sizes, directions and stresses in Dialogue/voices.json are editable without touching the renderer.
"""
from functools import lru_cache
import json,math,os
from pathlib import Path
from core import ROOT,step,clamp
import snowtype as st
import skia as sk
from snowtype import K,B,R,G
from math import pi,sin,cos
SOURCE=Path(os.environ.get('PS_VOICES',str(ROOT/'Dialogue/voices.json')))
lines=json.loads(SOURCE.read_text('utf-8-sig'))
score={x['id']:x for x in lines}
by_ed={v:[k for k in lines if k['id'][0]==v] for v in 'EF'}
def check():
    assert len(score)==len(lines)
    for v,s in by_ed.items():
        last=0
        for r in s:
            key=r['id']
            assert r['in']>=last and r['out']-r['in']>.35, (key,'overlap/duration')
            assert r['ja'] and r['zh'] and all(r['ja'].split('|')),key
            assert r['layout']in ('h','v') and r['light']in (1,0,-1),key
            last=r['out']
            x,y,q,h=r['box']
            assert 0<=x<q<=1920 and 0<=y<h<=1080,key
check()
def active(edition,t):
    for r in by_ed[edition]:
        if r['in']<=t<r['out']:return r['id']
def box(key,t):
    x,y,q,h=score[key]['box']
    dx=dy=0
    if key=='F22':
        u=step(81.37,82.26,t)
        dx=-451*(1.-u);dy=63*(1.-u)
    if key in ('F02','F03'):dx=98*step(7.81,14.96,t)
    if key=='F17':dx=121*(1.-step(53.84,54.43,t))
    if key=='F29':dx=26*(1.-step(230.68,231.43,t))
    if key=='F26':dx=95*(1.-step(105.8,106.46,t))
    if key=='E05':dx=27-55*step(37.35,41.29,t)
    if key=='E07':dx=116*step(46.72,49.24,t)
    if key=='E13':dx=105*step(82.4,85.43,t)
    if key=='E14':dx=15*step(85.69,88.09,t)
    if key=='F33':dx=-8+16*step(246.29,247.44,t)
    if key=='F34':dx=11-18*step(247.55,248.91,t)
    r=score[key]
    dx+=r.get('dx',0);dy+=r.get('dy',0)
    half=(r.get('scale',1.)-1.)*.5
    ex=(q-x)*half;ey=(h-y)*half
    return x+dx-ex,y+dy-ey,q+dx+ex,h+dy+ey
def settings(key,t):
    r=score[key];x,y,q,h=box(key,t)
    light=r['light']
    clean=.71
    if key in ('F22','E13','E14'):clean=.98
    if key in ('F01','F07','F29','F30','F33','F34','F40','F41','E03','E04','E05'):clean=.91
    if key in ('F05','F08','F11','F12','F14','F16','F25','F26','F37','F38','F39','E06','E08b'):clean=.33
    if key in ('F07','E03','F33','F34'):clean=0.
    if key in ('F17','F26','F29','F30','F41','E14','F22','E13'):clean=.43
    if key in ('F29','F30'):clean=.12
    return dict(eligible=1,typelight=float(light),halo=0. if key in ('F33','F34')else 1.,clean=clean,proscenium=0.,
                zone=((x+q)/3840,(y+h)/2160,(q-x)/3840,(h-y)/2160),zone2=(0,0,0,0))
def translation(text,em,track,v):
    # Plain translation. Offset the punctuation from real glyph centres at the em corner.
    path=sk.Path();length=0.
    for ch in text:
        j=st._outline(ch,'zh',em)
        gap=ch in '，。、“”！？：；《》'
        w=(.56 if gap else (.71 if ch=='…' else 1.))*em+track
        long=length+w*.5
        x,y=(0.,long)if v else(long,0.)
        if v and ch in '，、。':x+=em*.335;y-=em*.09
        elif not v and ch in '，、。':x-=em*.06;y+=em*.34
        if v and ch in '…《》':j.transform(sk.Matrix.RotateDeg(90))
        path.addPath(j,x,y);length+=w
    b=path.computeTightBounds()
    path.offset(-b.centerX(),-b.centerY())
    return path
def attacks(r):
    src=r['ja'].replace('|','')
    hits={};cursor=0
    for group,t in r['hits']:
        k=src.find(group,cursor)
        if k<0:continue  # replacing a line never borrows an accent from the old wording
        cursor=k+len(group);hits[k]=max(0.,t-r['in'])
    return hits
def accent(r,ch,j):
    if ch not in r['accent']:return K
    if ch in '愛笑泣涙英':return R if ch not in '泣涙' else B
    if ch in '恋色空' and r['id']=='F26':return {'恋':R,'色':G,'空':B}[ch]
    if ch in '神' or r['motif']=='coil' and ch=='虫':return G
    if r['speaker'] in ('绪方理奈','女社长','森川由绮'):return R
    return B
def motion(r,hot,j):
    m=r['motif']
    if hot and m in ('pulse','break','burst','impulse','ring','answer'):return 'burst' if m in ('break','burst','impulse') else 'pulse'
    if hot and m in ('halo','coil'):return 'spiral'
    if hot and m in ('tear','drop','flake'):return 'snow'
    if m=='tide':return 'lift'
    if m in ('tear','drop'):return 'veil' if j==0 else ('snow' if j==1 else 'lift')
    if m in ('burst','impulse'):return 'wings'
    if m=='break':return 'split'
    if m in ('mirror','glass','veil'):return 'veil' if j!=1 else 'rise'
    if m in ('call','breath','ring'):return 'gaze'
    if m in ('flake','halo'):return 'snow'
    if m in ('answer',):return 'script'
    return 'step'
def ornaments(p,r,hot,span,base):
    # Distinct visual rhymes. The same ellipse closes from the opposite side with Eiji's reply.
    key=r['id'];m=r['motif'];v=r['layout']=='v'
    w,h=p.w,p.h;d=p.d
    x,y,size,ink,delay=hot[0]
    if key in ('F22','F15','F17','E08b','E14','E06','F14','F41','F39','F07'):
        if key=='F22' and '愛' in p.src:x,y,size,ink,delay=next((e.x,e.y,e.size,e.color,e.start)for ch,e in zip(p.src,p.letters)if ch=='愛')
        elif key=='F07' and len(hot)>1:x,y,size,ink,delay=hot[-2]
        else:x,y,size,ink,delay=hot[-1]
    speed=min(1.52,d*.55);rad=.70*size;a=max(0.,delay-.07)
    L=min(w,h);side=-1 if p.wind<0 else 1
    if m in ('burst','impulse'):
        p.arc(x,y,1.12*rad,.84*rad,-36,94,284,R,2.2,.73,a,speed*.73,-11)
        p.arc(x,y,1.39*rad,1.17*rad,-39,6,140,G,1.5,.80,a+.075,speed*.82,-18)
        p.rays(x,y,1.35*rad,1.28*rad,126,252,18,R,a+.09,rad*.52)
        p.rays(x,y,1.35*rad,1.33*rad,-51,33,8,G,a+.23,rad*.43)
        for j in range(6):
            ang=(j-.42)*pi/3;rr=rad*(1.76+.29*sin(j*49))
            p.flare(x+rr*cos(ang),y+rr*sin(ang),size*(.10+.062*(j%2)),G if j%3 else R,a+.12+.027*j,12*j)
    elif m in ('ring','answer'):
        k=-1 if m=='answer'else 1
        if m=='ring':rad*=.808;x+=.104*size
        p.arc(x,y,rad*1.15,rad,-24*k,114*k,301*k,ink,2.25,.78,0.,speed*.80,-36*k)
        p.arc(x,y,rad*1.23,rad*1.08,-24*k,74*k,97*k,G,1.71,.71,.085,speed*.78,-36*k)
        p.flare(x-rad*k,y+.44*rad,rad*.22,G,.14,17*k,.58)
        sy=base
        y0=26 if k==1 else h-26;y1=h-24 if k==1 else 24
        p.curve([sy+4,y0,sy-9,h*.51,sy+12,h*.64,sy-6,y1],ink,1.71,.73,.09,min(.81,d*.52))
        p.rays(x,y,rad*1.22,rad*1.19,114 if k==1 else -84,238 if k==1 else 54,12,G,.17,.216*size,6*k)
    elif m in ('tear','drop','breath'):
        # One thread of water descends from the first stressed word, turns at the last.
        x0,y0,r0,c0,s0=hot[0]
        if len(hot)>1 and v:
            x0,y0,r0,c0,s0=hot[0 if m=='breath'or key not in ('F14',)else 1]
            x0-=r0*.55;tx=x+.57*size
            p.curve([x0,y0-.43*r0,x0-32,y0+79,x0+31,y-.3*size,tx,y+.27*size],B,1.67,.67,.08,speed*1.35)
            p.arc(x,y,.78*size,.35*size,-28,32,142,ink,1.32,.66,delay,speed*.67,8)
        else:
            p.arc(x,y,rad*1.47,rad*.45,-26,165,211,B,1.81,.69,.03,speed,12)
        p.dustline([(x-.46*size,y+.37*size,2.1),(x-.53*size,y+.56*size,3.7),(x-.56*size,y+.72*size,1.94)],B,a)
        p.crystal(x+.49*size,y-.51*size,min(25,.185*size),G,delay+.076,-26,1.47,.87)
    elif m in ('halo','call','pulse','coil'):
        angle=-31 if m!='pulse'else 19
        p.arc(x,y,rad*1.34,rad*.63,angle,119,249,ink,1.92,.77,a,speed,19*side)
        p.arc(x,y,rad*1.41,rad*.69,angle,12,103,G,1.19,.66,a+.08,speed*.82,19*side)
        p.flare(x-.73*rad,y+.56*rad,.191*size,G,a+.155,22)
        if m in ('halo','coil'):
            x1,y1,em1,ink1,t1=hot[-1]
            p.crystal(x1+em1*.49,y1+em1*.44,min(23,.206*em1),ink1,t1+.09,-27,1.52)
            p.dustline([(x+.57*size,y-.37*size,3.),(x+.44*size,y-.63*size,1.84),(x+.12*size,y-.73*size,2.09)],G,.05)
    elif m=='flake':
        p.arc(x,y,rad*1.16,rad*.81,-37,143,215,ink,1.69,.68,.06,speed,-14)
        p.crystal(x+.55*size,y-.42*size,max(15,.273*size),ink,a,31,1.79,.96)
        p.crystal(x-.42*size,y+.5*size,max(10,.11*size),G,a+.14,-29,1.46,.92)
        p.dustline([(x-.62*size,y+.28*size,2.92),(x-.68*size,y+.49*size,1.74),(x-.66*size,y+.63*size,2.14)],B,.04)
    elif m=='tide':
        p.curve([w*.04,h*.68,w*.37,h*.43,w*.59,h*.794,w*.96,h*.54],ink,1.6,.76,.19,speed*1.15)
        p.flare(x+.51*size,y-.39*size,16,G,a+.05)
        p.crystal(x-.59*size,y+.34*size,min(24,.163*size),ink,a+.21,23,1.49)
    elif m=='break':
        p.rays(x,y,rad*1.07,rad,104,238,11,ink,a+.08,rad*.45,-8)
        p.arc(x,y,rad,rad*1.36,54,43,113,ink,1.9,.66,a,speed*.77,-16)
        p.flare(x-.44*size,y-.46*size,.17*size,G,a+.08,18)
        p.flare(x+.53*size,y+.31*size,.083*size,G,a+.22,31)
    else:
        if v:
            xx=base
            p.curve([xx-3,.054*h,xx+22,.31*h,xx-26,.58*h,xx+5,.944*h],ink,1.53,.71,0.,speed*1.24)
            if m=='mirror':
                x2,y2,em2,ink2,d2=hot[-1]
                p.arc(x2,y2,rad*1.13,rad*.77,41,31,171,ink2,1.68,.72,d2,speed,7)
        else:
            p.curve([.124*w,base,w*.389,base+9,w*.52,base-13,w*.92,base],ink,1.5,.75,.045,speed)
        p.crystal(x+.51*size,y-.43*size,min(24,.219*size),ink,max(.05,a),-26,1.53,.86)
        p.flare(x-.45*size,y+.34*size,13,G,a+.12,21)
    if d>=2.61:
        first=next((p0 for p0 in p.pens if p0.measure is not None and p0.measure.getLength()>51),None)
        if first:p.comet=(first,min(.6,d*.107),min(3.05,d*.61))

def sizing(r):
    v=r['layout']=='v';jp=r['ja'].split('|')
    x0,y0,x1,y1=r['box'];w=x1-x0;h=y1-y0
    cross,along=(w,h) if v else(h,w)
    cn=r['zh'];n=len(jp)
    def bw(ch):
        if ch=='…':return .74
        if ch in '！？':return .64
        if ch in 'ぁぃぅぇぉゃゅょっャュョェゥィ':return .73
        if ch in r['accent']:return 1.395 if len(r['accent'])<3 else 1.255
        if ord(ch)>=0x4e00:return 1.055
        return .988
    def zh(ch):return .56 if ch in '，。、“”！？：；《》'else (.71 if ch=='…' else 1.)
    maxadv=max(sum(bw(ch)for ch in word) for word in jp)
    z=min(44.,(along-23.)/(sum(zh(ch)for ch in cn)+len(cn)*.12))
    # The translation keeps a constant scale through the sequence whenever the shortest cut allows it.
    em=min(r['em'],(along-29)/maxadv,(cross-24-z)/(n*1.35+.19))
    z=min(z,max(32.,em*.64))
    em=min(r['em'],(along-28)/maxadv,(cross-18-z)/(n*1.33+.21))
    if em<46:raise ValueError('Spread needs more room: '+r['id']+' '+str(round(em,1)))
    return w,h,em,z,jp,bw
@lru_cache(None)
def build(key):
    r=score[key];v=r['layout']=='v';m=r['motif']
    w,h,em,z,jp,bw=sizing(r)
    p=st._Plate.__new__(st._Plate)
    p.i=100+list(score).index(key)
    p.start=r['in'];p.end=r['out'];p.d=d=p.end-p.start
    p.src=r['ja'].replace('|','');p.seen='';p.zh=r['zh']
    p.letters=[];p.pens=[];p.w=w;p.h=h;p.comet=None;p.zend=0
    n=len(jp);src=p.src
    cross,along=(w,h)if v else(h,w)
    columns=n*em*1.343
    channel=columns+.215*em+z
    edge=.5*(cross-channel)
    lane0=(cross-edge-.5*z if not v else edge+.5*z)
    axis=(edge+em*.671 if not v else cross-edge-em*.671)
    # Delay the change in line until the intake before the next stress. Avoid forcing
    # the viewer to sound out a rapid sentence one character at a time.
    hits=attacks(r)
    wind=-1 if m in ('mirror','ring','veil','tide','tear','drop')else 1
    p.flow((4 if v else 13)*wind,(-14 if v else 6),.013 if m!='burst'else .039,0,wind)
    hot=[];idx=0
    for j,word in enumerate(jp):
        widths=[bw(ch)*em for ch in word]
        length=sum(widths)
        spare=max(0.,along-length-21)
        tilt=(j-(n-1)*.5)*min(.89*em,spare*.55)
        start=(along-length)*.5+clamp(tilt,-spare*.5,spare*.5)
        if v and len(word)<3 and n>=2:start=min(start,.178*along)
        if v and m=='tear'and j==1:start=max(16,start-.07*along)
        if not v and m in ('burst','impulse','break')and n>1:
            start=clamp(start+(-.74 if j==0 else .11)*em,14,max(14.,along-length-13))
        if v and m=='drop' and j==0:start*=.78
        center=axis+(-1 if v else 1)*em*j*1.343
        stride=min(.077,d*.27/max(len(src),1))
        for k,(ch,adv) in enumerate(zip(word,widths)):
            color=accent(r,ch,j);hi=color!=K
            size=em*(1.32 if hi and len(r['accent'])<3 else (1.203 if hi else (.992 if ord(ch)>=0x4e00 else .94)))
            if ch in 'ぁぃぅぇぉゃゅょっャュョェゥィ':size=.88*em
            if ch in '…！？':size=.846*em
            f=k/max(len(word)-1,1)
            shift=em*(.066*sin(j+f*pi*1.58) if n>1 else .119*sin(.36+f*pi*1.55))
            if m in ('tide','answer','ring'):shift=em*(.114 if m=='ring' else -.126)*cos(f*pi*1.65)
            if v and ch in 'っゃゅょェィ':shift+=.105*em
            if not v and ch in 'っゃゅょェィ':shift+=.085*em
            offset=start+adv*.5;start+=adv
            x,y=(center+shift,offset)if v else(offset,center+shift)
            angle=(90 if v and ch in '…ー'else (sin(1.61*k+.84*j+.31)*3.2+(-3 if hi else 0.)))
            hit=hits.get(idx)
            mark=next((v1 for a,v1 in reversed(list(hits.items())) if a<=idx),0.)
            moment=stride*idx
            if d>=1.86:
                q=max([a for a in hits if a<=idx],default=0)
                delay=max(0.,mark-(.42 if d>2.8 else .21))
                moment=max(moment,min(delay+.034*(idx-q),d*.54+.02*k))
                if m in ('impulse','burst'):moment=max(moment,min(d*.53,mark-.107+.035*(idx-q)))
            if key=='F22':
                if j==0:x-=7
                if j==1:x+=31
                if j==2:x-=52
                if j==3:x-=43
                if ch=='愛':size*=1.17
            if k==0 and j==0:moment=0.
            if d<1.22:moment=min(moment,.081)
            dusty=hi and d>=1.84 and (not hot or ch in '忘涙愛笑')
            p.place([(x,y,size,color,angle)],motion=motion(r,hi,j),at=moment,hot=[0]if hi else[],dust=[0]if dusty else[])
            if hi:hot.append((x,y,size,color,moment))
            idx+=1
    if not hot:
        z0=p.letters[0];hot=[(z0.x,z0.y,z0.size,B,0.)]
    # Chinese is one plain phrase, with neither a karaoke sweep nor colored emphasis.
    cnx,cny=(lane0,along*.514)if v else(along*.5,lane0)
    if key=='F22':cny-=17;cnx-=4;z=min(z,37.5) if r.get('custom_zh') else 37.5
    p.sub(cnx,cny,z,0,v,at=(.41 if key=='F22'else min(.122,d*.066)))
    e=p.letters[-1];e.path=translation(p.zh,z,min(5.6,.106*z),v)
    p.zend=e.path.countPoints()
    base=lane0+(.5*z+.11*em)*(1 if v else -1)
    ornaments(p,r,hot,em,base)
    assert p.zend>0 and p.seen==src
    st._sync(p,spoken=hits)
    if key in ('F33','F34'):
        conf={K:0xfffaf8f3,R:0xffff9eb4,B:0xff96d7ff,G:0xffffdf9b}
        for e in p.letters:e.color=conf[e.color]
        for e in p.pens:e.ink=conf[e.ink]
    return p
def wing(c,t,key):
    # Take the outer arc from the station clock. A white index crosses the lit face as each speaker passes.
    row=score[key];age=t-row['in'];left=row['out']-t
    sign=1 if key=='F33'else -1
    f=step(0.,.148,age)*step(0.,.142,left)
    if f==0:return
    c.save()
    if sign<0:
        c.translate(1920.,0.);c.scale(-1.,1.)
    w=317+9*sin(pi*age/(row['out']-row['in']))
    extension=sign*row.get('dx',0)+max(0.,row.get('scale',1.)-1.)*(row['box'][2]-row['box'][0])*.5
    w+=max(-15.,extension)
    c.translate(-w*(1-f),0.)
    rail=sk.Path().moveTo(-35,-12).lineTo(w-59,-12)
    rail.cubicTo(w+21,304,w+21,738,w-59,1092).lineTo(-35,1092).close()
    c.drawPath(rail,st._paint(0xff050508,f*.994))
    tick=sk.Path().moveTo(w-68,-12)
    tick.cubicTo(w+12,304,w+12,738,w-68,1092)
    c.drawPath(tick,st._paint(0xffeeeaf3,.85*f,1.5))
    spot=step(.07,row['out']-row['in']-.075,age)
    ink=0xffffa8b8 if sign>0 else 0xff9ddfff
    for i in range(31):
        u=(i+.6)/31.;y=u*1080
        x=w-12-59*(2*u-1)**2
        glow=max(0.,1.-abs(u-(spot if sign==1 else 1.-spot))/.101)
        d=(9 if i%5==0 else 4)+glow*10
        c.drawLine(x,y,x-d,y+d*(2*u-1)*.18,st._paint(ink if glow else 0xffddd9d4,(.58+.42*glow)*f,2.4 if i%5==0 else 1.51))
    c.restore()
def draw(c,t,key):
    p=build(key)
    if key in ('F33','F34'):wing(c,t,key)
    st._draw_plate(c,p,t,box(key,t))
    if key in ('E14','F22') and '愛' in p.src:
        import math
        # The reply breaks the central pane. The pulse is led by the actual vowel of 愛.
        peak=82.23 if key=='F22'else 85.7
        u=step(peak-.053,peak+.768,t)
        if not 0<u<1:return
        e=p.letters[p.src.index('愛')]
        x0,y0,x1,y1=box(key,t)
        s=score[key].get('scale',1.)
        x=x0+e.x*s;y=y0+e.y*s
        rad=e.size*s*(.45+1.11*u)
        a=sin(pi*u)*(1.-u*.78)
        for j in range(11):
            angle=j*(2*pi/11)+.12+.174*u
            xx=x+rad*cos(angle);yy=y+rad*sin(angle)
            length=10+(19+14*sin(591.*j))*sin(pi*u)
            c.drawLine(xx,yy,xx+length*cos(angle),yy+length*sin(angle),st._paint(R,a,1.86))
            c.drawCircle(xx,yy,2.4+sin(j*81),st._paint(G,a))
        c.drawCircle(x,y,rad,st._paint(R,a*.85,2.31-u))
