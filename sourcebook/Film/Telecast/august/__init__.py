"""TV epilogue. dress() draws into the caller's current depth pass."""
from functools import lru_cache
from pathlib import Path
import numpy as np
from .tailor import cap, trim_faces, trim_vertices

@lru_cache(None)
def _track():
    with np.load(Path(__file__).with_name('wind.npz')) as data:
        return data['guide'],float(data['time'][0])

def guide(t):
    keys,start=_track()
    x=max(0.,min(len(keys)-1.,(float(t)-start)*60))
    i=min(int(x),len(keys)-2)
    s=np.float32(x-i)
    return keys[i]+(keys[i+1]-keys[i])*s

def dress(g,p,c,t):
    """Draw one race.run actor and its 3D accessories. t is the F source time."""
    from gpu import Mesh
    g.draw(p,c,.8)
    if p.who=='B':
        label='august.peak'
        if label not in g.model:
            g.model[label]=Mesh(g,label,cap())
        g.model[label].hard(c@p.world@p.skin[5],t)
    elif p.who=='G':
        label='august.tresses'
        xyz=trim_vertices(guide(t))
        faces,inks=trim_faces()
        n=len(xyz)
        if label not in g.model:
            md=dict(verts=xyz,tris=faces,part=np.zeros(n),value=inks)
            g.model[label]=Mesh(g,label,md)
        mesh=g.model[label]
        stream=np.zeros((n,7),'f4')
        stream[:,:3]=xyz
        stream[:,3]=inks
        mesh.buffers[1].write(stream)
        mesh.hard(c@p.world@p.skin[3],t)
