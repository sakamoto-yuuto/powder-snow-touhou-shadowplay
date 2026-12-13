"""Relaxed open hands. Distances in cm, depth runs from wrist toward fingertips."""
from math import cos, sin, pi, copysign
import bpy
import bmesh
from kit import mat, mesh

TAU = 2*pi

def power(v,p):
    return copysign(abs(v)**p, v)


def point(side, d, across, back, turn=None):
    a = min(.575, max(0, (d-.7)*.089)) if turn is None else turn
    x = 31.9 + .352*d - .065*max(0,d-9)
    y = -2.2 - .157*d + .13*max(0,d-7)
    return (side*(x + cos(a)*back + sin(a)*across), y + cos(a)*across - sin(a)*back, 77.3-d)


class Loft:
    def __init__(self, side):
        self.v, self.f, self.side = [], [], side

    def add(self, rows, closed=False):
        # Each row starts at dorsal pole, progressing from thumb to little finger.
        n = len(rows[0])
        k = len(self.v)
        for row in rows:
            self.v.extend(row)
        for j in range(len(rows) if closed else len(rows)-1):
            a, b = k+j*n, k+((j+1)%len(rows))*n
            for i in range(n):
                u = (i+1)%n
                self.f.append((a+i,b+i,b+u,a+u))
        if not closed:
            self.f.extend([tuple(range(k,k+n)),tuple(range(len(self.v)-1,len(self.v)-n-1,-1))])

    def finish(self, prefix, material, sub=0, reverse=False):
        if (self.side == -1) != reverse:
            self.f = [f[::-1] for f in self.f]
        return mesh(prefix,self.v,self.f,material,sub=sub)


def palm(solid, glove):
    # d, half span, half thickness, dorsal shift, span shift, rounding
    sections = [
        (-2.2,2.43,1.91,0,0,1),(-1.3,2.59,2.04,0,0,1),
        (-.1,2.65,2.05,0,0,1),(.6,2.65,2.03,0,0,1),
        (1.5,2.72,1.98,0,0,1),(2.8,2.98,1.83,.02,-.08,.92),
        (4.3,3.30,1.63,.10,-.11,.83),(5.65,3.45,1.45,.16,-.06,.75),
        (7,3.48,1.26,.17,0,.69),(7.95,3.47,1.11,.16,.02,.64),
        (8.48,3.30,.94,.13,0,.73),(8.91,2.97,.65,.08,-.05,.77),
        (9.16,2.4,.42,.06,-.17,.88),(9.26,1.83,.22,.04,-.38,1)]
    rows = []
    for d,w,r,b,u,p in sections:
        row = []
        for i in range(48):
            a = TAU*i/48
            y = power(sin(a),p)
            arch = min(1,max(0,(d-2)/5))
            depth = d-arch*(.58*y*y + .27*y)
            relief = -.32*arch*y*y
            if glove and .3 < d < 2.9:
                relief += .073*sin(3*a+d*4)
            row.append(point(solid.side,depth,u+w*y,b+r*power(cos(a),p)+relief))
        rows.append(row)
    solid.add(rows)


def thenar(solid):
    rows = []
    # The thumb pad slopes from the wrist and makes the thumb-index saddle.
    for d,u,b,wide,deep in [
        (1.45,-.52,-.54,.71,.56),(2.55,-1.00,-.72,1.03,.96),
        (3.75,-1.64,-.91,1.41,1.12),(5.14,-2.02,-1.01,1.53,1.05),
        (6.52,-2.54,-.96,1.28,.86),(7.25,-2.86,-.93,.86,.62),
        (7.65,-3.08,-.91,.37,.32)]:
        rows.append([point(solid.side,d,u+wide*sin(TAU*i/32),b+deep*cos(TAU*i/32)) for i in range(32)])
    solid.add(rows)


def digit(solid, prefix, nail, specs, thumb=False):
    name,base,length,width,u,spread,b,curl = specs
    # Knuckles, intermediate and distal joints and the softly tapered pad.
    sections = [
        (0,.77),(.085,1.08),(.19,1.00),(.29,.931),(.382,.878),
        (.438,.904),(.471,.901),(.526,.829),(.648,.761),
        (.705,.781),(.736,.765),(.809,.728),(.848,.713),(.872,.689),
        (.906,.647),(.946,.535),(.972,.406),(.993,.24),(1,.078)]
    def frame(t):
        if thumb:
            u1 = u + spread*(1-(1-t)**2) + .19*max(0,(t-.79)/.21)
            b1 = b - curl*(1-(1-t)**1.4) + .12*max(0,(t-.66)/.34)
        else:
            u1 = u + spread*t - .06*t*t
            b1 = b + .21*sin(pi*t) - curl*(.27*t + 1.32*max(0,t-.42) + .53*max(0,t-.73))
        return base+length*t, u1, b1

    def sample(t,r,phi,inset=0):
        d,u1,b1 = frame(t)
        rot = -1.08 if thumb else u*.036
        return point(solid.side,d,u1+(r*width+inset)*sin(phi+rot),
                     b1+((1.1-.10*t)*r*width+inset)*cos(phi+rot))
    solid.add([[sample(t,r,TAU*i/24) for i in range(24)] for t,r in sections])
    if nail:
        # The nail is a curved shell seated in the pad, not a flat decal.
        shell = Loft(solid.side)
        rows = []
        for (t,r),angle in zip(sections[-7:], [.115,.68,.85,.87,.79,.50,.08]):
            row = []
            for i in range(16):
                a = TAU*i/16
                row.append(sample(t,r,angle*power(sin(a),.84),-.061+.108*power(cos(a),.63)))
            rows.append(row)
        shell.add(rows)
        shell.finish(prefix+'.Nail.'+name,nail,1)


def fuse(obj):
    """Unite the five digits with the heel and arches, retaining a smooth web."""
    layer = bpy.context.view_layer
    active = layer.objects.active
    try:
        layer.objects.active = obj
        obj.data.remesh_voxel_size = .098
        obj.data.remesh_voxel_adaptivity = 0
        with bpy.context.temp_override(object=obj,active_object=obj,selected_objects=[obj],selected_editable_objects=[obj]):
            bpy.ops.object.voxel_remesh()
    finally:
        layer.objects.active = active
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    verts = bm.verts[:]
    for _ in range(11):
        bmesh.ops.smooth_vert(bm,verts=verts,factor=.62,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.polygons.foreach_set('use_smooth',[True]*len(obj.data.polygons))
    obj.data.update()


def cuff(side, prefix):
    rose = mat('Y.Wrist.Rose','#EE94AC',.43)
    white = mat('Y.Wrist.Lace','#FFF6F5')
    for name, material, profile in [
        ('Satin',rose,[(-5.36,.13),(-5.36,.30),(-5.26,.37),(-5.13,.36),
                       (-4.94,.32),(-2.62,.27),(-.22,.32),(-.13,.34),
                       (-.035,.31),(0,.15),(-.08,.055),(-5.28,.05)]),
        ('Frill',white,[(-6.47,.21),(-6.42,.37),(-6.28,.37),
                        (-5.6,.25),(-5.1,.19),(-5.1,.06),(-5.65,.12),(-6.34,.19)]),
        ('Lower lace',white,[(-.25,.13),(-.23,.26),(.24,.32),(.77,.40),(.87,.35),
                             (.89,.21),(.76,.17),(.12,.13)])]:
        solid = Loft(side)
        rows = []
        for d,extra in profile:
            row = []
            for i in range(96):
                a = TAU*i/96
                f = max(0,-d-5.26) if name=='Frill' else max(0,d) if name=='Lower lace' else 0
                z = d-.94*cos(a)-.16*sin(a) + .122*f*cos(10*a+.3)
                off = extra + f*(.105+.115*cos(10*a)+.036*cos(20*a))
                row.append(point(side,z,(2.68-.066*d+off)*sin(a),(2.075-.071*d+off)*cos(a),0))
            rows.append(row)
        solid.add(rows,closed=True)
        solid.finish(prefix+'.Cuff.'+name,material,1)


def build(role):
    glove = role=='R'
    surface = mat('IrisGlove','#BAC9F3') if glove else mat('Skin','#FFE2D6')
    nail = None if glove else mat('Y.Nail.Petal','#F8CEC7',.29)
    for side in (-1,1):
        prefix = role+'.Hand.'+('L' if side>0 else 'R')
        solid = Loft(side)
        palm(solid,glove)
        thenar(solid)
        # Staggered MCP line and graduated curl toward the little finger.
        for name,d,l,w,u,du,b,c in [
            ('Index',7.46,8.07,.852,-2.47,-.67,.06,1.06),
            ('Middle',7.60,8.80,.876,-.77,-.095,.26,1.51),
            ('Ring',7.40,8.25,.812,.94,.18,.21,1.80),
            ('Little',6.93,6.70,.707,2.45,.71,-.07,1.78)]:
            digit(solid,prefix,nail,(name,d,l,w+.028*glove,u,du,b,c*(1+.07*side-.08*glove)))
        digit(solid,prefix,nail,('Thumb',1.50,10.21,.995,-.91,-3.64,-.36,1.78),True)
        fuse(solid.finish(prefix+'.Glove' if glove else prefix+'.Skin',surface))
        if not glove:
            cuff(side,prefix)
