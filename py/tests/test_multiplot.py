"""0.5.16 (D51): a clustered heat map, a correlation plot (its r equal to numpy's), parallel coordinates and a wind
rose draw for tables of many variables; an XY graph takes a third and a fourth Y axis; a page layout reports each XY
panel's plot box, X range and data for the linked cursor. Run: python -m unittest discover -s py/tests"""
import os
import re
import sys
import unittest
import warnings

import matplotlib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(3)
N = 60
X = np.column_stack([RNG.normal(5 + np.repeat([0, 1, 2], 20) * 0.6, 0.4), RNG.normal(3, 0.4, N), RNG.normal(1.5 + np.repeat([0, 2, 3.5], 20), 0.4)])
MUL = {"kind": "multi", "rows": N, "rowTitles": list(np.repeat(["a", "b", "c"], 20)), "excluded": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("L", "W", "P")],
       "cols": [[None] * N] + [list(X[:, j]) for j in range(3)]}
XS = np.linspace(0, 10, 30)
XY = {"kind": "xy", "rows": 30, "excluded": [], "rowTitles": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in ("T", "P", "F", "pH")],
      "cols": [list(XS), list(20 + XS), list(1000 + 50 * np.sin(XS)), list(0.01 * XS ** 2), list(7 + 0.1 * np.cos(XS))]}


class ManyVariables(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_types_draw(self):
        for k in ("clustermap", "corrplot", "parallel"):
            with self.subTest(kind=k):
                self.assertGreater(len(graph.render(MUL, {"column": k}, [])["svg"]), 10000)
        svg = graph.render(MUL, {"column": "corrplot", "order": False}, [])["svg"]
        r = np.corrcoef(X, rowvar=False)
        for i, j in ((1, 0), (2, 0), (2, 1)):
            self.assertIn(f"{r[i, j]:.2f}".replace("-", "−"), svg)

    def test_wind_rose(self):
        d = RNG.vonmises(np.pi / 3, 2, 300) * 180 / np.pi % 360
        t = {"kind": "multi", "rows": 300, "rowTitles": [], "excluded": [], "sets": [{"title": "Dir", "entry": "rep", "reps": 1}, {"title": "Speed", "entry": "rep", "reps": 1}],
             "cols": [[None] * 300, list(d), list(RNG.gamma(2, 3, 300))]}
        with matplotlib.rc_context(graph.rc_for({})):
            fig, ax, *_ = graph.figure(t, {"column": "windrose"}, [])
        heights = {}
        for p in ax.patches:
            heights[round(p.get_x(), 6)] = heights.get(round(p.get_x(), 6), 0) + p.get_height()
        self.assertAlmostEqual(sum(heights.values()), 100, delta=1e-6)  # every observation in one sector and class
        self.assertEqual(ax.name, "polar")

    def test_third_and_fourth_axes(self):
        with matplotlib.rc_context(graph.rc_for({})):
            fig, ax, *_ = graph.figure(XY, {"sets": [{}, {"right": True}, {"axis": 3}, {"axis": 4}]}, [])
        self.assertEqual(len(fig.axes), 4)
        self.assertEqual(sorted(a.get_ylabel() for a in fig.axes[1:]), ["F", "P", "pH"])
        y4 = [a for a in fig.axes if a.get_ylabel() == "pH"][0]
        self.assertLessEqual(y4.get_ylim()[0], 6.9)
        self.assertGreaterEqual(y4.get_ylim()[1], 7.1)

    def test_page_reports_cursors(self):
        lay = {"width": 180, "height": 120, "items": [{"kind": "graph", "graph": 1, "x": 5, "y": 5, "w": 85, "h": 55}, {"kind": "text", "text": "Hi", "x": 100, "y": 5, "w": 50, "h": 10}]}
        t = dict(XY, sets=XY["sets"][:2], cols=XY["cols"][:3])
        c = graph.page(lay, {"1": {"table": t, "graph": {}, "overlays": []}})["cursors"]
        self.assertEqual(len(c), 1)
        b = c[0]["box"]
        self.assertTrue(5 / 180 < b[0] < b[2] < 90 / 180 and 5 / 120 < b[1] < b[3] < 60 / 120)
        self.assertEqual([s["name"] for s in c[0]["sets"]], ["T", "P"])
        self.assertEqual(c[0]["sets"][0]["y"][:2], [20.0, 20 + XS[1]])
        # 0.6.4 (#120): also graphs with a style (most XY graphs are "scatter", Points and lines); a waterfall has none
        for col, n in (("scatter", 1), ("waterfall", 0)):
            self.assertEqual(len(graph.page(lay, {"1": {"table": t, "graph": {"column": col}, "overlays": []}})["cursors"]), n, col)
        # 0.6.9 (#120): an X break gives a reading for each part, side by side; a Y break one line through both parts
        lo, hi = min(XS), max(XS)
        xb = graph.page(lay, {"1": {"table": t, "graph": {"x": {"breakFrom": lo + (hi - lo) * 0.3, "breakTo": lo + (hi - lo) * 0.6}}, "overlays": []}})["cursors"]
        self.assertEqual(len(xb), 2)
        self.assertLess(xb[0]["box"][2], xb[1]["box"][0] + 1e-9)
        self.assertLess(xb[0]["xlim"][1], xb[1]["xlim"][0])
        yb = graph.page(lay, {"1": {"table": t, "graph": {"y": {"breakFrom": 21, "breakTo": 22}}, "overlays": []}})["cursors"]
        plain = graph.page(lay, {"1": {"table": t, "graph": {}, "overlays": []}})["cursors"][0]["box"]
        self.assertEqual(len(yb), 1)
        self.assertLess(abs((yb[0]["box"][3] - yb[0]["box"][1]) - (plain[3] - plain[1])), 0.05)  # both parts, about the plot's height


class LayoutFontsAndSpeed(unittest.TestCase):
    """0.6.6 (#118, #121): each graph on a page keeps its own font unless the layout's Same font for all graphs is on;
    panel letters use the layout's font; a panel's first pass is kept, so a moved panel draws the same, faster."""
    def setUp(self):
        warnings.simplefilter("ignore")

    def _page(self, lay, panels):
        from matplotlib.figure import Figure
        keep, orig = {}, Figure.savefig
        Figure.savefig = lambda self, *a, **k: (keep.setdefault("f", self), orig(self, *a, **k))[1]
        try:
            r = graph.page(lay, panels)
        finally:
            Figure.savefig = orig
        keep["f"].canvas.draw()
        return keep["f"], r

    def test_fonts(self):
        from matplotlib.text import Text
        t = dict(XY, sets=XY["sets"][:2], cols=XY["cols"][:3])
        items = [{"kind": "graph", "graph": 1, "x": 0, "y": 0, "w": 90, "h": 70}, {"kind": "graph", "graph": 2, "x": 95, "y": 0, "w": 90, "h": 70}]
        panels = {"1": {"table": t, "graph": {"font": "DejaVu Serif", "title": "One"}, "overlays": []}, "2": {"table": t, "graph": {"font": "DejaVu Sans", "title": "Two"}, "overlays": []}}
        names = lambda sf: {x.get_fontname() for x in sf.findobj(Text) if x.get_text().strip() and x.get_text() not in ("A", "B")}
        f, _ = self._page({"width": 190, "height": 80, "letters": "A", "font": "DejaVu Sans Mono", "items": items}, panels)
        self.assertEqual([names(sf) for sf in f.subfigs], [{"DejaVu Serif"}, {"DejaVu Sans"}])  # each graph its own
        self.assertEqual({x.get_fontname() for x in f.findobj(Text) if x.get_text() in ("A", "B")}, {"DejaVu Sans Mono"})  # letters: the layout's
        f, _ = self._page({"width": 190, "height": 80, "letters": "A", "font": "DejaVu Sans Mono", "oneFont": True, "items": items}, panels)
        self.assertEqual([names(sf) for sf in f.subfigs], [{"DejaVu Sans Mono"}] * 2)  # Same font for all graphs

    def test_moved_panel_same_and_kept(self):
        t = dict(XY, sets=XY["sets"][:2], cols=XY["cols"][:3])
        lay = lambda x: {"width": 200, "height": 100, "letters": "none", "items": [{"kind": "graph", "graph": 1, "x": x, "y": 5, "w": 90, "h": 70}]}
        pan = {"1": {"table": t, "graph": {}, "overlays": []}}
        graph._PASS1.clear()
        f1, _ = self._page(lay(5), pan)
        n = len(graph._PASS1)
        f2, _ = self._page(lay(60), pan)  # moved: the first pass is reused
        self.assertEqual(len(graph._PASS1), n)
        b1, b2 = f1.subfigs[0].axes[0].get_position(), f2.subfigs[0].axes[0].get_position()
        self.assertEqual([round(v, 6) for v in b1.bounds], [round(v, 6) for v in b2.bounds])  # the same plot in its panel
        self.assertAlmostEqual(f2.subfigs[0].bbox.x0 - f1.subfigs[0].bbox.x0, 55 / 200 * f1.bbox.width, 3)  # the panel 55 mm further right
        t2 = dict(t, cols=[t["cols"][0], [v * 10 for v in t["cols"][1]], t["cols"][2]])
        self._page(lay(60), {"1": {"table": t2, "graph": {}, "overlays": []}})  # other data: drawn anew
        self.assertEqual(len(graph._PASS1), n + 1)


if __name__ == "__main__":
    unittest.main()


class NotesLayerAndLayoutSize(unittest.TestCase):
    """0.6.17 (#129, #118): notes under or over the data in their list's order; a layout's own font size for every graph."""
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_notes_layer(self):
        t = dict(XY, sets=XY["sets"][:1], cols=XY["cols"][:2])
        notes = [{"kind": "text", "x": 1, "y": 20, "text": "over"}, {"kind": "box", "x": 1, "y": 20, "x2": 3, "y2": 21, "under": True}, {"kind": "text", "x": 2, "y": 20, "text": "later"}]
        fig, ax, _, _ = graph.figure(t, {"notes": notes})
        data = min(a.get_zorder() for a in ax.lines + ax.collections)
        z = {getattr(a, "get_text", lambda: "box")(): a.get_zorder() for a in ax.texts + ax.patches if a.get_zorder() not in (1, 0)}
        self.assertLess(z["box"], data)
        self.assertGreater(z["over"], data)
        self.assertGreater(z["later"], z["over"])

    def test_layout_size(self):
        lay = {"width": 180, "height": 120, "fontSize": 14, "items": [{"kind": "graph", "graph": 1, "x": 5, "y": 5, "w": 85, "h": 55}]}
        t = dict(XY, sets=XY["sets"][:1], cols=XY["cols"][:2])
        import re

        def sizes(l, gfs):
            graph._PASS1.clear()
            svg = graph.page(l, {"1": {"table": t, "graph": {"fontSize": gfs}, "overlays": []}})["svg"]
            return set(re.findall(r"font-size: ?([0-9.]+)px", svg))
        self.assertIn("14", sizes(dict(lay, oneSize=True), 30))  # the layout's 14 pt for the graph, not its own 30
        self.assertNotIn("30", sizes(dict(lay, oneSize=True), 30))
        self.assertIn("30", sizes(lay, 30))  # without it, 14 is only the least a graph's text is
        self.assertIn("14", sizes(lay, 8))
