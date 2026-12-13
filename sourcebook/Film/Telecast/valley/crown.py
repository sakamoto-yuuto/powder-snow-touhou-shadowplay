"""At the lip of the hill, a zelkova above the camera. The cicadas start before the clouds clear."""
from .town import *
from core import step,gate

def leaf(c,x,y,r,t,n,v):
    alpha=r+.077*sin(t*3.1+x*.022)+.12*sin(y*.13+t*2.88)+.038*sin(.31*x-4.72*t)
    a,b=v*cos(alpha),v*sin(alpha)
    bend=.27+.173*sin(2.1*t-x*.032)+.043*sin(t*.19+y*.23)
    p=s.Path()
    p.moveTo(x,y)
    p.cubicTo(x+.29*a-bend*b,y+.29*b+bend*a,x+.61*a-.28*b,y+.61*b+.28*a,x+a,y+b)
    p.cubicTo(x+.61*a+.073*b,y+.61*b-.073*a,x+.28*a+.24*b,y+.28*b-.24*a,x,y)
    p.close();c.drawPath(p,pigment(n))
    if v>41:
        line(c,84.,x,y,x+.64*a-.051*b,y+.64*b+.051*a,1.,116)
def cane(c,x,y,r,span,w,depth,t,rd):
    u=rd.uniform
    v=VEC=(cos(r),sin(r))
    a=x+span*v[0];b=y+span*v[1]
    j=sin(t*1.92+.006*x+.007*y)+.37*cos(t*3.921-.01*x)
    b+=span*.034*j
    a+=span*.021*j
    poly(c,7,[(x-w*v[1],y+w*v[0]),(x+w*v[1],y-w*v[0]),(a+w*.668*v[1],b-w*.668*v[0]),(a-w*.668*v[1],b+w*.668*v[0])])
    if depth:
        for i in (-1,1):
            p=u(.52,.92)
            cane(c,x+p*(a-x),y+p*(b-y),r+u(.223,.71)*i,span*u(.431,.75),w*u(.46,.679),depth-1,t,rd)
        if depth<4:cane(c,a,b,r+u(-.73,.77),span*.617,w*.43,depth-1,t,rd)
    else:
        k=rd.choice((3,4,6))
        for i in range(k):
            m=i/(k-1)
            z=1. if i%2 else -1.
            leaf(c,x+m*(a-x),y+m*(b-y),r+z*u(.337,1.47)+u(-.47,.5),t,rd.choice((4,3,9,21,41)),u(16.,58.))
        leaf(c,a,b,r+.03,t,11,u(28,49))
def margin(c,t):
    q=step(431.41,435.86,t);v=step(437.56,441.98,t);p=gate(t,435.3,436.92,438.06,439.65)
    rd=random.Random(178)
    if t<442.012:
        c.save()
        c.translate(-37-65*q-179*v+38*p,-76+47*q-56*v)
        c.scale(.944-.08*v,.944-.08*v)
        cane(c,140.,51.,.028,210.,20.,4,t,rd)
        cane(c,114.,97.,.557,163.,11.,3,t,rd)
        cane(c,297.,-32.,.315,196.,8.,3,t,rd)
        pth=s.Path();pth.moveTo(-187,-220);pth.lineTo(351,-220)
        pth.cubicTo(253,-42,188,119,156,223)
        pth.cubicTo(129,294,150,334,115,368)
        pth.cubicTo(83,408,51,644,48,698)
        pth.lineTo(-62,1249);pth.lineTo(-391,1251);pth.close()
        c.drawPath(pth,pigment(4))
        for j in range(38):
            z=rd.uniform(0.,521.);x=162-rd.uniform(-23.,111.)-z*.32
            r=rd.uniform(2.,5.)
            poly(c,rd.choice((24,51,67,88)),[(x,z),(x+r,z+12),(x-6*r,z+4.5*r),(x-r*5,z+16*r),(x-7*r,z+25*r),(x-6.2*r,z+14*r),(x-7*r,z+4*r)])
        c.restore()
        c.save();c.translate(2017.-80*q+171.*v+41*p,-139.+92*q-24*v)
        c.scale(-1.03,1.03)
        cane(c,-33,24,.339,159.,7.,3,t,rd)
        cane(c,10,-39,.777,177.,7.,3,t,rd)
        c.restore()
    else:
        # The top shot retreats between the trees, taking the leaves into the corners.
        q=step(442.05,446.485,t)
        for side in (-1,1):
            c.save();c.translate(2098-203*q if side<0 else -183+209*q,1041+78*cos(2*q)+side*33)
            c.scale(side*1.2,1.17)
            cane(c,26,12,-.55,147,6.1,3,t,rd)
            cane(c,6,21,-.02,167,7.1,3,t,rd)
            c.restore()
    # A very few loose leaves, following separate arcs at the two camera angles.
    second=t>=442.012
    for i in range(5 if second else 7):
        a=t-(442.012 if second else 431.412)
        start=(.51*i-1.3 if second else 1.4*i-1.5)
        dt=a-start
        speed=371.+104.*sin(i*.91+.3)
        x=-181+dt*speed+87*sin(2*dt+i)
        y=(208+317*sin(.51*i))+(109.-41*sin(i))*dt+70*cos(3.4*dt+i)
        if second:y=654.-109.*i+dt*117.+27*sin(6.2*dt+.8*i)
        if -90<x<2040 and -76<y<1190:
            angle=-.6+1.39*sin(3.9*dt+i*.7)
            leaf(c,x,y,angle,t,8 if i%2 else 249,14+9.7*cos(3.1*dt+2*i))
