"""Tests against the film's own projection and literal world points."""
import io
import sys
import unittest
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1] / 'look'))
from core import camera
from optics import solve, compose, project, timeline, choose, Track, END, TAGS, read, split, BLANK


class NativeCamera(unittest.TestCase):
    def projections(self, d, flip):
        w = 39 if d == 0 else 53
        near, far = (2182, 2435) if d == 0 else (d - 51, d + 139)
        m = camera((4, -31, 137), 33, -11, w, (.39, .63), d, 3.6, near, far)
        if flip:
            m[0] *= -1.
        params = solve(m[None])
        self.assertEqual(bool(params['ortho'][0]), d == 0)
        self.assertEqual(bool(params['flip'][0]), flip)
        copy = compose(params)
        np.testing.assert_allclose(copy, m[None], rtol=5e-10, atol=1.e-8)
        p = np.array([[4., -31., 137.], [3., -30., 136.]])
        np.testing.assert_allclose(project(m, p), project(copy[0], p), atol=1.e-7)
        np.testing.assert_allclose(project(m, p)[0], [1920*(.61 if flip else .39), 1080*.63], atol=1.e-7)
        if d:
            np.testing.assert_allclose(params['shift'][0], [-.11 if flip else .11, .13*9/16])
            np.testing.assert_allclose(params['lens'][0], 36*d/w)
            np.testing.assert_allclose(params['clip'][0], [near, far], rtol=1.e-8)
        else:
            np.testing.assert_allclose(params['width'][0], w)
            np.testing.assert_allclose(params['shift'][0], 0)

    def test_projection(self):
        for d in [0, 173, 11111]:
            for flip in [True, False]:
                with self.subTest(d=d, flip=flip):
                    self.projections(d, flip)

    def test_non_camera(self):
        m = camera((0, 0, 0), dist=200)
        m[1] += .02 * m[0]
        for bad in [m, np.zeros((4,4)), np.full((4,4), np.nan)]:
            with self.assertRaises(ValueError):
                solve(bad[None])

    def test_reader_excludes_supplemental_tracks(self):
        # Source rolls contain only actors. Instrument-only P is filled later.
        payload = {}
        for who in TAGS:
            n = 2 if who == 'S' else 0
            m = np.repeat(camera((0,0,80), dist=200)[None],n,axis=0)
            m[1:,0] *= -1
            payload[who+'_f'] = np.arange(n, dtype='i4')
            payload[who+'_cam'] = m
            payload[who+'_world'] = np.repeat(np.eye(4)[None],n,axis=0)
            payload[who+'_l'] = np.zeros((n,3))
        buffer = io.BytesIO()
        np.savez(buffer,**payload)
        buffer.seek(0)
        table = read([buffer])
        self.assertEqual(list(table), ['S'])
        cams, active = split(table,choose(table))
        self.assertEqual(len(cams),2)
        self.assertNotIn('Mirror',active[0])
        self.assertIn('Mirror',active[1])
        self.assertEqual(active[2],BLANK)
        buffer.seek(0)
        with self.assertRaisesRegex(ValueError,'overlapping'):
            read([buffer,io.BytesIO(buffer.getvalue())])

    def test_directory(self):
        a = camera((0, 0, 0), dist=200)
        b = camera((0, 0, 0), dist=400)
        z = np.array([0., 0., 0.])
        table = {
          "T": Track(np.array([1,2,3,7]), np.array([a,b,a,a]), np.tile(z, (4,1))),
          "W": Track(np.array([1,2]), np.array([a,a]), np.tile(z, (2,1))),
        }
        plan = choose(table)
        self.assertEqual(len(plan), END)
        self.assertEqual(tuple(plan[0]), ('', '', ''))
        self.assertEqual(tuple(plan[1]), ('W', 'WT', 'WT'))
        self.assertEqual(tuple(plan[2]), ('W', 'W', 'WT'))
        self.assertEqual(tuple(plan[3]), ('T', 'T', 'T'))
        self.assertEqual(tuple(plan[4]), ('', '', ''))
        self.assertEqual(tuple(plan[7]), ('T', 'T', 'T'))
        shots = timeline(plan, {0:'a', 6:'b'})
        np.testing.assert_equal([r['first'] for r in shots], [0,1,2,3,4,6,7,8])
        self.assertEqual(shots[-1]['last'], END-1)


if __name__ == '__main__':
    unittest.main()
