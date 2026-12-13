"""CPU-only regression check. No output files and no OpenGL context."""
import numpy as np

import crystal
import directions
import gaze
import hall
import kinematics as kin
import lighting
import programs
import surface
import variation


def geometry():
    vertices, indices, report = hall.assemble()
    assert len(vertices) == 173356 and len(indices) == 232968
    assert len(report['fixtures']) == 108 and report['min_corner_dot'] > .075
    points, tris, corners = crystal.gem()
    assert points.shape == (1560, 3) and tris.shape == (2808, 3)
    assert corners.shape == (8424, 7)
    np.testing.assert_allclose(corners[:, :3], points[tris.ravel()], atol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(corners[:, 3:6], axis=1), 1., atol=1e-6)
    print('PASS | hall, 108 fixtures, crystal')


def expressions():
    for profile in ('Y', 'R'):
        model = surface.Skull(profile, gaze.recess).model()
        poses = model.states()
        assert poses.shape == (4, 52463, 3) and np.isfinite(poses).all()
        edges = [(face[i-1], face[i]) for face in model.faces for i in range(len(face))]
        directed = set(edges)
        assert len(edges) == len(directed) and all((b, a) in directed for a, b in directed)
        assert len(model.verts) - len(edges)//2 + len(model.faces) == 2
        assert all(np.max(abs(p - poses[0])) > .01 for p in poses[1:])
        left, right = variation.displacement(profile, poses[1])
        assert left[:, 0].min() < -1 and right[:, 0].max() > 1
        assert not np.any(right[poses[1, :, 2] >= 145.49])
        print(f'PASS | {profile} | {poses.shape[1]} vertices, 4 mouth shapes, 2 profile corrections')


def cameras():
    assert len(directions.CUTS) == 30 and directions.FRAMES == 6120
    seen = set()
    for k in range(directions.FRAMES):
        cam = directions.camera_at(k)
        seen.add(cam['cut'])
        frame = np.array([cam['right'], cam['up'], cam['normal']])
        assert np.max(abs(frame @ frame.T - np.eye(3))) < 1.e-10
        centre = directions.projection(cam) @ np.append(cam['aim'], 1.)
        assert centre[3] > 0 and np.max(abs(centre[:2] / centre[3])) < 1.e-5
        assert abs(centre[2]) < centre[3]
        cue = lighting.lamps(k)
        assert abs(np.linalg.norm(cue['sun']) - 1.) < 1e-6 and 0 < cue['warmth'] < 1.
    assert seen == set(range(30))
    for n, channel in [(6, 'Y'), (22, 'R')]:
        k = directions.CUTS[n-1].i
        one = directions.camera_at(k, hands={channel: np.zeros(3)})
        two = directions.camera_at(k, hands={channel: np.ones(3)})
        np.testing.assert_allclose(two['aim'] - one['aim'], np.ones(3))
    print('PASS | 30 cuts, 6120 camera transforms and lighting cues, 2 hand tracking shots')


def grip():
    elbow, wrist, palm, head, tip, *frames = kin.sample((13., 32., 17., 38., 20., 4., -8.))
    for axes in frames:
        np.testing.assert_allclose(axes.T @ axes, np.eye(3), atol=1e-12)
        assert np.linalg.det(axes) > .999999
    lengths = [np.linalg.norm(d) for d in (elbow - kin.A, wrist - elbow, head - palm, tip - palm)]
    np.testing.assert_allclose(lengths, [kin.L, kin.M, kin.mic_axis, 10.4])
    print('PASS | arm lengths and microphone basis')


def shader_sources():
    groups = dict(programs.programs())
    assert len(groups) == 16 and 'uniform vec3 viewer;' in groups['actor']['fragment_shader']
    for stages in groups.values():
        for code in stages.values():
            assert code.startswith('#version 430') and 'void main' in code
    print('PASS | 16 GLSL source groups assembled (no GPU compilation)')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions before running this check.')
    geometry()
    expressions()
    cameras()
    grip()
    shader_sources()
