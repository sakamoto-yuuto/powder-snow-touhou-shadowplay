"""Accurate near-field measurements, rejecting gaps larger than the stated limits."""
from sweep import *
def main(tag):
    tests()
    sha=digest()
    log(f'CPU1 & $py -B verify.py {tag} > {tag}.log，采样实际枝尖。')
    origin[:]=0.
    s=Stick()
    print('tip',s.v[87].tolist(),flush=True)
    initial=s.v[87].copy()
    grasp=tag.startswith('detail')
    a=None if grasp else Actor('G')
    b=Actor('B','grasp' if grasp else 'full')
    if grasp:times=np.arange(445120,445451)/1000.
    else:
        times=np.arange(25869,26806)/60.
        times=times[np.argsort(abs(times-445.28333))]
    stats=defaultdict(int);best={};hits=defaultdict(list);samples=[];limits={}
    def check(key,x,y,limit):
        stats[key]+=1
        limits[key]=limit
        if key in best:limit=min(limit,max(1.e-7,best[key][1]))
        row=x.query(y,t,limit)
        if row is None:return
        if row[1]<1.e-7:hits[key].append(row)
        if key not in best or row[1]<best[key][1]:best[key]=row

    def save():
        d=dict(hash=sha,tip=initial.tolist(),frame_count=j+1,counts=stats,max_search_cm=limits,minima=best,hits=hits,samples=samples,unchanged=sha==digest() if j+1==len(times) else None)
        (HERE/(tag+'.json')).write_text(json.dumps(d,indent=1),encoding='utf8')
    for j,t in enumerate(times):
        p=run(t,'G')
        m=np.linalg.inv(twig(p))
        b.pose(t,m)
        if grasp:
            v=b.parts['B.hand.R']
            row=s.all.query(v,t,3.5)
            if row:samples.append(row)
            check('tree/B.hand.R',s.all,v,3.5)
            check('fork/B.hand.R',s.fork,v,4.)
            for z in b.tips.values():
                check('tree/'+z.key,s.all,z,3.5)
        else:
            a.pose(t,m,p)
            for z in (*a.parts.values(),*b.parts.values()):
                bound=12. if z.key!='G.hand.R' else .1
                check('tree/'+z.key,s.all,z,bound)
                check('fork/'+z.key,s.fork,z,8.)
            for x,y in product(a.parts.values(),b.parts.values()):
                check('G/B',x,y,12.)
                if '.hand.' in x.key and '.hand.' in y.key:check(x.key+'/'+y.key,x,y,12.)
            if 445.12<t<445.42:
                samples.append([float(t)]+[s.all.query(b.parts[key],t,12.) for key in ('B.hand.R','B.cap','B.face','B.hair','B.arm.R')])
        if j in (0,9,29) or (j+1)%100==0 or j+1==len(times):
            print(j+1,'elapsed',round(time.perf_counter()-start,2),{k:len(v) for k,v in hits.items()},flush=True)
            save()
    for k,v in best.items():print(k,round(v[0],6),round(v[1],6),v[2:4],flush=True)
    log(f'{tag}.json 已完成{len(times)}时点，{sum(stats.values())}组。交线 '+str({k:len(v) for k,v in hits.items()})+' 哈希未变='+str(sha==digest())+'，下一步复核图示。')

if __name__=='__main__':main(sys.argv[1])
