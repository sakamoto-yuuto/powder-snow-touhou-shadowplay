"""Optional local regression fixtures. Only the scratch directory check/ is ever touched."""
from tracks import *
import sys
folder=HERE/'check';folder.mkdir(exist_ok=True)
def depart():
    with np.load(ROOT/'depart'/'Q.npz') as z:
        f=np.arange(int(z['start_frame']),int(z['end_frame'])+1,dtype='i')
        np.savez(folder/'poses.npz',S_f=f,S_q=z['q'],S_l=z['loc'],S_world=np.tile(np.eye(4,dtype='f4'),(len(f),1,1)),
             S_mic=z['mic'],S_seat=z['seat'])
        print('S',f[0],f[-1],float(z['seat'].min()),float(z['seat'].max()))
def length():
    f=np.arange(END,dtype='i')
    q=np.tile(np.array([1.,0,0,0],'f4'),(END,58,1));l=np.zeros((END,3),'f4')
    for j in range(58):
        t=f/60.
        a=(.03+.022*np.sin(.08*t+.12*j))*np.sin(t*(.26+.047*j)+.18*j)
        q[:,j,0]=np.cos(a);q[:,j,j%3+1]=np.sin(a)
    l[:,0]=6*np.sin(f*.007)
    q[::3]*=-1
    world=np.tile(np.eye(4,dtype='f4'),(END,1,1))
    world[:,1,3]=.09*f
    np.savez(folder/'poses.npz',T_q=q,T_l=l,T_world=world,T_mic=np.zeros_like(world),T_f=f)
    print('T',END)
if __name__=='__main__':
    if sys.argv[1]=='depart':depart()
    elif sys.argv[1]=='length':length()
    else:raise ValueError('depart or length')
