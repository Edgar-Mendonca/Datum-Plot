"""0.6.34 (#142): ternary colours, names, grid, scale and joining; 3D scatter shadows and drop plane; 3D lines per group
with their ends and arrows; scatter margins' size, bins and colour (made-up data)."""
import os
import sys
import unittest
import warnings
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(34)
N = 10
M = {"kind": "multi", "rows": N, "excluded": [], "rowTitles": ["G1"] * 5 + ["G2"] * 5,
     "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate(("A", "B", "C", "D"))],
     "cols": [[None] * N] + [list(RNG.random(N) * 9 + 1) for _ in range(4)]}
T = np.linspace(0, 6, 20)
L = {"kind": "multi", "rows": 20, "excluded": [], "rowTitles": ["a"] * 10 + ["b"] * 10,
     "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate("XYZ")], "cols": [[None] * 20, list(np.cos(T)), list(np.sin(T)), list(T)]}


def fig(t, g):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg


class Ternary(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_usual_one_colour(self):  # a fourth variable does not colour it unless the Colour role names it
        f, ax, _ = fig(M, {"column": "ternary"})
        self.assertEqual(len(f.axes), 1)
        sc = [c for c in ax.collections if type(c).__name__ == "PathCollection"][0]
        self.assertEqual(len({tuple(c) for c in sc.get_facecolor()}), 1)

    def test_colour_role_and_options(self):
        f, ax, _ = fig(M, {"column": "ternary", "roles": [1, 2, 3, 4], "plot": {"gridStep": 25, "yScale": "fraction", "rowLabels": "show", "join": True}})
        self.assertEqual(len(f.axes), 2)  # the colour bar
        texts = [t.get_text() for t in ax.texts]
        self.assertIn("0.25", texts)
        self.assertNotIn("20", texts)
        self.assertEqual(texts.count("G1"), 5)
        self.assertTrue([ln for ln in ax.lines if len(ln.get_xdata()) == N])
        _, ax, leg = fig(M, {"column": "ternary", "roles": [1, 2, 3, -1]})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["G1", "G2"])


class ThreeD(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_scatter_walls_and_drop_plane(self):
        _, ax, _ = fig(M, {"column": "scatter3d", "plot": {"walls": True, "drops": True, "dropLevel": 2}})
        self.assertEqual(len([c for c in ax.collections if type(c).__name__ == "Path3DCollection"]), 4)  # the points and three shadows
        drops = [ln for ln in ax.lines if len(ln.get_data_3d()[2]) == 2]
        self.assertTrue(drops and all(ln.get_data_3d()[2][0] == 2 for ln in drops))

    def test_line_groups_ends_arrows(self):
        seen = []
        from mpl_toolkits.mplot3d import Axes3D
        real = Axes3D.quiver
        with mock.patch.object(Axes3D, "quiver", autospec=True, side_effect=lambda self_, *a, **k: seen.append(a) or real(self_, *a, **k)):
            _, ax, leg = fig(L, {"column": "line3d", "roles": [1, 2, 3, -1], "plot": {"ends": True, "arrows": True}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["a", "b"])
        self.assertEqual(len(seen), 2)
        self.assertEqual(len(ax.lines), 2)


class Margins(unittest.TestCase):
    def test_size_bins_colour(self):
        warnings.simplefilter("ignore")
        _, ax, _ = fig(M, {"column": "marginal", "plot": {"marginSize": 0.4, "marginBins": 4, "marginColor": "#FF0000"}})
        top = ax.child_axes[0]
        self.assertAlmostEqual(top.get_position().height / ax.get_position().height, 0.4, places=2)
        bars = [p for p in top.patches if p.get_height() > 0 or p.get_width() > 0]
        self.assertEqual(len(top.patches), 4)
        self.assertEqual(tuple(round(c, 2) for c in bars[0].get_facecolor()[:3]), (1.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
