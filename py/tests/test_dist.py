"""0.4.71 (B50): distribution fitting against R's MASS::fitdistr (estimates, standard errors, log-likelihood), ks.test's D
and the Anderson-Darling A² of the fitted CDF; partial correlation against R's lm residuals. Reference values were
computed in R outside the app; the data are made up."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, dist  # noqa: E402

X = np.array([12.3, 15.1, 9.8, 22.4, 18.7, 11.2, 14.9, 30.5, 16.3, 13.8, 19.9, 8.7, 25.1, 17.4, 12.9, 21.6, 10.4, 15.8, 27.3, 14.2])
# R 4: fitdistr(x, d) estimate, sd, loglik; ks.test(x, cdf)$statistic; A² = −n − Σ(2i−1)(ln F + ln(1 − F reversed))/n
R = {"normal": ([16.915, 5.8328616], [1.30427, 0.922256], -63.648925, 0.14198551, 0.40998819),
     "lognormal": ([2.7710171, 0.33700762], [0.0753572, 0.0532856], -62.046118, 0.076163433, 0.12151952),
     "weibull": ([3.0841064, 18.940719], [0.514782, 1.45695], -63.39938, 0.13294063, 0.35221805),
     "gamma": ([8.9072324, 0.52658786], [2.7655, 0.168186], -62.304482, 0.099019799, 0.17723506),
     "exponential": ([0.059119125], [0.0132194], -76.564016, 0.40210277, 4.1168844),
     "logistic": ([16.35439, 3.3369629], [1.30753, 0.621421], -63.891258, 0.10407469, 0.33671835)}


class Distributions(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_fits_as_r(self):
        for d, (est, se, ll, D, A2) in R.items():
            f = dist.fit_one(d, X, 0, None)
            tol = 2e-5 if d in ("weibull", "gamma") else 1e-6  # numerical optimum: R and SciPy stop a little apart
            np.testing.assert_allclose(f["p"], est, rtol=tol, err_msg=d)
            np.testing.assert_allclose(f["se"], se, rtol=1e-3, err_msg=d)
            self.assertAlmostEqual(f["ll"], ll, places=5, msg=d)
            self.assertAlmostEqual(f["D"], D, delta=2e-6, msg=d)
            self.assertAlmostEqual(f["A2"], A2, delta=1e-5, msg=d)

    def test_report_ranks_by_aic_and_rejects_a_bad_fit(self):
        t = {"name": "S", "kind": "column", "rows": 20, "rowTitles": [], "excluded": [], "sets": [{"title": "Strength", "entry": "rep", "reps": 1}], "cols": [[None] * 20, X.tolist()]}
        r = A.run("distfit", t, [], {"mc": 99})
        rows = r["tabs"][0]["tables"][0]["rows"]
        self.assertEqual(rows[0][1], "Log-normal")  # lowest AIC (−62.05 → 128.09)
        self.assertEqual(rows[0][5], "0")
        self.assertEqual(rows[-1][1], "Exponential")
        self.assertIn("P = 0.0100", rows[-1][7])  # Anderson-Darling: none of 99 refits as far off
        self.assertEqual(len(r["plots"]), 2)
        neg = {**t, "cols": [[None] * 20, (X - 20).tolist()]}
        r = A.run("distfit", neg, [], {"mc": 0})
        self.assertEqual({row[1] for row in r["tabs"][0]["tables"][0]["rows"]}, {"Normal", "Logistic", "Gumbel (largest)"})  # the others need values above 0
        self.assertIn("needs values above 0", r["checks"][-1][1])


class PartialCorrelation(unittest.TestCase):
    def test_as_r(self):
        A.more_kinds()
        a = [4.1, 5.3, 6.2, 5.9, 7.4, 8.1, 6.6, 9.0, 7.7, 8.8, 5.0, 6.9]
        b = [2.2, 2.9, 3.1, 3.6, 3.9, 4.8, 3.3, 5.1, 4.2, 4.9, 2.6, 4.0]
        c1 = [20, 24, 27, 26, 31, 35, 29, 38, 33, 36, 22, 30]
        c2 = [1.1, 0.9, 1.4, 1.2, 1.0, 1.6, 1.3, 1.5, 0.8, 1.7, 1.2, 1.1]
        t = {"name": "M", "kind": "multi", "rows": 12, "rowTitles": [], "excluded": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in ("A", "B", "C1", "C2")],
             "cols": [[None] * 12, a, b, c1, c2]}
        # R: cor(resid(lm(a ~ c1 + c2)), resid(lm(b ~ c1 + c2))) = 0.0377199648, P (t, 8 df) = 0.9176048751
        row = A.run("correlation", t, [], {"control": "3, 4", "bayes": False})["tabs"][0]["tables"][-1]["rows"]
        self.assertEqual(row, [["A vs B", "0.03772", "P = 0.9176", "12"]])
        # one control: 0.0490200651, P (9 df) = 0.8861904011
        self.assertEqual(A.run("correlation", t, [], {"control": "3", "bayes": False})["tabs"][0]["tables"][-1]["rows"][0][1:3], ["0.04902", "P = 0.8862"])


if __name__ == "__main__":
    unittest.main()
