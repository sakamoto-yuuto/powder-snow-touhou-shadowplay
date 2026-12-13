from ward import *
def test():
    R,G=one(source)
    pg=source['paper'][start:end+1]
    W0=[coord(G,9),coord(G,16)]
    for side,j in (('L',9),('R',16)):
        h=W0[0 if side=='L' else 1]
        A=rot(pg)
        if side=='L':
            pt=xform(pg,pinch)
            local=edge
            vals=[55.91,57.43,59.7,60.46,61,61.5,62.26,64.65,67.3,70.55,71.26,72.5,73.1,73.43]
        else:
            pt=source['pen'][start:end+1,:3,3]
            local=nib_local
            vals=[56.03,57.43,58.4,59.7,60.15,68,69.65,70.13,71.23,73.26]
        handpts,ids=hand(side,GRIPS['pinch' if side=='L' else 'write'],D)
        print(side,'test',vals)
        for turn in np.arange(-50,51,10):
            U=A@euler(0,turn,0)@A.swapaxes(1,2)@rot(h)
            w=pt-mul(U,local)
            B=minbend(G,w,axis(U),j)
            ext=norm(w-points(coord(G,j-2)))
            if side=='L':
                co=(handpts-edge)@(euler(0,turn,0)@grip_to_paper.T).T+pinch
                dis=np.max(abs(co)-np.array([W/2,.162,H/2]),-1)
                contact=[round(float(dis[ids==k].min()),3) for k in [0,1,2,3,4]]
            else:contact=[]
            print(f'{turn:3d}:',','.join(str(round(B[at(t)])) for t in vals),'max reach',max(round(ext[at(t)],1) for t in vals),'gaps',contact)
    for side,j in (('L',9),('R',16)):
        Ra=rot(coord(G,j))
        goal=points(coord(G,j))
        leg=norm(goal-points(coord(G,j-2)))
        tilt=angle(axis(Ra),axis(coord(G,j-1)))
        roll=Rot.from_matrix(R[:,j]).as_quat()
        r=np.unwrap(np.arctan2(roll[:,1],roll[:,3])*2)*180/np.pi
        print(side,'angles',[(v,round(r[at(v)])) for v in (37.2,48,54.7,55,55.27,55.67,55.9,57.4,60.54,62.9,71.24,73.2,73.5,74.1,77.4,83.25,86.42,88.25)])
if __name__=='__main__':
    startlog();test()
    log('候选角度与指面压力分析完成。下一步重解前臂轴旋、纸笔握姿。')
