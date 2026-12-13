"""Bake modified local joints only. The footwork, placement and face stay live."""
from score import *
import hashlib
def raw_singer():
    # During a rebake the integrated performer would otherwise overwrite the
    # generated joints with the previous take. Only remove our own local hook,
    # in memory, in this offline process. Leave the real source files untouched.
    import inspect,ast
    source=inspect.getsource(cast.sing)
    if 'gesture/finale/duet' not in source:
        return
    tree=ast.parse(source)
    body=tree.body[0].body
    hooks=[s for s in body if isinstance(s,ast.If) and 'gesture/finale/duet' in ast.unparse(s)]
    if len(hooks)!=1 or hooks[0].orelse:
        raise RuntimeError('Inspect the new cast.sing() before rebaking the finale.')
    body.remove(hooks[0])
    local={}
    exec(compile(tree,'<unbaked performance>','exec'),vars(cast),local)
    cast.sing=local['sing']
def build():
    raw_singer()
    log('python -B gesture/finale/bake.py，CPU 1，开始烘焙。')
    frames=np.arange(F0,F1)
    # 2–5 spine/look, clavicle through wrist bilaterally, left-hand digits.
    # Both right-hand grips, both roots and all clothing stay on the original takes.
    bone=np.r_[2:10,13:17,27:42].astype('i4')
    music=frames/60
    envelope=np.array([gate(t,366.5,366.97,375.36,(F1-1)/60) for t in music])
    edge=np.flatnonzero(envelope<1.)
    before={}
    for i in edge:
        for w in 'YR':
            before[i,w]=cast.sing(music[i],w).q()[bone]
    log('已取基线首尾 '+str(len(edge))+' 帧。准备合入独立动作。')
    make()
    q=np.empty((len(frames),2,len(bone),4),'f4')
    for j,w in enumerate('YR'):
        for i,t in enumerate(music):
            p=cast.sing(t,w)
            v=p.q()[bone]
            if envelope[i]<1:
                v=qmix(before[i,w],v,envelope[i])
            if i:
                v[(q[i-1,j]*v).sum(axis=1)<0]*=-1
            q[i,j]=v
        log('已烘焙 '+w+' '+str(len(frames))+' 帧。')
    assert np.isfinite(q).all()
    assert np.max(np.abs(np.linalg.norm(q,axis=-1)-1.))<1e-5
    assert ((q[1:]*q[:-1]).sum(axis=-1)>.98).all()
    for j,w in enumerate('YR'):
        for i in [0,len(frames)-1]:
            assert np.abs((q[i,j]*before[i,w]).sum(1)).min()>.999999
    out=DIR/'duet.npz'
    if '--verify' in sys.argv:
        with np.load(out) as saved:
            assert np.array_equal(saved['q'],q)
            assert np.array_equal(saved['bone'],bone)
        log('已重新解算并逐数值匹配全部四元数，未覆盖已接入的原包。')
    else:
        np.savez_compressed(out,q=q,bone=bone,start=F0,stop=F1,fps=60,actors='YR')
    msg=f'{out} {q.shape} sha256 {hashlib.sha256(out.read_bytes()).hexdigest()}'
    log(msg+'。无后台。下一步运行 motion_test.py --mode patch --collision。')
    print(msg)
if __name__=='__main__':build()
