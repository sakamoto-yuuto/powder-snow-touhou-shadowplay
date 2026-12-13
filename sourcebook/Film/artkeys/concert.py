"""Hardware, tuned scale and seat for grand.py."""
from grand import *
def ring(x,y,z,r,thick,v=EDGE,n=24):
    points=circle(x,y,r,n)
    inner=circle(x,y,r-thick,n)
    for i,p in enumerate(points):g.face([points[i-1]+(z,),p+(z,),inner[i]+(z,),inner[i-1]+(z,)],v)
def fitting(x,y,z,r=.80):
    g.tube((x,y,z-.5),(x,y,z+.2),r,SOFT,10,cap=SILVER)
    g.tube((x,y,z+.19),(x,y,z+.38),.61*r,I,6,cap=GRAPH)
    g.box(x-.34*r,x+.34*r,y-.062*r,y+.062*r,z+.36,z+.418,SILVER)
def plate():
    g.group('Plate | perimeter and overstringing')
    line=rimline(-48.)
    railing(line,6.22,9.6,80.2,88.15,SOFT,top=GRAPH)
    railing(line,8.93,9.13,88.10,88.35,SILVER)
    g.prism([(-70,-44),(69,-44),(69,-51),(59.5,-76),(39,-78),(28.8,-67),(-64,-66),(-70,-62)],79,87.6,SOFT)
    g.prism(rndbox(-69.,69.,-54.65,-41.2,.95,4),87.6,88.68,SOFT,top=GRAPH)
    for x,y in [(-67,-50),(-34,-46),(-6,-52),(22,-44),(48,-52),(66,-48)]:fitting(x,y,88.68)
    g.group('Plate | duplex bridges')
    # Two independent bridges carry the crossing bass group above the treble courses.
    bass=[(38.-32.3*s,-253.+27.*s+9*s*s-.40) for s in np.linspace(-.03,1.032,25)]
    treble=[(61.-122*s,-187.+105*(s**.72)-13*sin(pi*s)-.81) for s in np.linspace(0,1.018,54)]
    treble.insert(0,(62.3,-190.4))
    for path,z in [(bass,91.94),(treble,88.76)]:
        line=np.array(path)
        railing(line,-2.56,2.6,77.48,z,SOFT,top=GRAPH)
        railing(line,-2.,-1.67,z-.04,z+.08,SILVER)
    for x,y in [(13,-245),(32,-253),(53,-249),(51,-177),(37,-154),(21,-137),(-12,-121),(-51,-95)]:
        g.tube((x,y,77.),(x,y,79.),1.49,I,12,cap=GRAPH)
        ring(x,y,79.03,1.4,.22,SILVER,12)
    # Top and bottom anchor paths are kept separate to make camera traversal easy.
    strings=[]
    for i,m in enumerate(notes):
        if i<24:
            s=i/23
            x0=65.-33.2*s
            x1=38.-32.3*s
            y1=-253.+27.*s+9*s*s
            z=92.37
            count=1 if i<10 else 2
        else:
            s=(i-24)/63
            x0=27.-92.8*s
            x1=61.-122*s
            y1=-187.+105*(s**.72)-13*sin(pi*s)
            z=89.33
            count=3
        for j in range(count):
            shift=(j-(count-1)/2)*(.377 if count==3 else .448)
            a=(x0+shift,-44.58-2.1*j-1.23*(i%2),z)
            b=(x1+shift*1.22,y1-.81*j,z)
            strings.append((i,j,count,a,b))
    assert len(strings)==230
    g.group('Plate | tuning pins')
    for i,j,count,a,b in strings:
        x,y,z=a
        g.tube((x,y,88.47),(x,y,z+.89),.239,GRAPH,6,hi=STEEL,cap=EDGE)
        x,y,z=b
        g.tube((x,y,z-2.1),(x,y,z+.66),.183,GRAPH,5,cap=SILVER)
    g.group('Scale | plain tri-chords')
    for i,j,count,a,b in strings:
        if count<3:continue
        g.tube(a,b,.055 if j!=1 else .071,STEEL if j==0 else SILVER,4)
    g.group('Scale | copper and bichords')
    for i,j,count,a,b in strings:
        if count==3:continue
        g.tube(a,b,.097 if count==2 else .133,.77 if j==0 else .53,6)
    g.group('Scale | felts and agraffes')
    for i,j,count,a,b in strings:
        if j or i>67:continue
        x,y,z=a;u,v,_=b
        y0=-59.1-2.08*sin(i*.089)
        cx=x+(y0-y)/(v-y)*(u-x)+.18*(count-1)
        slope=(u-x)/(v-y)
        g.beam((cx+slope*2.77,y0+2.77,z+.55),(cx-slope*2.68,y0-2.68,z+.55),1.13,1.12,I)
        g.beam((cx+slope*2.60,y0+2.6,z+1.19),(cx-slope*2.63,y0-2.63,z+1.19),.91,.28,GRAPH)
        g.beam((cx+slope*2.41,y0+2.41,z+1.38),(cx+slope*.79,y0+.79,z+1.38),.25,.11,STEEL)
    g.group('Plate | radial struts')
    for a,b,c,d in [
        ((-67,-57),(-61,-83),(-46,-100),(-36,-115)),
        ((-42,-54),(-41,-92),(-26,-92),(-18,-130)),
        ((-16,-51),(-14,-113),(0,-132),(-3,-174)),
        ((5,-52),(11,-91),(31,-153),(23,-252)),
        ((30.2,-50),(46,-82),(68,-177),(58,-238)),
        ((67.2,-52),(62.,-121),(68,-159),(67,-207))]:
        line=np.array(bez(a,b,c,d,20))
        railing(line,-1.93,1.93,93.05,95.04,I,top=SOFT)
        railing(line,-1.47,-1.11,95.01,95.16,SILVER)
        railing(line,.96,1.41,95.,95.11,GRAPH)
        for x,y in [a,d]:
            g.tube((x,y,77.36),(x,y,94.99),2.35,I,12,cap=SOFT)
            fitting(x,y,95.07,1.11)
    # Recessed circular reliefs and star-like cast fasteners in the bass tail.
    for x,y,r in [(40,-223,6.24),(44.5,-205,5.14),(47.7,-189,4.05)]:
        g.tube((x,y,77.4),(x,y,86.78),r,SOFT,28,cap=I)
        ring(x,y,86.82,r,.45,STEEL)
        ring(x,y,86.83,r-1.02,.20,GRAPH)
    for p0,p1 in [((-68,-54),(28,-54)),((30.3,-54),(67.6,-54))]:
        g.beam((*p0,94.37),(*p1,94.37),1.85,1.05,I)
        g.beam((*p0,94.98),(*p1,94.98),.25,.16,SILVER)
def square(x,y,w,r=.42,n=2):
    return rndbox(x-w*.5,x+w*.5,y-w*.5,y+w*.5,r,n)
def legs():
    for j,(x,y) in enumerate([(-66.3,-28.),(66.3,-28.),(29.,-241.)]):
        g.group('Leg %d | tapered and fluted'%(j+1))
        levels=[(8.5,6.12),(12.5,6.48),(13.4,6.5),(14.0,6.15),(42.,9.5),(47.,10.1),(48.8,10.33),(49.3,11.),(50.1,11.),(50.75,10.82),(54.6,11.33),(57.0,12.83),(58.14,15.4),(60.,15.4),(60.65,16.39),(62.85,16.4)]
        g.loft([(z,square(x,y,w,.59,2)) for z,w in levels],I)
        for z,w,h in [(12.56,6.53,.25),(49.4,11.04,.31),(58.27,15.48,.20)]:
            g.prism(square(x,y,w),z,z+h,SILVER)
        # One isolated polish facet follows the taper, never an all-around outline.
        g.face([(x-2.23,y+3.139,14.7),(x-2.07,y+3.139,14.7),(x-3.51,y+4.999,45.48),(x-3.66,y+4.999,45.48)],STEEL)
        g.group('Leg %d | twin castor'%(j+1))
        g.tube((x,y,6.48),(x,y,9.4),3.41,SOFT,14,hi=STEEL)
        g.tube((x,y,7.1),(x,y,7.39),3.53,SILVER,16)
        g.box(x-1.22,x+1.22,y-1.71,y+2.04,2.87,7.29)
        for side in (-1,1):
            x1,x2=sorted([x+side*1.04,x+side*3.07])
            g.tube((x1,y,3.31),(x2,y,3.31),3.31,I,20)
            x1,x2=sorted([x+side*3.02,x+side*3.21])
            g.tube((x1,y,3.31),(x2,y,3.31),2.21,STEEL,18,cap=SILVER)
            x1,x2=sorted([x+side*3.17,x+side*3.32])
            g.tube((x1,y,3.31),(x2,y,3.31),1.62,I,16)
            g.tube((x-3.42,y,3.31),(x+3.42,y,3.31),.52,SILVER,10) if side>0 else None
def lyre():
    g.group('Lyre | brace and rods')
    g.prism(rndbox(-16,16,-36.,-21.,1.45),57.02,62.53)
    g.prism(rndbox(-14.2,14.2,-34.45,-22.5,1.21),55.09,57.43)
    g.prism(rndbox(-12.,12.,-35.2,-22.,1.02),3.23,10.3)
    g.prism(rndbox(-12.39,12.39,-35.6,-21.6,1.35),9.76,10.69)
    g.box(-10.5,10.5,-21.72,-21.56,9.92,10.14,SILVER)
    for s in [-1,1]:
        g.tube((7.48*s,-32.4,9.),(11.9*s,-73.4,62.7),.77,I,8,hi=STEEL)
        g.loft([(z,square(s*x,-28.4,w,.39)) for z,x,w in [(10.1,8.9,4.51),(12.3,8.7,4.73),(13.1,8.7,4.13),(25.2,7.55,3.5),(42,8.3,3.9),(50.6,9.41,4.53),(52.44,9.7,5.92),(55.73,9.7,6.37)]])
    for x in (-3.64,0,3.64):
        g.tube((x,-28.4,10.63),(x,-28.4,55.35),.38,SOFT,7,hi=SILVER)
    g.group('Lyre | polished pedals')
    for x in (-5.7,0,5.7):
        g.beam((x,-25,6.42),(x,-14.12,5.53),1.85,1.35,I)
        g.loft([(4.74,circle(x,-14.4,1.50,16,2.91)),(5.08,circle(x,-14.41,1.84,16,3.37)),(5.69,circle(x,-14.41,1.83,16,3.35)),(6.27,circle(x,-14.41,1.36,16,2.87)),(6.32,circle(x,-14.41,1.09,16,2.35))],I,edge={2:SILVER},top=EDGE)
        g.tube((x,-22.13,6.10),(x,-21.75,6.10),1.83,SOFT,14,cap=GRAPH)
def seat():
    g.group('Seat | tapered feet and apron',1)
    for x in [-25.6,25.6]:
        for y in [32.75,57.25]:
            g.loft([(z,square(x,y,w)) for z,w in [(0.,3.49),(.65,3.58),(1.17,3.29),(3.0,3.3),(28.,4.66),(31.31,4.76),(31.91,5.21),(33.23,5.21),(36.24,5.47)]])
            g.prism(square(x,y,5.23),32.12,32.32,STEEL)
    g.prism(rndbox(-28.6,28.6,29.4,60.6,1.13),34.17,39.11)
    g.prism(rndbox(-29.,29.,29.13,60.87,1.29),38.23,39.25)
    g.prism(rndbox(-26.5,26.5,30.3,59.7,1.7),39.,41.5)
    for sign in [-1,1]:
        g.tube((27.*sign,45.,37.),(31.*sign,45.,37.),1.1,SOFT,10)
        g.tube((30.1*sign,45.,37.),(32.1*sign,45.,37.),2.68,I,18)
        g.tube((32.08*sign,45.,37.),(32.27*sign,45.,37.),1.94,SILVER,18)
        g.tube((32.26*sign,45.,37.),(32.40*sign,45.,37.),1.63,I,16)
    g.group('Seat | leather cushion',1)
    levels=[(40.3,28.27,15.88,2.21),(40.89,29.96,17.24,2.79),(41.67,30.55,17.61,3.19),(42.82,30.79,17.86,3.51),(43.12,31.,18.,3.55),(43.31,30.88,17.92,3.45),(45.21,30.96,17.89,3.51),(46.61,30.52,17.53,3.58),(47.4,29.95,16.85,3.68),(48.22,28.38,15.72,4.08),(48.73,26.34,14.19,4.51),(49.,24.7,12.58,4.72)]
    g.loft([(z,rndbox(-a,a,45-b,45+b,r,7)) for z,a,b,r in levels],I,edge={4:STEEL})
    for x in [-18,-6,6,18]:
        for y in [39.1,50.9]:
            g.tube((x,y,48.88),(x,y,49.03),.88,SOFT,14)
            ring(x,y,49.045,.64,.091,STEEL,14)
            for dx,dy in [(-1,1),(1,-1)]:
                g.face([(x+dx*.85,y+dy*.74,49.02),(x+dx*.68,y+dy*.91,49.02),(x+dx*3.38,y+dy*3.1,49.02)],GRAPH)
def build():
    keyboard();fascia();cabinet();lid();rack();legs();lyre();seat();plate()
    g.export(here/'piano.npz',**meta)
if __name__=='__main__':build()
