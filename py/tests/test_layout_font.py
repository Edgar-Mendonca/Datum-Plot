"""0.6.37 (#150): a layout's font size is the least any 3D graph's text is on it (as it already was for flat graphs),
with fewer numbers on a raised 3D axis; a graph keeps a larger size of its own; insets keep their smaller text
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np
from matplotlib.text import Text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

X, Y = np.linspace(0, 4, 6), np.linspace(0, 3, 5)
M = {"kind": "matrix", "rows": 6, "excluded": [], "rowTitles": [], "sets": [{"title": f"{v:g}", "entry": "rep", "reps": 1} for v in Y],
     "cols": [list(X)] + [list(np.sin(X) * np.cos(b)) for b in Y]}
XY = {"kind": "xy", "rows": 6, "excluded": [], "rowTitles": [], "xTitle": "Time", "yTitle": "Signal", "sets": [{"title": "A", "entry": "rep", "reps": 1}],
      "cols": [list(X), list(X ** 2)]}


def drawn(fs, own=10, inset=False, one=False):
    """The smallest text size of each panel of a page (the flat graph, then the 3D surface)."""
    seen, real = [], graph.figure

    def spy(t, g, ov=(), fig=None):
        r = real(t, g, ov, fig=fig)
        if fig is not None:
            seen.append(fig)
        return r
    graph.figure, graph._PASS1 = spy, {}
    try:
        panels = {"1": {"table": XY, "graph": {"fontSize": own, "line": True}}, "2": {"table": M, "graph": {"fontSize": own, "column": "surface"}}}
        items = [{"kind": "graph", "graph": 1, "x": 0, "y": 0, "w": 90, "h": 80}, {"kind": "graph", "graph": 2, "x": 90, "y": 0, "w": 90, "h": 80, "inset": inset}]
        graph.page({"width": 180, "height": 80, "fontSize": fs, "oneSize": one, "letters": "none", "items": items}, panels)
    finally:
        graph.figure = real
    return [min(t.get_fontsize() for t in f.findobj(Text) if t.get_text()) for f in seen], seen


class LayoutFont(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_3d_text_reaches_the_layout_size(self):
        (flat, three), figs = drawn(16)
        self.assertEqual(flat, 16)
        self.assertEqual(three, 16)  # it was 12.8 (the numbers at 80 % of the font size)
        z = figs[1].axes[0].zaxis
        self.assertLessEqual(len([t for t in z.get_major_locator()() if z.get_view_interval()[0] <= t <= z.get_view_interval()[1]]), 4)
        self.assertEqual(drawn(16, one=True)[0], [16, 16])

    def test_a_larger_own_size_and_insets(self):
        self.assertEqual(drawn(6, own=10)[0], [10, 8.0])  # each keeps its own (the 3D numbers at 80 % of 10 are above 6)
        three = drawn(16, inset=True)[0][1]
        self.assertAlmostEqual(three, 12.0)  # an inset's text: three quarters of the layout's size


if __name__ == "__main__":
    unittest.main()
