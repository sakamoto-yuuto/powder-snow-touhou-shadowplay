from passage import *
import sys
q=read('medallion/'+sys.argv[1])
for r in 'BG':
    b=Rig(r)
    b.q=mat(q[r.lower()]);b.loc=q[r.lower()+'_loc'];b.solve()
    M=q['medal'];R=M[:,:3,:3];p=M[:,:3,3]
    for s,t in sides:
        wrist=b.p('hand'+t)
        bend=norm(rotvec(b['hand'+t]))
        g=np.diag([s,1,1])
        target=p+mv(R,g@read('medallion/grips.npz')[r+'p'])
        fore=b.w('forearm'+t)[:,:,1]
        palm=b.w('hand'+t)[:,:,1]
        physical=np.degrees(np.arccos(np.clip(dot(fore,palm),-1.,1.)))
        d=norm(wrist-target)
        valid=(T>433.89)&(T<440.9) if r=='B' else ((T<434.4)&((T<425.70)|(T>427.8) if s>0 else True))
        print(r,t,'max anchor gap',d[valid].max().round(4),'max wrist rot',bend[valid].max().round(1),'bend',physical[valid].max().round(1),'at',T[valid][physical[valid].argmax()])
        if s>0:continue
        frames=[433.85,434.12,435.7,438,440.6,441.18,441.32,441.4,441.5] if r=='B' else [413.4,416.8,420.2,426.,426.54,426.78,427.,427.32,428.,431.17,434.32]
        for s0 in frames:
            j=round((s0-406)*60)
            print(s0,'gap %.2f'%d[j],'bend %.1f'%physical[j],'wrist',rotvec(b['hand'+t])[j].round(1),'fore',fore[j].round(2),'hand',palm[j].round(2))
for m,p in ((q['medal'][:,:3,:3],'disc'),):
    step=norm(rotvec(tr(m[1:])@m[:-1]))
    indices=np.argsort(step)[-5:]
    print(p,'angular jumps',list(zip(T[indices].round(3).tolist(),step[indices].round(1).tolist())))
dist=norm(np.diff(q['cord'],axis=1)).sum(1)
print('Rope',np.percentile(dist,[0,10,50,90,100]).round(2),T[dist.argmin()],T[dist.argmax()])
