"""0.6.25 (#139): grouped graphs' settings that were ignored, and their new options (made-up data)."""
import math
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(13)
G = {"kind": "grouped", "rows": 4, "excluded": [], "rowTitles": ["Day 1", "Day 3", "Day 7", "Day 14"], "sets": [{"title": t, "entry": "rep", "reps": 3} for t in "ABC"],
     "cols": [[None] * 4] + [list(RNG.random(4) * 10 + 10) for _ in range(9)]}


def fig(g):
    f, ax, leg, pts = graph.figure(G, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg, pts


class Grouped(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_lines_band(self):  # ignored before
        _, ax, _, _ = fig({"column": "lines", "errorBand": True})
        self.assertEqual(len([c for c in ax.collections if type(c).__name__ in ("FillBetweenPolyCollection", "PolyCollection")]), 3)
        self.assertFalse([c for c in ax.collections if type(c).__name__ == "LineCollection"])  # no error bars

    def test_heatmap(self):
        _, ax, _, _ = fig({"column": "heatmap", "x": {"title": "Strain"}, "y": {"title": "Day"}, "plot": {"decimals": 2, "edge": "#FFFFFF", "aspect": "square"}})
        self.assertEqual((ax.get_xlabel(), ax.get_ylabel()), ("Strain", "Day"))  # ignored before
        self.assertTrue(all(len(t.get_text().split(".")[1]) == 2 for t in ax.texts))
        self.assertEqual(ax.get_aspect(), 1.0)
        _, ax, _, _ = fig({"column": "heatmap", "plot": {"swap": True, "textColor": "none"}})
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], G["rowTitles"])
        self.assertFalse(ax.texts)

    def test_stacked(self):
        _, ax, _, _ = fig({"column": "stacked", "plot": {"totals": True, "reverseStack": True}})
        means = [[np.mean([G["cols"][1 + 3 * k + j][r] for j in range(3)]) for k in range(3)] for r in range(4)]
        totals = sorted(float(t.get_text()) for t in ax.texts)
        self.assertEqual(totals, sorted(float(f"{sum(m):.3g}") for m in means))
        self.assertGreater(ax.get_ylim()[1], max(sum(m) for m in means))  # room for the totals
        first = ax.containers[0]  # the bottom segments belong to the last data set now
        self.assertEqual(first.get_label(), "C")

    def test_gap_inside_groups(self):
        a = fig({"column": "bars"})[1].patches[0].get_width()
        b = fig({"column": "bars", "plot": {"gap": 0.5}})[1].patches[0].get_width()
        self.assertLess(b, a)

    def test_radar(self):
        _, ax, _, _ = fig({"column": "radar", "plot": {"start": 0, "clockwise": True, "gridShape": "polygon", "fill": "none", "radialLabels": "off"}})
        self.assertEqual(ax.get_theta_direction(), -1)
        self.assertAlmostEqual(ax.get_theta_offset(), math.pi / 2)
        self.assertFalse([p for p in ax.patches if type(p).__name__ == "Polygon"])  # no fill
        self.assertFalse(any(t.get_text() for t in ax.get_yticklabels()))
        _, ax, _, _ = fig({"column": "radar"})
        self.assertAlmostEqual(ax.get_theta_offset(), 0.0)  # unchanged unless asked: the first spoke on the right

    def test_bars3d_by_height(self):
        f, _, _, _ = fig({"column": "bars3d", "plot": {"colorBy": "height"}})
        self.assertTrue([a for a in f.axes if a.get_label() == "<colorbar>"])


if __name__ == "__main__":
    unittest.main()
