"""Signal review in stride coordinates. Compare the actual recalculated knee angle, not just the action channels."""
from measure import *
def phase(tag):
    a=fk(tag,dict(np.load(HERE/'trial'/(tag+'.npz'))))
    audit.ground(a)
    b=a.d
    for j in [0,1]:
        t,s,f=(10,11,12) if j==0 else (17,18,19)
        knee=np.rad2deg(np.arccos(np.clip(dot(unit(a.h[f]-a.h[s]),unit(a.h[s]-a.h[t])),-1.,1.)))
        for ev in sequence(tag):
            for e in ev.points:
                if e.j!=j:continue
                k=np.arange(round(e.launch*60)-6,round(e.land*60)+8)
                aim=unit(e.Q-e.P)
                d=dot(a.h[f][k,:2]-a.h[1][k,:2],np.broadcast_to(aim,(len(k),2)))
                z=a.d['loc'][k,2]
                conditions=np.column_stack((T[k],d,b['foot_pitch_deg'][k,j],a.floor[k,j],z,knee[k],np.gradient(knee[k])*60))
                print(tag,ev.title,e.i,round(e.launch,2),'mid',round(knee[k].max(),2),'peak',round(abs(np.gradient(knee[k])*60).max(),2))
                if ev.title=='arrival' and e.i==2 or ev.title=='turn' and e.i==3 or ev.title=='rally' and e.i==1:
                    print(' t     ahead pitch lift hip knee speed')
                    for c in conditions[::2]:print(' '.join([str(round(c[0],3))]+[str(round(x,1)) for x in c[1:]]))
if __name__=='__main__':
    log(f'PID {os.getpid()} python phase.py。CPU 1，检查足尖推进与膝伸曲的相对时刻。')
    for tag in 'YR':phase(tag)
