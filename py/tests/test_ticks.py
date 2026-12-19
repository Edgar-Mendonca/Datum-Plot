"""0.6.10 (#124): tick labels divided by a factor, in multiples of π, with engineering prefixes, and with fixed decimals."""
import math
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph, three  # noqa: E402

T = {"kind": "xy", "rows": 5, "excluded": [], "rowTitles": [], "xTitle": "Phase", "xUnits": "rad", "yTitle": "Force", "yUnits": "N",
     "sets": [{"title": "A", "entry": "rep", "reps": 1}], "cols": [list(np.linspace(0, 2 * math.pi, 5)), [0.0, 1000.0, 2000.0, 3000.0, 4000.0]]}


def labels(xa, ya):
    fig, ax, _, _ = graph.figure(T, {"x": xa, "y": ya})
    fig.canvas.draw()
    vis = lambda axis, lim: [t.get_text() for t, v in zip(axis.get_ticklabels(), axis.get_ticklocs()) if min(lim) - 1e-9 <= v <= max(lim) + 1e-9]
    return vis(ax.xaxis, ax.get_xlim()), ax.get_xlabel(), vis(ax.yaxis, ax.get_ylim()), ax.get_ylabel()


class TickLabels(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_multiples_of_pi(self):
        x, xt, _, _ = labels({"format": "pi"}, {})
        self.assertEqual([s for s in x if s in ("0", "π/2", "π", "3π/2", "2π")], ["0", "π/2", "π", "3π/2", "2π"])
        self.assertEqual(xt, "Phase (rad)")  # the labels say π themselves
        self.assertEqual([graph.pi_label(v * math.pi) for v in (-1, 0.25, 0.75, 4, -0.5)], ["−π", "π/4", "3π/4", "4π", "−π/2"])

    def test_divided_by_a_factor(self):
        x, xt, y, yt = labels({"factor": "pi"}, {"factor": "1000"})
        self.assertIn("1", x)
        self.assertIn("2", x)  # ticks on round numbers of X/π (π and 2π)
        self.assertEqual(xt, "Phase (rad) / π")
        self.assertTrue({"0", "1", "2", "3", "4"} <= set(y), y)  # 0, 1000 … shown as 0, 1 …
        self.assertEqual(yt, "Force (N) (×$10^{3}$)")
        _, _, _, yt = labels({}, {"factor": "1000", "factorInTitle": False})
        self.assertEqual(yt, "Force (N)")
        self.assertEqual(graph.with_factor("", {"factor": "2.5"}), "×2.5")
        self.assertEqual(graph.axis_factor({"factor": "nonsense"}), (1.0, ""))

    def test_engineering_and_decimals(self):
        _, _, y, _ = labels({}, {"format": "eng"})
        self.assertEqual(y[:5], ["0", "1k", "2k", "3k", "4k"])
        _, _, y, _ = labels({}, {"format": "eng", "factor": "1e6"})
        self.assertIn("1m", y)  # 1000 / 10⁶ = 1 milli
        x, _, y, _ = labels({"decimals": 2}, {"format": "thou", "decimals": 0})
        self.assertTrue(all(s.endswith(".00") for s in x) and "1,000" in y)
        _, _, y, _ = labels({}, {"format": "sci", "decimals": 1})
        self.assertIn("$\\mathregular{1.0\\times10^{3}}$", y)
        _, _, y, _ = labels({}, {"format": "pct", "decimals": 1})
        self.assertIn("1000.0%", y)

    def test_3d_axes_take_the_formats(self):
        M = {"kind": "matrix", "rows": 3, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("0", "1", "2")],
             "cols": [[0.0, 1.0, 2.0], [0.0, 1000.0, 2000.0], [1.0, 1000.0, 2000.0], [2.0, 1000.0, 3000.0]]}
        fig, ax, _, _ = graph.figure(M, {"column": "surface", "z": {"format": "eng"}})
        fig.canvas.draw()
        self.assertTrue(any(t.get_text().endswith("k") for t in ax.zaxis.get_ticklabels()))
        self.assertIs(three.z_axis({"z": {"format": "eng"}})["format"], "eng")


if __name__ == "__main__":
    unittest.main()
