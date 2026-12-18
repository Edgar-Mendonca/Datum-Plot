"""0.5.21 (#110, #111, #101): 3D axes take their major tick spacing (X, Y and Z), a Z axis of their own (range and
title; unset, Z follows Y as before) and the minor tick length; on a page layout a long wrapped title stays inside
its panel. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import matplotlib
import numpy as np
from matplotlib.figure import Figure

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402

XS = np.linspace(-3, 3, 15)
MAT = {"kind": "matrix", "rows": 15, "rowTitles": [], "excluded": [], "xTitle": "X", "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in XS],
       "cols": [list(XS)] + [list(np.exp(-(XS ** 2 + y ** 2) / 3)) for y in XS]}


def ax3(g):
    with matplotlib.rc_context(graph.rc_for(g)):
        f, ax, *_ = graph.figure(MAT, g, [])
        f.canvas.draw()
    return next(a for a in f.axes if a.name == "3d")


class Axes3D(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_major_ticks_and_z_axis(self):
        a = ax3({"column": "surface", "x": {"step": 1.5}, "y": {"step": 2}, "z": {"auto": False, "min": 0, "max": 2, "step": 0.5, "title": "Height"}})
        d = lambda v: np.round(np.diff(v), 6)
        self.assertTrue(set(d(a.get_xticks())) == {1.5} and set(d(a.get_yticks())) == {2.0} and set(d(a.get_zticks())) == {0.5})
        self.assertEqual(tuple(a.get_zlim()), (0.0, 2.0))
        self.assertEqual(a.get_zlabel(), "Height")
        old = ax3({"column": "surface", "y": {"minor": True}})  # a graph from before: Z still follows Y
        self.assertTrue(len(old.zaxis.get_minorticklocs()) > 0)

    def test_minor_tick_length(self):
        def ratio(g):
            a = ax3({"column": "surface", "x": {"minor": True}, **g})
            r = a.figure.canvas.get_renderer()
            a.xaxis.draw(r)
            ln = lambda t: float(np.hypot(*np.diff(np.array(t.tick1line.get_data()), axis=1).ravel()))
            mj = [ln(t) for t in a.xaxis.majorTicks if len(t.tick1line.get_data()[0]) == 2]
            mn = [ln(t) for t in a.xaxis.minorTicks if t.tick1line.get_visible() and len(t.tick1line.get_data()[0]) == 2]
            return np.median(mn) / np.median(mj)
        self.assertAlmostEqual(ratio({}), 0.5, delta=0.05)
        self.assertAlmostEqual(ratio({"tickLength": 4, "minorLength": 1}), 0.25, delta=0.05)

    def test_titles_stay_in_their_panel(self):
        g = {"column": "surface", "title": "A long title that will wrap onto several lines here", "subtitle": "A subtitle too, also long enough to wrap twice or more", "showTitle": True}
        lay = {"width": 55, "height": 50, "items": [{"kind": "graph", "graph": 1, "x": 5, "y": 5, "w": 45, "h": 40}]}
        keep = {}
        orig = Figure.savefig

        def save(self, *a, **k):
            keep["f"] = self
            return orig(self, *a, **k)
        Figure.savefig = save
        try:
            graph.page(lay, {"1": {"table": MAT, "graph": g, "overlays": []}})
        finally:
            Figure.savefig = orig
        f = keep["f"]
        f.canvas.draw()
        r = f.canvas.get_renderer()
        sf = f.subfigs[0]
        tops = [a.title.get_window_extent(r).y1 for a in sf.axes if a.get_title()] + [t.get_window_extent(r).y1 for a in sf.axes for t in a.texts if getattr(t, "datum_subtitle", False)]
        self.assertLessEqual(max(tops), sf.bbox.y1 + 0.5)


class TickDirections(unittest.TestCase):
    """0.6.5 (#119): 3D ticks follow the tick direction (the style's, or Frame sides: X and Y the bottom side, Z the
    left one) and start at the axis line; a minor tick is shortened around the line, so it still touches it."""
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_direction_and_start(self):
        f = lambda g: [(round(x._axinfo["tick"]["inward_factor"], 3), round(x._axinfo["tick"]["outward_factor"], 3)) for x in (ax3(g).xaxis, ax3(g).yaxis, ax3(g).zaxis)]
        self.assertEqual(f({"column": "surface"}), [(0.0, 0.3)] * 3)  # out: from the line outwards
        self.assertEqual(f({"column": "surface", "style": "frame"}), [(0.3, 0.0)] * 3)  # in
        self.assertEqual(f({"column": "surface", "sides": {"bottom": {"dir": "inout"}, "left": {"ticks": "off"}}}), [(0.15, 0.15), (0.15, 0.15), (0.0, 0.0)])
        self.assertEqual(f({"column": "surface", "tickLength": 8})[0], (0.0, 0.6))  # the Graph page's length

    def test_minor_ticks_touch_the_line(self):
        a = ax3({"column": "surface", "x": {"minor": True}})
        a.figure.canvas.draw()
        majors = [t.tick1line.get_data() for t in a.xaxis.majorTicks if len(t.tick1line.get_data()[0]) == 2]
        minors = [t.tick1line.get_data() for t in a.xaxis.minorTicks if t.tick1line.get_visible() and len(t.tick1line.get_data()[0]) == 2]
        self.assertTrue(majors and minors)
        # direction out: the inner end of every tick is on the axis line, so it is the same line for majors and minors:
        # the inner ends of all ticks lie on one straight line (the axis), and each minor is shorter than a major
        import numpy as np
        pts = np.array([[xs[1], ys[1]] for xs, ys in majors + minors], float)
        u = pts - pts.mean(0)
        self.assertLess(np.linalg.svd(u, compute_uv=False)[-1], 1e-6 * (1 + np.abs(pts).max()))
        ln = lambda d: np.hypot(d[0][1] - d[0][0], d[1][1] - d[1][0])
        self.assertLess(max(ln(m) for m in minors), min(ln(m) for m in majors))


if __name__ == "__main__":
    unittest.main()
