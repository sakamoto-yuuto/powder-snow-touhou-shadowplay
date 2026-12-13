"""Constrained arm reach in centimetres. The local finger fit is unchanged as the wrist moves."""
from pose import *
import json
def sing(t):
    D=rig(t);x=np.load(home/(t+'.fit.npy'));M=attachment(D,x);lip=mouth(D)
    e=finger(x)
    target_axis=unit(np.array([.26,.62,.76]) if t=='Y' else np.array([.33,.67,.66]))
    target=lip+np.array([-1.04,-4.14,-2.49] if t=='Y' else [-1.38,-4.31,-2.23])
    prior=np.array([3,0,6,-23,-15,0,-121,-10,-1,-14,1,6.])
    reg=np.array([4.,5,7,15,22,13,20,28,7,23,12,18])
    lb=np.array([-5,-12,-5,-66,-78,-22,-154,-88,-16,-58,-38,-38])
    ub=np.array([12,12,19,8,50,32,-58,88,16,54,38,42])
    def evaluate(p,report=False):
        e[13:17]=p.reshape(4,3)
        q=quat(e);S=skin(D,q);T=S[16]@M
        shoulder,elbow,wrist,palm=[convert(S[j],D['tails'][j]) for j in range(13,17)]
        head,tip,tail=convert(T,[[0.,0,8.45],[0,0,10.95],[0,0,-8.6]])
        axis=T[:3,2]
        if report:return dict(shoulder=shoulder,elbow=elbow,wrist=wrist,palm=palm,
             grip=T[:3,3],head=head,tip=tip,tail=tail,axis=axis,mouth=lip)
        return np.r_[(p-prior)/reg,(elbow-[-17.9,-9.9,109.2])/[3.8,3.7,4.4],
                      (wrist-[-12.1,-16.2,126.5])/[4.,4.,4.8],(tip-target)*5,
                      (axis-target_axis)*13, np.maximum(0.,tail[1]+17.),np.maximum(0.,wrist[1]+13.)*2.2]
    sols=[]
    for s in (prior, np.r_[3,0,6,-21,-17,0,-133,-39,2,-22,8,6],np.r_[4,4,11,-21,-8,1,-131,25,0,-15,10,-3]):
        sols.append(least_squares(evaluate,s,bounds=(lb,ub),x_scale=reg,max_nfev=90))
    sol=min(sols,key=lambda r:r.cost)
    ans=evaluate(sol.x,True)
    q=quat(e).astype('f4');S=skin(D,q)
    result=dict(q=q,mic=M.astype('f4'),joint_deg=e.astype('f4'),**{k:v.astype('f4') for k,v in ans.items()})
    print(t,'cost',sol.cost,'arm euler',sol.x.round(2))
    print(t,'lip distance',np.linalg.norm(ans['tip']-lip),'nearest grille no closer than',np.linalg.norm(ans['head']-lip)-2.565)
    for k,v in ans.items():print(k,v.round(3))
    ix=hand_ids(D,t)
    vals=sdf(convert(np.linalg.inv(S[16]@M),points(D,S,ix)))
    print(t,'raw minimum',vals.min(),'inside',int((vals<0).sum()))
    assert q.shape==(58,4) and np.allclose(np.linalg.norm(q,axis=1),1.)
    np.savez(home/(t+'.npz'),**result)
    (home/(t+'.json')).write_text(json.dumps({k:v.round(5).tolist() for k,v in result.items() if k not in ('q','joint_deg')} |
        {'Euler_XYZ_local':{str(D['bone_names'][i]):u.round(3).tolist() for i,u in enumerate(e) if np.linalg.norm(u)>0}},indent=1),encoding='utf-8')
if __name__=='__main__':
    for t in 'YR':sing(t)
