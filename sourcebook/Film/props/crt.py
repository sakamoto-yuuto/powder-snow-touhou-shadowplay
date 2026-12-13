"""A compact household CRT with a bowed phosphor face and an optional aerial pair."""
from atelier import *
def slot(g,x,z,w,h,tone=.47,d=-1.85):
    plaque(g,x,z,w,h,d,.047,tone,r=min(.12,h*.47))
def body(g):
    g.group('Case | rounded molding',0)
    def loop(x,z0,z1,y,r):
        return [front(a,b,-y) for a,b in rndbox(-x,x,z0,z1,r,8)]
    # Deep front section, broad shoulder and tapered rear monitor hood.
    spec=[(26.34,-23.61,20.48,2.18,2.44),
          (26.58,-23.83,20.70,2.46,2.52),
          (26.76,-24.,20.87,3.01,2.62),
          (26.78,-24.,20.87,5.,2.62),
          (26.80,-24.01,20.88,5.16,2.62),
          (26.76,-24.,20.87,5.32,2.62),
          (26.76,-24.,20.87,14.42,2.62),
          (26.68,-23.9,20.76,14.88,2.58),
          (26.60,-23.79,20.7,15.02,2.53),
          (26.5,-23.71,20.62,15.25,2.53),
          (26.34,-23.55,20.44,15.39,2.46),
          (24.57,-21.79,18.93,15.52,2.42),
          (23.9,-21.04,18.18,16.55,2.23),
          (21.35,-18.2,15.4,31.5,1.83),
          (18.39,-15.91,12.74,35.3,1.48),
          (11.53,-12.82,10.44,36.15,1.39),
          (9.12,-10.14,7.99,39.05,1.48),
          (8.54,-9.69,7.49,40.3,1.36)]
    shapes=[loop(*row) for row in spec]
    colors=[I,.44,I,EDGE,I,I,.19,I,.49,I,.06,.37,I,.13,I,.065,GRAPH]
    # z up, X right. Depth runs away from the viewer.
    for i,(a,b) in enumerate(zip(shapes,shapes[1:])):
        for j in range(len(a)):
            k=(j+1)%len(a)
            g.face([b[j],b[k],a[k],a[j]],colors[i])
    g.face(shapes[0],I);g.face(shapes[-1][::-1],I)
    # Feet, not a floating frame.
    for x in [-20.5,20.5]:
        g.prism(rndbox(x-3.34,x+3.34,4.86,25.8,.73,3),-25.14,-23.0,I)
        g.prism(rndbox(x-2.92,x+2.92,5.31,24.4,.68,3),-25.45,-25.,GRAPH)
    g.prism(rndbox(-24.26,24.26,4.1,22.63,.91,4),-24.54,-23.51,I)
    g.group('Case | remote and ventilation',0)
    for sign in [-1,1]:
        x=sign*26.771
        for i in range(12):
            y0=6.3+(i//6)*3.73;z0=13.1-1.08*(i%6)
            path=rndbox(y0,y0+2.88,z0,z0+.27,.113,3)
            g.prism(path,*sorted((x-.017*sign,x+.037*sign)),STEEL,axis='x')
        for y,z in [(6.84,-17.5),(12.9,-17.5),(12.9,17.1),(6.84,17.1)]:
            g.tube((x-sign*.13,y,z),(x+.04*sign,y,z),.23,GRAPH,10,cap=.41)
        # Row of shallow vents cut into the sloping side.
        for j in range(13):
            y=18.48+j*.91
            def pos(yp,zp):
                return (sign*(23.93-(yp-16.55)*2.55/14.95),yp,zp)
            for h in [0,1]:
                low=2.2+h*5.76;high=low+4.85
                g.face([pos(y,low),pos(y+.28,low+.06),pos(y+.28,high),pos(y,high-.05)],.47)
    for k in range(39):
        x=-18.8+k*.99
        g.prism(rndbox(x-.145,x+.145,6.6,12.80,.125,2),20.85,20.9,GRAPH)
    g.prism(rndbox(-6.23,6.23,5.79,10.38,.51),20.9,21.42,I)
    g.prism(rndbox(-5.73,5.73,6.,10.03,.44),21.41,21.53,STEEL)
    g.prism(rndbox(-5.53,5.53,6.12,9.87,.41),21.51,21.71,I)
    for j in range(7):
        z=1.54+j*.64
        g.box(-6.1,6.1,40.29,40.34,z,z+.156,.24)
    for x in [-5.88,-3.77,-1.66]:
        g.tube((x,40.27,-5.2),(x,40.85,-5.2),.7,STEEL,14)
        g.tube((x,40.82,-5.2),(x,40.9,-5.2),.5,I,12)
def antenna(g):
    g.group('Aerials | telescopic pair',2)
    g.prism(rndbox(-5.25,5.25,9.33,13.74,.72),20.86,21.29,I)
    tips=[]
    for s in [-1,1]:
        p=np.array([3.14*s,11.73,21.84])
        q=np.array([s*(26.72 if s<0 else 22.41),15.3,(42.75 if s<0 else 46.36)])
        tips.append(q)
        v=q-p
        bauble(g,p,1.04,I)
        for a,b,r in [(0,.29,.371),(.29,.61,.259),(.61,1.,.178)]:
            g.tube(p+v*a,p+v*b,r,I,8,hi=STEEL)
            if b<1:
                g.tube(p+v*(b-.021),p+v*(b+.008),r+.13,SOFT,8,hi=SILVER)
                g.tube(p+v*(b-.017),p+v*(b-.009),r+.147,SILVER,8)
        bauble(g,q,.545,I)
    return np.asarray(tips,'f')
def hardware(g):
    g.group('Sound | twin vertical grilles',0)
    for x in (-23.36,23.36):
        plaque(g,x,.34,3.68,31.96,-2.3,.37,.072,.74)
        for i in range(53):
            z=15.215-i*.571
            slot(g,x,z,2.65,.127,.49,-1.943)
        plaque(g,x-1.69,.45,.091,29.58,-1.94,.08,.59,.04)
    slot(g,0,17.63,16.8,.094,.43,-2.193)
    slot(g,0,18.07,5.24,.21,SILVER,-2.196)
    slot(g,0,-16.44,48.2,.083,.5,-2.191)
    g.group('Panel | push selectors',0)
    for i in range(6):
        x=10.6+i*2.35
        plaque(g,x,-19.91,2.01,1.8,-2.23,.35,.16,.29)
        plaque(g,x,-19.91,1.79,1.57,-1.92,.28,I,.19)
        slot(g,x,-19.23,1.3,.111,.77,-1.67)
        slot(g,x,-21.43,.55,.094,.54,-2.18)
    g.tube((6.85,2.21,-19.9),(6.85,1.54,-19.9),.43,.32,18,cap=PAPER)
    for x,r,z in [(-6.43,.39,-19.94),(-4.97,.39,-19.94)]:
        g.tube((x,2.19,z),(x,1.94,z),r,.21,12,cap=SILVER)
        g.tube((x,1.94,z),(x,1.87,z),r*.63,I,12)
    slot(g,.33,-19.47,4.23,.102,EDGE,-2.19)
    slot(g,.32,-19.88,3.02,.124,STEEL,-2.19)
    # Asymmetrical, unbranded twin selector wheels with graduations.
    pivots=[]
    for index,(x,z,r,theta) in enumerate([(-20.4,-19.91,2.45,.87),(-14.28,-19.91,1.60,1.39)]):
        pivots.append((x,1.95,z))
        g.group('Dial %d | graduations'%(index+1))
        g.tube((x,2.20,z),(x,1.88,z),r+.33,SOFT,48,cap=GRAPH)
        g.tube((x,1.90,z),(x,1.82,z),r+.165,I,48)
        for j in range(15):
            t=radians(-18)+j*radians(216)/14
            u,v=cos(t),sin(t)
            l0=r+.46;l1=r+(.92 if j%7==0 else .74)
            g.beam((x+u*l0,2.139,z+v*l0),(x+u*l1,2.139,z+v*l1),.103,.072,SILVER)
        g.group('Dial %d | knurled paddle'%(index+1),index+3)
        g.tube((x,1.86,z),(x,.85,z),r,I,40,cap=.78)
        g.tube((x,.87,z),(x,.66,z),r*.938,EDGE,40,cap=I)
        g.tube((x,.70,z),(x,.62,z),r*.85,GRAPH,40,cap=.73)
        for k in range(24):
            t=tau*k/24
            g.tube((x+r*cos(t),.96,z+r*sin(t)),(x+r*cos(t),1.75,z+r*sin(t)),.047,STEEL,4)
        g.beam((x+r*.87*cos(theta),.59,z+r*.87*sin(theta)),(x-r*.87*cos(theta),.59,z-r*.87*sin(theta)),.29,r*.38,I)
        g.beam((x+r*.83*cos(theta),.418,z+r*.83*sin(theta)),(x+r*.46*cos(theta),.418,z+r*.46*sin(theta)),.116,.16,PAPER)
    return np.asarray(pivots,'f')
def screen(g):
    cols,rows=60,44
    def coord(i,j):
        x=40.*i/cols-20.;z=30.*j/rows-15.
        u=max(0.,abs(x)-15.8)
        v=max(0.,abs(z)-10.8)
        t=max(u,v)/max(hypot(u,v),1e-10)
        if u>0 and v>0:
            x-=np.sign(x)*u*(1-t);z-=np.sign(z)*v*(1-t)
        x=x*(1.-.014*(z/15.)**2)
        z=z*(1.-.021*(x/20.)**2)
        y=1.04*(x/20.)**2+.807*(z/15.)**2
        return x,y,z
    nodes=[[coord(i,j) for i in range(cols+1)] for j in range(rows+1)]
    boundary=nodes[0]+[row[-1] for row in nodes[1:]]+nodes[-1][-2::-1]+[row[0] for row in nodes[-2:0:-1]]
    g.group('Glass | curved bezel',0)
    def edge(w,y):
        return [(x*(1.+w/20.),depth if y is None else y,z*(1.+w/15.)) for x,depth,z in boundary]
    loops=[edge(-.02,None),edge(.11,.83),edge(.17,.49),edge(.37,.32),edge(.96,.43),edge(1.10,.56),edge(1.71,2.22)]
    for i,(a,b) in enumerate(zip(loops,loops[1:])):
        for j in range(len(a)):
            k=(j+1)%len(a)
            g.face((a[j],b[j],b[k],a[k]),[I,.29,.71,I,.84,.1][i])
    g.group('Glass | picture surface',1)
    v0=len(g.verts);t0=len(g.tris)
    for j in range(rows):
        for i in range(cols):
            g.face((nodes[j][i],nodes[j][i+1],nodes[j+1][i+1],nodes[j+1][i]),PAPER)
    face=np.array(g.verts[v0:],'f')
    uv=np.full((len(g.verts),2),-1.,'f')
    uv[v0:,0]=.5+face[:,0]/40.
    uv[v0:,1]=.5-face[:,2]/30.
    local_tri=np.array(g.tris[t0:],'uint32')-v0
    dots=np.unique(local_tri)
    assert len(dots)==len(face)
    return dict(uv=uv,screen_idx=np.arange(v0,len(g.verts),dtype='uint32'),screen_verts=face,screen_uv=uv[v0:],screen_tris=local_tri,screen_size=np.array([40.,30.],'f'),screen_center=np.zeros(3,'f'),screen_bounds=np.array([[-20.,0.,-15.],[20.,np.max(face[:,1]),15.]],'f'))
def build():
    g=Mesh()
    body(g)
    tips=antenna(g)
    dials=hardware(g)
    data=screen(g)
    finish(g,'crt',**data,feet=np.array([0.,13.4,-25.45],'f'),tips=tips,dials=dials,power=np.array([6.85,1.54,-19.9],'f'))
if __name__=='__main__':build()
