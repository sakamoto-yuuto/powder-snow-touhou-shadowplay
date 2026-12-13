"""An independent, tiny contact polish; writes a new take and never changes Q.npz."""
from rubato import *
import ctypes as c
from scipy.spatial.transform import Rotation
Z=dict(np.load(BASE/'Q.npz'))
book.z=Z
R=book.rig
V=slice(*R['vert_offsets'][150:152])
pts=np.ascontiguousarray(R['verts'][V],dtype='f')
ids=np.ascontiguousarray(R['ids'][V],dtype='u2')
weights=np.ascontiguousarray(R['weights'][V],dtype='f')
K=np.ascontiguousarray(keys,dtype='f')
dll=c.CDLL(str(BASE/'contact.dll'))
def ptr(t):return c.c_void_p(t.ctypes.data)
def check(P,F):
    A=np.ascontiguousarray(P,'f');D=np.zeros((len(F),7),'f')
    roll=np.ascontiguousarray(press[F],dtype='f')
    dll.test(len(F),len(pts),*[ptr(x) for x in (A,pts,ids,weights,K,roll,D)])
    return D
def manual(k,F,offset,twist,debug=False):
    j=(k-27)//3;P=book.FK(F)
    origin=mat(P[:,k,:3,:3],p[k])+P[:,k,:3,3]
    tip=Z['tips'][F,0,j].astype(float)
    goal=tip+np.asarray(offset,dtype=float)
    old=tip-origin;new=goal-origin
    swing=align(old,new);turn=Rot.from_rotvec(unit(new)*np.deg2rad(np.asarray(twist))[...,None]).as_matrix()
    M=turn@swing
    T=np.broadcast_to(np.eye(4),(len(F),4,4)).copy()
    T[:,:3,:3]=M;T[:,:3,3]=origin-mat(M,origin)
    P[:,k:k+3]=T[:,None]@P[:,k:k+3]
    point=mat(P[:,k+2,:3,:3],tail[k+2])+P[:,k+2,:3,3]
    if debug:
        return check(P,F),point
    Q=Rotation.from_matrix(axis[k].T@tr(P[:,9,:3,:3])@P[:,k,:3,:3]@axis[k]).as_quat(scalar_first=True)
    Z['q'][F,k]=np.where((dot(Q,Z['q'][F,k])<0)[:,None],-Q,Q)
    Z['tips'][F,0,j]=point
    print(k,'same-key hold shift cm',np.max(np.where(Z['active'][F,0,j],norm(point-tip),0.)))
def explore():
    for k,sec,alt in ((36,[6878,6879,6880,6881],True),(36,[7423,7424,7425,7426],False),(27,[11040,11041,11042],False)):
        angles=np.arange(-42.,43.,2.)
        F=np.tile(sec,len(angles))
        if alt:
            dz=np.repeat(np.maximum(angles*.04,0),len(sec))
            off=np.column_stack([dz*0,dz*0,dz])
            D,P=manual(k,F,off,dz*0,True)
        else:D,P=manual(k,F,0,np.repeat(angles,len(sec)),True)
        L=D[:,0].reshape(len(angles),len(sec))
        print(k,sec)
        for i,a in enumerate(angles):
            if alt and not (a>0 and a%4==0):continue
            if not alt and a%4:continue
            print(a,L[i].round(3))
def yawstep(k,F,degs,debug=False):
    P=book.FK(F);member=(k-27)//3
    O=mat(P[:,k,:3,:3],p[k])+P[:,k,:3,3]
    d=Z['tips'][F,0,member]-O
    offset=mat(rz(degs),d)-d
    ans=manual(k,F,offset,np.zeros(len(F)),debug=debug)
    if not debug:
        dots=F[Z['active'][F,0,member]>0]
        Z['targets'][dots,0,member]=Z['tips'][dots,0,member]
    return ans
def sweep():
    F=np.full(19,11041)
    A=np.arange(-14,5,dtype=float)
    D,P=yawstep(27,F,A,True)
    print('thumb',np.column_stack([A,D[:,0],P]).round(3))
    F=np.tile([6877,6878,6879,6880,6881],8)
    a=np.repeat(np.arange(.1,.9,.1),5)
    D,P=manual(36,F,np.column_stack([a*.32,a*.56,a]),a*0,True)
    print('free ring',D[:,0].reshape(-1,5).round(3))
groups=[np.arange(6875,6887),np.arange(7416,7435),np.arange(11033,11050)]
def slide(k,F,target,angle,debug=False):
    # Keep the key depth, solving only the first two joints and the bend plane.
    P=book.FK(F)
    old=Z['tips'][F,0,(k-27)//3].astype(float)
    o=mat(P[:,k,:3,:3],p[k])+P[:,k,:3,3]
    joint=mat(P[:,k+1,:3,:3],p[k+1])+P[:,k+1,:3,3]
    T=old+target
    pole=mat(rot(unit(T-o),angle)@align(old-o,T-o),joint-o)
    bend,tip=arm2(o,T,norm(joint-o),norm(old-joint),pole)
    for b,ref,new,refpos,newpos in ((k,joint-o,bend-o,o,o),(k+1,old-joint,tip-bend,joint,bend),(k+2,old-joint,tip-bend,joint,bend)):
        R=align(ref,new)
        P[:,b,:3,:3]=R@P[:,b,:3,:3]
        P[:,b,:3,3]=newpos+mat(R,P[:,b,:3,3]-refpos)
        if b<=k+1 and not debug:
            parent=9 if b==k else k
            Q=Rotation.from_matrix(axis[b].T@tr(P[:,parent,:3,:3])@P[:,b,:3,:3]@axis[b]).as_quat(scalar_first=True)
            Z['q'][F,b]=np.where((dot(Q,Z['q'][F,b])<0)[:,None],-Q,Q)
    if debug:return check(P,F),tip
    print(k,'reach error cm',np.max(norm(tip-T)))
    j=(k-27)//3
    Z['tips'][F,0,j]=tip
    dots=F[Z['active'][F,0,j]>0]
    Z['targets'][dots,0,j]=Z['tips'][dots,0,j]
def swivel(k,F,degrees):
    # Counter-rotate the child. This nudges only local skinned webbing, not the tip.
    P=book.FK(F)
    normal=unit(mat(P[:,k,:3,:3],p[k+1]-p[k]))
    P[:,k,:3,:3]=rot(normal,degrees)@P[:,k,:3,:3]
    for b,parent in ((k,9),(k+1,k)):
        R=axis[b].T@tr(P[:,parent,:3,:3])@P[:,b,:3,:3]@axis[b]
        Q=Rotation.from_matrix(R).as_quat(scalar_first=True)
        Z['q'][F,b]=np.where((dot(Q,Z['q'][F,b])<0)[:,None],-Q,Q)
def slides():
    for notes,k in (([7423,7424,7425,7426],36),([11040,11041,11042],27)):
        n=len(notes)
        u=np.linspace(-.54,.54,7);v=np.linspace(0,1.25,11);w=np.arange(-12,9,4)
        grid=np.array(np.meshgrid(u,v,w)).reshape(3,-1).T
        F=np.tile(notes,len(grid));A=np.repeat(grid,n,axis=0)
        D,P=slide(k,F,np.column_stack([A[:,:2],np.zeros(len(F))]),A[:,2],True)
        err=norm(P-Z['tips'][F,0,(k-27)//3]-np.column_stack([A[:,:2],np.zeros(len(F))])).reshape(-1,n).max(1)
        m=D[:,0].reshape(-1,n).max(1)
        val=((grid*[1.4,1.,.07])**2).sum(1)+err*200+m*20
        print(k,'best',np.column_stack([grid,m,err])[np.argsort(val)[:12]].round(3))
def run():
    A,B,C=groups
    free=gate(6874,6878,6880,6887)[A]
    manual(36,A,free[:,None]*[.08,.08,1.13],0.*free)
    manual(30,A,gate(6874,6878,6878,6881)[A,None]*[0.,0.,.20],0.*free)
    # Ease outward on the same key, making room for the neighbouring accidental.
    shape=gate(7415,7423,7426,7435)[B]
    reach=shape[:,None]*[.34,.82,0.]
    # The key is already moving before the downbeat. Follow instead of dropping late.
    reach+=gate(7420,7424,7424,7425)[B,None]*[.138,.255,-.246]
    slide(36,B,reach,-8.*shape)
    aside=gate(7415,7423,7425,7435)[B]
    manual(39,B,aside[:,None]*[.8,1.45,.6],-9.*aside)
    relax=gate(11032,11041,11042,11050)[C]
    slide(27,C,relax[:,None]*[-.18,.96,0.],0.*relax)
    for label,F in zip(('vacant','facein','emptylight'),groups):
        P=book.FK(F)
        D=check(P,F)
        print(label,'surface',[(int(f),round(float(d[0]),3),int(d[1]),int(d[2])) for f,d in zip(F,D) if d[0]>.001])
    old=dict(np.load(BASE/'Q.npz'))
    for lo,hi in [(164,383),(1754,2021),(6948,7111),(7612,7654)]:
        for key in ('q','targets','tips'):assert np.array_equal(Z[key][lo:hi],old[key][lo:hi])
    changed=np.flatnonzero(np.any(old['q']!=Z['q'],axis=(1,2)))
    print('changed frames',len(changed),'locked close 691/691 unchanged')
    F=np.concatenate(groups)
    assert np.array_equal(changed,F)
    for name,data in [('prior',old),('new',Z)]:
        q=unit(data['q'].astype(float))
        vel=np.degrees(2*np.arccos(np.clip(dot(q[1:],q[:-1]),-1,1)))
        for label,I,b in zip(('vacant','facein','emptylight'),groups,[36,36,27]):
            print(name,label,'peak step',round(float(vel[I,b].max()),3),
                  'maximum intended tip delta cm',round(float(norm(data['tips'][I]-old['tips'][I]).max()),3))
    np.savez_compressed(BASE/'Q2.npz',**Z)
if __name__=='__main__':run()
