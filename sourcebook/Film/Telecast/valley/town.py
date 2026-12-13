"""Original valley engraving. Separate camera planes, viaduct with an actual passing train."""
from math import pi,sin,cos,exp,sqrt,atan2
from functools import lru_cache
import random
import skia as s

@lru_cache(1536)
def pigment(n,r=0.,a=255):
    v=int(max(0,min(255,n)))
    p=s.Paint(Color=s.ColorSetARGB(int(a),v,v,v),AntiAlias=True)
    if r>0.:
        p.setStrokeWidth(r)
        p.setStyle(s.Paint.kStroke_Style)
        p.setStrokeCap(s.Paint.kRound_Cap)
        p.setStrokeJoin(s.Paint.kRound_Join)
    return p

def line(c,n,x,y,w,z,r=1.,a=255):
    c.drawLine(x,y,w,z,pigment(n,r,a))
def box(c,n,x,y,w,h):
    c.drawRect(s.Rect.MakeXYWH(x,y,w,h),pigment(n))
def oval(c,n,x,y,w,h):
    c.drawOval(s.Rect.MakeXYWH(x-w,y-h,2*w,2*h),pigment(n))
def poly(c,n,points,line=0.,a=255,close=True):
    p=s.Path()
    p.addPoly(points,close)
    c.drawPath(p,pigment(n,line,a))
def mound(c,n,x,y,w,h,u,k=18,f=0.):
    a=[]
    for i in range(k):
        t=2*pi*i/k
        r=u(.77,1.13)
        a.append((x+w*r*cos(t)+f*sin(t),y+h*r*sin(t)))
    poly(c,n,a)
def hedge(c,n,x,y,w,h,u,k=None):
    k=k or max(8,int(w*.29))
    mound(c,n,x,y,w*.87,h*.82,u,18)
    for i in range(k):
        t=u(-3.4,.19)
        a=x+w*cos(t)*.83;b=y+h*sin(t)*.77
        z=h*u(.13,.59)
        mound(c,n,a,b,z*u(.67,1.11),z,u,12)
    for i in range(k//2):
        t=u(-3.4,.19)
        a=x+w*cos(t)*.85;b=y+h*sin(t)
        z=h*u(.05,.134)
        mound(c,n,a,b,z*1.5,z,u,8)

def ridge(c,rand,y,shade,k,speed,h):
    u=rand.uniform
    def curve(x):
        p=x/1600*speed
        return y+h*(.38*sin(5.83*p+k)+.15*cos(4.41*p+k*9)+.14*sin(10.42*p+k*8)+.094*sin(23.12*p)+.03*cos(73.73*p))
    spine=[(i,curve(i)+u(-1.,1.))for i in range(-440,2361,6)]
    poly(c,shade,spine+[(2360,1600),(-440,1600)])
    for x,y0 in spine:
        r=u(1.1,4.1)*sqrt(h*.015)
        mound(c,shade,x,y0,r*2.51,r,u,8)
    for _ in range(76):
        x=u(-390,2310);w=u(8,217);b=u(4,71)
        points=[(x+j,curve(x+j)+b+u(-1,1)+j*.18*sin(k+x)) for j in range(0,int(w),3)]
        poly(c,shade-12,points,1.,128,False)
    return curve

def high(c):
    rd=random.Random(1328)
    u=rd.uniform
    # Luminous edges of a cloud bank, tapering like the torn edge of a page.
    box(c,245,-470,-340,2890,1960)
    for i in range(110):
        y=-245+4*i
        box(c,162+i*.79,-460,y,2840,4.1)
    for x,y,w in [(-120,175,341),(201,217,273),(1788,115,506),(1421,163,286),(2101,198,325),(1094,201,123)]:
        for _ in range(37):
            cx=u(-1,1);h=w*(1-cx*cx)
            z=(.044+u(.057,.19))*h
            oval(c,255,x+w*cx,y-u(.07,.35)*h,z*1.41,z)
        oval(c,255,x,y-6,w*1.05,.091*w)
        for i in range(111):
            b=u(0.,1.)
            oval(c,255,x+w*u(-1.21,1.21),y-11.+b*33.,w*u(.011,.35),u(.59,2.8))
    for i in range(82):
        x=u(-440,2290);y=u(-11,212)
        oval(c,255,x,y,u(8.,118.),u(.34,2.05))
    ridge(c,rd,218,228,.94,1.,133)
    ridge(c,rd,283,199,4.36,1.7,116)
    ridge(c,rd,314,166,11.7,1.16,97)
    for i in range(53):
        x=u(-180,2290);y=u(254,399)
        oval(c,244,x,y,u(21,232),u(.35,1.81))
    # A small, far-off antenna.
    for x,y,h in ((1510,231,36),(1520,239,30),(1541,231,33)):
        line(c,157,x,y+81,x,y-h,1.7);line(c,157,x-3,y,x,y-h,1.4)
        for j in range(4):line(c,167,x-4,y-3-7*j,x+4,y-3-7*j,1.)

def house(c,x,y,w,h,rd,near=False):
    u=rd.uniform
    roof=rd.choice((43,66,104,135)if near else (94,121,158,177))
    n=rd.choice((195,227,237,250,255))
    p=u(.14,.34)*w;r=h*u(.32,.65)
    side=rd.choice((-1,1))
    c.save();c.translate(x,y);c.scale(side,1)
    poly(c,roof,[(-w*.16,h*.11),(w,h*.11),(1.23*w,.05*h),(.97*w,-.15*h),(-.01*w,-.25*h)])
    box(c,n,0,-h,w,h)
    poly(c,roof+32,[(0,0),(p,-h*.1),(p,-h-r*.63),(0,-h)])
    poly(c,roof,[(-.064*w,-h),(.11*w,-h-r),(w*.81,-h-r),(w*1.06,-h)])
    line(c,227,.11*w,-h-r,w*.81,-h-r,.89)
    if near and w>45.:
        for j in range(10):
            a=.12+.071*j
            line(c,roof+21,w*a,-h-r*.93,w*(a*1.43-.203),-h,1.3)
        if rd.random()<.42:
            line(c,58,.73*w,-h-r,.73*w,-h-r-12.,1.14)
            for k in range(2):line(c,63,.73*w-6,-h-r-10.+4*k,.73*w+6,-h-r-11.+4*k,1.02)
    if w>13.:
        for j in range(3):
            box(c,roof+9,w*(.37+.19*j),-.688*h,w*.125,h*.38)
            if near:line(c,n,w*(.423+.19*j),-.68*h,w*(.423+.19*j),-.28*h,.77)
    line(c,roof+10,0,-.932*h,w,-.932*h,max(1.,h*.115))
    c.restore()

def bridge(x):
    return 442.4-.018*x+.000024*(x-980.)**2
def river(c,rd):
    # A river with a mirrored scar of sun, partly hidden by the railway.
    u=rd.uniform
    row=[]
    for i in range(181):
        z=i/180.
        y=333+644*z
        x=1432.-721*z+151*sin(z*7.4)
        w=(.053+z*z)*319
        row.append((x,y,w))
    for a,n in ((1.211,177),(1.16,240),(1.11,159),(1.032,205),(1.,255)):
        poly(c,n,[(x-a*w,y)for x,y,w in row]+[(x+a*w,y)for x,y,w in row[::-1]])
    for i in range(520):
        x,y,w=rd.choice(row)
        a=u(-w,w)
        line(c,rd.choice((245,211,194,227)),x+a,y,x+a+u(3,26),y,u(.5,1.92))
    for k in range(7):
        x,y,w=rd.choice(row[26:120])
        line(c,193,x-w-51,y,x+w+51,y-5.,1.)
def rails(c,rd):
    for x in range(-378,2320,99):
        y=bridge(x)
        poly(c,155,[(x-5,y),(x+4,y),(x+6,y+57),(x-9,y+57)])
        box(c,98,x-3,y+6,6,48);box(c,91,x-10,y+5,21,4)
    for r,n,f in ((11,56,2),(3,143,4),(1,254,10),(1,85,-5)):
        p=[(i,bridge(i)+f)for i in range(-390,2336,48)]
        poly(c,n,p,r,255,False)
    for x in range(-300,2260,14):
        line(c,94,x,bridge(x)-4,x,bridge(x)+3,.81)
    for i in range(-336,2320,96):
        y=bridge(i)
        line(c,102,i,y-1.,i,y-37.,1.28)
        line(c,96,i-7,y-32,i+7,y-32,1.)
        line(c,96,i-7,y-30,i+7,y-30,1.)
        p=s.Path();p.moveTo(i,y-31.);p.quadTo(i+48,bridge(i+48)-26,i+96,bridge(i+96)-31.)
        c.drawPath(p,pigment(114,.8))
def car(c,t):
    # Pantograph, three carriages, doors and a tiny driver's window.
    for j in (2,1,0):
        x=307.+(t-431.412)*147.-j*78.
        y=bridge(x)-4.
        c.save();c.translate(x,y);c.rotate((-.018+.000048*(x-980.))*57.29578)
        line(c,62,-38,0,39,0,2.)
        box(c,43,-37,-19,74,17);box(c,252,-36,-17.9,72,14.3)
        box(c,33,-36,-8.,72,2.64)
        for i in range(10):
            box(c,32,-34+i*7.,-15.,5.7,5.8)
        for i in (-27,-4,24):box(c,78,i,-16.,.97,11.3)
        for i in range(3):box(c,97,18-22*i,-21.,13,2.)
        if j!=2:
            poly(c,46,[(-18,-19.),(-25.,-23.),(-17,-27),(-11,-23.),(-18,-19.)],1.02)
        for i in (-24,24):oval(c,28,i,-1,3.,2.)
        if j==0:
            box(c,44,31,-15.8,6.,6.1);box(c,255,35,-7.9,2,2)
        c.restore()

def hamlet(c):
    rd=random.Random(115)
    u=rd.uniform
    # Fields follow the slope and narrow into the folds of distant mountains.
    for band in range(9):
        y=353+band*33+band**2*3.34
        pitch=43+band*14
        x=-451
        while x<2421:
            w=u(37,221)+band*21;d=u(-34,34)
            q=.031*(x-958.)
            off=23*sin(x*.004+band*.67)
            a=y+off
            n=rd.choice((174,195,207,217,230,238,249,245))
            shape=[(x,a),(x+w,a+d),(x+w+q,a+d+pitch+5),(x+q,a+pitch+5)]
            poly(c,n,shape)
            poly(c,247,shape,u(1,4))
            if rd.random()<.36:
                for k in range(1,int(w/7)):
                    b=k*7./w
                    line(c,n-16,x+w*b,a+d*b,x+w*b+q,a+d*b+pitch,1.05)
            x+=w
    river(c,rd)
    for j in range(1150):
        y=u(328,436);x=u(-390,2350);w=u(5,21)
        if abs(x-1430)<22+u(0,87):continue
        if rd.random()<.25:hedge(c,rd.choice((119,157,198)),x,y,12.,5.,u,6)
        else:house(c,x,y,w,u(.18,.41)*w+3,rd)
    for j in range(17):
        x=u(-120,2020);h=u(10,31);y=u(355,404)
        w=u(18,42)
        box(c,156,x,y-h,w,h)
        box(c,241,x+w*.23,y-h,w*.77,h)
        box(c,121,x,y-h,w,2)
        for a in range(4):box(c,163,x+w*(.31+a*.164),y-h+4,w*.12,h-9.)
    rails(c,rd)


def low(c):
    rd=random.Random(176)
    u=rd.uniform
    r=lambda y:1432.-721*(y-333)/644+151*sin((y-333)/644*7.4)
    for j in range(26):
        y=479+16*j
        for k in range(20):
            x=u(-355.,2275.)
            a=abs(x-r(y))
            if a<115+(y-543)*.33:continue
            if 133<abs(x-780)<379 and y>580 and x>400:continue
            if rd.random()<.66:
                w=u(29,67)*(1+j*.022)
                house(c,x,y+u(-22,24),w,w*u(.24,.54),rd,True)
            else:
                w=u(12.,59.)
                hedge(c,rd.choice((119,139,181,130,107)),x,y+u(-26,21),w,w*u(.31,.82),u,15)
    for k in range(35):
        x=u(87,665)
        y=642+u(-35.,177.)
        w=u(36.,90.)
        hedge(c,rd.choice((133,102,123,87)),x,y,w,.46*w,u)
    # A low roof and a water tower near the far side of the river.
    for x,y,w in ((1381,724,191),(1187,714,127),(1511,705,141)):
        house(c,x,y,w,w*.426,rd,True)
    def tower(x,y):
        for d in (-1,1):
            line(c,76,x+d*24.,y,x+d*13.,y-104.,5.)
        for d in range(4):
            n=21-2*d
            for z in (-1,1):
                line(c,70,x+n*z,y-22*d,x-(n-2)*z,y-22*(d+1),2.4)
        oval(c,63,x,y-116.,35.,28.)
        box(c,69,x-34,y-115,68,17)
        oval(c,199,x+4,y-120.,27.,16.)
        line(c,112,x-37,y-108,x+37,y-108,5.)
        box(c,68,x-6,y-150.,12.,11.)
        line(c,65,x,y-149.,x,y-171.,2.3)
    tower(1634,713)
    # The two dark promontories keep the figures legible against the paler river.
    for side in (-1,1):
        for layer in range(4):
            n=(134,91,64,31)[layer]
            def bank(x):
                return 539+layer*99+72*sin(.0042*x+9*side+layer)+381*(1.-abs(x-927.)/1080.)
            q=[x for x in range(-451,2420,13) if (x-960)*side>-33]
            poly(c,n,[(x,bank(x)) for x in q]+[(q[-1],1610),(q[0],1610)])
            for i in range(39):
                x=rd.choice(q)
                y=bank(x)
                w=u(21,89)
                hedge(c,n,x,y,w,u(.38,.93)*w,u)
                if rd.random()<.48:
                    for _ in range(19):
                        s=u(-.91,.91);z=y+u(.1,.48)*w
                        mound(c,n+23,x+w*s,z,u(2.,11.),u(1.,4.),u,7)
def swallow(c,x,y,f,phase):
    c.save();c.translate(x,y);c.scale(f,f)
    mid=sin(phase)
    lift=14.8*mid
    path=s.Path();path.moveTo(-1,1)
    path.cubicTo(-7,lift-.8,-16,lift-5,-26,lift-7)
    path.cubicTo(-14,lift-6,-7,lift-6,0,-2)
    path.cubicTo(6,lift-8,17,lift-9,23,lift-9)
    path.cubicTo(11,lift-6,6,lift-2,2,1)
    path.lineTo(5,7);path.lineTo(-.5,4);path.lineTo(-5,7);path.close()
    c.drawPath(path,pigment(21))
    c.restore()
@lru_cache(3)
def bake(which):
    surf=s.Surface(2688,1600);c=surf.getCanvas();c.clear(0);c.translate(384,250)
    (high,hamlet,low)[which](c)
    return surf.makeImageSnapshot()
sm=s.SamplingOptions(s.FilterMode.kLinear)
def valley(c,t):
    t0=t-431.412
    z=t0/10.6;q=z*z*(3.-2*z)
    enter=max(0,min(1.,(t-437.88)/2.35)); enter=enter*enter*(3-2*enter)
    for i in range(3):
        c.save()
        dx=-(36+27*i)*q+13*i*enter
        off=-(19+26*i)*q+(42+5*i)*enter
        scale=1.042-.009*i*enter
        c.translate(960+dx,540+off);c.scale(scale,scale);c.translate(-960,-540)
        c.drawImage(bake(i),-384,-250,sm)
        if i==1:car(c,t)
        c.restore()
    for i in range(5):
        x=1920.-t0*233.+i*76.+i*i*3.5
        y=125-35.*cos(t0*.95-i*.27)+45.*sin(t0*.47+.47*i)+3*(i-2)**2
        swallow(c,x,y,.49-.031*i+.101*sin(t0*.91+.34*i),t0*(6.61+.311*i)+i*1.97)
