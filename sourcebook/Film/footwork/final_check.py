"""Read the published arrays and check all real skin matrices, not preview curves."""
from proof import *
def verify():
    note(f'PID {os.getpid()} python final_check.py > exact.log，CPU 1，全程 core.Pose 标签与高跟鞋精度。')
    checks={}
    for tag in 'YR':
        a=load(tag,ROOT)
        b=np.empty((N,len(KEY)+1,3,4))
        keys=[0,*KEY]
        for j in range(N):
            p=core.Pose(tag,a.d['q'][j],a.d['loc'][j])
            b[j]=(a.world[j]@p.skin[keys])[:,:3,:4]
        discrepancy={};d=a.d
        for i,k in enumerate(keys):
            rot=b[:,i,:,:3];tran=b[:,i,:,3]
            h=rot@a.g.h[a.g.names[k]]+tran
            discrepancy[k]=float(norm(h-a.h[k]).max())
            a.h[k]=h;a.m[k]=rot
        m=ground(a);s=clearance(a)
        print(tag,discrepancy)
        assert max(discrepancy.values())<.001
        assert abs(m['z_min_cm'])<.001 and abs(m['largest_support_gap_cm'])<.001
        assert not s['overlap'] and m['loaded_25']['p50_p95_peak'][2]<.1
        checks[tag]=dict(frames=N,sha256=digest(ROOT/(tag+'.npz')),max_error_cm=max(discrepancy.values()),support=m,shoe_pairs=s,
            loc_min_cm=d['loc'].min(0).tolist(),loc_max_cm=d['loc'].max(0).tolist(),peak_rate_deg_s=np.max(abs(np.diff(d['yaw_deg'])*60)).item())
        note(f'{tag} 的 27072 帧 core.Pose 回读完成，最大关节误差 {max(discrepancy.values()):.7f}cm，地面 Z 在 {m["z_min_cm"]} 至 {m["largest_support_gap_cm"]} cm，承重接触峰值速度 {m["loaded_25"]["p50_p95_peak"][-1]}cm/s，鞋间冲突 {len(s["overlap"])}。')
    (ROOT/'verification.json').write_text(json.dumps(checks,indent=2))
    note('verification.json 已生成，含已交付文件 SHA256 与全帧原始矩阵核验结果。')
if __name__=='__main__':verify()
