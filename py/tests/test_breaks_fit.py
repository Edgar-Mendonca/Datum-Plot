"""0.6.29 (#133, #144): a broken axis's legend with a title or frame stays out of the layout (it used to squeeze both
parts); a legend beside a small plot that leaves it no room moves under it; the significance text's own size
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(1)
C = {"kind": "column", "rows": 8, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Control", "Drug A", "Drug B")],
     "cols": [[None] * 8] + [list(RNG.normal(m, m * 0.08, 8)) for m in (10, 80, 90)]}
G = {"kind": "grouped", "rows": 3, "excluded": [], "rowTitles": ["Day 1", "Day 7", "Day 14"], "sets": [{"title": t, "entry": "rep", "reps": 2} for t in ("Control", "Treated")],
     "cols": [[None] * 3] + [list(v) for v in RNG.normal(8, 1, (4, 3))]}
G["cols"][3][2], G["cols"][4][2] = 95, 97


def inside(fig):
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())
    w, h = fig.get_size_inches()
    return max(-bb.x0, -bb.y0, bb.x1 - w, bb.y1 - h) <= 0.01


class Breaks(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_framed_legend_keeps_both_parts(self):
        for t, g in ((C, {"column": "bars", "y": {"auto": True, "breakFrom": 25, "breakTo": 60}}), (G, {"column": "bars", "y": {"auto": True, "breakFrom": 12, "breakTo": 90}})):
            plain = graph.figure(t, dict(g, width=80, height=60))[0]
            framed = graph.figure(t, dict(g, width=80, height=60, legend={"show": True, "loc": "best", "title": "Groups", "frame": True, "groups": True}))[0]
            hp = sorted(a.get_position().height for a in plain.axes)
            hf = sorted(a.get_position().height for a in framed.axes)
            self.assertTrue(all(abs(a - b) < 0.05 for a, b in zip(hp, hf)), (hp, hf))  # the legend takes no room from the plot
            self.assertTrue(inside(framed))

    def test_crowded_legend_moves_under(self):
        names = ("Control", "Treated", "A very long group name indeed")
        t = {"kind": "column", "rows": 6, "excluded": [], "rowTitles": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in names],
             "cols": [[None] * 6] + [list(RNG.normal(m, 1, 6)) for m in (10, 80, 90)]}
        fig = graph.figure(t, {"column": "scatter", "width": 80, "height": 60, "y": {"auto": True, "breakFrom": 20, "breakTo": 60, "title": "A rather long Y axis title (units)"},
                                "legend": {"show": True, "groups": True, "loc": "outside"}})[0]
        self.assertTrue(inside(fig))
        width = max(a.get_position().width for a in fig.axes)
        self.assertGreater(width, 0.5)  # the plot keeps most of the width (it was crushed to 6 %)


class SigText(unittest.TestCase):
    def test_own_size(self):
        from matplotlib.figure import Figure
        for o in ({"_sigSize": 14}, {"_sigSize": 14, "brackets": "letters"}):
            ax = Figure(figsize=(3, 2)).add_subplot()
            ax.set_ylim(0, 10)
            graph.draw_brackets(ax, [[0, 1, 0.001], [0, 2, 0.2], [1, 2, 0.3]], {0: 0, 1: 1, 2: 2}, {0: 5, 1: 6, 2: 4}, 10, dict(o))
            self.assertTrue(ax.texts)
            self.assertTrue(all(abs(t.get_fontsize() - 14) < 1e-9 or abs(t.get_fontsize() - 14 * 0.85) < 1e-9 for t in ax.texts), [t.get_fontsize() for t in ax.texts])
        ax = Figure(figsize=(3, 2)).add_subplot()
        ax.set_ylim(0, 10)
        graph.draw_brackets(ax, [[0, 1, 0.001]], {0: 0, 1: 1}, {0: 5, 1: 6}, 10, {})
        self.assertAlmostEqual(ax.texts[0].get_fontsize(), 8.5)  # as before: 0.85 × the font size


if __name__ == "__main__":
    unittest.main()
