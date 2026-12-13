from check import *
def graph(tag):
    a=np.load(here/(tag+'-trajectory.npz'));p=np.load(here/'Q3-trajectory.npz')
    t=a['time_s'];start=413.15;stop=419.35
    mask=(t>=start)&(t<stop);tt=t[mask]
    w,h=1450,990
    im=np.full((h,w,3),247,dtype=np.uint8);im[:,:,0]=243
    def title(x,y,v,c=(59,53,42),s=.52,l=1):
        cv2.putText(im,v,(int(x),int(y)),cv2.FONT_HERSHEY_SIMPLEX,s,c,l,cv2.LINE_AA)
    old=(137,141,146);left=(149,108,26);right=(60,78,189);new=(53,51,38);grid=(221,223,222)
    title(70,44,'Footfall   /   '+tag+'    413.15 - 419.35 s',new,.83,2)
    title(825,43,'root',new,.59,2);title(927,43,'left',left,.59,2);title(1035,43,'right',right,.59,2);title(1165,43,'earlier Q3',old,.59,2)
    def plot(y,h,label,lo,hi,ticks,lines):
        x1=108;x2=w-65
        def X(t):return (t-start)/(stop-start)*(x2-x1)+x1
        def Y(v):return y+h-(v-lo)*h/(hi-lo)
        title(x1,y-16,label,new,.54,1)
        for tick in ticks:
            yy=round(Y(tick));cv2.line(im,(x1,yy),(x2,yy),grid,1,cv2.LINE_AA)
            title(x1-65,yy+5,f'{tick:g}',new,.44)
        for t0 in np.arange(413.5,419.5,.5):
            xx=round(X(t0));cv2.line(im,(xx,y),(xx,y+h),grid,1,cv2.LINE_AA)
            if y>695:title(xx-19,y+h+22,f'{t0:.1f}',new,.43)
        for j in stations():
            xx=round(X(j.land));cv2.line(im,(xx,y),(xx,y+h),(211,204,199),1,cv2.LINE_AA)
            if y<150:title(xx-4,y+13,'LR'[j.j],[left,right][j.j],.43)
        for v,c in lines:
            xy=np.column_stack([X(tt),Y(v[mask])])
            cv2.polylines(im,[np.rint(xy).astype('i4')],False,c,1 if c==old else 2,cv2.LINE_AA)
        xx=round(X(416.8));cv2.line(im,(xx,y),(xx,y+h),(56,163,212),1,cv2.LINE_AA)
    plot(110,212,'Forward travel   /   world X, cm',0,252,[0,50,100,150,200,250],
        [(p['root_cm'][:,0],old),(a['ankles_cm'][:,0,0],left),(a['ankles_cm'][:,1,0],right),(a['root_cm'][:,0],new)])
    plot(375,140,'Root height offset   /   cm',-2.62,0,[-2,-1,0],[(p['root_cm'][:,2],old),(a['root_cm'][:,2],new)])
    plot(570,128,'Clearance beneath shoe   /   cm',-.1,5,[0,2,4],[(p['floor_cm'][:,0],old),(p['floor_cm'][:,1],old),(a['floor_cm'][:,0],left),(a['floor_cm'][:,1],right)])
    plot(755,153,'Knee flexion   /   deg',0,66,[0,20,40,60],[(p['knee_deg'][:,0],old),(p['knee_deg'][:,1],old),(a['knee_deg'][:,0],left),(a['knee_deg'][:,1],right)])
    title(108,967,'Gold marker   /   left landing at 416.80 s.    Each sample represents one 60 Hz frame.    Measured on the dressed summer rig.',new,.47)
    cv2.imwrite(str(here/(tag+'-paths.jpg')),im,[cv2.IMWRITE_JPEG_QUALITY,96])
    log(f'{tag}-paths.jpg 写入四轨图，含新旧行进、垂直、鞋隙及膝屈。')
if __name__=='__main__':
    tag=sys.argv[1];log(f'本机 CPU PID {os.getpid()} python graph.py {tag}，读取已求解轨迹。')
    graph(tag)
