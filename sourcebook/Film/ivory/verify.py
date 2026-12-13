"""Numerical checks from serialized local rotations, independent of the IK solver."""
from proof import *
from scipy.spatial import ConvexHull
import csv
hits=z['active'].astype(bool)
idx=np.maximum(z['midi'].astype(int)-21,0)
nominal=z['targets']
allkeys=np.flatnonzero(hits.ravel())
names=['thumb','index','middle','ring','little']
pad=np.empty_like(hits,dtype=float);pad.fill(np.nan)
tip=np.empty_like(nominal,dtype=float)
surface=np.empty_like(nominal,dtype=float)
mouth=np.empty((N,3))
mv=rig['verts'][slice(*rig['vert_offsets'][3:5])].mean(0)
J=np.array([[29,32,35,38,41],[45,48,51,54,57]])
cloud={}
for k in J.ravel():
 keep=(rig['ids'][:,0]==k)&(rig['weights'][:,0]>.999)
 pts=rig['verts'][keep]-tail[k]
 cloud[k]=pts[ConvexHull(pts).vertices]
for a in range(0,N,480):
 sl=slice(a,min(a+480,N))
 T=FK(sl)
 mouth[sl]=mat(T[:,5,:3,:3],mv)+T[:,5,:3,3]
 V=T[:,J]
 tip[sl]=mat(V[...,:3,:3],tail[J])+V[...,:3,3]
 for h in range(2):
  for j in range(5):
   k=J[h,j];I=np.flatnonzero(hits[sl,h,j])
   if not len(I):continue
   t=a+I
   ix=idx[t,h,j]
   A=T[I,k,:3,:3]
   ang=pr['angle']*press[t,ix]
   normal=mat(rx(np.degrees(ang)),ez)
   local=mat(tr(A),normal)
   probes=cloud[k]@local.T
   point=cloud[k][np.argmin(probes,axis=0)]
   surface[t,h,j]=tip[t,h,j]+mat(A,point)
   pad[t,h,j]=dot(surface[t,h,j]-piv[ix],normal)-(keys[ix,2]-piv[ix,2])
err=norm(tip-nominal)
onsets=np.zeros_like(hits)
for a in notes:
 f,h,j=a['frame'],'LR'.index(a['hand']),a['finger']-1
 assert hits[f,h,j] and z['midi'][f,h,j]==a['midi'],a
 onsets[f,h,j]=True
print('q shape',z['q'].shape,'norm error',np.max(np.abs(norm(z['q'])-1)))
print('q finite',np.all(np.isfinite(z['q'])),'positive consecutive dots',np.min(dot(z['q'][1:],z['q'][:-1])))
print('onsets',onsets.sum(),'total contact frames',hits.sum())
print('FK endpoint discrepancy to serialized tips',np.max(norm(tip-z['tips'])))
for name,mask in [('onsets',onsets),('sustains',hits)]:
 for start,stop in [(0,253.41),(2.7,6.66),(21.50,33.68),(45.5,47),(105,131.9)]:
  M=mask & ((time>=start)&(time<stop))[:,None,None]
  print(name,start,stop,'count',M.sum(),'max bone error',round(np.max(err[M]),4),'skin gap cm percentiles',np.percentile(pad[M],[0,1,50,99,100]).round(4))
ix=idx[hits]
for black in [True,False]:
 msk=(keys[ix,2]>74.5)==black
 print('surface x-center',black,np.percentile(abs(surface[hits][msk,0]-keys[ix[msk],0]),[50,95,99,100]))
print('mouth instrumental mean',mouth[:7920].mean(0).round(4))
print('mouth singing 132..245.40 percentiles',np.percentile(mouth[7920:14724],[0,5,50,95,100],axis=0).round(3))
for h in range(2):
 d=norm(np.diff(tip[:,h],axis=1))
 print('adjacent fingers',h,np.percentile(d,[0,1,5,10,25]),(d<1.1).sum())
close=np.min(norm(tip[:,0,:5,None]-tip[:,1,None]),axis=(1,2))
print('interhand dist',np.percentile(close,[0,1,10,25,50]),time[close.argmin()],np.sum(close<1.4))
with (here/'strikes.csv').open('w',encoding='utf-8-sig',newline='') as fp:
 w=csv.writer(fp);w.writerow(['time_s','frame','hand','finger','midi','origin','effective_end_frame','target_x','target_y','target_z','fk_distance_cm','pad_plane_gap_cm','wrist_x','wrist_y','wrist_z'])
 for a in notes:
  f,h,j=a['frame'],'LR'.index(a['hand']),a['finger']-1
  e=f
  while e+1<N and hits[e+1,h,j] and idx[e+1,h,j]==a['midi']-21 and not onsets[e+1,h,j]:e+=1
  w.writerow([a['start'],f,a['hand'],j+1,a['midi'],a['source'],e,*nominal[f,h,j].round(4),round(err[f,h,j],5),round(pad[f,h,j],5),*z['wrist'][f,h].round(4)])
