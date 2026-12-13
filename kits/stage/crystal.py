"""Six-arm faceted crystal, centimetres."""
from math import pi, sin, cos
import numpy as np

def unit(v):
    p=np.asarray(v,dtype='f8')
    return p/max(1.e-11,float(np.linalg.norm(p)))
def gem():
    # One faceted double-terminated needle has six unequal sides. No sprites.
    vertices=[];tri=[];tints=[]
    def add(p):
        vertices.append(p)
        return len(vertices)-1
    def face(a,b,c,color):
        tri.append([a,b,c]);tints.append(color)
    def sliver(p,q,w,h,tint):
        v=q-p;axis=unit(v)
        side=np.array([-axis[1],axis[0],0.]);up=np.array([0.,0.,1.])
        k=add(p);e=add(q)
        levels=[]
        for a,s in ((.196,.88),(.66,1.),(.827,.68)):
            level=[]
            for j in range(6):
                d=pi/3*j
                level.append(add(p+a*v+(sin(d)*up*h+cos(d)*side*w)*s))
            levels.append(level)
        for j in range(6):
            n=(j+1)%6
            face(k,levels[0][n],levels[0][j],tint+.087)
            face(e,levels[-1][j],levels[-1][n],tint+.199)
            for i in range(2):
                a=levels[i];b=levels[i+1]
                face(a[j],a[n],b[n],tint+.019*j)
                face(a[j],b[n],b[j],tint+.014*j)
    origin=np.zeros(3,'f8')
    for j in range(6):
        a=j*pi/3.
        s=np.array([cos(a),sin(a),0.])
        u=np.array([-sin(a),cos(a),0.])
        sliver(-.012*s,1.06*s,.061,.029,.24+.05*(j%3))
        for sign in (-1.,1.):
            for pos,length,offset,size,bright in ((.193,.295,.16,.035,.73),(.417,.335,.24,.049,.23),(.657,.257,.164,.045,.61),(.835,.133,.077,.028,.56)):
                v=s*pos
                sliver(v-s*.032,v+s*offset+u*(sign*length),size,.022,bright)
            sliver(.34*s+sign*.018*u,.254*s+sign*.167*u,.037,.027,.49)
        sliver(s*.212,s*.106+u*.1836,.042,.023,.64)
        sliver(s*.141,s*.066+u*.114,.033,.021,.74)
    # Flat facet normals are explicit, identical in GL and Blender.
    co=np.vstack(vertices)
    faces=np.asarray(tri,'i')
    p=co[faces]
    normals=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    norms=np.linalg.norm(normals,axis=1)
    assert norms.min()>1.e-7
    normals/=norms[:,None]
    tint=np.asarray(tints)[:,None]
    vbo=np.concatenate((p.reshape(-1,3),np.repeat(normals,3,axis=0),np.repeat(tint,3,axis=0)),axis=1)
    return co,faces,np.ascontiguousarray(vbo,'f4')
