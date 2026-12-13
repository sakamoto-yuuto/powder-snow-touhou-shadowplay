"""CPU projections of the actual V18 morph, hand and held prop."""
from common import *
import sys
sys.path.append(str((here/'../ivory').resolve()))
import proof as demo
from PIL import Image,ImageDraw
z=dict(np.load(here/'Q.npz'));start=int(z['start_frame'])
def add(scene,v,t,val):
 V,T,M=scene
 return np.vstack((V,v)),np.vstack((T,t+len(V))),np.hstack((M,val)).astype('f')
def tube(scene,a,b,r=.42,v=.21):
 d=unit(b-a);x=unit(np.cross(d,ez));y=unit(np.cross(d,x))
 ring=np.arange(12)*np.pi/6
 vs=np.stack([center+r*(np.cos(ring[:,None])*x+np.sin(ring[:,None])*y) for center in (a,b)])
 faces=[]
 for i in range(12):
  j=(i+1)%12;faces.extend([[i,j,i+12],[j,j+12,i+12]])
 return add(scene,vs.reshape((-1,3)),np.array(faces),np.full(24,v))
def stage(i,hide=()):
 f=i+start
 demo.z['q'][f]=z['q'][i];demo.z['loc'][f]=z['loc'][i]
 demo.rig['verts']=rig['verts']-(1-z['seat'][i])*rig['seat_delta']
 if 'press' in z:demo.press[f]=z['press'][i]
 scene=demo.body(f)
 if hide:
  parts=demo.pr['part']
  tri=scene[1]
  a=len(rig['verts'])
  keep=(tri[:,0]<a)|(~np.isin(parts[np.maximum(tri[:,0].astype(int)-a,0)],hide))
  scene=(scene[0],tri[keep],scene[2])
 scene=tube(scene,base,clip,.42,.10)
 scene=tube(scene,base,base-np.array([0,0,15.]),.71,.12)
 scene=tube(scene,clip-fixed[:3,2]*.84,clip+fixed[:3,2]*.84,1.43,.36)
 return add(scene,transform(z['mic'][i],prop['verts']),prop['tris'],prop['value'])
def board(items,name,w=570,h=425,nx=3,ss=1):
 im=Image.new('L',(w*nx,h*((len(items)+nx-1)//nx)),255)
 for k,(sec,cam,look,width,hide) in enumerate(items):
  i=round(sec*60)-start
  A=demo.shot(stage(i,hide),cam,look,width,px=w,py=h,ss=ss)
  d=ImageDraw.Draw(A);d.rectangle((4,4,118,24),fill=17)
  d.text((9,8),f'{(i+start)/60:7.3f}   {i+start:05d}',fill=250)
  im.paste(A,(w*(k%nx),h*(k//nx)))
 im.save(here/(name+'.png'))
all_times=[248.50,248.75,249.0,249.18,249.36,249.60,249.88,250.10,250.30,250.55,250.82,251.05]
full=[(t,(-189,11,90),(3,21,79),246,()) for t in all_times]
hand=[(t,(-58,-14,114),(-8,14,99),58,(2,4)) for t in [248.50,248.67,248.83,248.98,249.067,249.18,249.33,249.48,249.65]]
front=[(t,(47,-204,113),(9,24,79),249,(0,2,3,4,*range(21,109))) for t in all_times]
face=[(t,(-61,-55,125),(-1,19,104),72,(2,4)) for t in [248.48,248.76,248.97,249.18,249.35,249.62]]
if __name__=='__main__':
 for k in sys.argv[1:] or ['hand','full','front']:
  board(globals()[k],k)
