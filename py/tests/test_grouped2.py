"""0.6.32 (#139, #140): bars by data set coloured by row, grouped lines apart and in their own style, the stacked
segments' labels, label sizes, radar symbols and error band, 3D bar depth, parts bar width and nested rings (made-up
data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(32)
R, REPS = 4, 3
G = {"kind": "grouped", "rows": R, "excluded": [], "rowTitles": ["D1", "D2", "D3", "D4"], "sets": [{"title": t, "entry": "rep", "reps": REPS} for t in ("Ctrl", "Drug")],
     "cols": [[None] * R] + [list(RNG.normal(5 + i + 3 * s, 1, R)) for s in range(2) for i in range(REPS)]}
P = {"kind": "parts", "rows": 4, "excluded": [], "rowTitles": list("ABCD"), "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("X", "Y")],
     "cols": [[None] * 4, [40, 30, 2, 28], [25, 25, 25, 25]]}


def fig(t, g):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg


class Grouped(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_bars_by_row_colour(self):
        _, ax, leg = fig(G, {"column": "bars", "arrange": "sets", "legend": {"show": True}, "plot": {"colorBy": "row"}})
        bars = [p for p in ax.patches if p.get_width() > 0]
        self.assertEqual(len(bars), 8)
        self.assertEqual(bars[0].get_facecolor()[:3], bars[4].get_facecolor()[:3])  # row D1 alike in both data sets
        self.assertNotEqual(bars[0].get_facecolor()[:3], bars[1].get_facecolor()[:3])
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["D1", "D2", "D3", "D4"])

    def test_lines_apart_and_dashed(self):
        _, ax, _ = fig(G, {"column": "lines", "sets": [{}, {"dash": "dashed"}], "plot": {"lineOffset": 0.1}})
        ln = [x for x in ax.lines if len(x.get_xdata()) == R and x.get_linestyle() not in ("None", "")]
        self.assertAlmostEqual(float(ln[0].get_xdata()[0]), -0.05)
        self.assertAlmostEqual(float(ln[1].get_xdata()[0]), 0.05)
        self.assertEqual(ln[1].get_linestyle(), "--")

    def test_segment_labels(self):
        _, ax, _ = fig(G, {"column": "stacked", "barLabels": "mean", "plot": {"labelMin": 45, "labelSize": 12}})
        labs = [t for t in ax.texts if t.get_text()]
        self.assertTrue(labs and all(t.get_fontsize() == 12 for t in labs))
        self.assertLess(len(labs), 8)  # the smaller segments go unlabelled
        _, ax, _ = fig(G, {"column": "heatmap", "plot": {"labelSize": 9}})
        self.assertTrue(all(t.get_fontsize() == 9 for t in ax.texts))

    def test_radar(self):
        _, ax, _ = fig(G, {"column": "radar", "plot": {"markers": "none", "band": "sem"}})
        self.assertTrue(all(ln.get_marker() in ("None", None, "") for ln in ax.lines))
        bands = [c for c in ax.collections if type(c).__name__ == "FillBetweenPolyCollection"]
        self.assertEqual(len(bands), 2)

    def test_bars3d_depth(self):
        from unittest import mock
        from mpl_toolkits.mplot3d import Axes3D
        seen = []
        real = Axes3D.bar3d
        with mock.patch.object(Axes3D, "bar3d", autospec=True, side_effect=lambda self_, x, y, z, dx, dy, dz, **k: seen.append((dx, dy)) or real(self_, x, y, z, dx, dy, dz, **k)):
            fig(G, {"column": "bars3d", "plot": {"depth": 0.2, "barWidth": 0.6}})
        self.assertEqual(seen, [(0.6, 0.2)])


class Parts(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_bar_width_and_labels(self):
        _, ax, _ = fig(P, {"column": "percent", "barWidth": 150, "plot": {"labelMin": 10, "labelSize": 7}})
        self.assertAlmostEqual(ax.patches[0].get_width(), 0.93)
        labs = [t for t in ax.texts if t.get_text().endswith("%")]
        self.assertEqual(len(labs), 7)  # the 2 % part has no label
        self.assertTrue(all(t.get_fontsize() == 7 for t in labs))

    def test_rings(self):
        _, ax, _ = fig(P, {"column": "donut", "plot": {"rings": True, "labelSize": 6}})
        wedges = [p for p in ax.patches if type(p).__name__ == "Wedge"]
        self.assertEqual(sorted({round(w.r, 3) for w in wedges}), [0.79, 1.0])
        self.assertEqual({w.center for w in wedges}, {(0, 0)})
        self.assertIn("Y", [t.get_text() for t in ax.texts])


if __name__ == "__main__":
    unittest.main()
