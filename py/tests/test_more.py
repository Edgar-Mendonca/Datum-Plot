"""0.6.23 (#135): the options of the Venn diagram, estimation plot, 3D ribbons and walls and parametric surface
(made-up data; the effects checked against their formulas)."""
import math
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(7)


def col(*groups):
    n = max(len(g) for g in groups)
    return {"kind": "column", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in "ABC"[:len(groups)]],
            "cols": [[None] * n] + [list(g) + [None] * (n - len(g)) for g in groups]}


def fig(t, g):
    f, ax, leg, pts = graph.figure(t, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg, pts


class Venn(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")
        self.t = col(range(1, 11), range(6, 21))  # 10 and 15 items, 5 shared, 20 in all

    def test_regions_and_names(self):
        _, ax, leg, _ = fig(self.t, {"column": "venn", "plot": {"regions": "percent", "names": "legend"}})
        self.assertEqual(sorted(t.get_text() for t in ax.texts), ["25%", "25%", "50%"])
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["A (10)", "B (15)"])
        _, ax, _, _ = fig(self.t, {"column": "venn", "plot": {"regions": "none", "names": "none"}})
        self.assertFalse(ax.texts)

    def test_equal_circles_and_borders(self):
        _, ax, _, _ = fig(self.t, {"column": "venn", "plot": {"proportional": "off", "edge": "#000000", "edgeWidth": 2.5, "alpha": 0.6}})
        self.assertEqual({round(p.radius, 6) for p in ax.patches}, {1.0})
        self.assertEqual({tuple(p.get_edgecolor()) for p in ax.patches}, {(0.0, 0.0, 0.0, 1.0)})
        self.assertEqual({p.get_linewidth() for p in ax.patches}, {2.5})
        self.assertAlmostEqual(ax.patches[0].get_facecolor()[3], 0.6)


class Estimation(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")
        self.a, self.b = RNG.normal(10, 2, 14), RNG.normal(13, 2, 11)
        self.t = col(self.a, self.b)

    def test_effects(self):
        a, b = self.a, self.b
        sp = math.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
        d = (b.mean() - a.mean()) / sp
        e = graph.estimation_effect(a, b, "cohen", 0.95)
        self.assertAlmostEqual(e[0], d, 12)
        se = math.sqrt((len(a) + len(b)) / (len(a) * len(b)) + d * d / (2 * (len(a) + len(b))))
        self.assertAlmostEqual(e[2] - e[0], 1.959963984540054 * se, 9)
        g = graph.estimation_effect(a, b, "hedges", 0.95)
        self.assertAlmostEqual(g[0], d * (1 - 3 / (4 * (len(a) + len(b)) - 9)), 12)
        m = graph.estimation_effect(a, b, "median", 0.9)
        self.assertAlmostEqual(m[0], np.median(b) - np.median(a), 12)
        self.assertLess(m[1], m[0]); self.assertGreater(m[2], m[0])
        self.assertEqual(m, graph.estimation_effect(a, b, "median", 0.9))  # the bootstrap repeats
        w95, w99 = graph.estimation_effect(a, b, "", 0.95), graph.estimation_effect(a, b, "", 0.99)
        self.assertGreater(w99[2] - w99[1], w95[2] - w95[1])

    def test_gap_axis_and_title(self):
        f, ax, _, pts = fig(self.t, {"column": "estimation", "plot": {"gap": 1.0, "effect": "hedges"}, "y2": {"auto": False, "min": -1, "max": 4, "title": "Effect size"}})
        ax2 = [a for a in f.axes if a is not ax][0]
        self.assertEqual(ax2.get_ylim(), (-1.0, 4.0))
        self.assertEqual(ax2.get_ylabel(), "Effect size")
        self.assertEqual(pts[-1][1], 2.0)  # the effect one group width past the second group


class Ribbons(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")
        n = 8
        self.t = {"kind": "xy", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in "PQ"],
                  "cols": [list(range(n)), list(RNG.random(n) * 5), list(RNG.random(n) * 5 + 2)]}

    def test_width_legend_and_z_range(self):
        _, ax, leg, _ = fig(self.t, {"column": "ribbon3d", "plot": {"barWidth": 0.2, "names": "legend"}, "z": {"auto": False, "min": -2, "max": 10}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["P", "Q"])
        self.assertEqual(ax.get_zlim(), (-2.0, 10.0))
        self.assertFalse(len(ax.get_yticks()))

    def test_walls_fill(self):
        _, ax, _, _ = fig(self.t, {"column": "wall3d", "plot": {"fill": "#FF0000", "alpha": 0.3}})
        faces = [c for c in ax.collections if type(c).__name__ == "Poly3DCollection"]
        self.assertTrue(all(abs(c.get_facecolor()[0][0] - 1) < 1e-6 and abs(c.get_facecolor()[0][3] - 0.3) < 1e-6 for c in faces))


class Parametric(unittest.TestCase):
    def test_one_colour_and_box(self):
        warnings.simplefilter("ignore")
        u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(0, 2, 7), indexing="ij")
        cols = [u.ravel(), v.ravel(), u.ravel() * 10, v.ravel(), (u * v).ravel()]
        t = {"kind": "multi", "rows": u.size, "excluded": [], "rowTitles": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in "UVXYZ"],
             "cols": [[None] * u.size] + [list(c) for c in cols]}
        f, ax, _, _ = fig(t, {"column": "param3d", "plot": {"color": "#00AA00", "aspect": "box"}})
        self.assertFalse([a for a in f.axes if a.get_label() == "<colorbar>"])
        self.assertTrue(np.allclose(ax.get_box_aspect() / ax.get_box_aspect()[0], [1, 1, 3 / 4]))  # the default box, not 10 : 2 : 2


if __name__ == "__main__":
    unittest.main()
