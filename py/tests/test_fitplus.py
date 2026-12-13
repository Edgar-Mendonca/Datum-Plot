"""0.5.13 (B57): fitting depth. A differential-equation fit of logistic growth equals the fit of its closed form
(values and standard errors); a segmented fit finds a planted breakpoint and agrees with a fine grid search; a
convolution fit recovers an exponential decay blurred by a Gaussian (the exponentially modified Gaussian, exact);
fit-and-rank puts the true model first and marks models that are the same curve.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import numpy as np
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402


def xy(x, *ys):
    return {"kind": "xy", "rows": len(x), "excluded": [], "rowTitles": [], "sets": [{"title": f"S{i}", "entry": "rep", "reps": 1} for i in range(len(ys))], "cols": [list(x), *[list(y) for y in ys]]}


def rows(r, i=0):
    return {x[0]: x for x in r["tabs"][0]["tables"][i]["rows"]}


class FitDepth(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")
        self.rng = np.random.default_rng(1)

    def test_ode_equals_closed_form(self):
        x = np.linspace(0, 10, 25)
        y = 50 / (1 + (50 / 2 - 1) * np.exp(-0.9 * x)) + self.rng.normal(0, 0.5, 25)
        ode = rows(A.run("odefit", xy(x, y), [], {"equation": "dY/dX = r*Y*(1 - Y/K)", "init": "K=40"}))
        cf = rows(A.run("fit", xy(x, y), [], {"model": "custom", "equation": "Y = K/(1+(K/Y0-1)*exp(-r*X))", "init": {"K": 40, "r": 1, "Y0": 2}}))
        for p in ("r", "K", "Y0"):
            self.assertAlmostEqual(float(ode[p][1]), float(cf[p][1]), delta=1e-3 * abs(float(cf[p][1])))
            self.assertAlmostEqual(float(ode[p][2]), float(cf[p][2]), delta=0.01 * float(cf[p][2]))

    def test_segmented_breakpoint(self):
        x = np.linspace(0, 20, 41)
        y = np.where(x < 8, 1 + 0.5 * x, 5 + 2 * (x - 8)) + self.rng.normal(0, 0.4, 41)
        r = A.run("segmented", xy(x, y), [], {"breaks": 1})
        bp = float(rows(r)["Break"][1])
        self.assertAlmostEqual(bp, 8, delta=0.4)
        best = min(np.linspace(1, 19, 18001), key=lambda p: np.linalg.lstsq(np.column_stack([np.ones_like(x), x, np.maximum(x - p, 0)]), y, rcond=None)[1][0])
        self.assertAlmostEqual(bp, best, delta=2e-3)  # the least-squares breakpoint
        sl = rows(r, 1)
        self.assertAlmostEqual(float(sl["Segment 1 (before the first break)"][1]), 0.5, delta=0.1)
        self.assertAlmostEqual(float(sl["Segment 2"][1]), 2.0, delta=0.1)

    def test_convolution_recovers_the_decay(self):
        x = np.linspace(0, 20, 200)
        s, tau, x0, a = 0.6, 2.5, 5.0, 100
        y = a * np.exp((x0 - x) / tau + s ** 2 / (2 * tau ** 2)) * norm.cdf((x - x0) / s - s / tau)  # exp ⊗ Gaussian, exact
        r = rows(A.run("convfit", xy(x, y), [], {"equation": "Y = A*exp(-(X-X0)/Tau)*step(X-X0)", "init": "A=80, X0=4.8, Tau=2"}))
        for p, v in (("A", 100), ("X0", 5), ("Tau", 2.5), ("Sigma", 0.6)):
            self.assertAlmostEqual(float(r[p][1]), v, delta=0.002 * v)

    def test_fit_and_rank(self):
        x = np.linspace(0.5, 10, 20)
        y = 3 * np.exp(-0.4 * x) + 0.5 + self.rng.normal(0, 0.03, 20)
        r = A.run("rankfit", xy(x, y), [], {"category": "Exponential"})
        t = r["tabs"][0]["tables"][0]["rows"]
        self.assertEqual(t[0][1], "Exponential decay (one phase)")
        self.assertTrue(all(float(a[4]) <= float(b[4]) for a, b in zip(t, t[1:])))  # sorted by AICc


if __name__ == "__main__":
    unittest.main()
