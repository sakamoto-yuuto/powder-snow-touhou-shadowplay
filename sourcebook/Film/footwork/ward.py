"""A no-write rehearsal of shared wrist targets against each actual actor's own costume."""
from retouch import *
settings={
'still':((29.6,-11.7,88.),(.31,-.20,-1),(-.92,-.4,.0),(26,7,103),16,1.4,1),
'skirt':((31.,2.,88.),(.41,.06,-1),(-1,.05,-.1),(24,12,107),9,2.8,1),
'sail':((39,4,95),(.55,.02,-1),(-.13,-.34,-1),(33,10,112),7,4,1),
'draw':((26,-22,101),(.02,-.6,-.91),(-.56,.2,-.85),(33,0,105),19,1.8,1),
'heart':((8.6,-18.,118.5),(-.46,-.09,.87),(.12,1,-.15),(24,-12,98),12,1,3),
'hand':variants['open'],
}
def updated(tag,start,m,frames):
    cast.LINES.update(settings)
    cast.armline.cache_clear()
    seq=cast.RLINE if tag=='R' else [(t,choices['front'].get(t,k)) for t,k in cast.YLINE]
    p=core.Pose(tag)
    out=m[frames].copy()
    bone=[6,7,8,9,*range(27,42)]
    for i,j in enumerate(frames):
        cast.ribbon(float(T[j+start]),p,seq)
        out[i,bone]=out[i,3]@p.skin[bone]
    return out
def checkcost(tag,step=12,mode='tailor'):
    st,mat,aux=active(tag)
    frames=np.arange(0,len(mat),step)
    edits=updated(tag,st,mat,frames)
    u=aux[frames]
    if step==1:np.save(ROOT/'trial'/(tag+'_tailor.npy'),edits)
    mesh=dict(chunks(tag))
    pairs=['torso','skirt','hair','mic','hand.R','arm.R','face']
    pre=bounds(mesh['hand.L'],edits,u)
    jobs={};data={}
    for name in pairs:
        d=bounds(mesh[name],edits,u)
        z=np.maximum(pre[:,0]-d[:,1],d[:,0]-pre[:,1]).max(1)
        sel=np.flatnonzero(z<0.0001)
        data[name]=dict(candidates=len(sel),narrow=0,hits=[])
        for j in sel:jobs.setdefault(j,[]).append(name)
    print(tag,'first phase',len(frames),len(jobs),flush=True)
    for ct,j in enumerate(sorted(jobs)):
        h=evaluate(mesh['hand.L'],edits[j],u[j])
        for name in jobs[j]:
            a=evaluate(mesh[name],edits[j],u[j])
            z,c,l=intersect(h,a)
            if z<=0:data[name]['narrow']+=1
            if c:
                f=frames[j]+st
                data[name]['hits'].append(dict(f=int(f),t=round(float(T[f]),5),span_cm=round(float(norm(l[1]-l[0])),3)))
        if ct%500==0:print(tag,'t',T[frames[j]+st],ct,'of',len(jobs),'hits',[len(v['hits']) for v in data.values()],flush=True)
    summary={}
    for name,d in data.items():
        hs=d['hits'];bytime=timegroups(hs) if step==1 else [[x['t'],x['span_cm']] for x in hs]
        summary[name]=dict(candidates=d['candidates'],narrow=d['narrow'],intervals=bytime)
        print(tag,name,d['candidates'],d['narrow'],len(hs),bytime[:24],flush=True)
    (ROOT/f'{tag}_{mode}_{step}.json').write_text(json.dumps(dict(settings=settings,step=step,total=len(frames),summary=summary),indent=1))
    note(f'{tag} 试衣 {mode} 采样 {len(frames)} 帧，每 {step} 帧一次，接触 {[(k,len(d["hits"])) for k,d in data.items()]}。')
if __name__=='__main__':
    step=int(sys.argv[1]) if len(sys.argv)>1 else 12
    note(f'PID {os.getpid()} python ward.py {step}，CPU 1，尝试小幅增加自由手的裙边间距与胸口间距。')
    for tag in 'YR':checkcost(tag,step)
