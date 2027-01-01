"""0.6.43 (#155): several surfaces from points, each in one colour or its own colour map with its own colour bar
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph  # noqa: E402

RNG = np.random.default_rng(55)
N = 40
X, Y = RNG.random(N) * 4, RNG.random(N) * 4
M = {"kind": "multi", "rows": N, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": i + 1} for i, t in enumerate(["X", "Y", "Upper", "Lower", "Middle"])],
     "cols": [[None] * N, list(X), list(Y), list(np.sin(X) + 3), list(np.cos(Y) - 10), list(X * 0.2)]}


def fig(sets, **g):
    f, ax, leg, _ = graph.figure(M, {"column": "trisurf", "sets": sets, "width": 110, "height": 75, **g})
    f.canvas.draw()
    return f, ax, leg


class SurfaceMaps(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_a_map_and_a_bar_each(self):
        f, ax, leg = fig([{}, {}, {"cmap": "viridis"}, {"cmap": "magma"}, {}])
        bars = [a for a in f.axes if a is not ax]
        self.assertEqual(sorted(b.get_ylabel() for b in bars), ["Lower", "Upper"])
        lims = {b.get_ylabel(): b.get_ylim() for b in bars}
        self.assertLess(lims["Lower"][1], -8)  # each over its own Z range (Lower ≈ −11 to −9, Upper ≈ 2 to 4)
        self.assertGreater(lims["Upper"][0], 1.5)
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Middle"])  # the one-colour surface keeps the legend
        fc = ax.collections[0].get_facecolor()
        self.assertGreater(len({tuple(np.round(c, 3)) for c in fc}), 10)  # mapped faces vary

    def test_without_maps_as_before(self):
        f, ax, leg = fig([])
        self.assertEqual(len(f.axes), 1)
        self.assertEqual([t.get_text() for t in leg.get_texts()], ["Upper", "Lower", "Middle"])
        f, ax, leg = fig([{}, {}, {"cmap": "viridis"}], plot={"color": "#FF0000"})  # one colour for the whole graph wins
        self.assertEqual(len(f.axes), 1)


    def test_the_3d_viewer_follows(self):
        from datum import viewer
        out = viewer.mesh(M, {"column": "trisurf", "sets": [{}, {}, {"cmap": "magma"}, {}, {}]})
        self.assertEqual(out["colorbar"]["title"], "Upper")  # the one mapped surface's bar
        self.assertEqual([n for n, _ in out["legend"]], ["Lower", "Middle"])
        upper = [p for p in out["parts"] if p["kind"] == "tris"][0]["col"]
        self.assertGreater(len({round(c, 3) for c in upper}), 10)  # coloured by its map, not one colour


if __name__ == "__main__":
    unittest.main()
