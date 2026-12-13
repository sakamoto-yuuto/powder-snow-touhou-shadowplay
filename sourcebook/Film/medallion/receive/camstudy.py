"""Resolve which views genuinely expose both thumbs and leave space for the paper."""
import views as v,detail
from views import *
v.g=g=GPU(384,216,2)
v.film=film=show.Film(g)
v.projected=v.read(here/'study.npz')
reelfour.memorial=lambda d:detail.deliver(d,seat) if d.n=='deliver' else native(d)
cells=[]
def camera_at(target,*args,**kwargs):
    return camera(target,az,el,36.,(.5,.46),roll,0.,near=near)
detail.camera=camera_at
for az,el,roll,near in [(a,b,89.,89.-c) for a,b in ((-90,-36),(-90,-47),(-87,-58),(-84,-68)) for c in (6.,9.,12.,15.)]:
    cells.append(label(snap(round(434.21*60)),f'{az}/{el}/{near}'))
cv.imwrite(str(here/'eye2.jpg'),np.vstack([np.hstack(cells[k:k+4]) for k in range(0,len(cells),4)]))
