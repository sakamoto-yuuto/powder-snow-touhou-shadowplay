"""Generate independent CPU-only proofs, including camera extremes and timings."""
from pathlib import Path
from time import perf_counter
import argparse, math, statistics
import skia
import winter

folder=Path(__file__).resolve().parent/'proofs'
folder.mkdir(exist_ok=True)

def run(scene,s,n,u,pan,zoom,at,suffix):
    winter.reset_cache()
    surf=skia.Surface(round(1920*s),round(1080*s))
    c=surf.getCanvas();c.scale(s,s)
    tick=perf_counter()
    winter.draw(c,scene,u,at,pan,zoom)
    cold=(perf_counter()-tick)*1e3
    key=scene+suffix
    a=surf.makeImageSnapshot()
    a.save(str(folder/(key+".png")),skia.kPNG)
    del a
    times=[]
    for i in range(n):
        tick=perf_counter()
        v=i/n
        winter.draw(c,scene,v,at+i/30,.97*math.sin(v*8),1+.32*v)
        times.append((perf_counter()-tick)*1e3)
    times=sorted(times or [0])
    print(f"{key} {round(1920*s)} x {round(1080*s)}   cold {cold:.1f} ms   cache {winter.cache_mib():.1f} MiB   n {n}   mean {statistics.mean(times):.2f}   p50 {statistics.median(times):.2f}   p95 {times[int((len(times)-1)*.95)]:.2f} ms",flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('scenes',nargs='*')
    for key,val in [('s',1.),('u',.38),('pan',0.),('zoom',1.),('t',17.65)]:
        p.add_argument('--'+key,type=float,default=val)
    p.add_argument('--n',type=int,default=30)
    p.add_argument('--suffix',default='')
    a=p.parse_args()
    for key in a.scenes or winter.SCENES:run(key,a.s,a.n,a.u,a.pan,a.zoom,a.t,a.suffix)
