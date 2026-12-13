"""Direct depth-buffer renders of the animated meshes at selected sample times."""
from fk import *
import ctypes,sys,struct,zlib
chart=ctypes.CDLL(str(base/'props'/'chart.dll')).chart
def ptr(v):return ctypes.c_void_p(v.ctypes.data)
def framebuffer(path,a):
    def block(tag,data):
        return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data))
    height,width=a.shape
    header=struct.pack('!2I5B',width,height,8,0,0,0,0)
    raw=b''.join(b'\0'+row.tobytes() for row in a)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',header)+block(b'IDAT',zlib.compress(raw))+block(b'IEND',b''))
@lru_cache(None)
def full(r):
    d=read('summer/'+r+'.npz')
    from audit import poseq
    a=poseq(q,r)
    return d,a
def character(r,t,grey):
    d,a=full(r)
    R=a.world[t]@np.linalg.inv(a.R)
    c=a.pos[t]-mv(R,a.H)
    p=np.zeros_like(d['verts'])
    for j in range(4):
        ix=np.flatnonzero(d['weights'][:,j]>0)
        b=d['ids'][ix,j]
        p[ix]+=(mv(R[b],d['verts'][ix])+c[b])*d['weights'][ix,j,None]
    return p,d['tris'],np.full(len(p),grey,'f')
def scene(t,roles,hide=False,grey=False):
    idx=round((t-406)*60)
    d=read('props/medal.npz')
    A=q['medal'][idx]
    def meshes():
        for r in roles:yield character(r,idx,(.06 if r=='G' else .30) if grey else .02)
        yield d['verts']@A[:3,:3].T+A[:3,3],d['tris'][d['part'][d['tris'][:,0]]!=2],d['value']
        if not hide:yield q['cord_verts'][idx],q['cord_tris'],np.full(130,.03)
    p,tri,val=zip(*meshes())
    parts=np.cumsum([0]+list(map(len,p)))[:-1]
    return np.vstack(p),np.vstack([f+np.uint32(a) for f,a in zip(tri,parts)]),np.concatenate(val)
def render(p,tri,val,centre,eye,width,w,h):
    f=unit(-np.array(eye,float));r=unit(np.cross(f,Z));u=unit(np.cross(r,f))
    proj=(p-centre)@np.array([r,-u,f]).T
    proj[:,:2]*=w/width
    proj[:,:2]+=[w/2,h/2]
    proj[:,2]=1./np.maximum(.1,800+proj[:,2])
    c,co,tri=np.ascontiguousarray(val,'f'),np.ascontiguousarray(proj,'f'),np.ascontiguousarray(tri,'u4')
    uv=np.full((len(co),2),-1,'f')
    buf=np.full((h,w),255,'u1')
    chart(ptr(buf),w,h,ptr(co),ptr(tri),ptr(c),len(tri),ptr(uv))
    return buf
def sheet(name,frames,n=3,w=504,h=330):
    rows=(len(frames)+n-1)//n
    dst=np.full((h*rows,w*n),199,'u1')
    for j,(t,roles,center,eye,width) in enumerate(frames):
        m=q['medal'][round((t-406)*60)]
        tar=m[:3,3] if center is None else center
        p,f,val=scene(t,roles,roles=='G' and 429.70<=t<433.17,name=='handover')
        buf=render(p,f,val,tar,eye,width,w-2,h-2)
        y,x=divmod(j,n)
        dst[y*h:y*h+h-2,x*w:x*w+w-2]=buf
    framebuffer(home/(name+'.png'),dst)
    print(name,[t[0] for t in frames],flush=True)
def main(path,group):
    global q
    q=read('medallion/'+path)
    if group in ('all','d'):
        sheet('handover',[(t,'BG',(0,0,75),(-.50,-1,.13),96) for t in (427.86,429.6,430.5,432.,433.48,434.14,434.67,435.32,436.01)])
        sheet('hands',[(t,'G',None,(-1,0,0),35) for t in (429.7,430.6,431.47,432.17)]+[(434.17,'BG',None,e,36) for e in ((-.5,-1,.11),(.5,-1,.17))],n=2,w=660,h=444)
    if group in ('all','a'):
        sheet('approach',[(413.3,'G',(218,6,59),(-1,-.34,.05),213),(416.8,'BG',(34,2,58),(0,-1,.1),222),(418.4,'BG',(8,2,58),(0,-1,.1),209),
            (420.4,'BG',(3,0,58),(.14,-1,.04),210),(426.35,'G',(26,0,60),(-.67,-1,.04),202),(427.02,'G',(25,0,60),(-1,.75,.1),202),
            (435.4,'BG',(-2,0,60),(.15,-1,.09),219),(436.36,'BG',(0,-10,60),(.15,-1,.09),219),(437.1,'BG',(29,0,60),(.17,-1,.12),219)])
    if group in ('all','t'):
        sheet('throw',[(t,'B',(-41,0,73),(-.60,1,.62),275) for t in (438.1,440.6,441.27,441.5,441.9,442.1,442.27,442.37,442.433,442.47,442.5167,442.55)])
    if group in ('all','screen'):
        sheet('screen',[(410.9,'B',(-26,0,91),(-.1,-1,.1),103),
             (412.78,'B',(-26,0,91),(-.1,-1,.10),103),(419.79,'BG',(0,0,61),(.00,-1,.04),233),
             (428.6,'G',(23,0,91),(-1,-.22,.04),112),(431.92,'G',None,(-1,0,0),34),
             (434.28,'BG',(-3,0,74),(-.46,-1,.09),91),(436.36,'BG',(0,-7,60),(-.29,-1,.08),235),
             (439.6,'B',(-26,0,59),(-.45,1,.6),224),(442.48,'B',(-41,0,73),(-.60,1,.62),299)],w=576,h=324)
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
