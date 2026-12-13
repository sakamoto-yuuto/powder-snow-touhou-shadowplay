"""Plain NumPy audit of the stored CSR, without opening Blender."""
import sys,json,hashlib,time,os
from pathlib import Path
sys.dont_write_bytecode=True
from read import load,ROOT
import numpy as np
t=time.perf_counter()
manifest=json.loads((ROOT/'manifest.json').read_bytes())
inventory=json.loads((ROOT/'inventory.json').read_bytes())
items=manifest['objects']
assert len(items)==64 and set(inventory)==set(items) and not manifest['skipped']
dist={}
hashes={}
size=0
bias=0.
special=0
for key,entry in items.items():
    p,i,w=load(key)
    assert p.ndim==i.ndim==w.ndim==1 and p.dtype==i.dtype==np.int32 and w.dtype==np.float32
    assert p[0]==0 and p[-1]==len(w)==len(i)==entry['nnz']
    assert len(p)==inventory[key]['vertices']+1 and i.max()==inventory[key]['cage']-1 and i.min()==0
    assert np.isfinite(w).all() and np.all(w>0)
    assert inventory[key]['hash']==entry['signature']
    assert np.all(np.diff(p)>0)
    ordered=np.diff(i)>0
    ordered[p[1:-1]-1]=True
    assert np.all(ordered)
    size+=p.nbytes+i.nbytes+w.nbytes
    sums=np.abs(np.add.reduceat(w.astype('f8'),p[:-1])-1)
    bias=max(bias,float(sums.max()))
    special+=np.count_nonzero(sums>8*np.finfo('f4').eps)
    row,count=np.unique(np.diff(p),return_counts=True)
    for width,total in zip(row,count):dist[int(width)]=dist.get(int(width),0)+int(total)
    path=ROOT/entry['file']
    hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
assert special==sum(v['retained_rows'] for v in items.values())
assert len(hashes)==35 and bias<2.e-6
print('PID',os.getpid(),'64 objects, 35 operators, columns/rows/nnz',
      [sum(v[k] for v in items.values()) for k in ('ncols','nrows','nnz')])
print('active compressed / expanded bytes',sum((ROOT/'data'/p).stat().st_size for p in hashes),size)
print('distribution',sorted(dist.items()))
print('sum error',bias,'native poles',special,'seconds',time.perf_counter()-t)
print('combined SHA256',hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest())
