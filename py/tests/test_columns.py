"""0.6.24 (#138): column graphs' settings that were ignored, and their new options (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(11)
N = 30
C = {"kind": "column", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Pre", "Post")],
     "cols": [[None] * N, list(RNG.normal(10, 2, N)), list(RNG.normal(12, 2, N))]}


def fig(g, t=C):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg, pts


def dots(ax):
    return [ln for ln in ax.lines if ln.get_linestyle() == "None" and len(ln.get_xdata()) == N]


class Ignored(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_no_symbol_means_no_points(self):
        for col in ("scatter", "violin", "box"):
            _, ax, _, _ = fig({"column": col, "points": "each", "sets": [{"symbol": "none"}, {}]})
            self.assertEqual(len(dots(ax)), 1, col)
        _, ax, _, _ = fig({"column": "raincloud", "sets": [{"symbol": "none"}, {}]})
        self.assertEqual(len([ln for ln in ax.lines if len(ln.get_xdata()) == N]), 1)

    def test_distribution_axes(self):
        _, ax, _, _ = fig({"column": "raincloud", "y": {"auto": False, "min": 0, "max": 30, "grid": True}})
        self.assertEqual(ax.get_ylim(), (0.0, 30.0))
        self.assertTrue(any(g.get_visible() for g in ax.get_ygridlines()))
        _, ax, _, _ = fig({"column": "ridgeline", "x": {"auto": False, "min": -5, "max": 25}})
        self.assertEqual(ax.get_xlim(), (-5.0, 25.0))
        _, ax, _, _ = fig({"column": "kde", "x": {"auto": False, "min": 0, "max": 20}, "plot": {"lineWidth": 3}})
        self.assertEqual(ax.get_xlim(), (0.0, 20.0))
        self.assertEqual({ln.get_linewidth() for ln in ax.lines if ln.get_label() in ("Pre", "Post")}, {3.0})


class Options(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_spread(self):
        _, ax, _, _ = fig({"column": "scatter", "plot": {"spread": "line"}})
        self.assertTrue(all(np.ptp(d.get_xdata()) == 0 for d in dots(ax)))
        a = fig({"column": "scatter", "plot": {"spread": "jitter", "spreadWidth": 0.1}})[1]
        b = fig({"column": "scatter", "plot": {"spread": "jitter", "spreadWidth": 0.1}})[1]
        xa = dots(a)[0].get_xdata()
        self.assertTrue(np.array_equal(xa, dots(b)[0].get_xdata()))  # repeatable
        self.assertLessEqual(np.max(np.abs(xa - 0)), 0.1 + 1e-12)

    def test_violin_inner_and_box(self):
        _, ax, _, _ = fig({"column": "violin", "plot": {"inner": "quartiles"}})
        self.assertEqual(sum(1 for ln in ax.lines if ln.get_linestyle() == "--"), 4)
        _, ax, _, _ = fig({"column": "violin", "points": "mean", "plot": {"inner": "none"}})
        self.assertFalse(ax.lines)
        _, ax, _, _ = fig({"column": "box", "plot": {"notch": True, "meanMark": True}})
        self.assertEqual(sum(1 for ln in ax.lines if ln.get_marker() == "D"), 2)
        self.assertGreater(len(ax.patches[0].get_path().vertices), 6)  # a notched box has more corners than a rectangle

    def test_paired_lines(self):
        _, ax, _, _ = fig({"column": "paired", "plot": {"lines": "direction", "lineWidth": 2, "alpha": 0.5}})
        joins = [ln for ln in ax.lines if len(ln.get_xdata()) == 2]
        self.assertEqual(len(joins), N)
        self.assertEqual({ln.get_color() for ln in joins} - {"#9AA5B1"}, {"#009E73", "#D55E00"})
        self.assertEqual({ln.get_linewidth() for ln in joins}, {2.0})

    def test_kde_options(self):
        _, ax, _, _ = fig({"column": "kde", "plot": {"fill": "none", "points": "hide", "scale": "max"}})
        self.assertFalse(ax.collections)
        self.assertEqual(len(ax.lines), 2)  # no rug
        self.assertAlmostEqual(max(ln.get_ydata().max() for ln in ax.lines), 1.0)
        _, ax, _, _ = fig({"column": "kde", "plot": {"scale": "count"}})
        x, y = ax.lines[0].get_xdata(), ax.lines[0].get_ydata()
        self.assertAlmostEqual(float(np.trapezoid(y, x)), N, delta=N * 0.02)  # the area is the number of values


if __name__ == "__main__":
    unittest.main()
