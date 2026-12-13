"""Numerical spot checks on moving poses. No scene writes."""
import sys
sys.dont_write_bytecode=True
from act import *
Q=dict(np.load(HERE/'Q.npz'))
D=dict(np.load(HERE.parent/'costume/W.npz'))
q=Q['q'][start:end+1]
G=q_to_lbs(q,Q['loc'][start:end+1])
page=Q['paper'][start:end+1];pen=Q['pen'][start:end+1]
v=np.linalg.inv(page)
def idx(name,nth=1):
    i=D['mesh_names'].tolist().index(name)
    a,b=D['vert_offsets'][i:i+2]
    return np.arange(a,b,nth)
def moving(k,p):
    return ((G[:,k]@M[k])[:,:3,:3]@np.asarray(p).T).transpose(0,2,1)+(G[:,k]@M[k])[:,None,:3,3]
def skpts(take,I,T=G):
    q=D['verts'][take]
    w=D['weights'][take]
    ids=D['ids'][take]
    m=T[I]
    out=np.zeros((len(I),len(q),3))
    for j in range(4):
        use=w[:,j]>0
        out[:,use]+=xform(m[:,ids[use,j]],q[use])*w[use,j][None,:,None]
    return out
def intervals(ok):
    starts=np.where(ok&~np.r_[False,ok[:-1]])[0]
    ends=np.where(ok&~np.r_[ok[1:],False])[0]
    return list(zip(t[starts].round(3),t[ends].round(3)))
def in_page(p):
    dist=np.abs(p)-np.array([W/2,.162,H/2])
    return np.max(dist,axis=-1)
def hands(step=4,sub=97):
    ids=np.where(Q['show_paper'][start:end+1])[0][::step]
    m=v[:,None]@G
    for n in ['W.Hand.L','W.Hand.R','W.Skin','W.Cotton | Short open sleeves']:
        I=idx(n,sub)
        least=np.full(N,1000.)
        cnt=np.zeros(N,int)
        for block in np.array_split(ids,12):
            p=skpts(I,block,m)
            d=in_page(p)
            least[block]=d.min(1)
            cnt[block]=(d<-.07).sum(1)
        print(n,'max sampled vertices inside page',cnt.max(),'times',t[np.argsort(-cnt)[:9]].round(2))
        print('  crossing',intervals(np.interp(t,t[ids],cnt[ids])>0)[:15])
    tips=np.linspace(.4,13.9,48)
    penp=xform((v@pen)[:,None],np.stack([tips*0,tips*0,tips],-1))
    d=in_page(penp)-np.interp(tips,[0,.6,1.18,13.9],[0,.08,.36,.39])
    print('barrel intersects page',intervals((d.min(1)<-.05)&Q['show_pen'][start:end+1]))
def motion():
    dq=2*np.degrees(np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(2)),0,1)))
    for k in [7,8,9,14,15,16]:
        print(B[k],round(float(dq[:,k].max()),3),'deg/frame at',t[np.argmax(dq[:,k])].round(3))
    for key in ['pen','paper']:
        m=Q[key][start:end+1];r=Rot.from_matrix(m[:,:3,:3])
        ang=np.degrees((r[:-1].inv()*r[1:]).magnitude())
        dl=norm(np.diff(m[:,:3,3],axis=0))
        print(key,'max rot',ang.max().round(3),'at',t[np.argmax(ang)].round(3),'max pos',dl.max().round(3),'at',t[np.argmax(dl)].round(3))
    for side,k in [('L',9),('R',16)]:
        A=Mi[k]
        hand0=G[:,k]@M[k]
        actual=xform(hand0,edge if k==9 else nib_local)
        desired=xform(page,pinch) if k==9 else pen[:,:3,3]
        valid=(t>56.32)&(t<72.97)
        print(side,'anchor max error',np.max(norm(desired-actual)[valid]))
    print('aligned nib',np.max(np.abs((v@pen)[Q['drawing'][start:end+1],1,3]+.194)))
if __name__=='__main__':
    motion()
    hands(2 if 'many' in sys.argv else 4,43 if 'many' in sys.argv else 113)
