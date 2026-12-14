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


if __name__ == "__main__":
    unittest.main()
