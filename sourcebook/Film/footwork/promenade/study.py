"""Isolate the toe-off timing against late-knee snap. Does not write the selected poses."""
from measure import *
import flight
def study(tag,delta,pre):
    events=sequence(tag)
    for ev in events:
        if ev.title not in ('arrival','cross'):continue
        for i,e in enumerate(ev.points):
            if e.i==0 and ev.title=='arrival':e.launch-=pre
            if e.i>0 and not e.close:e.launch=max(e.launch-delta,ev.points[i-1].land+.026)
    flight.sequence=lambda who:events
    g,p,q,loc,w=geometry(tag)
    a=fk(tag,dict(q=q,world=w,loc=loc))
    ev=events[0]
    d=(T>=ev.start)&(T<ev.finish)
    z=loc[d,2]
    print(tag,delta,pre,'z',z.min().round(2),'vz',abs(np.gradient(z)*60).max().round(2),'az',abs(np.gradient(np.gradient(z))*3600).max().round(2),'head',norm(np.diff(a.h[1][d],n=2,axis=0)*3600).max().round(2))
    for n in range(2):
        t,s,f=(10,11,12) if n==0 else (17,18,19)
        knee=np.rad2deg(np.arccos(np.clip(dot(unit(a.h[f]-a.h[s]),unit(a.h[s]-a.h[t])),-1.,1.)))
        m=abs(np.gradient(knee)*60)
        print('    ',n,'knee',round(knee[d].max(),2),'vmax',round(m[d].max(),2),'a',round(abs(np.gradient(np.gradient(knee[d]))*3600).max(),2))
        if tag=='R' and n==1:print('    ',np.round(knee[round(194.08*60):round(194.55*60):2],1))
if __name__=='__main__':
    log(f'PID {os.getpid()} python study.py，单线程，独立前移蹬离时刻 0–82 毫秒试验。')
    for tag in 'RY':
        for d in [0.,.033,.055,.069,.082]:study(tag,d,.106 if d>0 else .0)
