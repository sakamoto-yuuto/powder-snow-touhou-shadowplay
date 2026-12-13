"""Sample the free forearm and covered elbow against the waist and costume."""
from clearance import *
name=sys.argv[1]
log(f"本地 CPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)}，检查肘部，勿停。")
q=read("medallion/acting/"+name)
step=int(sys.argv[2]) if len(sys.argv)>2 else 1
for r in 'BG':
    layer,a=scene(q,r)
    arm=[layer(('Arms'+t,),2) for _,t in sides]
    trunk=layer(('Henley · soft','Dress','Shorts','Waist ribbon'),3)
    hands=[layer(('Hand'+t+'.Skin',),17) for _,t in sides]
    tested=(T>=432.27)&(T<435.0) if r=='B' else T<425.77
    rows=[]
    for i in np.flatnonzero(tested)[::step]:
        v=trunk(i)
        row=[T[i]]
        tree=cKDTree(v)
        for k,(_,t) in enumerate(sides):
            p=arm[k](i)
            e=a.p('forearm'+t)[i]
            # Exclude the upper-arm attachment to the shoulder.
            p=p[dot(p-e,unit(e-a.p('upper_arm'+t)[i]))>-5.]
            for pts in (p,hands[k](i)):
                ds=tree.query(pts,distance_upper_bound=.34)[0]
                row.extend([np.minimum(.34,ds).min(),(ds<.19).sum()])
        rows.append(row)
    rows=np.array(rows)
    out=here/(Path(name).stem+'-'+r+'-room.tsv')
    np.savetxt(out,rows,header="second\telbowL\tnL\thandL\tnHL\telbowR\tnR\thandR\tnHR",delimiter='\t',fmt='%.4f')
    for k,n in enumerate(['elbowL','handL','elbowR','handR']):
        x=rows[:,k*2+2]
        print(r,n,len(x),x.max(),rows[np.argmax(x),0])
    log(f"PID {os.getpid()} {r} 已写 {out} 近距点峰值 {rows[:,2::2].max(0)}。")
log(f"PID {os.getpid()} 完成，下一步复核。")
