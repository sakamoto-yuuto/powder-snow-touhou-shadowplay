"""Small synthetic numeric checks. No capture files, character assets or images."""
import unittest
import numpy as np
from unittest.mock import patch
import powder_motion as pm


class MotionTest(unittest.TestCase):
    def test_basis_roundtrip(self):
        g = pm.rig(
            ["root", "link", "tip"],
            [-1, 0, 1],
            [[0, 0, 0], [0, 0, 2], [0, 3, 2]],
            [[0, 0, 1], [0, 3, 2], [0, 4, 2]],
            pm.rx([0, 30, 60]),
        )
        m = dict(root=pm.I, link=pm.rz([165, 179, 182, 193]), tip=pm.ry([15, 23, 28, 34]))
        q = pm.bindbasis(g, m)
        loc = np.arange(12).reshape(4, 3)
        p, back = pm.decode(g, q, loc)
        self.assertTrue(np.all((q[1:] * q[:-1]).sum(axis=-1) > 0))
        np.testing.assert_allclose(p["tip"], pm.fk(g, m)["tip"] + loc, atol=1e-6)
        np.testing.assert_allclose(back["tip"], m["tip"], atol=1e-6)

    def test_contact(self):
        shoe = np.array([[-1, 0, -2], [1, 0, -2]], float)
        loc = np.zeros((9, 3))
        loc[:, 0] = np.arange(9) * 0.1
        loc[:, 2] = 2
        r = np.tile(pm.I, (9, 1, 1))
        before = pm.audit(shoe, r, loc)
        np.testing.assert_allclose(before["loaded_p95_cm_s"], 6)
        target = pm.lock_sole(shoe, r, loc)
        self.assertLess(pm.audit(shoe, r, target)["loaded_p95_cm_s"], 0.03)
        self.assertAlmostEqual(loc[0, 0], 0)
        loc[:, 2] += 5
        self.assertIsNone(pm.audit(shoe, r, loc)["loaded_p95_cm_s"])
        np.testing.assert_allclose(pm.lock_sole(shoe, r, loc), loc)

    def test_rolling_pivot(self):
        v = np.array([[-1, 0, 0], [1, 0, 0]], float)
        r = pm.ry([-30, 30])
        loc = np.zeros((2, 3))
        loc[:, 2] = 0.5
        self.assertAlmostEqual(pm.audit(v, r, loc)["loaded_p95_cm_s"], 0)
        np.testing.assert_allclose(pm.lock_sole(v, r, loc), loc, atol=1e-10)

    def test_two_link(self):
        g = pm.rig(
            ["root", "thigh.L", "shin.L", "foot.L"],
            [-1, 0, 1, 2],
            [[0, 0, 0], [0, 0, 2], [0, 0, 1], [0, 0, 0]],
            [[0, 0, 1], [0, 0, 1], [0, 0, 0], [0, 1, 0]],
            np.tile(pm.I, (4, 1, 1)),
        )
        m = {k: np.tile(pm.I, (2, 1, 1)) for k in g.names}
        pm.ik(g, m, ".L", np.zeros((2, 3)), np.array([[1, 0, 1], [0, 0, -10]]), np.ones(2))
        p = pm.fk(g, m)
        np.testing.assert_allclose(p["foot.L"][0], [1, 0, 1], atol=1e-7)
        np.testing.assert_allclose(pm.norm(p["foot.L"] - p["shin.L"]), 1)
        self.assertGreater(p["foot.L"][1, 2], 0)

    def test_invalid_rig(self):
        with self.assertRaises(ValueError):
            pm.rig(
                ["root", "bad"],
                [-1, 1],
                np.zeros((2, 3)),
                np.ones((2, 3)),
                np.tile(pm.I, (2, 1, 1)),
            )

    def test_static_pipeline(self):
        names = ["root", "pelvis", "spine", "chest", "neck", "head"]
        parents = [-1, 0, 1, 2, 3, 4]
        h = [[0, 0, 0], [0, 0, 80], [0, 0, 94], [0, 0, 115], [0, 0, 126], [0, 0, 140]]
        tails = [[0, 0, 1]] + h[2:] + [[0, 0, 150]]
        n = 24
        positions = {}
        soles = {}
        for side, x, label in [(".L", 1, "Left"), (".R", -1, "Right")]:
            j = len(names)
            names.extend(
                k + side for k in ("clav", "upper_arm", "forearm", "hand", "thigh", "shin", "foot")
            )
            parents.extend([3, j, j + 1, j + 2, 1, j + 4, j + 5])
            arm = [
                [0, 0, 119],
                [12 * x, 0, 119],
                [35 * x, 0, 119],
                [58 * x, 0, 119],
                [65 * x, 0, 119],
            ]
            leg = [[8 * x, 0, 80], [8 * x, 0, 42], [8 * x, 0, 4], [8 * x, -9, 4]]
            h.extend(arm[:-1] + leg[:-1])
            tails.extend(arm[1:] + leg[1:])
            soles[side] = np.array([[0, 3, -4], [0, -9, -4]])
            positions[label + "Foot"] = np.tile(leg[2], (n, 1))
        g = pm.rig(names, parents, h, tails, np.tile(pm.I, (len(names), 1, 1)), soles)
        r = {b: np.tile(pm.I, (n, 1, 1)) for b in names[1:] + ["wrist.L", "wrist.R"]}
        source = (r, np.tile(h[1], (n, 1)), 76.0, 60, positions)
        with patch.dict(pm.WINDOWS, {"test": ("B03", 0, 0.3, "synthetic")}), patch.object(
            pm, "_read_bvh", return_value=source
        ):
            a = pm.normalize("test", ".")
        m, loc = pm.solve(g, a)
        q = pm.bindbasis(g, m)
        self.assertEqual(q.shape, (19, 20, 4))
        self.assertTrue(np.isfinite(q).all())
        self.assertGreaterEqual(pm.groundpoints(g, m, loc)[..., 2].min(), -1e-7)
        p, _ = pm.decode(g, q, loc)
        np.testing.assert_allclose(p["foot.L"], pm.fk(g, m)["foot.L"] + loc, atol=1e-5)

    def test_catalog(self):
        self.assertEqual(len(pm.WINDOWS), 36)
        self.assertEqual(pm.WINDOWS["arrive"][0], "B02")
        with self.assertRaises(KeyError):
            pm.normalize("missing", ".")


if __name__ == "__main__":
    unittest.main()
