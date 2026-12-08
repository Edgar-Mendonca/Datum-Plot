"""0.4.62 (B46): fits with errors in X and Y against ODRPACK (the Fortran library behind orthogonal distance
regression; values computed with it on the same made-up data), and implicit curves f(X, Y) = 0 (circle, ellipse,
your own equation) recovered from points made from known curves."""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402


def xy(x, y):
    return {"kind": "xy", "rows": len(x), "sets": [{"title": "A", "entry": "rep", "reps": 1}], "excluded": [], "cols": [list(x), list(y)], "rowTitles": []}


def num(r, row, col=1):
    return float(r["tabs"][0]["tables"][0]["rows"][row][col])


class ErrorsInXAndY(unittest.TestCase):
    X = [0.5, 1.1, 1.9, 3.2, 4.1, 5.0, 6.2, 7.1, 8.0, 9.2]
    Y = [88.0, 71.5, 55.9, 38.2, 30.1, 22.6, 16.3, 12.0, 10.9, 8.1]

    def fit(self, ratio):
        return A.run("fit", xy(self.X, self.Y), [0], {"model": "custom", "equation": "Y = A*exp(-k*X) + C", "init": {"A": 100, "k": 0.3, "C": 5}, "xerr": "odr", "xyratio": ratio})

    def test_against_odrpack(self):
        # ODRPACK, sx = ratio, sy = 1: beta, sd_beta, sum_square
        for ratio, beta, sd, ss in ((1.0, (99.38308976, 0.32733367, 3.1767977), (3.06178453, 0.01439092, 0.71006275), 0.128710542),
                                    (0.05, (98.88809, 0.32336014, 2.98593674), (0.97893267, 0.00931566, 0.76756633), 2.441827898)):
            r = self.fit(ratio)
            for i in range(3):
                self.assertAlmostEqual(num(r, i) / beta[i], 1, 4)
                self.assertAlmostEqual(num(r, i, 2) / sd[i], 1, 3)
            self.assertAlmostEqual(num(r, 4) / ss, 1, 4)
            self.assertIn("orthogonal distance regression", r["methods"])
            self.assertNotIn("plo", r["curves"][0], "no vertical prediction band")

    def test_bad_ratio_and_skipped_tests(self):
        r = A.run("fit", xy(self.X, self.Y), [0], {"model": "custom", "equation": "Y = A*exp(-k*X) + C", "xerr": "odr", "xyratio": -1})
        self.assertIn("ratio", str(r["checks"]))
        r = A.run("fit", xy(self.X, self.Y), [0], {"model": "custom", "equation": "Y = A*exp(-k*X) + C", "init": {"A": 100, "k": 0.3, "C": 5}, "xerr": "odr", "model2": "exp_decay"})
        self.assertIn("not done", str(r["checks"]))


class ImplicitCurves(unittest.TestCase):
    t = np.linspace(0.2, 2.6, 24)
    noise = np.sin(np.arange(24) * 7.3) * 0.02  # made up, repeatable

    def rows(self, r):
        return {row[0]: row for row in r["tabs"][0]["tables"][0]["rows"]}

    def test_circle(self):
        x, y = 3 + 2 * np.cos(self.t) + self.noise, -1 + 2 * np.sin(self.t) - self.noise[::-1]
        r = A.run("implicit", xy(x, y), [0], {"model": "circle"})
        v = self.rows(r)
        self.assertAlmostEqual(float(v["x0"][1]), 3, 1); self.assertAlmostEqual(float(v["y0"][1]), -1, 1); self.assertAlmostEqual(float(v["R"][1]), 2, 1)
        # the geometric fit is the least-squares circle: nudging it makes the distances larger
        d = lambda a, b, R: np.sum((np.hypot(x - a, y - b) - R) ** 2)
        best = d(*(float(v[k][1]) for k in ("x0", "y0", "R")))
        for e in ((1e-3, 0, 0), (0, 1e-3, 0), (0, 0, 1e-3)):
            self.assertGreater(d(*(float(v[k][1]) + s for k, s in zip(("x0", "y0", "R"), e))), best * 0.9999)
        self.assertEqual(len(r["curves"][0]["x"]), 361)

    def test_ellipse_exact(self):
        u, w = 4 * np.cos(self.t * 2.5), 1.5 * np.sin(self.t * 2.5)
        x, y = 1 + u * math.cos(0.5) - w * math.sin(0.5), 2 + u * math.sin(0.5) + w * math.cos(0.5)
        v = self.rows(A.run("implicit", xy(x, y), [0], {"model": "ellipse"}))
        for k, want in (("x0", 1), ("y0", 2), ("a", 4), ("b", 1.5), ("theta", 0.5)):
            self.assertAlmostEqual(float(v[k][1]), want, 4, k)
        self.assertAlmostEqual(float(v["Area"][1]), math.pi * 6, 3)

    def test_own_equation(self):
        x, y = 2 * np.cos(self.t * 2.5), 0.5 + np.sin(self.t * 2.5)
        r = A.run("implicit", xy(x, y), [0], {"model": "custom", "equation": "X^2/a^2 + (Y - c)^2 = 1", "init": {"a": 1.5, "c": 0}})
        v = self.rows(r)
        self.assertAlmostEqual(abs(float(v["a"][1])), 2, 4); self.assertAlmostEqual(float(v["c"][1]), 0.5, 4)
        self.assertTrue(r["curves"])
        with self.assertRaises(ValueError):
            A.run("implicit", xy(x, y), [0], {"model": "custom", "equation": "X^2 + Y^2 = 1"})


if __name__ == "__main__":
    unittest.main()
