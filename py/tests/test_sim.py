"""0.5.11 (B55): simulation and resampling. Simulate Data makes the same data from the same seed and fits it; a Monte
Carlo study of a curve fit recovers the true values with 95 % intervals that hold them about 95 % of the time; the
power of a t-test and an ANOVA equals statsmodels' (within simulation error); the residual bootstrap of a curve fit
gives intervals near the profile ones; parallel analysis keeps the true number of components.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402
from datum import workflows as W  # noqa: E402

CURVE = {"equation": "Y = Top*exp(-k*X)", "params": "Top=100, k=0.3", "xmin": 0, "xmax": 10, "points": 10, "reps": 2, "noise": 3, "seed": 1}


class Simulation(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_same_seed_same_data_and_its_fit(self):
        a, b = W.run("simulate", [], CURVE), W.run("simulate", [], CURVE)
        self.assertEqual(a["tables"][0]["cols"], b["tables"][0]["cols"])
        self.assertEqual((a["tables"][0]["rows"], a["tables"][0]["sets"][0]["reps"]), (10, 2))
        r = A.run("fit", a["tables"][0], [], a["plan"][0]["options"])
        rows = {x[0]: x for x in r["tabs"][0]["tables"][0]["rows"]}
        self.assertAlmostEqual(float(rows["k"][1]), 0.3, delta=0.03)
        with self.assertRaises(ValueError):
            W.run("simulate", [], {**CURVE, "params": "Top=100"})

    def test_monte_carlo_of_a_fit(self):
        r = W.run("simulate", [], {**CURVE, "runs": 400})
        rows = {x[0]: x for x in r["rows"]}
        self.assertAlmostEqual(float(rows["k"][2]), 0.3, delta=0.003)  # unbiased
        for k in ("Top", "k"):
            self.assertAlmostEqual(float(rows[k][5].rstrip("%")), 95, delta=3.5)  # coverage of the 95 % CIs
        self.assertEqual([t["name"] for t in r["tables"]], ["Simulated data", "Monte Carlo estimates"])
        self.assertEqual(len(r["tables"][1]["cols"][1]), 400)

    def test_power_equals_statsmodels(self):
        from statsmodels.stats.power import FTestAnovaPower, TTestIndPower
        r = W.run("simulate", [], {"kind": "groups", "means": "10, 11", "sd": 2, "n": 16, "seed": 2, "runs": 2000})
        self.assertAlmostEqual(float(r["rows"][0][2].rstrip("%")) / 100, TTestIndPower().power(0.5, nobs1=16, alpha=0.05), delta=0.03)
        r = W.run("simulate", [], {"kind": "groups", "means": "10, 11, 12", "sd": 2, "n": 10, "seed": 2, "runs": 2000})
        self.assertAlmostEqual(float(r["rows"][0][2].rstrip("%")) / 100, FTestAnovaPower().power(effect_size=(2 / 3) ** 0.5 / 2, nobs=30, alpha=0.05, k_groups=3), delta=0.03)


class Resampling(unittest.TestCase):
    def test_bootstrap_of_a_fit(self):
        warnings.simplefilter("ignore")
        x = [0.02, 0.02, 0.06, 0.06, 0.11, 0.11, 0.22, 0.22, 0.56, 0.56, 1.10, 1.10]
        y = [76, 47, 97, 107, 123, 139, 159, 152, 191, 201, 207, 200.0]
        t = {"kind": "xy", "rows": 12, "excluded": [], "rowTitles": [], "sets": [{"title": "T", "entry": "rep", "reps": 1}], "cols": [x, y]}
        r = A.run("fit", t, [0], {"model": "custom", "equation": "Y = Vm*X/(K+X)", "boot": 1000})
        bt = [d for d in r["tabs"][1]["tables"] if d["title"].startswith("Bootstrap")][0]
        rows = {x_[0]: x_ for x_ in bt["rows"]}
        self.assertAlmostEqual(float(rows["Vm"][2]), 6.95, delta=1.0)  # near the asymptotic SE (6.947)
        lo, hi = (float(v) for v in rows["K"][3].split(" to "))
        self.assertAlmostEqual(lo, 0.047, delta=0.004)  # profile interval: 0.0469 to 0.0862
        self.assertAlmostEqual(hi, 0.083, delta=0.006)

    def test_parallel_analysis(self):
        rng = np.random.default_rng(2)
        n = 200
        f1, f2 = rng.normal(size=n), rng.normal(size=n)
        X = np.column_stack([f1 + 0.3 * rng.normal(size=n) for _ in range(3)] + [f2 + 0.3 * rng.normal(size=n) for _ in range(3)] + [rng.normal(size=n) for _ in range(2)])
        t = {"kind": "multi", "rows": n, "rowTitles": [], "excluded": [], "sets": [{"title": f"V{j}", "entry": "rep", "reps": 1} for j in range(8)], "cols": [[None] * n] + [list(X[:, j]) for j in range(8)]}
        r = A.run("pca", t, list(range(8)), {})
        self.assertIn("parallel analysis keeps 2", r["answer"])
        noise = dict(t, cols=[[None] * n] + [list(rng.normal(size=n)) for _ in range(8)])
        self.assertIn("parallel analysis keeps 0", A.run("pca", noise, list(range(8)), {})["answer"])


if __name__ == "__main__":
    unittest.main()
