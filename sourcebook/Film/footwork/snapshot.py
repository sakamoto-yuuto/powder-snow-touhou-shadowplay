"""Snapshot exactly one revision of sing() for all common frames; replay without external writes."""
from proof import *
import cast
import time
first=core.fnum(251.05)
def snapshot():
    started=time.perf_counter()
    inputs=['look/core.py','look/cast.py','look/mesh.vert','look/gpu.py','props/mic.npz','footwork/Y.npz','footwork/R.npz','grip/Y.npz','grip/R.npz','rig/Y.npz','rig/R.npz']
    hashes={k:digest(ROOT.parent/k) for k in inputs}
    note(f'PID {os.getpid()} python snapshot.py > snapshot.log，CPU 1，读取 cast.sing 全部同台帧，cast.py SHA256 {hashes["look/cast.py"]}。')
    for tag in 'YR':
        # Prioritize the main close encounters.
        frames=np.arange(first,N)
        frames=frames[np.argsort(abs(frames-315*60),kind='stable')]
        out=np.lib.format.open_memmap(ROOT/'trial'/(tag+'_sing.npy'),mode='w+',dtype='f4',shape=(N-first,59,3,4))
        aux=np.zeros((N-first,6),'f4')
        for k,f in enumerate(frames):
            p=cast.sing(float(T[f]),tag)
            out[f-first,:58]=(p.world@p.skin)[:,:3,:4]
            out[f-first,58]=(p.world@p.mic)[:3,:4]
            aux[f-first]=[*p.breeze,p.jaw,p.round,p.smile]
        np.save(ROOT/'trial'/(tag+'_aux.npy'),aux)
        out.flush()
        note(f'{tag} 完成 {len(out)} 个站唱全姿态帧（含话筒），累计 {time.perf_counter()-started:.2f}s，trial/{tag}_sing.npy。')
    hashes['inputs_still_current']=all(digest(ROOT.parent/k)==v for k,v in hashes.items())
    (ROOT/'trial'/'snapshot.json').write_text(json.dumps(hashes,indent=2))
    note(f'完整唱姿快照已保存在 trial/，输入未变 {hashes["inputs_still_current"]}。下一步逐个时段复查手、裙、头发等位置。')
if __name__=='__main__':snapshot()
