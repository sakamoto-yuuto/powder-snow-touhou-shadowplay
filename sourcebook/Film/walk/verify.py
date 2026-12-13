from inspect_pose import *
from scipy.optimize import linprog
from PIL import Image
from pathlib import Path
import hashlib
def foot_audit(study):
    g=model();data=study.a
    feet=[];records=[];poses=[];shoe=[]
    for side,j in [('.L',12),('.R',19)]:
        sole=vertices('Rubber sole'+side)
        rot=study.m[:,j];a=study.h[:,j]
        pts=(sole-g.h['foot'+side])@tr(rot)+a[:,None,:]
        feet.append(pts[:,:,2].min(1))
        full=np.vstack([sole,vertices('Sneaker upper'+side)])
        shoe.append((full-g.h['foot'+side])@tr(rot)+a[:,None,:])
        tip=sole[sole[:,1]<-13].mean(0)
        heel=sole[sole[:,1]>3.].mean(0)
        offset=(tip+heel)/2.-g.h['foot'+side];offset[2]=-g.h['foot'+side][2]
        contact=rot@offset+a
        direction=unit((rot@(tip-heel))[:,:2])
        strict=np.array(feet[-1]<.25)
        for start,stop in support.runs(strict):
            if stop-start<6:continue
            n=min(stop-1,start+18)
            i=start+np.argmin(np.linalg.norm(rot[start:n+1,2,:2],axis=1))
            if stop-start>50:i=start+np.argmin(np.linalg.norm(rot[start:start+22,2,:2],axis=1))
            if abs(contact[i,2])>.75:continue
            records.append(dict(side=side[-1],strike_frame=start,release_exclusive=stop,flat_frame=int(i),
                global_s=round(float(data['start_s'])+start/60,4),sole_center_cm=contact[i].round(2).tolist(),forward_xy=direction[i].round(5).tolist(),starts_grounded=bool(start==0)))
    f=np.column_stack(feet)
    assert abs(f-data['sole_cm']).max()<1.e-4
    assert f.min()>-.0001 and f.min(1).max()<.001
    A,B=shoe
    sep=np.max(np.column_stack([(A.min(1)-B.max(1)),(B.min(1)-A.max(1))]),axis=1)
    # For broad phase overlaps solve the separating convex inequalities exactly.
    overlap=np.where(sep<0)[0]
    for i in overlap:
        axes=np.vstack([ConvexHull(A[i]).equations,ConvexHull(B[i]).equations])
        r=linprog([0,0,0,1],A_ub=np.column_stack([axes[:,:3],-np.ones(len(axes))]),b_ub=-axes[:,3],bounds=[(None,None)]*4,method='highs')
        assert r.success and r.fun>0.
    f0=data['sole_cm'];loaded=(f0[:-1]<.25)&(f0[1:]<.25)
    slip=data['sole_velocity_cm_s'][loaded]
    stats=dict(loaded_intervals=int(loaded.sum()),slip_cm_s_p50_p95_max=np.percentile(slip,[50,95,100]).round(5).tolist(),
        actual_min_z_cm=float(f.min()),actual_max_support_gap_cm=float(f.min(1).max()),paired_convex_tests=len(overlap))
    return stats,sorted(records,key=lambda s:s['strike_frame'])
def verify_data(slug):
    s=Study(slug)
    d=s.a
    g=model();q=d['q'];loc=d['loc']
    assert np.array_equal(d['bone_names'],g.names)
    assert int(d['fps'])==60 and q.shape==(len(loc),58,4)
    assert 0<=(len(q)-1)-60*float(d['duration_s'])+1.e-6<1.
    assert np.all(np.isfinite(q)) and np.all(np.isfinite(loc))
    assert np.min(dot(q[:-1],q[1:]))>0 and abs(norm(q)-1).max()<1.e-6
    assert np.all(loc[0,:2]==0)
    assert (np.diff(d['source_time_s'])>0).all()
    if slug=='idle':
        assert (loc[0]==loc[-1]).all() and (q[0]==q[-1]).all()
    if slug=='intro':
        assert d['sole_cm'][310,0]>.8 and d['sole_cm'][316,0]<.1
        assert yaw(s.m[:,5])[-1]>85. and yaw(s.m[:,3])[-1]>60.
    if slug=='throw':
        c=np.load(ROOT/'trial'/'cameras.npz')
        for k,v in c.items():assert np.array_equal(v,d[k[len('medal_throw_T_'):]])
        assert np.allclose(np.cross(d['right'],d['forward']),d['up'],atol=1.e-6)
        assert np.max(abs(d['palm.R_uvz'][76,:2]-[.397,.473]))<.01
        assert np.all(d['hold_index'][76:80]==76)
    foot,steps=foot_audit(s)
    assert foot['slip_cm_s_p50_p95_max'][1]<.5
    face={k:yaw(s.m[:,i]).round(2) for k,i in [('head',5),('chest',3),('hips',1)]}
    stats=dict(samples=len(q),source=str(d['source']),raw_range_s=d['source_time_s'][[0,-1]].round(4).tolist(),
        clip_range_s=[float(d['start_s']),round(float(d['start_s'])+float(d['duration_s']),4)],
        root_end_cm=loc[-1].astype(float).round(3).tolist(),facing_yaw_deg={k:v[[0,-1]].tolist() for k,v in face.items()},
        maximum_norm_error=float(abs(norm(q)-1).max()),foot=foot,steps=steps)
    note(f'{slug} 全数组 {len(q)} 帧通过，鞋真实接触 p95 {foot["slip_cm_s_p50_p95_max"][1]} cm/s，步态事件 {len(steps)}。')
    return s,stats
def proof(study,stats):
    n=len(study.h);throw=study.sl=='throw'
    w,h=(224,126) if throw else (103,152)
    cols=8 if throw else 16
    im=np.full((int(np.ceil(n/cols))*(h+15),cols*w,3),56,np.uint8)
    dist=10000.;near_frame=-1;fingers=[];palm=[]
    # Every sample passes through the actual skinned T mesh. Use the full depth
    # buffer for the close-up, and a fixed front check for pocket concealment.
    for j in range(n):
        mode='throw' if throw else 'three' if study.sl=='intro' else 'side' if study.sl=='lane' else 'above' if study.sl=='snow' else 'front'
        v=study.vertices(j)
        screen=study.project(j,v,2*w,2*h,mode)
        if throw and screen[:,2].min()<dist:
            dist=screen[:,2].min();near_frame=j
        z,l=depth(screen,w*2,h*2,throw)
        assert np.all(np.isfinite(z)) and np.any(z<999.)
        frame=np.full(z.shape,246,np.uint8);frame[z<999.]=22
        if throw:
            palm.append(round(float(((l>=170)&(l<=175)).mean()),5))
            far=cv2.dilate(z,np.ones((3,3),np.uint8))
            frame[(far-z>1.9)&(far<9000.)]=235
        else:
            # Rotate with the jacket for this visibility check.
            right=study.m[j,2]@X;forward=study.m[j,2]@Y;up=study.m[j,2]@Z
            a=v-study.h[j,2]
            crop=np.column_stack([158.+5.4*(a@right),115.-5.4*(a@up),250.+a@forward])
            z2,l2=depth(crop,316,230)
            fingers.append(int((((l2>=165)&(l2<=169))|((l2>=171)&(l2<=175))).sum()))
        u,y=w*(j%cols),(h+15)*(j//cols)
        im[y+15:y+15+h,u:u+w,:]=cv2.cvtColor(cv2.resize(frame,(w,h),interpolation=cv2.INTER_AREA),cv2.COLOR_GRAY2BGR)
        cv2.putText(im,str(j),(u+4,y+12),cv2.FONT_HERSHEY_SIMPLEX,.34,(226,233,239),1,cv2.LINE_AA)
        if (j+1)%200==0:note(f'{study.sl} {j+1}/{n} 逐帧轮廓和可见性检查已完成，仍在运行。')
    fname=ROOT/'proof'/('frames_'+study.sl+'.png')
    cv2.imwrite(str(fname),im)
    with Image.open(fname) as img:img.verify()
    if throw:
        stats.update(nearest_surface_cm=float(dist),nearest_frame=int(near_frame),hand_coverage_76=palm[76])
        print('throw',dist,near_frame,'hand area at 76',palm[76])
        assert dist>1. and palm[76]>.10
    else:
        stats.update(pocket_finger_pixel_max=max(fingers),worst_frame=int(np.argmax(fingers)),affected_frames=int(np.count_nonzero(fingers)))
        print(study.sl,stats['pocket_finger_pixel_max'],stats['worst_frame'],stats['affected_frames'])
    note(f'proof/{fname.name} 全 {n} 帧已核。')
def main():
    note(f'PID {os.getpid()} python verify.py > verify.log，CPU 单线程光栅检测，两脚凸包、手指可见性与逐帧像素投影。')
    result={'rig':digest(inp('T.rest.npz')),'mesh':digest(inp('T.npz')),'assets':{}}
    for slug in NAMES:
        s,entry=verify_data(slug);proof(s,entry)
        entry['sha256']=digest(ROOT/'trial'/(slug+'.npz'))
        result['assets'][slug]=entry
        (ROOT/'trial'/'checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    note('五段全帧检查完成，trial/checks.json 已写入，待最终审阅。')
if __name__=='__main__':main()
