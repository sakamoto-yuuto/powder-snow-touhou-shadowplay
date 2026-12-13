"""Independent projection checks, evaluated on skinned mesh samples."""
from ward import *
from checkward import mesh
from scipy.interpolate import LinearNDInterpolator

def in_flight(q):
    p=q['paper'][fr].astype(float)
    i=(fr>4407)&(fr<4496)
    d=(fr[i]-4407)/60
    x=q['paper'][4407]
    p[i]=tx(euler(-66*d,94*d,37*d)@rot(x),points(x)+vec(20*d+4*np.sin(7*d),-10*d-4*np.sin(8*d),-14*d-185*d*d))
    return p

def contact(q,G):
    p=q['paper'][fr] if q['show_paper'][4408] else in_flight(q)
    pen=q['pen'][fr].astype(float)
    handL=np.linalg.inv(p)[:,None]@G
    handR=np.linalg.inv(pen)[:,None]@G
    tip=np.load(here.parent/'pen.npz')['verts']
    for times in (np.arange(3312,3364,2),np.arange(4389,4410),np.arange(4410,4437,3)):
        print('sec | thumb index middle | palm-edge gaps | marker-page | paper-vs-digit')
        for f in times:
            i=f-start
            h,b=mesh('W.Hand.R',handR[i],3)
            gap=np.maximum(norm(h[:,:2])-.372,np.maximum(-h[:,2],h[:,2]-14.03))
            d=np.array([gap[(b>=j)&(b<j+3)].min() for j in (43,46,49)])
            v=h[np.abs(h[:,2]-8.5)<1.5]
            L,b=mesh('W.Hand.L',handL[i],4)
            lgap=np.max(abs(L)-[W/2,.162,H/2],axis=1)
            a=np.array([lgap[(b>=j)&(b<j+3)].min() for j in (27,30,33,36,39)])
            prop=xform(np.linalg.inv(p[i])@pen[i],tip)
            pgap=np.max(abs(prop)-[W/2,.162,H/2],axis=1).min()
            print(round(t[i],3),d.round(3),a.round(3),round(pgap,3),np.round(L[lgap.argmin()],2),b[lgap.argmin()])

def wrap_surface(wrap):
    # Raster by the original surface triangles; no dilation of the bandage at its border.
    j=D['mesh_names'].tolist().index('W.Bandage | Gauze')
    l,r=D['tri_offsets'][j:j+2]
    tri=D['tris'][l:r].astype(np.int32)-D['vert_offsets'][j]
    x=wrap[tri]
    x=x[x[:,:,1].mean(1)<.36]
    return x

def probe(q,G):
    for time in (87.43,87.51,87.91,88.42,89.74,90.58):
        i=at(time);geo=np.linalg.inv(G[i,4])@G[i]
        gauze,_=skinmesh('W.Bandage | Gauze',geo)
        h,b=mesh('W.Hand.L',geo,3)
        print('wrap',time,'range',gauze.min(0).round(3),gauze.max(0).round(3))
        for j in [27,30,33,36,39]:
            p=h[(b>=j)&(b<j+3)]
            dist,id=cKDTree(gauze).query(p)
            k=dist.argmin()
            print(j,round(dist.min(),3),p[k].round(2),gauze[id[k]].round(2))
if __name__=='__main__':
    startlog()
    q=dict(np.load(here/'Q.npz'));R,G=one(q)
    contact(q,G)
    probe(q,G)
    log('contact.py 逐时刻量取杆、页与纱布位置。下一步用测得距离修正腕线。')
