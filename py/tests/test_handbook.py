"""0.7.3 (PLAN-0.7.1 Part 2): the statistics the NIST/SEMATECH e-Handbook prints, now shown with their values: the
F test of equal variances, the Brown-Forsythe and Bartlett statistics, Grubbs' G step by step, the runs test (made-up
data against SciPy; the handbook's own examples are in test_verify)."""
import os
import sys
import unittest
import warnings

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import analysis as A  # noqa: E402
from datum import tseries  # noqa: E402

RNG = np.random.default_rng(13)
G = [list(RNG.normal(10, s, 12)) for s in (1.0, 1.5, 2.5)]


def column(groups):
    n = max(map(len, groups))
    return {"kind": "column", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": f"G{i}", "entry": "rep", "reps": 1} for i in range(len(groups))],
            "cols": [[None] * n] + [list(v) + [None] * (n - len(v)) for v in groups]}


def cell(r, row, table=0):
    t = r["tabs"][0]["tables"][table]
    i = [c[0] for c in t["rows"]].index(row)
    return t["rows"][i][1], t["values"][i][1]


class HandbookStatistics(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_f_test_of_variances(self):
        r = A.run("ttest", column(G[:2]), [0, 1], {"test": "unpaired", "welch": False})
        text, F = cell(r, "F test (equal SDs?)")
        self.assertAlmostEqual(F, np.var(G[0], ddof=1) / np.var(G[1], ddof=1), places=12)
        p = 2 * min(st.f.cdf(F, 11, 11), st.f.sf(F, 11, 11))
        self.assertIn(f"P = {p:.4f}", text)
        self.assertAlmostEqual(cell(r, "t, df")[1], st.ttest_ind(G[1], G[0]).statistic, places=10)

    def test_equal_sd_statistics_in_anova(self):
        r = A.run("anova", column(G), [0, 1, 2], {})
        self.assertAlmostEqual(cell(r, "Brown-Forsythe test (equal SDs?)")[1], st.levene(*G, center="median").statistic, places=12)
        self.assertAlmostEqual(cell(r, "Bartlett's test (equal SDs?)")[1], st.bartlett(*G).statistic, places=12)

    def test_grubbs_steps(self):
        v = [5.1, 4.9, 5.0, 5.2, 4.8, 5.05, 9.0]
        r = A.run("outliers", column([v]), [0], {})
        steps = r["tabs"][0]["tables"][1]
        a = np.array(v)
        self.assertAlmostEqual(steps["values"][0][2], (9.0 - a.mean()) / a.std(ddof=1), places=12)
        self.assertEqual([row[5] for row in steps["rows"]], ["Yes", "No"])  # 9.0 out, then the test stops

    def test_runs_test(self):
        y = [1, 5, 2, 6, 3, 7, 4, 8, 2, 9, 1, 6]
        R, n1, n2, z, p = tseries.runs_median(y)
        m = np.median(y)
        s = [v > m for v in y if v != m]
        self.assertEqual(R, 1 + sum(a != b for a, b in zip(s, s[1:])))
        mu = 2 * n1 * n2 / (n1 + n2) + 1
        var = 2 * n1 * n2 * (2 * n1 * n2 - n1 - n2) / ((n1 + n2) ** 2 * (n1 + n2 - 1))
        self.assertAlmostEqual(z, (R - mu) / var ** 0.5, places=12)
        self.assertIsNone(tseries.runs_median([1, 1, 1, 2]))


    def test_sd_interval_and_ppcc(self):  # 0.7.4
        v = G[2]
        r = A.run("describe", column([v]), [0], {})
        s, n = np.std(v, ddof=1), len(v)
        self.assertAlmostEqual(cell(r, "Lower 95% CI of SD")[1], s * np.sqrt((n - 1) / st.chi2.ppf(0.975, n - 1)), places=12)
        self.assertAlmostEqual(cell(r, "Upper 95% CI of SD")[1], s * np.sqrt((n - 1) / st.chi2.ppf(0.025, n - 1)), places=12)
        self.assertAlmostEqual(A.bayes_mean(v)[7], cell(r, "Lower 95% CI of SD")[1], places=10)  # the same interval as the Bayesian one
        r = A.run("normality", column([v]), [0], {})
        self.assertAlmostEqual(cell(r, "Normal probability plot correlation (PPCC)")[1], st.probplot(v)[1][2], places=12)

    def test_runs_table_counts_ties(self):
        y = [1, 5, 3, 6, 3, 7, 2, 8, 3, 9, 1, 6]
        r = A.run("timeseries", {"kind": "xy", "rows": 12, "excluded": [], "rowTitles": [], "sets": [{"title": "Y", "entry": "rep", "reps": 1}], "cols": [list(range(1, 13)), y]}, [0], {"view": "acf", "lags": "3"})
        t = [tb for tb in r["tabs"][0]["tables"] if tb["title"].startswith("Runs test")][0]
        self.assertIn(["Equal to the median (left out)", str(sum(v == np.median(y) for v in y))], t["rows"])


    def test_power_weights(self):  # 0.7.5: 1/X^k in Linear regression equals weighted least squares by hand
        x = np.linspace(1, 20, 30)
        y = 2 + 0.8 * x + RNG.normal(0, 0.05, 30) * x ** 0.75
        T = {"kind": "xy", "rows": 30, "excluded": [], "rowTitles": [], "sets": [{"title": "Y", "entry": "rep", "reps": 1}], "cols": [list(x), list(y)]}
        r = A.run("linear", T, [0], {"model": "line", "weight": "xpower", "wpower": 1.5})
        w = x ** -1.5
        Xd = np.c_[np.ones(30), x]
        b = np.linalg.solve(Xd.T @ (Xd * w[:, None]), Xd.T @ (w * y))
        self.assertAlmostEqual(cell(r, "Slope")[1], b[1], places=10)
        self.assertAlmostEqual(cell(r, "Y-intercept")[1], b[0], places=10)
        with self.assertRaises(ValueError):
            A.run("linear", dict(T, cols=[list(x - 5), list(y)]), [0], {"model": "line", "weight": "xpower", "wpower": 1})

    def test_quadratic_calibration_interval(self):  # 0.7.5: the interval inverts the prediction bounds (checked by brute force)
        from datum import chem
        x = np.repeat([1.0, 2, 4, 6, 8, 10], 2)
        y = 0.1 + 0.5 * x - 0.01 * x ** 2 + RNG.normal(0, 0.02, len(x))
        T = {"kind": "xy", "rows": len(x) + 1, "excluded": [], "rowTitles": [""] * len(x) + ["S"], "sets": [{"title": "R", "entry": "rep", "reps": 1}, {"title": "U", "entry": "rep", "reps": 1}],
             "cols": [list(x) + [None], list(y) + [None], [None] * len(x) + [2.5]]}
        r = A.run("calibration", T, [0, 1], {"model": "quadratic"})
        u = [tb for tab in r["tabs"] for tb in tab["tables"] if tb["title"] == "Unknown samples"][0]
        x0, sx0 = u["values"][0][3], u["values"][0][4]
        X = np.c_[np.ones_like(x), x, x * x]
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        s = np.sqrt(np.sum((y - X @ beta) ** 2) / (len(x) - 3))
        cov = s * s * np.linalg.inv(X.T @ X)
        t = st.t.ppf(0.975, len(x) - 3)
        grid = np.linspace(x0 - 2, x0 + 2, 400001)
        R = np.c_[np.ones_like(grid), grid, grid * grid]
        band = t * np.sqrt(s * s + np.einsum("ij,jk,ik->i", R, cov, R))
        inside = grid[np.abs(R @ beta - 2.5) <= band]  # every concentration whose prediction band holds 2.5
        self.assertAlmostEqual(2 * t * sx0, inside.max() - inside.min(), places=4)  # s_x0 is the interval's width / 2t
        lo_, hi_ = (float(v) for v in u["rows"][0][5].split(" to "))
        self.assertAlmostEqual(lo_, inside.min(), places=3)  # the interval shown: its true ends (it need not be symmetric)
        self.assertAlmostEqual(hi_, inside.max(), places=3)
        self.assertIsNotNone(chem.quad_interval(beta, cov / 1, s, t, 2.5, 1, x0, lambda v: 1.0, 9))


    def test_factorial_coefficients_and_nway_fit(self):  # 0.7.6
        import statsmodels.formula.api as smf
        import pandas as pd
        x1, x2, x3 = (np.array(v, float) for v in zip(*[(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)] * 2))
        y = 10 + 2 * x1 - 1.5 * x2 + 0.5 * x1 * x2 + RNG.normal(0, 0.3, 16)
        T = {"kind": "multi", "rows": 16, "excluded": [], "rowTitles": [], "sets": [{"title": s, "entry": "rep", "reps": 1} for s in ("A", "B", "C", "Y")],
             "cols": [[None] * 16, list(x1), list(x2), list(x3), list(y)]}
        r = A.run("doe", T, [0, 1, 2, 3], {})
        m = smf.ols("y ~ (a + b + c) ** 2", data=pd.DataFrame({"a": x1, "b": x2, "c": x3, "y": y})).fit()
        eff = r["tabs"][0]["tables"][0]
        row = [v for c, v in zip(eff["rows"], eff["values"]) if c[0] == "A"][0]
        self.assertAlmostEqual(row[2], m.params["a"], places=10)  # the coefficient: half the effect
        self.assertAlmostEqual(row[4], m.bse["a"], places=10)
        model = {c[0]: v[1] for c, v in zip(r["tabs"][0]["tables"][1]["rows"], r["tabs"][0]["tables"][1]["values"])}
        self.assertAlmostEqual(model["Intercept"], m.params["Intercept"], places=10)
        self.assertAlmostEqual(model["Adjusted R²"], m.rsquared_adj, places=10)
        T2 = dict(T, cols=[[None] * 16, list(y), list(x1), list(x2), list(x3)], sets=[{"title": s, "entry": "rep", "reps": 1} for s in ("Y", "A", "B", "C")])
        fitt = [tb for tb in A.run("nway", T2, [0, 1, 2, 3], {"y": 0, "order": "2"})["tabs"][0]["tables"] if tb["title"] == "Goodness of fit"][0]
        self.assertAlmostEqual(fitt["values"][0][1], m.rsquared, places=10)
        self.assertAlmostEqual(fitt["values"][2][1], np.sqrt(m.mse_resid), places=10)


    def test_tolerance_distributions_drift(self):  # 0.7.7
        from scipy.integrate import quad
        k2, k1 = A.tolerance_factors(43, 0.90, 0.99)
        # one-sided: exactly the non-central t; two-sided Howe: the handbook's formula
        self.assertAlmostEqual(k1, st.nct.ppf(0.99, 42, st.norm.ppf(0.90) * 43 ** 0.5) / 43 ** 0.5, places=12)
        self.assertAlmostEqual(k2, st.norm.ppf(0.95) * (42 * (44 / 43) / st.chi2.ppf(0.01, 42)) ** 0.5, places=12)
        v = list(RNG.normal(50, 4, 30))
        r = A.run("describe", column([v]), [0], {"tol": True, "tolp": 0.9, "tolconf": 0.95})
        tb = [t_ for t_ in r["tabs"][0]["tables"] if t_["title"].startswith("Tolerance")][0]
        k2b = A.tolerance_factors(30, 0.9, 0.95)[0]
        self.assertAlmostEqual(tb["values"][1][1], np.mean(v) - k2b * np.std(v, ddof=1), places=10)
        x = RNG.weibull(2.5, 200) * 100 + 40
        r = A.run("distfit", column([list(x)]), [0], {"dists": ["weibull3", "birnbaum"], "mc": 0})
        par = {(c[1], c[2]): val[3] for c, val in zip(r["tabs"][0]["tables"][1]["rows"], r["tabs"][0]["tables"][1]["values"])}
        c3, l3, s3 = st.weibull_min.fit(x)
        self.assertAlmostEqual(par[("Weibull (3-parameter)", "shape")], c3, delta=0.02 * c3)
        self.assertLess(par[("Weibull (3-parameter)", "location")], x.min())
        self.assertAlmostEqual(par[("Birnbaum-Saunders (fatigue life)", "shape")], st.fatiguelife.fit(x, floc=0)[0], places=4)
        y = np.cumsum(RNG.normal(0.5, 1, 300))
        X = {"kind": "xy", "rows": 300, "excluded": [], "rowTitles": [], "sets": [{"title": "Y", "entry": "rep", "reps": 1}], "cols": [list(range(300)), list(y)]}
        r = A.run("timeseries", X, [0], {"view": "arima", "order": "0,1,0", "drift": True})
        p_ = [t_ for t_ in r["tabs"][0]["tables"] if t_["title"] == "Parameters"][0]
        drift = [val[1] for c, val in zip(p_["rows"], p_["values"]) if c[0] == "drift"][0]
        self.assertAlmostEqual(drift, np.mean(np.diff(y)), delta=1e-3)  # a random walk's drift: the mean step


if __name__ == "__main__":
    unittest.main()
