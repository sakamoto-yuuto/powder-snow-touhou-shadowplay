"""Read frozen upper production and project the on-stage geometry on a fixed floor plane."""
from measure import *
import images,ctypes as C
def install():
    x=C.CDLL(str(FOOT/'finale'/'contact.dll'))
    for k in ('deform','extent','intersections'):
        f=getattr(x,k);old=getattr(narrow.check,k)
        f.argtypes=old.argtypes;f.restype=old.restype
    narrow.check=x
install()
old=cast.feet
@lru_cache(None)
def candidate(tag):
    base=dict(old(tag))
    with np.load(HERE/'trial'/(tag+'.npz')) as z:
        for key in ['q','loc','world']:base[key]=z[key]
    yaw=np.unwrap(np.arctan2(base['world'][:,1,0],base['world'][:,0,0]))*180/np.pi
    base['spin']=np.clip(gf(np.gradient(yaw)*60,7)*.153,-34.,34.)
    return base
def sample(t,tag):
    p=cast.sing(round(60*t)/60,tag)
    m=np.ascontiguousarray((p.world@np.vstack([p.skin,p.mic[None]]))[:,:3,:4],dtype='f4')
    u=np.array([*p.breeze,p.jaw,p.round,p.smile],'f4')
    return m,u
@lru_cache(None)
def scenery():
    return {tag:dict(narrow.chunks(tag)) for tag in 'YR'}
def shoot(tags,t,xy,az,w=296,h=184,span=190,z=81,el=5):
    poses={tag:sample(t,tag) for tag in tags}
    if xy is None:xy=np.mean([p[0][0,:2,3] for p in poses.values()],axis=0)
    return images.render(scenery(),poses,[*xy,z],w,h,span,az,el)
def comparison():
    log(f'PID {os.getpid()} python views.py，冻结上身真实网格侧、正、原版比较。第三轮水平峰值 2.61/3.21 m/s²。')
    times=[193.29,193.50,193.73,193.87,194.05,194.25,194.42,194.6,194.83,195.14,195.82,196.46]
    for label,t0,xy,az,w,h,span,z in [('entry',times,[191,112],45,325,167,208,82),('ankles',times,None,46,196,178,116,46),('front',times,None,-44,166,200,184,81)]:
        cells=[]
        for i in range(0,len(times),6):
            for mode,handler in [('v1',old),('v3',candidate)]:
                cast.feet=handler
                for t in times[i:i+6]:cells.append((f'{mode}    {t:.2f}',shoot('R',t,xy,az,w,h,span,z)))
        grid(cells,6,'compare_'+label)
    for label,tags,ts,xy,az in [
      ('wing','R',[246.18,246.42,246.62,246.78,246.95,247.08,247.26,247.55],[100,12],58),
      ('cross','YR',[251.28,251.55,251.86,252.23,252.52,252.87,253.26,253.71],[-18,-40],3),
      ('near','YR',[293.35,293.78,294.15,297.89,298.18,298.55,298.98,299.3],[0,-75],0),
      ('away','YR',[325.67,326.02,326.33,326.62,326.91,327.27,327.51,327.78],[0,-86],0),
      ('pass','YR',[335.15,335.44,335.98,336.45,337.07,339.41,339.94,340.67],[0,-88],0),
      ('last','YR',[361.95,362.36,363.05,363.55,364.2,366.96,367.57,368.42],[0,-112],16),
      ('spin','YR',[378.92,379.24,379.59,379.96,380.16,380.38,380.63,380.81,381.05,381.29,381.46,381.76,382.08,382.33,382.59,382.9],[0,-112],-12)]:
        cells=[]
        for i in range(0,len(ts),4):
            for mode,handler in [('v1',old),('v3',candidate)]:
                cast.feet=handler
                for t in ts[i:i+4]:cells.append((f'{mode}   {t:.2f}',shoot(tags,t,xy,az,302,201)))
        grid(cells,4,'compare_'+label)
if __name__=='__main__':comparison()
