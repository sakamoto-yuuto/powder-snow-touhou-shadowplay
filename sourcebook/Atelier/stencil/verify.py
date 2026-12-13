"""Compare the stored native row/column ordering with fresh TrialStage animation poses."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
from read import load

args=sys.argv[sys.argv.index('--')+1:]
tag=args.pop(0)
assert tag.isalnum()
frames=list(map(int,args)) if args else [1,458,1284,2111,2775,3890,4566,5240,6120]
source=json.loads((HERE/'manifest.json').read_bytes())
entries=source['objects']
sc,mods=scene()
assert set(entries)=={o.name for o in mods}
checks=('double','direct','offset')
compiled={}
report=dict(blender=bpy.app.version_string,frames=frames,objects={},results=[])
def snapshot():
    (HERE/(tag+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False),encoding='utf8')
def signature_output(me):
    key=hashlib.sha256(array(me.loops,'vertex_index').tobytes())
    key.update(array(me.polygons,'loop_total').tobytes())
    return key.hexdigest()
def calc(x,p,i,w):
    # Double reference reduction. The two other branches emulate serial fp32,
    # with explicit multiply then add instead of fused multiply-add.
    v=x[i]
    yield np.add.reduceat(v.astype('f8')*w[:,None],p[:-1],axis=0)
    r=np.repeat(np.arange(len(p)-1,dtype='i4'),np.diff(p))
    def accumulate(parts):
        z=np.zeros((len(p)-1,3),dtype='f4')
        for k in range(3):np.add.at(z[:,k],r,parts[:,k])
        return z
    yield accumulate(v*w[:,None])
    anchor=v[p[:-1]]
    yield anchor+accumulate((v-anchor[r])*w[:,None])
def errors(estimate,actual):
    dx=estimate.astype('f8')-actual
    d2=np.einsum('ij,ij->i',dx,dx)
    k=int(d2.argmax())
    return dict(max=float(np.sqrt(d2[k])),rms=float(np.sqrt(d2.mean())),worst_row=k,
                count=len(d2),component=float(abs(dx).max()))
def combine(rows):
    peak=max(rows,key=lambda r:r['max'])
    n=sum(s['count'] for s in rows)
    return dict(count=n,max=peak['max'],rms=(sum(s['rms']**2*s['count'] for s in rows)/n)**.5,
                worst_row=peak['worst_row'],worst_name=peak['name'],worst_frame=peak['frame'],
                component=max(s['component'] for s in rows))
cages={}
dg=mode(mods,False)
for t in frames:
    sc.frame_set(t)
    per_frame={}
    for ob,mod in mods.items():
        name=ob.name
        me=ob.evaluated_get(dg).data
        rec=entries[name]
        assert len(me.vertices)==rec['ncols']
        assert signature(me,mod)==rec['signature'],(name,'topology changed',t)
        per_frame[name]=points(me)
    cages[t]=per_frame
    log('cages',t)
dg=mode(mods,True)
for t in frames:
    tick=time.perf_counter()
    sc.frame_set(t)
    for ob in mods:
        name=ob.name
        key=entries[name]['signature']
        if key not in compiled:compiled[key]=load(name)
        p,i,w=compiled[key]
        mesh=ob.evaluated_get(dg).data
        target=points(mesh)
        assert len(target)==len(p)-1
        rec=report['objects'].setdefault(name,dict(topology=signature_output(mesh),movement=0))
        if t!=frames[0] and signature_output(mesh)!=rec['topology']:
            raise ValueError(('native output changed',t,name))
        x=cages[t][name]
        rec['movement']=max(rec['movement'],float(np.linalg.norm(x-cages[frames[0]][name],axis=1).max()))
        row={'frame':t,'name':name}
        for k,guess in zip(checks,calc(x,p,i,w)):
            row[k]=errors(guess,target)
        report['results'].append(row)
    frame_rows=report['results'][-len(mods):]
    stats={k:combine([dict(name=r['name'],frame=t,**r[k]) for r in frame_rows]) for k in checks}
    log('frame',t,round(time.perf_counter()-tick,2),[(k,round(v['max'],8),round(v['rms'],8),v['worst_name']) for k,v in stats.items()])
    snapshot()
report['summary']={k:combine([dict(name=r['name'],frame=r['frame'],**r[k]) for r in report['results']]) for k in checks}
report['failures']={k:[(r['name'],r['frame']) for r in report['results']
                        if not (r[k]['max']<.0003 or r[k]['rms']<.0001)] for k in checks}
log('moved',sum(v['movement']>1e-4 for v in report['objects'].values()))
log('summary',report['summary'])
log('failures',report['failures'])
snapshot()
assert not any(report['failures'].values())
