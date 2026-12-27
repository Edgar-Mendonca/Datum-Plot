"""0.6.30 (#138, #136): one symbol for all groups, the mean line, values on bars and the table's numbers (also
horizontal), box details, and each series' own opacity (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(21)
N = 20
C = {"kind": "column", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Pre", "Post", "Late")],
     "cols": [[None] * N, list(RNG.normal(10, 2, N)), list(RNG.normal(12, 2, N)), list(np.r_[RNG.normal(14, 1, N - 1), [30]])]}


def fig(g, t=C):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax


class Columns(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_same_symbol_and_mean_line(self):
        _, ax = fig({"column": "scatter", "plot": {"sameSymbol": True, "meanWidth": 3, "meanLength": 0.4, "meanColor": "#FF0000"}})
        self.assertEqual({ln.get_marker() for ln in ax.lines if len(ln.get_xdata()) == N}, {"o"})
        means = [c for c in ax.collections if type(c).__name__ == "LineCollection" and c.get_linewidth()[0] == 3]
        self.assertEqual(len(means), 3)
        seg = means[0].get_segments()[0]
        self.assertAlmostEqual(seg[1][0] - seg[0][0], 0.8)
        self.assertEqual(tuple(means[0].get_color()[0]), (1.0, 0.0, 0.0, 1.0))

    def test_values_on_bars(self):
        _, ax = fig({"column": "bars", "barLabels": "mean", "plot": {"labelPlace": "inside", "decimals": 2, "labelSize": 12}})
        labs = [t for t in ax.texts if "." in t.get_text()]
        self.assertEqual(len(labs), 3)
        self.assertTrue(all(len(t.get_text().split(".")[1]) == 2 and t.get_fontsize() == 12 for t in labs))
        self.assertTrue(all(t.xy[1] < 10 for t in labs))  # in the bars' middle, below their tops

    def test_table_beside_horizontal_bars(self):
        f, ax = fig({"column": "bars", "horizontal": True, "underTable": "n,mean", "plot": {"decimals": 1}})
        texts = [t.get_text() for t in ax.texts]
        self.assertIn("n", texts)
        self.assertEqual(sum(1 for x in texts if x == str(N)), 3)
        self.assertEqual(len([x for x in texts if x.count(".") == 1 and len(x.split(".")[1]) == 1]), 3)

    def test_box_details(self):
        _, ax = fig({"column": "box", "points": "mean", "whiskers": "tukey", "plot": {"boxWidth": 0.3, "outlierSymbol": "diamond", "outlierSize": 9,
                                                                                    "outlierColor": "#FF0000", "medianColor": "#00FF00", "medianWidth": 3, "capWidth": 1}})
        fl = [ln for ln in ax.lines if ln.get_marker() == "D"]
        self.assertTrue(fl and fl[2].get_markersize() == 9 and fl[2].get_markeredgecolor() == "#FF0000" and len(fl[2].get_xdata()) >= 1)
        med = [ln for ln in ax.lines if ln.get_color() == "#00FF00"]
        self.assertEqual(len(med), 3)
        self.assertEqual(med[0].get_linewidth(), 3)
        self.assertAlmostEqual(np.ptp(med[0].get_xdata()), 0.3)  # the box's width
        caps = [ln for ln in ax.lines if len(ln.get_xdata()) == 2 and abs(np.ptp(ln.get_xdata()) - 0.3) < 1e-9 and ln.get_color() != "#00FF00"]
        self.assertTrue(caps)  # caps as wide as the box


class SeriesOpacity(unittest.TestCase):
    def test_trisurf_waterfall_matrix(self):
        warnings.simplefilter("ignore")
        n = 16
        M = {"kind": "multi", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate("XYAB")],
             "cols": [[None] * n] + [list(RNG.random(n) * 5) for _ in range(4)]}
        _, ax = fig({"column": "trisurf", "sets": [{}, {}, {"alpha": 0.3}, {}]}, M)
        fc = ax.collections[0].get_facecolor()
        self.assertTrue(np.isclose(fc[:, 3], 0.3).any() and np.isclose(fc[:, 3], 1.0).any())
        f, _ = fig({"column": "matrix", "sets": [{"alpha": 0.9}]}, M)
        fills = [c for a in f.axes for c in a.collections if type(c).__name__ == "FillBetweenPolyCollection"]
        self.assertEqual(sorted(round(c.get_alpha(), 2) for c in fills), [0.35, 0.35, 0.35, 0.9])
        xs, ys = np.linspace(0, 4, 8), np.linspace(1, 3, 3)
        W = {"kind": "matrix", "rows": 8, "excluded": [], "rowTitles": [], "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in ys], "cols": [list(xs)] + [list(np.sin(xs) + y) for y in ys]}
        _, ax = fig({"column": "waterfall3d", "sets": [{"alpha": 0.7}]}, W)
        alphas = sorted(round(c.get_facecolor()[0][3], 2) for c in ax.collections if type(c).__name__ == "Poly3DCollection")
        self.assertEqual(alphas, [0.18, 0.18, 0.7])


if __name__ == "__main__":
    unittest.main()
