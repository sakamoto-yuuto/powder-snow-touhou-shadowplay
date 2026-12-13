import sys,pathlib,bpy,math
base=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'src'))
import stage as s, edition as ed
s.setup()
ed.sc=s.scene
tag=sys.argv[sys.argv.index('--')+1]
ed.grad()
ed.a=s.model('Y',('face','body','hair')+ (('dress',) if 'dress' in sys.argv else ()))
ed.b=s.model('R',('face','body','hair')+ (('dress',) if 'dress' in sys.argv else ()))
def view(name,angles,sep,ctr,width,dims,samples=7,elev=0):
 ed.spin(angles,sep,True)
 s.shot(ctr,0,width,dims,elev)
 s.render('Tests/focus/'+tag+'-'+name+'.png',samples)
view('front',(0,0),14,(0,0,149.8),54,(1680,1080))
view('three',(35,-35),16,(0,0,148.34),61,(1586,906))
view('side',(90,-90),16.2,(4,0,147),72,(1560,882))
view('eyes',(0,0),12,(-12,-6.3,147.65),15.45,(1260,568),10,6.0)
if 'dress' in sys.argv:
 view('attire',(18,-18),23,(0,0,122.8),99,(1650,1020))
 view('sideWear',(90,-90),24,(0,0,122),93,(1488,1068))
