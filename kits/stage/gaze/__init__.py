"""Gaze study. Centimetres, +Z up, camera on -Y. No external assets."""
from math import hypot, sin, cos, pi, tau, exp, sqrt
from atlas import front, Guide, blend

_ORBIT = {'Y': (3.74,148.47,1.89), 'R': (3.72,148.39,1.95)}


def recess(role, x, z):
    """Offset added to the anterior head only. Smooth boundary at the cheek."""
    cx, cz, _ = _ORBIT[role]
    r = hypot((abs(x)-cx)/2.82, (z-cz)/2.21)
    return 1.27 * blend((.933-r)/.279)


def _mix(a,b,t):
    return a + (b-a)*t


def _fade(a,b,t):
    return tuple(_mix(i,j,t) for i,j in zip(a,b))


def _driver(key, ctrl, prop, formula):
    driver = key.driver_add("value").driver
    driver.type = 'SCRIPTED'
    v = driver.variables.new()
    v.name = 'u'
    v.type = 'SINGLE_PROP'
    v.targets[0].id = ctrl
    v.targets[0].data_path = '["' + prop + '"]'
    driver.expression = formula


def _shape(obj, ctrl, name, coords, prop, expr, signed=False):
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis', from_mix=False)
    block = obj.shape_key_add(name=name, from_mix=False)
    if signed:
        block.slider_min = -1.
    block.data.foreach_set('co',[c for v in coords for c in v])
    _driver(block, ctrl, prop, expr)


class Clay:
    """Simple loft meshes. All pieces are closed, including the backs of linework."""
    def __init__(self, eye):
        self.eye = eye
        self.verts = []
        self.faces = []
        self.colors = []

    def point(self,x,y,z,color=None):
        index = len(self.verts)
        self.verts.append((x*self.eye.side,y,z))
        if color is not None:
            self.colors.extend(color)
        return index

    def bridge(self,a,b):
        assert len(a)==len(b)
        self.faces.extend((a[i-1],a[i],b[i],b[i-1]) for i in range(len(a)))

    def connect(self,loops,cycle=False):
        for a,b in zip(loops,loops[1:]):
            self.bridge(a,b)
        if cycle:
            self.bridge(loops[-1],loops[0])
        else:
            self.faces.extend([tuple(reversed(loops[0])),tuple(loops[-1])])

    def obj(self,suffix,material):
        import bmesh
        from atelierkit import mesh
        ob = mesh(self.eye.prefix + suffix,self.verts,self.faces,material)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        if self.colors:
            assert len(self.colors)==4*len(self.verts)
            wash = ob.data.color_attributes.new('Wash','FLOAT_COLOR','POINT')
            wash.data.foreach_set('color',self.colors)
            ob.data.color_attributes.active_color=wash
        ob.data.update()
        return ob


class Eye:
    def __init__(self,role,side,ctrl):
        from atelierkit import mat, skin
        self.role, self.side, self.ctrl = role,side,ctrl
        self.r = role=='R'
        self.prefix = role+'.Gaze.'+('L.' if side==1 else 'R.')
        self.cx,self.cz,self.h = _ORBIT[role]
        self.ix = (3.60 if self.r else 3.66) - .027*side
        self.iz = self.cz+.062
        self.rx,self.rz = (1.11,1.47) if self.r else (1.214,1.54)
        self.base = -7.662 if self.r else -7.63
        self.tint = mat(role+'.Gaze.Pigment','FFFFFF','ink')
        # Standalone material-preview support as well as the atelier renderer.
        nodes=self.tint.node_tree.nodes
        shader=nodes.get('Principled BSDF')
        if shader and 'Iris Wash' not in nodes:
            attr=nodes.new('ShaderNodeVertexColor')
            attr.name='Iris Wash'
            attr.layer_name='Wash'
            attr.location=(-470.,310.)
            self.tint.node_tree.links.new(attr.outputs['Color'],shader.inputs['Base Color'])
        self.cream = skin()
        self.lash = mat(role+'.Gaze.Sable', '282130' if self.r else '312433','ink')
        self.fold = mat(role+'.Gaze.Crease','A8726E' if self.r else '9E6C70','ink')
        self.brow = mat(role+'.Gaze.Brow','7E5347' if self.r else '584050','ink')
        self.lower = mat(role+'.Gaze.Root','705057' if self.r else '785457','ink')
        # t, upper rim, lower rim, upper stroke width. Inner corner to temple.
        self.cut = Guide([
          (-1,.024,.024,.023),(-.91,.341,-.235,.161),(-.74,.621,-.744,.232),
          (-.41,.831,-1.089,.258),(-.08,.892,-1.119,.288),
          (.29,.955,-1.094,.34),(.57,.943,-.84,.416),
          (.83,.694,-.232,.506),(1,.347,.347,.321)
        ] if self.r else [
          (-1,.29,.29,.025),(-.92,.704,-.058,.16),(-.71,.99,-.785,.264),
          (-.36,1.104,-1.216,.294),(-.03,1.102,-1.233,.282),
          (.32,.977,-1.203,.342),(.64,.692,-1.026,.411),
          (.84,.317,-.707,.513),(1,-.449,-.449,.257)
        ])

    def pole(self,x,z):
        # Shallow corneal vault turning away towards the temple.
        u,v=x-self.cx,z-self.cz
        return self.base+.355*u+.218*u*u+.047*v*v+.203*max(u-.89,0.)**2-.015*max(-u-.764,0.)**2

    @staticmethod
    def blink(t,b):
        # Corners meet before the middle. Use the identical easing on the
        # skin and ink, including the short, widely spaced lower strokes.
        press=.67*blend((abs(t)-.16)/.80)+.36*blend((abs(t)-.762)/.238)
        press+=.466*blend((t-.577)/.285)
        return b+b*(1.-b)*press

    def rim(self,t,upper,b):
        hi,lo,_ = self.cut(t)
        chord = (.024+.323*(.5*t+.5)) if self.r else (.29-.739*(.5*t+.5))
        close = chord-(.743 if self.r else .592)*(1.-t*t)
        gap = .029*sqrt(max(0.,1.-t*t))
        return self.cz+_mix(hi if upper else lo,close+(gap if upper else -gap),self.blink(t,b))

    def mantle(self,x,z):
        r=hypot((x-self.cx)/2.82,(z-self.cz)/2.21)
        w=blend((r-.569)/.374)
        p=self.pole(x,z)
        skin=_mix(p-.147,front(self.role,x,z)-.013,w)
        return min(skin,p-.141+.85*blend((r-.686)/.164))+.041*blend((r-.93)/.094)


    def sclera(self):
        from atelierkit import linear
        model=Clay(self)
        white,blue,lid = map(linear,('FFFDFB','EAF0FF','B2AFC3' if self.r else 'C1B5C5'))
        loops=[]
        # Broad anterior face, rolled limbus and deep posterior chamber.
        for r,depth in ([(i/28,0.) for i in range(1,27)] +
                   [(.957,.04),(.988,.147),(1.,.337),(.992,.58),(.942,.912),
                    (.82,1.4),(.62,1.95),(.41,2.35),(.2,2.64),(.05,2.75)]):
            ring=[]
            for i in range(80):
                a=tau*i/80
                x,z=self.cx+2.314*r*cos(a),self.cz+1.89*r*sin(a)
                t=(x-self.cx)/self.h
                depth_to_lid=self.rim(t,True,0)-z
                cool=_fade(white,blue,blend((z-self.cz+1.03)/1.82))
                c=_fade(cool,lid,.97*blend((.537-depth_to_lid)/.115))
                tuck=.71*blend((hypot((x-self.cx)/2.82,(z-self.cz)/2.21)-.675)/.154)
                ring.append(model.point(x,self.pole(x,z)+depth+tuck,z,c))
            loops.append(ring)
        model.connect(loops)
        return model.obj('Sclera',self.tint)

    def follow(self, ob):
        # Symmetric first/second differences capture translations on the
        # curved orbital surface. Additive X and Z responses remain independent.
        vs=[tuple(v.co) for v in ob.data.vertices]
        for prop,dx,dz in [('AimX',.408,0.),('AimZ',0.,.226)]:
            tilt,roll=[],[]
            for x,y,z in vs:
                cx=self.side*x
                y0=self.pole(cx,z)
                yp=self.pole(cx+self.side*dx,z+dz)
                yn=self.pole(cx-self.side*dx,z-dz)
                tilt.append((x+dx,y+.5*(yp-yn),z+dz))
                roll.append((x,y+.5*(yp+yn)-y0,z))
            _shape(ob,self.ctrl,prop,tilt,prop,'u',True)
            _shape(ob,self.ctrl,prop+'.Curve',roll,prop,'u*u')

    def iris(self):
        from atelierkit import linear, mat
        model=Clay(self)
        black,top,shade,mid,low,light,edge = map(linear,
          ('21233D','252640','383D65','454682','7374BD','A0A4EA','2F3154') if self.r else
          ('2A2230','2E2633','483541','684D47','A07655','F4CC89','402F38'))
        loops=[]
        # Radial rings at the pupil, chromatic rim and lower refracted arc.
        for r,extra in ([(i,0.) for i in (.042,.113,.26,.315,.354,.399,.434,.456,
            .472,.486,.504,.529,.562,.596,.616,.63,.655,.683,.715,.734,.749,.788,
            .823,.86,.882,.891,.909,.937,.97,.992)] +
            [(1.,.014),(.999,.043),(.982,.073),(.91,.141),(.69,.211),(.34,.271),(.05,.291)]):
            row=[]
            for i in range(104):
                a=tau*i/104
                u,v=r*cos(a),r*sin(a)
                x=self.ix+self.rx*u
                z=self.iz+self.rz*v+.211*(1.-r*r)
                y=self.pole(x,z)-.033-.04*(1.-r*r)+extra
                # A long, tapered pool on screen left, interrupted at the base by
                # an upright dark stroke. A shorter return stroke faces the rim.
                p=self.side*cos(a)
                arc=blend((-sin(a)-.276)/.402)
                left=blend((p+.837)/.122)*blend((.185-p)/.307)
                right=blend((p-.034)/.294)*blend((.825-p)/.192)
                track=.671+.029*p+.048*right-.018*left+.006*sin(6*a)
                broad=blend((r-track+.084)/.044)*blend((track+.146-r)/.067)
                stroke=blend((r-track+.026)/.014)*blend((track+.044-r)/.021)
                c=_fade(top,shade,blend((.266-v)/.683))
                c=_fade(c,mid,blend((-.17-v)/.47))
                c=_fade(c,low,broad*arc*(.22+.687*left+.35*right))
                c=_fade(c,light,stroke*arc*(.82*left+.06*right))
                c=_fade(c,edge,.653*blend((r-.56)/.031)*blend((.62-r)/.025)*arc)
                c=_fade(c,shade,.54*blend((r-.474)/.022)*blend((.552-r)/.056))
                # Keep a dark bridge from the pupil to the shade cast by the lid.
                c=_fade(c,black,blend((.525-r+.028*v)/.026))
                c=_fade(c,top,.43*blend((v+.021)/.276))
                c=_fade(c,edge,blend((r-.856)/.06))
                c=_fade(c,black,.436*blend((r-.938)/.026))
                row.append(model.point(x,y,z,c))
            loops.append(row)
        model.connect(loops)
        ob=model.obj('Iris',self.tint)
        self.follow(ob)
        # Independent low domes catch the same screen-left light in either eye.
        for key,dx,dz,rx,rz,col,ang in [
            ('Key',-.389,.449 if self.r else .488,.121 if self.r else .187,
                .148 if self.r else .221,'F0F9FF',-.174),
            ('Glint',-.548,-.621,.036,.053,'C7D5FF' if self.r else 'FBE4AF',-.57),
            ('Bounce',self.rx*.847,-.434,.25,.143,'E9F1FF' if self.r else 'FAF8F1',-.256)]:
            model=Clay(self)
            loops=[]
            for r,d in ((.09,.108),(.51,.102),(.86,.094),(1.,.087),(.999,.072),(.84,.028),(.23,.013)):
                row=[]
                for i in range(26):
                    a=tau*i/26
                    u,v=r*rx*cos(a),r*rz*sin(a)
                    if key=='Bounce':
                        v*=1.+.308*u/rx
                    x=self.ix+self.side*(dx+cos(ang)*u-sin(ang)*v)
                    z=self.iz+dz+sin(ang)*u+cos(ang)*v
                    row.append(model.point(x,self.pole(x,z)-d,z))
                loops.append(row)
            model.connect(loops)
            ob=model.obj(key,mat(self.role+'.Gaze.'+key,col,'ink'))
            self.follow(ob)

    def keyed(self,name,material,fabricate):
        obj=fabricate(0.).obj(name,material)
        for part in (1,2,3):
            fade='max(0.0,1.0-abs(3*u-%d))'%part
            _shape(obj,self.ctrl,'Blink' if part==3 else 'Blink.%d'%part,
                   fabricate(part/3).verts,'Blink',fade)
        return obj


    def skin_loft(self,b):
        model=Clay(self)
        rings=[]
        inner=[]
        for i in range(96):
            a=tau*i/96
            t=cos(a)
            z=self.rim(t,i<=48,0.)
            inner.append((self.cx+self.h*t,z,self.cx+2.898*t,self.cz+2.29*sin(a)))
        layers=[(v,0.) for v in (0.,.021,.055,.106,.174,.257,.352,.451,.55,.65,.748,.84,.92,1.)]
        layers += [(v,.242) for v in (1.,.92,.8,.65,.5,.34,.21,.1,0.)]
        for f,d in layers:
            row=[]
            for i,(x,z,X,Z) in enumerate(inner):
                x=_mix(x,X,_mix(f,f**1.823,b))
                u0=(x-self.cx)/self.h
                u=max(-1.,min(1.,u0))
                # In a blink the medial curve is a function of actual X.
                # Carrying it out radially instead folds over at the corners.
                seam=.5*(self.rim(u,True,1.)+self.rim(u,False,1.))-self.cz
                closed=self.cz+seam*(1.-f*f)+_mix(.029,2.29,f)*sin(tau*i/96)
                z=_mix(_mix(z,Z,f),closed,self.blink(cos(tau*i/96),b))
                # A soft roll at the margin with a small pretarsal fold.
                roll=.007*cos(pi*f*7)*exp(-(f/.118)**2)
                row.append(model.point(x,self.mantle(x,z)-roll+d,z))
            rings.append(row)
        model.connect(rings,True)
        return model

    def brush(self,path,n=48):
        # Each stroke has its own width, forward rake, tip and buried back.
        model=Clay(self)
        rows=[]
        for i in range(n+1):
            x,y,z,w,depth=path(i/n)
            loop=[]
            for h,d in ((-.5,.17),(-.397,.04),(-.135,0),(.395,.035),(.5,.194),
                        (.42,.694),(.24,1.),(-.303,1.),(-.467,.68)):
                loop.append(model.point(x,y+d*depth,z+w*h))
            rows.append(loop)
        model.connect(rows)
        return model

    def lashes(self):
        def upper(b):
            def path(q):
                t=-1.+2.*q+.134*(1.-q)*max(0.,1.-1.918*b)**2
                x=self.cx+t*self.h
                w=_mix(self.cut(t)[2],.198+.062*q,b)
                w*=.471+.529*blend(q/.084)
                w*=(1.-.738*b*blend((q-.923)/.077))
                w+=.057*b*blend((t-.28)/.36)*blend((1.-t)/.176)
                crest=self.rim(t,True,b)
                w*=1.-.81*(1.-b)*blend((.079-q)/.079)
                w*=1.+.115*blend((-t-.70)/.3)*(1.-b)
                y=self.mantle(x,crest)-.039-.085*blend(q/.14)-.068*blend((q-.44)/.47)
                z=crest+w*(.297-.362*b)-.029*b*blend((t-.28)/.37)*blend((1.-t)/.125)
                # Maintain a firm brush weight as the outer canthus rolls shut.
                extra=4.*b*(1.-b)*blend((t-.633)/.217)
                w+=.09*extra
                if self.r:
                    w+=.053*b*blend((t-.317)/.192)*blend((.89-t)/.214)
                z-=.041*extra
                return x,y,z,w,.25+.15*blend(q/.164)
            return self.brush(path,68)
        self.keyed('Kohl',self.lash,upper)
        # Fanned tips grow sideways out of the outer third of the eyelash.
        def wing(b,j):
            if self.r:
                start,dx,dz,w=[(.795,.899,.059,.499),(.71,.78,.252,.176),
                               (.562,.616,.311,.115)][j]
            else:
                start,dx,dz,w=[(.777,.625,-.819,.533),(.69,.706,-.184,.184),
                               (.542,.596,.14,.127)][j]
            def path(k):
                x0=self.cx+self.h*start
                z0=self.rim(start,True,b)
                y0=self.mantle(x0,z0)
                x=x0+.009+_mix(dx,(.628,.375,.266)[j],b)*k
                root=_mix(self.cut(start)[2],.26,b)
                z=z0+root*(.251-.333*b)+_mix(dz,(-.235,-.249,-.182)[j],b)*k
                z-=_mix(.068+.012*j,.062,b)*sin(k*pi)
                y=y0-.168+.435*k+.231*j*k-.115*sin(k*pi)
                if not self.r and j==0:
                    y+=.176*k*(1.-b)
                tip=_mix(w,(.217,.129,.094)[j],b)
                width=tip*(1.-k)**(.84+.143*j)*(.814+.303*sin(1.33*pi*k))
                return x,y,z,width+.006,.214*(1.-k)+.015
            return self.brush(path,17)
        for j in range(3):
            self.keyed('Quill%d'%j,self.lash,lambda b:wing(b,j))

        def lower(b):
            def path(k):
                t=(-.324+1.015*k) if self.r else (-.391+.992*k)
                x=self.cx+t*self.h
                z=self.rim(t,False,b)-.011
                amp=(.083 if self.r else .067)*(.104+.896*sin(pi*k)**.664)
                return x,self.mantle(x,z)-.042,z,amp,.104
            return self.brush(path,40)
        self.keyed('Tear',self.lower,lower)
        if self.r:
            # Two fine lower points at the iris and a pair at the outer corner.
            # As the aperture shuts they slide beneath the upper line.
            def stray(b,j):
                t,reach,dip,width=[(.426,.116,-.169,.067),(.548,.154,-.111,.068),
                                  (.795,.198,-.043,.083),(.896,.214,.036,.086)][j]
                def path(k):
                    x=self.cx+self.h*t+reach*k*(1.-.51*b)
                    z=self.rim(t,False,b)-.012+dip*k*(1.-b)+.031*sin(pi*k)
                    y=self.mantle(x,z)-.071-.038*sin(pi*k)+.13*b
                    return x,y,z,.008+width*(1.-k)*(.302+.949*blend(k/.31)),.066-.052*k
                return self.brush(path,12)
            for j in range(4):
                self.keyed('Flick%d'%j,self.lower,lambda b:stray(b,j))
        def crease(b):
            def path(k):
                t=-.832+1.444*k
                x=self.cx+t*self.h
                z=self.rim(t,True,b*.46)+.327+.119*sin(pi*k)
                return x,self.mantle(x,z)-.052,z,.006+.049*sin(k*pi)**.827,.117
            return self.brush(path,48)
        self.keyed('Fold',self.fold,crease)

    def eyebrow(self):
        trajectory=Guide([
            (0.,1.53,150.961,.009),(.14,2.13,151.091,.152),
            (.35,2.97,151.202,.137),(.65,4.22,151.29,.107),
            (.84,5.022,151.25,.079),(1.,5.903,151.005,.006)] if self.r else [
            (0.,1.474,150.836,.031),(.083,1.828,151.007,.211),
            (.287,2.716,151.2,.147),(.48,3.478,151.261,.115),
            (.812,4.951,151.051,.103),(1.,5.862,150.714,.006)])
        def path(k):
            x,z,w=trajectory(k)
            z+=self.side*.039*sin(pi*k)
            return x,front(self.role,x,z)-.051,z,w,.106
        self.brush(path,46).obj('Brow',self.brow)

    def build(self):
        self.sclera()
        self.iris()
        # Match the head's cheek wash in rest space, including its feathered edge.
        import numpy as np
        from portrait import cheeks, paint
        lid=self.keyed('Rim',self.cream,self.skin_loft)
        xyz=np.asarray([v.co[:] for v in lid.data.vertices],dtype='f4')
        paint(lid,cheeks(*xyz.T))
        self.lashes()
        self.eyebrow()


def build(role):
    """Create both eyes at rest. Animate the three custom properties on the Empty."""
    import bpy
    if role not in _ORBIT:
        raise ValueError('expected Y or R')
    ctrl=bpy.data.objects.new(role+'.Gaze',None)
    ctrl.empty_display_type='PLAIN_AXES'
    ctrl.empty_display_size=.245
    ctrl.location=(0.,-9.1,148.47 if role=='Y' else 148.39)
    bpy.context.collection.objects.link(ctrl)
    for key,minimum,desc in (('Blink',0.,'Both lids: 0 open, 1 closed'),
                             ('AimX',-1.,'Screen right (+) / left (-)'),
                             ('AimZ',-1.,'Look up (+) / down (-)')):
        ctrl[key]=0.
        ctrl.id_properties_ui(key).update(min=minimum,max=1.,default=0.,description=desc)
    for side in (-1,1):
        Eye(role,side,ctrl).build()
    return ctrl
