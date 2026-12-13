"""From the snowy bank of a broad river. Receding steel and moving water."""
from math import exp
from winter_grove import *

def _distant(c):
    # A chain of low hills almost lost in the far-bank haze.
    shape(c,(-74,519),(30,525,144,468,247,504),(367,521,415,434,544,462),
          (634,483,679,530,794,518),(910,493,971,552,1152,562),(1368,602,1541,503,1626,507),
          (1691,513,1888,441,2020,403),(2020,692),(-74,691),k=208)
    skyline(c,-55,1199,653,107,732,48)
    skyline(c,1329,2028,648,188,591,29)
    tokyo(c,1594,612,257,54)
    skyline(c,891,1831,657,76,417,43)
    shape(c,(-94,613),(221,601,644,648,930,642),(1230,640,1655,609,1997,620),
          (2024,665),(1128,669),(538,652),(-91,678))
    r=Random(221)
    for i in range(16):
        hatch(c,r.uniform(-32,1970),r.uniform(633,666),r.uniform(78,251),5,r,W,21)
    mist(c,(783,661),(817,322),172,6)
    halo(c,1124,557,528,W,249,True)

def _truss(c,a,b):
    def v(x,d):return (x,309+x*.19+d*(1-x/1660))
    # Plate-girder approach spans into repeating steel deck trusses.
    poly(c,v(a,0),v(b,0),v(b,21),v(a,21))
    poly(c,v(a,3),v(b,3),v(b,6),v(a,6),k=W)
    poly(c,v(a,125),v(b,125),v(b,136),v(a,136))
    for i in range(7):
        x=a+(b-a)*i/7
        y=a+(b-a)*(i+1)/7
        s=1-x/1660
        line(c,*v(x,14),*v(x,129),6*s)
        line(c,*v(x,17),*v(y,129),9*s)
        line(c,*v(y,15),*v(x,129),4*s)
        poly(c,v(x-6*s,13),v(x+18*s,13),v(x,46))
        poly(c,v(x-13*s,132),v(x+21*s,130),v(x,102))
        for n in range(4):
            box(c,x+n*(y-x)*.25,309+(x+n*(y-x)*.25)*.19-16*s,2.6*s,19*s)
    for d in (-17,-9):line(c,*v(a,d),*v(b,d),2.7*(1-a/1660))
    # Abutments and their mirrored, broken bases.
    s=1-b/1660
    x,y=v(b,128)
    foot=631+96*s
    poly(c,(x-27*s,y),(x+24*s,y),(x+43*s,foot),(x-46*s,foot))
    box(c,x-37*s,y,69*s,21*s)
    line(c,x+18*s,y+27*s,x+33*s,foot,5*s,W)
    line(c,x-8*s,y+30*s,x-15*s,foot,2*s,W)
    oval(c,x,foot,62*s,5*s)
    poly(c,(x-45*s,foot),(x+44*s,foot),(x+32*s,foot+128*s),(x-25*s,foot+111*s),k=29)
    r=Random(183+int(x))
    for j in range(41):
        d=r.uniform(0,106*s)
        line(c,x-r.uniform(6,76)*s,foot+d,x+r.uniform(8,72)*s,foot+d,
             r.uniform(.2,5)*s,W)
        if j%2==0:line(c,x-r.uniform(8,92)*s,foot+d,x+r.uniform(9,71)*s,foot+d,1.7*s,K)
    for j in range(5):
        a1=x-r.uniform(24,79)*s
        a2=x+r.uniform(48,88)*s
        line(c,a1,foot+(j+1)*7*s,a2,foot+(j+1)*7*s,1.35*s,W)

def _bridge_frame(c):
    x=-476
    for j in range(10):
        y=1660-(1660-x)*.69
        _truss(c,x,y)
        s=1-y/1660
        if j%2==0:
            place(c,y,309+y*.19,s)
            box(c,-5,-207,11,213)
            line(c,-12,-183,38,-183,7)
            line(c,0,-141,31,-181,4)
            line(c,0,-119,33,-119,3.5)
            for h in [158,167,176,188]:box(c,22,-h,14,6)
            c.restore()
        x=y
    for q in (125,188,211):
        poly(c,(-139,285-q*1.087),(1660,624),(-139,289-q*1.087))
    # The most distant spans vanish into the white sky.
    wash(c,(1529,508),(438,383),[(0,W,255),(.24,W,246),(.48,W,123),(1,W,0)],False)

def _bridge_train(c,u):
    def Y(x,h):return 309+x*.19-h*(1-x/1660)
    def carx(f):return 1660*(1-exp(-(3.67*u-.35-.286*f)))
    for j in range(5,-1,-1):
        a=carx(j+.988);b=carx(j)
        if b<-163 or a>=1460:continue
        def panel(x,y,lo,hi,k):
            l=a+(b-a)*x;r=a+(b-a)*y
            poly(c,(l,Y(l,lo)),(r,Y(r,lo)),(r,Y(r,hi)),(l,Y(l,hi)),k=k)
        panel(0,1,6,91,K)
        panel(.017,.982,91,98,K)
        panel(.14,.33,98,104,K)
        panel(.62,.89,98,104,K)
        panel(.004,.996,83,86,W)
        panel(.005,.996,25,31,W)
        panel(.003,.997,9,13,W)
        for n in range(4):
            p=.018+n*.242
            for f in (.005,.044):
                panel(p+f,p+f+.031,42,69,W)
            for f in (.096,.145,.194):
                panel(p+f,p+f+.041,43,73,W)
        if j%2==0:
            d=carx(j+.56);s=1-d/1660
            poly(c,(d,Y(d,99)),(d+26*s,Y(d,113)),(d,Y(d,128)),
                  (d-26*s,Y(d,113)),(d,Y(d,99)),w=max(1,2.8*s))
        if j==0:
            panel(.955,.991,41,77,W)
            dot(c,b-5*(1-b/1660),Y(b,81),4.5*(1-b/1660),W)

def _bank(c):
    shape(c,(-152,814),(398,775,617,798,919,852),(1216,804,1553,733,2043,713),
          (2074,1118),(-141,1118),k=W)
    # A turn in the river catches the light.
    shape(c,(-133,815),(208,736,522,823,793,825),(149,807,278,878,-137,907))
    shape(c,(1406,756),(1768,742,1865,691,2090,686),(2014,779),(1689,773),(1562,742,1406,756))
    r=Random(252)
    for i in range(86):
        a=r.uniform(-159,697)
        b=829+.00017*(a-351)**2+r.uniform(-42,44)
        hatch(c,a,b,r.uniform(14,199),8,r,W if i%4 else K,12)
    for i in range(13):
        reeds(c,561-i*53,820+r.uniform(1,64),r.uniform(.27,1.08),568+i)
    for x in (1553,1589,1851,1946):
        reeds(c,x,768,.51,579+x)
    # Handrail and snow. Left foreground ends just before the open path.
    for j in range(6):
        x=779-j*161;y=859+j*29
        scale=1+j*.13
        box(c,x-9*scale,y-168*scale,19*scale,170*scale,K,4*scale)
        dot(c,x,y-168*scale,13*scale)
        dot(c,x,y-176*scale,8*scale,W)
        if j:
            for bar in (25,71,119):
                a=y-168*scale+bar*scale
                b=y-29-168*(scale-.13)+bar*(scale-.13)
                line(c,x,a,x+161,b,(11 if bar==25 else 7)*scale)
                if bar==25:snowcap(c,x,a-5*scale,x+161,b-5*scale,9*scale,439+j)
        hatch(c,x,y,72,6,r,K,17)
    # Cast shadows on the sloping bank.
    for i in range(4):
        x=779-i*161;y=859+i*29
        poly(c,(x-9,y),(x+8,y),(x-143,1101),(x-193,1101))
    for j in (0,1,2):
        line(c,-167,980+j*28,652-j*20,1029+j*15,10)
    hatch(c,342,1001,517,72,r,W,91)

def _bank_tree(c):
    elm(c,1819,899,-1.14,2881)
    spray(c,2088,185,-1.6,290,520,1.25)
    shape(c,(1492,1116),(1690,898),(1870,912),(2143,911),(2127,1090))
    r=Random(663)
    for i in range(12):
        reeds(c,r.uniform(1629,2110),r.uniform(856,1004),r.uniform(.33,1.22),3321+i)
    hatch(c,1898,983,267,49,r,W,61)

def bridge(c,u,t,pan,z,train=True):
    plate(c,_distant,(-52,0,1972,790),pan,17,z)
    if train:
        place(c,-44*pan,0)
        _bridge_train(c,u)
        c.restore()
    plate(c,_bridge_frame,(-88,0,2008,891),pan,44,z)
    for i in range(41):
        a=441+443*sin(i*9.73)+10*sin(1.7*t+i)-pan*58
        b=714+69*sin(i*4.31)+1.7*sin(3*t+.53*i)
        w=9+17*(1+sin(i*18.13))+4*sin(2*t+i)
        line(c,a-w,b,a+w,b,1.2+abs(sin(t+i)),K if i%3 else W)
    plate(c,_bank,(-134,456,2054,1080),pan,103,z)
    plate(c,_bank_tree,(782,0,2127,1080),pan,163,z)

def bridge_empty(c,u,t,pan,z):
    bridge(c,u,t,pan,z,False)
