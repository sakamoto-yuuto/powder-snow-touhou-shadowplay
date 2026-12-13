"""Powder Snow • Concert grand • Original geometric build for the silhouetted film."""
from drawing import *
from layout import *
g=Mesh()
zlid=100.
lid_pivot=np.array([77.6,0,zlid])
lid_angle=radians(31.)
rod_pivot=np.array([-68.,-76.,96.1])
rod_tip=lid_pivot+ry(lid_angle)@(np.array([-51.,-100.,zlid])-lid_pivot)
rod_close=atan2(rod_tip[2]-rod_pivot[2],rod_tip[0]-rod_pivot[0])
rack_pivot=np.array([0,-32.,96.65])
rack_close=radians(71.5)
meta.update(lid_pivot=lid_pivot,lid_close=-lid_angle,rod_pivot=rod_pivot,rod_close=rod_close,rack_pivot=rack_pivot,rack_close=rack_close)
def keyboard():
    for m in notes:
        x=keyx[m]
        g.group('Key %03d'%m,m)
        if m in white:
            lo=x-W/2+.048;hi=x+W/2-.048
            left=keyx[m+1]+.68 if m+1 in keyx and m+1 not in white else lo
            right=keyx[m-1]-.68 if m-1 in keyx and m-1 not in white else hi
            # Single notched ivory top. The head of the key remains full width.
            body=[(left,-19.2),(right,-19.2)]
            if right!=hi:body.extend([(right,-5.12),(hi,-5.12)])
            body.extend([(hi,-.095),(hi-.022,-.035),(hi-.086,0),(lo+.086,0),(lo+.022,-.035),(lo,-.095)])
            if left!=lo:body.extend([(lo,-5.12),(left,-5.12)])
            front=6 if right!=hi else 4
            faces={front:.89,front+1:.77,front-1:.77,front+2:.36,front-2:.36}
            # Dark reveal in each real gap, also visible from a raking lens.
            g.prism(body,71.10,73.77,SOFT,top=.86,bottom=GRAPH,sides=faces)
            g.prism(body,73.77,74.,SOFT,top=PAPER,bottom=.44,sides={front:PAPER,front-1:.84,front+1:.84})
        else:
            # Subtle black key front slope and narrow white polish line on one bevel.
            base=rndbox(x-.577,x+.577,-19.24,-5.28,.11,2)
            rim=rndbox(x-.552,x+.552,-19.24,-5.64,.09,2)
            top=rndbox(x-.484,x+.484,-19.24,-5.76,.08,2)
            g.prism(base,71.15,75.10,I,xy1=rim)
            g.prism(rim,75.1,75.25,I,xy1=top,sides={0:GRAPH,1:STEEL,2:SILVER,3:GRAPH,5:.31,11:.31})
def insignia(x,y,z,r):
    # Six-armed open crystal, drawn as small engraved planes on the fallboard.
    for j in range(6):
        t=j*pi/3
        def p(a,b):
            return (x+r*(a*cos(t)-b*sin(t)),y,z+r*(a*sin(t)+b*cos(t)))
        for pts in [[(.09,-.032),(.78,-.025),(1,0),(.78,.025),(.09,.032)],
                    [(.47,0),(.70,.23),(.64,.24),(.395,0)],
                    [(.47,0),(.70,-.23),(.64,-.24),(.395,0)]]:
            g.face([p(a,b) for a,b in pts],SILVER)
        g.face([p(.15,-.065),p(.32,0),p(.15,.065),p(.065,0)],PAPER)
def fascia():
    g.group('Key bed | cheeks')
    g.prism(rndbox(-77.1,77.1,-53.9,2.05,1.2,5),62.7,68.9)
    g.box(-75.85,75.85,-53.1,-.02,68.9,69.87)
    g.prism(rndbox(-76.55,76.55,-53.,1.35,.85,4),61.84,62.73)
    g.prism(rndbox(-77.15,77.15,.21,2.17,.43,4),68.40,71.18)
    g.box(-71,71,2.16,2.19,68.27,68.43,EDGE)
    g.box(-61.51,61.51,-17.45,-15.63,74.1,75.84,SOFT,top=STEEL)
    for sign in [-1,1]:
        x0,x1=sorted([sign*61.49,sign*70.7])
        g.prism(rndbox(x0,x1,-27.5,.21,.35,3),68.6,75.9)
        g.box(x0+.58,x1-.58,.22,.24,72.49,72.59,STEEL)
        # The doubled ogee rises into the forward shoulder.
        arch=[(-32.,63.),(1.83,63.),(1.83,75.65)]
        arch.extend(bez((1.83,75.65),(1.83,77.5),(-.35,78.25),(-3.2,78.93),7)[1:])
        arch.extend(bez((-3.2,78.93),(-13.7,81.15),(-12.65,95.55),(-23.3,98.22),14)[1:])
        arch.extend([(-26.,98.75),(-32.,98.75)])
        xa,xb=sorted((sign*70.42,sign*77.1))
        g.prism(arch,xa,xb,I,axis='x')
        g.path([(sign*77.13,u,v-.23) for u,v in arch[4:-2]],.083,EDGE,4)
    g.group('Fallboard | crystal inlay')
    side=[(-30.,66.),(-19.45,66.),(-19.45,75.49),(-15.96,75.49),(-15.96,91.1)]
    side.extend(bez((-15.96,91.1),(-15.96,97.),(-21.0,98.8),(-24.1,98.8),12)[1:])
    side.extend([(-29.8,98.8)])
    g.prism(side,-70.8,70.8,axis='x')
    g.box(-65,65,-16.08,-15.91,76.42,76.56,EDGE)
    g.box(-65,65,-16.08,-15.94,76.84,76.92,STEEL)
    g.box(-56,56,-17.5,-17.3,95.17,95.36,SILVER)
    for x in [-1,1]:
        a,b=sorted((x*3.05,x*7.35))
        g.box(a,b,-15.98,-15.926,86.56,86.67,EDGE)
    insignia(0,-15.92,86.62,2.63)
    # Key lock and square end-block pins.
    g.prism(rndbox(68.9,70.58,-2.78,2.78,.45,4),2.18,2.24,STEEL,axis='y')
    g.tube((0,2.235,69.86),(0,2.275,69.86),.345,I,12)
    g.box(-.13,.13,2.24,2.28,69.08,69.86)
    for x in [-66,66]:
        g.tube((x,-3.4,75.88),(x,-3.4,75.98),.35,STEEL,10)
        g.box(x-.16,x+.16,-3.45,-3.36,75.97,76.02)
def rimline(front):
    p=[(-77.1,front),(-77.1,-68.)]
    for a,b,c,n0 in [
        ((-77.1,-126.5),(-16.,-111.),(-12.4,-177.),32),
        ((-10.3,-216.),(-14.,-250.),(15.5,-264.3),25),
        ((41.,-280.8),(77.1,-263.),(77.1,-222.),24)]:
        p.extend(bez(p[-1],a,b,c,n0)[1:])
    p.append((77.1,front))
    return np.asarray(p)
def offset(line,d):
    diff=np.diff(line,axis=0)
    n=np.stack([-diff[:,1],diff[:,0]],axis=1)
    n/=np.linalg.norm(n,axis=1)[:,None]
    norms=np.vstack((n[0],n[1:]+n[:-1],n[-1]))
    norms/=np.linalg.norm(norms,axis=1)[:,None]
    return line+d*norms
def railing(line,a,b,z0,z1,v=I,top=None):
    out=offset(line,a);inside=offset(line,b)
    g.prism([*out,*inside[::-1]],z0,z1,v,top=top)
def cabinet():
    g.group('Bent rim | bass spine')
    line=rimline(-26)
    railing(line,0,6.55,62.7,98.77)
    railing(line,.05,6.61,98.76,99.24,I,top=.055)
    railing(line,-.02,1.30,98.33,98.5,EDGE)
    railing(line,5.88,6.68,97.31,97.56,SILVER)
    low=rimline(-51.)
    railing(low,.7,7.,61.06,62.73)
    railing(low,.2,7.1,62.45,62.87)
    g.group('Soundboard | five braces')
    g.prism(offset(rimline(-26),5.72),76.35,77.7,I)
    g.box(-71.1,71.1,-59.4,-22.7,63.38,81.)
    for a,b in [((-63,-46),(-62,-92)),((-42,-53),(-37,-121)),((-18,-53),(1,-220)),((9,-53),(39,-261)),((47,-53),(69,-230))]:
        g.beam((*a,70),(*b,70),5.5,14.)
    g.group('Hinge rails')
    for y in [-56.,-124.,-202.]:
        g.tube((77.54,y-7.,99.75),(77.54,y+7.,99.75),.81,SOFT,12,hi=SILVER,cap=EDGE)
        g.box(77.,77.46,y-5,y+5,94.4,99.72)
        for j in (-2.8,2.8):
            g.tube((77.3,y+j,96.1),(77.64,y+j,96.1),.31,STEEL,8)
def lid():
    g.group('Lid | raised 31 degrees',2)
    g.transform(ry(lid_angle),lid_pivot)
    base=offset(rimline(-42.7),-.89)
    g.prism(base,zlid,zlid+2.92,I)
    # Rolled edge; contrasting leaf only along the side of the laminated board.
    railing(rimline(-42.7),-.96,-.81,zlid+.56,zlid+.80,EDGE)
    g.box(-77.4,77.4,-42.72,-42.665,100.54,100.78,EDGE)
    g.prism(rndbox(-77.95,77.95,-84.8,-42.74,.85,4),103.27,105.89)
    g.box(-74.,74.,-84.85,-84.77,104.64,104.85,SILVER)
    for x in [-63.,-24.,24.,63.]:
        g.tube((x-4.,-42.59,103.08),(x+4.,-42.59,103.08),.65,SOFT,10,hi=SILVER)
    g.tube((-51,-100,99.17),(-51,-100,100.03),2.14,SOFT,16,cap=STEEL)
    g.group('Lid prop | hinge',0)
    g.prism(rndbox(-72.,-65.,-79.,-73.,.51,3),94.57,96.52)
    g.tube(tuple(rod_pivot+[0,-2.,0]),tuple(rod_pivot+[0,2.,0]),1.61,SOFT,14,cap=STEEL)
    g.group('Lid prop | tapered',3)
    g.beam(rod_pivot,rod_tip,3.06,2.6,I,w2=1.62,d2=1.8)
    g.beam(rod_pivot*.96+rod_tip*.04,rod_pivot*.89+rod_tip*.11,3.18,2.85,I)
    g.tube(rod_pivot*.942+rod_tip*.058,rod_pivot*.939+rod_tip*.061,2.17,SILVER,8)
def rack():
    g.group('Music desk | rail')
    g.prism(rndbox(-68.94,68.94,-36.7,-28.5,.8,4),93.85,95.5)
    g.box(-69.,69.,-35.12,-34.9,95.42,95.7,STEEL)
    g.prism(rndbox(-45.,45.,-34.7,-26.5,.52,4),95.50,96.43)
    g.tube((-43.,-32.,96.52),(43.,-32.,96.52),.81,SOFT,10,hi=STEEL)
    g.group('Music desk | carved fan',4)
    g.transform(rx(-rack_close),rack_pivot)
    # Construct flat on the hinge; rotate the carved frame up from its parked position.
    g.prism(rndbox(-42.,42.,-37.,-31.4,.6,4),95.68,97.53)
    g.prism(rndbox(-42.,42.,-58.3,-55.7,.65,4),95.68,97.53)
    for s in (-1,1):
        x0,x1=sorted([s*38.45,s*42.])
        g.prism(rndbox(x0,x1,-58.3,-31.8,.52,3),95.68,97.53)
        for k in [0,1,2,3]:
            w=.92 if k else 1.1
            a=s*(3.5+8.06*k);b=s*(6.8+8.2*k)
            g.prism([(a-w,-36.9),(b-w,-56.08),(b+w,-56.08),(a+w,-36.9)],95.82,97.4)
    g.prism([(0,-56.6),(4.56,-46.2),(0,-36.),(-4.56,-46.2)],95.78,97.49)
    g.prism([(0,-51.2),(1.76,-46.2),(0,-41.2),(-1.76,-46.2)],97.48,97.52,SILVER)
    g.box(-38.,38.,-57.0,-56.75,97.51,97.57,EDGE)
if __name__=='__main__':
    keyboard();fascia();cabinet();lid();rack()
    g.export(here/'work.npz',**meta)
