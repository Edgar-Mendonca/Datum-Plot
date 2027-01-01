"""0.7.1 (PLAN-0.7.1): Multiple regression's nonlinear model, your equation in several X variables (made-up data;
NIST's Nelson case is in test_verify)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import analysis as A  # noqa: E402


def table(cols, names):
    n = len(cols[0])
    return {"kind": "multi", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in names], "cols": [[None] * n] + [list(c) for c in cols]}


def run(T, ks, eq, init=None, y=0):
    return A.run("multireg", T, ks, {"model": "nonlinear", "y": y, "equation": eq, "init": init or {}})


RNG = np.random.default_rng(71)
T1, C1 = RNG.uniform(290, 350, 40), RNG.uniform(0.1, 2.0, 40)
RATE = 5e6 * np.exp(-5000 / T1) * C1 ** 1.5 * np.exp(RNG.normal(0, 0.01, 40))  # an Arrhenius rate law in T and C


class MultiFit(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_rate_law_in_two_variables(self):
        r = run(table([RATE, T1, C1], ["Rate", "T (K)", "C"]), [0, 1, 2], "log(Y) = lnA - E/X1 + m*log(X2)", {"lnA": 10, "E": 3000, "m": 1})
        tb = r["tabs"][0]["tables"][0]
        v = {row[0]: val[1] for row, val in zip(tb["rows"], tb["values"])}
        self.assertAlmostEqual(v["E"], 5000, delta=150)
        self.assertAlmostEqual(v["m"], 1.5, delta=0.03)
        # the same fit as the linear regression of log(rate) on 1/T and log(C): the estimates agree to many digits
        X = np.c_[np.ones(40), -1 / T1, np.log(C1)]
        b = np.linalg.lstsq(X, np.log(RATE), rcond=None)[0]
        self.assertAlmostEqual(v["E"], b[1], delta=1e-6 * abs(b[1]))
        self.assertAlmostEqual(v["m"], b[2], delta=1e-8)
        self.assertEqual(r["tabs"][0]["tables"][1]["rows"][1], ["X1", "T (K)"])
        self.assertIn("uncertainty usable", next(row[1] for row in tb["rows"] if row[0] == "Fit status"))

    def test_predictor_order_and_missing_rows(self):
        cols = [list(RATE), list(C1), list(T1)]
        cols[0][3] = None
        r = run(table(cols, ["Rate", "C", "T"]), [0, 2, 1], "log(Y) = lnA - E/X1 + m*log(X2)", {"lnA": 10, "E": 3000, "m": 1})
        v = {row[0]: row[1] for row in r["tabs"][0]["tables"][0]["rows"]}
        self.assertEqual(v["Number of points"], "39")
        self.assertTrue(any("missing" in c[1] for c in r["checks"]))

    def test_messages(self):
        T = table([RATE, T1], ["Rate", "T"])
        for eq, words in (("b1*exp(-b2/X1)", "Type the equation"), ("Z = b1*X1", "left side"), ("Y = b1*X3", "X3 is not one of the predictors"),
                          ("log(Y) = b1", ""), ("Y = 2*X1", "no parameters")):
            with self.assertRaises(ValueError) as e:
                if eq == "log(Y) = b1":
                    bad = table([-RATE, T1], ["Rate", "T"])
                    run(bad, [0, 1], eq)
                else:
                    run(T, [0, 1], eq)
            self.assertIn(words or "cannot be computed", str(e.exception))
        with self.assertRaises(ValueError):
            run(T, [0, 1], "Y = a*X1", {"b": 1})


if __name__ == "__main__":
    unittest.main()
