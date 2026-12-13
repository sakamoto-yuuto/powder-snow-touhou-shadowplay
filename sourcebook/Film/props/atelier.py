"""Stage props, ink drawn in centimetres. Front normal is -Y. +X reads right."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent/'artkeys'))
from drawing import *
def front(x,z,d):return (x,-d,z)
def side(x,z,d):return (d,x,z)
def wrap(g,levels,colors,close=True):
    for j,(p,q) in enumerate(zip(levels,levels[1:])):
        col=colors[j]
        for i in range(len(p)):
            h=(i+1)%len(p)
            g.face([p[i],p[h],q[h],q[i]],col if not callable(col) else col(i))
    if close:
        g.face(levels[0][::-1],I)
        g.face(levels[-1],I)
def lathing(g,levels,n=36):
    rings=[[(x,y,z) for x,y in circle(0,0,r,n)] for z,r,*_ in levels]
    wrap(g,rings,[item[2] for item in levels[1:]])
def marker(g,pivot,axis,value,length,depth):
    x,y,z=pivot
    g.tube((x,y,z),(x,y+length,z),depth,value,axis)
def bauble(g,center,r,value=I):
    c=np.array(center)
    loops=[]
    for t in np.linspace(-1.50,1.50,10):
        loops.append([c+np.array([x,y,r*sin(t)]) for x,y in circle(0,0,r*cos(t),16)])
    wrap(g,loops,[value]*9)
def plaque(g,x,z,w,h,depth,thick=.06,v=EDGE,r=.06,mapfn=front):
    g.prism(rndbox(x-w*.5,x+w*.5,z-h*.5,z+h*.5,r,3),depth,depth+thick,v,mapfn=mapfn)
def finish(g,stem,**data):
    data.setdefault('uv',np.full((len(g.verts),2),-1.,'f'))
    data.setdefault('front',np.array([0,-1.,0.],'f'))
    data.setdefault('up',np.array([0,0,1.],'f'))
    data.setdefault('units',np.array('cm'))
    # A negative stage can be drawn directly from this second ink pass.
    data.setdefault('inverse',1.-np.asarray(g.val,'f'))
    g.export(here/(stem+'.npz'),**data)
def mic():
    g=Mesh()
    g.group('Shell | conical handle',0)
    def side_ink(j):
        if j in [6,22,35]:return .47
        if j in [7,36]:return .13
        return I
    levels=[(-8.60,.54,I),(-8.46,.71,SOFT),(-8.02,.74,I),(-7.77,.916,I),(-7.65,.97,SILVER),(-7.32,.97,I),(-7.21,.96,.13),(-6.94,1.012,I),(-6.79,1.035,EDGE),(-6.61,1.035,I),(4.26,1.446,side_ink),(4.56,1.54,I),(4.68,1.54,PAPER),(4.78,1.47,I),(4.96,1.45,GRAPH),(5.35,1.53,I),(5.49,1.54,SILVER),(5.77,1.61,I),(6.05,1.79,GRAPH),(6.32,1.79,I),(6.48,1.73,EDGE),(6.67,1.65,I)]
    lathing(g,levels,44)
    g.group('Head | acoustic liner',1)
    zc=8.45
    ang=np.linspace(-.94,1.54,25)
    levels=[(zc+2.47*sin(t),2.47*cos(t),I) for t in ang]
    levels.append((10.95,.052,I))
    lathing(g,levels,40)
    g.group('Head | diamond grille',2)
    # Alternating helical foils follow a shell around the acoustical foam.
    for s in [-1,1]:
        for k in range(25):
            rows=[]
            phase=tau*k/25
            for t in np.linspace(-.90,1.457,40):
                theta=phase+s*t*1.20
                radius=2.490 if s>0 else 2.500
                delta=.022+.003*cos(3.1*t)
                yy=radius*cos(t)
                rows.append([(yy*cos(theta+d),yy*sin(theta+d),zc+radius*sin(t)) for d in [-delta,delta]])
            for j,(a,b) in enumerate(zip(rows,rows[1:])):
                val=.71 if s<0 else .93
                if j<7:val*=.64
                if j>32:val*=.76
                g.face([a[0],a[1],b[1],b[0]],val)
    g.group('Head | shock band',3)
    lathing(g,[(8.06,2.46,I),(8.145,2.54,SILVER),(8.23,2.563,I),(8.29,2.565,PAPER),(8.58,2.565,I),(8.68,2.563,PAPER),(8.77,2.543,SOFT),(8.84,2.46,SILVER)],44)
    g.tube((0,0,10.896),(0,0,10.94),.30,I,24,cap=STEEL)
    finish(g,'mic',grip=np.zeros(3,'f'),head=np.array([0,0,8.45],'f'),tip=np.array([0,0,10.95],'f'),tail=np.array([0,0,-8.60],'f'),grip_radius=np.float32(1.29),axis=np.array([0,0,1.],'f'),head_radius=np.float32(2.565))
def glyph_A(g,mapfn,d,cx,cz,h):
    def pts(path):return [(cx+h*x,cz+h*z) for x,z in path]
    # Stencilled top and lower crossbar, cast slightly proud of the light box.
    g.prism(pts([(-.41,-.5),(-.253,-.5),(.0,.315),(.254,-.5),(.418,-.5),(.105,.5),(-.102,.5)]),d,d+.023,PAPER,mapfn=mapfn)
    g.prism(pts([(-.236,-.225),(.257,-.225),(.207,-.074),(-.204,-.074)]),d+.01,d+.035,PAPER,mapfn=mapfn)
def tally():
    g=Mesh()
    g.group('Housing | camera surveyor',0)
    levels=[(0.,14.66,16.,.89),(.43,15.14,16.56,1.03),(.64,15.17,16.6,1.19),(8.8,15.17,16.62,1.18),(9.65,15.,16.51,1.17),(10.13,14.64,16.12,1.14)]
    g.loft([(z,rndbox(-w,w,-d,d,r,4)) for z,w,d,r in levels],I,edge={1:.38,4:.36},top=.072)
    # Mounting shoe and horizontal panel breaks.
    g.prism(rndbox(-12.78,12.78,-12,13.92,.8,4),.12,1.12,I)
    for s in [-1,1]:
        g.box(min(s*15.14,s*15.2),max(s*15.14,s*15.2),-13.,13.,1.72,1.84,STEEL)
        for j in range(3):
            for k in range(6):
                y=-9.1+j*7.26
                z=3.46+k*.83
                p=rndbox(y-2.11,y+2.11,z-.17,z+.17,.142,3)
                g.prism(p,min(s*15.15,s*15.22),max(s*15.15,s*15.22),.46,axis='x')
        for y in [-13.2,12.6]:
            g.tube((s*15.12,y,8.14),(s*15.25,y,8.14),.3,GRAPH,10,cap=SILVER)
    for s in [-1,1]:
        g.tube((s*11.75,-16.3,4.28),(s*11.75,-17.05,4.28),.84,GRAPH,12,cap=SILVER)
        g.tube((s*11.75,-17.,4.28),(s*11.75,-17.11,4.28),.57,I,12)
        plaque(g,11.75*s,4.28,.69,.083,17.102,.034,SILVER)
    g.prism(rndbox(-5.51,5.51,-17.83,-3.92,.61,3),9.82,10.69,I)
    g.prism(rndbox(-5.32,5.32,-17.54,-4.17,.48,3),10.51,10.78,.72)
    g.group('Lamp | wraparound diffuser',1)
    # L-shaped side profile: the leading face drops across the top edge of the camera.
    path=[(-19.3,6.18),(-19.14,5.88),(-18.79,5.74),(-17.42,5.74),(-17.14,5.89),(-17.05,6.21),(-17.05,10.67),(-4.68,10.67),(-4.49,10.95),(-4.49,15.73),(-4.64,16.21),(-5.14,16.53),(-18.46,16.53),(-18.97,16.31),(-19.3,15.75)]
    g.prism(path,-4.97,4.97,.50,axis='x',bottom=.54,top=.54,sides={14:.62,12:.75,11:.70,13:.83,10:.69})
    for s in [-1,1]:
        g.beam((4.75*s,-19.318,6.52),(4.75*s,-19.318,15.69),.09,.025,.82)
        g.beam((4.74*s,-18.52,16.541),(4.74*s,-5.32,16.541),.09,.027,.91)
    g.group('Lamp | A stencil',2)
    glyph_A(g,front,19.314,0,11.04,5.57)
    glyph_A(g,side,4.977,-11.52,13.54,3.35)
    glyph_A(g,lambda u,v,d:(-d,-u,v),4.977,11.52,13.54,3.35)
    finish(g,'tally',lamp=np.array([0,-19.33,11.04],'f'),base=np.zeros(3,'f'),side_lamp=np.array([4.99,-11.52,13.54],'f'),tint=np.array([1.,.21,.14],'f'))
if __name__=='__main__':mic();tally()
