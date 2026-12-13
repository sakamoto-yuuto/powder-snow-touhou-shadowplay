"""Verify production sing() matrices against the collision-tested posture. No changes to look/cast.py."""
from final_stage import *
from wrist_targets import LINES,YLINE_EDITS
def checksync(step=90):
    code=digest(ROOT.parent/'look'/'cast.py')
    note(f'PID {os.getpid()} python sync_check.py {step}，CPU 1，核对 cast.py {code[:12]} 与已测姿态。')
    diffs=[k for k,v in LINES.items() if cast.LINES[k]!=v]
    yd=[k for k,v in YLINE_EDITS.items() if dict(cast.YLINE).get(k)!=v]
    print('pending LINES',diffs,'pending YLINE',yd)
    if diffs:cast.LINES.update(LINES);cast.armline.cache_clear()
    if yd:cast.YLINE=[(k,YLINE_EDITS.get(k,v)) for k,v in cast.YLINE]
    report=dict(sha256=code,local_overrides=dict(LINES=diffs,YLINE=yd),step=step)
    for k in 'YR':
        st,m,u=dressed(k)
        ff=np.unique(np.r_[np.arange(st,N,step),N-1,[core.fnum(t) for t,v in (cast.YLINE if k=='Y' else cast.RLINE) if core.fnum(t)>=st]]).astype(int)
        errors=np.zeros((len(ff),60))
        for j,f in enumerate(ff):
            p=cast.sing(float(T[f]),k)
            coef=np.concatenate([p.world@p.skin,(p.world@p.mic)[None]])[:,:3,:4]
            errors[j,:59]=np.max(abs(coef-m[f-st]),axis=(1,2))
            errors[j,59]=np.max(abs(u[f-st]-[ *p.breeze,p.jaw,p.round,p.smile]))
        imax,jmax=np.unravel_index(errors.argmax(),errors.shape)
        bad=np.flatnonzero(errors.max(0)>.001)
        report[k]=dict(n=int(len(ff)),peak=float(errors.max()),bone=int(jmax),time=round(float(T[ff[imax]]),4),changed=bad.tolist())
        print(k,report[k])
    report['source_unchanged']=digest(ROOT.parent/'look'/'cast.py')==code
    (ROOT/'sync.json').write_text(json.dumps(report,indent=1))
    note(f'最新唱姿核对已完成，临时替换 {diffs}, {yd}，{[(k,report[k]["n"],report[k]["changed"]) for k in "YR"]}。')
if __name__=='__main__':checksync(int(sys.argv[1]) if len(sys.argv)>1 else 90)
