from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
def rig(tag):
    with np.load(home.parent/'rig'/f'{tag}.npz') as f:return dict(f)
def mic():
    with np.load(home.parent/'props'/'mic.npz') as f:return dict(f)
if __name__=='__main__':
    np.set_printoptions(precision=3,suppress=True)
    M=mic()
    print(M.keys(),M['names'])
    p=M['verts'][M['part']==0]
    for z in np.unique(p[:,2].round(2)):
        q=p[p[:,2].round(2)==z]
        print(round(float(z),2),np.linalg.norm(q[:,:2],axis=1).max().round(3))
    for tag in ['Y','R']:
        D=rig(tag)
        B=D['bone_names'].tolist(); R=D['rest']
        for i,b in enumerate(B):
            if b.endswith('.R') and i not in (17,18,19):
                print(i,b,R[i,:3,3],D['tails'][i],R[i,:3,:3].T.round(2).ravel())
        for j,(s,e) in enumerate(zip(D['vert_offsets'],D['vert_offsets'][1:])):
            p=D['verts'][s:e];name=D['mesh_names'][j]
            if D['mesh_parts'][j]==5 and p[:,0].mean()<0 or D['mesh_parts'][j]==1 or np.linalg.norm(p.mean(0)-R[16,:3,3])<10:
                print(j,name,len(p),p.min(0),p.max(0))
