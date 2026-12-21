"""0.6.22 (#135): the Plot page of the 2D density, clustered heat map, correlation plot, wind rose and Taylor diagram
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(5)
N = 40
a = RNG.normal(size=N)
M = {"kind": "multi", "rows": N, "excluded": [], "rowTitles": [f"r{i}" for i in range(N)],
     "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate("ABCD")],
     "cols": [[None] * N, list(RNG.random(N) * 360), list(RNG.random(N) * 10), list(a), list(a + RNG.normal(scale=0.1, size=N))]}


def fig(g):
    f, ax, leg, _ = graph.figure(M, dict(g, width=90, height=70))
    f.canvas.draw()
    return f, ax, leg


class Maps(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_density_lines_and_points(self):
        _, ax, _ = fig({"column": "density2d", "plot": {"contour": "lines", "points": "hide"}})
        self.assertFalse(ax.lines)  # no points
        self.assertFalse(any(type(c).__name__ == "PolyCollection" for c in ax.collections))  # nothing filled
        _, ax, _ = fig({"column": "density2d", "plot": {"color": "#FF0000", "size": 5}})
        self.assertEqual(ax.lines[0].get_color().lower(), "#ff0000")
        self.assertEqual(ax.lines[0].get_markersize(), 5)

    def test_colour_bar_numbers(self):
        f, _, _ = fig({"column": "density2d", "cbarFormat": "plain", "cbarDecimals": 1})
        cb = [a for a in f.axes if a.get_label() == "<colorbar>"][0]
        labels = [t.get_text() for t in cb.get_yticklabels() if t.get_text()]
        self.assertTrue(labels and all(len(t.split(".")[-1]) == 1 for t in labels), labels)

    def test_clustermap_options(self):
        f, ax, _ = fig({"column": "clustermap", "plot": {"cluster": "none", "scale": "none", "rowLabels": "hide"}})
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], list("ABCD"))  # table order
        self.assertFalse(ax.get_yticks().size)
        self.assertFalse(any(a.get_visible() and not a.images and a is not ax and a.get_label() != "<colorbar>" for a in f.axes))  # no dendrograms
        _, ax, _ = fig({"column": "clustermap", "plot": {"linkage": "average", "distance": "correlation", "values": True}})
        self.assertGreater(len(ax.texts), 100)
        self.assertEqual(ax.images[0].get_cmap().name, "RdBu_r")
        _, ax, _ = fig({"column": "clustermap", "palette": "coolwarm"})
        self.assertEqual(ax.images[0].get_cmap().name, "coolwarm")

    def test_corrplot_options(self):
        _, ax, _ = fig({"column": "corrplot", "plot": {"shape": "square", "upper": "number", "lower": "none", "decimals": 3, "method": "spearman", "signif": 0.05}})
        nums = [t.get_text() for t in ax.texts if t.get_text()[:1] in "0123456789−-"]
        self.assertEqual(len(nums), 6)  # the upper triangle of 4 variables
        self.assertTrue(all(len(t.split(".")[-1]) == 3 for t in nums))
        self.assertEqual(len(ax.patches), 4)  # the diagonal only
        self.assertTrue(any("p > 0.05" in t.get_text() for t in ax.texts))

    def test_windrose_options(self):
        _, ax, leg = fig({"column": "windrose", "plot": {"sectors": 8, "bins": "2, 5", "calm": 1, "radial": "count"}})
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["1–2", "2–5", "≥ 5"])
        self.assertEqual(len(ax.patches), 3 * 8)
        drawn = sum(p.get_height() for p in ax.patches)
        self.assertEqual(drawn, sum(1 for v in M["cols"][2] if v >= 1))  # counts, the calm left out
        self.assertTrue(any(t.get_text().startswith("Calm") for t in ax.texts))

    def test_taylor_normalised(self):
        T = {"kind": "column", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("Obs", "M1")],
             "cols": [[None] * N, list(a * 5), list(a * 6 + RNG.normal(size=N))]}
        _, ax, _, _ = graph.figure(T, {"column": "taylor", "plot": {"normalize": True, "arcs": "off"}})
        ref = [ln for ln in ax.lines if ln.get_linestyle() == "--"][0]
        self.assertAlmostEqual(float(ref.get_ydata()[0]), 1.0)
        self.assertFalse([ln for ln in ax.lines if ln.get_color() == "#5B9BD5"])
        self.assertIn("Normalised", ax.get_xlabel())


if __name__ == "__main__":
    unittest.main()
