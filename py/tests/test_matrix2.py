"""0.6.35 (#142): contour smoothing and labels, the matrix heat map's log scale, centre, square cells and values, and 3D
matrix graphs' box, Z exaggeration, walls, contour lines on a surface and light (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph, three  # noqa: E402

X, Y = np.linspace(0, 4, 6), np.linspace(0, 3, 5)
Z = np.array([[np.sin(a) * np.cos(b) * 3 + 0.2 for a in X] for b in Y])
M = {"kind": "matrix", "rows": 6, "excluded": [], "rowTitles": [], "sets": [{"title": f"{v:g}", "entry": "rep", "reps": 1} for v in Y], "cols": [list(X)] + [list(r) for r in Z]}
MP = dict(M, cols=[list(X)] + [list(np.abs(r) * 10 + 0.1) for r in Z])


def fig(t, g):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax


class Contour(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_smoothing(self):
        Xs, Ys, Zs = graph.smoothed(*np.meshgrid(X, Y), Z, 4)
        self.assertEqual(Zs.shape, (17, 21))
        self.assertTrue(np.allclose(Zs[::4, ::4], Z, atol=1e-9))  # through the measured values
        self.assertEqual(graph.smoothed(*np.meshgrid(X, Y), np.where(Z > 2, np.nan, Z), 4)[2].shape, Z.shape)  # gaps: as it was

    def test_labels(self):
        _, ax = fig(M, {"column": "contour", "plot": {"labels": True, "labelSize": 9, "labelEvery": 2}})
        labs = [t for t in ax.texts if t.get_text()]
        self.assertTrue(labs and all(t.get_fontsize() == 9 for t in labs))
        _, ax1 = fig(M, {"column": "contour", "plot": {"labels": True}})
        self.assertGreater(len({t.get_text() for t in ax1.texts}), len({t.get_text() for t in labs}))


class HeatMap(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_log_centre_square_values(self):
        _, ax = fig(MP, {"column": "heatmap", "plot": {"colorLog": True}})
        self.assertEqual(type(ax.collections[0].norm).__name__, "LogNorm")
        _, ax = fig(M, {"column": "heatmap", "plot": {"centerValue": 0, "aspect": "square", "values": True, "decimals": 1, "labelSize": 7}})
        self.assertEqual(type(ax.collections[0].norm).__name__, "TwoSlopeNorm")
        self.assertAlmostEqual(ax.get_aspect(), 0.8 / 0.75)
        txt = [t for t in ax.texts if t.get_text()]
        self.assertTrue(all(t.get_fontsize() == 7 and len(t.get_text().split(".")[1]) == 1 for t in txt))


class Surface(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_box_walls_contours_light(self):
        _, ax = fig(M, {"column": "surface", "plot": {"zScale": 2, "zoom": 1.0, "wallColor": "#FF0000", "surfaceContours": True, "edge": "#FF0000"}})
        self.assertAlmostEqual(ax._box_aspect[2] / ax._box_aspect[0], 2 * 3 / 4, places=6)
        self.assertEqual(tuple(ax.xaxis.pane.get_facecolor()[:3]), (1.0, 0.0, 0.0))
        # 0.6.38 (#154): the lines are cells of the surface itself (so it hides those behind it), not lines over it
        self.assertFalse([c for c in ax.collections if "Contour" in type(c).__name__])
        self.assertTrue(ax.computed_zorder)
        fc = ax.collections[0].get_facecolor()
        self.assertGreater(len(fc), (len(X) - 1) * (len(Y) - 1))  # a finer grid
        self.assertTrue(np.isclose(fc[:, :3], [1.0, 0.0, 0.0], atol=1e-6).all(1).any())  # cells in the line colour (the edge colour, here red)
        self.assertTrue(np.allclose(three.light({}), three.LIGHT))
        self.assertTrue(np.allclose(three.light({"lightAzim": -129.29, "lightElev": 44.57}), three.LIGHT, atol=1e-3))
        self.assertTrue(np.allclose(three.light({"lightAzim": 0, "lightElev": 90}), [0, 0, 1], atol=1e-9))


if __name__ == "__main__":
    unittest.main()
