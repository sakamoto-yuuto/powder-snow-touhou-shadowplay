"""Focus on the close second turn and the existing Yuki main back-lock clearance."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
sys.dont_write_bytecode=True
from motion import *
if __name__=='__main__':
    tag,sizes,frames=sys.argv[sys.argv.index('--')+1:]
    stage()
    obs=actor('Y')
    report=dict(source=hashlib.sha256((HERE/'__init__.py').read_bytes()).hexdigest(),rows=[])
    if ':' in frames:
        a,b,c=map(int,frames.split(':'))
        ts=range(a,b+1,c)
    else:
        ts=list(map(int,frames.split(',')))
    for f in ts:
        bpy.context.scene.frame_set(f)
        for h in map(float,sizes.split(',')):
            yoke.attach('Y',obs,h)
            dg=refresh()
            ref=refmap('Y',dg)
            x=Piece(bpy.data.objects['Y.Port.Yoke'],dg,ref)
            y=Piece(bpy.data.objects['Y.Tsumugi.Cascade'],dg,ref)
            lo=np.array([-15.,1.,115.])
            hi=np.array([15.,13.,139.])
            a=x.clip(lo,hi)
            b=y.clip(lo,hi)
            q=bvh(y.p,b)
            hit=bvh(x.p,a).overlap(q)
            record={'frame':f,'height':h,'pairs':len(hit)}
            if hit:
                p=x.p[a[[i for i,j in hit]]]
                record['min']=p.min((0,1)).round(3).tolist()
                record['max']=p.max((0,1)).round(3).tolist()
            idx=np.unique(a)
            g=min([q.find_nearest(v,1.0)[3] for v in x.p[idx] if v[1]>3.5 and 118.<v[2]<137. and q.find_nearest(v,1.0)[0] is not None],default=1.)
            record['gap']=g
            report['rows'].append(record)
            if hit or g<.21:print(str(record),flush=True)
        if len(report['rows'])%10==0:(HERE/(tag+'.json')).write_text(json.dumps(report,indent=1))
    (HERE/(tag+'.json')).write_text(json.dumps(report,indent=1))
