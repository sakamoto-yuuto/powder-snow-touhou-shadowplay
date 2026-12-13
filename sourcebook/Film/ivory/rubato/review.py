"""Isolated work-print reader. The renderer, cut list and original files stay read-only."""
from shots import *
import portal, reelone, cv2 as cv
from subprocess import Popen,PIPE
cv.setNumThreads(2)
orig=data('ivory/Q')
new=dict(np.load(BASE/('candidate.npz' if (BASE/'candidate.npz').exists() else 'Q.npz')))
def paint(g,f,version=True,cam=True):
    portal.seats=lambda: new if version else orig
    d=Unit(g,cueof(f),f)
    tex=keys_close(d) if cam else reelone.closekeys(d)
    settled(g,tex,None)
    return np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1,:,:3].copy()
def label(I,s):
    cv.rectangle(I,(5,5),(128,24),(20,20,20),-1)
    cv.putText(I,s,(10,19),cv.FONT_HERSHEY_SIMPLEX,.46,(245,245,245),1,cv.LINE_AA)
    return I
def stills(g):
    series=[[164,166,170,174,204,244,257,269,281,300,320,346,364,375,380,382],
        [1755,1768,1790,1810,1830,1844,1856,1877,1880,1885,1900,1916,1935,1950,1975,2016],
        [6948,6965,6986,7006,7040,7054,7070,7100,7613,7616,7620,7628,7633,7642,7649,7653]]
    for a,seq in enumerate(series):
        cells=[label(paint(g,f),f'{f/60:7.3f}  / {f}') for f in seq]
        cv.imwrite(str(BASE/f'new{a}.jpg'),np.vstack([np.hstack(cells[j:j+4]) for j in range(0,16,4)]))
def pairs(g):
    rows=[]
    for f in (164,174,256,284,321,371,1776,1878,1936,6974,7048,7633):
        pair=[label(paint(g,f,edit),('New ' if edit else 'V18 ')+f'{f/60:7.3f}') for edit in (False,True)]
        rows.append(np.hstack(pair))
    for i in range(3):cv.imwrite(str(BASE/f'motion{i}.jpg'),np.vstack(rows[i*4:i*4+4]))
def movie(g):
    enc=Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{g.w*2}x{g.h}','-r','60','-i','-','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-movflags','+faststart',str(BASE/'hands.mp4')],stdin=PIPE)
    for n in SCENES:
        k=byname[n]
        print(n,k.start,k.end,flush=True)
        for f in range(k.start,k.end):
            frame=[label(paint(g,f,v),('New ' if v else 'V18 ')+f'{f/60:7.3f}') for v in (False,True)]
            enc.stdin.write(np.hstack(frame).tobytes())
    enc.stdin.close()
    assert enc.wait()==0
if __name__=='__main__':
    width=576 if 'movie' in sys.argv else 416
    g=GPU(width,width*9//16,2)
    print(g.ctx.info['GL_RENDERER'])
    if 'movie' in sys.argv:movie(g)
    elif 'pairs' in sys.argv:pairs(g)
    else:stills(g)
