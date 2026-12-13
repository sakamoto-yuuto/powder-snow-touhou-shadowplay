"""Numerical verification of the two motion studies and the optional viewpoint estimates."""
from release_camera import P,TAGS,sample,log
from PIL import Image
from build import rig,decode,proxy,norm
import os,numpy as np,json
# Perceptually distinct holds chosen from the supplied 30 Hz performance.
# Fine cloth and particle changes are intentionally omitted.
HOLD={
 'medal_memory': [0,4,12,22,32,40,46,52,56,62],
 'medal_throw':[0,8,16,24,30,38,46,50,58,66,70,76,80,88,94,118,124,130,138,148],
}
def verify():
    log(f'PID {os.getpid()} python verify_medal.py > verify_medal.log 复核双机位、抽帧相位及近景手臂。')
    pts=np.loadtxt(P/'medal'/'pts.csv',delimiter=',',skiprows=1)[:,0]
    assert len(pts)==235 and np.max(abs(pts-(438+np.arange(235)/30)))<.0005
    holds={}
    with np.load(P/'medal'/'cameras.npz') as cameras:
        for slug in TAGS:
            with np.load(P/'clips'/(slug+'.npz')) as a:
                adult=slug=='medal_throw'
                start=float(a['reference_start_s']);i=int(a['release_frame']);tail=168 if adult else 64
                assert a['source']=='111_33' and np.all(np.diff(a['source_time_s'])>0)
                assert np.max(abs(a['source_window']-a['source_time_s'][[0,-1]]))<1e-6
                table=np.arange(tail)
                chosen=np.array(HOLD[slug])[np.searchsorted(HOLD[slug],table,side='right')-1]
                assert chosen[i]==i and chosen[-1]==HOLD[slug][-1]
                idx=round((start-438)*30)+np.array(HOLD[slug])//2
                assert np.max(abs(start+np.array(HOLD[slug])/60-pts[idx]))<.0005
                holds[slug]=dict(reference_start_s=start,stop_before_frame=tail,reference_hold_pts_s=pts[idx].tolist(),key_frames=HOLD[slug],sample_at_60_hz=chosen.tolist())
                for tag in 'YR':
                    c,p=sample(slug,tag)
                    prefix=slug+'_'+tag+'_'
                    for k,v in c.items():
                        assert np.isfinite(v).all() and np.allclose(v,cameras[prefix+k],atol=1.e-6)
                    for k in ['palm.R','crown','toe.R','toe.L']:
                        assert np.allclose(p[k],cameras[prefix+k+'_uvz'],atol=1.e-6)
                    assert np.max(abs(np.linalg.det(np.stack([c['right'],c['up'],-c['forward']],axis=2))-1))<1.e-6
                    assert np.min([j[:,2].min() for j in p.values()])>7.
                    if adult:
                        u,v,z=p['palm.R'][i]
                        assert .32<u<.46 and .42<v<.58 and 12<z<21
                    g=rig(tag);q=a[tag].astype(float);loc=a[tag+'_loc'].astype(float)
                    h,m=decode(g,q,loc)
                    span=norm((h['foot.R']-h['foot.L'])[:,:2])
                    wrist=np.degrees(2*np.arccos(np.clip(abs(q[:,g.names.index('hand.R'),0]),-1,1)))
                    assert np.max(wrist)<75.
                    stakes=[24,48,95,168] if adult else [0,10,48,57,77,86]
                    assert np.max(np.abs(a[tag+'_sole_cm'][stakes,1]))<.001
                    if not adult:assert span[i]>52.
                    print('step width at release',round(span[i],3),'wrist flexion peak',round(wrist.max(),3),'grounded landmarks',len(stakes))
    for k in ['proof/medal_camera.png']+[f'medal/grid_{x:02d}.jpg' for x in range(10)]:
        with Image.open(P/k) as img:img.verify()
    (P/'medal'/'holds.json').write_text(json.dumps(holds,indent=2),encoding='utf8')
    log('235帧采样、30个关键姿势、4份镜位全数组、腕角、脚跟和11张画面校验通过。medal/holds.json 已写入。')
if __name__=='__main__':verify()
