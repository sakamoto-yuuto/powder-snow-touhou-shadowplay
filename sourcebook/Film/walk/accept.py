from pathlib import Path
from datetime import datetime
import json,hashlib,os
from shutil import copyfile
P=Path(__file__).resolve().parent
def log(t):
    with (P/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.now().astimezone().isoformat()+' '+t+'\n')
    print(t,flush=True)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def export():
    t=P/'trial'
    r=json.loads((t/'checks.json').read_text())
    assert r['rig']==sha(P.parent/'male'/'T.rest.npz')
    assert r['mesh']==sha(P.parent/'male'/'T.npz')
    assert set(r['assets'])=={'intro','throw','lane','idle','snow'}
    for slug,data in r['assets'].items():
        assert sha(t/(slug+'.npz'))==data['sha256']
        if slug=='throw':assert data['nearest_surface_cm']>7 and data['hand_coverage_76']>.20
        else:assert data['pocket_finger_pixel_max']==0
    assert '104226' in (P/'blender_probe.log').read_text(encoding='utf-8-sig')
    for n in ['cameras.npz','checks.json']+[s+'.npz' for s in r['assets']]:
        src=t/n;dst=P/n;stage=P/(n+'.pending')
        copyfile(src,stage)
        assert sha(src)==sha(stage)
        os.replace(stage,dst)
        assert sha(dst)==sha(src)
    steps={k:v['steps'] for k,v in r['assets'].items()}
    (P/'footprints.json').write_text(json.dumps(steps,indent=2),encoding='utf8')
    log('五段与镜头已复制至 walk/ 根目录，哈希逐一核对，checks.json、footprints.json 可读，全量验证通过。')
if __name__=='__main__':export()
