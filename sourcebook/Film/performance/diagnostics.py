from support import *
def qa(slug):
 a=normalize(slug);g=rig('Y');m=upper(g,a);lower(g,a,m)
 loc=estimate(g,a,m)
 raw=groundpoints(g,m,loc)
 d0,f0,_=steps(raw)
 loc0=loc.copy()
 loc=anchor(g,a,m,loc)
 pts=groundpoints(g,m,loc)
 d,f,_=steps(pts)
 delta=norm(d[:,:,:2])*RATE
 sel=np.argmax(delta*(f[1:]<.25)*(f[:-1]<.25))
 i,s=divmod(sel,2)
 print(slug, 'largest slip',i,s)
 for j in range(max(i-3,0),min(i+4,len(d))):
    print(j,'h', f[j].round(1), 'vh', delta[j].round(1),'h0',f0[j].round(1),'vh0',np.round(norm(d0[j,:,:2])*RATE,1),'root',((loc[j+1]-loc[j])*RATE).round(),'dRoot', (loc0[j]-loc[j]).round(1))
 for k in ['thigh.R','shin.R','foot.R','upper_arm.R','forearm.R']:
    for label,M in [('src',a.r[k]),('out',m[k])]:
        vel=norm(Rot.from_matrix(tr(M[:-1])@M[1:]).as_rotvec())*RATE*57.29
        if vel.max()>1020:
            j=np.argmax(vel)
            print(k,label,j, round(vel[j],1),np.round(M[j:j+2,:,2],2),end='\n')
if __name__=='__main__':
 import sys
 for c in sys.argv[1:]:qa(c)
