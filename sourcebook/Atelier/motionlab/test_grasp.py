"""Run with python -B -m unittest -v test_grasp."""
from dataclasses import replace
import math
import os
import unittest
print("CPU tests PID", os.getpid(), flush=True)
from grasp import FINGERS, Rod, solve, pose, points, gaps, clip, ClosedGripError


class ContactTest(unittest.TestCase):
    def test_all_phalanges_tangent(self):
        for radius in (11, 14, 18):
            rod = Rod.demo(radius)
            for f in FINGERS:
                q = solve(f, rod)
                p = points(f, q)
                for i, (a, b) in enumerate(zip(p, p[1:])):
                    self.assertAlmostEqual(math.dist(a, b), f.lengths[i], places=9)
                    dx, dy = b[0]-a[0], b[1]-a[1]
                    # Independent line distance and interior station.
                    u, v = rod.x-a[0], rod.y-a[1]
                    t = (dx*u+dy*v)/f.lengths[i]
                    self.assertTrue(6.5 < t < f.lengths[i]-6.5, (f.name, radius, i, t))
                    self.assertAlmostEqual((dx*v-dy*u)/f.lengths[i],
                                           f.radius + rod.radius + rod.gap, places=9)

    def test_open_close_hold(self):
        for radius in (11, 14, 18):
            rod = Rod.demo(radius)
            for f in FINGERS:
                q = solve(f, rod)
                for k in range(181):
                    current = pose(q, k/2)
                    self.assertGreaterEqual(min(gaps(f, current, rod)), rod.gap - 1e-8)
                    if 30 <= k/2 <= 60:
                        self.assertEqual(current, q)
                self.assertEqual(pose(q, 0), (0,0,0))
                self.assertEqual(pose(q, 90), (0,0,0))

    def test_reject_ill_posed_inputs(self):
        rod = Rod.demo(14)
        f = FINGERS[0]
        for bad in [replace(rod,x=150), replace(rod,x=0,y=0),
                    replace(rod,gap=-1), replace(rod,x=float('nan')),
                    replace(rod,radius=0), replace(rod,y=-rod.y)]:
            with self.assertRaises(ClosedGripError):
                solve(f, bad)
        with self.assertRaises(ClosedGripError):
            solve(replace(f,lengths=(26,1,2)),rod)
        with self.assertRaises(ClosedGripError):
            solve(f,rod,max_deg=(90,15,80))

    def test_clip(self):
        c = clip(Rod.demo(14))
        self.assertEqual(len(c['frames']), 91)
        self.assertEqual(len(c['bones']), 12)
        for frame in c['frames']:
            self.assertEqual(len(frame), 12)
            for w,x,y,z in frame:
                self.assertAlmostEqual(w*w+x*x+y*y+z*z,1,places=11)
                self.assertEqual((y,z), (0,0))
        self.assertEqual(c['frames'][0], c['frames'][-1])


if __name__ == '__main__':
    unittest.main()
