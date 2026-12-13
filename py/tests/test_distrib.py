"""0.5.15 (D50): distribution graphs. The kernel density has area 1 and equals SciPy's gaussian_kde (Scott's rule,
scaled by the bandwidth factor); every new graph type draws for its kind of table; a scatter matrix shows each pair's
correlation. Run: python -m unittest discover -s py/tests"""
import os
import re
import sys
import unittest
import warnings

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import distrib, graph  # noqa: E402

RNG = np.random.default_rng(3)
GS = [RNG.normal(10, 2, 40), RNG.normal(13, 1.5, 30), np.concatenate([RNG.normal(8, 1, 20), RNG.normal(14, 1, 20)])]
COL = {"kind": "column", "rows": 40, "rowTitles": [], "excluded": [], "yTitle": "Strength", "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("A", "B", "C")],
       "cols": [[None] * 40] + [list(g) + [None] * (40 - len(g)) for g in GS]}
X = RNG.multivariate_normal([0, 0, 0], [[1, 0.8, 0], [0.8, 1, 0], [0, 0, 1]], 200)
MUL = {"kind": "multi", "rows": 200, "rowTitles": [], "excluded": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("H", "W", "S")], "cols": [[None] * 200] + [list(X[:, j]) for j in range(3)]}


class Densities(unittest.TestCase):
    def test_kde_equals_scipy(self):
        v = GS[0]
        xs, d = distrib.kde(v, {"bw": 1})
        np.testing.assert_allclose(d, st.gaussian_kde(v)(xs), rtol=1e-10)
        self.assertAlmostEqual(float(np.trapezoid(d, xs)), 1.0, delta=0.01)
        xs2, d2 = distrib.kde(v, {"bw": 2})
        k = st.gaussian_kde(v)
        k.set_bandwidth(k.factor * 2)
        np.testing.assert_allclose(d2, k(xs2), rtol=1e-10)

    def test_every_type_draws(self):
        warnings.simplefilter("ignore")
        for t, kinds in ((COL, ("raincloud", "ridgeline", "kde")), (MUL, ("matrix", "marginal", "density2d"))):
            for k in kinds:
                with self.subTest(kind=k):
                    r = graph.render(t, {"column": k, "title": k, "margin": "kde"}, [])
                    self.assertGreater(len(r["svg"]), 10000)
        svg = graph.render(MUL, {"column": "matrix"}, [])["svg"]
        r = np.corrcoef(X[:, 0], X[:, 1])[0, 1]
        self.assertIn(f"r = {r:.2f}", svg)
        with self.assertRaises(ValueError):
            graph.render(dict(COL, cols=[[None] * 40] + [[1.0] * 40] * 3), {"column": "kde"}, [])


if __name__ == "__main__":
    unittest.main()
