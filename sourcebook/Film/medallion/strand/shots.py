"""Non-destructive 60 Hz full-film renderer for winding up."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
from theatre import *
import show,reelfour,cast,cv2 as cv
cv.setNumThreads(2)
def read(path):
    with np.load(path) as z:return dict(z)
base=read(here.parent/'final'/'both.npz')
projected=base
def seat(t):
    m=projected
    i=int(clamp(fnum(t)-int(m['start_frame']),0,len(m['b'])-1))
    return Pose('B',m['b'][i],m['b_loc'][i]),Pose('G',m['g'][i],m['g_loc'][i]),m,i
reelfour.little=seat
native=reelfour.memorial
def label(A,s):
    cv.rectangle(A,(3,3),(103,21),(15,15,15),-1)
    cv.putText(A,s,(7,17),cv.FONT_HERSHEY_SIMPLEX,.49,(255,255,255),1,cv.LINE_AA)
    return A
def snap(frame):
    film.frame(frame)
    return np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1,:,:3].copy()


def capture(take,tag):
    global projected
    projected=take
    shots=[];hands=[]
    cams=[]
    film.record=lambda p,cam:cams.append(cam.copy()) if p.who=='B' else None
    for i in [2097,2102,2105,2110,2115,2120,2125,2130,2136,2141,2146,2151,2155,2160,2165,2170,2174,2177,2180,2182,2184,2186,2187,2188]:
        cams.clear()
        frame=i+24360
        scene=snap(frame)
        if not cams:print('skip',i);continue
        c=cams[-1]
        namestr=f'{frame/60:.3f}'
        x,y=np.rint(np.array(project(c,base['cord'][i,32]))*[g.w,g.h]).astype(int)
        x=np.clip(x,90,g.w-90);y=np.clip(y,60,g.h-60)
        h=scene[y-60:y+60,x-90:x+90]
        shots.append(label(cv.resize(scene,(288,162),interpolation=cv.INTER_AREA),namestr))
        hands.append(label(cv.resize(h,(270,180),interpolation=cv.INTER_CUBIC),namestr))
    for a,name in [(shots,'whole'),(hands,'detail')]:
        while len(a)%4:a.append(np.zeros_like(a[0]))
        cv.imwrite(str(here/(tag+'-'+name+'.jpg')),np.vstack([np.hstack(a[k:k+4]) for k in range(0,len(a),4)]),[cv.IMWRITE_JPEG_QUALITY,96])
    print(tag,'saved')
if __name__=='__main__':
    print('cut',[(n,byname[n].start,byname[n].end) for n in ('shadow','smallthrow')])
    g=GPU(1280,720,2);film=show.Film(g)
    if 'depth' in sys.argv or 'patch' in sys.argv or 'assist' in sys.argv:
        from depth import hold
        reelfour.memorial=lambda d:hold(d,seat) if d.n=='smallthrow' else native(d)
    if 'assist' in sys.argv:
        q=read(here/'assist.npz')
        base['b'][:,q['ids']]=q['b']
        capture(base,'assist')
    elif 'patch' in sys.argv:
        q=read(here/'strand.npz')
        for k in ['cord','cord_verts']:
            base[k][q['i']]=q[k]
        if 'b' in q:base['b'][np.ix_(q['i'],q['ids'])]=q['b']
        capture(base,'edit')
    else:capture(base,'depth' if 'depth' in sys.argv else 'original')
