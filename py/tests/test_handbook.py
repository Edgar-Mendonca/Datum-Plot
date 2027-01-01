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


if __name__ == "__main__":
    unittest.main()
