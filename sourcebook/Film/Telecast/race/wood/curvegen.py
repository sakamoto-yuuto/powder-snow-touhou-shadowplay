"""Smooth the constrained arm releases without pushing the fingertips through a cuff."""
from surfaces import *
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
from scipy.interpolate import PchipInterpolator
t,left,right=np.loadtxt(HERE/'knees.csv',delimiter=',').T
assert len(t)==270
times=np.rint(t*60).astype(int)
def envelope(need,side):
    raw=np.where(need>.004,need,0.)
    # A soft lead-in and lead-out keep the palm velocity continuous.
    pre=gaussian_filter1d(raw,2.2)
    bump=maximum_filter1d(np.maximum(0.,raw-pre),7)
    total=pre+1.13*gaussian_filter1d(bump,1.5)
    total=np.maximum(raw,total)
    total+=.015*(total>.05)
    if side==1:total[t<441.91]=0.
    else:total[t>445.175]=0.
    assert np.all(total>=raw)
    return total
solved=np.column_stack([envelope(left,1),envelope(right,-1)])
# Interpolate on thirds of a normal frame beat, retaining tight bends as needed.
idx=set(range(0,len(t),3))|{len(t)-1}
for j in range(6):
    use=np.array(sorted(idx))
    gap=PchipInterpolator(times[use],solved[use])(times)-solved
    bad=np.where((gap.min(1)<-.008)|(gap.max(1)>.022))[0]
    if not len(bad):break
    idx.update(bad.tolist())
lines=['"""Knee-surface clearance in cm, sampled at actual display frame indices."""','from scipy.interpolate import PchipInterpolator','import numpy as np','','_curve=np.array([']
for k in use:lines.append(f'    ({times[k]}, {solved[k,0]:.5f}, {solved[k,1]:.5f}),')
lines+= ['])','knuckle=PchipInterpolator(_curve[:,0],_curve[:,1:],extrapolate=False)','']
(HERE/'contact_curve.py').write_text('\n'.join(lines),encoding='utf8')
log(f'contact_curve.py 导出 {len(use)} 组双腕曲线，用实模反求后加平滑上包络。下一步 fitB。')
