"""Quick paired likeness study from live geometry. Does not save or overwrite the delivery scene."""
from pathlib import Path
import bpy,sys
home=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(home/'src'))
import stage as s, edition as ed
args=sys.argv[sys.argv.index('--')+1:]
tag=args[0]
ed.init()
s.scene.cycles.adaptive_threshold=.018
s.scene.render.image_settings.file_format='JPEG'
s.scene.render.image_settings.quality=98
def shot(file,angles,sep,ctr,w,dims,samples=10,elev=0):
 if len(args)>1 and file not in args[1:]:return
 ed.spin(angles,sep,True)
 s.shot(ctr,0,w,dims,elev=elev)
 s.render('Tests/likeness/'+tag+'-'+file+'.jpg',samples)
shot('front',[0,0],12.7,(0,0,148.62),50.3,(1544,1032))
shot('three',[35,-35],15.4,(0,0,148.42),60,(1500,960))
shot('side',[90,-90],16,(3,0,146.3),72,(1710,988))
for person,x,z in [('Y',-18,148.53),('R',18,148.71)]:
 shot(person,[0,0],18,(x,-6.4,z),16.4,(1320,600),12,6)
shot('other',[-61,61],15,(0,0,148.3),62,(1612,1014),10,-5.0)
