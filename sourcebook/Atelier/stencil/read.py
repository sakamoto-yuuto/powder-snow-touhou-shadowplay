"""Load precomputed Blender-local interpolation rows. NumPy is the only dependency."""
from pathlib import Path
import json
import numpy as np
ROOT=Path(__file__).resolve().parent

def load(name):
    """Return CSR (int32 indptr, int32 indices, float32 weights), all one-dimensional."""
    entry=json.loads((ROOT/'manifest.json').read_bytes())['objects'][name]
    with np.load(ROOT/entry['file'],allow_pickle=False) as a:
        ptr=np.empty(len(a['count'])+1,dtype=np.int32)
        ptr[0]=0
        np.cumsum(a['count'],dtype=np.int32,out=ptr[1:])
        indices=np.cumsum(a['step'],dtype=np.int32)
        weights=a['weights']
    if ptr[-1]!=len(weights) or len(indices)!=len(weights) or ptr[-1]!=entry['nnz']:
        raise ValueError('Stale CSR archive for '+name)
    return ptr,indices,weights
