"""Non-destructive 60 Hz full-film renderer for paper reception."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent/'look'))
from theatre import *
import show,reelfour,cast,cv2 as cv
cv.setNumThreads(2)
def read(path):
    with np.load(path) as z:return dict(z)
base=read(here.parent/'acting'/'Q3.npz')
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
def make(name,source,alternative=False):
    global projected
    projected=source
    if alternative:
        from detail import deliver
        reelfour.memorial=lambda d:deliver(d,seat) if d.n=='deliver' else native(d)
    else:reelfour.memorial=native
    cells=[]
    for t in [432.79,433.25,433.53,433.66,433.74,433.8,433.86,433.95,434.07,434.25,434.41,434.49,434.62,434.76,434.97,435.14,435.36,435.68]:
        f=round(t*60)
        I=snap(f)
        cell=cv.resize(I,(480,270),interpolation=cv.INTER_AREA)
        cells.append(label(cell,f'{f/60:.3f}'))
    cv.imwrite(str(here/(name+'.jpg')),np.vstack([np.hstack(cells[k:k+3]) for k in range(0,len(cells),3)]),[cv.IMWRITE_JPEG_QUALITY,94])
    print('saved',name,flush=True)
if __name__=='__main__':
    g=GPU(800,450,2);film=show.Film(g)
    print('timing',[(n,byname[n].start,byname[n].end) for n in ('award','deliver','away')])
    if 'old' in sys.argv:make('original',base)
    else:
        take=read(here/'study.npz')
        make('current',take)
        if 'alt' in sys.argv:make('alternative',take,True)
