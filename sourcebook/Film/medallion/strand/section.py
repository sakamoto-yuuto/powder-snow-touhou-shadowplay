from hand import *
lo,v,f,dom=sections()
import cv2 as cv
cv.setNumThreads(2)
def cell(i,axis,t):
    # Cut actual projected mesh and show signed distance bands.
    a=(axis+2)%3;d=(axis+1)%3
    if axis==1:a,d=0,2
    if axis==2:a,d=0,1
    vv=v[i-lo]
    tri=vv[f];g=tri[:,:,axis]-t
    l,r=np.where((g*np.roll(g,-1,axis=1))<0)
    h=g[l,r]/(g[l,r]-g[l,(r+1)%3])
    q=tri[l,r]+h[:,None]*(tri[l,(r+1)%3]-tri[l,r])
    p=np.zeros((285,285,3),np.uint8)
    def px(u):
        return np.rint((u[...,[a,d]]-[1.5,0.65 if d==2 else 5.8])*[40,-40]+142).astype(np.int32)
    for k in range(8):
        cv.line(p,(2+40*k,0),(2+40*k,285),(38,38,38),1)
        cv.line(p,(0,8+40*k),(285,8+40*k),(38,38,38),1)
    cv.polylines(p,list(px(q).reshape(-1,2,2)),False,(255,255,255),1,cv.LINE_AA)
    cv.circle(p,px(c[i,32]),4,(0,120,250),-1)
    cv.putText(p,f'{i}  {("x","y","z")[axis]}={t:.1f}',(7,18),cv.FONT_HERSHEY_SIMPLEX,.48,(255,210,60),1,cv.LINE_AA)
    return p
cv.imwrite(str(here/'palm.png'),np.vstack([np.hstack([cell(i,1,k) for k in [4.7,5.3,5.8,6.3]]) for i in [2105,2115,2140]]+[np.hstack([cell(2140,2,k) for k in [-1,-.25,.5,1.25]])]))
