"""Staging for the right hand relative to the actual page and the pen axis."""
from tripod import *
from preview import GPU,show,frame,use,Image,ImageDraw
from performance import solve
Q=dict(np.load(here/'Q11.npz'));r0,g0=one(Q)
baseline=coord(g0,16)
paper=Q['paper'][fr].astype(float)
marker=Q['pen'][fr].astype(float)
params=np.load(here/'grip.npy')
hand=articulation(params)
local_nib,local_dir=line(params)
palm=tx(U)
palm_nib=U@local_nib
palm_dir=U@local_dir

def newpoint():
    dx=2.65*window(56.45,57.02,60.10,60.67)-2.30*window(67.14,67.77,70.24,70.79)
    return points(marker)+axis(paper,0)*dx[:,None]
def rollup(d,v,amount):
    # Align the barrel, then choose a comfortable twist for the wrist.
    wa=unit(off(v,d))
    col=np.cross(d,wa)
    hand=wa*np.cos(np.radians(amount))[...,None]+col*np.sin(np.radians(amount))[...,None]
    return basis(hand,d)@basis(unit(off([0.,1.,0.],local_dir)),local_dir).T
def holdpen(d,v,amount):
    w=rollup(d,v,amount)
    return tx(w,newpoint()-mul(w,local_nib))
def writepen(beta,yaw=0):
    return rot(paper)@euler(0,yaw,0)@basis([-.735,.045,.65],[0.,1.,0.])@euler(0,beta,0)@U
def placepen(beta,yaw,dx=0.):
    w=writepen(beta,yaw)
    return tx(w,newpoint()-mul(w,local_nib))
def render(name,vars,times):
    g=GPU(576,324,2);film=show.Film(g)
    sheet=Image.new('RGB',(len(times)*304,len(vars)*191),'#161616')
    draw=ImageDraw.Draw(sheet)
    q=dict(Q)
    for label in ['q','pen','focus']:q[label]=q[label].copy()
    idx=np.array([at(time) for time in times])
    A=coord(g0,9)
    for row,opt in enumerate(vars):
        R=r0.copy();R[idx,43:58]=hand[43:58]
        wrist=placepen(*opt) if name=='script' else holdpen(axis(marker,2),axis(baseline),float(opt[0]))
        b=baseline.copy();b[idx]=wrist[idx]
        stats=solve(R,g0,[(points(A),rot(A)),(points(b),rot(b))])
        G=fk(R[idx],q['loc'][fr[idx]])
        q['q'][fr[idx]]=rots(R)[idx]
        d=mul(rot(b[idx]),local_dir)
        p=tx(basis(unit(off(axis(marker[idx]),d)),d),newpoint()[idx])
        q['pen'][fr[idx]]=p
        q['focus'][fr[idx],3]=newpoint()[idx]
        q['focus'][fr[idx],5]=xform(G[:,16],T[16])
        use(q)
        for x,i in enumerate(idx):
            im=frame(g,film,start+i).resize((304,171),Image.Resampling.LANCZOS)
            sheet.paste(im,(304*x,row*191))
            pix,bi=skinmesh('W.Hand.R',G[x])
            v=xform(np.linalg.inv(paper[i]),pix)
            gap=np.max(abs(v)-[W/2,.162,H/2],axis=-1).min() if name=='script' else pix[:,2].min()-98.75
            draw.text((x*304+3,row*191+172),f'{t[i]:.2f}s  {opt} bend {stats[1,i,2]:.1f}  gap {gap:.2f}',fill='white')
    sheet.save(here/(name+'.jpg'),quality=94)
    log(f'{name}.jpg 多角度试拍完毕，下一步选笔角和弯曲手腕。')
if __name__=='__main__':
    startlog()
    render('script',[(8,0),(24,0),(36,-5),(44,5),(55,4),(69,10),(79,17)], [57.4,58.73,59.95,68.73,69.84])
    render('lift',[(-55,),(-39,),(-22,),(0,),(20,),(39,),(55,), (72,)], [55.93,56.32,56.65,73.11,73.24])
    log('gripstage 试镜完成，无遗留进程。')
