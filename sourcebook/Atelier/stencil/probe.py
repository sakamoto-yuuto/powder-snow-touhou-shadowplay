import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
from collections import Counter
sc,mods=scene()
dg=mode(mods,False)
info={}
for ob,sub in mods.items():
    me=ob.evaluated_get(dg).data
    width=array(me.polygons,'loop_total')
    counts=np.bincount(array(me.loops,'edge_index'),minlength=len(me.edges))
    info[ob.name]=dict(cage=len(me.vertices),edges=len(me.edges),faces=len(me.polygons),
                       min=int(width.min()),bound=int((counts!=2).sum()),hash=signature(me,sub),
                       mods=[m.type for m in ob.modifiers if m.show_viewport or m==sub],
                       crease=[a.name for a in me.attributes if a.name.startswith('crease')],
                       cfg=settings(sub))
dg=mode(mods,True)
for ob in mods:
    data=info[ob.name]
    me=ob.evaluated_get(dg).data
    data['vertices']=len(me.vertices)
    assert data['vertices']==data['cage']+data['edges']+data['faces']
(HERE/'inventory.json').write_text(json.dumps(info,ensure_ascii=False,indent=1),encoding='utf8')
for key in ('mods','min','crease','cfg'):
    log(key,Counter(str(x[key]) for x in info.values()))
log('distinct',len(set(x['hash'] for x in info.values())),'boundary',sum(x['bound']>0 for x in info.values()),
    'total',sum(x['vertices'] for x in info.values()),'cage',sum(x['cage'] for x in info.values()))
