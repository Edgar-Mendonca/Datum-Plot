"""0.6.42 (DP-032): contour lines on a 3D surface on a bounded grid whatever the data's size, a gap leaving only its
neighbours without lines, and the data's grid lines painted every nth line as set (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph, three  # noqa: E402


def matrix(n, gap=False):
    x, y = np.linspace(0, 4, n), np.linspace(0, 3, n)
    Z = np.array([[np.sin(a) * np.cos(b) * 3 for a in x] for b in y])
    if gap:
        Z[n // 2, n // 2] = np.nan
    return {"kind": "matrix", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": f"{v:g}", "entry": "rep", "reps": 1} for v in y], "cols": [list(x)] + [list(r) for r in Z]}


def faces(n, gap=False, **look):
    f, ax, _, _ = graph.figure(matrix(n, gap), {"column": "surface", "plot": {"surfaceContours": True, "edge": "#FF0000", **look}, "width": 90, "height": 70})
    fc = ax.collections[0].get_facecolor()
    return len(fc), int(np.isclose(fc[:, :3], [1, 0, 0], atol=1e-6).all(1).sum())


class SurfaceLines(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_bounded_whatever_the_size(self):
        small, large = faces(11), faces(301)
        self.assertLessEqual(small[0], three.CELLS ** 2)
        self.assertLessEqual(large[0], three.CELLS ** 2)  # 300 × 300 = 90 000 cells before
        self.assertGreater(large[1], 100)  # lines drawn

    def test_a_gap_keeps_the_lines(self):
        n, lines = faces(25, gap=True)
        self.assertGreater(lines, 100)  # one empty value used to turn every line off
        self.assertLess(n, faces(25)[0])  # the cells around it are left out

    def test_grid_lines_every_nth(self):
        x, y = np.linspace(0, 4, 21), np.linspace(0, 3, 21)
        X, Y = np.meshgrid(x, y)
        _, _, Zf, (iy, ix) = three.resample(X, Y, X * Y)
        self.assertEqual(Zf.shape, (101, 101))
        self.assertEqual(list(ix[:3]), [0, 5, 10])  # the data's columns fall on the fine grid's
        self.assertTrue(np.allclose(Zf[iy][:, ix], X * Y))  # through the data's own values
        self.assertIsNone(three.resample(X[:, ::-1], Y, X * Y))  # X not increasing: no resampling


if __name__ == "__main__":
    unittest.main()
