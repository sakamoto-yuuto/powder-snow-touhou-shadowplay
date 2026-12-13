from inspect_pose import *
g,a,m,loc=adapt('idle')
p=Study('idle')
fore='forearm.L'; hand='hand.L'
configs=[(.32,3.2,1.85,-2.1,-.12),(.26,3.5,1.7,-2.5,-.02),(.31,3.75,2.6,-3.8,-.12),(.32,3.6,2.85,-3.0,-.22),(.27,3.85,2.6,-2.2,-.11),(.22,3.5,2.4,-1.7,-.08),(.14,3.4,2.35,-1.9,-.06),(.32,3.65,2.6,-3,-.08)]
board=[]
for z,settings in enumerate(configs):
 hands_on_coat(g,a,m,settings)
 gesture(g,a,m)
 q=exportbasis(g,m);h,r=decode(g,q,loc)
 p.aff[z]=np.concatenate([r[0],(h[0]-mv(r[0],g.rest[:,:3,3]))[...,None]],axis=-1)
 tiles=[];metrics=[]
 for k in ['coat','coat2','coat3']:
  tile,l,_=p.tile(z,246,198,k,2,'color');tiles.append(tile)
  metrics.extend([int((l==164).sum()),int(((l>=165)&(l<170)).sum())])
 board.append(np.concatenate(tiles,axis=1))
 print(z,settings,metrics,'bend',round(np.degrees(Rot.from_matrix(m[fore][0].T@m[hand][0]).magnitude())),'elbow',h[0,8].round(1))
cv2.imwrite(str(ROOT/'proof'/'options.png'),np.concatenate(board,axis=0))
