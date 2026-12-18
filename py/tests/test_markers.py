"""0.5.19 (#105, #107, #108): legends on a broken axis are placed in the whole plot (every part), out of the
layout; a data set's symbols have their own face colour, and an unfilled symbol is see-through, as custom legend
entries' are. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import matplotlib
import numpy as np
from matplotlib.colors import to_rgba

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402

X = np.linspace(0, 10, 20)
T = {"kind": "xy", "rows": 20, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 1}, {"title": "B", "entry": "rep", "reps": 1}],
     "cols": [list(X), list(X + 1), list(100 + X)]}


def fig_of(g):
    with matplotlib.rc_context(graph.rc_for(g)):
        f, ax, leg, _ = graph.figure(T, g, [])
        f.canvas.draw()
    return f, ax, leg


class Legends(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_legend_in_the_whole_broken_plot(self):
        for brk in ({"y": {"breakFrom": 15, "breakTo": 95}}, {"x": {"breakFrom": 4, "breakTo": 7}}):
            with self.subTest(**{k: True for k in brk}):
                f, ax, leg = fig_of({"line": True, "legend": {"loc": "lower right"}, **brk})
                union = matplotlib.transforms.Bbox.union([a.bbox for a in f.axes])
                lb = leg.get_window_extent()
                self.assertLess(abs(lb.x1 - (union.x1 - leg.borderaxespad * leg.prop.get_size_in_points() * f.dpi / 72)), 3)  # in the corner of the whole plot
                self.assertLess(abs(lb.y0 - (union.y0 + leg.borderaxespad * leg.prop.get_size_in_points() * f.dpi / 72)), 3)
                self.assertFalse(leg.get_in_layout())  # the gap keeps its size
                r = graph.render(T, {"line": True, "legend": {"loc": "lower right"}, **brk}, [])
                ref = r["legends"][0]["ref"]
                self.assertGreater((ref[2] - ref[0]) * (ref[3] - ref[1]), 0.9 * union.width * union.height * (72 / f.dpi) ** 2)

    def test_custom_place_in_the_whole_plot(self):
        f, ax, leg = fig_of({"y": {"breakFrom": 15, "breakTo": 95}, "legend": {"loc": "custom", "x": 0, "y": 100}})
        union = matplotlib.transforms.Bbox.union([a.bbox for a in f.axes])
        self.assertLess(leg.get_window_extent().y0 - union.y0, 3)  # its top left at (0 %, 100 % down): the bottom of the whole plot


class Markers(unittest.TestCase):
    def test_face_colour_and_see_through(self):
        f, ax, _ = fig_of({"line": True, "sets": [{"face": "#ff0000"}, {"filled": False}]})
        hs, labs = ax.get_legend_handles_labels()
        faces = {lab: (h[0] if isinstance(h, tuple) or hasattr(h, "lines") else h).get_markerfacecolor() for h, lab in zip(hs, labs)}  # error bar containers: their line
        self.assertEqual(to_rgba(faces["A"]), to_rgba("#ff0000"))
        self.assertEqual(to_rgba(faces["B"])[3], 0.0)  # see-through, as a custom entry's unfilled symbol
        handle = graph.custom_handle({"kind": "symbol", "symbol": "star", "filled": False, "color": "#123456"})
        self.assertEqual(to_rgba(handle.get_markerfacecolor())[3], 0.0)

    def test_custom_entry_symbol_fill(self):
        """0.6.3 (#108): your own legend entries have a symbol fill of their own, as data sets do (none: the colour)."""
        own = graph.custom_handle({"kind": "linesymbol", "symbol": "circle", "filled": True, "color": "#123456", "face": "#FFCC00"})
        self.assertEqual(to_rgba(own.get_markerfacecolor())[:3], to_rgba("#FFCC00")[:3])
        self.assertEqual(to_rgba(own.get_color())[:3], to_rgba("#123456")[:3])
        auto = graph.custom_handle({"kind": "symbol", "symbol": "circle", "filled": True, "color": "#123456"})
        self.assertEqual(to_rgba(auto.get_markerfacecolor())[:3], to_rgba("#123456")[:3])
        hollow = graph.custom_handle({"kind": "symbol", "symbol": "circle", "filled": False, "color": "#123456", "face": "#FFCC00"})
        self.assertEqual(to_rgba(hollow.get_markerfacecolor())[3], 0.0)  # not filled: see-through whatever the fill


if __name__ == "__main__":
    unittest.main()
