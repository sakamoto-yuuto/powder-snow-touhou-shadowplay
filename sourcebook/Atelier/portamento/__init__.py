"""Original rest-space topology. Units are centimetres. No scene or I/O side effects."""
from math import sin, cos, tau, pi, sqrt, copysign
from atlas import Guide, torso, torso_section, soft, blend
from atelierkit import mesh, mat, skin


def _arc(points, n=40):
    """Periodic cubic through the artist's cross-section landmarks."""
    contour = []
    for k in range(n):
        i = k*len(points)//n
        t = k*len(points)/n - i
        a,b,c,d = [points[(i+offset) % len(points)] for offset in (-1,0,1,2)]
        contour.append(tuple(q + .5*t*((r-p) + t*((2*p-5*q+4*r-s) +
                       t*(3*(q-r)+s-p))) for p,q,r,s in zip(a,b,c,d)))
    return contour


class Cage:
    """Closed manifold quads. Patches refer to shared indices, including at the shoulder."""
    def __init__(self):
        self.v = []
        self.f = []
        self.slot = []

    def ring(self, points):
        base = len(self.v)
        self.v.extend(points)
        return list(range(base, len(self.v)))

    def face(self, quad, slot=0, reverse=False):
        self.f.append(quad[::-1] if reverse else quad)
        self.slot.append(slot)

    def bridge(self, lower, upper, slot=0, reverse=False):
        assert len(lower) == len(upper)
        for i in range(-1, len(lower)-1):
            self.face([lower[i],lower[i+1],upper[i+1],upper[i]],slot,reverse)

    def cap(self, ring, top, slot=0):
        """End with a ring of quads. The pole always sits well inside clothing."""
        center = self.ring([tuple(sum(self.v[i][k] for i in ring)/len(ring) for k in range(3))])[0]
        for i in range(0,len(ring),2):
            self.face([ring[i-1],ring[i],ring[(i+1)%len(ring)],center],slot,not top)

    def finish(self, name, palette, sub=1):
        obj = mesh(name,self.v,self.f,palette[0],sub=sub)
        for m in palette[1:]:
            obj.data.materials.append(m)
        if len(palette)>1:
            obj.data.polygons.foreach_set('material_index', self.slot)
        return obj


# z, X, Y, mediolateral and anteroposterior radii. Horizontal slices through an A pose.
_ARM = Guide([
    (83.38,26.576,-1.68,.75,1.08), (83.77,26.427,-1.62,1.30,1.65),
    (84.19,26.267,-1.554,1.54,1.96), (84.47,26.16,-1.51,1.58,2.00),
    (85.50,25.767,-1.349,1.56,1.97), (86.50,25.385,-1.193,1.60,1.99),
    (87.50,25.003,-1.037,1.66,2.03), (88.50,24.621,-.881,1.73,2.09),
    (89.50,24.239,-.725,1.81,2.16), (92.,23.18,-.36,2.08,2.34),
    (95.5,21.75,.16,2.47,2.60), (98.1,20.76,.58,2.67,2.74),
    (100.4,19.87,.97,2.60,2.67), (103.05,19.06,1.39,2.43,2.40),
    (104.4,18.65,1.41,2.38,2.35), (107.4,17.92,1.30,2.40,2.42),
    (111.,16.98,1.06,2.55,2.58), (113.8,16.17,.8,2.63,2.64),
    (116.,15.49,.64,2.66,2.67), (118.,14.91,.50,2.75,2.78)
])


def _arm_ring(role,z,side):
    cx,cy,rx,ry = _ARM(z)
    ring = []
    for k in range(40):
        u = tau*k/40
        c,s = cos(u),sin(u)
        # Olecranon and epicondyles are offset. The inner elbow stays soft.
        x = cx + rx*c - .105*soft(c,-1,.26)*soft(z,103.33,.87)
        y = cy + ry*s + .24*soft(s,1,.19)*soft(z,103.18,1.21)
        y += .13*soft(s,-1,.30)*soft(z,104.12,1.24)
        y -= .09*soft(s,-1,.4)*soft(z,110.1,2.22)
        if role=='R':
            # Low ridges lead into the inside of the bent silk glove.
            crease = z-103.81-.64*c
            taper = soft(s,-.86,.74)
            offset = taper*(.097*soft(crease,0,.42)-.069*soft(crease,.55,.43)
                            +.066*soft(crease,1.08,.41))
            # An integral doubled hem. It shares the arm's surface and cannot slide off.
            q = z-116.6
            offset += .11*blend((q+1.57)/.21)*blend(-q/.16)
            offset += .054*soft(q,-.16,.135)+.042*soft(q,-1.4,.13)
            x += offset*c
            y += offset*s
        ring.append((side*x,y,z))
    return ring


# Each row walks around the arm from the upper deltoid to back, axilla, front, then up.
# A single welded patch turns the horizontal chest loops down the humerus.
_SHOULDER = [
    [(12.48,.39,128.38),(11.94,2.96,127.66),(10.44,4.02,124.18),
     (10.05,3.22,120.73),(10.67,.04,119.56),(9.93,-2.87,120.73),
     (10.37,-3.93,124.05),(11.91,-2.50,127.52)],
    [(13.57,.40,127.99),(12.96,2.98,127.23),(11.70,3.91,123.99),
     (10.81,2.90,120.80),(11.11,.20,119.70),(10.78,-2.32,120.66),
     (11.61,-3.32,123.88),(12.92,-2.22,127.15)],
    [(14.63,.41,127.16),(14.01,2.88,126.48),(12.76,3.94,123.40),
     (11.63,2.79,120.44),(11.47,.32,119.48),(11.53,-2.08,120.30),
     (12.69,-3.17,123.32),(13.96,-2.10,126.36)],
    [(15.55,.39,125.68),(14.80,2.83,125.18),(13.50,3.86,122.52),
     (12.14,2.68,119.97),(11.63,.39,119.10),(12.13,-1.92,119.88),
     (13.42,-3.02,122.46),(14.78,-2.03,125.09)],
    [(16.16,.39,123.82),(15.53,2.76,123.28),(14.15,3.73,121.27),
     (12.56,2.59,119.29),(11.79,.43,118.53),(12.51,-1.77,119.16),
     (14.08,-2.85,121.20),(15.52,-1.98,123.23)],
    [(16.75,.40,121.72),(16.10,2.63,121.30),(14.56,3.49,119.93),
     (12.82,2.56,118.49),(11.94,.45,117.99),(12.79,-1.66,118.44),
     (14.55,-2.60,119.88),(16.09,-1.84,121.24)],
    [(17.23,.45,119.62),(16.51,2.50,119.35),(14.83,3.33,118.62),
     (12.96,2.47,117.91),(12.17,.50,117.55),(12.96,-1.53,117.87),
     (14.83,-2.38,118.58),(16.51,-1.57,119.33)]
]


def _torso_point(role,i,z):
    theta = i*tau/80
    # Keep the armhole centred over the ribcage as the anterior profile changes.
    theta += sin(theta)**3*(.129*soft(z,117.1,4.4) - .028*soft(z,126.5,3.))
    front = cos(theta)>0
    side = abs(sin(theta))
    r,a,b = torso_section(role,z)
    u = sin(theta)
    x = u*r
    y = torso(role,x,z,not front)
    # The curled-back facing seats inside the skin. Side darts stay clear of the arm.
    neck = 119.65 if role=='R' else 123.3
    bare_back = 106.35 if role=='R' else 115.53
    shoulder = 115.65 if role=='R' else 126.7
    start = (neck if front else bare_back)
    edge = start+(shoulder-start)*side**2
    offset = .244*blend((edge+.55-z)/1.99)
    offset += .15*blend((z-141.)/2.9)
    x -= u*offset
    y += cos(theta)*offset
    ax = abs(x)
    if front:
        # Clavicles curve across the shoulder, their medial heads below the outer ends.
        notch = soft(x,0,.84)*soft(z,127.84,.72)
        crest = 127.4+1.07*blend(ax/2.6)-.22*soft(ax,5.63,2.)+.33*soft(ax,8.33,1.9)
        curve = (soft(z,crest,.54)-.59*soft(z,crest+.74,.63))
        y += .294*notch-.239*curve*blend(ax/1.78)*blend((10.2-ax)/2.48)
        # Slight sternomastoid pull from the ear to the collar, swept backwards.
        y -= .076*soft(ax,1.08+.132*(z-128.2),.63)*soft(z,133.3,4.5)
    else:
        # One long spinal groove and two restrained scapular planes.
        y -= .261*soft(x,0,1.06)*soft(z,119.9,9.52)
        y += .172*soft(ax,4.41+.085*(z-120),2.05)*soft(z,122.7,4.81)
        y -= .134*soft(ax,3.38-.31*(z-116.),.82)*soft(z,118.1,2.94)
    return x,y,z


def _ease_shoulder(g):
    """Fair the short turn of the acromion without touching the edge of the gown."""
    neighbors = [set() for p in g.v]
    for face in g.f:
        for j,a in enumerate(face):
            b=face[j-1]
            neighbors[a].add(b)
            neighbors[b].add(a)
    influence = {}
    for i,(x,y,z) in enumerate(g.v):
        r = abs(x)
        if 4.1<r and 119.3<z<133.45:
            fall = -.58*soft(r,8.88,2.42)-.248*soft(r,6.50,2.79)+.05*soft(r,12.2,1.26)
            g.v[i] = (x,y,z+fall*soft(y,.3,3.74)*soft(z,129.7,3.62))
            weight = blend((r-6.85)/3.36)*blend((z-119.3)/2.6)*blend((133.45-z)/3.)
            if weight>0:
                influence[i] = .57*weight
    for _ in range(4):
        base = list(g.v)
        for i,w in influence.items():
            ns = neighbors[i]
            g.v[i] = tuple((1-w)*base[i][m]+w*sum(base[j][m] for j in ns)/len(ns)
                           for m in (0,1,2))


def _upper(role):
    g = Cage()
    palette = [skin()]
    if role == 'R':
        palette += [mat('Silk.Glove','#BBC7EF','satin',shadow='#8C99CB'),
                    mat('R.Port.Cuff','#CBD6F7','satin',shadow='#929FD3'),
                    mat('R.Port.Hem','#939FCC','cloth',shadow='#737CA7')]
    zs = [102.,103.5,104.6,105.4,106.15,106.8,107.5,108.45,109.55,110.7,111.8,
          112.9,113.9,114.8,115.6,116.5,117.35,118.2,118.93,
          119.5,120.6,121.8,123.05,124.25,125.55,126.83,127.8,128.65,
          129.1,129.6,130.1,130.62,131.16,131.7,132.3,132.99,133.72,134.55,
          135.5,136.65,137.85,139.1,140.35,141.6,142.8,143.65,144.]
    lo,hi = zs.index(119.5),zs.index(128.65)
    grid = {}
    for j,z in enumerate(zs):
        for i in range(80):
            d = abs(i%40-20)
            if lo < j < hi and d<6:
                continue
            # Round off the underarm's four corners before turning the loops.
            w = soft(d,6,2.4)
            zz = z + w*(1.18*soft(z,119.5,2.44)-1.11*soft(z,128.65,1.98))
            grid[i,j] = g.ring([_torso_point(role,i,zz)])[0]
    for j in range(len(zs)-1):
        for i in range(80):
            k = (i+1)%80
            patch = [(i,j),(k,j),(k,j+1),(i,j+1)]
            if all(p in grid for p in patch):
                g.face([grid[p] for p in patch])
    for j in (0,len(zs)-1):
        g.cap([grid[i,j] for i in range(80)],j>0)
    for side in (1,-1):
        edge = ([(i,hi) for i in range(6)] + [(6,j) for j in range(hi,lo,-1)] +
                [(i,lo) for i in range(6,-6,-1)] + [(-6,j) for j in range(lo,hi)] +
                [(i,hi) for i in range(-6,0)])
        ring = [grid[side*(20+i)%80,j] for i,j in edge]
        for row in _SHOULDER:
            nxt = g.ring([(side*x,y,z) for x,y,z in _arc(row)])
            g.bridge(nxt,ring,reverse=side<0)
            ring = nxt
        cuts = [117.1,116.75,116.60,116.51,116.42,116.27,115.92,115.46,115.25,
                115.13,115.02,114.9,114.55,113.8,112.8,111.75,110.7,109.65,
                108.65,107.65,106.77,106.05,105.55,105.13,104.78,104.44,
                104.11,103.78,103.45,103.10,102.72,102.22,101.58,100.78,
                99.87,98.94,98.,96.84,95.65,94.4,93.2,92.,90.8,89.5,88.5,
                87.5,86.5,85.5,84.9,84.6,84.47,84.30,84.19,83.77,83.38]
        for z in cuts:
            nxt = g.ring(_arm_ring(role,z,side))
            slot = 0
            if role=='R' and z < 116.60:
                slot = 1 if z<115.02 else 3 if z in (116.51,115.02,115.13) else 2
            g.bridge(nxt,ring,slot,side<0)
            ring = nxt
        g.cap(ring,side<0,slot)
    _ease_shoulder(g)
    return g.finish(role+'.Port.Yoke',palette)


# z, patellar axis X, sagittal middle, width, front and rear radii. The gastrocnemius
# runs downwards on the inner side, the shin follows a straighter anterior line.
_LEG = Guide([
    (11.45,4.48,.44,2.19,2.64,3.25),(13.5,4.49,.53,2.15,2.63,3.19),
    (16.2,4.58,.67,2.16,2.66,3.16),(20.,4.71,.84,2.39,2.88,3.29),
    (25.,4.84,1.09,2.99,3.25,3.66),(30.7,4.87,1.29,3.67,3.78,4.16),
    (35.4,4.71,1.29,3.99,4.04,4.47),(38.6,4.56,1.07,3.97,4.12,4.37),
    (41.65,4.51,.75,3.80,4.09,4.19),(44.8,4.53,.23,3.46,4.07,4.04),
    (46.2,4.49,.052,3.46,4.04,4.01),(47.7,4.47,0.,3.55,4.09,4.08),
    (49.95,4.44,-.21,3.62,4.13,4.13),(52.6,4.51,-.38,3.66,4.23,4.26),
    (55.7,4.68,-.55,3.91,4.42,4.52),(59.7,5.01,-.77,4.39,4.82,4.90),
    (63.75,5.49,-.74,4.87,5.36,5.49),(68.,5.97,-.60,5.28,5.94,6.11),
    (73.2,6.31,-.28,5.73,6.57,6.77),(80.,6.73,.39,6.18,7.02,7.44),
    (85.,6.85,1.01,6.44,7.18,7.93),(87.,6.86,1.13,6.41,7.19,8.)
])


def _leg_ring(role,z,side):
    cx,cy,rx,rf,rb = _LEG(z)
    out = []
    for k in range(40):
        a = (k+.5)*tau/40
        u,v = sin(a), -cos(a)
        d = .988 if role=='R' else 1.
        x = cx+rx*d*u
        y = cy+v*(rf if v<0 else rb)*d
        # Offset the two calf heads, the medial one being the lower.
        x += .135*soft(u,1,.33)*soft(z,38.1,4.2)-.13*soft(u,-1,.31)*soft(z,35.6,4.72)
        x -= .16*soft(u,-.89,.37)*soft(z,51.8,1.81)
        x += .17*soft(u,-1,.28)*soft(z,45.74,1.72)
        # A short, soft patella with two small fossae, and a hollow at the back.
        y -= .287*soft(u,-.035,.44)*soft(z,48.5,1.92)*blend(-v)
        y += .159*soft(abs(u),.55,.18)*soft(z,47.4,1.38)*blend(-v)
        y -= .322*soft(z,47.0+.33*u,1.41)*soft(u,0,.54)*blend(v)
        y += .112*soft(z,47.0,2.11)*soft(abs(u),.57,.24)*blend(v)
        y -= .087*soft(u,.12,.25)*soft(z,34.,8.46)*blend(-v)
        y += .125*soft(u,-.03,.27)*soft(z,15.28,5.8)*blend(v)
        y -= .193*soft(abs(u),.58,.24)*soft(z,14.39,6.7)*blend(v)
        out.append((side*x,y,z))
    return out


# Half last from toe to counter. X is the half-width, Y the heelward station.
# Corresponding points on welt and topline control both the vamp's rake and throat depth.
_LAST = {
    'Y': [(0,-13.80,.18),(1.93,-13.58,.09),(3.13,-12.51,.01),(3.48,-10.58,0.),
          (3.36,-8.21,0.),(3.05,-5.37,.12),(2.74,-2.84,2.54),
          (2.55,-.52,3.81),(2.53,2.22,4.36),(1.91,4.32,4.77),(0,4.89,4.98)],
    'R': [(0,-13.32,.14),(1.56,-13.02,.07),(2.82,-11.93,.01),(3.07,-10.36,.0),
          (2.99,-8.27,.0),(2.77,-5.34,.16),(2.48,-2.64,3.27),
          (2.35,-.28,5.08),(2.38,2.05,5.69),(1.83,4.27,6.27),(0,4.80,6.55)]}
_OPENING = {
    'Y': [(0,-9.20,3.36),(1.34,-8.95,3.47),(2.23,-8.02,3.77),
          (2.65,-6.91,3.88),(2.64,-5.00,4.25),(2.51,-3.25,5.55),
          (2.39,-1.40,6.96),(2.42,.65,8.21),(2.32,2.68,9.1),
          (1.57,4.01,9.62),(0,4.37,9.83)],
    'R': [(0,-8.62,3.03),(1.17,-8.36,3.14),(1.99,-7.62,3.39),
          (2.34,-6.57,3.64),(2.34,-4.89,4.29),(2.27,-3.02,6.06),
          (2.20,-1.18,7.91),(2.31,.58,9.46),(2.17,2.16,10.84),
          (1.42,3.6,11.76),(0,3.95,12.05)]}


def _shoe_ring(half):
    # Half-step phase gives the sole a clean rectangular span from toe to heel.
    paths = list(half)+[(-x,y,z) for x,y,z in half[-2:0:-1]]
    return _arc(paths,80)[1::2]


def _foot(role,side,point):
    x,y,z = point
    # Slight toe-out and just perceptibly narrower at the back of the ankle.
    return side*(4.52+x-.024*y), y+.024*x, z


def _leg(role,side):
    g = Cage()
    lip = _shoe_ring(_OPENING[role])
    end = _leg_ring(role,13.5,1)
    skin_colour = mat(role+'.Port.Tights',
                      '#FAEBEA' if role=='Y' else '#F9EBE9','skin',
                      shadow='#DABFC3' if role=='Y' else '#CFB8C1',
                      shine='#FFFAF8',line='#845F64')
    last = None
    for t in (-.10,-.042,0,.048,.101,.17,.25,.33,.41,.49,.57,.65,.73,.81,.90,1.):
        row = []
        for k,(x,y,z) in enumerate(lip):
            u,v = sin((k+.5)*tau/40),-cos((k+.5)*tau/40)
            ox,oy,oz = _foot(role,1,(x,y,z))
            ex,ey,ez = end[k]
            Z = oz+(ez-oz)*t
            # The sloping dorsum turns into the shin. Offset medial/lateral ankle bones.
            p = 1-(1-min(1.,max(0.,t)))**1.70
            q = t if t<0 else p
            X = ox+(ex-ox)*q + u*.026*soft(t,0,.145) - u*.115*blend(-t/.09)
            Y = oy+(ey-oy)*(q if v<.5 else .62*q+.38*t)
            X += u*.306*soft(Z,10.55-.66*u,.99)*soft(v,.08,.37)*blend(t/.25)
            Y += .136*soft(v,1.,.18)*soft(Z,11.20,1.81)*blend(t/.40)
            row.append((side*X,Y,Z))
        ring = g.ring(row)
        if last is None:
            g.cap(ring,side<0)
        else:
            g.bridge(last,ring,reverse=side<0)
        last = ring
    for z in [14.5,15.65,17.,18.5,20.1,21.8,23.5,25.2,26.95,28.7,30.5,32.3,
              34.,35.65,37.1,38.35,39.58,40.8,41.92,42.93,43.85,44.66,45.37,
              46.05,46.74,47.45,48.19,48.97,49.82,50.75,51.74,52.92,54.26,
              55.8,57.4,59.1,60.9,62.8,64.7,66.7,68.8,71.,73.4,76.,78.7,
              81.6,84.45,86.5,87.]:
        ring = g.ring(_leg_ring(role,z,side))
        g.bridge(last,ring,reverse=side<0)
        last = ring
    g.cap(ring,side>0)
    letter = 'L' if side>0 else 'R'
    return g.finish(role+'.Port.Hosiery.'+letter,[skin_colour])


def _shoe_materials(role):
    colors = (['#CD556D','#A44158','#F393A0','#782F47','#6A2F41'] if role=='Y' else
              ['#9CAEE7','#6376B3','#DEE9FD','#5A6291','#42496F'])
    c,s,h,line,outsole = colors
    return [mat(role+'.Port.Pump',c,'shoe',shadow=s,shine=h,line=line),
            mat(role+'.Port.Welt',s,'shoe',shadow=line,line=line),
            mat(role+'.Port.HeelTip',outsole,'shoe',shadow=outsole),
            mat(role+'.Port.Lining',line,'cloth',shadow=outsole)]


def _pump(role,side):
    g = Cage()
    last = _shoe_ring(_LAST[role])
    lip = _shoe_ring(_OPENING[role])
    # radial fraction, lateral puff, vertical fraction, vertical offset, material
    rows = [(0,-.23,0,0,2),(0,-.098,0,.018,2),(0,-.065,0,.085,2),
            (0,-.049,0,.24,1),(0,-.031,0,.31,1),(0,.035,0,.385,1),
            (0,.085,0,.47,1),(0,.072,0,.54,1),
            (.012,.118,.09,.342,0),(.05,.197,.229,.246,0),
            (.145,.229,.414,.16,0),(.32,.187,.642,.075,0),
            (.57,.135,.82,.034,0),(.81,.109,.937,.017,0),
            (.965,.104,.997,.008,0),(1,.070,1.008,.017,0),
            (1,.005,1.002,.012,1),(1,-.068,.99,-.031,3),
            (.96,-.155,.893,-.09,3),(.86,-.239,.69,-.068,3),
            (.65,-.33,.54,-.05,3),(.4,-.38,.35,.026,3),
            (.28,-.45,.22,.26,3)]
    prev = None
    for t,p,zt,dz,slot in rows:
        points = []
        for k,((x,y,z),(a,b,c)) in enumerate(zip(last,lip)):
            u,v = sin((k+.5)*tau/40), -cos((k+.5)*tau/40)
            X = x*(1-t) + a*t + p*u
            Y = y*(1-t) + b*t + p*v
            Z = max(0.,z)+(c-max(0.,z))*zt+dz
            if 0<t<1 and slot==0:
                Z += .195*soft(y,-12.36,2.45)*sin(pi*t)
            points.append(_foot(role,side,(X,Y,Z)))
        ring = g.ring(points)
        if prev is None or (slot==3 and t==.28):
            for i in range(19):
                g.face([ring[i],ring[i+1],ring[-i-2],ring[-i-1]],slot,
                       reverse=(side>0)==(prev is None))
        if prev is not None:
            g.bridge(prev,ring,slot,side<0)
        prev = ring
    letter = 'L' if side>0 else 'R'
    return g.finish(role+'.Port.Pump.'+letter,_shoe_materials(role))


def _heel(role,side):
    g = Cage()
    # Width, depth, seat position and rake are independent of the heel's height.
    sections = ([
        (0,1.14,1.13,2.51),(.044,1.17,1.15,2.51),(.21,1.19,1.16,2.51),
        (.28,1.18,1.155,2.51),(.37,1.2,1.18,2.51),(1.21,1.23,1.25,2.55),
        (2.31,1.38,1.39,2.59),(3.23,1.58,1.66,2.63),(3.91,1.91,1.98,2.61),
        (4.41,2.16,2.27,2.51),(4.92,2.27,2.39,2.47),(5.43,2.11,2.23,2.43)]
      if role=='Y' else [
        (0,.55,.55,2.54),(.037,.59,.59,2.54),(.203,.609,.61,2.54),
        (.28,.606,.61,2.54),(.36,.61,.63,2.54),(1.65,.64,.685,2.61),
        (3.03,.725,.78,2.69),(4.35,.925,1.03,2.80),(5.07,1.32,1.51,2.77),
        (5.65,1.77,2.,2.64),(6.22,2.04,2.24,2.55),(6.97,2.06,2.26,2.47)])
    prev = None
    for z,w,d,y in sections:
        p = .742 if role=='Y' else .86
        ring = []
        for k in range(32):
            u,v = cos(tau*k/32),sin(tau*k/32)
            x = w*copysign(abs(u)**p,u)
            sy = d*copysign(abs(v)**p,v)
            ring.append(_foot(role,side,(x,y+sy,z+.196*sy*blend((z-2.)/2.3))))
        ring = g.ring(ring)
        if prev is None:
            g.cap(ring,side<0,2)
        else:
            g.bridge(prev,ring,2 if z<.33 else 1,side<0)
        prev = ring
    g.cap(ring,side>0,1)
    letter = 'L' if side>0 else 'R'
    return g.finish(role+'.Port.Heel.'+letter,_shoe_materials(role))


def _accents(role,yoke):
    """Short tapered clavicle and scapula accents, conforming to the finished skin."""
    import bpy
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    evaluated = yoke.evaluated_get(bpy.context.evaluated_depsgraph_get())
    skin_mesh = evaluated.data
    tree = BVHTree.FromPolygons([v.co.copy() for v in skin_mesh.vertices],
                                [tuple(f.vertices) for f in skin_mesh.polygons])
    tones = [mat(role+'.Port.PearlGrey','#C99D95' if role=='R' else '#CEADA5','ink'),
             mat(role+'.Port.Scaps','#DAB5A9','ink')]
    crest = Guide([(.87,127.31,.009),(1.42,127.78,.074),(2.10,128.07,.085),
                   (2.83,128.11,.069),(4.36,128.056,.056),(5.79,128.08,.049),
                   (6.84,128.18,.035),(7.94,128.34,.008)])
    scapula = Guide([(116.83,4.97,.009),(117.25,4.55,.071),(118.11,4.03,.095),
                     (119.58,3.61,.065),(121.54,3.31,.008)])
    parts=[]
    for side in (1,-1):
        for rear in ([False,True] if role=='R' else [False]):
            g = Cage()
            line = scapula if rear else crest
            count = 35 if rear else 49
            start,stop = line.z[0],line.z[-1]
            # Project both edges independently. The hidden return sinks into the body.
            def project(x,z,depth):
                dy = -1 if rear else 1
                hit = tree.ray_cast((side*x,-24*dy,z),(0,dy,0),49)[0]
                if hit is None:
                    raise RuntimeError('Missing shoulder contact')
                return side*x, hit.y-depth*dy, z
            prev = None
            for i in range(count):
                u = start+(stop-start)*i/(count-1)
                v,w = line(u)
                if role=='Y':
                    w*=.84
                path = [(v+w,.021),(v+w,-.045),(v-w,-.045),(v-w,.021)]
                ring = g.ring([project(a,u,b) if rear else project(u,a,b) for a,b in path])
                if prev:
                    g.bridge(prev,ring,int(rear),reverse=side>0)
                else:
                    g.face(ring,int(rear),reverse=side<0)
                prev = ring
            g.face(ring,int(rear),reverse=side>0)
            n = 'Blade' if rear else 'Clavicle'
            ob = g.finish(role+'.Port.'+n+('.L' if side>0 else '.R'),tones,sub=0)
            ob['noInk'] = True
            parts.append(ob)
    return parts


# Editorial standing pose. The original skeleton and the A-pose Basis remain unaltered.
_STANCE = {
    'Y': Guide([(0.,1.32),(12.6,1.32),(16.2,1.39),(20.,1.29),
                (24.,1.02),(28.,.70),(32.,.378),(36.,.103),(38.8,0.),(48.,0.)]),
    'R': Guide([(0.,1.53),(12.6,1.53),(16.2,1.49),(20.,1.27),
                (24.,1.04),(28.,.73),(32.,.414),(36.,.146),(40.2,0.),(48.,0.)])
}


def _stance(role,side,obj):
    """Light toe-out; the pump, heel and tights follow the very same ankle map."""
    obj.shape_key_add(name='Basis',from_mix=False)
    k = obj.shape_key_add(name='Stage.Stance',from_mix=False)
    for pt in k.data:
        x,y,z = pt.co
        x *= side
        if z>47.:
            continue
        t = blend((19.-z)/6.)*(.035 if role=='Y' else .029)
        sx = x-_STANCE[role](z)[0]-t*y
        sy = y+t*(x-4.52)
        # The leg narrows before swelling out at the high calf in both turnarounds.
        if z>13.5:
            cx,cy,rx,rf,rb = _LEG(z)
            high = soft(z,42.3,2.95)*blend((47.-z)/2.8)
            calf = soft(z,28.45,8.27)*blend((z-13.5)/5.8)
            width = ((.214 if role=='Y' else .109)*high
                     -(.547 if role=='Y' else .614)*calf)
            sx += width*(x-cx)/rx
            sy += ((.052 if role=='Y' else .018)*high
                   -(.037 if role=='Y' else .081)*calf)*(y-cy)
        # Preserve the heel seat and share the fit along the curved throat line.
        sy += .21*soft(z,8.95,2.96)*(soft(y,3.6,1.7)-soft(y,-4.,2.6))
        pt.co = side*sx,sy,z
    k.value = 1.
    return obj


def build(role):
    """Create one clothed actor's continuous upper mesh, two hosiery legs and pumps."""
    assert role in ('Y','R')
    yoke = _upper(role)
    legs = [_stance(role,side,fn(role,side)) for side in (1,-1)
            for fn in (_leg,_pump,_heel)]
    return [yoke]+legs+_accents(role,yoke)
