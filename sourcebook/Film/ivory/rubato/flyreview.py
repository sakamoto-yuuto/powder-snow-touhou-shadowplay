"""Check actual full-cut rendering, composition and 60 Hz camera path for flykeys."""
from review import *
import show,keys_close,shots,shots2
portal.seats=lambda:new
g=GPU(960,540,2)
film=show.Film(g)
def paintshot(f,ver):
    keys_close.keys_close=ver.keys_close
    film.frame(f)
    return np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1,:,:3].copy()
def proof():
    subjects=(1759,1816,1852,1878,1895,1908,1916,1922,1925,1928,1932,1936,1939,1942,1945,1948,1953,1960,1970,1984,1993,2003,2012,2019)
    cells=[]
    for f in subjects:
        I=paintshot(f,shots2)
        cells.append(label(cv.resize(I,(384,216),interpolation=cv.INTER_AREA),str(f)))
        if f in (1928,1942):
            compare=np.vstack([paintshot(f,shots),I])
            cv.imwrite(str(BASE/f'fly_{f}.jpg'),compare,[cv.IMWRITE_JPEG_QUALITY,96])
    cv.imwrite(str(BASE/'fly2.jpg'),np.vstack([np.hstack(cells[k:k+4]) for k in range(0,len(cells),4)]))
    for ver in [shots,shots2]:
        tip=[];cam=[]
        for f in range(1754,2021):
            _,C=ver.view(Unit(g,cueof(f),f))
            tip.append(np.array([project(C,p) for p in new['tips'][f].reshape(-1,3)]))
            cam.append(np.array([project(C,p) for p in [[-10,-5,74],[16.,-5,74],[42,-5,74.]]]))
        tip=np.array(tip);cam=np.array(cam)
        print(ver.__name__,'finger extent',tip.min((0,1)),tip.max((0,1)))
        for j in (1,2):
            speed=np.linalg.norm(np.diff(cam,n=j,axis=0)*[960,540],axis=-1)
            print('camera diff order',j,'p95 p100',np.percentile(speed,[95,100]),'worst frame',1754+int(np.argmax(speed.max(axis=1))))
if __name__=='__main__':proof()
