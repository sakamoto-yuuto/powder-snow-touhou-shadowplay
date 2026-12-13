"""A fixed tray and U-shaped marker groove, in W asset coordinates (cm)."""
from ward import *
from stationery import Mesh

def rounded(m,x0,x1,y0,y1,bottom,top,r,shade):
    perimeter=[]
    for cx,cy,a in ((x1-r,y1-r,0.),(x0+r,y1-r,90.),(x0+r,y0+r,180.),(x1-r,y0+r,270.)):
        for u in np.radians(np.linspace(a,a+90,9)):
            perimeter.append((cx+r*np.cos(u),cy+r*np.sin(u)))
    n=len(perimeter)
    verts=[(x,y,z) for z in (bottom,top) for x,y in perimeter]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+i),(n+i,j,n+j)))
    faces.extend((0,i+1,i) for i in range(1,n-1))
    faces.extend((n,n+i,n+i+1) for i in range(1,n-1))
    m.piece(verts,faces,0,shade)

def tray(q):
    origin=q['pen'][3312].astype('f8')
    a=axis(origin,2)
    across=unit(a*np.array([1.,1.,0.]))
    up=np.array([0.,0.,1.])
    y=np.cross(up,across)
    slope=a[2]/np.dot(a,across)
    local=tx(np.column_stack((across,y,up)),points(origin))
    floor=98.75-points(local)[2]
    m=Mesh()
    rounded(m,-29.,10.05,-5.3,5.95,floor-.84,floor-.07,.94,0.)
    rounded(m,-28.87,9.92,-5.17,5.82,floor-.07,floor,.81,1.)
    # A narrow highlight on the visible strip and the edge of the bed support.
    m.box(-9.5,-5.31,floor-.38,36.88,.022,.19,0,1.)
    m.box(-13.1,.4,floor-12.8,1.85,3.2,24.,0,0.)
    m.box(-13.7,-1.22,floor-12.8,.24,.05,24.,0,1.)
    rounded(m,-.19,3.4,-1.76,1.76,floor,floor+.22,.44,0.)
    rounded(m,.09,3.12,-1.48,1.48,floor+.22,floor+.29,.29,1.)
    x0=1.38;x1=1.97
    # The centre of the arced recess follows the axis of a 7.2 mm barrel.
    yy=np.r_[-1.18,-.73,-.41,np.linspace(-.356,.356,31),.41,.73,1.18]
    zz=np.r_[-.67,-.19,-.046,-np.sqrt(.36**2-np.linspace(-.356,.356,31)**2)*np.sqrt(1+slope**2)-.001,-.046,-.19,-.67]
    arr=[];tri=[]
    for i,(l,h) in enumerate(zip(yy,zz)):
        arr.extend([(x,l,z) for x in (x0,x1) for z in (floor+.29,h+slope*x)])
        if i:
            n=(i-1)*4
            for p,r in [(0,1),(1,3),(3,2),(2,0)]:
                tri.extend([(n+p,n+r,n+4+p),(n+r,n+r+4,n+4+p)])
    k=len(arr)-4
    tri.extend([(0,2,1),(1,2,3),(k,k+1,k+2),(k+1,k+3,k+2)])
    m.piece(arr,tri,0,0.)
    m.box(1.68,-1.19,(floor-.39)*.5,.1,.025,-floor-1.33,0,1.)
    out=dict(verts=np.array(xform(local,m.p),'f4'),tris=np.array(m.t,'u4'),part=np.array(m.id,'i4'),value=np.array(m.v,'f4'),local=local,base=floor,slope=slope)
    np.savez_compressed(here/'tray.npz',**out)
    log(f'tray.npz 已导出固定托板及笔槽，{len(m.p)}点/{len(m.t)}面。下一步实景复核。')
    return out
if __name__=='__main__':
    startlog()
    tray(dict(np.load(here/'Q.npz')))
