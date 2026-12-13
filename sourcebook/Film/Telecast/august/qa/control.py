"""F-absolute motion and shuffled rendering audit."""
import sys,os,hashlib,json,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'look'),str(HERE.parent)]
from wind import note, pose_stream
from core import camera,V,at,Rz,mat
from race import run
from august import dress,guide
from august.tailor import cap,trim_vertices,trim_faces
import gpu

def az(v):
    return np.degrees(np.unwrap(np.arctan2(-v[:,0],v[:,1])))

def audit():
    t,s=pose_stream()
    xyz=np.stack([guide(a)[:,:,:,] for a in t])[:,:,:,0]
    body=s[:,3]
    world=np.einsum('nij,nakj->naki',body[:,:3,:3],xyz)+body[:,None,None,:3,3]
    l=np.linalg.norm(np.diff(world,axis=2),axis=3).sum(2)
    lengths=l.min(0),l.max(0)
    assert np.max(lengths[1]-lengths[0])<.06
    tail=world[:,:,-1]
    vmax=float(np.linalg.norm(np.diff(tail,axis=0),axis=2).max())
    amax=float(np.linalg.norm(np.diff(tail,n=2,axis=0),axis=2).max())
    head=az(s[:,5,:3,1])
    tips=az(world[:,4,-1]-s[:,5,:3]@[0.,0.,100.,1.])
    pivots=[]
    for start,end,sign in [(435.26,436.27,1),(437.43,438.51,-1),(439.1,440.01,1)]:
        ix=np.where((t>=start)&(t<=end))[0]
        def cross(series):
            h=series[ix]*sign
            j=np.flatnonzero(h>=90*sign)[0]
            return float(np.interp(90*sign,h[j-1:j+1],t[ix[j-1:j+1]]))
        h,x=cross(head),cross(tips)
        assert .08<x-h<.46
        pivots.append(dict(head90_s=h,tail90_s=x,lag_s=x-h,direction=sign))
    tip_x=[float(x) for x in (xyz[:,4,-1,0].min(),xyz[:,4,-1,0].max())]
    note(f'三次头部/发梢过90度的时间差为 {[round(p["lag_s"],3) for p in pivots]} s；发束长度最大变化 {(lengths[1]-lengths[0]).max():.4f}cm。下步乱序显卡调用测试。')
    return dict(frames=len(t),times=[float(t[0]),float(t[-1])],length_range_cm=np.column_stack(lengths).tolist(),tip_max_cm_per_frame=vmax,tip_max_second_difference=amax,pivots=pivots,tip_x_range_chest_cm=tip_x)

def render():
    g=gpu.GPU(544,306,4)
    hashes={}
    times=[433.821,435.65,436.263,438.221,439.5,442.15,445.27,446.21]
    samples=0
    for n in (list(range(len(times))),[7,1,5,4,2,3,6,0]):
        for i in n:
            t=times[i]
            for role in 'GB':
                p=run(t,role)
                # Include a non-identity external placement and a mirror camera.
                p.world=mat(Rz(8.4),(2.,-.77,1.16))
                cam=camera(at(p.world,p.pt(3,[0,0,75.])),[0,74,-43,180][i%4],-8.,193.)
                pr=[v.copy() for v in (p.l,p.B,p.skin,p.world)]
                original=[p.jaw,p.smile,p.round]
                for mirror in (1,-1,1):
                    g.begin()
                    draw=cam.copy()
                    draw[0]*=mirror
                    dress(g,p,draw,t)
                    pixels=g.end('test').read()
                    key=f'{role}-{t:.4f}-{mirror}'
                    digest=hashlib.sha256(pixels).hexdigest()
                    if key in hashes:assert hashes[key]==digest,key
                    else:hashes[key]=digest
                    assert max(pixels[3::4])>0
                    samples+=1
                for k,v in enumerate((p.l,p.B,p.skin,p.world)):assert np.array_equal(v,pr[k])
                assert [p.jaw,p.smile,p.round]==original
    counts=dict(hair_vertices=len(trim_vertices(guide(times[0]))),hair_tris=len(trim_faces()[0]),hat_vertices=len(cap()['verts']),hat_tris=len(cap()['tris']))
    note(f"正反序、镜像与常规相机 {samples} 次实拍，{len(hashes)} 组重复 SHA256 一致，p.l、B、skin、world 及表情保持不变。下步封存数据。")
    return dict(renderer=g.ctx.info['GL_RENDERER'],draws=samples,frozen=True,hashes=hashes,**counts)

if __name__=='__main__':
    note(f'PID{os.getpid()} python -B qa/control.py，qa/control.log。动作及调用确定性校核。')
    result=dict(motion=audit(),camera=render())
    result['files']={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('__init__.py','tailor.py','wind.npz','../race/G-check.npz','../race/B-check.npz')}
    (HERE/'qa/control.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    note('qa/control.json 已完成。即将退出。')
