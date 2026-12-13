from common import *
for sl in ('intro','lane','snow','shadowt','idle'):
 p=Study(sl,HERE/sys.argv[1]);loc=p.a['loc']
 for j in range(2):
    k=knee(p,j);f=p.a['foot_cm'][:,j]
    acc=abs(np.diff(k,n=2))*3600
    ac=np.argsort(acc)[-6:]+1
    accp=norm(np.diff(loc,n=2,axis=0))*3600
    ac2=np.argsort(accp)[-7:]+1
    print(sl,j,'peak',ac,acc[ac-1].round(),'hip',ac2,accp[ac2-1].round())
    if j==0:
        i=ac[-1];ix=np.arange(max(0,i-7),min(len(k),i+7))
        print('f, knee, acc, root speed YZ, ankle YZ, ankle speed YZ, height')
        print(np.column_stack([ix,k[ix],np.gradient(np.gradient(k))[ix]*3600,np.gradient(loc,axis=0)[ix,1:]*60,f[ix,1:],np.gradient(f,axis=0)[ix,1:]*60,p.a['sole_cm'][ix,j]]).round(1))
