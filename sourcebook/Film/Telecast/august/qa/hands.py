"""Compare hand coverage before / after the accessories in TV's own camera."""
import sys,os,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'look'),str(HERE.parent)]
from wind import note
from race import run
from august import dress
from tvhill import shoot
from core import load,actors
import gpu
def audit(g,role):
    # Temporary tag IDs only, no changes to skinning, position or on-disk actors.
    d=load(actors[role]+'.npz')
    assert 'Hand.L.Skin' in d['mesh_names'][30] and 'Hand.R.Skin' in d['mesh_names'][36]
    d['mesh_parts'][25:31]=28
    d['mesh_parts'][31:37]=29
    g.model[role]=gpu.Mesh(g,role,d)
    del d
    lost=[]
    left=right=masked=total=0
    exposures=[0,0]
    frames=range(25885,26790)
    for k,f in enumerate(frames):
        t=f/60.
        c=shoot(t)
        p=run(t,role)
        masks=[]
        for added in (False,True):
            g.begin()
            if added:dress(g,p,c,t)
            else:g.draw(p,c,.8)
            pix=np.frombuffer(g.end('coverage').read(),'u1')[1::4]
            masks.append(pix)
        for i,idx in enumerate((28,29)):
            ident=int(np.rint(255*idx/32))
            before=masks[0]==ident
            count=int(before.sum())
            if not count:continue
            gone=int(np.count_nonzero(before&(masks[1]!=ident)))
            exposures[i]+=1
            total+=count
            masked+=gone
            if gone:lost.append([round(t,5),'L' if i==0 else 'R',count,gone,round(gone/count,5)])
        if k%150==0:print(role,f,total,masked,flush=True)
    assert total>0 and min(exposures)>100
    out=dict(frames=len(frames),frames_with_visible_hands=exposures,visible_px=total,hidden_px=masked,lost_fraction=masked/total,complete_loss=sum(x[2]==x[3] for x in lost),loss=lost)
    note(f'{role} 实镜 {len(frames)} 帧，原可见手部 {total} 像素，新增遮挡 {masked}，完全消失 {out["complete_loss"]} 次；下一步汇总。')
    return out
if __name__=='__main__':
    note(f'PID{os.getpid()} python -B qa/hands.py，qa/hands.log，独立内存标记手部。')
    g=gpu.GPU(512,288,1)
    report=dict(tvhill_sha256=hashlib.sha256((HERE.parents[1]/'look/tvhill.py').read_bytes()).hexdigest(),resolution=[512,288],start=25885,end_exclusive=26790)
    for role in 'GB': report[role]=audit(g,role)
    (HERE/'qa/hands.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    note('qa/hands.json 完成，即将退出。')
