"""Snow-loaded zelkovas, city rooflines and municipal fixtures."""
from winter_ink import *

def _limb(c,r,x,y,angle,length,w,depth,k,turn):
    """Forked bough. Angles in radians from the zenith; taper through each joint."""
    n=7 if w>6 else 5
    joints=[(x,y)]
    direction=angle
    for j in range(n):
        direction+=turn/n+r.uniform(-.22,.22)
        if abs(direction)>1.76:direction*=.89
        dx=sin(direction);dy=-cos(direction)
        ds=length*r.uniform(.65,1.36)/n
        x+=dx*ds;y+=dy*ds
        joints.append((x,y))
    widths=[w*(1-.63*j/n)*r.uniform(.82,1.18) for j in range(n+1)]
    plus=[];minus=[]
    for j,(a,b) in enumerate(joints):
        i=max(0,j-1); m=min(j+1,n)
        dx=joints[m][0]-joints[i][0];dy=joints[m][1]-joints[i][1]
        scale=.52*widths[j]/max(.01,hypot(dx,dy))
        plus.append((a-dy*scale,b+dx*scale))
        minus.append((a+dy*scale,b-dx*scale))
    poly(c,*plus,*minus[::-1],k=k)
    if w>3.6:
        for j in range(1,n-1):
            if r.random()>.62: continue
            a,b=joints[j]
            d,e=joints[j+1]
            if abs(d-a)<.35*abs(b-e):continue
            if d<a:a,b,d,e=d,e,a,b
            offset=widths[j]*.27
            snowcap(c,a,b-offset,d,e-offset,min(13,w*.31),r.randrange(998))
    if depth<1:
        if r.random()<.3:dot(c,x,y,.83*w,k)
        return
    # One leader with shorter, upright spurs at progressively earlier forks.
    _limb(c,r,x,y,direction+r.uniform(-.31,.31),length*r.uniform(.56,.85),
          max(.94,w*.53),depth-1,k,-angle*r.uniform(.03,.26))
    side=r.choice((-1,1))
    for j in ([n-1,2] if depth>1 else [3]):
        x,y=joints[j]
        a=direction*r.uniform(.5,.8)+side*r.uniform(.39,1.03)
        _limb(c,r,x,y,a,length*r.uniform(.38,.77),max(.91,w*r.uniform(.28,.56)),
              depth-1,k,-a*r.uniform(.03,.24))
        side=-side

def elm(c,x,y,s,seed=97,k=K,level=4):
    """One mature street tree. Hand-drawn root and bark, individually seeded crown."""
    place(c,x,y,s,abs(s))
    r=Random(seed)
    bend=r.uniform(-.15,.15)
    c.skew(-bend,0)
    for a,b,angle,length,w,turn in [
        (-19,-297,-1.04,175,33,-.05),(-22,-397,-.59,205,34,-.18),
        (1,-321,.78,204,44,.51),(19,-395,.29,174,32,.17),
        (1,-451,-.35,218,31,-.12),(54,-451,.89,172,22,-.29),
        (-79,-356,-1.43,148,17,.24),(2,-412,-.07,157,31,.09),
        (60,-373,1.26,179,20,-.37),(-11,-256,-1.4,141,17,.09)]:
        _limb(c,r,a,b,angle+r.uniform(-.23,.23),length*r.uniform(.84,1.35),w,level,k,turn)
    shape(c,(-130,8),(-83,-2,-56,-5,-52,-36),(-39,-129,-46,-183,-42,-226),
          (-41,-245,-70,-259,-99,-272),(-73,-275,-45,-249,-39,-262),
          (-41,-319,-68,-321,-107,-368),(-59,-355,-45,-326,-35,-343),
          (-34,-383,-59,-455,-82,-487),(-45,-454,-37,-414,-16,-396),
          (-9,-457,-32,-484,-42,-536),(-6,-472,0,-461,11,-417),
          (37,-451,55,-506,69,-522),(60,-485,46,-438,81,-466),
          (49,-419,25,-408,24,-371),(40,-353,57,-390,92,-397),
          (54,-360,36,-327,26,-292),(16,-245,44,-222,36,-153),
          (37,-87,25,-59,57,-23),(71,-4,90,-11,121,9),(60,6,37,14,14,8),k=k)
    # Exposed bark / chisel marks.
    for a,b,d,e in [(-32,-55,-23,-185),(-23,-39,-15,-110),(3,-95,10,-269),
                    (7,-299,16,-374),(-31,-300,-67,-351),(-24,-354,-31,-404),
                    (19,-11,13,-84),(25,-41,23,-107),(-16,-223,-23,-252)]:
        shape(c,(a,b),((a+d)*.5+4,(b+e)*.5,d,e),((a+d)*.5+r.uniform(4.5,10),(b+e)*.5,a,b),k=W)
    shape(c,(-53,-18),(-49,-56,-55,-98,-45,-142),(-47,-95,-37,-73,-43,-55),(-45,-18,-12,-22,-7,-8),k=W)
    shape(c,(-127,4),(-103,-10,-55,-3,-42,-18),(-23,-31,8,-4,36,-13),(64,-22,72,1,118,2),
          (104,16,-57,17,-123,13),k=W)
    hatch(c,-5,5,185,13,r,k,31)
    c.restore()

def spray(c,x,y,angle,length,seed,scale=1,k=K,depth=4):
    place(c,x,y,scale,abs(scale))
    _limb(c,Random(seed),0,0,angle,length,26,depth,k,-.44)
    c.restore()

def reeds(c,x,y,s,seed=69,k=K,count=14):
    r=Random(seed)
    place(c,x,y,s,abs(s))
    for n in range(count):
        dx=r.uniform(-35,35)
        h=r.uniform(40,177)
        end=dx+r.uniform(-26,62)
        bl=dx+r.uniform(-24,30)
        shape(c,(dx,0),(bl,-h*.62,end,-h),(bl+3,-h*.54,dx+r.uniform(2,5),0),k=k)
        if r.random()<.55:
            shape(c,(end,-h),(end-1,-h-19,end+18,-h-33,end+22,-h-32),
                  (end+18,-h-22,end+17,-h-21,end+11,-h-10),(end+13,-h-18),(end,-h+4),k=k)
        for _ in range(3):
            q=r.uniform(.1,.6)
            a=dx*(1-q)**2+bl*2*q*(1-q)+end*q*q
            b=-h*(1.24*q*(1-q)+q*q)
            d=r.uniform(-66,80)
            shape(c,(a,b),(a+12,-h*.75,a+d,-h*.33),(a+d*.72,-h*.56,a+d*.21,-h*.63,a,b+9),k=k)
    c.restore()

def skyline(c,left,right,base,height,seed=4,k=K):
    r=Random(seed); x=left
    while x<right:
        w=r.uniform(13,62)*height/105
        h=r.uniform(.17,.9)*height
        y=base-h
        box(c,x,y,w,h,k)
        if r.random()<.66:
            box(c,x+w*.35,y-5,w*.32,7,k)
            line(c,x+w*.45,y,x+w*.45,y-r.uniform(8,27),1.25,k)
        if r.random()<.39:
            box(c,x-2,y,w+4,3,k)
            line(c,x+w*.9,y+4,x+w*.9,base,1.5,W)
        a=x+3
        dx=r.choice((5,7,12,13))
        while a<x+w-4:
            b=y+5
            while b<base-4:
                if r.random()<.41:box(c,a,b,dx*r.uniform(.3,.7),3.15,W)
                b+=8
            a+=dx
        x+=w+r.uniform(-1,6)

def antenna(c,x,y,s=1,k=K):
    place(c,x,y,s)
    line(c,0,0,0,-61,2.1,k)
    line(c,-28,-41,27,-59,1.8,k)
    for i in range(7):line(c,-29+8*i,-47-2.66*i,-18+8*i,-33-2.66*i,1.8,k)
    line(c,-15,0,0,-29,1.4,k)
    c.restore()

def mast(c,x,y,s=1,k=K):
    """Concrete utility pole, transformer cans, cross-arms, insulators and service loop."""
    place(c,x,y,s,abs(s))
    poly(c,(-12,0),(-6,-680),(6,-680),(12,0),k=k)
    for j in range(12):
        val=1 if j%2 else -1
        line(c,0,-162-28*j,val*17,-162-28*j,2.8,k)
    for a,b,w in [(-54,-641,109),(-74,-574,130),(-48,-534,95),(-27,-352,65)]:
        line(c,a,b,a+w,b,6,k)
        line(c,a,b,0,b+29,2.5,k)
        line(c,a+w,b,0,b+29,2.5,k)
        for f in (.04,.27,.79,.96):
            d=a+w*f
            line(c,d,b,d,b-17,3,k)
            for e in (8,12,16):oval(c,d,b-e,5,1.55,k)
    for a,b in [(-49,-518),(11,-465)]:
        box(c,a,b,36,60,k,5)
        for i in range(2):box(c,a-1,b+4+i*44,40,3,k)
        for i in (7,23):line(c,a+i,b,a+i,b-13,3,k)
        line(c,a+17,b+60,0,b+60,5,k)
        shape(c,(a+6,b-5),(a-15,b-34,-16,b-71,0,b-60),k=k,w=2)
        line(c,a+31,b+12,a+31,b+43,1.8,W)
    for n in range(5):box(c,-15,-489+35*n,29,3,k)
    shape(c,(-9,-604),(-83,-438,-86,-330,-9,-347),w=2,k=k)
    shape(c,(14,-602),(55,-556,58,-284,0,-277),w=1.8,k=k)
    oval(c,22,-310,17,30,k,3)
    c.restore()

def lamp(c,x,y,s=1,k=K):
    """Cast-metal swan neck, shallow spun lampshade and pear-shaped globe."""
    place(c,x,y,s,abs(s))
    poly(c,(-9,0),(-5,-469),(5,-469),(9,0),k=k)
    box(c,-12,-79,24,79,k,5)
    box(c,-14,-67,28,5,k,2)
    box(c,-17,-17,34,17,k,4)
    line(c,7,-58,7,-20,1.6,W)
    box(c,-8,-433,16,12,k,4)
    shape(c,(0,-466),(-4,-556,122,-563,105,-494),w=9,k=k)
    shape(c,(0,-428),(19,-494,49,-518,106,-509),w=3,k=k)
    line(c,105,-514,105,-478,8,k)
    shape(c,(79,-471),(80,-427,130,-427,132,-471),k=k)
    shape(c,(84,-470),(85,-433,124,-433,127,-470),k=W)
    shape(c,(62,-466),(65,-496,105,-496,105,-496),(119,-494,146,-489,149,-466),
          (139,-458,79,-458,62,-466),k=k)
    oval(c,105,-466,39,3,W)
    box(c,96,-501,18,13,k,3)
    snowcap(c,79,-489,132,-487,4,44)
    c.restore()

def tokyo(c,x,y,h,k=K):
    """Two observatories and a splayed steel trellis."""
    place(c,x,y,h/400)
    levels=[(0,108),(39,69),(78,50),(120,34),(162,23),(186,18),(235,12),(272,10),(307,6)]
    for (a,wa),(b,wb) in zip(levels,levels[1:]):
        for side in (-1,1):
            line(c,side*wa,-a,side*wb,-b,max(1.8,wa*.089),k)
            line(c,side*wa*.76,-a,side*wb*.76,-b,2.1,k)
            line(c,side*wa,-a,side*wb*.76,-b,2.1,k)
            if a>38:line(c,side*wa,-a,-side*wb,-b,max(2,wa*.056),k)
        if a>38:box(c,-wa,-a-1,wa*2,4,k)
    shape(c,(-78,-23),(-30,-88,30,-88,78,-23),(51,-78),(49,-84),(-49,-84),k=k)
    for level,width,height in [(178,51,18),(284,24,12),(309,13,7)]:
        box(c,-width*.5,-level-height,width,height,k)
        line(c,-width*.51,-level-3,width*.51,-level-3,1.8,W)
        box(c,-width*.62,-level-height,width*1.24,3,k)
    poly(c,(-5,-310),(-2,-387),(2,-387),(5,-310),k=k)
    for i in range(5):box(c,-6,-323-i*9,12,4,k)
    line(c,0,-368,0,-400,2.7,k)
    c.restore()
