"""Ease the forearm away from the shirt. Leave all grips and props in place."""
from reprise import *
import json
q2=read('medallion/acting/Q2.npz')

def apply(q,r):
    a=poseq(q2,r)
    root='chest'
    m=a.w(root)@a.R[a.index[root]].T
    g=r=='G'
    changed=np.zeros((N,58),bool)
    for s,t in sides:
        A='upper_arm'+t;E='forearm'+t;H='hand'+t
        S,K,W=[a.p(n).copy() for n in [A,E,H]]
        u,v,w=[a.w(n).copy() for n in [A,E,H]]
        out=mv(m,np.array([s,0,0]))
        fore=unit(K-S)
        x=dot(K-a.p(root),out)
        y=dot(K-a.p(root),m[:,:,1])
        if not g:
            # Ease the upper arm out from the ribs. The fingertips lag behind
            # as the elbow takes the weight of the gesture.
            amt=np.clip((14.7-x-.025*y*y)*3.38,0.,15.)
            amt=smooth(amt,3.21)*(1.-ease(433.39,433.68))
            axis=unit(np.cross(fore,out))
            rot=matrix(axis*amt[:,None])
            u=rot@u
            v=matrix(axis*(amt*.24)[:,None])@v
            w=matrix(axis*(amt*.21)[:,None])@w
            W=S+mv(rot,K-S)+mv(matrix(axis*(amt*.24)[:,None]),W-K)
            K=S+mv(rot,K-S)
        else:
            amt=np.zeros(N)
        # The wrist is fixed during every grip. Rotate the entire two-bone
        # plane around the shoulder–wrist line, then restore the palm frame.
        ray=unit(W-S)
        tangent=np.cross(ray,K-S)
        sign=np.sign(smooth(dot(tangent,out),3.))
        if g:
            roll=gate(427.06,427.25,427.5,427.71)*28.+gate(433.33,433.63,434.23,434.51)*10.
        elif s<0:
            roll=gate(435.09,435.4,435.89,436.19)*12.5+gate(438.66,438.95,439.39,439.7)*17.+gate(441.29,441.44,441.57,441.73)*12.5
        else:
            roll=gate(439.52,439.82,440.14,440.39)*11.
        turn=smooth(roll*sign,2.03)
        orbit=matrix(ray*turn[:,None])
        a.target(A,orbit@u)
        a.target(E,orbit@v)
        a.target(H,w)
        err=norm(a.p(H)-W)
        print(r,t,'max wrist error',err.max(),'roll',turn.min(),turn.max())
        for n in [A,E,H]:
            changed[:,a.index[n]]=(np.abs(amt)+np.abs(turn))>1e-6
    a.solve()
    q[r.lower()][changed]=quat(a.q)[changed]

def build(name):
    log(f"本机 CPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)}，勿停。")
    assert name not in ('Q.npz','Q2.npz')
    q={k:v.copy() for k,v in q2.items()}
    for r in "BG":apply(q,r)
    np.savez(here/name,**q)
    log(f"PID {os.getpid()} 写出 {here/name}，下一步 Blender 三角复验。")
if __name__=='__main__':build(sys.argv[1])
