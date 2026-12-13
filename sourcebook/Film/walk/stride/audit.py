from common import *
from verify import foot_audit
import hashlib
SHOTS={
 'intro':[(0,19,28,35,46,57,62,72,85,96),(305,310,316,337,353,379,394,402,414,428),(446,463,500,523,537,552,566,579,596,635)],
 'lane':[(6,21,36,56,74,80,100,181,199,226),(132,183,205,220,233,242,257,279,301,345)],
 'snow':[(4,14,20,27,34,41,49,53,62,70)],
 'shadowt':[(0,23,42,52,65,77,95,127,157,191)],
 'idle':[(0,36,67,106,131,160,205,226,251,294)]}
def labeled(im,txt):
    cv2.putText(im,txt,(4,17),cv2.FONT_HERSHEY_SIMPLEX,.4,(4,54,88),1,cv2.LINE_AA)
    return im
def check(out,sl,stills=True,w=137,h=250):
    g=model()
    if sl=='shadowt':w=214
    p=Study(sl,out);d=p.a
    old=Study(sl,HERE.parent) if sl!='shadowt' else None
    if old is not None:assert d.keys()==old.a.keys() and all(d[k].dtype==old.a[k].dtype and old.a[k].shape==d[k].shape for k in d)
    assert np.array_equal(d['bone_names'],g.names)
    q=d['q'];loc=d['loc'];assert np.isfinite(q).all() and np.isfinite(loc).all()
    assert int(d['fps'])==60 and q.shape==(len(loc),58,4) and (np.diff(d['source_time_s'])>0).all()
    assert np.min(dot(q[:-1],q[1:]))>0 and abs(norm(q)-1).max()<1.e-6
    assert np.all(loc[0,:2]==0)
    if sl=='idle':assert (loc[0]==loc[-1]).all() and (q[0]==q[-1]).all()
    if sl=='intro':
        print('shoe',d['sole_cm'][310:317,0])
        assert d['sole_cm'][310,0]>.8 and d['sole_cm'][316,0]<.1
    if stills:
        for i,frames in enumerate(SHOTS[sl]):
            mats=[]
            for md in ('side','front'):
                for pose,label in [(old,'A'),(p,'B')]:
                    if pose is not None:
                        mats.append(np.hstack([labeled(pose.tile(j,w,h,md,SS=2,variant='color')[0],f'{label} {j}') for j in frames]))
            cv2.imwrite(str(out/(f'{sl}{i}.jpg')),np.vstack(mats),[cv2.IMWRITE_JPEG_QUALITY,94])
    stats={}
    def score(p):
        rows={}
        for j,s in enumerate(('.L','.R')):
            kn=knee(p,j);f=p.a['sole_cm'][:,j];x=p.a['foot_cm'][:,j]
            metrics=dict(knee=[kn.min(),kn.max()],ankle_speed=np.max(norm(np.diff(x,axis=0))*60),
                         knee_acc=np.percentile(abs(np.diff(kn,n=2))*3600,[95,100]),
                         kneerate=np.percentile(abs(np.diff(kn))*60,[95,100]),heel_pitch=np.percentile(ang(p.m[:,[12,19][j]])[:,0],[0,100]),
                         wrist=np.percentile(np.rad2deg(Rot.from_matrix(tr(p.m[:,[8,15][j]])@p.m[:,[9,16][j]]).magnitude()),[50,100]))
            rows[s]={k:np.round(v,2).tolist() for k,v in metrics.items()}
        rows['com_acc_p95_p100']=np.percentile(norm(np.diff(p.a['loc'],n=2,axis=0))*3600,[95,100]).round(2).tolist()
        return rows
    stats['draft']=score(p)
    if old is not None:stats['original']=score(old)
    print(sl,stats)
    stats['sha256']=digest(out/(sl+'.npz'))
    try:stats['foot'],steps=foot_audit(p)
    except Exception as e:
        import traceback;traceback.print_exc()
        return stats,[]
    log(f'{out.name}/{sl}，数据字段/骨架及鞋体凸包审核通过，{len(steps)} 次支撑。')
    return stats,steps
if __name__=='__main__':
    out=HERE/sys.argv[1]
    stats={};steps={}
    log(f'PID {os.getpid()} python {sys.argv}，单线程检查。')
    for sl in sys.argv[2:] or SHOTS:
        stats[sl],steps[sl]=check(out,sl)
    for s,values in [('checks',stats),('footprints',steps)]:
        (out/(s+'.json')).write_text(json.dumps(values,ensure_ascii=False,indent=2),encoding='utf8')
    assert all(steps.values())
    log(f'{out.name} 全组数据核验与分镜检查表生成。')
