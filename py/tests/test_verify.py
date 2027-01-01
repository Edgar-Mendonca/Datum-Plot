"""0.7.0 (J4): Help › Verification, the NIST Statistical Reference Datasets run through the app's own analyses. The gate
before every release: every case agrees with its certified values, except the two fits whose first NIST start is
out of reach, and those must say so themselves (no wrong answer given silently)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import verify  # noqa: E402

FLAGGED = {"MGH09 (start 1)", "BoxBOD (start 1)"}


class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = verify.run()

    def test_every_case_agrees(self):
        bad = {c["name"]: [(v["label"], v["digits"], v["need"]) for v in c["values"] if not v["pass"]] or c["error"] for c in self.r["cases"] if not c["pass"] and c["name"] not in FLAGGED}
        self.assertEqual(bad, {})
        self.assertEqual(self.r["total"], 110)
        self.assertEqual(len({c["group"] for c in self.r["cases"]}), 7)

    def test_out_of_reach_fits_say_so(self):
        for c in self.r["cases"]:
            if c["name"] in FLAGGED:
                self.assertTrue(c["pass"] or c["flagged"], c["name"])
        self.assertEqual(self.r["failed"], 0)

    def test_file_names_differ_on_windows(self):
        names = [f.lower() for f in os.listdir(verify.HERE)]
        self.assertEqual(len(names), len(set(names)), "two data files differ only by case")

    def test_scoring(self):
        self.assertEqual(verify.lre(1.0, "1.00000000000000", 15), 15.0)
        self.assertAlmostEqual(verify.lre(1.001, "1", 15), 3.0, places=6)
        self.assertEqual(verify.digits("0.429796848199937E-03"), 15)
        self.assertEqual(verify.digits("2.3894212918E+02"), 11)
        self.assertEqual(verify.digits("1 (exact)"), 15)
        self.assertEqual(verify.lre(None, "1", 15), 0.0)
        self.assertIn("108 of 110", verify.report_text(self.r, "0.7.0"))


if __name__ == "__main__":
    unittest.main()


class BayesMean(unittest.TestCase):
    """0.7.2: the exact posterior of a normal mean and SD (prior ∝ 1/σ), by hand and against a long simulation."""

    def test_posterior(self):
        import numpy as np
        from scipy import stats as st
        from datum import analysis
        v = [4.1, 5.0, 5.9, 4.4, 6.2, 5.5, 4.8]
        p = analysis.bayes_mean(v)
        n, m, s = 7, float(np.mean(v)), float(np.std(v, ddof=1))
        self.assertAlmostEqual(p[0], m, places=12)
        self.assertAlmostEqual(p[2], m + s / n ** 0.5 * st.t.ppf(0.025, 6), places=12)  # = the 95% t CI
        self.assertAlmostEqual(p[1], s / n ** 0.5 * (6 / 4) ** 0.5, places=12)
        rng = np.random.default_rng(3)
        sig = s * np.sqrt(6 / rng.chisquare(6, 400000))  # σ² ~ (n − 1)s²/χ²(n − 1)
        self.assertAlmostEqual(p[5], sig.mean(), delta=0.003)
        self.assertAlmostEqual(p[6], sig.std(), delta=0.003)
        self.assertAlmostEqual(p[8], np.median(sig), delta=0.003)
        self.assertIsNone(analysis.bayes_mean([1.0]))
        self.assertIsNone(analysis.bayes_mean([1, 2, 3])[1])  # n = 3: no posterior SD
