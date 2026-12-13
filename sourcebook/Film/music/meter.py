from probe import *
bp=60/86
ref=73.87
nom=ref+np.arange(516)*bp
def nearby(sig,x,dt=.06):
    j=np.rint(x*200).astype(int)
    k=j[:,None]+np.arange(-int(dt*200),int(dt*200)+1)[None,:]
    peak=k[np.arange(len(j)),np.argmax(sig[k],axis=1)]
    return sig[peak],t[peak]
def stats():
    for a,b in [(73.7,118.5),(118.5,131.9),(132,178),(178,203),(203,231),(231,253.4),(253.4,275.8),(275.8,301),(301,323),(323,344.5),(344.5,366.7),(366.7,390.4),(390.4,433)]:
        print(a,b)
        m=(nom>=a)&(nom<b)
        for name,s in [('kick',kick),('bass',g[2]),('upper',bright),('pulse',pulse)]:
            v,at=nearby(s,nom)
            ph=np.arange(len(nom))%4
            means=np.array([np.mean(v[(ph==j)&m]) for j in range(4)])
            ix=(m)&(v>np.quantile(v[m],.6)); dt=at[ix]-nom[ix]
            print(name,means.round(3),'dT',round(np.median(dt),3),round(np.std(dt),3))
    for i in range(0,len(nom),4):
        u=nom[i:i+4]; points=u[:,None]+np.arange(4)*bp/4
        notes=points.flatten()
        if not 220<u[0]<433: continue
        k,_=nearby(kick,notes)
        s,_=nearby(bright,notes)
        print(f'{u[0]:7.3f}',' '.join(''.join('x' if x>.72 else '-' if x>.32 else '.' for x in seg) for seg in k.reshape(-1,4)),' '.join(''.join('s' if x>.65 else '-' if x>.4 else '.' for x in seg) for seg in s.reshape(-1,4)))
if __name__=='__main__': stats()
