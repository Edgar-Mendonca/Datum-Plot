"""0.5.20 (#100, #106): a right Y axis keeps an axis break (Y or X); notes on a broken axis are drawn in data units
across its parts (a point in the top part lands there, a box spans the gap) and stay out of the layout.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import matplotlib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402

X = np.linspace(0, 10, 20)
T = {"kind": "xy", "rows": 20, "excluded": [], "rowTitles": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in ("A", "B", "Temp")],
     "cols": [list(X), list(X + 1), list(100 + X), list(20 + 3 * np.sin(X))]}


def fig_of(g):
    with matplotlib.rc_context(graph.rc_for(g)):
        f, ax, *_ = graph.figure(T, g, [])
        f.canvas.draw()
    return f, ax


class Breaks(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_right_axis_keeps_the_break(self):
        f, ax = fig_of({"y": {"breakFrom": 15, "breakTo": 95}, "sets": [{}, {}, {"right": True}]})
        self.assertEqual(sorted(round(a.get_ylim()[0]) for a in f.axes if a.get_ylabel() != "Temp")[:2], [0, 95])  # the two parts of the break
        right = [a for a in f.axes if a.get_ylabel() == "Temp"]
        self.assertEqual(len(right), 1)
        self.assertLess(right[0].get_ylim()[0], 17.1)
        f, ax = fig_of({"x": {"breakFrom": 4, "breakTo": 7}, "sets": [{}, {}, {"right": True}]})
        xs = sorted(round(a.get_xlim()[0]) for a in f.axes)
        self.assertIn(7, xs)  # the right part of the X break is there
        self.assertEqual(len([a for a in f.axes if a.get_ylabel() == "Temp"]), 1)

    def test_notes_cross_the_parts(self):
        notes = [{"kind": "text", "x": 2, "y": 108, "text": "in top"}, {"kind": "box", "x": 1, "y": 2, "x2": 3, "y2": 104}]
        f, ax = fig_of({"y": {"breakFrom": 15, "breakTo": 95}, "notes": notes})
        top = [a for a in f.axes if a.get_ylim()[0] > 50][0]
        txt = [t for a in f.axes for t in a.texts if t.get_text() == "in top"][0]
        bb = txt.get_window_extent()
        self.assertTrue(top.bbox.y0 < (bb.y0 + bb.y1) / 2 < top.bbox.y1)  # drawn in the top part, where 108 is
        self.assertFalse(txt.get_in_layout())
        box = [p for a in f.axes for p in a.patches if p.get_linestyle() == "--"][0]
        ys = box.get_transform().transform(box.get_path().vertices)[:, 1]
        self.assertGreater(ys.max(), top.bbox.y0)  # the box reaches into the top part
        self.assertLess(ys.min(), ax.bbox.y1)  # and starts in the bottom one
        plain, _ = fig_of({"notes": notes[:1]})
        self.assertTrue([t for a in plain.axes for t in a.texts if t.get_text() == "in top"][0].get_in_layout())  # unbroken graphs as before


if __name__ == "__main__":
    unittest.main()
