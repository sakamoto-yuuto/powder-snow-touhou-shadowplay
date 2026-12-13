"""Trace minimum palm releases using the actual deforming sleeve and cuff meshes."""
from fit import *
from race.wood import place
from math import atan2,sin,cos
def needed(t,b,target=.025):
    source=run(t,'B')
    axis=source.skin[3,:3,0]
    a=atan2(axis[1],axis[0])
    x=np.array([cos(a),sin(a),0.]);f=np.array([sin(a),-cos(a),0.])
    lo=np.zeros(2);hi=np.ones(2)*4.
    for k in range(10):
        p=source.copy()
        shift=(hi+lo)*.5
        for j,s in enumerate((1,-1)):place(p,s,shift[j]*(f+x*.244*s))
        p.refresh();b.pose(t,pose=p)
        for j,side in enumerate(('L','R')):
            hit=b.parts['B.hand.'+side].query(b.parts['B.legs'],t,target)
            if hit:lo[j]=shift[j]
            else:hi[j]=shift[j]
    return hi

if __name__=='__main__':
    log('CPU1 resolve.py > resolve.log，按每侧膝前方独立求解0.25毫米余量。')
    b=setup()
    times=np.arange(26488,26758)/60.
    out=[]
    for t in times:
        val=needed(t,b)
        print(f'{t:.5f} {val[0]:.5f} {val[1]:.5f}',flush=True)
        out.append([t,*val])
    np.savetxt(HERE/'knees.csv',out,delimiter=',',fmt='%.6f')
    log('knees.csv 求解完毕。下一步拟合连续释放曲线。')
