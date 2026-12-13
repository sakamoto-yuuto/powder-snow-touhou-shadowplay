"""Three-link tangent IK in each finger's flexion plane. Units mm, rad, 60 Hz."""
from dataclasses import dataclass, asdict
from math import asin, atan2, cos, sin, hypot, isfinite, radians, sqrt, tau
from pathlib import Path
import json
import os


@dataclass(frozen=True)
class Finger:
    name: str
    base_x: float
    z: float
    radius: float
    lengths: tuple[float, float, float]


@dataclass(frozen=True)
class Rod:
    x: float
    y: float
    radius: float
    gap: float = .35

    @classmethod
    def demo(cls, radius=14):
        return cls(13., radius+8.3, radius)


# Lengths rounded to 0.1 mm from the local Y left hand. Bases and radii are examples.
FINGERS = (Finger('index', -.2, 21, 6., (27.6,20.3,20.2)),
           Finger('middle', .6, 7, 6.2, (30.2,22.3,22.5)),
           Finger('ring', 0., -7, 6., (28.4,21.,21.5)),
           Finger('little', .9,-21,5.5, (23.7,17.5,18.1)))


class ClosedGripError(ValueError):
    """No accepted full contact in the chosen curl direction."""


def solve(f: Finger, rod: Rod, max_deg=(85,105,80)):
    """Return three local +X bend angles in radians, reject an invalid contact."""
    if len(f.lengths)!=3 or len(max_deg)!=3 or not all(map(isfinite, (
            *f.lengths, *max_deg, f.base_x, f.z, f.radius, rod.x, rod.y,
            rod.radius, rod.gap))) or min(*f.lengths, *max_deg, rod.radius, f.radius)<=0 or rod.gap<0:
        raise ClosedGripError('Expected positive dimensions and limits, finite data, gap >= 0')
    x, y, prev = f.base_x, 0., 0.
    r = rod.radius + rod.gap + f.radius
    angles = []
    for j, (length, limit) in enumerate(zip(f.lengths, max_deg)):
        dx, dy = rod.x-x, rod.y-y
        d = hypot(dx, dy)
        if d <= r or sqrt((d-r)*(d+r)) >= length:
            raise ClosedGripError(f'{f.name}.{j+1}: tangency outside this link')
        theta = atan2(dy, dx) - asin(r/d)
        dq = atan2(sin(theta-prev),cos(theta-prev))
        if not -1e-10 <= dq <= radians(limit)+1e-10:
            raise ClosedGripError(f'{f.name}.{j+1}: bend limit')
        angles.append(max(0.,dq))
        x += length*cos(theta)
        y += length*sin(theta)
        prev = theta
    return tuple(angles)


def points(f, q):
    p = [(f.base_x,0.)]
    theta = 0.
    for a,L in zip(q,f.lengths,strict=True):
        theta += a
        p.append((p[-1][0]+L*cos(theta),p[-1][1]+L*sin(theta)))
    return p


def gaps(f, q, rod):
    """Signed clearance of finite capsule segments against an infinite cylinder."""
    p = points(f,q)
    result = []
    for (x,y), (u,v) in zip(p,p[1:]):
        a,b = u-x,v-y
        t = min(1.,max(0.,((rod.x-x)*a+(rod.y-y)*b)/(a*a+b*b)))
        result.append(hypot(x+t*a-rod.x,y+t*b-rod.y)-rod.radius-f.radius)
    return result


def pose(q, frame):
    """Synthetic close-hold-release. Distal onset lags the proximal by 4 frames."""
    now = min(frame, 90-frame)
    def ease(delay):
        t = min(1.,max(0.,(now-delay)/(30-delay)))
        return t*t*t*(10+t*(-15+6*t))
    return tuple(a*ease(i*2) for i,a in enumerate(q))


def clip(rod, fingers=FINGERS):
    qs = [solve(f,rod) for f in fingers]
    names = [f'{f.name}.{i:02d}.L' for f in fingers for i in (1,2,3)]
    frames = [[(cos(a/2),sin(a/2),0.,0.) for q in qs for a in pose(q,t)]
              for t in range(91)]
    return dict(fps=60, units='mm', order='wxyz', rod=asdict(rod),
                fingers=[asdict(f) for f in fingers], bones=names, frames=frames)


if __name__=='__main__':
    p = Path(__file__).with_name('clip.json')
    p.write_text(json.dumps(clip(Rod.demo())), encoding='utf-8')
    print('CPU PID', os.getpid(), p)
