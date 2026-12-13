"""0.5.12 (B56): time series against R. arima(lh, order = c(1, 0, 0)): ar1 0.5739 (s.e. 0.1161), intercept 2.4133
(0.1466), sigma^2 0.1975, log likelihood -29.38, aic 64.76; predict(arima(lh, order = c(3, 0, 0)), n.ahead = 5):
2.460173 2.270829 2.198597 2.260696 2.346933; acf(lh): 0.576 at lag 1. A seasonal series' decomposition finds its
season. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402

LH = [2.4, 2.4, 2.4, 2.2, 2.1, 1.5, 2.3, 2.3, 2.5, 2.0, 1.9, 1.7, 2.2, 1.8, 3.2, 3.2, 2.7, 2.2, 2.2, 1.9, 1.9, 1.8, 2.7, 3.0,
      2.3, 2.0, 2.0, 2.9, 2.9, 2.7, 2.7, 2.3, 2.6, 2.4, 1.8, 1.7, 1.5, 1.4, 2.1, 3.3, 3.5, 3.5, 3.1, 2.6, 2.1, 3.4, 3.0, 2.9]


def xy(y):
    return {"kind": "xy", "rows": len(y), "excluded": [], "rowTitles": [], "sets": [{"title": "lh", "entry": "rep", "reps": 1}], "cols": [list(range(1, len(y) + 1)), list(y)]}


class TimeSeries(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_arima_equals_r(self):
        r = A.run("timeseries", xy(LH), [], {"view": "arima", "order": "1,0,0", "ahead": 3})
        fit = {x[0]: x[1] for x in r["tabs"][0]["tables"][0]["rows"]}
        par = {x[0]: x for x in r["tabs"][0]["tables"][1]["rows"]}
        self.assertAlmostEqual(float(par["ar.L1"][1]), 0.5739, delta=1e-4)
        self.assertAlmostEqual(float(par["ar.L1"][2]), 0.1161, delta=3e-4)
        self.assertAlmostEqual(float(par["const"][1]), 2.4133, delta=1e-4)
        self.assertAlmostEqual(float(par["const"][2]), 0.1466, delta=3e-4)
        self.assertAlmostEqual(float(fit["Log likelihood"]), -29.38, delta=0.01)
        self.assertAlmostEqual(float(fit["AIC"]), 64.76, delta=0.01)
        self.assertEqual(len(r["curves"][0]["x"]), 4)  # the last value and three forecasts, with their band
        f = A.run("timeseries", xy(LH), [], {"view": "arima", "order": "3,0,0", "ahead": 5})["tabs"][0]["tables"][2]["rows"]
        np.testing.assert_allclose([float(x[1]) for x in f], [2.460173, 2.270829, 2.198597, 2.260696, 2.346933], atol=1e-4)
        auto = A.run("timeseries", xy(LH), [], {"view": "arima"})
        self.assertIn("chosen by AICc", auto["tabs"][0]["tables"][0]["rows"][0][1])

    def test_acf_and_ljung_box(self):
        r = A.run("timeseries", xy(LH), [], {"view": "acf", "lags": 10})
        self.assertAlmostEqual(float(r["tabs"][0]["tables"][0]["rows"][0][1]), 0.576, delta=5e-4)
        self.assertIn("autocorrelation at lag 1", r["answer"])

    def test_decomposition_and_uneven_times(self):
        rng = np.random.default_rng(1)
        x = np.arange(96)
        y = 10 + 0.1 * x + 3 * np.sin(2 * np.pi * x / 12) + rng.normal(0, 0.5, 96)
        r = A.run("timeseries", xy(y), [], {"view": "decompose", "season": 12})
        eff = [float(v[1]) for v in r["tabs"][0]["tables"][1]["rows"]]
        self.assertEqual(int(np.argmin(eff)), 9)  # the sine is lowest at x = 9: step 10 of 12
        self.assertAlmostEqual(eff[3], 3, delta=0.5)  # and 3 at step 4
        self.assertGreater(float(r["tabs"][0]["tables"][0]["rows"][3][1]), 0.9)  # a strong season
        bad = xy(LH[:10])
        bad["cols"][0] = [1, 2, 3, 5, 6, 7, 8, 9, 10, 11]
        with self.assertRaises(ValueError):
            A.run("timeseries", bad, [], {"view": "acf"})


if __name__ == "__main__":
    unittest.main()
