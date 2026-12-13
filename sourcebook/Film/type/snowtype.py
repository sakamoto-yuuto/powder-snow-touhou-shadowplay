"""Timed type plates. Logical canvas 1920 x 1080, zero-based lyric indices."""
BOXES = {
    0:(1245,105,1825,960), # 粉雪
    1:(115,105,675,960),
    2:(135,635,1575,1010),
    3:(1130,220,1830,885),
    4:(855,75,1815,665),
    5:(100,100,685,958),
    6:(110,280,955,930),
    7:(210,55,1670,439),
    8:(88,90,750,980),
    9:(1040,525,1830,990),
   10:(1110,100,1820,980),
   11:(225,611,1685,1010),
   12:(1160,91,1818,967),
   13:(88,129,893,916),
   14:(235,267,1685,814),
   15:(171,574,1749,1016),
   16:(100,87,733,965),
   17:(1050,118,1828,936),
   18:(85,105,932,783),
   19:(1250,100,1817,980),
   20:(791,54,1825,490),
   21:(90,115,890,851),
   22:(1050,85,1828,615),
   23:(98,97,757,975),
   24:(168,150,1752,740),
   25:(1125,98,1825,942),
   26:(154,539,1766,1015),
   27:(1072,103,1831,827),
   28:(97,486,877,970),
   29:(1101,93,1822,937),
   30:(130,76,1640,486),
   31:(92,94,751,975),
   32:(129,206,1791,878),
   33:(1071,87,1825,967),
   34:(110,210,904,918),
   35:(765,94,1155,979),
   36:(1160,118,1823,936),
   37:(127,481,1793,1004),
}

from dataclasses import dataclass
from functools import lru_cache
import json
from math import sin, cos, pi, radians
from pathlib import Path
import os

import numpy as np
import skia as sk

# The master time line and all displayed text come from the local performance.
_SCORE = json.loads((Path(__file__).resolve().parents[1] / 'music' / 'score.json').read_text('utf-8-sig'))
LINES = _SCORE['lines']
assert len(LINES) == len(BOXES)
_BEATS = _SCORE['beats']
_FRAME = BOXES.copy()

K, R, B, G = 0xff09090b, 0xff7a1c36, 0xff145171, 0xff805423
_FONTS = {
    'kana': ('yumindb.ttf',0),
    'kanji': ('NotoSerifJP-VF.ttf',570),
    'hero': ('NotoSerifJP-VF.ttf',800),
    'zh': ('NotoSerifSC-VF.ttf',590),
    'song': ('GARAIT.TTF',0),
    'roman': ('BASKVILL.TTF',0),
}
CRANE = False

def _step(v):
    return 0. if v<0 else 1. if v>1 else v*v*(3-2*v)

def _paint(ink,alpha,stroke=0):
    p=sk.Paint(AntiAlias=True,Color=ink)
    p.setAlphaf(max(0.,min(1.,alpha)))
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeWidth(stroke)
    return p

@lru_cache(None)
def _font(family):
    name,weight=_FONTS[family]
    face=sk.Typeface.MakeFromFile(str(Path(os.environ.get('WINDIR','system'))/'Fonts'/name))
    if face is None:
        raise FileNotFoundError(name)
    if weight:
        v=sk.FontArguments.VariationPosition
        coords=v.Coordinates([v.Coordinate(0x77676874,weight)])
        face=face.makeClone(sk.FontArguments().setVariationDesignPosition(v(coords)))
    f=sk.Font(face,1000)
    f.setLinearMetrics(True)
    f.setHinting(sk.FontHinting.kNone)
    f.setSubpixel(True)
    return f

@lru_cache(None)
def _glyph(ch,family):
    f=_font(family)
    gid=f.unicharToGlyph(ord(ch))
    if not gid:
        raise ValueError(f'{family}: missing glyph {ch!r}')
    return f.getPath(gid),f.getWidths([gid])[0]

def _outline(text,family,size,track=0,vertical=False,baseline=False):
    # Work at 1000 units/em. Preserve bearings within words and in the translation.
    s=size/1000
    x=y=0.
    p=sk.Path()
    for j,ch in enumerate(text):
        g,w=_glyph(ch,family)
        if g and not ch.isspace():
            p.addPath(g,x,y)
        if vertical:
            y+=1000+track/s if not ch.isspace() else 510
        else:
            x+=w+track/s
    b=p.computeTightBounds()
    p.offset(-b.centerX(),0 if baseline else -b.centerY())
    p.transform(sk.Matrix.Scale(s,s))
    return p

@dataclass
class _Element:
    path:sk.Path
    x:float
    y:float
    angle:float
    color:int
    size:float
    start:float
    motion:str
    hot:bool=False
    dust:object=None
    lyrics:bool=True

@dataclass
class _Pen:
    path:sk.Path
    ink:int
    width:float
    opacity:float
    delay:float
    span:float
    turn:float
    x:float
    y:float
    measure:object=None

def _debris(path,seed,n):
    # Particle origins are sampled from actual stems, never a rectangle around the word.
    rng=np.random.default_rng(seed)
    b=path.computeTightBounds()
    k=125/max(b.width(),b.height())
    s=sk.Surface(128,128)
    c=s.getCanvas()
    c.clear(0)
    c.translate(1,1)
    c.scale(k,k)
    c.translate(-b.left(),-b.top())
    c.drawPath(path,_paint(K,1))
    y,x=np.nonzero(s.makeImageSnapshot().toarray()[:,:,3]>50)
    which=rng.integers(0,len(x),n)
    return ((x[which]-.5)/k+b.left(),(y[which]-.5)/k+b.top(),
            rng.normal(0,1,n),rng.normal(0,1,n),rng.random(n))

class _Plate:
    """One hand-set spread. Coordinates are in the local box at design size."""
    def __init__(self,i):
        self.i=i
        line=LINES[i]
        self.start=line['start']
        self.end=line['end']
        self.d=self.end-self.start
        self.src=line['jp'].replace(' ','')
        if line.get('edited_jp') and line['jp'][0].isascii():
            self.replacement=iter(line['jp'].split(' '))
        self.zh=line['zh']
        self.seen=''
        x0,y0,x1,y1=_FRAME[i]
        self.w,self.h=x1-x0,y1-y0
        self.letters=[]
        self.pens=[]
        self.drift=(0,0,0)
        self.beat=0.
        self.wind=0
        self.comet=None
        self.zend=0

    def place(self,settings,*,motion='glide',at=0,step=.065,hot=(),dust=()):
        for j,s in enumerate(settings):
            x,y,size,*extra=s
            ink,angle,family=(extra+[K,0,None][len(extra):])
            n=len(self.seen)
            ch=self.src[n]
            self.seen+=ch
            accent=(j in hot or ink!=K)
            if not family:
                family='hero' if accent else ('kana' if ord(ch)<0x4000 else 'kanji')
            p=_outline(ch,family,size)
            debris=_debris(p,self.i*50+n,min(660,int(1.9*size))) if j in dust else None
            self.letters.append(_Element(p,x,y,angle,ink,size,at+j*step,motion,accent,debris))

    def word(self,text,x,y,size,f='song',color=K,angle=0,at=0,motion='script',track=1,dust=False):
        # Original count drives the hand-placed musical attacks, even with a correction.
        units=len(text.replace(' ',''))
        p=_outline(text,f,size,track,baseline=True)
        if hasattr(self,'replacement'):
            swap=' '.join(next(self.replacement)for _ in text.split(' '))
            if swap!=text:
                old=p.computeTightBounds()
                p=_outline(swap,f,size,track,baseline=True)
                now=p.computeTightBounds()
                # Preserve the baseline, word slots, illustration and neighbouring descenders.
                k=min(1.,(old.width()+size*.071)/max(1.,now.width()),
                      (old.height()+size*.19)/max(1.,now.height()))
                if k<.64:raise ValueError('Replacement too wide for the original lettering')
                if k<1.:p.transform(sk.Matrix.Scale(k,k))
                text=swap
        self.seen+=text.replace(' ','')
        debris=_debris(p,5000+self.i*100+len(self.seen),480) if dust else None
        self.letters.append(_Element(p,x,y,angle,color,size,at,motion,color!=K,debris))
        self.letters[-1].units=units

    def sub(self,x,y,size=45,track=8,v=False,at=.22):
        p=_outline(self.zh,'zh',size,track,vertical=v)
        if self.i<100 and LINES[self.i].get('edited_zh'):
            # Fit a longer replacement within the original translation's hand-set line.
            old=_outline(LINES[self.i]['edited_zh'],'zh',size,track,vertical=v)
            def length(path):
                b=path.computeTightBounds()
                return b.height() if v else b.width()
            k=min(1.,(length(old)+min(30.,.4*size))/max(1.,length(p)))
            if k<1.:
                if k*size<23.:raise ValueError('Translation too long')
                p.transform(sk.Matrix.Scale(k,k))
        self.letters.append(_Element(p,x,y,0,K,size,at,'subv' if v else 'sub',lyrics=False))
        self.zend=p.countPoints()

    def pen(self,path,ink=K,w=1.6,a=.65,at=0,span=.9,turn=0,x=0,y=0):
        m=sk.PathMeasure(path,False) if span else None
        self.pens.append(_Pen(path,ink,w,a,at,span,turn,x,y,m))

    def curve(self,pts,ink=K,w=1.65,a=.68,at=0,span=1.2):
        p=sk.Path().moveTo(*pts[:2])
        for j in range(2,len(pts),6):
            p.cubicTo(*pts[j:j+6])
        self.pen(p,ink,w,a,at,span)

    def arc(self,x,y,rx,ry,angle,start,sweep,ink=K,w=1.6,a=.64,at=0,span=1.1,turn=0):
        p=sk.Path().addArc(sk.Rect.MakeLTRB(-rx,-ry,rx,ry),start,sweep)
        p.transform(sk.Matrix.RotateDeg(angle))
        self.pen(p,ink,w,a,at,span,turn,x,y)

    def flare(self,x,y,h,ink=G,at=0,angle=0,thin=.34):
        p=sk.Path().moveTo(0,-h)
        dx=h*thin
        # Slender engraved four-tip flare.
        for u,v in ((dx,0),(0,h),(-dx,0),(0,-h)):
            p.quadTo(0,0,u,v)
        p.close()
        p.transform(sk.Matrix.RotateDeg(angle))
        self.pen(p,ink,0,.92,at,0,0,x,y)

    def dustline(self,points,ink=G,at=.05):
        for j,(x,y,r) in enumerate(points):
            p=sk.Path().addCircle(0,0,r)
            self.pen(p,ink,0,.80,at+.09*j,0,0,x,y)

    def crystal(self,x,y,r,ink=B,at=.1,turn=18,w=1.6,a=.76):
        p=sk.Path()
        for j in range(6):
            q=sk.Path().moveTo(0,0).lineTo(0,-r)
            for h,d in ((.38,.30),(.68,.17)):
                q.moveTo(-d*r,-(h+d*.9)*r).lineTo(0,-h*r).lineTo(d*r,-(h+d*.9)*r)
            q.moveTo(-.15*r,-.25*r).lineTo(.15*r,-.25*r)
            p.addPath(q,sk.Matrix.RotateDeg(j*60))
        self.pen(p,ink,w,a,at,0,turn,x,y)

    def rays(self,x,y,rx,ry,low,high,n,ink,at=.15,delta=40,angle=0):
        p=sk.Path()
        for j in range(n):
            t=radians(low+(high-low)*j/(n-1))
            d=delta*(.3+.7*(j%3==0)+.22*cos(3.4*j))
            p.moveTo(rx*cos(t),ry*sin(t)).lineTo((rx+d)*cos(t),(ry+d)*sin(t))
        p.transform(sk.Matrix.RotateDeg(angle))
        self.pen(p,ink,1.6,.56,at,0,3,x,y)

    def flow(self,x,y,zoom=0,beat=0,wind=0):
        self.drift=(x,y,zoom)
        self.beat=beat
        self.wind=wind
        return self

@lru_cache(None)
def _build(i):
    p=_Plate(i)
    # The two vertical lines take turns leaning into the wind.
    if i==0:  # 580 x 855
        p.place([(370,98,158,K,4),(313,304,213,B,-7),(305,456,83,K,-4),
                 (335,563,121),(368,682,86,K,4),(366,780,83,K,8)],motion='snow',step=.105,dust=[1])
        p.sub(116,501,45,11,True)
        p.arc(309,298,201,82,-31,201,238,B,1.7,.64,.1,1.7,8)
        p.arc(309,298,207,87,-31,315,95,B,1.1,.52,.42,1.8,8)
        p.crystal(151,138,46,B,.24,-30,2.1)
        p.crystal(455,475,16,G,.72,35)
        p.flare(196,221,20,G,.37)
        p.dustline([(450,102,2),(469,123,4),(487,151,2.3),(483,214,2.9),(480,231,1.5)],B)
        p.flow(-14,18,-.018,1.3,-1)
    elif i==1:  # 560 x 855
        p.place([(395,108,174,K,-3),(375,260,93),(353,362,94,K,9)],motion='veil',step=.1)
        p.place([(216,331,143,B,6),(209,468,88),(224,565,86,K,-6),
                 (239,670,89,K,-3),(237,771,92,K,4)],motion='snow',at=.73,step=.115,dust=[0])
        p.sub(77,562,47,12,True)
        p.curve([144,7, 141,156, 73,234,123,331, 169,424,361,417,338,588,
                 318,721,292,762,319,851],B,1.55,.64,.02,2.1)
        p.crystal(324,676,33,B,1,30,1.7,.68)
        p.dustline([(98,292,2),(104,319,3),(118,346,4.2),(130,359,1.8)],G,.74)
        p.flow(6,31,.008,0,1)
    elif i==2:  # receiving hands
        p.place([(142,129,203,K,7),(306,179,97,K,8),(442,202,105,K,5),
                 (568,204,101),(683,171,94,K,-10)],motion='lift',step=.078)
        p.place([(833,123,170,B,-8),(980,98,100,K,-6),(1115,98,139),
                 (1248,119,102,K,9),(1367,152,90,K,17)],motion='lift',at=.9,step=.07,hot=[2])
        p.sub(853,309,46,14)
        p.curve([9,199,273,320, 539,310, 775,230,982,157, 1237,146, 1442,239],B,1.7,.62,.25,1.4)
        p.crystal(621,96,35,B,.68,-24,2)
        p.dustline([(514,110,2.2),(543,94,3.3),(568,91,1.5),(675,104,2.8)],G,.71)
        p.flow(28,-9,-.011,1.64,-1)
    elif i==3:  # 700 x 665 / a fracture through the snowflake
        p.place([(177,148,262,B,-6),(365,225,103,K,12)],motion='veil',step=.14,dust=[0])
        p.place([(284,396,203,R,7),(467,423,114,K,3),(598,394,114,K,-11)],
                motion='split',at=.88,step=.118)
        p.sub(378,568,46,13)
        p.curve([97,502,207,393,425,162,594,38],R,1.7,.73,.77,.34)
        p.curve([330,371,390,315,445,260,553,170],R,1.1,.58,1.03,.62)
        p.flare(553,70,24,R,1.06,43)
        p.flow(-9,-2,.048,1.49,1)
    elif i==4:  # 960 x 590 / a lens
        p.place([(79,288,87,K,-18),(166,244,85,K,-14),(261,217,87,K,-7),(352,210,78)],
                motion='gaze',step=.092)
        p.place([(522,226,225,K,6),(668,262,75,K,16),(747,312,85,K,22),
                 (819,365,86,K,26),(883,434,77,K,28)],motion='gaze',at=.85,step=.092,hot=[0],dust=[0])
        p.sub(413,461,44,11)
        p.arc(520,223,154,149,0,162,207,B,1.85,.66,.48,1.58,-16)
        p.arc(520,223,170,164,0,243,69,B,1.14,.6,.61,1.63,-16)
        p.flare(654,116,23,G,1.11,12)
        p.dustline([(743,155,3),(765,177,2),(786,207,1.8)],G,.86)
        p.flow(18,7,.008,1.6,-1)
    elif i==5:  # 585 x 858 / descending steps come to a stop
        p.place([(452,85,112),(452,205,100),(447,320,102),(432,425,95)],
                motion='step',step=.1)
        p.place([(256,244,148),(246,380,89),(228,515,154,R),(234,650,92),
                 (247,755,88)],motion='step',at=.86,step=.12)
        p.sub(83,550,45,11,True)
        p.curve([102,599,217,602,315,603,375,592],R,2.45,.82,1.31,.32)
        p.curve([340,366,335,451,336,561,336,621],R,1.45,.55,1.3,.4)
        p.dustline([(360,516,3),(360,548,3),(360,580,3)],R,.98)
        p.flow(-12,12,-.012,1.63)
    elif i==6:  # 845 x 650 / the memory unwinds
        p.place([(164,165,199,R,-5),(332,198,99,K,4),(500,193,187,K,-1),
                 (654,148,95,K,-16)],motion='spiral',step=.107,hot=[2],dust=[0])
        p.place([(321,381,106,K,19),(446,404,92,K,5),(564,406,100),
                 (676,379,99,K,-18),(768,315,94,K,-24)],motion='spiral',at=1.04,step=.08)
        p.sub(430,565,44,11)
        p.curve([14,251,31,371,433,218,485,300, 571,438,91,475,137,296,
                 159,211,276,263,278,331],R,1.65,.65,.22,2.4)
        p.flare(115,353,22,G,.62,-11)
        p.flare(281,65,14,G,.18)
        p.flow(20,-9,.027,1.6,1)
    elif i==7:  # 1460 x 384 / eyes travel up
        p.place([(199,190,235,B,-7),(416,183,107,K,-7),(594,153,156,K,-10),
                 (774,123,151,K,-6),(942,110,110),(1087,111,105,K,2),
                 (1227,131,110,K,9),(1350,171,101,K,18)],motion='rise',step=.085,dust=[0])
        p.sub(923,292,48,15)
        p.curve([12,249,402,474,698,80,1354,44],B,1.6,.52,.09,2.2)
        p.curve([484,273,588,236,729,200,812,175],B,1.35,.41,.38,1.45)
        p.flare(449,277,24,G,.6,23)
        p.flare(1268,56,19,B,1.02,5)
        p.flow(22,-21,-.008,1.49,1)
    elif i==8:  # 662 x 890 / three descending columns, read right to left
        p.place([(535,107,145,K,5),(538,237,85),(534,334,85),(534,432,86),
                 (532,532,79)],motion='step',step=.108)
        p.place([(359,215,129,B,-4),(360,337,80),(361,437,92),
                 (360,542,80),(359,659,116),(358,766,80)],motion='snow',step=.089,at=1.95,dust=[0])
        p.place([(208,412,86),(205,519,93),(201,633,95),(198,742,92)],motion='step',step=.13,at=4.19)
        p.sub(67,541,42,12,True)
        p.crystal(205,215,48,B,2.06,30,1.8)
        p.curve([60,850,172,826,372,836,492,717,566,642,574,589,649,579],G,1.6,.56,2.68,2.6)
        p.dustline([(449,779,2.8),(471,756,3.3),(488,751,2),(504,723,3.1)],G,4.13)
        p.flow(-16,21,.031,2.69,-1)
    elif i==9:   # 790 x 465 / in counterpoint to the vertical line
        p.word('PAPER',173,134,101,'roman',angle=-7)
        p.word('TURNS',482,125,164,'song',B,-7,.073)
        p.word('INTO',300,281,189,'song',K,-6,.108)
        p.word('LIGHT',629,254,138,'song',K,-6,.164)
        p.sub(429,388,45,11,at=.14)
        p.curve([40,346,275,284,557,302,763,255],B,1.7,.72,.12,.83)
        p.crystal(722,82,35,B,.2,18,1.78)
        p.flow(-11,12,-.04,.66,-1)
    elif i==10:  # 710 x 880 / a letter opened in three movements
        p.place([(570,121,182,R,1),(578,274,91),(578,389,93)],
                motion='veil',step=.13,dust=[0])
        p.place([(547,532,115),(544,667,117),(541,788,86)],motion='veil',at=1.19,step=.144)
        p.place([(359,104,93),(359,216,91),(357,322,92,K,-5),(337,428,92,K,4),
                 (318,526,86,K,5)],motion='gaze',at=3.94,step=.138)
        p.place([(187,431,152,K,-3),(186,587,97),(186,712,96)],motion='glide',at=6.37,step=.14,hot=[0])
        p.sub(56,476,43,10,True)
        p.arc(304,352,96,313,21,216,-186,R,1.55,.63,2.75,3.44,-7)
        p.flare(214,167,28,G,4.54,8)
        p.dustline([(187,221,2.7),(173,249,1.9),(164,271,3.6)],R,4.45)
        p.flow(-20,18,.025,4.51,1)
    # A large word blooms between the two singers.
    elif i==11:  # 1460 x 399
        p.place([(143,182,197,K,-4),(313,189,112),(460,179,115)],motion='wings',step=.067)
        p.place([(708,145,246,R),(920,141,114),(1069,122,107),
                 (1211,110,109),(1350,104,109)],motion='wings',at=.32,step=.063,dust=[0])
        p.sub(708,335,46,15)
        p.rays(699,143,160,132,135,244,10,G,.36,54)
        p.rays(699,143,159,131,302,397,10,G,.41,41)
        p.flare(539,256,18,R,.58,31)
        p.flow(1,-6,.045,.86,-1)
    elif i==12:  # 658 x 876
        p.place([(510,97,104),(501,209,91),(492,337,144,G,3),
                 (498,481,109),(500,610,99)],motion='rise',step=.108)
        p.place([(288,299,188,K,-6),(283,461,86),(256,629,208,B,-7),
                 (238,792,85)],motion='veil',step=.097,at=1.21,hot=[0],dust=[2])
        p.sub(71,404,45,12,True)
        p.arc(493,334,98,102,0,252,325,G,1.6,.59,.47,1.46,9)
        p.arc(258,617,182,102,-27,321,160,B,1.84,.63,1.61,1.75,-8)
        p.crystal(212,112,48,B,1.04,-26,1.9)
        p.flow(6,-13,-.03,1.98,-1)
    elif i==13:  # 805 x 787 / the line doubles back like a kiss
        p.place([(106,133,127),(218,154,75,K,6),(307,161,74),
                 (425,143,144,K,-9),(547,113,79,K,-6),(644,96,82)],
                motion='glide',step=.104)
        p.place([(236,352,239,R,4),(435,361,101)],motion='pulse',at=1.83,step=.13,dust=[0])
        p.place([(369,559,146,G,-4),(489,537,89),(601,509,89,K,-10),
                 (702,463,88,K,-18)],motion='lift',at=3.04,step=.12)
        p.sub(417,702,47,13)
        p.curve([4,318,179,163,406,281,543,324,632,353,726,312,748,209],R,1.9,.68,.96,2.8)
        p.curve([80,366,71,509,162,598,265,613],G,1.46,.61,1.89,1.7)
        p.flare(131,530,21,G,2.35,7)
        p.flare(708,239,12,R,1.41,13)
        p.flow(-16,-4,.037,2.19,1)
    elif i==14:  # 1450 x 547 / the first short attack
        p.place([(283,246,432,R,-6),(672,236,270,K,3),(986,201,259,K,4),
                 (1286,152,230,K,-8)],motion='burst',step=.032,dust=[0],hot=[1,2,3])
        p.sub(972,436,53,20,at=.085)
        p.curve([1,472,420,269,1015,14,1439,26],R,2.8,.82,0,.31)
        p.curve([498,464,754,335,1110,287,1449,288],K,1.4,.63,.12,.42)
        p.rays(258,236,254,226,124,224,14,R,.03,72)
        p.flow(1,0,-.076,.09,1)
    elif i==15:  # 1578 x 442 / a sweeping autograph
        p.word('A',155,279,291,'roman',angle=-5)
        p.word('SMALL',424,270,215,'song',K,-5,.102,track=2)
        p.word('TYPE',852,249,351,'song',R,-5,.38,track=2,dust=True)
        p.word('LAB',1301,214,272,'song',K,-5,.68,track=1)
        p.sub(687,370,47,15)
        p.curve([28,336,401,337,754,198,1046,270,1194,308,1350,346,1525,198],R,1.97,.72,.18,1.72)
        p.curve([836,289,1122,247,1380,419,1525,198],G,1.23,.62,.9,1.36)
        p.flare(1438,271,20,G,1.56,15)
        p.flow(34,-6,.009,1.67,1)

    # 第二景　The reply starts on the other side. Red becomes gold.
    elif i==16:  # 633 x 878
        p.place([(344,116,164,K,-6),(397,310,223,R,6),(347,479,87),
                 (305,624,170,K,-4),(289,775,97)],motion='spiral',step=.128,dust=[1],hot=[3])
        p.sub(111,433,47,15,True)
        p.arc(399,308,193,94,40,26,285,R,1.7,.62,.18,1.66,-10)
        p.crystal(523,138,36,G,.39,-30,1.8)
        p.crystal(163,207,20,R,.16,24,1.5)
        p.flare(542,516,21,R,.9,-25)
        p.flow(20,24,-.017,1.33,1)
    elif i==17:  # 778 x 818 / cascade
        p.place([(122,122,102,K,4),(258,143,90,K,10),(381,189,101,K,23),
                 (504,252,107,K,29)],motion='snow',step=.091)
        p.place([(182,369,220,B,7),(363,397,93,K,13),(464,460,90,K,27),
                 (564,553,93,K,27),(660,660,95,K,27)],motion='snow',step=.129,at=.9,dust=[0])
        p.sub(276,649,48,13)
        p.curve([29,216,333,196,556,370,758,688],B,1.7,.58,.12,1.79)
        p.curve([403,16,591,90,672,214,734,397],B,1.24,.48,.41,1.79)
        p.crystal(602,150,34,B,.61,35,1.82)
        p.crystal(679,281,18,G,1.21,30)
        p.dustline([(373,526,3.3),(401,546,2.4),(417,574,1.6)],B,1.43)
        p.flow(11,25,.02,1.69,1)
    elif i==18:  # 847 x 678 / sunlight
        p.place([(228,214,288,G,-4),(473,210,119,K,-11),(637,171,123,K,-14)],
                motion='pulse',step=.13,dust=[0])
        p.place([(280,446,113,K,7),(429,458,107),(570,438,117,K,-12),
                 (709,396,105,K,-15)],motion='lift',at=.92,step=.095)
        p.sub(439,597,46,12)
        p.rays(226,211,177,169,96,322,32,G,.23,54)
        p.arc(225,217,166,160,0,110,220,G,1.45,.51,.14,1.31,10)
        p.flare(668,265,29,R,1.22,12)
        p.dustline([(706,230,2),(728,209,3.3),(740,183,1.7)],R,1.2)
        p.flow(-7,-12,.038,.58,1)
    elif i==19:  # 567 x 880 / mirrored strands
        p.place([(414,121,190,R,-4),(391,280,94),(377,395,102),
                 (384,503,87)],motion='veil',step=.123,dust=[0])
        p.place([(231,354,143),(211,487,94),(199,626,105),(211,762,99)],
                motion='glide',step=.114,at=1.02)
        p.sub(64,489,43,11,True)
        p.curve([124,28,276,237,31,189,301,512,459,701,276,800,338,862],R,1.54,.61,.13,2.23)
        p.curve([298,36,223,225,425,172,250,522,181,660,314,782,309,843],G,1.47,.56,.33,2.58)
        p.flare(348,684,21,G,1.7,8)
        p.flow(-10,16,.008,1.82,-1)
    elif i==20:  # 1034 x 436 / a smile
        p.place([(187,157,248,G,8),(414,208,121,K,8),(579,217,116,K,-4),
                 (739,184,112,K,-17),(878,115,105,K,-25)],
                motion='lift',step=.079,dust=[0])
        p.sub(546,369,46,13,at=.15)
        p.curve([24,211,251,361,825,383,1009,50],G,1.93,.68,.1,1.1)
        p.flare(861,245,25,G,.55,25)
        p.dustline([(159,307,2.1),(186,319,4.1),(241,331,2.7)],R,.29)
        p.flow(11,-16,.056,.63,1)
    elif i==21:   # 800 x 736 / lines of a conversation
        p.place([(145,154,217,R,-4),(321,182,90),(432,193,90,K,-3),(552,189,92)],
                motion='gaze',step=.122,dust=[0])
        p.place([(433,334,96),(550,320,96,K,-12),(670,282,93,K,-12)],
                motion='rise',at=1.1,step=.122)
        p.place([(237,486,121,K,8),(396,501,114),(547,483,109,K,-10),
                 (685,436,99,K,-17)],motion='glide',at=3.45,step=.14)
        p.sub(391,659,46,14)
        p.curve([270,280,147,369,333,439,647,355],R,1.8,.67,.91,1.55)
        p.curve([168,271,97,312,55,403,104,474],G,1.38,.63,1.1,1.38)
        p.curve([145,264,65,302,24,412,82,499],G,1.58,.55,1.26,1.55)
        p.flare(710,122,23,R,1.79,-15)
        p.flow(20,10,-.022,3.93,1)
    elif i==22:  # 778 x 530 / the answer travels down
        p.word('PAPER',165,140,98,'roman',angle=4)
        p.word('TURNS',484,185,171,'song',B,4,.13,track=.5,dust=True)
        p.word('INTO',277,316,174,'song',K,4,.29)
        p.word('LIGHT',603,346,146,'song',K,4,.44)
        p.sub(378,458,44,11)
        p.curve([29,107,111,195,358,220,748,238],B,1.55,.59,.06,1.4)
        p.crystal(700,110,32,B,.3,27,1.84)
        p.flare(91,347,14,G,.56,7)
        p.flow(4,24,.018,.89,1)
    elif i==23:  # 659 x 878 / the thread finds the heart
        p.place([(509,103,158),(510,250,95),(509,357,94)],motion='gaze',step=.145,hot=[0])
        p.place([(503,514,159,R,-3),(499,667,98),(504,785,89)],
                motion='pulse',at=1.19,step=.134)
        p.place([(258,197,215,R,-5),(261,371,91),(266,474,87)],
                motion='spiral',at=3.83,step=.13,dust=[0])
        p.place([(271,598,118),(269,708,84),(269,808,82)],
                motion='veil',at=6.18,step=.13)
        p.sub(64,551,45,13,True)
        p.curve([591,581,337,724,409,154,227,53,83,-26,13,213,240,333],
                R,1.9,.65,1.26,3.31)
        p.curve([34,219,99,62,236,19,329,82],G,1.42,.61,3.73,1.48)
        p.flare(117,137,17,G,4.21,19)
        p.dustline([(87,252,1.9),(101,267,3.8),(123,286,2.4)],R,4.33)
        p.flow(-16,-6,.031,4.46,-1)
    # 終曲　Two voices meet on 夢 and the final English line unspools.
    elif i==24:  # 1584 x 590 / a moon in a dream
        p.place([(170,225,172,K,7),(326,268,108,K,10),(470,300,117,K,4)],
                motion='wings',step=.07)
        p.place([(789,253,431,B,-5)],motion='pulse',at=.32,dust=[0])
        p.place([(1094,269,106,K,-7),(1239,203,175,K,-9),(1384,156,101,K,-14),
                 (1501,112,88,K,-20)],motion='wings',at=.48,step=.079)
        p.sub(1034,518,48,15)
        p.arc(782,242,356,170,-22,145,277,B,2.16,.68,.15,1.19,16)
        p.arc(782,242,395,180,-22,257,174,G,1.5,.61,.39,1.57,17)
        p.flare(510,454,32,B,.79,15)
        p.flare(1067,52,25,G,1.12,22)
        p.dustline([(388,436,3.3),(427,457,2.1),(453,459,4),(497,465,2.1)],G,.86)
        p.flow(3,0,.052,.83,-1)
    elif i==25:  # 700 x 844 / two orbits
        p.place([(556,86,95),(557,190,88),(559,319,138),(544,473,124),
                 (535,608,98)],motion='veil',step=.114)
        p.place([(283,188,201,B,5),(282,350,94),(286,495,168,K,-5),
                 (297,681,172,K,4)],motion='spiral',at=.96,step=.14,dust=[0],hot=[2,3])
        p.sub(68,456,44,12,True)
        p.arc(315,578,181,178,0,154,215,B,1.6,.55,1.2,1.8,16)
        p.arc(309,578,204,64,23,295,249,G,1.94,.66,1.52,1.36,-7)
        p.flare(495,685,25,G,2.1,10)
        p.flow(-16,-14,.01,1.87,1)
    elif i==26:  # 1612 x 476 / a cold line stretching between two fingertips
        p.place([(86,157,93,K,10),(192,179,85,K,10),(323,196,142),
                 (486,206,136),(617,200,82),(718,186,81)],motion='glide',step=.113)
        p.place([(852,146,159,B,-5),(1018,129,137,K,-2),(1151,153,83)],
                motion='wings',at=1.89,step=.099)
        p.place([(1301,198,174,B,8),(1442,249,88,K,18),(1528,314,75,K,24),
                 (1504,405,73,K,7)],motion='snow',at=3.03,step=.116,dust=[0])
        p.sub(698,397,44,11)
        p.curve([53,257,473,433,904,158,1283,289],B,1.9,.73,.17,2.36)
        p.curve([245,330,518,393,828,176,1136,241],B,1.1,.54,1.75,1.77)
        p.crystal(1142,294,35,B,2.44,-32,1.9)
        p.dustline([(1289,343,3),(1316,355,2),(1339,371,4.2)],B,3.27)
        p.flow(7,4,.032,3.58,1)
    elif i==27:  # 759 x 724
        p.place([(239,216,351,B,6),(531,260,169,K,10),(399,465,179,K,-7),
                 (599,493,157,K,8)],motion='split',step=.051,hot=[1,2,3],dust=[0])
        p.sub(365,642,48,15,at=.105)
        p.arc(241,211,225,221,0,37,206,B,2.31,.67,.015,.58,-16)
        p.arc(240,211,245,239,0,52,151,G,1.3,.65,.078,.72,-18)
        p.flare(188,440,30,B,.2,15)
        p.flow(5,0,-.065,.34,-1)
    elif i==28:  # 780 x 484 / two lines float up
        p.word('A',132,175,161,'roman',angle=-8)
        p.word('SMALL',342,155,162,'song',K,-8,.12)
        p.word('TYPE',280,345,235,'song',R,-8,.29,dust=True)
        p.word('LAB',595,296,205,'song',K,-8,.53)
        p.sub(391,425,46,14)
        p.curve([43,372,321,358,643,257,752,340],R,1.73,.67,.48,1.31)
        p.flare(525,112,22,G,.46,11)
        p.flow(20,-12,.024,.9,1)
    elif i==29:  # 721 x 844
        p.place([(536,134,214,K,-4),(538,307,105),(533,434,98)],
                motion='rise',step=.112,hot=[0])
        p.place([(289,219,248,R,4),(277,402,93),(275,519,90),(280,622,88),
                 (298,735,93)],motion='pulse',at=.68,step=.102,dust=[0])
        p.sub(77,546,47,13,True)
        p.curve([666,698,625,582,266,559,166,327,58,77,363,-25,377,126],
                R,1.71,.57,.29,1.94)
        p.flare(516,579,28,G,1.14,8)
        p.dustline([(549,597,1.9),(565,614,3.6),(586,632,2.2)],R,1.36)
        p.flow(-10,-16,.043,1.35,-1)
    elif i==30:  # 1510 x 410 / return of the white sun
        p.place([(114,204,97,K,-13),(253,175,99,K,-13),(426,121,150,G,-7),
                 (596,112,124),(738,127,96,K,10)],motion='rise',step=.097)
        p.place([(937,186,195,K,9),(1108,217,90,K,3),(1282,211,218,B,-7),
                 (1437,173,91,K,-14)],motion='lift',at=1.03,step=.114,dust=[2],hot=[0])
        p.sub(605,346,47,15)
        p.rays(426,119,108,104,97,245,19,G,.23,40)
        p.curve([0,120,535,-206,1047,257,1498,56],B,1.69,.61,.29,1.96)
        p.crystal(1149,87,37,B,1.32,42,1.85)
        p.flow(12,12,-.027,1.93,1)
    elif i==31:  # 659 x 881 / two lips, two columns
        p.place([(515,98,144),(515,223,81),(512,315,80),(494,432,135,K,-4),
                 (486,555,83),(487,658,85)],motion='snow',step=.121)
        p.place([(266,256,213,R,4),(271,415,76)],motion='pulse',at=1.78,step=.14,dust=[0])
        p.place([(265,534,135,G,-3),(266,651,79),(265,736,76),
                 (261,816,71)],motion='veil',at=2.95,step=.128)
        p.sub(65,439,45,12,True)
        p.curve([138,112,405,112,461,336,346,546,302,630,395,753,536,749],
                R,1.8,.65,1.19,2.52)
        p.curve([100,174,196,121,345,376,445,391,559,407,634,342,618,259],
                G,1.32,.58,1.46,2.18)
        p.flare(362,494,22,G,2.52,11)
        p.flow(11,-12,.028,2.33,-1)
    elif i==32:  # 1662 x 672 / expansion from the last downbeat
        p.place([(354,292,529,R,-7),(835,240,329,K,2),(1182,293,319,K,9),
                 (1490,399,247,K,14)],motion='burst',step=.024,hot=[1,2,3],dust=[0])
        p.sub(960,559,53,21,at=.102)
        p.rays(348,295,316,299,112,247,25,G,.09,81)
        p.curve([19,577,488,217,1251,7,1606,199],R,2.57,.68,.01,.48)
        p.curve([26,617,507,225,1053,-10,1616,169],R,1.5,.52,.07,.6)
        p.flare(667,256,32,G,.24,41)
        p.flow(19,2,.065,.28,1)
    elif i==33:  # 754 x 880 / reprise of the first powder snow call
        p.place([(524,99,162,K,-4),(550,305,189,B,4),(543,438,82,K,3),
                 (514,539,87),(482,642,88),(453,754,84,K,6)],
                motion='snow',step=.116,dust=[1])
        p.place([(253,261,115,K,-2),(256,396,117),(262,540,119,K,3),
                 (270,681,117)],motion='rise',at=1.22,step=.129)
        p.sub(76,449,45,14,True)
        p.arc(551,285,213,86,-34,13,233,B,1.96,.65,.15,1.7,15)
        p.crystal(285,94,46,B,.63,27,2.11)
        p.crystal(645,655,25,G,1.14,-40,1.57)
        p.dustline([(666,515,2.4),(676,539,3.8),(676,578,2.2)],B,.69)
        p.flow(-21,16,-.018,1.87,-1)
    elif i==34:  # 794 x 708 / glint
        p.place([(149,153,166,K,6),(309,178,102,K,3),(445,169,103),
                 (566,142,93,K,-12)],motion='glide',step=.1)
        p.place([(251,394,207,B,-7),(489,373,226,K,-5),(689,356,100)],
                motion='veil',at=1.16,step=.132,dust=[0],hot=[1])
        p.sub(407,604,46,13)
        p.flare(614,226,64,G,1.42,13,.29)
        p.flare(659,190,25,B,1.6,13,.41)
        p.flare(111,488,37,B,1.91,13)
        p.curve([98,553,255,520,451,563,681,422],G,1.57,.66,1.26,1.66)
        p.flow(14,-11,.033,1.92,1)
    elif i==35:  # 390 x 885 / a single quiet voice in the center
        p.place([(246,122,186,K,1),(241,271,93),(230,384,102),
                 (230,501,93),(226,609,99),(236,716,93),(244,813,85)],
                motion='veil',step=.167,dust=[0])
        p.sub(66,508,44,13,True)
        p.curve([121,38,129,295,124,591,114,837],R,1.39,.59,.36,2.48)
        p.flare(124,245,14,R,.9)
        p.flow(0,-12,-.017,0,-1)
    elif i==36:  # 663 x 818 / snow becomes a wish
        p.place([(401,163,249,B,-6),(416,368,121,K,-5)],
                motion='snow',step=.13,dust=[0])
        p.place([(355,555,238,R,4),(329,743,105,K,6)],
                motion='rise',at=.7,step=.125,dust=[0])
        p.sub(93,474,49,14,True)
        p.curve([570,1,791,350,42,279,241,717],B,1.94,.7,.09,1.9)
        p.curve([174,62,347,451,693,264,550,727],R,1.45,.63,.44,1.83)
        p.crystal(183,162,45,B,.31,-31,1.92)
        p.flare(560,651,34,G,1.38,11)
        p.flow(-16,9,.032,1.35,-1)
    elif i==37:  # 1666 x 523 / the signature opens into a flourish
        p.word('A',161,321,348,'roman',angle=-3)
        p.word('SMALL',424,311,236,'song',K,-3,.14,track=2)
        p.word('TYPE',885,291,401,'song',R,-3,.47,track=1,dust=True)
        p.word('LAB',1399,274,315,'song',K,-3,.81,track=2)
        p.sub(865,449,51,20,at=.39)
        p.curve([39,408,441,255,983,372,1281,392,1517,408,1589,358,1622,235],
                R,2.12,.77,.22,1.88)
        p.curve([202,482,461,330,749,355,1025,369,1330,384,1515,462,1647,345],
                G,1.47,.68,.5,2.1)
        p.crystal(1541,87,42,B,1.31,-22,1.84)
        p.flare(1264,72,25,G,.87,9)
        p.flare(324,402,21,R,.6,-11)
        p.flow(0,0,.048,1.49,1)

    assert p.seen==p.src and p.zend, (i,p.seen,p.src)
    _sync(p)
    if p.beat:
        nearest=min(_BEATS,key=lambda b:abs(b-p.start-p.beat))-p.start
        if abs(nearest-p.beat)<.27 and nearest>.09:
            p.beat=nearest
    return p


def _sync(p,spoken=None):
    pos=0
    attacks={} if spoken is None else spoken
    for group in (() if spoken is not None else LINES[p.i].get('groups',())):
        attacks[pos]=group['start']-p.start
        pos+=len(group['jp'].replace(' ',''))
    n=0
    for e in p.letters:
        e.hit=attacks.get(n) if e.lyrics else None
        n+=getattr(e,'units',1)
        b=e.path.computeTightBounds()
        e.bounds=(b.centerX(),b.centerY(),b.width()/2,b.height()/2)
        if spoken is None and p.i not in (0,3,8,12,14,15,17,20,23,24,30,32,33,36,37):
            e.dust=None
        if e.dust is not None:
            e.gust=1. if p.wind>=0 else -1.
            # Particle flight begins as the receding contour reaches each stem.
            bx,by,hw,hh=e.bounds
            rng=np.random.default_rng(810+p.i)
            # A frayed edge stays fixed in the letter's coordinates so it cannot flicker.
            rows=np.linspace(by-hh-2,by+hh+2,85)
            shape=(np.sin(rows*.072)*.04+np.cos(rows*.21)*.018+
                   rng.uniform(-.063,.063,len(rows)))
            e.edge=.5-e.gust*(e.dust[0]-bx)/b.width()+np.interp(e.dust[1],rows,shape)
            side=bx-e.gust*3*hw
            mask=sk.Path().moveTo(side,rows[0])
            for y,delta in zip(rows,shape):
                mask.lineTo(bx+e.gust*hw*(1+2*delta),y)
            e.mask=mask.lineTo(side,rows[-1]).close()
    # A small travelling glint picks up the late phrase in a sustained line.
    accents={1:(0,1.80),2:(0,2.56),6:(0,2.9),8:(1,5.6),10:(0,8.32),
             13:(0,4.83),15:(0,2.25),19:(1,2.72),21:(0,4.29),23:(0,7.53),
             26:(0,4.91),29:(0,2.32),31:(0,5.1),36:(1,1.57),37:(0,2.18)}
    if p.i in accents:
        j,start=accents[p.i]
        p.comet=(p.pens[j],start,min(2.9,p.d-start-.5))
        assert p.comet[0].measure is not None


def _paper_bird(c,point,u):
    # A few folded facets echo the paper bird at the end of the performance.
    c.save()
    c.translate(point.x(),point.y()+9*sin(pi*u))
    z=.96*_step(u/.13)*_step((1-u)/.14)
    c.scale(z,z)
    c.rotate(-4-14*u**6)
    wing=sin(u*5.1*pi)
    def fold(pts,ink,alpha):
        path=sk.Path().moveTo(*pts[0])
        for pt in pts[1:]:
            path.lineTo(*pt)
        c.drawPath(path.close(),_paint(ink,alpha))
    fold([(-37,-11),(-12,3),(3,-2)],R,.92)
    fold([(-11,1),(-21,-28+10*wing),(8,-4)],R,.9)
    fold([(-8,2),(8,-2),(-15,16-6*wing)],G,.98)
    fold([(-7,4),(9,-1),(25,-23),(30,-22),(36,-15),(28,-17),(12,7)],K,.94)
    c.restore()


def _ornaments(c,p,age,left,phase):
    for pen in p.pens:
        a=age-pen.delay
        if a<=0:
            continue
        o=pen.opacity*_step(a/.28)*_step((left-.045)/min(.54,p.d*.16))
        path=pen.path
        if pen.span and a<pen.span:
            path=sk.Path()
            pen.measure.getSegment(0,pen.measure.getLength()*_step(a/pen.span),path,True)
        c.save()
        dx=dy=0
        if not pen.span and abs(pen.turn)>=18:
            dy=(phase-.5)*46
            dx=sin(phase*pi)*pen.turn*.42
        c.translate(pen.x+dx,pen.y+dy)
        if pen.turn:
            c.rotate(pen.turn*(phase-.32))
        if not pen.span:
            z=.45+.55*_step(a/.46)
            if pen.width==0:
                # Held pinpoints glint once as the revealing stroke passes.
                z*=1+.31*_step((a-.3)/.23)*_step((.95-a)/.42)
            c.scale(z,z)
        c.drawPath(path,_paint(pen.ink,o,pen.width))
        if p.comet and pen is p.comet[0]:
            u=(age-p.comet[1])/p.comet[2]
            if 0<u<1:
                r=sin(pi*u)
                for n,radius in enumerate((4.4,2.9,1.95,1.2)):
                    d=_step(u-.022*n)
                    pos,_=pen.measure.getPosTan(pen.measure.getLength()*d)
                    if CRANE and p.i==37 and n==0:
                        _paper_bird(c,pos,u)
                        break
                    c.drawCircle(pos.x(),pos.y(),radius*r,_paint(pen.ink,.83))
                    if n==0:
                        c.drawLine(pos.x(),pos.y()-16*r,pos.x(),pos.y()+16*r,_paint(pen.ink,.82,1.58))
        c.restore()

def _evaporate(c,e,loss,o):
    x,y,dx,dy,r=e.dust
    elapsed=loss*1.83-.115-e.edge-r*.045
    active=(elapsed>0)&(elapsed<.83)
    if not active.any():
        return
    d=elapsed[active]
    a=dx[active]
    b=dy[active]
    scale=min(e.size,270)
    xx=x[active]+scale*(e.gust*.86+a*.33)*d
    yy=y[active]+scale*((b*.44-.54)*d+.48*d*d)
    sizes=(1.-d/.83)*(.42+.58*r[active])
    # Three sizes permit a single draw call per spray density.
    for lo,hi,diam in ((0,.29,1.75),(.29,.62,3.1),(.62,1.1,4.8)):
        hit=(sizes>lo)&(sizes<=hi)
        if not hit.any():
            continue
        pts=[sk.Point(u,v) for u,v in zip(xx[hit],yy[hit])]
        paint=_paint(e.color,o*(.48+.5*hi),diam)
        c.drawPoints(sk.Canvas.kPoints_PointMode,pts,paint)

def _pose(e,p,age,phase,left):
    # Ease the first half-second, then let the line breathe on the recorded vocal.
    a=age-e.start
    motion=e.motion
    short=p.d<2.8
    enter=.29 if short else .57
    if motion=='burst': enter=.24
    if motion in ('snow','spiral') and not short: enter=.76
    u=_step(a/enter)
    rem=1.-u
    tr=e.size*rem
    x=y=r=0.
    k=1.
    if motion=='snow':
        x=.15*tr*cos(3*u+e.angle*.3)
        y=-.35*tr
        r=-7*rem
        k=.77+.23*u
    elif motion=='lift':
        y=.4*tr
        x=-.17*tr
        r=11*rem
    elif motion=='rise':
        x=-.31*tr
        y=.42*tr
        r=7*rem
    elif motion=='veil':
        y=-.24*tr
        k=1+.095*rem
    elif motion=='split':
        x=.22*tr*(1 if e.x<p.w/2 else -1)
        y=-.21*tr*(1 if e.y<p.h/2 else -1)
        k=.8+.2*u
    elif motion=='gaze':
        x=-.24*tr
        y=.18*tr
        r=-10*rem
    elif motion=='spiral':
        x=.44*tr*cos(3*u)
        y=.43*tr*sin(3*u)
        k=.7+.3*u
        r=23*rem
    elif motion=='step':
        x=-.15*tr
        y=-.32*tr
        k=.93+.07*u+.036*sin(pi*u)
    elif motion=='wings':
        x=(.1 if p.i==26 else .29)*(p.w*.5-e.x)*rem
        y=.2*tr
        k=.88+.12*u
        r=(e.x/p.w-.5)*19*rem
    elif motion=='script':
        x=-.13*tr
        y=.07*tr
        r=-5*rem
    elif motion=='pulse':
        k=.56+.44*u+.09*sin(pi*u)
        r=8*rem
    elif motion=='burst':
        x=.24*(p.w*.5-e.x)*rem
        k=.68+.32*u+.16*sin(pi*u)
        r=-9*rem
    elif motion=='subv':
        y=-.35*tr
    elif motion=='sub':
        x=.28*tr
    else:
        x=.28*tr
        y=.08*tr
    if e.lyrics and e.dust is None and left<.54:
        release=_step(1-left/min(.54,p.d*.19))
        if motion in ('veil','snow','step'):
            y+=(15 if motion=='snow' else -12)*release
        elif motion in ('lift','rise','gaze','glide'):
            x+=p.wind*18*release
        elif motion=='script':
            x+=22*release
            y-=12*release
        elif motion in ('pulse','spiral'):
            k*=1+.04*release
        elif motion=='wings':
            x+=(e.x-.5*p.w)*.04*release
    if e.hit is not None and e.hit>e.start+.2:
        pulse=_step((age-e.hit+.2)/.24)*_step((e.hit+.62-age)/.58)
        k+=pulse*(.062 if e.hot else .038)
        y-=pulse*(.035*e.size)
    if p.beat and e.hot:
        k+=.033*_step((age-p.beat+.14)/.18)*_step((p.beat+.57-age)/.53)
    # Use the complete ink envelope, including the baseline of the English words.
    # This keeps the read inside the director's box even under animated box changes.
    camera=1.+(phase-.5)*p.drift[2]
    k*=camera
    theta=e.angle+r
    bcx,bcy,hw,hh=e.bounds
    cs=cos(radians(theta)); sn=sin(radians(theta))
    ex=abs(cs)*hw+abs(sn)*hh
    ey=abs(sn)*hw+abs(cs)*hh
    k=min(k,(p.w*.5-4)/ex,(p.h*.5-4)/ey)
    bx=(cs*bcx-sn*bcy)*k
    by=(sn*bcx+cs*bcy)*k
    x+=e.x+(e.x-p.w*.5)*(camera-1)+(phase-.5)*p.drift[0]
    y+=e.y+(e.y-p.h*.5)*(camera-1)+(phase-.5)*p.drift[1]
    x=min(max(x,ex*k+4-bx),p.w-ex*k-4-bx)
    y=min(max(y,ey*k+4-by),p.h-ey*k-4-by)
    alpha=_step(a/(enter*.63))*_step(left/(.147 if short else .345))
    return x,y,theta,k,alpha

def _letters(c,p,age,left,phase):
    for e in p.letters:
        if e.start>=age:
            continue
        x,y,theta,k,alpha=_pose(e,p,age,phase,left)
        c.save()
        c.translate(x,y)
        if theta:
            c.rotate(theta)
        c.scale(k,k)
        # A second hairline impression expands on the strongest attacks.
        if e.color!=K and e.motion in ('pulse','burst') and age-e.start<.87:
            pulse=_step((age-e.start)/.86)
            c.save()
            c.scale(1.+.16*pulse,1.+.16*pulse)
            c.drawPath(e.path,_paint(e.color,.44*(1.-pulse)*alpha,1.62))
            c.restore()
        loss=1.-left/min(.84,.245*p.d)
        if loss>0 and e.dust is not None:
            _evaporate(c,e,loss,_step(left/.175))
            bx,by,hw,hh=e.bounds
            mask=sk.Path(e.mask)
            mask.offset(-2*e.gust*hw*(loss*1.83-.115),0)
            c.clipPath(mask,True)
        c.drawPath(e.path,_paint(e.color,alpha))
        c.restore()

def _draw_plate(c,p,t,box,ink=True,ornaments=True):
    x0,y0,x1,y1=box
    if x1<=x0 or y1<=y0: return
    s=min((x1-x0)/p.w,(y1-y0)/p.h)
    age=t-p.start
    left=p.end-t
    phase=age/p.d
    c.save()
    c.translate((x0+x1-s*p.w)*.5,(y0+y1-s*p.h)*.5)
    c.scale(s,s)
    if ornaments:
        c.save()
        c.translate(p.w*.5+(phase-.5)*p.drift[0],p.h*.5+(phase-.5)*p.drift[1])
        camera=1.+(phase-.5)*p.drift[2]
        c.scale(camera,camera)
        c.translate(-p.w*.5,-p.h*.5)
        _ornaments(c,p,age,left,phase)
        c.restore()
    if ink: _letters(c,p,age,left,phase)
    c.restore()

def warmup():
    """Optional one-off cache prime before rendering; no canvas or GPU needed."""
    for i in BOXES:
        _build(i)

def draw(canvas,t,boxes=None):
    """Overlay the active original lyric(s) at absolute time t, in seconds.

    The caller supplies a Skia canvas in 1920x1080 logical coordinates. No clear,
    background, color inversion or output conversion is performed here. boxes is
    an optional partial dict of zero-based line index to (x0,y0,x1,y1).
    """
    for i,line in enumerate(LINES):
        if line['start']<=t<line['end']:
            box=BOXES[i] if boxes is None else boxes.get(i,BOXES[i])
            _draw_plate(canvas,_build(i),t,box)
