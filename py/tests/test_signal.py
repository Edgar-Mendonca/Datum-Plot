"""Peaks and signals (B24, B25) against values known by construction: Gaussian peaks on a sloping
baseline (position, FWHM = 2.3548 σ, area = A) and sine waves (frequency, filtering).
Run: python -m unittest discover -s py/tests"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, graph  # noqa: E402


def xy(x, *ys):
    return {"name": "T", "kind": "xy", "rows": len(x), "sets": [{"title": f"S{i}", "entry": "rep", "reps": 1} for i in range(len(ys))],
            "cols": [list(map(float, x))] + [list(map(float, y)) for y in ys], "excluded": [], "xTitle": "Time", "yTitle": "Y"}


def gauss(x, a, c, s):
    return a / (s * math.sqrt(2 * math.pi)) * np.exp(-((x - c) ** 2) / (2 * s * s))


X = np.linspace(0, 100, 801)
Y = 2 + 0.01 * X + gauss(X, 30, 30, 2.5) + gauss(X, 50, 65, 4)


class Peaks(unittest.TestCase):
    def test_two_gaussians_on_a_sloping_baseline(self):
        r = A.run("peaks", xy(X, Y), [], {"baseline": "line"})
        rows = r["tabs"][0]["tables"][0]["rows"]
        self.assertEqual([row[2] for row in rows], ["30", "65"])
        self.assertAlmostEqual(float(rows[0][5]), 2.3548 * 2.5, 1)
        self.assertAlmostEqual(float(rows[1][6]), 50, delta=1.0)  # area to the baseline meeting points: nearly all of A
        self.assertIn("2 peaks", r["answer"])

    def test_gaussian_fit_recovers_the_parameters(self):
        r = A.run("peaks", xy(X, Y), [], {"baseline": "line", "fit": "gauss"})
        f = r["tabs"][0]["tables"][1]["rows"]
        self.assertEqual([row[3].split(" ±")[0] for row in f], ["30", "65"])  # 0.4.65: Shape, then Centre
        self.assertAlmostEqual(float(f[0][5]), 2.3548 * 2.5, 3)
        self.assertAlmostEqual(float(f[1][6].split(" ±")[0]), 50, 2)
        self.assertEqual(r["tabs"][0]["tables"][2]["rows"][0][1], "1")  # R², now in Goodness of fit
        self.assertIn("<svg", graph.render(xy(X, Y), {}, [{"kind": "peaks", "options": {"fit": "gauss"}}])["svg"])

    def test_dips_and_the_polynomial_baseline(self):
        r = A.run("peaks", xy(X, 5 + 0.0004 * (X - 50) ** 2 - gauss(X, 40, 50, 3)), [], {"baseline": "poly", "direction": "down"})
        rows = r["tabs"][0]["tables"][0]["rows"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][2], "50")
        self.assertAlmostEqual(float(rows[0][6]), -40, delta=1.5)


T = np.arange(0, 2, 0.005)  # 200 per second
S = np.sin(2 * math.pi * 5 * T) + 0.3 * np.sin(2 * math.pi * 40 * T)


class Signals(unittest.TestCase):
    def test_spectrum_finds_both_frequencies(self):
        r = A.run("signal", xy(T, S), [], {"op": "fft"})
        self.assertIn("strongest frequency is 5 per Time", r["answer"])
        tb = r["table"]
        f, a = np.array(tb["cols"][0]), np.array(tb["cols"][1])
        self.assertAlmostEqual(a[np.argmin(abs(f - 40))], 0.3, 2)
        self.assertAlmostEqual(a[np.argmin(abs(f - 5))], 1.0, 2)

    def test_low_pass_removes_the_fast_wave(self):
        r = A.run("signal", xy(T, S), [], {"op": "lowpass", "high": 15})
        yf = np.array(r["table"]["cols"][1])
        mid = slice(40, 360)
        self.assertLess(np.max(np.abs(yf[mid] - np.sin(2 * math.pi * 5 * T[mid]))), 0.02)
        self.assertTrue(r["curves"])
        with self.assertRaises(ValueError):
            A.run("signal", xy(T, S), [], {"op": "lowpass", "high": 150})

    def test_high_pass_and_resample(self):
        yf = np.array(A.run("signal", xy(T, S), [], {"op": "highpass", "low": 20})["table"]["cols"][1])
        self.assertLess(np.max(np.abs(yf[40:360] - 0.3 * np.sin(2 * math.pi * 40 * T[40:360]))), 0.03)
        r = A.run("signal", xy([0, 1, 3, 6, 10, 15, 21, 28, 36], [0, 1, 3, 6, 10, 15, 21, 28, 36]), [], {"op": "resample", "n": 5})
        self.assertEqual(r["table"]["cols"][0], [0, 9, 18, 27, 36])
        self.assertEqual(r["table"]["cols"][1], [0, 9, 18, 27, 36])


class Region(unittest.TestCase):
    def test_statistics_area_slope_and_peak_of_part_of_a_curve(self):
        from datum import region
        x = np.arange(0, 11, 1.0)
        r = region.region(xy(x, 2 * x + 1, 10 - x), 2, 6)
        a, b = r["rows"]
        self.assertEqual((a[1], a[2], a[5], a[6], a[7]), ("5", "9", "36", "2 (R² 1)", "13 at 6"))  # mean of 5..13; area ∫2..6 (2x+1) = 36
        self.assertEqual((b[2], b[5], b[7]), ("6", "24", "8 at 2"))
        self.assertEqual(region.region(xy(x, 2 * x + 1), 6, 2, 0, 10)["rows"][0][1], "3")  # a box: Y limits too (5, 7 and 9 lie inside)

    def test_region_kept_on_the_graph(self):
        """0.4.66 (E12): the region's tabs, worked out between two X values: integrate, quick fit, quick peaks, FFT."""
        from datum import region
        x = np.arange(0, 10.01, 0.5)
        r = region.gadget(xy(x, 2 * x + 1), 2, 6, mode="integrate")
        self.assertEqual(r["rows"][0][3:6], ["36", "0", "9"])  # ∫2..6 (2x+1) = 36; a straight line: nothing above its chord; mean 36 ÷ 4
        r = region.gadget(xy(x, 2 * x + 1), 2, 6, mode="fit")
        self.assertEqual([row[1:3] for row in r["rows"][:2]], [["Slope", "2"], ["Y-intercept", "1"]])
        self.assertEqual(len(r["curves"]), 1)
        r = region.gadget(xy(x, 5 * np.exp(-0.3 * x) + 1), 1, 9, mode="fit", model="exp_decay")
        self.assertIn("0.3", [row[2] for row in r["rows"]])
        p = region.gadget(xy(X, Y), 20, 50, mode="peaks")
        self.assertEqual([row[2] for row in p["rows"]], ["30"])  # only the peak inside 20–50
        self.assertEqual(p["marks"][0][3], "1")
        f = region.gadget(xy(T, S), 0.5, 1.4975, mode="fft")  # 200 samples: one second
        self.assertEqual(f["rows"][0][2], "5")  # 5 per second, from one second of the signal
        self.assertEqual(region.gadget(xy(x, 2 * x + 1), 2, 6)["rows"][0][2], "9")  # statistics, as before


class MoreSignals(unittest.TestCase):
    """0.4.67 (B49): signals built with known answers."""

    def setUp(self):
        A.more_kinds()

    def row(self, *ys, **o):
        return A.run("signal", xy(T, *ys), [], o)["tabs"][0]["tables"][0]["rows"]

    def test_envelope_of_a_modulated_wave(self):
        r = self.row((1 + 0.5 * np.sin(2 * math.pi * T)) * np.sin(2 * math.pi * 20 * T), op="envelope")
        self.assertEqual(r[0][1:], ["1", "1.5", "20"])  # median half-swing 1, largest 1.5, carrier 20 per second

    def test_correlation_lag_and_period(self):
        a, b = np.sin(2 * math.pi * 3 * T), np.sin(2 * math.pi * 3 * (T - 0.05))
        self.assertAlmostEqual(float(self.row(a, b, op="xcorr")[0][2]), 0.05, delta=0.005)  # within a sample step: the second follows the first by 0.05
        self.assertAlmostEqual(float(self.row(a, op="xcorr")[0][2]), 1 / 3, delta=0.005)  # one data set: it repeats every 1/3 second
        self.assertAlmostEqual(float(self.row(a, -a, op="xcorr")[0][3]), 1, delta=0.01)  # turned over: matched half a period later

    def test_convolution_then_deconvolution(self):
        x = np.arange(0, 100, 0.1)
        y = np.exp(-((x - 40) / 1) ** 2) + np.exp(-((x - 45) / 1) ** 2)
        c = np.array(A.run("signal", xy(x, y), [], {"op": "convolve", "width": 5})["table"]["cols"][1], float)
        self.assertAlmostEqual(np.trapezoid(c, x), np.trapezoid(y, x), 6)  # broadened, the area kept
        self.assertLess(c.max(), 0.4)
        d = np.array(A.run("signal", xy(x, c), [], {"op": "deconvolve", "width": 5, "noise": 0.001})["table"]["cols"][1], float)
        self.assertGreater(np.corrcoef(d, y)[0, 1], 0.97)  # the two peaks come back
        self.assertGreater(d.max(), 0.8)

    def test_psd_signal_to_noise_rise_fall_and_decimation(self):
        rng = np.random.default_rng(3)
        p = self.row(np.sin(2 * math.pi * 20 * T) + rng.normal(0, 0.1, len(T)), op="psd", window=128)[0]
        self.assertAlmostEqual(float(p[1]), 20, delta=1.6)  # within one frequency step (200 / 128)
        self.assertAlmostEqual(float(p[3]), float(p[4]), delta=0.01 * float(p[4]))  # Parseval: the area under the density is about the variance
        x = np.arange(0, 100, 0.1)
        s = A.run("signal", xy(x, 0.5 * rng.normal(size=len(x)) + 10 * np.exp(-((x - 50) / 3) ** 2)), [], {"op": "snr"})["tabs"][0]["tables"][0]["rows"][0]
        self.assertAlmostEqual(float(s[2]), 0.5, delta=0.05)
        step = np.clip((T - 0.5) / 0.1, 0, 1) - np.clip((T - 1.2) / 0.2, 0, 1)  # 10–90 %: 0.08 up, 0.16 down
        r = self.row(step, op="risefall")[0]
        self.assertAlmostEqual(float(r[3]), 0.08, delta=0.002)
        self.assertAlmostEqual(float(r[5]), 0.16, delta=0.003)
        self.assertIn("400 points → 100", A.run("signal", xy(T, S), [], {"op": "decimate", "q": 4})["answer"])

    def test_median_filter_removes_a_spike(self):
        step = (T >= 1).astype(float)
        spike = step + (np.abs(T - 0.5) < 1e-9) * 5
        r = A.run("smooth", xy(T, spike), [], {"method": "median", "window": 5})
        np.testing.assert_allclose(r["curves"][0]["y"], step)  # the spike gone, the step as sharp
