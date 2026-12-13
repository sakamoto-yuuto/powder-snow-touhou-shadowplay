"""Invert look/core.framecam. Coordinates are cm, right handed, Z-up."""
from pathlib import Path
from typing import NamedTuple
import sys
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from tracks import END, FPS, ROOT, TAGS, sha, matq, qmat, cutmask, spans, visibility, reduce_keys

W, H, SENSOR = 1920, 1080, 36.
ASPECT = W/H
ORDER = 'WSYRGBTP'  # T appears separately in split-screen shots. Keep the main performer.


class Track(NamedTuple):
    f: np.ndarray
    matrix: np.ndarray
    root: np.ndarray


def read(files):
    parts = {tag: [] for tag in TAGS}
    for file in files:
        with np.load(file, allow_pickle=False) as a:
            for tag in TAGS:
                f = a[tag+'_f']
                m = a[tag+'_cam'].astype(float)
                world = a[tag+'_world'].astype(float)
                loc = a[tag+'_l'].astype(float)
                if f.ndim != 1 or not np.issubdtype(f.dtype, np.integer) or not np.all((f >= 0) & (f < END)):
                    raise ValueError(f'{file} {tag}: expected absolute integer frames')
                if m.shape != (len(f),4,4) or world.shape != m.shape or loc.shape != (len(f),3):
                    raise ValueError(f'{file} {tag}: inconsistent world, camera or root shapes')
                root = (world[:,:3,:3] @ loc[:,:,None])[:,:,0] + world[:,:3,3]
                if not np.isfinite(root).all():
                    raise ValueError(f'{file} {tag}: nonfinite root')
                if len(f):
                    parts[tag].append(Track(f,m,root))
    table = {}
    for tag in ORDER:
        if not parts.get(tag):
            continue
        tr = Track(*(np.concatenate(vals) for vals in zip(*parts[tag])))
        if np.any(np.diff(tr.f) <= 0):
            raise ValueError(tag + ': overlapping or unordered footage')
        table[tag] = tr
    if not table:
        raise ValueError('no camera data')
    return table


def add_inserts(table):
    with np.load(D / 'inserts.npz', allow_pickle=False) as a:
        for key, digest in zip(a['files'], a['hashes']):
            if sha(ROOT/key) != digest:
                raise ValueError(f'Run inserts.py to refresh {key}')
        f = a['f']
        if any(len(np.intersect1d(t.f,f)) for t in table.values()):
            raise ValueError('piano insert overlaps a performer')
        table['P'] = Track(f, a['matrix'].astype(float),
                           np.tile([0.,-100.,87.], (len(f),1)))


def solve(matrix):
    """Recover native camera transform, intrinsics, clips and signed X scale.

    The clip W row supplies the backward optical axis and axial location in
    perspective. Its projection onto each raster row gives the off-axis shift.
    Orthographic camera origins along the viewing ray and the shift/XY split
    are ambiguous. Take shift=0 and choose a convenient 2,000 cm near plane,
    moving the eye along the optical axis to preserve BOTH original planes.
    """
    m = np.asarray(matrix, dtype='f8').copy()
    if m.ndim != 3 or m.shape[1:] != (4,4) or not len(m) or not np.isfinite(m).all():
        raise ValueError('expected N finite 4×4 matrices')
    norm = lambda row: np.linalg.norm(row, axis=-1)
    o = norm(m[:,3,:3]) < 1.e-10
    factor = np.where(o, m[:,3,3], norm(m[:,3,:3]))
    if np.min(factor) < 1.e-12:
        raise ValueError('invalid homogeneous row')
    m /= factor[:,None,None]
    n = len(m)
    zrow = np.where(o[:,None], m[:,2,:3], m[:,3,:3])
    if np.min(norm(zrow)) < 1.e-12:
        raise ValueError('missing optical axis')
    z = -zrow / norm(zrow)[:,None]
    offset = -np.einsum('nij,nj->ni',m[:,:2,:3],z)
    offset[o] = 0.
    raster = m[:,:2] - offset[:,:,None] * m[:,None,3]
    gain = norm(raster[:,:,:3])
    if np.min(gain) < 1.e-10 or np.max(np.abs(gain[:,1]/gain[:,0]-ASPECT)) > 3.e-5:
        raise ValueError('degenerate or non-16:9 source')
    axes = raster[:,:,:3]/gain[:,:,None]
    basis = np.concatenate((axes,z[:,None]), axis=1)
    if np.max(np.abs(basis @ basis.swapaxes(1,2) - np.eye(3))) > 3.e-5:
        raise ValueError('sheared source projection')
    # Fit the nearest orthogonal basis, keeping principal-axis reflections.
    u, _, vh = np.linalg.svd(basis)
    basis = u @ vh
    flip = np.linalg.det(basis) < 0.
    rotation = basis.swapaxes(1,2).copy()
    rotation[flip,:,0] *= -1.
    eye = np.empty((n,3))
    eye[:,:2] = -raster[:,:,3] / gain
    eye[:,2] = m[:,3,3]
    clip = np.empty((n,2))
    if o.any():
        k = norm(zrow[o])
        clip[o,0] = 2000.
        clip[o,1] = clip[o,0] + 2./k
        eye[o,2] = clip[o,0] + (1.+m[o,2,3])/k
    if (~o).any():
        p = m[~o]
        b = np.sum(p[:,2,:3] * p[:,3,:3], 1)
        g = b * p[:,3,3] - p[:,2,3]
        if np.any(b <= 1.) or np.any(g <= 0.):
            raise ValueError('invalid perspective depth range')
        clip[~o] = np.column_stack((g/(b+1), g/(b-1)))
    if np.any(clip[:,0] <= 0) or np.any(clip[:,1] <= clip[:,0]):
        raise ValueError('nonpositive clip volume')
    return dict(ortho=o, flip=flip, q=matq(rotation),
                loc=np.einsum('nij,ni->nj', basis, eye),
                shift=offset*[-.5, -.5/ASPECT], lens=gain[:,0]*(SENSOR/2),
                width=2/gain[:,0], clip=clip)


def compose(p):
    """Forward clip matrix for offline verification of the Blender parameters."""
    n = len(p['q'])
    out = np.zeros((n,4,4))
    v = np.broadcast_to(np.eye(4),out.shape).copy()
    v[:,:3,:3] = qmat(p['q']).swapaxes(1,2)
    v[p['flip'],0] *= -1
    v[:,:3,3] = -np.einsum('nij,nj->ni',v[:,:3,:3],p['loc'])
    o = p['ortho']
    a,b = p['clip'].T
    out[:,0,0] = np.where(o, 2/p['width'], 2*p['lens']/SENSOR)
    out[:,1,1] = out[:,0,0] * ASPECT
    out[:,2,2] = -np.where(o, 2., a+b)/(b-a)
    out[:,2,3] = -np.where(o, a+b, 2*a*b)/(b-a)
    out[o,3,3] = 1.
    out[~o,3,2] = -1.
    out[:,:2] += (p['shift']*[-2., -2.*ASPECT])[:,:,None] * out[:,None,3]
    return out @ v


def project(m, points):
    p = np.asarray(points)
    q = np.einsum('...ij,...j->...i',m[...,:,:3], p) + m[...,3]
    return (q[...,:2] / q[...,3:4] * [.5,-.5] + .5) * [W,H]


def choose(table):
    """Return primary, actors sharing that projection, and all recorded actors."""
    rows = [{} for _ in range(END)]
    for tag in ORDER:
        if tag in table:
            for f, m in zip(table[tag].f, table[tag].matrix):
                rows[f][tag] = m
    out = []
    for row in rows:
        if not row:
            out.append(('', '', ''))
        else:
            tag = next(iter(row))
            same = ''.join(t for t,m in row.items() if t == tag or np.array_equal(m,row[tag]))
            out.append((tag, same, ''.join(row)))
    return out


BLANK = '00 • No recorded view'


class CameraTrack(NamedTuple):
    name: str
    tag: str
    f: np.ndarray
    matrix: np.ndarray
    root: np.ndarray
    values: dict


def split(table, plan):
    cameras = []
    names = [BLANK]*END
    for tag,tr in table.items():
        p = solve(tr.matrix)
        for is_ortho in [False, True]:
            for is_flip in [False, True]:
                k = (p['ortho'] == is_ortho) & (p['flip'] == is_flip)
                if not np.any(k):
                    continue
                name = tag + ' • ' + ('Orthographic' if is_ortho else 'Perspective')
                if is_flip:
                    name += ' | Mirror X'
                values = {key:v[k] for key,v in p.items()}
                cameras.append(CameraTrack(name,tag,tr.f[k],tr.matrix[k],tr.root[k],values))
                for f in tr.f[k]:
                    if plan[f][0] == tag:
                        names[f] = name
    assert all((n == BLANK) == (not r[0]) for n,r in zip(names,plan))
    return cameras, names


def cuts():
    cue = {}
    for line in (ROOT/'cuts/film.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.strip():
            time, code, *_ = line.split()
            cue[round(float(time)*FPS)] = code
    if list(cue)[0] != 0 or sorted(cue) != list(cue):
        raise ValueError('invalid cue sheet')
    return cue


def timeline(plan, cue, names=None):
    """Inclusive runs, including sheet cuts even when the camera stays put."""
    out = []
    if names is None:
        names = [r[0] for r in plan]
    for f, (tag, same, live) in enumerate(plan):
        if f in cue:
            code = cue[f]
        if f in cue or plan[f-1] != plan[f] or names[f-1] != names[f]:
            if out:
                out[-1]['last'] = f-1
            out.append(dict(first=f, last=END-1, cue=code, owner=tag,
                            on_screen=same, recorded=live, camera=names[f]))
    return out
