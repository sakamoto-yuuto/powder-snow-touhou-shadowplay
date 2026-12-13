"""Bake a real medallion clip through the normal importer. Retain metrics only."""
import io,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bake import build,dump,record,filename
from tracks import *

def run(which):
    if not which.isalnum():raise ValueError('Choose an acting clip by name, e.g. try6')
    p=ROOT/'medallion'/'acting'/(which+'.npz')
    data=io.BytesIO(p.read_bytes())
    report={'clip':str(p),'sha256':hashlib.sha256(data.getbuffer()).hexdigest(),'checks':{}}
    base=filename('check')
    base.mkdir(exist_ok=True)
    record(f'只读核对童年动作 {p}，SHA256 {report["sha256"]}，内存适配，临时工程限定于 {base}。')
    with np.load(data,allow_pickle=False) as z, tempfile.TemporaryDirectory(dir=base,prefix='costumes-') as tmp:
        assert int(z['fps'])==FPS
        for t in 'GB':
            motion=io.BytesIO()
            q=z[t.lower()]
            loc=z[t.lower()+'_loc']
            f=np.arange(len(q),dtype='i4')+int(z['start_frame'])
            world=np.tile(np.eye(4,dtype='f4'),(len(f),1,1))
            np.savez(motion,**{t+'_'+k:v for k,v in zip(('q','l','f','world','mic'),(q,loc,f,world,np.zeros_like(world)))})
            digest=hashlib.sha256(motion.getbuffer()).hexdigest()
            motion.seek(0)
            row=build(t,Path(tmp),motion,digest)
            report['checks'][t]={k:row[k] for k in ('frames','visible','bones','mesh_count','vertices','keys','dense','assets','check')}
    out=base/('couture-'+which+'.json')
    dump(out,report)
    record(f'两人动作片段 {which} 回读通过，临时工程已删除，报告 {out}。')

if __name__=='__main__':run(sys.argv[-1])
