from ward import *
R,G=one(source)
page,view,L=paper_track()
nib,*_=text_state()
pen,R0=marker(page,nib)
def batch():
    for time in (55.65,56.,57.55,59.64,60.93,61.39,62.32,70.45,73.21,73.44):
        i=at(time)
        print(time,'min bend L/R when writing')
        for dy in (0,17,30):
            a=euler(0,0,dy)@rot(page)
            lh=a@euler(0,-12,0)@grip_to_paper.T
            lw=points(page)+mul(a,pinch)-mul(lh,edge)
            v=points(coord(G,7))
            aim=axis(lh)
            B=minbend(G,lw,aim,9)
            print('L',dy,'best',round(B[i]),'shoulder',np.round(v[i],1),'wrist',np.round(lw[i],1),'fwd',np.round(aim[i],2),end=' R:')
            for r in (0,20,40):
                dh=a@euler(0,r,0)@rot(page).swapaxes(-1,-2)
                rh=dh@rot(R0)
                rw=points(page)+mul(euler(0,0,dy),points(pen)-points(page))-mul(rh,nib_local)
                print(r,round(minbend(G,rw,axis(rh),16)[i]),end=' ')
            print()
    print('right pitch')
    pts,ids=hand("R",GRIPS["write"],D)
    for axis_id in [0,2]:
        for k in [-18,-10,0,10,18]:
            a=rot(page)
            dh=euler(0,30,0)@a
            r=[0,0,0];r[axis_id]=k
            cos=euler(*r)
            A=a@cos@a.swapaxes(-1,-2)
            rh=A@rot(R0)
            rw=points(pen)-mul(rh,nib_local)
            B=minbend(G,rw,axis(rh),16)
            cs=[]
            for time in (57.55,58.7,59.9,68,69.95):
                i=at(time)
                v=(pts-nib_local)@(a[i].T@rh[i]).T
                cs.append([round(float(B[i]),1),round(float(v[:,1].max()),3)])
            print(axis_id,k,cs)
if __name__=='__main__':
    startlog();batch();log('probe.log 纸面整体旋转与笔杆偏转分析完成。下一步建手臂解。')
