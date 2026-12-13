"""Measure disjoint 3D performances on the production skinned meshes and independent GPU layers."""
from scorehands import *
from scenes import read,show,duets
from gpu import GPU
from scipy.spatial import cKDTree
from scipy.ndimage import label
from hashlib import sha256
from snowtype import BOXES,LINES,draw
import skia as sk
from PIL import Image
def stat(xs,d=2):
    return [round(float(min(xs)),d),round(float(max(xs)),d)]
def maxrot(q):
    q=q.astype(float)
    q=q/np.linalg.norm(q,axis=-1,keepdims=True)
    return round(float(np.degrees(2*np.arccos(np.clip(abs((q[:-1]*q[1:]).sum(2)),0,1))).max()),3)
def wrist(q,s):
    m=rots(q[:,9 if s==1 else 16])
    return stat(np.degrees(np.arccos(np.clip(m[:,1,1],-1,1))))
def tiles(g,p,m):
    g.begin();g.draw(p,m);g.end('actor')
    a=np.frombuffer(g.target('actor')[1].read(components=4,alignment=1),'u1').reshape(g.h,g.w,4)
    return a[::-1,:,3]>127
def metrics(n,g,full=False):
    w,h=g.w,g.h
    z=read('gesture/'+n)
    cue=byname[n]
    path=here/(n+'.npz')
    with np.load(here.parent/(n+'.npz')) as old:
        assert old.files==list(z)
        for k in z:
            assert z[k].dtype==old[k].dtype and z[k].shape==old[k].shape,k
            if k in ['who','start_frame']:assert z[k]==old[k]
            else: assert np.isfinite(z[k]).all()
    pair='tq' in z
    sign=[(1,''),(-1,'t')] if pair else [(1,'')]
    f0=int(z['start_frame'])
    assert len(z['q'])==cue.duration and f0==cue.start
    out=dict(start=f0,duration=cue.duration,sha256=sha256(path.read_bytes()).hexdigest())
    ink_overlap=[];raw_boxes=[];pixels=np.zeros((h,w,4),'u1')
    canvas=sk.Canvas(pixels,colorType=sk.ColorType.kRGBA_8888_ColorType)
    canvas.scale(w/1920,h/1080)
    errors=[];bounds=[];overlap=[];inter=[];gap=[];touch=[];expanded=[];anch=[];visible=[]
    tracks={a:[] for _,a in sign}
    tipgap=[];top=[];bottom=[];contact=[];relax=[];speed=[];wrists=[]
    for s,key in sign:
        q=z[key+'q']
        assert np.max(abs(np.linalg.norm(q,axis=2)-1))<1e-6
        out[key+'wrist_angle_deg']=wrist(q,s)
        out[key+'max_joint_step_deg']=maxrot(q)
    if n=='catch':out['right_wrist_deg']=wrist(z['q'],-1)
    for i in range(cue.duration):
        ts=(i+f0)/60
        masks=[]
        for s,key in sign:
            p=Pose(str(z['who']) if s==1 else 'T',z[key+'q'][i],z[key+'loc'][i])
            m=z[key+'cam'][i]
            sides=[1,-1] if n=='catch' else [s]
            uv=np.asarray([project(m,tip(p,side,k)) for side in sides for k in range(5)])*[1920,1080]
            tracks[key].append(uv)
            top.append(uv[:,1].min());bottom.append(uv[:,1].max())
            mask=tiles(g,p,m)
            masks.append(mask)
            yy,xx=np.where(mask)
            if not len(xx):errors.append([i,key,'empty']);continue
            bounds.append([xx.min(),yy.min(),xx.max(),yy.max()])
            cc,nc=label(mask,structure=np.ones((3,3)))
            csize=np.bincount(cc.ravel())[1:]
            islands=np.where(csize>=8)[0]+1
            if len(islands) not in ([1,2] if n=='catch' else [1]):errors.append([i,key,'islands',len(islands)])
            for c in islands:
                if not any(np.any(row==c) for row in (cc[-1],cc[:,0],cc[:,-1])):
                    anch.append([i,key,int(c),int(csize[c-1])])
            if n=='catch':
                vis=mask.copy()
                vis[round(.67*h):]=False
                visible.append(int(np.sum(vis)))
        mask=np.logical_or.reduce(masks)
        box=show.typography(n,ts)[3] or {}
        nums=[]
        for j,line in enumerate(LINES):
            if line['start']<=ts<line['end']:
                x0,y0,x1,y1=np.round(np.array(box.get(j,BOXES[j]))*[w/1920,h/1080,w/1920,h/1080]).astype(int)
                nums.append(int(mask[y0:y1,x0:x1].sum()))
        overlap.append(max(nums or [0]))
        canvas.clear(0);draw(canvas,ts,boxes=box)
        ink_overlap.append(int((mask & (pixels[:,:,3]>0)).sum()))
        if overlap[-1]>0:raw_boxes.append([i+f0,overlap[-1],int(pixels[:,:,3].max())])
        px=z['point'][i]*[w,h]
        if pair:
            a,b=masks
            inter.append(int((a&b).sum()))
            gap.append(int(np.where(b)[1].min()-np.where(a)[1].max()-1))
        if n in ['catch','rcarry','wish']:
            if ((n=='catch' and ts>=146.) or (n=='rcarry' and ts>=260.42) or (n=='wish' and 363.78<=ts<=365.35)):
                near=np.column_stack(np.where(mask))[:,::-1]
                expanded.append(float(np.linalg.norm(near-px,axis=1).min()*1920/w))
    b=np.array(bounds)
    q=z['point']*[1920,1080]
    speed=np.linalg.norm(np.diff(q,axis=0),axis=1)
    out.update(bounds=[int(b[:,0].min()),int(b[:,1].min()),int(b[:,2].max()),int(b[:,3].max())],
            letters=[max(ink_overlap),int(np.count_nonzero(ink_overlap))],raw_boxes=raw_boxes[:9],anchor_step_px=round(float(speed.max()),2),
            islands=[len(errors),errors[:3]],detached=[len(anch),anch[:3]],tips_y=stat(top+bottom))
    for key,path in tracks.items():
        dp=np.diff(path,axis=0)
        out[key+'max_tip_step_px']=round(float(np.linalg.norm(dp,axis=2).max()),2)
        out[key+'max_tip_accel_px']=round(float(np.linalg.norm(np.diff(dp,axis=0),axis=2).max()),2)
    if pair:
        out.update(layer_overlap=[max(inter),int(np.count_nonzero(inter))],horizontal_gap_at_preview=stat(gap,0))
    if expanded:out['flake_pad_dist_px']=stat(expanded)
    print(n,out,flush=True)
    log(f'{n} GPU {w}×{h} 逐帧 {cue.duration}，真实字迹被覆 {out["letters"]}，离散层 {len(errors)}，断腕 {len(anch)}，光点最大步进 {out["anchor_step_px"]}。下一步复查。')
    return out
def run(title,subset):
    g=GPU(480,270,1)
    report=dict(resolution=[g.w,g.h])
    for n in subset:report[n]=metrics(n,g)
    if {'fingers','drop'}<=set(subset):
        a=read('gesture/fingers');b=read('gesture/drop')
        seam={k:float(abs(a[k][-1]-b[k][0]).max()) for k in ['q','cam','tq','tcam','point']}
        seam['light_px']=float(np.linalg.norm((a['point'][-1]-b['point'][0])*[1920,1080]))
        report['seam']=seam
        print('seam',seam,flush=True)
    (here/(title+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    log(f'{title}.json 完成，离屏GPU已释放。下一步核查异常。')
if __name__=='__main__':
    start()
    run(sys.argv[1],sys.argv[2:] or names)
