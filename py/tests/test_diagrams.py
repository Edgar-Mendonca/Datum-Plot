"""0.5.17 (D69): a Venn diagram's regions hold the right counts and two circles overlap by exactly their shared
items; a Taylor diagram's statistics obey E² = σr² + σm² − 2σrσm·r; 3D ribbons, walls, a parametric surface and a
surface over its contour map draw; Analyze › Parametric Surface makes U, V, X, Y, Z in grid order.
Run: python -m unittest discover -s py/tests"""
import math
import os
import re
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import diagrams, graph, workflows  # noqa: E402


def col(*sets, names=None):
    n = max(len(s) for s in sets)
    return {"kind": "column", "rows": n, "rowTitles": [], "excluded": [], "sets": [{"title": (names or "ABCD")[i], "entry": "rep", "reps": 1} for i in range(len(sets))],
            "cols": [[None] * n] + [[float(v) for v in s] + [None] * (n - len(s)) for s in sets]}


class Diagrams(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_venn(self):
        a, b, c = list(range(1, 121)), list(range(80, 201)), list(range(100, 131)) + list(range(300, 340))
        svg = graph.render(col(a, b, c), {"column": "venn"}, [])["svg"]
        counts = sorted(int(x) for x in re.findall(r">(\d+)</text>", svg))
        self.assertEqual(counts, sorted([79, 20, 21, 0, 70, 10, 40]))
        r1, r2 = math.sqrt(120 / math.pi), math.sqrt(121 / math.pi)
        d = diagrams.gap_for(r1, r2, 41)
        self.assertAlmostEqual(diagrams.lens(r1, r2, d), 41, places=6)  # the overlap's area is the shared count

    def test_taylor_statistics(self):
        rng = np.random.default_rng(1)
        ref = np.sin(np.linspace(0, 6, 80)) * 3
        m = 0.8 * ref + rng.normal(0, 0.5, 80)
        sm, r, e = diagrams.taylor_stats(ref, m)
        sr = ref.std()
        self.assertAlmostEqual(e ** 2, sr ** 2 + sm ** 2 - 2 * sr * sm * r, places=9)
        self.assertAlmostEqual(r, float(np.corrcoef(ref, m)[0, 1]), places=12)
        self.assertGreater(len(graph.render(col(ref, m, 1.2 * ref), {"column": "taylor"}, [])["svg"]), 5000)

    def test_3d_types_and_parametric(self):
        x = np.linspace(0, 10, 40)
        xy = {"kind": "xy", "rows": 40, "excluded": [], "rowTitles": [], "sets": [{"title": f"S{i}", "entry": "rep", "reps": 1} for i in range(3)],
              "cols": [list(x)] + [list(np.exp(-(x - 5) ** 2 / (1 + i))) for i in range(3)]}
        for k in ("ribbon3d", "wall3d"):
            self.assertGreater(len(graph.render(xy, {"column": k}, [])["svg"]), 5000, k)
        r = workflows.run("parametric", [], {"x": "(3 + cos(V))*cos(U)", "y": "(3 + cos(V))*sin(U)", "z": "sin(V)", "u0": "0", "u1": "2*pi", "v0": "0", "v1": "2*pi", "n": 20})
        t = r["tables"][0]
        self.assertEqual(([s["title"] for s in t["sets"]], t["rows"], r["plan"][0]["graph"]["set"]["column"]), (list("UVXYZ"), 400, "param3d"))
        X, Y = np.array(t["cols"][3]), np.array(t["cols"][4])
        self.assertAlmostEqual(float(np.hypot(X, Y).max()), 4.0, places=6)  # a torus of radii 3 and 1
        self.assertGreater(len(graph.render(t, {"column": "param3d"}, [])["svg"]), 10000)
        with self.assertRaises(ValueError):
            workflows.run("parametric", [], {"x": "a*U", "y": "V", "z": "U"})
        xs = np.linspace(-3, 3, 15)
        mat = {"kind": "matrix", "rows": 15, "rowTitles": [], "excluded": [], "xTitle": "X", "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in xs],
               "cols": [list(xs)] + [list(np.exp(-(xs ** 2 + y ** 2) / 3)) for y in xs]}
        a = len(graph.render(mat, {"column": "surface"}, [])["svg"])
        b = len(graph.render(mat, {"column": "surface", "contourBelow": True}, [])["svg"])
        self.assertGreater(b, a)  # the contour map is drawn too


if __name__ == "__main__":
    unittest.main()
