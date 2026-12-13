"""F78 joint cross-sections on the animated control cage, before Subdivision."""
import os,sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mic import *

log(('thickness PID',os.getpid(),ver))
bpy.ops.wm.open_mainfile(filepath=str(base/(ver+'.blend')),load_ui=False,use_scripts=False)
sc=bpy.context.scene
sc.frame_set(78)
rig=sc.objects['Y.Fingers.L']
hand=sc.objects['Y.Hand.L']
hand.modifiers['Silhouette'].show_viewport=False
keys=list(hand.data.shape_keys.key_blocks)[1:]
rest=project(np.array([v.co for v in hand.data.vertices]))
current=range_points(hand)
assert len(rest)==len(current) and len(keys)==10
values={k.name:float(k.value) for k in keys}
assert max(values.values())>.8
for key in keys:key.mute=True
hand.data.update()
plain=range_points(hand)
measures={}
for i,name in enumerate(D):
    for j,c in enumerate(np.cumsum(lengths[i][:2])):
        s=bases[i]+c
        ring=np.flatnonzero((abs(rest[:,0]-s)<1.e-4)&(abs(rest[:,1]-centers[i])<.80))
        assert len(ring)==16,(i,j,len(ring))
        a,b=ring[2],ring[10]
        mm=[float(10*np.linalg.norm(p[a]-p[b])) for p in (rest,plain,current)]
        measures[name+'.'+('PIP' if j==0 else 'DIP')]=dict(mm=mm,linear=mm[1]/mm[0],corrected=mm[2]/mm[0])
log(measures)
assert min(q['linear'] for q in measures.values())<.85
assert min(q['corrected'] for q in measures.values())>.94
assert all(q['linear']<=q['corrected']+.0001 for q in measures.values())
out=dict(units='mm',channels=['rest','LBS','LBS+shape'],values=values,joints=measures)
(base/'thickness.json').write_text(json.dumps(out,indent=2),encoding='utf8')
log('PASS')
