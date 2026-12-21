"""0.6.18 (#131, #134, #144): settings that failed or were ignored on some graph types (made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(1)
G = {"kind": "grouped", "rows": 4, "excluded": [], "rowTitles": ["Day 1", "Day 3", "Day 7", "Day 14"], "sets": [{"title": t, "entry": "rep", "reps": 3} for t in "ABC"],
     "cols": [[None] * 4] + [list(RNG.random(4) * 10 + 10) for _ in range(9)]}
P = {"kind": "parts", "rows": 4, "excluded": [], "rowTitles": list("abcd"), "sets": [{"title": "W", "entry": "rep", "reps": 1}, {"title": "V", "entry": "rep", "reps": 1}],
     "cols": [[None] * 4, [1.0, 2.0, 3.0, 4.0], [2.0, 2.0, 2.0, 2.0]]}
X = {"kind": "xy", "rows": 5, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 1}], "cols": [[0.0, 45.0, 90.0, 135.0, 180.0], [1.0, 2.0, 3.0, 2.0, 1.0]]}


def draw(t, g):
    fig, ax, _, _ = graph.figure(t, g)
    fig.canvas.draw()
    return fig, ax


class Ignored(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_percent_hidden_row_and_set(self):  # #131
        _, ax = draw(G, {"column": "percent", "rowHide": [1]})
        self.assertEqual(len({round(p.get_x(), 3) for p in ax.patches}), 3)  # three rows drawn, no KeyError
        _, ax = draw(G, {"column": "percent", "sets": [{}, {"show": False}, {}]})
        self.assertAlmostEqual(max(p.get_y() + p.get_height() for p in ax.patches), 100.0, places=6)

    def test_rows_hidden_and_ordered(self):  # #134: radar, grouped 3D bars, pie
        for col in ("radar", "bars3d"):
            self.assertNotEqual(graph.render(G, {"column": col})["svg"], graph.render(G, {"column": col, "rowHide": [1]})["svg"], col)
        _, ax = draw(G, {"column": "radar", "rowHide": [1], "rowOrder": [3, 2, 0]})
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], ["Day 14", "Day 7", "Day 1"])
        _, ax = draw(P, {"column": "pie", "rowHide": [0]})
        self.assertEqual(len(ax.patches), 6)  # 3 parts × 2 wholes
        _, ax = draw(G, {"column": "bars3d", "sets": [{}, {"show": False}, {}], "z": {"title": "Height"}})
        self.assertEqual(ax.get_zlabel(), "Height")

    def test_stacked_looks_and_values(self):  # #134
        from matplotlib.colors import to_hex
        _, ax = draw(G, {"column": "stacked", "sets": [{"fill": "#FF0000", "edge": "#000000"}, {}, {}], "barLabels": "mean"})
        self.assertEqual((to_hex(ax.patches[0].get_facecolor()), to_hex(ax.patches[0].get_edgecolor())), ("#ff0000", "#000000"))
        self.assertTrue(ax.texts)
        _, ax = draw(G, {"column": "percent", "barLabels": "mean"})
        self.assertTrue(all(t.get_text().endswith("%") for t in ax.texts) and ax.texts)

    def test_one_sided_ranges(self):  # #134: a lone minimum or maximum
        self.assertEqual(graph.own_range({"auto": False, "max": 10}), (None, 10))
        self.assertIsNone(graph.own_range({"auto": False, "min": 5, "max": 2}))
        self.assertIsNone(graph.own_range({"auto": False, "min": -1}, log=True))
        _, ax = draw(X, {"y": {"auto": False, "max": 10}})
        self.assertEqual(ax.get_ylim(), (0.0, 10.0))
        M = {"kind": "multi", "rows": 16, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in "VWX"], "cols": [[None] * 16] + [list(RNG.random(16) * 5) for _ in range(3)]}
        _, ax = draw(M, {"column": "bubble", "y": {"auto": False, "max": 20}})
        self.assertEqual(ax.get_ylim()[1], 20)

    def test_polar_ranges_steps_titles(self):  # #134
        _, ax = draw(X, {"polar": True, "x": {"auto": False, "min": 0, "max": 180, "step": 30, "title": "Angle"}, "y": {"auto": False, "max": 5, "title": "R"}})
        self.assertEqual((ax.get_thetamin(), ax.get_thetamax(), ax.get_ylim()[1], ax.get_xlabel()), (0.0, 180.0, 5.0, "Angle"))
        self.assertIn("R", [t.get_text() for t in ax.texts])

    def test_parts_bars(self):  # #134: horizontal, gridlines, X title
        _, ax = draw(P, {"column": "percent", "horizontal": True, "y": {"grid": True}, "x": {"title": "Wholes"}})
        self.assertEqual((ax.get_xlim(), ax.get_ylabel()), ((0.0, 100.0), "Wholes"))
        self.assertTrue(any(ln.get_visible() for ln in ax.xaxis.get_gridlines()))

    def test_3d_waterfall_z_title(self):  # #134
        M = {"kind": "matrix", "rows": 4, "excluded": [], "rowTitles": [], "sets": [{"title": str(k), "entry": "rep", "reps": 1} for k in range(3)], "cols": [[0.0, 1.0, 2.0, 3.0]] + [list(RNG.random(4)) for _ in range(3)]}
        _, ax = draw(M, {"column": "waterfall3d", "z": {"title": "Counts"}})
        self.assertEqual(ax.get_zlabel(), "Counts")

    def test_layout_keeps_text_proportions(self):  # #144
        lay = {"width": 180, "height": 120, "fontSize": 20, "oneSize": True, "items": [{"kind": "graph", "graph": 1, "x": 5, "y": 5, "w": 85, "h": 55}]}
        t = {"kind": "xy", "rows": 5, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 1}, {"title": "B", "entry": "rep", "reps": 1}], "cols": [[0, 1, 2, 3, 4], [1, 2, 3, 2, 1], [2, 3, 1, 2, 3]]}
        import re
        graph._PASS1.clear()
        svg = graph.page(lay, {"1": {"table": t, "graph": {"fontSize": 10, "legendSize": 6, "legend": {"show": True}}, "overlays": []}})["svg"]
        self.assertIn("12", set(re.findall(r"font-size: ?([0-9.]+)px", svg)))  # the legend: 6 pt × 20 / 10


if __name__ == "__main__":
    unittest.main()
