"""0.6.31 (#138): violins' scale and split, before–after without means, raincloud, ridgeline and a histogram behind
kernel densities (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(31)
N = 30
C = {"kind": "column", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("A", "B", "C", "D")],
     "cols": [[None] * N, list(RNG.normal(10, 2, N)), list(RNG.normal(12, 2, N)), list(RNG.normal(14, 1, N)), list(RNG.normal(9, 3, N // 2)) + [None] * (N // 2)]}


def fig(g):
    f, ax, leg, pts = graph.figure(C, dict(g, width=90, height=70))
    f.canvas.draw()
    return ax, leg, pts


def bodies(ax):
    return [c for c in ax.collections if type(c).__name__ in ("PolyCollection", "FillBetweenPolyCollection")]


class Violins(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_split(self):
        ax, _, pts = fig({"column": "violin", "points": "mean", "plot": {"split": True}})
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], ["A | B", "C | D"])
        b = [c.get_paths()[0].vertices[:, 0] for c in bodies(ax)]
        self.assertLessEqual(b[0].max(), 0 + 1e-9)  # A: the left half of the first violin
        self.assertGreaterEqual(b[1].min(), 0 - 1e-9)  # B: its right half
        self.assertEqual([round(p[1], 2) for p in pts], [-0.12, 0.12, 0.88, 1.12])

    def test_scale_by_count(self):
        ax, _, _ = fig({"column": "violin", "points": "mean", "plot": {"violinScale": "count"}})
        w = [np.ptp(c.get_paths()[0].vertices[:, 0]) for c in bodies(ax)]
        self.assertAlmostEqual(w[3] / w[0], 0.5, places=2)  # half the values, half the width


class Others(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_paired_without_means(self):
        a, _, _ = fig({"column": "paired"})
        b, _, _ = fig({"column": "paired", "plot": {"noMeans": True}})
        self.assertLess(len(b.collections), len(a.collections))

    def test_raincloud(self):
        ax, leg, _ = fig({"column": "raincloud", "legend": {"show": True, "groups": True}, "plot": {"side": "left", "boxColor": "group", "boxWidth": 0.2}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], list("ABCD"))
        cloud = bodies(ax)[0].get_paths()[0].vertices[:, 0]
        self.assertLessEqual(cloud.max(), 0 + 1e-9)  # the cloud left of its line
        box = [p for p in ax.patches if type(p).__name__ == "Rectangle" and abs(p.get_width() - 0.2) < 1e-9]
        self.assertEqual(len(box), 4)
        self.assertNotEqual(box[0].get_facecolor()[:3], (1.0, 1.0, 1.0))

    def test_ridgeline(self):
        ax, _, _ = fig({"column": "ridgeline", "palette": "viridis", "plot": {"colorBy": "map", "alpha": 0.8, "lineWidth": 2, "inner": "quartiles", "rug": True}})
        self.assertTrue(all(abs(c.get_facecolor()[0][3] - 0.8) < 1e-9 for c in bodies(ax)))
        self.assertEqual(sum(1 for ln in ax.lines if ln.get_marker() == "|"), 4)
        self.assertEqual(sum(1 for ln in ax.lines if len(ln.get_xdata()) == 2 and ln.get_linestyle() == "--"), 8)

    def test_hist_behind_density(self):
        ax, _, _ = fig({"column": "kde", "plot": {"hist": True, "scale": "count"}})
        bars = [p for p in ax.patches if type(p).__name__ == "Rectangle" and p.get_height() > 0]
        self.assertTrue(bars)
        self.assertTrue(all(abs(p.get_facecolor()[3] - 0.18) < 1e-9 for p in bars))


if __name__ == "__main__":
    unittest.main()
