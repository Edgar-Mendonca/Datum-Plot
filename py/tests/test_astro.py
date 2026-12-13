"""Astronomy (0.5.8, K7): the weighted, floating-mean Lomb-Scargle power and Baluev's false-alarm probability equal
astropy's LombScargle (values computed with astropy 8.0 and written here), the period of a known sinusoid is found
within its standard error, and the guided task reads times, magnitudes, errors and quality flags by their headings.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import tempfile
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402
from datum import astro, workflows as W  # noqa: E402

T = np.array([0.3, 1.1, 1.9, 2.4, 3.7, 4.2, 5.9, 6.3, 7.8, 8.1, 9.6, 10.4, 11.2, 12.9, 13.3, 14.8, 15.1, 16.7, 17.5, 18.2])
Y = 10 + 0.5 * np.sin(2 * np.pi * T / 3.3) + 0.05 * np.cos(7 * T)
DY = 0.05 + 0.01 * (np.arange(20) % 3)


class LombScargle(unittest.TestCase):
    def test_power_and_false_alarm_equal_astropy(self):
        p = astro.power(T, Y, DY, np.array([0.1, 0.25, 0.3, 0.303, 0.5, 1.0]))
        np.testing.assert_allclose(p, [0.09842987, 0.33582768, 0.97266631, 0.98879862, 0.05047794, 0.04175185], rtol=1e-6)
        self.assertAlmostEqual(astro.fap(0.5, 2.0, T, DY), 0.28270732398701315, places=10)
        self.assertAlmostEqual(astro.fap(0.3, 2.0, T, None), 0.9768822097290626, places=10)

    def test_period_of_a_noisy_sinusoid(self):
        warnings.simplefilter("ignore")
        rng = np.random.default_rng(5)
        t = np.sort(rng.uniform(2459000, 2459060, 150))
        e = rng.uniform(0.02, 0.06, 150)
        y = 12 + 0.3 * np.sin(2 * np.pi * t / 2.7183 + 0.4) + rng.normal(0, e)
        tab = {"kind": "xy", "rows": 150, "excluded": [], "xTitle": "BJD", "sets": [{"title": "V", "entry": "msn", "reps": 3}], "cols": [list(t), list(y), list(e), [None] * 150]}
        r = A.run("lightcurve", tab, [], {"unit": "mag"})
        rows = {x[0]: x for x in r["tabs"][0]["tables"][0]["rows"]}
        P, sP = float(rows["Period"][1]), float(rows["Period"][2])
        self.assertLess(abs(P - 2.7183), 3 * sP)
        self.assertAlmostEqual(float(rows["Semi-amplitude"][1]), 0.3, delta=0.02)
        self.assertLess(float(rows["False-alarm probability"][1]), 1e-50)
        self.assertEqual(len(r["plots"]), 3)
        noise = dict(tab, cols=[list(t), list(12 + rng.normal(0, 0.05, 150)), list(e), [None] * 150])
        self.assertFalse(A.run("lightcurve", noise, [], {"unit": "mag"})["checks"][0][0])  # no period: not significant

    def test_files_by_their_headings_and_flags(self):
        rng = np.random.default_rng(3)
        t = np.sort(rng.uniform(2459000, 2459040, 200))
        e = rng.uniform(0.01, 0.03, 200)
        m = 11 + 0.2 * np.sin(2 * np.pi * t / 0.83125) + rng.normal(0, e)
        q = (np.arange(200) % 20 == 0).astype(int)
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "RR Star.csv"), "w") as fh:
                fh.write("BJD_TDB,V (mag),e_V,Quality\n" + "".join(f"{a},{b},{c},{k}\n" for a, b, c, k in zip(t, m, e, q)))
            with open(os.path.join(d, "bad.csv"), "w") as fh:
                fh.write("x,y\n1,2\n")
            r = W.run("light", [os.path.join(d, x) for x in ("RR Star.csv", "bad.csv")], {})
        st = {x[0]: x for x in r["status"]}
        self.assertIn("10 flagged rows left out (Quality ≠ 0)", st["RR Star"][3])
        self.assertEqual(st["bad"][2], "skipped")
        tab, pl = r["tables"][0], r["plan"][0]
        self.assertEqual((tab["rows"], tab["sets"][0]["entry"], pl["options"]["unit"], pl["graph"]), (190, "msn", "mag", {"y": {"reverse": True}}))
        rows = {x[0]: x for x in A.run(pl["analysis"], tab, [], pl["options"])["tabs"][0]["tables"][0]["rows"]}
        self.assertLess(abs(float(rows["Period"][1]) - 0.83125), 3 * float(rows["Period"][2]))


if __name__ == "__main__":
    unittest.main()
