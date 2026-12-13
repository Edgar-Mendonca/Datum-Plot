"""0.5.10 (B54): fit precision. Profile-likelihood intervals equal R's confint() of nls (MASS) for the Puromycin
data; Hougaard's skewness agrees with the skewness of simulated estimates; the replicates test; a robust fit finds
planted outliers and leaves them out; each parameter compared between data sets; where two lines cross.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402

X = [0.02, 0.02, 0.06, 0.06, 0.11, 0.11, 0.22, 0.22, 0.56, 0.56, 1.10, 1.10]
Y = [76, 47, 97, 107, 123, 139, 159, 152, 191, 201, 207, 200.0]  # Puromycin, treated (R datasets)


def xy(x, *ys):
    return {"kind": "xy", "rows": len(x), "excluded": [], "rowTitles": [], "sets": [{"title": f"S{k}", "entry": "rep", "reps": 1} for k in range(len(ys))], "cols": [list(x), *[list(y) for y in ys]]}


MM = {"model": "custom", "equation": "Y = Vm*X/(K+X)"}


class FitPrecision(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_profile_intervals_equal_r(self):
        rows = {r[0]: r for r in A.run("fit", xy(X, Y), [0], {**MM, "ci": "profile"})["tabs"][0]["tables"][0]["rows"]}
        lo, hi = (float(v) for v in rows["Vm"][3].split(" to "))
        self.assertAlmostEqual(lo, 197.30, delta=0.01)  # R: confint(nls(rate ~ Vm*conc/(K+conc))) 197.3021 229.2901
        self.assertAlmostEqual(hi, 229.29, delta=0.01)
        lo, hi = (float(v) for v in rows["K"][3].split(" to "))
        self.assertAlmostEqual(lo, 0.04692, delta=2e-5)  # 0.04692517 0.08615995
        self.assertAlmostEqual(hi, 0.08616, delta=2e-5)
        self.assertEqual(rows["Replicates test (lack of fit)"][1], "F = 1.071 (4, 6)")

    def test_hougaard_against_simulation(self):
        r = A.run("fit", xy(X, Y), [0], {**MM, "hougaard": True})
        hs = {row[0]: float(row[1]) for t in r["tabs"][1]["tables"] if "Hougaard" in t["title"] for row in t["rows"]}
        self.assertAlmostEqual(hs["Vm"], 0.0961, delta=0.002)
        self.assertAlmostEqual(hs["K"], 0.321, delta=0.003)
        # 20 000 simulated data sets gave sample skewnesses 0.090 and 0.329

    def test_robust_fit_leaves_out_planted_outliers(self):
        rng = np.random.default_rng(7)
        x = np.repeat(np.linspace(-80, 20, 15), 2)
        y = 100 / (1 + np.exp((-30 - x) / 8)) + rng.normal(0, 3, 30)
        y[[5, 20]] += [45, -50]
        r = A.run("fit", xy(x, y), [0], {"model": "custom", "equation": "Y = Top/(1+exp((V50-X)/S))", "outliers": "remove"})
        out = [t for t in r["tabs"][1]["tables"] if "Outliers" in t["title"]][0]["rows"]
        np.testing.assert_allclose(sorted(float(o[0]) for o in out), sorted(x[[5, 20]]), rtol=1e-4)
        rows = {row[0]: row for row in r["tabs"][0]["tables"][0]["rows"]}
        self.assertAlmostEqual(float(rows["V50"][1]), -30, delta=1.5)
        clean = A.run("fit", xy(x, 100 / (1 + np.exp((-30 - x) / 8)) + rng.normal(0, 3, 30)), [0], {"model": "custom", "equation": "Y = Top/(1+exp((V50-X)/S))", "outliers": "remove"})
        self.assertTrue(any("no outliers" in c[1] for c in clean["checks"]))

    def test_parameters_between_sets_and_crossing_lines(self):
        y2 = [v * 0.7 for v in Y]
        r = A.run("fit", xy(X, Y, y2), [0, 1], {**MM, "pcompare": True})
        rows = {row[0]: row for row in r["tabs"][1]["tables"][0]["rows"]}
        self.assertAlmostEqual(float(rows["Vm"][2]), 212.68 * 0.3, delta=0.05)
        self.assertAlmostEqual(float(rows["K"][6]), 1.0, places=3)  # the same K in both: P = 1
        x = np.arange(10.0)
        r = A.run("linear", xy(x, 1 + 2 * x, 10 + 0.5 * x + 0.01 * (-1) ** x), [0, 1], {})
        cross = [row for t in r["tabs"][0]["tables"] for row in t["rows"] if row[0] == "Where the lines cross"][0]
        self.assertAlmostEqual(float(cross[1].split("= ")[1]), 6.0, delta=0.01)
        self.assertAlmostEqual(float(cross[2].split("= ")[1]), 13.0, delta=0.03)


if __name__ == "__main__":
    unittest.main()
