"""0.4.70 (A30): matrix tools, on a plane z = 2x + 3y (every interpolation should give it back) and on made-up grids."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402
from datum.graph import matrix_grid  # noqa: E402

RNG = np.random.default_rng(1)
PX, PY = RNG.uniform(0, 10, 200), RNG.uniform(0, 5, 200)
POINTS = {"name": "Points", "kind": "multi", "rows": 200, "rowTitles": [], "excluded": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Width", "Depth", "Height")],
          "cols": [[None] * 200, PX.tolist(), PY.tolist(), (2 * PX + 3 * PY).tolist()]}


def run(t, **o):
    return A.run("matrixtools", t, [], o)


def grid(**o):
    return run(POINTS, op="grid", x="1", y="2", z="3", nx=20, ny=10, **o)["table"]


def err(t):
    x, y, Z = matrix_grid(t)
    X, Y = np.meshgrid(x, y)
    return float(np.nanmax(np.abs(Z - (2 * X + 3 * Y))))


class MatrixTools(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_gridding_gives_the_plane_back(self):
        for m in ("linear", "cubic", "rbf"):
            t = grid(method=m)
            self.assertLess(err(t), 1e-6, m)
            self.assertEqual((t["kind"], t["xTitle"], t["yTitle"], t["rows"], len(t["sets"])), ("matrix", "Width", "Depth", 20, 10))
        x, y, Z = matrix_grid(grid(method="linear"))
        self.assertTrue(np.isnan(Z).any())  # outside the points' hull: empty
        self.assertFalse(np.isnan(matrix_grid(grid(method="rbf"))[2]).any())  # a radial basis fills the whole grid
        self.assertLess(err(grid(method="nearest")), 2.5)  # the nearest point: within a step

    def test_transpose_mirror_and_rotate(self):
        M = grid(method="rbf")
        x, y, Z = matrix_grid(M)
        T = run(M, op="transpose")["table"]
        np.testing.assert_allclose(matrix_grid(T)[2], Z.T)
        self.assertEqual((T["xTitle"], T["yTitle"]), ("Depth", "Width"))
        np.testing.assert_allclose(matrix_grid(run(M, op="flip", axis="x")["table"])[2], Z[:, ::-1])
        cur = M
        for _ in range(4):
            cur = run(cur, op="rotate", angle=90)["table"]
        for a, b in zip(matrix_grid(cur), (x, y, Z)):
            np.testing.assert_allclose(a, b)  # four quarter turns: where it started
        r = matrix_grid(run(M, op="rotate", angle=90)["table"])
        cx, cy = (x[0] + x[-1]) / 2, (y[0] + y[-1]) / 2
        i, j = np.argmin(abs(r[0] - (cx - (y[2] - cy)))), np.argmin(abs(r[1] - (cy + (x[3] - cx))))
        self.assertAlmostEqual(r[2][j, i], Z[2, 3])  # (x, y) → (cx − (y − cy), cy + (x − cx))
        np.testing.assert_allclose(matrix_grid(run(M, op="rotate", angle=180)["table"])[2], Z[::-1, ::-1])

    def test_expand_shrink_crop_and_profile(self):
        M = grid(method="rbf")
        e = run(M, op="expand", factor=2)["table"]
        self.assertEqual((e["rows"], len(e["sets"])), (39, 19))
        self.assertLess(err(e), 1e-6)  # a plane, interpolated linearly: still the plane
        s = matrix_grid(run(M, op="shrink", factor=2)["table"])
        self.assertEqual(s[2].shape, (5, 10))
        self.assertAlmostEqual(s[2][0, 0], 2 * s[0][0] + 3 * s[1][0])  # block means of a plane lie on it
        c = run(M, op="crop", xmin=2, xmax=6)
        self.assertEqual(matrix_grid(c["table"])[2].shape, (10, 8))
        p = run(M, op="profile", x0=1, y0=1, x1=9, y1=4, n=5)["table"]
        np.testing.assert_allclose(p["cols"][1], [2 * a + 3 * b for a, b in zip(np.linspace(1, 9, 5), np.linspace(1, 4, 5))])
        self.assertAlmostEqual(p["cols"][0][-1], np.hypot(8, 3))  # X is the distance along the line

    def test_messages(self):
        with self.assertRaises(ValueError):
            run(POINTS, op="transpose")  # not a matrix
        with self.assertRaises(ValueError):
            run(POINTS, op="grid")  # no columns chosen
        self.assertEqual(run(POINTS, x="1", y="2", z="3")["title"], "Gridding")  # no tool chosen: gridding, on scattered points


if __name__ == "__main__":
    unittest.main()
