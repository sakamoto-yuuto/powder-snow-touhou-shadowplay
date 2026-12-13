import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'look'))
from show import *
import stride_shots,cv2
cv2.setNumThreads(1)
assert Path(stride_shots.__file__).resolve().parent==ROOT/'look'
g=GPU(512,288,4);film=Film(g)
ims=[]
for t in [8.21,11.65,15.51,161.88,181.74,283.81]:
    f=round(60*t)
    k=cueof(f)
    film.frame(f)
    frame=cv2.cvtColor(np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1],cv2.COLOR_RGBA2BGR)
    assert frame.std()>8
    print(k.name,f,round(frame.std(),2))
    ims.append(frame)
cv2.imwrite(str(HERE/'mainline.jpg'),np.vstack([np.hstack(ims[:3]),np.hstack(ims[3:])]),[cv2.IMWRITE_JPEG_QUALITY,95])
