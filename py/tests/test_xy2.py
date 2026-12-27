"""0.6.33 (#141): the area between two curves, a slanted waterfall with a scale bar, the polar radius title's place, and
survival curves' censor marks, proportion scale, band opacity and median lines (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

X = np.linspace(0, 10, 11)
XY = {"kind": "xy", "rows": 11, "excluded": [], "rowTitles": [], "yUnits": "mV", "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("U", "L")],
      "cols": [list(X), list(X + 2), list(X * 0.5)]}
SV = {"kind": "survival", "rows": 8, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 1}],
      "cols": [[1, 2, 3, 4, 5, 6, 7, 8], [1, 0, 1, 1, 0, 1, 1, 0]]}


def fig(t, g):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax


class XYGraphs(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_fill_between(self):
        _, ax = fig(XY, {"line": True, "plot": {"between": [0, 1], "betweenColor": "#FF0000", "betweenAlpha": 0.4}})
        f = [c for c in ax.collections if type(c).__name__ == "FillBetweenPolyCollection"]
        self.assertEqual(len(f), 1)
        self.assertAlmostEqual(f[0].get_alpha(), 0.4)
        v = f[0].get_paths()[0].vertices
        self.assertAlmostEqual(v[:, 1].max(), 12.0)  # up to the upper curve's end
        self.assertAlmostEqual(v[:, 1].min(), 0.0)
        _, ax = fig(XY, {"line": True})
        self.assertFalse([c for c in ax.collections if type(c).__name__ == "FillBetweenPolyCollection"])

    def test_waterfall_shift_and_scale_bar(self):
        _, ax = fig(XY, {"column": "waterfall", "line": True, "plot": {"shiftX": 2, "scaleBar": 5}})
        curves = [ln for ln in ax.lines if len(ln.get_xdata()) == 11]
        self.assertEqual([float(c.get_xdata()[0]) for c in curves], [0.0, 2.0])
        self.assertIn("5 mV", [t.get_text() for t in ax.texts])

    def test_polar_radius_title(self):
        _, ax = fig(XY, {"polar": True, "y": {"title": "Radius"}, "plot": {"radiusTitle": "left"}})
        t = [t for t in ax.texts if t.get_text() == "Radius"][0]
        self.assertEqual(t.get_rotation(), 90)
        _, ax = fig(XY, {"polar": True, "y": {"title": "Radius"}, "plot": {"radiusTitle": "none"}})
        self.assertNotIn("Radius", [t.get_text() for t in ax.texts])


class Survival(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_marks_scale_band_median(self):
        _, ax = fig(SV, {"error": "ci", "plot": {"censorSymbol": "plus", "censorSize": 2, "yScale": "fraction", "alpha": 0.4, "medianLines": True}})
        marks = [ln for ln in ax.lines if ln.get_marker() == "+"]
        self.assertEqual(len(marks), 1)
        self.assertEqual(len(marks[0].get_xdata()), 3)
        self.assertLessEqual(max(ax.lines[0].get_ydata()), 1.0)
        self.assertAlmostEqual(ax.get_ylim()[1], 1.05)
        band = [c for c in ax.collections if type(c).__name__ == "FillBetweenPolyCollection"]
        self.assertAlmostEqual(band[0].get_alpha(), 0.4)
        med = [ln for ln in ax.lines if ln.get_linestyle() == ":"]
        self.assertEqual(len(med), 1)
        self.assertEqual(list(med[0].get_ydata()), [0.5, 0.5, 0])
        _, ax = fig(SV, {"plot": {"censorSymbol": "none"}})
        self.assertFalse([ln for ln in ax.lines if ln.get_marker() not in ("None", None, "")])


if __name__ == "__main__":
    unittest.main()
