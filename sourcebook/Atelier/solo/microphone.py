"""A hand-held stage microphone. +Z runs from the grip centre to the basket."""
from math import sin,cos,pi,tau
import bpy,bmesh
from mathutils import Vector,Matrix
from atelierkit import mat
from fingers.pattern import frame

class Part:
    def __init__(self):
        self.v=[];self.f=[]
    def row(self,points):
        ix=len(self.v)
        self.v.extend(points)
        return list(range(ix,len(self.v)))
    def strip(self,a,b):
        for i,j in zip(range(-1,len(a)-1),range(len(a))):
            self.f.append((a[i],a[j],b[j],b[i]))
    def ends(self,a,b):
        for row,inv in [(a,True),(b,False)]:
            center=sum((self.v[i] for i in row),Vector())/len(row)
            n=self.row([center])[0]
            for i,j in zip(row,row[1:]+row[:1]):
                self.f.append((n,j,i) if inv else (n,i,j))
    def revolve(self,pairs,count=80):
        loops=[]
        for z,r in pairs:
            row=self.row([Vector((r*cos(tau*j/count),r*sin(tau*j/count),z)) for j in range(count)])
            if loops:self.strip(loops[-1],row)
            loops.append(row)
        self.ends(loops[0],loops[-1])
        return self
    def finish(self,root,suffix,m,ink=True):
        name=root.name.rsplit('.',1)[0]+'.'+suffix
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        me.update()
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        me.materials.append(m)
        ob=bpy.data.objects.new(name,me)
        root.users_collection[0].objects.link(ob)
        ob.parent=root
        ob['section']='solo'
        ob['noInk']=not ink
        return ob


def wires():
    # Counterwound rows arch over alternate crossings. Both families are closed.
    cage=Part()
    for twist in (-1,1):
        for k in range(26):
            loops=[]
            for i in range(49):
                a=.153+2.365*i/48
                u=tau*k/26+twist*1.016*a
                base=Vector((sin(a)*cos(u),sin(a)*sin(u),cos(a)))
                radial=Vector((2.24*base.x,2.24*base.y,2.34*base.z+7.87))
                radial+=base*(.043+.024*twist*cos(26*1.016*a))
                v=Vector((-sin(u),cos(u),0))
                direction=(Vector((cos(a)*cos(u),cos(a)*sin(u),-sin(a)))+v*twist*1.016*sin(a)).normalized()
                across=direction.cross(base).normalized()
                radius=.018*min(1.,.32+sin(a))
                row=cage.row([radial+radius*(base*cos(j*tau/5)+across*sin(j*tau/5)) for j in range(5)])
                if loops:cage.strip(loops[-1],row)
                loops.append(row)
            cage.ends(loops[0],loops[-1])
    return cage


def build(hand,loc):
    role=hand['role']
    side=hand['hand_side']
    stem=role+'.Solo.'
    S,U,V=frame(side)
    loc=(side*loc[0],loc[1],loc[2])
    root=bpy.data.objects.new(stem+'Microphone',None)
    hand.users_collection[0].objects.link(root)
    root.parent=hand
    root.empty_display_size=.15
    root['section']='solo'
    root['radius_cm']=1.32
    root['axis_cm']=7.87
    root.matrix_basis=Matrix.Translation(Vector(loc))@Matrix((side*S,V,-U)).transposed().to_4x4()
    gun=mat(stem+'Graphite','#353647','satin',shadow='#171824',shine='#77788A',line='#252230')
    silk=mat(stem+'Anthracite','#212535','metal',shadow='#151927')
    nickel=mat(stem+'Nickel','#9195A8','metal',shadow='#575971',shine='#FDF5ED')
    meshcolor=mat(stem+'Wire','#A5A9B8','metal',shadow='#7D8092',shine='#EEEFF0')
    foam=mat(stem+'Shield','#636679','cloth',shadow='#3D4055',shine='#9292A1')
    gold=(mat(stem+'Brass','#E8BB85','metal',shadow='#A97055',shine='#FFF3CB') if role=='Y' else
          mat(stem+'Sapphire','#A4CCF9','metal',shadow='#6489C5',shine='#F2FCFF'))
    objects=[root]
    def band(name,parts,material,ink=True):
        objects.append(Part().revolve(parts).finish(root,name,material,ink))
    band('Grip',[(-10.37,.94),(-10.34,1.01),(-10.22,1.05),(-9.8,1.065),
        (-9.25,1.115),(-6.14,1.30),(-5.86,1.32),(4.94,1.32),(5.29,1.345),
        (5.58,1.456),(5.73,1.46),(5.76,1.395)],gun)
    band('End',[(-10.45,.90),(-10.42,1.012),(-10.35,1.10),(-10.04,1.105),(-9.98,1.055)],silk)
    band('Foot',[(-9.88,1.064),(-9.83,1.09),(-9.74,1.09),(-9.71,1.074)],nickel,False)
    band('Signet',[(5.105,1.335),(5.11,1.365),(5.20,1.376),(5.235,1.357)],gold,False)
    band('Socket',[(5.60,1.43),(5.63,1.535),(5.68,1.561),(5.955,1.566),(6.04,1.498)],silk)
    band('Shoulder',[(5.84,1.557),(5.85,1.579),(5.975,1.57),(6.005,1.525)],nickel,False)
    band('Basket',[(7.87+2.34*cos(i*pi/61),2.24*sin(i*pi/61)) for i in range(49,0,-1)],foam)
    objects.append(wires().finish(root,'Wire',meshcolor,False))
    band('Crown',[(7.585,2.251),(7.61,2.361),(7.656,2.395),(7.989,2.396),
        (8.047,2.372),(8.063,2.247)],nickel)
    band('Cap',[(10.146,.42),(10.173,.431),(10.212,.34),(10.22,.12)],nickel,False)
    return objects
