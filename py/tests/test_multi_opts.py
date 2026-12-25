"""0.6.28 (#142): 3D axis titles (ignored before), contour levels, the scatter matrix, bubbles and vector fields
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(9)
N = 24
M = {"kind": "multi", "rows": N, "excluded": [], "rowTitles": [f"S{i}" for i in range(N)],
     "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate("PQRS")],
     "cols": [[None] * N] + [list(RNG.random(N) * 10 + 1) for _ in range(4)]}
xs, ys = np.linspace(-2, 2, 15), np.linspace(-2, 2, 12)
MT = {"kind": "matrix", "rows": 15, "excluded": [], "rowTitles": [], "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in ys],
      "cols": [list(xs)] + [list(xs * y) for y in ys]}


def fig(t, g):
    f, ax, leg, _ = graph.figure(t, dict(g, width=90, height=75))
    f.canvas.draw()
    return f, ax, leg


class Multi(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_3d_axis_titles(self):  # ignored before
        for col in ("scatter3d", "line3d", "trisurf"):
            _, ax, _ = fig(M, {"column": col, "x": {"title": "Width"}, "y": {"title": "Depth"}, "z": {"title": "Mass"}})
            self.assertEqual((ax.get_xlabel(), ax.get_ylabel(), ax.get_zlabel()), ("Width", "Depth", "Mass"), col)
        _, ax, _ = fig(M, {"column": "scatter3d"})
        self.assertEqual(ax.get_xlabel(), "P")  # the variable's name, as before

    def test_contour_levels(self):
        self.assertEqual(graph.contour_levels("0:2:6", 12, None), [0, 2, 4, 6])
        self.assertEqual(graph.contour_levels("10, 0; 5", 12, None), [0.0, 5.0, 10.0])
        self.assertEqual(graph.contour_levels("x", 12, None), 12)
        _, ax, _ = fig(MT, {"column": "contour", "plot": {"levelsList": "-3:1:3", "contour": "lines", "negDash": True, "labels": True, "decimals": 1}})
        cs = [c for c in ax.collections if type(c).__name__ == "QuadContourSet"][0]
        self.assertEqual(list(cs.levels), [-3, -2, -1, 0, 1, 2, 3])
        self.assertEqual(["--" if d[1] else "-" for d in cs.get_linestyles()], ["--"] * 3 + ["-"] * 4)
        self.assertTrue(all(t.get_text().endswith(".0") for t in ax.texts))

    def test_scatter_matrix(self):
        f, ax, _ = fig(M, {"column": "matrix", "plot": {"diag": "name", "upper": "scatter", "fit": True}})
        texts = [t.get_text() for a in f.axes for t in a.texts]
        self.assertEqual(sorted(texts), list("PQRS"))  # names, no r
        self.assertEqual(sum(1 for a in f.axes for ln in a.lines if len(ln.get_xdata()) == 2), 12)  # a fit in every scatter
        f, _, _ = fig(M, {"column": "matrix", "plot": {"fixedR": True, "decimals": 3}})
        rs = [t for a in f.axes for t in a.texts if t.get_text().startswith("r =")]
        self.assertEqual(len({t.get_fontsize() for t in rs}), 1)
        self.assertTrue(all(len(t.get_text().split(".")[1]) == 3 for t in rs))
        f, _, _ = fig(M, {"column": "matrix"})
        self.assertIn("P", [a.get_ylabel() for a in f.axes])  # the first row's label

    def test_bubbles(self):
        _, ax, leg = fig(M, {"column": "bubble", "palette": "#0072B2", "plot": {"key": "off", "rowLabels": "show", "minSize": 10, "sizeBy": "diameter", "color": "#0072B2"}})
        self.assertIsNone(leg)
        self.assertEqual(len([t for t in ax.texts if t.get_text().startswith("S")]), N)
        s = ax.collections[0].get_sizes()
        self.assertGreaterEqual(s.min(), 100)

    def test_vectors(self):
        _, ax, _ = fig(M, {"column": "vector", "plot": {"pivot": "middle", "head": 2, "refArrow": 5}})
        q = [c for c in ax.collections if type(c).__name__ == "Quiver"][0]
        self.assertEqual(q.pivot, "middle")
        self.assertEqual(q.headwidth, 6)
        self.assertTrue([a for a in ax.artists if type(a).__name__ == "QuiverKey"] or [c for c in ax.get_children() if type(c).__name__ == "QuiverKey"])
        _, ax, _ = fig(M, {"column": "vector", "plot": {"unit": True}})
        q = [c for c in ax.collections if type(c).__name__ == "Quiver"][0]
        self.assertAlmostEqual(float(np.ptp(np.hypot(q.U, q.V))), 0.0)


if __name__ == "__main__":
    unittest.main()
