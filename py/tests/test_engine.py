"""Engine tests: statistics against values from R, graphs render and report their geometry.
Run: python -m unittest discover -s py/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import matplotlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from datum import graph, stats  # noqa: E402


def table(cols, sets, excluded=()):
    return {"rows": max(len(c) for c in cols), "xTitle": "Time", "xUnits": "h", "yTitle": "Response", "yUnits": "", "sets": sets, "cols": cols, "excluded": [list(e) for e in excluded]}


REP3 = {"title": "Control", "entry": "rep", "reps": 3}


class Stats(unittest.TestCase):
    def test_describe_matches_r(self):
        # R: x <- c(2.1, 2.5, 2.9); mean(x); sd(x); sd(x)/sqrt(3); qt(.975, 2) * sd(x)/sqrt(3)
        d = stats.describe([2.1, 2.5, 2.9])
        self.assertAlmostEqual(d["mean"], 2.5, places=12)
        self.assertAlmostEqual(d["sd"], 0.4, places=12)
        self.assertAlmostEqual(d["sem"], 0.2309401077, places=9)
        self.assertAlmostEqual(d["ci"], 0.9936551, places=6)

    def test_ci_large_n(self):
        # R: x <- 1:20; qt(.975, 19) * sd(x) / sqrt(20)  -> 2.768811
        self.assertAlmostEqual(stats.describe(list(range(1, 21)))["ci"], 2.768811, places=5)

    def test_single_value_has_no_spread(self):
        d = stats.describe([4.0, None])
        self.assertEqual((d["n"], d["sd"], d["sem"], d["ci"]), (1, 0.0, 0.0, 0.0))
        self.assertIsNone(stats.describe([None]))

    def test_excluded_and_empty_cells_are_skipped(self):
        t = table([[1, 2, None], [10, 20, 30], [12, 99, 30], [None, 22, 30]], [REP3], excluded=[(1, 2)])
        s = stats.summarize(t)[0]
        self.assertEqual([p["x"] for p in s], [1, 2])  # row 3 has no X
        self.assertEqual(s[0]["values"], [10, 12])
        self.assertEqual(s[1]["values"], [20, 22])  # 99 is excluded
        self.assertAlmostEqual(s[1]["mean"], 21)

    def test_entered_mean_sd_n(self):
        t = table([[1], [5.0], [2.0], [4]], [{"title": "A", "entry": "msn", "reps": 1}])
        p = stats.summarize(t)[0][0]
        self.assertAlmostEqual(p["sem"], 1.0)
        self.assertAlmostEqual(p["ci"], 3.182446 * 1.0, places=5)  # R: qt(.975, 3)
        t["sets"][0]["entry"] = "mesn"
        p = stats.summarize(t)[0][0]
        self.assertAlmostEqual(p["sd"], 4.0)

    def test_set_columns(self):
        t = table([[0]] * 6, [REP3, {"entry": "msn", "reps": 1}])
        self.assertEqual(stats.set_columns(t), [(1, 3), (4, 3)])


class Graphs(unittest.TestCase):
    T = table([[1, 2, 4, 8], [1, 2, 3, 4], [1.2, 2.2, 3.1, 4.4], [0.9, 1.8, 2.7, 4.1], [2, 3, 4, 5], [2.1, 3.3, 4.2, 5.1], [None] * 4],
              [REP3, {"title": "Treated", "entry": "rep", "reps": 3}])

    def test_render_svg_and_geometry(self):
        r = graph.render(self.T, {"width": 80, "height": 60, "error": "sem"})
        self.assertTrue(r["svg"].lstrip().startswith("<?xml"))
        self.assertIn("<svg", r["svg"])
        self.assertAlmostEqual(r["w"], 80 / 25.4 * 72, places=3)
        x0, y0, x1, y1 = r["plot"]
        self.assertTrue(0 < x0 < x1 < r["w"] and 0 < y0 < y1 < r["h"])
        self.assertIsNotNone(r["legend"])  # two data sets
        self.assertEqual(len(r["points"]), 8)
        self.assertEqual(r["ylim"][0], 0)  # positive data: Y starts at zero
        self.assertIn("Time (h)", r["svg"])  # text stays text (editable in drawing programs)

    def test_log_axis_and_fixed_range(self):
        r = graph.render(self.T, {"x": {"scale": "log"}, "y": {"auto": False, "min": 0, "max": 10, "step": 2}})
        self.assertTrue(r["xlog"])
        self.assertEqual(r["ylim"], [0, 10])

    def test_each_replicate_frame_style_and_hidden_set(self):
        r = graph.render(self.T, {"points": "each", "style": "frame", "line": True, "sets": [{}, {"show": False}]})
        self.assertIsNone(r["legend"])
        self.assertEqual(len(r["points"]), 4)

    def test_empty_table(self):
        r = graph.render(table([[]], [REP3]), {})
        self.assertIn("Enter X and Y values", r["svg"])

    def test_export_formats(self):
        with tempfile.TemporaryDirectory() as d:
            for fmt in ("png", "svg", "pdf", "tiff", "eps"):
                p = os.path.join(d, f"g.{fmt}")
                graph.export(self.T, {}, fmt, p, dpi=150)
                self.assertGreater(os.path.getsize(p), 500, fmt)
            with open(os.path.join(d, "g.png"), "rb") as f:
                self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")
        self.assertTrue(graph.export(self.T, {}, "png", dpi=72)["data"].startswith("iVBOR"))


class Medians(unittest.TestCase):
    """0.3.12: median error bars, against R: quantile(x, c(.25, .75)) (type 7) and the order-statistic CI."""
    X = [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]

    def test_spread(self):
        self.assertEqual(graph.spread(self.X, "median_iqr"), (5.5, 2.25, 2.25))  # Q1 3.25, Q3 7.75
        self.assertEqual(graph.spread(self.X, "median_range"), (5.5, 4.5, 94.5))
        self.assertEqual(graph.spread(self.X, "median_ci"), (5.5, 3.5, 3.5))  # ranks 2 and 9 (coverage 97.9 %)
        m, lo, hi = graph.spread(self.X, "sem")
        self.assertAlmostEqual((m, lo), (14.5, 9.535023160258534))

    def test_every_graph_draws_medians(self):
        xy = table([[1, 2], [1, 2], [2, 3], [9, 50], [None] * 2, [None] * 2, [None] * 2], [REP3, {"title": "Treated", "entry": "rep", "reps": 3}])
        r = graph.render(xy, {"error": "median_iqr"})
        self.assertEqual([p[2] for p in r["points"] if p[0] == 0], [2.0, 3.0])  # medians, not means (4 and 18.3)
        col = {"name": "T", "kind": "column", "rows": 10, "sets": [{"title": "G", "entry": "rep", "reps": 1}], "cols": [[None] * 10, self.X], "excluded": [], "xTitle": "", "yTitle": "Y"}
        grp = {"kind": "grouped", "rows": 1, "rowTitles": ["L"], "sets": [{"title": "A", "entry": "rep", "reps": 10}], "cols": [[None]] + [[v] for v in self.X], "excluded": []}
        nest = dict(col, kind="nested", rows=4, sets=[{"title": "G", "entry": "rep", "reps": 3}], cols=[[None] * 4, [1, 2, 3, 4], [2, 3, 4, 5], [9, 9, 9, 9]])
        for kind in ("median_iqr", "median_range", "median_ci"):
            for t, extra in ((col, {"column": "bars"}), (col, {"column": "scatter"}), (grp, {}), (nest, {})):
                self.assertIn("<svg", graph.render(t, dict(extra, error=kind))["svg"])
        self.assertEqual(graph.render(col, {"column": "bars", "error": "median_iqr"})["points"][0][2], 5.5)


class Swarm(unittest.TestCase):
    """0.3.14: a crowded group is squeezed to its width, never piled in a column at the edge."""
    def test_crowded_groups_fit_without_a_column_at_the_edge(self):
        import numpy as np
        rng = np.random.default_rng(1)
        v = np.r_[rng.uniform(10, 70, 120), rng.uniform(100, 180, 40)]
        off = graph.swarm(v, 6.0, 0.05, 0.38)
        self.assertLessEqual(np.abs(off).max(), 0.38 + 1e-12)
        edge = np.sum(np.isclose(np.abs(off), np.abs(off).max()))
        self.assertLessEqual(edge, 6, "no pile of dots at the edge")
        self.assertLess(abs(off.mean()), 0.05, "the cloud stays centred")
        few = graph.swarm(np.array([1.0, 1, 1, 5]), 0.5, 0.1, 0.38)
        self.assertEqual(list(few), [0.0, 0.1, -0.1, 0.0])  # small groups: unchanged spacing

    def test_equal_values_are_centred(self):
        # 0.4.13 (#54): an even number of equal values sat half a dot to the right; odd numbers were already centred
        import numpy as np
        for n in (2, 3, 4, 5):
            off = graph.swarm(np.array([3.0] * n + [2.0]), 0.2, 0.1, 0.38)
            row = off[:n]
            self.assertAlmostEqual(row.max() + row.min(), 0.0, places=12, msg=f"{n} equal values")
            self.assertAlmostEqual(sorted(row)[1] - sorted(row)[0], 0.1, places=12, msg="still a dot apart")
            self.assertEqual(off[n], 0.0, "a lone dot stays in the middle")


class OrderAndColours(unittest.TestCase):
    """0.3.15: a column graph's own order of data sets (#23), and fill and border colours (#20)."""
    T = {"name": "T", "kind": "column", "rows": 3, "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Alpha", "Beta", "Gamma")],
         "cols": [[None] * 3, [1, 2, 3], [2, 3, 4], [5, 6, 7]], "excluded": [], "xTitle": "", "yTitle": "Y"}

    def test_order_moves_groups_not_their_colours(self):
        import re
        svg = graph.render(self.T, {"column": "bars", "order": [2, 0]})["svg"]
        names = [n for n in re.findall(r">([A-Za-z]+)</text>", svg) if n in ("Alpha", "Beta", "Gamma")]
        self.assertEqual(names, ["Gamma", "Alpha", "Beta"])
        self.assertEqual(graph.ordered({"order": [2, 0]}, [0, 1, 2]), [2, 0, 1])
        self.assertEqual(graph.ordered({}, [0, 1, 2]), [0, 1, 2])

    def test_fill_and_border(self):
        st = graph.style_of({"sets": [{"color": "#111111", "fill": "#ABCDEF"}]}, 0)
        self.assertEqual((st["color"], st["fill"], st["edge"]), ("#111111", "#ABCDEF", graph.OKABE_ITO[0]))  # 0.3.21: the border follows the scheme, not the symbol
        svg = graph.render(self.T, {"column": "bars", "sets": [{"fill": "#abcdef", "edge": "#123456"}]})["svg"].lower()
        self.assertIn("#abcdef", svg)
        self.assertIn("#123456", svg)


class LegendAndBreak(unittest.TestCase):
    """0.3.20: column graphs show their groups' legend when it is on (#36); a break's position and ticks (#34)."""
    T = {"name": "T", "kind": "column", "rows": 3, "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Alpha", "Beta")],
         "cols": [[None] * 3, [1, 2, 3], [20, 30, 40]], "excluded": [], "xTitle": "", "yTitle": "Y"}

    def test_column_legend_only_when_switched_on(self):
        for kind in ("bars", "scatter", "box", "violin"):
            on = graph.render(self.T, {"column": kind, "legend": {"show": True, "loc": "lower left", "groups": True}})
            off = graph.render(self.T, {"column": kind, "legend": {"show": True, "loc": "lower left"}})
            self.assertIsNotNone(on["legend"], kind)
            self.assertIsNone(off["legend"], "graphs made before 0.3.20 stay as they were")

    def test_break_shares_and_ticks(self):
        self.assertEqual(graph.break_shares({"breakRatio": 0.75}, True), [0.25, 0.75])
        self.assertEqual([round(v, 9) for v in graph.break_shares({"breakRatio": 5}, False)], [0.9, 0.1], "kept within 10–90 %")
        g = {"column": "bars", "y": {"breakFrom": 5, "breakTo": 15, "breakRatio": 0.3, "breakStep": 5}}
        r = graph.render(self.T, g)
        self.assertIn("<svg", r["svg"])
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(self.T, g)
        top, low = sorted(fig.axes, key=lambda a: -a.get_position().y0)[:2]
        share = low.get_position().height / (low.get_position().height + top.get_position().height)
        self.assertAlmostEqual(share, 0.3, delta=0.04)
        self.assertTrue(all(abs(t % 5) < 1e-9 for t in top.get_yticks()), "ticks every 5 above the break")


class FrameAndBreaks(unittest.TestCase):
    """0.4.58 (tester): with the Frame style, a broken axis draws no ticks on the sides hidden inside the gap, and
    keeps the frame's ticks on the outer sides."""

    def ticks_on(self, ax, side):
        axis, k = (ax.xaxis, "tick2line") if side == "top" else (ax.yaxis, "tick2line") if side == "right" else (ax.xaxis, "tick1line") if side == "bottom" else (ax.yaxis, "tick1line")
        return any(getattr(t, k).get_visible() for t in axis.get_major_ticks())

    def check(self, tbl, g):
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, *_ = graph.figure(tbl, g)
        for ax in fig.axes:
            for side in ("top", "right", "bottom", "left"):
                if not ax.spines[side].get_visible():
                    self.assertFalse(self.ticks_on(ax, side), f"ticks on the hidden {side} side")
        return fig

    def test_y_break_xy(self):
        T = table([[1, 2, 3, 4], [1, 2, 30, 40]], [{"title": "A", "entry": "rep", "reps": 1}])
        fig = self.check(T, {"style": "frame", "y": {"breakFrom": 5, "breakTo": 25}})
        top = max(fig.axes, key=lambda a: a.get_position().y0)
        self.assertTrue(self.ticks_on(top, "top"), "the frame's top ticks stay")

    def test_x_break_xy(self):
        T = table([[1, 2, 30, 40], [1, 2, 3, 4]], [{"title": "A", "entry": "rep", "reps": 1}])
        fig = self.check(T, {"style": "frame", "x": {"breakFrom": 5, "breakTo": 25}})
        rt = max(fig.axes, key=lambda a: a.get_position().x0)
        self.assertTrue(self.ticks_on(rt, "right"), "the frame's right ticks stay")

    def test_y_break_column(self):
        self.check(LegendAndBreak.T, {"style": "frame", "column": "bars", "y": {"breakFrom": 5, "breakTo": 15}})


class ThreeDMinor(unittest.TestCase):
    def test_minor_ticks_in_3d(self):  # 0.4.58 (tester)
        from matplotlib.figure import Figure
        from datum import three
        f = Figure()
        ax = f.add_subplot(projection="3d")
        ax.plot([0, 10], [0, 10], [0, 10])
        three.view(ax, {"x": {"minor": True}, "y": {"minor": False}})
        f.savefig(__import__("io").BytesIO(), format="png")
        self.assertGreater(len(ax.xaxis.get_minorticklocs()), 0)
        self.assertEqual(len(ax.yaxis.get_minorticklocs()), 0)


class TicksAndSpines(unittest.TestCase):
    """0.4.59 (tester): the axis lines' width, the ticks' length and width, minor ticks by number or by step, and an
    X break on a table of many variables."""
    XY = table([[0, 2, 4, 6, 8, 10], [1, 2, 3, 4, 5, 6]], [{"title": "A", "entry": "rep", "reps": 1}])

    def fig(self, g, T=None):
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(T or self.XY, g)
            fig.canvas.draw()
        return fig, ax

    def test_widths_and_lengths(self):
        fig, ax = self.fig({"axisWidth": 2.5, "tickLength": 7, "tickWidth": 1.5, "minorLength": 3, "minorWidth": 0.4, "x": {"minor": True}})
        self.assertEqual(ax.spines["left"].get_linewidth(), 2.5)
        t, m = ax.xaxis.get_major_ticks()[0].tick1line, ax.xaxis.get_minor_ticks()[0].tick1line
        self.assertEqual((t.get_markersize(), t.get_markeredgewidth()), (7, 1.5))
        self.assertEqual((m.get_markersize(), m.get_markeredgewidth()), (3, 0.4))

    def test_defaults_unchanged(self):
        fig, ax = self.fig({"x": {"minor": True}})
        t, m = ax.xaxis.get_major_ticks()[0].tick1line, ax.xaxis.get_minor_ticks()[0].tick1line
        self.assertEqual((ax.spines["left"].get_linewidth(), t.get_markersize(), t.get_markeredgewidth(), m.get_markersize(), m.get_markeredgewidth()), (1, 4, 1, 2, 0.6))

    def minors(self, a):
        fig, ax = self.fig({"x": {"minor": True, "auto": False, "min": 0, "max": 10, "step": 2, **a}})
        lo, hi = ax.get_xlim()
        return [round(v, 6) for v in ax.xaxis.get_minorticklocs() if lo <= v <= hi]

    def test_minor_by_number_and_step(self):
        self.assertEqual(len(self.minors({"minorCount": 3})), 5 * 3, "three between each pair of majors")
        self.assertEqual(self.minors({"minorStep": 0.5}), [v / 2 for v in range(21) if v % 4])
        self.assertEqual(self.minors({"minorStep": 1e-6}), [], "a step far too small draws none")

    def test_x_break_many_variables(self):
        T = {"kind": "multi", "rows": 4, "sets": [{"title": k, "entry": "rep", "reps": 1} for k in ("X", "Y")], "excluded": [], "xTitle": "", "yTitle": "", "rowTitles": [],
             "cols": [[None] * 4, [1, 2, 30, 40], [1, 2, 3, 4]]}
        fig, ax = self.fig({"style": "frame", "x": {"breakFrom": 5, "breakTo": 25}}, T)
        self.assertEqual(len(fig.axes), 2)
        self.assertLessEqual(fig.axes[0].get_xlim()[1], 5)


class ColourMapsAndBars(unittest.TestCase):
    """0.4.60 (tester): every colour map, reversed ones, and the colour bar's place, length, thickness and title."""
    M = {"name": "M", "kind": "matrix", "rows": 3, "xTitle": "X", "yTitle": "Z", "excluded": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("1", "2", "3")],
         "cols": [[1, 2, 3], [1, 2, 3], [2, 3, 4], [3, 4, 9]]}

    def fig(self, g, T=None):
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(T or self.M, g)
            fig.canvas.draw()
        return fig, ax

    def bar(self, fig, ax):
        return [a for a in fig.axes if a is not ax]

    def test_every_map_and_reverse(self):
        from matplotlib import colormaps
        for k, name in graph.CMAPS.items():
            self.assertIn(name, colormaps)
            self.assertEqual(len(graph.palette({"palette": k}, 3)), 3)
        lo = lambda g: tuple(self.fig({"column": "heatmap", **g})[1].collections[0].get_facecolors()[0])
        self.assertNotEqual(lo({}), lo({"cmapReverse": True}))
        self.assertEqual(lo({"palette": "magma", "cmapReverse": True})[:3], tuple(colormaps["magma"](1.0)[:3]))
        self.assertEqual(graph.palette({"palette": "viridis", "cmapReverse": True}, 3), graph.palette({"palette": "viridis"}, 3)[::-1])

    def test_place_length_thickness_title(self):
        fig, ax = self.fig({"column": "heatmap", "cbarLoc": "none"})
        self.assertEqual(self.bar(fig, ax), [])
        fig, ax = self.fig({"column": "heatmap", "cbarLoc": "left", "cbarTitle": "Hardness"})
        cb, = self.bar(fig, ax)
        self.assertLess(cb.get_position().x1, ax.get_position().x0)
        self.assertEqual(cb.get_ylabel(), "Hardness")
        fig, ax = self.fig({"column": "heatmap", "cbarLoc": "bottom", "cbarLength": 50, "cbarWidth": 2})
        cb, = self.bar(fig, ax)
        p, q = cb.get_position(), ax.get_position()
        self.assertLess(p.y1, q.y0)
        self.assertAlmostEqual(p.width / q.width, 0.5, delta=0.05)
        self.assertAlmostEqual(p.height * fig.get_size_inches()[1] * 25.4, 2, delta=0.4)

    def test_gap_inside_and_own_ticks(self):
        # 0.4.72 (#80): a gap in mm (negative is closer) and places inside the plot
        def gap(g):
            fig, ax = self.fig({"column": "heatmap", **g})
            return self.bar(fig, ax)[0].get_window_extent().x0 - ax.get_window_extent().x1
        self.assertLess(gap({"cbarPad": -3}), gap({}))
        self.assertGreater(gap({"cbarPad": 5}), gap({}))
        fig, ax = self.fig({"column": "heatmap", "cbarLoc": "inside-ur"})
        cax, = ax.child_axes
        a, b = cax.get_window_extent(), ax.get_window_extent()
        self.assertTrue(b.x0 < a.x0 < a.x1 < b.x1 and b.y0 < a.y0 < a.y1 < b.y1)  # inside the plot
        self.assertGreater(a.y0, (b.y0 + b.y1) / 2)  # the upper half
        self.assertEqual(cax.yaxis.get_ticks_position(), "left")  # the numbers face into the plot
        # 0.4.72 (#79): the colour bar's ticks are its own; the graph's tick settings no longer change it
        tick = lambda g: self.bar(*self.fig({"column": "heatmap", **g}))[0].yaxis.get_major_ticks()[0].tick1line
        self.assertEqual((tick({"tickLength": 9, "tickWidth": 3}).get_markersize(), tick({"tickLength": 9, "tickWidth": 3}).get_markeredgewidth()), (4.0, 1.0))
        self.assertEqual(tick({"cbarTickLength": 7, "cbarTickWidth": 2}).get_markersize(), 7.0)
        self.assertEqual(self.bar(*self.fig({"column": "heatmap", "cbarLineWidth": 2.5}))[0].spines["outline"].get_linewidth(), 2.5)

    def test_direction(self):
        # 0.4.77 (#80): horizontal or vertical, inside the plot or in the usual place
        fig, ax = self.fig({"column": "heatmap", "cbarLoc": "inside-ll", "cbarOrient": "horizontal"})
        cax, = ax.child_axes
        a, b = cax.get_window_extent(), ax.get_window_extent()
        self.assertGreater(a.width, 3 * a.height)
        self.assertLess(a.y1, (b.y0 + b.y1) / 2)
        self.assertEqual(cax.xaxis.get_ticks_position(), "top")  # the numbers face into the plot
        cb, = self.bar(*self.fig({"column": "heatmap", "cbarOrient": "horizontal"}))
        p = cb.get_position()
        self.assertGreater(p.width, p.height)
        cax, = self.fig({"column": "heatmap", "cbarLoc": "inside-ur", "cbarOrient": "vertical"})[1].child_axes
        self.assertGreater(cax.get_window_extent().height, cax.get_window_extent().width)

    def test_3d_axes_take_the_graphs_tick_length(self):
        # 0.4.72 (#79): the Graph page's tick length reached only the colour bar; now the 3D axes
        for g, k in (({"column": "surface"}, 1.0), ({"column": "surface", "tickLength": 8}, 2.0)):
            fig, ax = self.fig(g)
            # 0.6.5 (#119): the whole length (0.3 of the axis' share) now goes one way, outward by default
            tk = ax.xaxis._axinfo["tick"]
            self.assertAlmostEqual(tk["outward_factor"] + tk["inward_factor"], 0.3 * k)
            self.assertAlmostEqual(ax.zaxis._axinfo["tick"]["outward_factor"], 0.3 * k)

    def test_heat_map_numbers_stay_readable(self):
        T = {"kind": "grouped", "rows": 3, "rowTitles": ["a", "b", "c"], "excluded": [], "sets": [{"title": "A", "entry": "rep", "reps": 1}], "cols": [[None] * 3, [1, 5, 9]]}
        for rev in (False, True):
            fig, ax = self.fig({"column": "heatmap", "palette": "grey", "cmapReverse": rev}, T)
            cols = [t.get_color() for t in ax.texts]
            self.assertEqual(cols, ["white", "black", "black"][::-1] if rev else ["white", "black", "black"], rev)


class RasterAndStyleFile(unittest.TestCase):
    """0.4.61 (tester): heavy layers as pixels inside vector files (only when asked), and a .mplstyle file that wins."""
    M = {"name": "M", "kind": "matrix", "rows": 60, "xTitle": "X", "yTitle": "Z", "excluded": [], "sets": [{"title": str(j), "entry": "rep", "reps": 1} for j in range(60)],
         "cols": [list(range(60))] + [[float((i * j) % 17) for i in range(60)] for j in range(60)]}
    XY = table([[1, 2, 3], [1, 4, 9]], [{"title": "A", "entry": "rep", "reps": 1}])
    STYLE = "# a journal's style\nfont.size : 13\naxes.prop_cycle : cycler('color', ['E24A33', '348ABD'])\naxes.linewidth: 2.5\nxtick.minor.visible: True\n" \
            "lines.linewidth: 3\ntext.usetex : True\nsavefig.dpi: 50\nfigure.figsize: 20, 20\nnot.a.setting: 4\naxes.grid: True\n"

    def export(self, g, fmt):
        import base64
        return base64.b64decode(graph.export(self.M, {"column": "heatmap", **g}, fmt, dpi=150)["data"])

    def test_rasterize_only_when_asked(self):
        vec, ras = self.export({}, "pdf"), self.export({"rasterize": True}, "pdf")
        n = lambda pdf: pdf.count(b"/Subtype /Image")  # 0.4.77 (#89): the colour bar's strip is shapes too, unless pixels are asked for
        self.assertEqual((n(vec), n(ras)), (0, 2))
        self.assertEqual(self.export({}, "svg").count(b"<image"), 0)
        self.assertLess(len(ras), len(vec) / 3, "much smaller")
        self.assertEqual(self.export({"rasterize": True}, "svg").count(b"<image"), 2)
        self.assertEqual(graph.render(self.M, {"column": "heatmap", "rasterize": True})["svg"].count("<image"), 1, "the window stays as drawn")
        self.assertGreater(self.export({"rasterize": True, "column": "surface"}, "svg").count(b"<image"), self.export({"column": "surface"}, "svg").count(b"<image"), "3D surfaces too")

    def test_style_file_is_read_safely(self):
        st = graph.style_rc(self.STYLE)
        self.assertEqual(sorted(st), ["axes.grid", "axes.linewidth", "axes.prop_cycle", "font.size", "lines.linewidth", "xtick.minor.visible"])
        self.assertEqual(graph.style_rc(""), {})
        self.assertEqual(graph.style_rc("this is not a style file\n\x00"), {})

    def test_style_file_wins_over_everything(self):
        g = {"mplstyle": self.STYLE, "fontSize": 8, "axisWidth": 1, "sets": [{"color": "#00ff00", "width": 1}], "x": {"minor": False}, "y": {"grid": False}}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(self.XY, g)
            fig.canvas.draw()
        self.assertEqual(ax.spines["left"].get_linewidth(), 2.5)
        self.assertEqual(ax.xaxis.label.get_fontsize(), 13)
        self.assertGreater(len(ax.xaxis.get_minorticklocs()), 0)
        self.assertTrue(ax.yaxis.get_gridlines()[0].get_visible())
        line = [l for l in ax.lines if len(l.get_xdata()) == 3][0]
        self.assertEqual((matplotlib.colors.to_hex(line.get_color()), line.get_linewidth()), ("#e24a33", 3))
        self.assertEqual(graph.render(self.XY, g)["colors"], ["#e24a33"])


class YoursOverStyles(unittest.TestCase):
    """0.4.74 (#84): what you set yourself (`mine`) wins over a style file, unless the graph lets the style win."""
    STYLE = RasterAndStyleFile.STYLE

    def test_your_settings_win(self):
        g = {"mplstyle": self.STYLE, "fontSize": 9, "axisWidth": 1.2, "palette": "grey", "y": {"minor": False}}
        rc = lambda x: graph.rc_for(x)
        self.assertEqual((rc(g)["font.size"], rc(g)["axes.linewidth"]), (13, 2.5))  # nothing of yours recorded: the style's (as before)
        mine = {**g, "mine": ["fontSize", "axisWidth", "palette", "y.minor"]}
        self.assertEqual((rc(mine)["font.size"], rc(mine)["axes.linewidth"]), (9, 1.2))
        self.assertEqual(graph.styled(mine)["fontSize"], 9)
        self.assertFalse(graph.styled(mine)["y"]["minor"])
        self.assertTrue(graph.styled(mine)["x"]["minor"])  # what you did not set still follows the style
        self.assertEqual(graph.palette(mine, 2)[0], graph.palette({"palette": "grey"}, 2)[0])
        self.assertEqual(graph.palette(g, 2), ["#e24a33", "#348abd"])
        wins = {**mine, "styleWins": True}
        self.assertEqual((rc(wins)["font.size"], graph.styled(wins)["fontSize"], graph.palette(wins, 2)[0]), (13, 13, "#e24a33"))

    def test_data_sets_own_look_wins(self):
        # 0.4.78 (#91): a data set's colour, symbol size and line width you set yourself stay under a style file
        sets = [{"color": "#112233", "size": 11, "width": 0.5}, {"color": "#445566", "size": 11, "width": 0.5}]
        look = lambda g, k: (lambda s: (s["color"], s["size"], s["width"]))(graph.style_of(graph.styled(g), k, graph.palette(g, 2)))
        g = {"mplstyle": self.STYLE + "lines.markersize: 4\n", "sets": sets}
        self.assertEqual(look(g, 0), ("#e24a33", 4.0, 3.0))  # nothing of yours recorded: the style's (as before)
        own = {**g, "mine": ["sets.0.color", "sets.0.size", "sets.0.width"]}
        self.assertEqual((look(own, 0), look(own, 1)), (("#112233", 11, 0.5), ("#348abd", 4.0, 3.0)))  # only that data set's
        self.assertEqual(look({**own, "styleWins": True}, 0), ("#e24a33", 4.0, 3.0))


class GridAndFrame(unittest.TestCase):
    """0.4.73 (#81, #83): gridlines' width, colour, opacity and minor gridlines (3D too); each side of the frame."""
    T = {"kind": "xy", "rows": 6, "rowTitles": [], "excluded": [], "xTitle": "X", "yTitle": "Y", "sets": [{"title": "A", "entry": "rep", "reps": 1}], "cols": [[0, 1, 2, 3, 4, 5], [1, 3, 2, 5, 4, 6]]}

    def fig(self, g, T=None):
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(T or self.T, g)
            fig.canvas.draw()
        return fig, ax

    def test_gridlines(self):
        fig, ax = self.fig({"y": {"grid": True}, "gridWidth": 1.5, "gridColor": "#4060C0", "gridAlpha": 0.5})
        gl = ax.yaxis.get_gridlines()[0]
        self.assertEqual((gl.get_linewidth(), gl.get_alpha() if gl.get_alpha() is not None else gl.get_color()[3]), (1.5, 0.5))
        self.assertFalse(ax.xaxis.get_gridlines()[0].get_visible())  # only the axis that has them on
        fig, ax = self.fig({"y": {"grid": True}, "minorGridWidth": 0.3})
        mn = [t for t in ax.yaxis.get_minor_ticks() if t.gridline.get_visible()]
        self.assertTrue(mn and mn[0].gridline.get_linewidth() == 0.3)
        self.assertEqual(ax.yaxis.get_minor_ticks()[0].tick1line.get_markersize(), 0)  # minor ticks added for the grid, their marks hidden
        self.assertFalse(any(t.gridline.get_visible() for t in ax.xaxis.get_minor_ticks()))
        m = {"kind": "matrix", "rows": 3, "rowTitles": [], "excluded": [], "xTitle": "X", "yTitle": "Y", "sets": [{"title": str(v), "entry": "rep", "reps": 1} for v in (1, 2, 3)], "cols": [[0, 1, 2], [1, 2, 3], [2, 3, 4], [3, 4, 5]]}
        fig, ax = self.fig({"column": "surface", "gridWidth": 1.1, "gridColor": "#C04040", "minorGridWidth": 0.4}, m)
        self.assertEqual(ax.xaxis._axinfo["grid"]["linewidth"], 1.1)  # 3D axes too
        self.assertIsNot(type(ax.zaxis).draw_grid, ax.zaxis.draw_grid)  # with minor gridlines drawn by their own pass

    def test_frame_sides(self):
        fig, ax = self.fig({"style": "frame", "sides": {"right": {"line": "off", "ticks": "off"}, "top": {"ticks": "off"}}})
        self.assertFalse(ax.spines["right"].get_visible())
        self.assertTrue(ax.spines["top"].get_visible())
        self.assertFalse(ax.xaxis._major_tick_kw.get("tick2On") or ax.yaxis._major_tick_kw.get("tick2On"))
        fig, ax = self.fig({"sides": {"top": {"line": "on"}, "bottom": {"dir": "inout"}}})  # an open style: a top line on request
        self.assertTrue(ax.spines["top"].get_visible())
        self.assertEqual(ax.xaxis._major_tick_kw.get("tickdir"), "inout")
        fig, ax = self.fig({"style": "frame", "tickLength": 8, "sides": {"top": {"dir": "out"}}})  # frame ticks point in; the top ones out
        sec, = ax.child_axes
        self.assertEqual((sec.xaxis._major_tick_kw.get("tickdir"), ax.xaxis._major_tick_kw.get("tickdir", "in"), ax.xaxis._major_tick_kw.get("tick2On")), ("out", "in", False))  # the bottom keeps the style's
        self.assertGreater(fig.bbox.y1 - ax.get_window_extent().y1, 8)  # room for them above the frame
        # a broken axis: the sides inside the gap stay hidden whatever is asked
        fig, ax = self.fig({"style": "frame", "y": {"breakFrom": 3.5, "breakTo": 4.5}, "sides": {"top": {"line": "on"}, "bottom": {"line": "on"}}})
        top, low = sorted(graph.plot_axes(fig), key=lambda a: -a.get_position().y0)
        self.assertFalse(top.spines["bottom"].get_visible() or low.spines["top"].get_visible())
        self.assertTrue(top.spines["top"].get_visible() and low.spines["bottom"].get_visible())


    def test_right_y_axis_follows_the_frame(self):
        # 0.4.80 (#98): the right Y axis showed all four sides, whatever Frame sides said
        T = {**self.T, "sets": [{"title": "A", "entry": "rep", "reps": 1}, {"title": "B", "entry": "rep", "reps": 1}], "cols": self.T["cols"] + [[10, 30, 20, 50, 40, 60]]}
        g = {"sets": [{}, {"right": True}], "sides": {"left": {"line": "off"}, "bottom": {"line": "off"}, "right": {"dir": "in"}}}
        fig, ax = self.fig(g, T)
        ax2 = ax._datum_twin
        self.assertEqual([k for k, sp in ax2.spines.items() if sp.get_visible()], ["right"])
        self.assertFalse(ax.spines["left"].get_visible() or ax.spines["bottom"].get_visible() or ax.spines["right"].get_visible())
        self.assertEqual(ax2.yaxis._major_tick_kw.get("tickdir"), "in")
        self.assertFalse(ax.yaxis._major_tick_kw.get("tick2On", False))  # one set of right ticks: the right axis'
        fig, ax = self.fig({"sets": [{}, {"right": True}], "sides": {"right": {"line": "off", "ticks": "off"}}}, T)
        self.assertFalse(ax._datum_twin.spines["right"].get_visible() or ax._datum_twin.yaxis._major_tick_kw.get("tick2On", True))

class Colours(unittest.TestCase):
    """0.3.21 (#38): bars and symbols take their colours separately; a symbol border; a fill strength."""
    T = LegendAndBreak.T

    def test_symbol_colour_leaves_the_bars_alone(self):
        st = graph.style_of({"sets": [{"color": "#ff0000"}]}, 0)
        self.assertEqual((st["color"], st["fill"], st["edge"]), ("#ff0000", graph.OKABE_ITO[0], graph.OKABE_ITO[0]))
        svg = graph.render(self.T, {"column": "bars", "points": "each", "sets": [{"color": "#ff0000", "markerEdge": "#00ff00", "alpha": 0.8}]})["svg"].lower()
        for c in ("#ff0000", "#00ff00"):
            self.assertIn(c, svg)
        self.assertIn("opacity: 0.8", svg, "the fill strength")


class Symbols(unittest.TestCase):
    """0.4.2: the symbols' own fill switch (#42), their border following the scheme, strengths and the error bars'
    colour (#43), the legend's border (#40) and its place on a graph with an axis break (#41)."""
    T = LegendAndBreak.T

    def fig(self, g):
        with matplotlib.rc_context(graph.rc_for(g)):
            return graph.figure(self.T, g)

    def dots(self, ax):
        return [l for l in ax.get_lines() if l.get_marker() not in ("None", None, "") and len(l.get_xdata()) == 3]

    def test_unfilled_bars_keep_filled_symbols(self):
        fig, ax, *_ = self.fig({"column": "bars", "points": "each", "sets": [{"filled": False}, {"filled": False, "markerFilled": False}]})
        a, b = self.dots(ax)
        self.assertNotEqual(matplotlib.colors.to_hex(a.get_markerfacecolor()), "#ffffff", "#42: the bars' switch leaves the symbols")
        self.assertEqual(matplotlib.colors.to_rgba(b.get_markerfacecolor())[3], 0.0)  # 0.5.19 (#108): unfilled = see-through (was white)

    def test_symbol_border_follows_the_scheme_and_strengths(self):
        fig, ax, *_ = self.fig({"column": "bars", "points": "each", "sets": [{"color": "#ff0000", "markerAlpha": 0.5, "markerEdgeAlpha": 0.25, "edgeAlpha": 0.6}]})
        d = self.dots(ax)[0]
        self.assertEqual(matplotlib.colors.to_hex(d.get_markeredgecolor()), graph.OKABE_ITO[0].lower(), "#43: a new fill leaves the automatic border")
        self.assertAlmostEqual(matplotlib.colors.to_rgba(d.get_markerfacecolor())[3], 0.5)
        self.assertAlmostEqual(matplotlib.colors.to_rgba(d.get_markeredgecolor())[3], 0.25)
        self.assertTrue(any(abs(p.get_edgecolor()[3] - 0.6) < 1e-9 for p in ax.patches), "the bars' border strength")

    def test_error_bar_colour(self):
        svg = graph.render(self.T, {"column": "bars", "error": "sd", "sets": [{"errColor": "#123456"}]})["svg"].lower()
        self.assertIn("#123456", svg)
        svg = graph.render(Graphs.T, {"sets": [{"errColor": "#654321"}]})["svg"].lower()
        self.assertIn("#654321", svg, "XY graphs too")

    def test_automatic_error_bars_follow_the_scheme(self):
        # 0.4.3 (#43): a new symbol fill leaves automatic error bars alone on bar graphs.
        fig, ax, *_ = self.fig({"column": "bars", "error": "sd", "points": "each", "sets": [{"color": "#ff0000"}]})
        from matplotlib.collections import LineCollection
        cols = {matplotlib.colors.to_hex(c) for lc in ax.collections if isinstance(lc, LineCollection) for c in lc.get_colors()}
        self.assertIn(graph.OKABE_ITO[0].lower(), cols)
        self.assertNotIn("#ff0000", cols)

    def test_a_styles_look_for_every_data_set(self):
        # 0.4.9 (#46): black error bars and 35 % symbol fills for every data set, unless one sets its own
        look = {"errColor": "#000000", "markerAlpha": 0.35, "markerFilled": True}
        st = graph.style_of({"setLook": look, "sets": [{}, {"errColor": "#ff0000", "markerAlpha": None}]}, 1)
        self.assertEqual((st["err"], st["malpha"]), ("#ff0000", 0.35))
        st = graph.style_of({"setLook": look}, 4)
        self.assertEqual((st["err"], st["malpha"], st["mfilled"]), ("#000000", 0.35, True), "a data set added later too")
        self.assertIsNone(graph.style_of({}, 0)["err"])

    def test_legend_border_at_full_strength(self):
        fig, ax, leg, _ = self.fig({"column": "bars", "legend": {"show": True, "groups": True}})
        h = leg.legend_handles[0]
        self.assertAlmostEqual(h.get_facecolor()[3], 0.35)
        self.assertAlmostEqual(h.get_edgecolor()[3], 1.0, msg="#40")

    def test_legend_with_a_break_uses_the_whole_graph(self):
        g = {"column": "bars", "legend": {"show": True, "groups": True, "loc": "upper left"}, "y": {"breakFrom": 5, "breakTo": 15}}
        fig, ax, leg, _ = self.fig(g)
        fig.canvas.draw()
        top = max(fig.axes, key=lambda a: a.get_position().y0)
        r, box = fig.canvas.get_renderer(), top.get_window_extent()
        self.assertGreater(leg.get_window_extent(r).y1, box.y0, "#41: at the top of the graph, not of the lower panel")


class Brackets(unittest.TestCase):
    """0.4.6 (#52): many groups and brackets: labels never overlap one another, and the axis stays sensible."""

    def fig(self, k, height=60):
        rng = np.random.default_rng(1)
        means = [2, 2.2, 3, 3.1, 5, 2.1, 4, 6][:k]
        T = {"name": "T", "kind": "column", "rows": 5, "sets": [{"title": f"G{i + 1}", "entry": "rep", "reps": 1} for i in range(k)],
             "cols": [[None] * 5] + [list(m + rng.normal(0, 0.4, 5)) for m in means], "excluded": [], "xTitle": "", "yTitle": "Y"}
        g = {"column": "bars", "points": "each", "width": 80, "height": height}
        ov = [{"kind": "anova", "sets": [], "options": {"posthoc": "tukey", "brackets": "all"}}]
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, *_ = graph.figure(T, g, ov)
        fig.canvas.draw()
        return fig, ax

    def test_labels_do_not_overlap(self):
        for k, h in ((4, 60), (6, 60), (8, 130)):
            fig, ax = self.fig(k, h)
            r = fig.canvas.get_renderer()
            boxes = [t.get_window_extent(r) for t in ax.texts if t.get_text() in ("ns", "*", "**", "***", "****")]
            self.assertEqual(len(boxes), k * (k - 1) // 2)
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    self.assertFalse(a.overlaps(b), f"{k} groups: two labels overlap")
            # no label crosses another bracket's line (its own line lies just below it)
            lines = [ax.transData.transform([(l.get_xdata()[1], l.get_ydata()[1]), (l.get_xdata()[2], l.get_ydata()[2])])
                     for l in ax.get_lines() if len(l.get_xdata()) == 4]
            for t in boxes:  # every line above a label, over the same columns, leaves a clear gap (old: touching)
                for (x1, y), (x2, _) in lines:
                    if y > t.y0 + 1 and min(x1, x2) < t.x1 and t.x0 < max(x1, x2):
                        self.assertGreaterEqual(y - t.y1, 1.5, f"{k} groups: a label touches another bracket's line")

    def test_a_graph_chooses_its_own_brackets(self):
        # 0.4.7 (#51): the analysis says "significant pairs, stars"; this graph says "all pairs, P values"
        rng = np.random.default_rng(2)
        T = {"name": "T", "kind": "column", "rows": 6, "sets": [{"title": f"G{i}", "entry": "rep", "reps": 1} for i in range(4)],
             "cols": [[None] * 6] + [list(m + rng.normal(0, 0.3, 6)) for m in (1, 1.1, 3, 5)], "excluded": [], "xTitle": "", "yTitle": "Y"}
        ov = [{"id": 7, "kind": "anova", "sets": [], "options": {"posthoc": "tukey", "brackets": "sig", "ptext": "stars"}}]
        labels = lambda g: [t.get_text() for t in graph.figure(T, g, ov)[1].texts if t.get_text() == "ns" or t.get_text().startswith(("*", "P"))]
        own = labels({"column": "bars"})
        self.assertTrue(own and all(x.startswith("*") for x in own) and len(own) < 6, own)
        mine = labels({"column": "bars", "bracketOpts": {"7": {"brackets": "all", "ptext": "p"}}})
        self.assertEqual(len(mine), 6)
        self.assertTrue(all(x.startswith("P") for x in mine), mine)
        self.assertFalse(labels({"column": "bars", "bracketOpts": {"7": {"brackets": "none"}}}))
        self.assertEqual(labels({"column": "bars", "bracketOpts": {"8": {"brackets": "none"}}}), own, "another analysis's choice changes nothing")

    def test_the_axis_stays_sensible(self):
        fig, ax = self.fig(8)  # 28 brackets on a 60 mm graph: smaller labels, not a runaway axis
        self.assertLess(ax.get_ylim()[1], 40)


class LabelsAndSizes(unittest.TestCase):
    """0.4.13 (#55): the X labels' angle (automatic only when names would overlap, or as chosen) and text sizes."""

    def fig(self, names, g):
        T = {"name": "T", "kind": "column", "rows": 3, "sets": [{"title": n, "entry": "rep", "reps": 1} for n in names],
             "cols": [[None] * 3] + [[1, 2, 3]] * len(names), "excluded": [], "xTitle": "", "yTitle": "Response (units)"}
        g = {"column": "bars", "title": "Title", "legend": {"show": True, "groups": True}, **g}
        with matplotlib.rc_context(graph.rc_for(g)):
            return graph.figure(T, g)

    def angles(self, ax):
        return {t.get_rotation() for t in ax.get_xticklabels() if t.get_text()}

    def test_automatic_tilts_only_when_names_overlap(self):
        long = ["Untreated control", "Low dose treatment", "High dose treatment", "Vehicle only control", "Positive control"]
        self.assertEqual(self.angles(self.fig(long, {"width": 60})[1]), {30.0})
        self.assertEqual(self.angles(self.fig(["A", "B", "C"], {"width": 80})[1]), {0.0})

    def test_a_chosen_angle_always_applies(self):
        for a in ("0", "45", "90"):
            self.assertEqual(self.angles(self.fig(["A", "B", "C"], {"xAngle": a})[1]), {float(a)})

    def test_text_sizes(self):
        fig, ax, leg, _ = self.fig(["A", "B"], {"fontSize": 10, "titleSize": 14, "axisTitleSize": 12, "tickSize": 7, "legendSize": 6})
        self.assertEqual((ax.title.get_fontsize(), ax.yaxis.label.get_fontsize()), (14, 12))
        self.assertEqual(ax.get_xticklabels()[0].get_fontsize(), 7)
        self.assertEqual(leg.get_texts()[0].get_fontsize(), 6)
        plain = self.fig(["A", "B"], {"fontSize": 10})
        self.assertEqual(plain[1].yaxis.label.get_fontsize(), 10, "unchanged when not set")


class Titles(unittest.TestCase):
    """0.4.14 (#56): a subtitle, and long titles wrapped so they stay inside the graph."""
    T = {"name": "T", "kind": "column", "rows": 3, "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Control", "Drug X", "Drug Y")],
         "cols": [[None] * 3, [1, 1.2, 0.9], [1.6, 1.8, 1.7], [2.6, 2.4, 2.9]], "excluded": [], "xTitle": "", "yTitle": "Relative expression of the target gene (fold change)"}

    def fig(self, g):
        g = {"column": "bars", "width": 70, "height": 65, **g}
        with matplotlib.rc_context(graph.rc_for(g)):  # drawn inside the graph's settings, as the app does
            fig, ax, *_ = graph.figure(self.T, g)
            fig.canvas.draw()
        return fig, ax

    def test_long_titles_wrap_inside_the_graph(self):
        fig, ax = self.fig({"title": "Effect of drug X and drug Y on gene expression after 24 hours", "subtitle": "HeLa cells, n = 3 per group"})
        r, fb = fig.canvas.get_renderer(), fig.bbox
        self.assertIn("\n", ax.get_title())
        self.assertIn("\n", ax.yaxis.label.get_text(), "the long axis title too")
        subs = [t for t in ax.texts if t.get_text() == "HeLa cells, n = 3 per group"]
        self.assertEqual(len(subs), 1)
        for t in (ax.title, subs[0]):
            b = t.get_window_extent(r)
            self.assertTrue(fb.x0 - 1 <= b.x0 and b.x1 <= fb.x1 + 1, "inside the graph")
        self.assertLess(subs[0].get_window_extent(r).y1, ax.title.get_window_extent(r).y0 + 1, "the subtitle sits under the title")

    def test_short_titles_and_hidden_titles_stay(self):
        fig, ax = self.fig({"title": "Short", "subtitle": "Sub"})
        self.assertEqual(ax.get_title(), "Short")
        fig, ax = self.fig({"title": "Short", "subtitle": "Sub", "showTitle": False})
        self.assertEqual(ax.get_title(), "")
        self.assertFalse([t for t in ax.texts if t.get_text() == "Sub"], "no subtitle when the title is hidden")


class GroupedShapes(unittest.TestCase):
    """0.4.16 (#60): grouped tables as box plots or violins, and the rows' own order and hidden rows."""
    T = {"name": "T", "kind": "grouped", "rows": 3, "rowTitles": ["Tissue 1", "Tissue 2", "Tissue 3"],
         "sets": [{"title": "Low", "entry": "rep", "reps": 3}, {"title": "High", "entry": "rep", "reps": 3}],
         "cols": [[None] * 3, [1, 2, 3], [1.5, 2.5, 3.5], [1.2, 2.2, 3.2], [4, 5, 6], [4.4, 5.4, 6.4], [4.2, 5.2, 6.2]], "excluded": [], "xTitle": "", "yTitle": "Y"}

    def fig(self, g):
        with matplotlib.rc_context(graph.rc_for(g)):
            return graph.figure(self.T, g)

    def test_box_and_violin(self):
        fig, ax, leg, pts = self.fig({"column": "box", "points": "each"})
        self.assertEqual(len(pts), 6, "one box per data set in each row")
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Low", "High"])
        self.assertTrue(any(p.__class__.__name__ == "PathPatch" for p in ax.patches), "boxes drawn")
        fig, ax, leg, pts = self.fig({"column": "violin"})
        self.assertEqual(len(pts), 6)
        self.assertTrue(ax.collections, "violins drawn")

    def test_rows_in_their_own_order_and_hidden(self):
        fig, ax, *_ = self.fig({"column": "bars", "rowOrder": [2, 0, 1], "rowHide": [1]})
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], ["Tissue 3", "Tissue 1"])


class Patterns(unittest.TestCase):
    """0.4.17 (#59): fill patterns on bars, boxes and violins, in the legend too; their colour."""

    def test_patterns_everywhere(self):
        T = GroupedShapes.T
        sets = [{"pattern": "diag", "patternColor": "#ff0000"}, {"pattern": "dots"}]
        for kind in ("bars", "box", "violin"):
            g = {"column": kind, "sets": sets}
            with matplotlib.rc_context(graph.rc_for(g)):
                fig, ax, leg, _ = graph.figure(T, g)
            arts = list(ax.patches) + list(ax.collections)
            hatches = {a.get_hatch() for a in arts if a.get_hatch()}
            self.assertEqual(hatches, {"///", "..."}, kind)
            self.assertEqual({h.get_hatch() for h in leg.legend_handles}, {"///", "..."}, f"{kind}: in the legend")
        red = [a for a in arts if a.get_hatch() == "///"]
        self.assertEqual(matplotlib.colors.to_hex(red[0].get_hatchcolor()), "#ff0000")
        # 0.4.18 (#63): a pattern's strength and thickness
        g = {"column": "bars", "sets": [{"pattern": "diag", "patternColor": "#ff0000", "patternAlpha": 0.5, "patternWidth": 2.0}]}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, leg, _ = graph.figure(T, g)
        bar = [a for a in ax.patches if a.get_hatch() == "///"][0]
        self.assertAlmostEqual(bar.get_hatchcolor()[3], 0.5)
        self.assertAlmostEqual(bar.get_hatch_linewidth(), 2.0)
        st = graph.style_of({"sets": [{"pattern": "nope"}]}, 0)
        self.assertIsNone(st["hatch"], "unknown patterns draw nothing")


class Dots(unittest.TestCase):
    """0.4.19 (#65): every value drawn as its own point is reported with where it was drawn and its cell in the table."""

    def test_grouped_column_and_xy(self):
        T = GroupedShapes.T
        for kind in ("box", "violin", "bars", "scatter"):
            r = graph.render(T, {"column": kind, "points": "each"})
            d = r["dots"]
            self.assertEqual(len(d), 18, kind)
            # the value in Tissue 2, data set High, replicate 3 is 5.2, drawn in that group
            hit = [x for x in d if x[0] == 1 and x[3] == 1 and x[4] == 6]
            self.assertEqual(len(hit), 1, kind)
            self.assertAlmostEqual(hit[0][2], 5.2)
            self.assertTrue(0.5 < hit[0][1] < 1.5, f"{kind}: in the second row's group")
        self.assertEqual(graph.render(T, {"column": "bars", "points": "mean"})["dots"], [], "no single values drawn, none reported")
        C = {"name": "C", "kind": "column", "rows": 3, "sets": [{"title": "A", "entry": "rep", "reps": 1}, {"title": "B", "entry": "rep", "reps": 1}],
             "cols": [[None] * 3, [1, 2, None], [7, 8, 9]], "excluded": [[1, 2]], "xTitle": "", "yTitle": "Y"}
        d = graph.render(C, {"column": "scatter"})["dots"]
        self.assertEqual(sorted((x[0], x[2], x[3], x[4]) for x in d), [(0, 1, 0, 1), (0, 2, 1, 1), (1, 7, 0, 2), (1, 9, 2, 2)], "excluded and empty cells are not reported")
        X = {"name": "X", "kind": "xy", "rows": 2, "sets": [{"title": "S", "entry": "rep", "reps": 2}], "cols": [[0, 1], [1, 2], [3, 4]], "excluded": [], "xTitle": "", "yTitle": ""}
        d = graph.render(X, {"points": "each"})["dots"]
        self.assertEqual(sorted((x[1], x[2], x[3]) for x in d), [(0, 1, 0), (0, 3, 0), (1, 2, 1), (1, 4, 1)])


class Whiskers(unittest.TestCase):
    """0.4.24 (#66): box plots' whiskers end at the minimum and maximum by default; Tukey (1.5 × IQR) and percentiles on
    request, with values beyond drawn as points. Made-up values with one far value (30)."""
    C = {"name": "C", "kind": "column", "rows": 8, "sets": [{"title": "A", "entry": "rep", "reps": 1}],
         "cols": [[None] * 8, [10, 11, 12, 12, 13, 14, 15, 30]], "excluded": [], "xTitle": "", "yTitle": "Y"}

    def ends(self, g, kind="box"):
        g = {"column": kind, "points": "mean", **g}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, _, _ = graph.figure(self.C, g)
        ys = sorted({round(float(y), 6) for ln in ax.lines for y in ln.get_ydata()})
        fl = [ln for ln in ax.lines if ln.get_marker() not in ("None", None, "") and len(ln.get_ydata())]
        return ys, sum(len(ln.get_ydata()) for ln in fl)

    def test_choices(self):
        ys, out = self.ends({})
        self.assertEqual((ys[0], ys[-1], out), (10, 30, 0), "min to max by default: no points beyond")
        ys, out = self.ends({"whiskers": "tukey"})
        self.assertLess(max(y for y in ys if y < 30), 30)
        self.assertEqual(out, 1, "Tukey: the far value is a point")
        _, out = self.ends({"whiskers": "p10"})
        self.assertGreaterEqual(out, 1)
        self.assertEqual(graph.whis({"whiskers": "nope"}), (0, 100))

    def test_percentile_whiskers_show_with_few_values(self):
        """0.4.25 (#66): with 5 values per box the percentile whiskers used to vanish into the box; they end at the
        percentile itself now (numpy's, linear), with the values beyond as points."""
        C = {"name": "C", "kind": "column", "rows": 5, "sets": [{"title": "A", "entry": "rep", "reps": 1}],
             "cols": [[None] * 5, [1.0, 2.0, 3.0, 4.0, 5.0]], "excluded": [], "xTitle": "", "yTitle": "Y"}
        for w, (lo, hi) in graph.PERCENTILES.items():
            g = {"column": "box", "points": "mean", "whiskers": w}
            with matplotlib.rc_context(graph.rc_for(g)):
                fig, ax, _, _ = graph.figure(C, g)
            seg = [ln.get_ydata() for ln in ax.lines if len(ln.get_ydata()) == 2 and ln.get_xdata()[0] == ln.get_xdata()[1] and ln.get_linestyle() not in ("None", "")]
            ends = sorted(round(float(y), 6) for s_ in seg for y in s_)
            self.assertAlmostEqual(ends[0], float(np.percentile([1, 2, 3, 4, 5], lo)), places=6, msg=w)
            self.assertAlmostEqual(ends[-1], float(np.percentile([1, 2, 3, 4, 5], hi)), places=6, msg=w)
            self.assertTrue(all(np.ptp(s_) > 0 for s_ in seg), f"{w}: both whiskers have a length")


class Worker(unittest.TestCase):
    def test_protocol(self):
        p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(HERE), "worker.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.assertTrue(json.loads(p.stdout.readline())["ready"])
        for q in ({"cmd": "ping"}, {"cmd": "nope"}, {"cmd": "render", "table": Graphs.T, "graph": {}}):
            p.stdin.write(json.dumps(q) + "\n")
            p.stdin.flush()
        a, b, c = (json.loads(p.stdout.readline()) for _ in range(3))
        p.stdin.close()
        p.wait(10)
        self.assertTrue(a["ok"] and "matplotlib" in a)
        self.assertFalse(b["ok"])
        self.assertIn("Unknown request", b["error"])
        self.assertTrue(c["ok"] and "<svg" in c["svg"])


if __name__ == "__main__":
    unittest.main()


class Import(unittest.TestCase):
    def test_csv_and_semicolon_decimal_comma(self):
        from datum import io as dio
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.csv")
            open(p, "w", encoding="utf-8").write("Strain,Sample 1,Sample 2\n0,0,0\n0.01,70.5,68\n\n")
            s = dio.read_file(p)["sheets"][0]
            self.assertEqual(s["rows"], [["Strain", "Sample 1", "Sample 2"], ["0", "0", "0"], ["0.01", "70.5", "68"]])
            p = os.path.join(d, "b.txt")
            open(p, "w", encoding="cp1252").write("Temp;Résistance\n20;1,5\n30;2,25\n")
            s = dio.read_file(p)["sheets"][0]
            self.assertEqual(s["rows"][0][1], "Résistance")
            self.assertEqual(s["rows"][2], ["30", "2.25"])

    def test_excel_every_sheet(self):
        from openpyxl import Workbook
        from datum import io as dio
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.xlsx")
            wb = Workbook()
            wb.active.title = "Run 1"
            for r in (["T", "R"], [1, 2.5], [2.0, None]):
                wb.active.append(r)
            wb.create_sheet("Empty")
            wb.save(p)
            s = dio.read_file(p)["sheets"]
            self.assertEqual([x["name"] for x in s], ["Run 1", "Empty"])
            self.assertEqual(s[0]["rows"], [["T", "R"], ["1", "2.5"], ["2", ""]])
            self.assertEqual(s[1]["rows"], [])
        with self.assertRaises(ValueError):
            dio.read_file("x.ods")


class LegendManager(unittest.TestCase):
    """0.4.81 (#96): the legend's entries (order, hidden, own text), title, columns, frame and Custom place."""
    T = {"name": "T", "kind": "xy", "rows": 4, "xTitle": "X", "yTitle": "Y", "excluded": [], "rowTitles": [],
         "sets": [{"title": n, "entry": "rep", "reps": 1} for n in ("Alpha", "Beta", "Gamma")], "cols": [[0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]]}

    def leg(self, lg, T=None):
        g = {"legend": {"show": True, "loc": "best", **lg}}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, leg, _ = graph.figure(T or self.T, g)
            fig.canvas.draw()
        return fig, ax, leg

    def test_untouched_without_settings(self):
        fig, ax, leg = self.leg({})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Alpha", "Beta", "Gamma"])
        self.assertFalse(leg.get_frame_on())
        self.assertEqual(graph.render(self.T, {})["entries"], ["Alpha", "Beta", "Gamma"])

    def test_entries_order_hidden_and_own_text(self):
        es = [{"key": "Gamma", "text": "Third run", "show": True}, {"key": "Alpha", "text": "", "show": False}]
        fig, ax, leg = self.leg({"entries": es})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Third run", "Beta"])  # yours first, new ones after
        self.assertEqual(graph.render(self.T, {"legend": {"show": True, "loc": "best", "entries": es}})["entries"], ["Alpha", "Beta", "Gamma"])  # the list stays whole
        fig, ax, leg = self.leg({"entries": [{"key": k, "text": "", "show": False} for k in ("Alpha", "Beta", "Gamma")]})
        self.assertIsNone(leg)
        self.assertIsNone(ax.get_legend())

    def test_title_columns_frame_and_custom_place(self):
        fig, ax, leg = self.leg({"title": "Runs", "cols": 3, "frame": True, "frameWidth": 1.5, "frameColor": "#AA0000", "round": True, "fill": "#EEEEFF", "fillAlpha": 0.5, "loc": "custom", "x": 50, "y": 10})
        f = leg.get_frame()
        self.assertEqual((leg.get_title().get_text(), leg._ncols, f.get_linewidth(), leg.get_frame_on()), ("Runs", 3, 1.5, True))
        self.assertEqual(matplotlib.colors.to_hex(f.get_edgecolor()), "#aa0000")
        self.assertAlmostEqual(f.get_facecolor()[3], 0.5)
        r, b = fig.canvas.get_renderer(), ax.get_window_extent()
        e = leg.get_window_extent(r)
        self.assertAlmostEqual(e.x0, b.x0 + 0.5 * b.width, delta=2)  # its top-left corner at (50 %, 10 %) of the plot
        self.assertAlmostEqual(e.y1, b.y1 - 0.1 * b.height, delta=2)

    def test_your_own_entries(self):
        # 0.4.82 (#96): built entries: a heading, a line, a box, a line with a symbol; placed by the order list
        own = [{"id": "h", "kind": "text", "text": "Measured"}, {"id": "a", "kind": "line", "text": "Model", "color": "#C0392B", "line": "dashed", "width": 2},
               {"id": "b", "kind": "box", "text": "Range", "color": "#AED6F1", "pattern": "diag"}, {"id": "c", "kind": "linesymbol", "text": "Ref", "symbol": "diamond", "filled": False}]
        fig, ax, leg = self.leg({"custom": own, "entries": [{"key": "custom:h", "text": "", "show": True}, {"key": "custom:b", "text": "", "show": False}]})
        texts = [t.get_text() for t in leg.get_texts()]
        self.assertEqual(texts, ["Measured", "Alpha", "Beta", "Gamma", "Model", "Ref"])  # the heading first; the box hidden; the rest after
        self.assertEqual(leg.get_texts()[0].get_fontweight(), "bold")
        h = dict(zip(texts, leg.legend_handles))
        self.assertEqual((h["Model"].get_linestyle(), h["Model"].get_linewidth(), h["Ref"].get_marker(), h["Ref"].get_markerfacecolor()), ("--", 2.0, "D", "none"))
        box = graph.custom_handle(own[2])
        self.assertEqual((box.get_hatch(), matplotlib.colors.to_hex(box.get_facecolor())), ("///", "#aed6f1"))
        self.assertEqual(graph.render(self.T, {"legend": {"show": True, "loc": "best", "custom": own}})["entries"], ["Alpha", "Beta", "Gamma"])  # the window lists yours itself

    def test_several_legends_and_their_boxes(self):
        # 0.4.83 (#96): entries go to other legends, each placed, titled and framed; the window gets every box
        lg = {"loc": "upper left", "title": "Data", "more": [{"title": "Fits", "loc": "custom", "x": 60, "y": 55, "frame": True}],
              "custom": [{"id": "c1", "kind": "line", "text": "Model"}], "entries": [{"key": "Gamma", "group": 1, "show": True, "text": ""}, {"key": "custom:c1", "group": 1, "show": True, "text": ""}]}
        fig, ax, leg = self.leg(lg)
        legs = [x for x in ax.get_children() if isinstance(x, matplotlib.legend.Legend)]
        self.assertEqual(len(legs), 2)
        other = next(x for x in legs if x is not leg)
        self.assertEqual(([t.get_text() for t in leg.get_texts()], leg.get_title().get_text()), (["Alpha", "Beta"], "Data"))
        self.assertEqual(([t.get_text() for t in other.get_texts()], other.get_title().get_text(), other.get_frame_on()), (["Gamma", "Model"], "Fits", True))
        r, b, e = fig.canvas.get_renderer(), ax.get_window_extent(), other.get_window_extent()
        self.assertAlmostEqual(e.x0, b.x0 + 0.6 * b.width, delta=2)
        self.assertAlmostEqual(e.y1, b.y1 - 0.55 * b.height, delta=2)
        o = graph.render(self.T, {"legend": {"show": True, **lg}})
        self.assertEqual(sorted(x["group"] for x in o["legends"]), [0, 1])
        x = next(x for x in o["legends"] if x["group"] == 1)  # the box from the top-left, in points; dropping it there keeps it there
        self.assertAlmostEqual((x["box"][0] - x["ref"][0]) / (x["ref"][2] - x["ref"][0]), 0.6, delta=0.01)
        self.assertAlmostEqual((x["box"][1] - x["ref"][1]) / (x["ref"][3] - x["ref"][1]), 0.55, delta=0.01)
        self.assertEqual([x["group"] for x in graph.render(self.T, {})["legends"]], [0])  # an untouched legend can be dragged too

    def test_settings_follow_the_data_set(self):
        # 0.5.1 (D68, the review): settings were known by the entry's text, so renaming Beta lost them
        T = {**self.T, "sets": [{"title": n, "entry": "rep", "reps": 1, "uid": u} for n, u in (("Alpha", 1), ("Beta", 2), ("Gamma", 3))]}
        lg = {"entries": [{"key": "set:2", "text": "Treated", "show": True}, {"key": "set:3", "text": "", "show": False}]}
        texts = lambda T_: [t.get_text() for t in self.leg(lg, T_)[2].get_texts()]
        self.assertEqual(texts(T), ["Treated", "Alpha"])
        renamed = {**T, "sets": [dict(T["sets"][0]), {**T["sets"][1], "title": "Beta updated"}, dict(T["sets"][2])]}
        self.assertEqual(texts(renamed), ["Treated", "Alpha"])  # renamed: still its own text, and Gamma still hidden
        moved = {**T, "sets": [T["sets"][2], T["sets"][0], T["sets"][1]], "cols": [T["cols"][0], T["cols"][3], T["cols"][1], T["cols"][2]]}
        self.assertEqual(texts(moved), ["Treated", "Alpha"])  # moved: the same
        o = graph.render(T, {"legend": {"show": True, "loc": "best", **lg}})
        self.assertEqual((o["entries"], o["entryLabels"]), (["set:1", "set:2", "set:3"], ["Alpha", "Beta", "Gamma"]))
        twins = {**T, "sets": [{**T["sets"][0], "title": "Run"}, {**T["sets"][1], "title": "Run"}, T["sets"][2]]}
        self.assertEqual(graph.render(twins, {})["entries"], ["set:1", "set:2", "set:3"])  # the same name twice: each its own
        old = {"entries": [{"key": "Beta", "text": "Old text", "show": True}]}  # a 0.4.81–0.4.84 file: by text, still works
        self.assertEqual([t.get_text() for t in self.leg(old, T)[2].get_texts()], ["Old text", "Alpha", "Gamma"])

    def test_other_graph_types_keep_their_legends(self):
        G = {"name": "G", "kind": "grouped", "rows": 2, "rowTitles": ["r1", "r2"], "excluded": [], "xTitle": "", "yTitle": "",
             "sets": [{"title": "A", "entry": "rep", "reps": 2}, {"title": "B", "entry": "rep", "reps": 2}], "cols": [[None, None], [1, 2], [2, 3], [3, 4], [4, 5]]}
        fig, ax, leg = self.leg({"title": "Groups", "entries": [{"key": "B", "text": "Second", "show": True}]}, G)
        self.assertEqual(([t.get_text() for t in leg.get_texts()], leg.get_title().get_text()), (["Second", "A"], "Groups"))
        T = {**self.T}
        g = {"legend": {"show": True, "loc": "upper left", "frame": True}, "y": {"breakFrom": 2.5, "breakTo": 3.5}}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, leg, _ = graph.figure(T, g)
        self.assertTrue(leg.get_frame_on())
        self.assertEqual(len([a for a in fig.axes if a.get_legend()]), 1)  # one legend for both parts


class TextStyling(unittest.TestCase):
    """0.4.84 (#96): **bold**, *italic*, ^superscript^ and ~subscript~ typed in any text."""

    def test_marks_become_math_text(self):
        f = graph.styled_text
        self.assertEqual(f("**Fast** and *E. coli*"), r"$\mathbf{Fast}$ and $\mathit{E.\ coli}$")
        self.assertEqual(f("m^2^ and H~2~O"), r"m$^{\mathrm{2}}$ and H$_{\mathrm{2}}$O")
        self.assertEqual(f(r"Energy $E_{kin}$ **fast**"), r"Energy $E_{kin}$ $\mathbf{fast}$")  # equations stay as typed
        self.assertEqual(f("100% *of* {set}_1"), r"100% $\mathit{of}$ {set}_1")
        self.assertEqual(f(r"*a{b}c*"), r"$\mathit{a\{b\}c}$")
        for plain in ("2 * 3 * 4", "p < 0.05 *", "file_name_v2", "~ 5 mm", "x ^ y", "plain", ""):
            self.assertIsNone(f(plain), plain)

    def test_every_text_of_a_graph(self):
        T = {"name": "T", "kind": "xy", "rows": 3, "xTitle": "Time (s^-1^)", "yTitle": "*c*", "excluded": [], "rowTitles": [],
             "sets": [{"title": "H~2~O", "entry": "rep", "reps": 1}, {"title": "CO~2~", "entry": "rep", "reps": 1}], "cols": [[0, 1, 2], [1, 2, 3], [2, 3, 4]]}
        g = {"title": "**Fast** uptake", "subtitle": "Rate 10^3^", "legend": {"show": True, "loc": "best", "title": "**Gas**"},
             "notes": [{"kind": "text", "x": 1, "y": 2, "text": "*p* < 0.05", "color": "", "size": 0, "bold": False}]}
        with matplotlib.rc_context(graph.rc_for(g)):
            fig, ax, leg, _ = graph.figure(T, g)
            fig.canvas.draw()
        texts = {t.get_text(): t for t in fig.findobj(matplotlib.text.Text) if t.get_text()}
        for s in (r"$\mathbf{Fast}$ uptake", r"Rate 10$^{\mathrm{3}}$", r"Time (s$^{\mathrm{-1}}$)", r"$\mathit{c}$", r"H$_{\mathrm{2}}$O", r"$\mathbf{Gas}$", r"$\mathit{p}$ < 0.05"):
            self.assertIn(s, texts)
            self.assertEqual(texts[s].get_fontproperties().get_math_fontfamily(), "custom")  # in the graph's own font
        self.assertEqual(graph.render(T, g)["entries"], ["H~2~O", "CO~2~"])  # the Legend page keeps the names as typed
        # 0.6.6 (#118): the first serif font this computer has (Georgia on Windows), no longer the generic family
        self.assertEqual(graph.rc_for({"font": "Georgia"})["mathtext.it"], graph.installed_fonts(["Georgia", "Times New Roman", "DejaVu Serif"])[0] + ":italic")
