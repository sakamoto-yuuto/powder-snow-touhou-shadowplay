"""Overlay the verified finale window on a caller-owned motion dictionary."""
from pathlib import Path
import numpy as np

def overlay(m,who,path=None):
    path=Path(path) if path else Path(__file__).with_name('delta.npz')
    with np.load(path,allow_pickle=False) as delta:
        lo,hi=map(int,(delta['start'],delta['stop']))
        assert who in ('Y','R') and int(delta['fps'])==60
        out=dict(m)
        for k in ('q','loc','world'):
            src=m[k];replacement=delta[who+'_'+k]
            assert src[lo:hi].shape==replacement.shape
            assert np.array_equal(src[lo:lo+3],replacement[:3])
            assert np.array_equal(src[hi-3:hi],replacement[-3:])
            out[k]=src.copy()
            out[k][lo:hi]=replacement
    return out
