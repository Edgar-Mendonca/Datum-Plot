"""0.6.27 (#141): XY graphs' line styles and shapes, fill under, symbols every nth point, error bar width; waterfall
fill, names and colour map; polar start, direction, radians and radius labels (made-up data)."""
import math
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

N = 12
x = np.linspace(0, 330, N)
X = {"kind": "xy", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 2} for t in ("A", "B")],
     "cols": [list(x)] + [list(np.sin(np.radians(x)) * 3 + 5 + d) for d in (0, 0.2, 1, 1.2)]}


def fig(g):
    f, ax, leg, _ = graph.figure(X, dict(g, width=90, height=70))
    f.canvas.draw()
    return ax, leg


class Lines(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_dash_and_steps(self):
        ax, _ = fig({"column": "scatter", "line": True, "sets": [{"dash": "dashed"}, {"dash": "dotted"}], "plot": {"shape": "steps"}})
        styled = [ln for ln in ax.lines if len(ln.get_xdata()) == N and ln.get_marker() not in ("_", "None", None, "")]
        self.assertEqual([ln.get_linestyle() for ln in styled], ["--", ":"])
        self.assertTrue(all(ln.get_drawstyle() == "steps-mid" for ln in styled))

    def test_smooth_never_overshoots(self):
        ax, _ = fig({"column": "scatter", "line": True, "plot": {"shape": "smooth"}})
        curves = [ln for ln in ax.lines if len(ln.get_xdata()) == 300]
        self.assertEqual(len(curves), 2)
        means = np.array([(X["cols"][1][i] + X["cols"][2][i]) / 2 for i in range(N)])
        self.assertLessEqual(curves[0].get_ydata().max(), means.max() + 1e-9)
        self.assertGreaterEqual(curves[0].get_ydata().min(), means.min() - 1e-9)

    def test_fill_every_and_error_width(self):
        ax, _ = fig({"column": "scatter", "line": True, "plot": {"fillUnder": True, "every": 3, "errWidth": 2.5}})
        self.assertEqual(len([c for c in ax.collections if type(c).__name__ == "FillBetweenPolyCollection"]), 2)
        self.assertEqual({ln.get_markevery() for ln in ax.lines if ln.get_marker() in ("o", "s")}, {3})
        self.assertEqual({c.get_linewidth()[0] for c in ax.collections if type(c).__name__ == "LineCollection"}, {2.5})


class Waterfall(unittest.TestCase):
    def test_fill_legend_and_map(self):
        warnings.simplefilter("ignore")
        ax, leg = fig({"column": "waterfall", "palette": "viridis", "plot": {"fillUnder": True, "labelPlace": "legend", "colorBy": "map"}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["B", "A"])  # the top curve first
        self.assertFalse(ax.texts)  # no names at the lines' ends
        self.assertEqual(len(ax.collections), 2)
        ax, _ = fig({"column": "waterfall", "plot": {"labelPlace": "none"}})
        self.assertFalse(ax.texts)


class Polar(unittest.TestCase):
    def test_start_direction_units_labels(self):
        warnings.simplefilter("ignore")
        ax, _ = fig({"column": "scatter", "polar": True, "plot": {"start": 0, "clockwise": True, "angleUnits": "radians", "labelAngle": 45}})
        self.assertEqual(ax.get_theta_direction(), -1)
        self.assertAlmostEqual(ax.get_theta_offset(), math.pi / 2)
        self.assertEqual(ax.get_rlabel_position(), 45)
        self.assertIn("π", "".join(t.get_text() for t in ax.get_xticklabels()))
        ax, _ = fig({"column": "scatter", "polar": True})
        self.assertAlmostEqual(ax.get_theta_offset(), 0.0)  # as before unless asked


if __name__ == "__main__":
    unittest.main()
