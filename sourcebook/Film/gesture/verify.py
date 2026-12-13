"""Read-only measurements on the production shader framebuffer."""
from make import *
from gpu import GPU
from scipy.ndimage import label
from hashlib import sha256
from snowtype import BOXES
samples={n:i for n,i in zip(names,[2,17,21,26,26,36])}
def maxnorm(v):return np.linalg.norm(v,axis=-1).max()
def envelope(q):
    q=q.astype(float)
    q=q/np.linalg.norm(q,axis=-1,keepdims=True)
    return float(np.degrees(2*np.arccos(np.clip(abs((q[:-1]*q[1:]).sum(2)),0,1))).max())
def audit(subset):
    w,h=480,270
    gpu=GPU(w,h,samples=1)
    stats={}
    for n in subset:
        path=here/(n+'.npz')
        z=dict(np.load(path,allow_pickle=False))
        cue=byname[n]
        pair=n in ('shared','fingers','drop')
        assert int(z['start_frame'])==cue.start
        assert z['point'].shape==(cue.duration,2) and np.logical_and(z['point']>=0,z['point']<=1).all()
        for key in ('','t') if pair else ('',):
            for suffix,shape in [('q',(58,4)),('loc',(3,)),('cam',(4,4))]:
                t=z[key+suffix]
                assert t.dtype==np.float32 and t.shape==(cue.duration,*shape) and np.isfinite(t).all()
            assert np.max(abs(np.linalg.norm(z[key+'q'],axis=2)-1))<1e-6
        xx=[];yy=[];bad=[];overlap=[];gaps=[];top=[];center=[];coverage=[];unanchored=[]
        x,y,x1,y1=np.array(BOXES[samples[n]])//4
        for k in range(cue.duration):
            gpu.begin()
            p=Pose(str(z['who']),z['q'][k],z['loc'][k])
            gpu.draw(p,z['cam'][k])
            if pair:gpu.draw(Pose('T',z['tq'][k],z['tloc'][k]),z['tcam'][k])
            gpu.end('actors')
            a=np.frombuffer(gpu.target('actors')[1].read(components=4,alignment=1),'u1').reshape(h,w,4)
            mask=a[::-1,:,3]>127
            iy,ix=np.where(mask)
            xx.extend((int(ix.min()),int(ix.max())))
            yy.extend((int(iy.min()),int(iy.max())))
            overlap.append(int(np.sum(mask[y:y1,x:x1])))
            top.append(int(iy.min()))
            coverage.append(len(ix)/(h*w))
            comp,count=label(mask,structure=np.ones((3,3)))
            sizes=np.bincount(comp.ravel())[1:]
            islands=int((sizes>=8).sum())
            if n=='catch':
                if islands not in (1,2):bad.append((k,islands))
            elif islands!=1+int(pair):bad.append((k,islands))
            for ci in np.where(sizes>=8)[0]+1:
                if not any(np.any(x==ci) for x in (comp[-1],comp[:,0],comp[:,-1])):unanchored.append([k,int(ci)])
            if pair:
                col=round(float(z['point'][k,0])*w)
                gaps.append(int(ix[ix>=col].min()-ix[ix<col].max()-1))
                center.append(int(np.sum(mask[round(float(z['point'][k,1])*h),col-1:col+1])))
        stat=dict(frames=cue.duration,start=cue.start,who=str(z['who']),sha256=sha256(path.read_bytes()).hexdigest(),
                  gpu=[w,h],bounds=[min(xx),min(yy),max(xx),max(yy)],coverage=[min(coverage),max(coverage)],
                  min_clearance_y_px=min(top),lyric_box=samples[n],lyric_overlap_px=max(overlap),
                  unusual_islands=bad[:10],unanchored=unanchored[:10],angle_per_frame_deg=envelope(z['q']),
                  biggest_point_step_px=float(maxnorm(np.diff(z['point'],axis=0)*[1920,1080])))
        if pair:
            stat.update(min_horizontal_gap_px=min(gaps),min_gap_frame=cue.start+gaps.index(min(gaps)),
                        t_angle_per_frame_deg=envelope(z['tq']), flare_occupied_frames=int(np.count_nonzero(center)))
        stats[n]=stat
        print(n,stat,flush=True)
        log(f'{n} 逐帧 GPU 检测完成。{cue.duration}帧，画面包围 {stat["bounds"]}，{len(bad)} 帧有额外离散物，歌词框最多重叠 {max(overlap)} 像素。下一步复核。')
    if 'fingers' in subset and 'drop' in subset:
        a=dict(np.load(here/'fingers.npz'));b=dict(np.load(here/'drop.npz'))
        stats['seam']={k:float(np.max(abs(a[k][-1]-b[k][0]))) for k in ('cam','tcam','point','q','tq')}
    filename='verification.json' if len(subset)==6 else 'check.json'
    (here/filename).write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':audit(sys.argv[1:] or names)
