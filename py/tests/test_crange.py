"""0.5.22 (#113, #104): the colour bar's range (from, to) is used by every colour-mapped graph and its bar; values
beyond it take the end colour, are left out or get a colour of their own; triangle ends; the window gets a matrix
map's grid to read Z at the cursor, and knows when a graph is 3D. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import matplotlib
import numpy as np
from matplotlib.cm import ScalarMappable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402

XS = np.linspace(-3, 3, 13)
MAT = {"kind": "matrix", "rows": 13, "rowTitles": [], "excluded": [], "xTitle": "X", "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in XS],
       "cols": [list(XS)] + [list(np.exp(-(XS ** 2 + y ** 2) / 3)) for y in XS]}


def fig(g):
    with matplotlib.rc_context(graph.rc_for(g)):
        f, *_ = graph.figure(MAT, g, [])
        f.canvas.draw()
    return f


def maps(f):
    return [o for o in f.findobj(lambda o: isinstance(o, ScalarMappable) and o.get_array() is not None and getattr(getattr(o, "axes", None), "_colorbar", None) is None)]


class Range(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_heat_map_range_and_ends(self):
        f = fig({"column": "heatmap", "cbarMin": 0.2, "cbarMax": 0.6, "cbarOver": "colour", "cbarOverColor": "#FF0000", "cbarUnder": "hide", "cbarEnds": "tri"})
        m = maps(f)[0]
        self.assertEqual(m.get_clim(), (0.2, 0.6))
        self.assertEqual(tuple(m.to_rgba(0.9)), (1.0, 0.0, 0.0, 1.0))  # above: its own colour
        self.assertEqual(m.to_rgba(0.0)[3], 0.0)  # below: left out
        cb = next(a._colorbar for a in f.axes if getattr(a, "_colorbar", None) is not None)
        self.assertEqual(cb.extend, "both")
        self.assertEqual((cb.vmin, cb.vmax), (0.2, 0.6))

    def test_one_end_and_automatic(self):
        m = maps(fig({"column": "heatmap", "cbarMax": 0.5}))[0]
        self.assertEqual(m.get_clim()[1], 0.5)
        self.assertAlmostEqual(m.get_clim()[0], float(np.min(MAT["cols"][1:])), 6)
        a = maps(fig({"column": "heatmap"}))[0]  # nothing set: from the data, as before
        self.assertAlmostEqual(a.get_clim()[1], 1.0, 6)
        self.assertIsNone(graph.crange({"cbarMin": 1, "cbarMax": 0.5}))  # an upside-down range is ignored

    def test_surface_colours_follow_the_range(self):
        cm = graph.colormap({"cbarMin": 0.0, "cbarMax": 2.0})
        self.assertEqual(cm._datum_range, (0.0, 2.0))
        f = fig({"column": "surface", "cbarMin": 0.0, "cbarMax": 2.0})
        cb = next(a._colorbar for a in f.axes if getattr(a, "_colorbar", None) is not None)
        self.assertEqual((cb.vmin, cb.vmax), (0.0, 2.0))

    def test_readout_grid(self):
        with matplotlib.rc_context(graph.rc_for({})):
            r = graph.render(MAT, {"column": "heatmap"})
        self.assertFalse(r["is3d"])
        z = r["zgrid"]
        self.assertTrue(z["nearest"])
        self.assertEqual((len(z["x"]), len(z["y"])), (13, 13))
        self.assertAlmostEqual(z["z"][6][6], 1.0, 6)  # Z[y, x] at the centre
        r3 = graph.render(MAT, {"column": "surface"})
        self.assertTrue(r3["is3d"] and "zgrid" not in r3)


if __name__ == "__main__":
    unittest.main()
