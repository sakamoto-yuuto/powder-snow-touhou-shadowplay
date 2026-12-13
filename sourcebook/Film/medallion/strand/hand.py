from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from fk import *
z=read('medallion/final/both.npz')
b=Rig('B')
b.q=mat(z['b'])
b.loc=z['b_loc'].astype(float)
b.solve()
R=b.w('hand.R')
P=b.p('hand.R')
c=(z['cord']-P[:,None])@R
m=(z['cord_verts']-P[:,None])@R
def sections():
    h=read(here/'hands.npz')
    lo,hi=h['i'][[0,-1]]
    v=(h['v']-P[lo:hi+1,None])@R[lo:hi+1]
    return lo,v,h['f'],h['d']
if __name__=='__main__':
    lo,v,f,dom=sections()
    np.set_printoptions(precision=2,suppress=True)
    for i in [2105,2140]:
        for j in np.unique(dom):
            a=v[i-lo,dom==j]
            print(j,b.names[j],len(a),a.min(0),a.max(0),a.mean(0))
    for i in range(2097,2196,3):
        print(i,'tip',c[i,32],'A',c[i,27],'B',c[i,37],'disk',c[i,0])
