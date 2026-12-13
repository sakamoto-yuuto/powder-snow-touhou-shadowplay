"""End-to-end optional live FK installation, both direct and original-weight modes."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from motion import *
import solo
from views import frame,layer,png

if __name__=='__main__':
    tag,roles,kind=sys.argv[sys.argv.index('--')+1:]
    direct=kind=='basis'
    result={}
    for role in roles:
        obs=setup(role,direct)
        testbands(role,obs)
        rig=bpy.data.objects[role+'.Orchestra']
        report={}
        row=[]
        for t in (0.,.21,.39,.5,.72,1.):
            solo.perform(rig,t)
            dg=refresh()
            ref=refmap(role,dg)
            checks={}
            for o,_ in yoke._targets(role,obs):
                if '.Port.Yoke' in o.name or '.Puff.' in o.name:
                    x=Piece(o,dg,ref)
                    checks[o.name]=selftest(x)
            report[str(t)]=checks
            print(role,kind,t,checks,flush=True)
            if t in (0.,.5):
                pieces=layer(obs,dg,ref)
                row.append(np.vstack([frame([pieces],a) for a in (0,47 if role=='Y' else -47,90)]))
        png(HERE/f'{tag}-{role}.png',np.hstack(row))
        result[role]=report
    (HERE/(tag+'.json')).write_text(json.dumps(result,indent=1))
    assert not any(n for r in result.values()for row in r.values()for n in row.values())
