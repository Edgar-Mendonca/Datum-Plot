"""0.6.19 (#133, #132): every graph type stays inside its picture at 80 × 60 mm with long titles and an outside legend;
the Taylor diagram follows hide, symbols, its ticks and the legend's place (made-up data)."""
import os
import sys
import unittest
import warnings

import matplotlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from datum import graph  # noqa: E402
from fitcases import LONG, cases  # noqa: E402


def overflow(t, g):
    with matplotlib.rc_context(graph.rc_for(g)):
        fig, ax, leg, _ = graph.figure(t, g)
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        bb = fig.get_tightbbox(r).transformed(fig.dpi_scale_trans)
        return max(0.0, -bb.x0, -bb.y0, bb.x1 - fig.bbox.width, bb.y1 - fig.bbox.height), ax, leg


class Inside(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_every_graph_type_fits(self):
        for t, g in cases():
            with self.subTest(kind=t["kind"], graph=g):
                o, _, _ = overflow(t, {**g, **LONG, "width": 80, "height": 60})
                self.assertLess(o, 1.0)

    def test_wide_legend_and_best_place(self):
        xy = cases()[0][0]
        o, _, leg = overflow(xy, {"sets": [{}, {}, {"right": True}], "legend": {"show": True, "loc": "upper left", "cols": 2, "title": "Runs of the experiment", "frame": True}})
        self.assertLess(o, 1.0)
        # a "best" legend that would sit on the data goes outside the plot
        dense = dict(xy, rows=60, cols=[list(range(60))] + [[float(i % 7) for i in range(60)] for _ in range(3)])
        _, ax, leg = overflow(dense, {"legend": {"show": True, "loc": "best", "title": "Runs", "frame": True}})
        r = ax.figure.canvas.get_renderer()
        self.assertFalse(graph.legend_covers_data(ax, leg, r))


class Taylor(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_hide_symbol_ticks_stats(self):
        col = cases()[6][0]  # the column table drawn as a Taylor diagram
        _, ax, leg = overflow(col, {"column": "taylor"})
        names = [x.get_text() for x in leg.get_texts()]
        self.assertEqual(len(names), 4)
        self.assertNotIn("RMSD", " ".join(names))  # small picture: names only
        self.assertEqual(len(ax.get_xticks()), 7)  # thinned correlation ticks
        _, ax, leg = overflow(col, {"column": "taylor", "sets": [{}, {"show": False}, {"symbol": "square"}, {}], "plot": {"ticks": "0.5, 0.9", "stats": "on"}})
        names = [x.get_text() for x in leg.get_texts()]
        self.assertEqual(len(names), 3)
        self.assertIn("RMSD", names[1])
        self.assertEqual(len(ax.get_xticks()), 2)
        self.assertIn("s", [ln.get_marker() for ln in ax.lines])
        _, ax, leg = overflow(col, {"column": "taylor", "legend": {"show": True, "loc": "lower left"}, "x": {"auto": False, "max": 3, "step": 1}})
        self.assertEqual((ax.get_ylim()[1], len([v for v in ax.get_yticks() if 0 <= v <= 3])), (3, 4))
        self.assertEqual(leg._loc, 3)  # lower left


if __name__ == "__main__":
    unittest.main()
