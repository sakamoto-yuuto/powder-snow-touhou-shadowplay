"""Compare deformed hand skins with the unpressed key bodies over the entire change set."""
import ctypes as c
from rubato import *
def scan(z,name):
    book.z=z
    r=book.rig
    chunks=[]
    for h,i in enumerate((150,159)):
        vid=slice(*r['vert_offsets'][i:i+2])
        W=np.ascontiguousarray(r['weights'][vid],dtype='f')
        assert np.all(np.diff(W,axis=1)<1e-4)
        chunks.append((np.ascontiguousarray(r['verts'][vid],dtype='f'),
                       np.ascontiguousarray(r['ids'][vid],dtype='u2'),W))
    F=np.flatnonzero(mix>0)
    result=np.zeros((2,N,7),'f')
    dll=c.CDLL(str(BASE/'contact.dll'))
    def ptr(a):return c.c_void_p(a.ctypes.data)
    K=np.ascontiguousarray(keys,dtype='f')
    for start in range(0,len(F),320):
        I=F[start:start+320]
        P=np.ascontiguousarray(press[I],dtype='f')
        A=np.ascontiguousarray(book.FK(I),dtype='f')
        for h,(V,idx,w) in enumerate(chunks):
            D=np.zeros((len(I),7),dtype='f')
            dll.test(len(I),len(V),*[ptr(x) for x in (A,V,idx,w,K,P,D)])
            result[h,I]=D
    for h in range(2):
        print(name,h,'keys unplayed, vertices below envelope',*(int((result[h,:,0]>e).sum()) for e in [0.,.01,.03,.05,.1,.15]))
        q=np.argsort(-result[h,:,0])[:20]
        q=q[result[h,q,0]>.002]
        print('frame, depth cm, MIDI, bone, XYZ, vertex')
        print(np.column_stack([q,result[h,q]]).round(3))
        for a,b in [(154,393),(1730,2028),(6945,7128),(7609,7658)]:
            R=np.flatnonzero(result[h,a:b,0]>0.001)+a
            print('hero',a,len(R),'affected',R[:40].tolist(),np.max(result[h,a:b,0]).round(3))
    np.savez_compressed(BASE/('skin_'+name+'.npz'),result=result)
if __name__=='__main__':
    if 'both' in sys.argv:scan(ORIG,'base')
    if 'Q2' in sys.argv:scan(dict(np.load(BASE/'Q2.npz')),'edit2')
    else:scan(dict(np.load(BASE/('candidate.npz' if (BASE/'candidate.npz').exists() else 'Q.npz'))),'edit')
