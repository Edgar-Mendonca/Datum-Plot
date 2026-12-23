"""0.6.26 (#140): pies and donuts: each slice's colour and pull-out, labels, shape and small slices (made-up data)."""
import math
import os
import sys
import unittest
import warnings

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

P = {"kind": "parts", "rows": 6, "excluded": [], "rowTitles": ["Rent", "Food", "Travel", "Fun", "Gifts", "Misc"],
     "sets": [{"title": "2025", "entry": "rep", "reps": 1}, {"title": "2026", "entry": "rep", "reps": 1}],
     "cols": [[None] * 6, [40, 25, 15, 12, 2, 1.5], [38, 27, 14, 14, 3, 1]]}
ONE = {"sets": [{}, {"show": False}]}


def fig(g):
    f, ax, leg, _ = graph.figure(P, dict(g, width=100, height=70))
    f.canvas.draw()
    return ax, leg


def wedges(ax):
    return [p for p in ax.patches if type(p).__name__ == "Wedge"]


class Pies(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_default_unchanged(self):
        ax, _ = fig(dict(ONE, column="pie"))
        self.assertEqual(sorted(t.get_text() for t in ax.texts), sorted(["42%", "26%", "16%", "13%"]))  # under 4 % unlabelled, as before

    def test_colour_and_pull(self):
        ax, _ = fig(dict(ONE, column="pie", plot={"sliceColors": ["", "#112233"], "pull": [0]}))
        w = wedges(ax)
        self.assertEqual(w[1].get_facecolor()[:3], (0x11 / 255, 0x22 / 255, 0x33 / 255))
        self.assertGreater(math.hypot(*w[0].center), 0.05)
        self.assertEqual(w[1].center, (0, 0))

    def test_labels(self):
        ax, _ = fig(dict(ONE, column="pie", plot={"label": "namepct", "labelPlace": "outside", "minPct": 1, "decimals": 1}))
        self.assertIn("Rent\n41.9%", [t.get_text() for t in ax.texts])
        self.assertEqual(len(ax.texts), 6)
        self.assertEqual(len(ax.lines), 6)  # a leader line each
        ax, _ = fig(dict(ONE, column="pie", plot={"label": "none"}))
        self.assertFalse(ax.texts)

    def test_other(self):
        ax, leg = fig({"column": "pie", "plot": {"other": 5}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Rent", "Food", "Travel", "Fun", "Other"])
        self.assertEqual(len(wedges(ax)), 10)  # five slices in each whole

    def test_shape(self):
        ax, _ = fig(dict(ONE, column="donut", plot={"hole": 0.75, "start": 90, "anticlockwise": True, "centerText": "{total} €", "edge": "none"}))
        w = wedges(ax)
        self.assertAlmostEqual(w[0].width, 0.25)
        self.assertAlmostEqual(w[0].theta1 % 360, 0.0)  # the first slice starts at 3 o'clock (90° clockwise from the top)
        self.assertGreater(w[0].theta2, w[0].theta1)  # and runs anticlockwise
        self.assertIn("95.5 €", [t.get_text() for t in ax.texts])
        self.assertEqual(w[0].get_linewidth(), 0)

    def test_percent_bars_take_slice_colours(self):
        ax, _ = fig({"column": "percent", "plot": {"sliceColors": ["#FF0000"]}})
        self.assertEqual(ax.patches[0].get_facecolor()[:3], (1.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
