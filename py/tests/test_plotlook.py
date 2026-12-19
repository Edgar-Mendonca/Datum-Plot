"""0.6.12 (D76, #123): a matrix graph's own look from Format Graph › Plot (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

N = 6
M = {"kind": "matrix", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": str(k), "entry": "rep", "reps": 1} for k in range(5)],
     "cols": [list(np.arange(N, dtype=float))] + [list(np.sin(np.arange(N) + k)) for k in range(5)]}


def draw(kind, look):
    fig, ax, _, _ = graph.figure(M, {"column": kind, "plot": look})
    fig.canvas.draw()
    return fig, ax


class PlotLook(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_surface_opacity_edges_and_one_colour(self):
        _, ax = draw("surface", {"alpha": 0.5, "edge": "none", "stride": 2})
        poly = ax.collections[0]
        self.assertAlmostEqual(poly.get_alpha(), 0.5)
        self.assertTrue(all(w == 0 for w in poly.get_linewidths()))
        fig, ax = draw("surface", {"color": "#FF0000"})
        self.assertEqual(len(fig.axes), 1)  # one colour: no colour bar
        fig, _ = draw("surface", {})
        self.assertEqual(len(fig.axes), 2)

    def test_wireframe_colour_width(self):
        _, ax = draw("wireframe", {"color": "#00AA00", "lineWidth": 2})
        lc = ax.collections[0]
        self.assertEqual(lc.get_linewidths()[0], 2)
        self.assertTrue(np.allclose(lc.get_colors()[0][:3], (0, 2 / 3, 0), atol=0.01))

    def test_contour_lines_filled_labels(self):
        from matplotlib.contour import QuadContourSet
        _, ax = draw("contour", {"contour": "lines", "labels": True})
        sets = [c for c in ax.collections if isinstance(c, QuadContourSet)]
        self.assertTrue(sets and not any(c.filled for c in sets))
        self.assertTrue(ax.texts)  # values on the lines
        _, ax = draw("contour", {"contour": "filled"})
        self.assertEqual([c.filled for c in ax.collections if isinstance(c, QuadContourSet)], [True])
        _, ax = draw("contour", {})
        self.assertEqual(sorted(c.filled for c in ax.collections if isinstance(c, QuadContourSet)), [False, True])

    def test_heatmap_values_and_borders(self):
        _, ax = draw("heatmap", {"values": True, "edge": "#FFFFFF", "edgeWidth": 1})
        self.assertEqual(len(ax.texts), N * 5)
        self.assertEqual(ax.collections[0].get_linewidths()[0], 1)

    def test_bars_and_waterfall(self):
        _, ax = draw("bars3d", {"barWidth": 0.9, "alpha": 0.7})
        self.assertAlmostEqual(ax.collections[0].get_alpha(), 0.7)
        _, ax = draw("waterfall3d", {"lineWidth": 2.5})
        self.assertTrue(all(ln.get_linewidth() == 2.5 for ln in ax.lines))


if __name__ == "__main__":
    unittest.main()
