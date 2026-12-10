"""0.4.65 (B48): fitting several peaks at once, against NIST StRD Gauss3 (two strongly blended Gaussians on a decaying
exponential baseline; certified values, Rust 1996) and against peaks of each shape built with known parameters."""
import math
import unittest

import numpy as np

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, graph, signal  # noqa: E402

# NIST StRD Gauss3: y at x = 1, 2, ..., 250
G3 = np.array("""
    97.58776 97.76344 96.56705 92.52037 91.15097 95.21728 90.21355 89.29235 91.51479 89.60965 86.56187 85.55315
    87.13053 85.67938 80.04849 82.18922 87.24078 80.79401 81.28564 81.56932 79.22703 79.43259 77.90174 76.75438
    77.17338 74.27296 73.11830 73.84732 72.47746 71.92128 66.91962 67.93554 69.55841 69.06592 66.53371 63.87094
    69.70526 63.59295 63.35509 59.99747 62.64843 65.77345 59.10141 56.57750 61.15313 54.30767 62.83535 56.52957
    56.98427 58.11459 58.69576 58.23322 54.90490 57.91442 56.96629 51.13831 49.27123 52.92668 54.47693 51.81710
    51.05401 52.51731 51.83710 54.48196 49.05859 50.52315 50.32755 46.44419 50.89281 52.13203 49.78741 49.01637
    54.18198 53.17456 53.20827 57.43459 51.95282 54.20282 57.46687 53.60268 58.86728 57.66652 63.71034 65.24244
    65.10878 69.96313 68.85475 73.32574 76.21241 78.06311 75.37701 87.54449 89.50588 95.82098 97.48390 100.86070
    102.48510 105.7311 111.3489 111.0305 110.1920 118.3581 118.8086 122.4249 124.0953 125.9337 127.8533 131.0361
    133.3343 135.1278 131.7113 131.9151 132.1107 127.6898 133.2148 128.2296 133.5902 127.2539 128.3482 124.8694
    124.6031 117.0648 118.1966 119.5408 114.7946 114.2780 120.3484 114.8647 111.6514 110.1826 108.4461 109.0571
    106.5308 109.4691 106.8709 107.3192 106.9000 109.6526 107.1602 108.2509 104.96310 109.3601 107.6696 99.77286
    104.96440 106.1376 106.5816 100.12860 101.66910 96.44254 97.34169 96.97412 90.73460 93.37949 82.12331 83.01657
    78.87360 74.86971 72.79341 65.14744 67.02127 60.16136 57.13996 54.05769 50.42265 47.82430 42.85748 42.45495
    38.30808 36.95794 33.94543 34.19017 31.66097 23.56172 29.61143 23.88765 22.49812 24.86901 17.29481 18.09291
    15.34813 14.77997 13.87832 12.88891 16.20763 16.29024 15.29712 14.97839 12.11330 14.24168 12.53824 15.19818
    11.70478 15.83745 10.035850 9.307574 12.86800 8.571671 11.60415 12.42772 11.23627 11.13198 7.761117 6.758250
    14.23375 10.63876 8.893581 11.55398 11.57221 11.58347 9.724857 11.43854 11.22636 10.170150 12.50765 6.200494
    9.018902 10.80557 13.09591 3.914033 9.567723 8.038338 10.230960 9.367358 7.695937 6.118552 8.793192 7.796682
    12.45064 10.61601 6.001000 6.765096 8.764652 4.586417 8.390782 7.209201 10.012090 7.327461 6.525136 2.840065
    10.323710 4.790035 8.376431 6.263980 2.705892 8.362109 8.983507 3.362469 1.182678 4.875312
""".split(), float)
X3 = np.arange(1.0, 251.0)
# certified: y = b1*exp(-b2*x) + b3*exp(-(x-b4)**2/b5**2) + b6*exp(-(x-b7)**2/b8**2)
B = [9.8940368970E+01, 1.0945879335E-02, 1.0069553078E+02, 1.1163619459E+02, 2.3300500029E+01, 7.3705031418E+01, 1.4776164251E+02, 1.9668221230E+01]
SE = [5.3005192833E-01, 1.2554058911E-04, 8.1256587317E-01, 3.5317859757E-01, 3.6584783023E-01, 1.2091239082E+00, 4.0488183351E-01, 3.7806634336E-01]


def table(x, *ys):
    return {"kind": "xy", "rows": len(x), "sets": [{"title": f"S{i}", "entry": "rep", "reps": 1} for i in range(len(ys))], "excluded": [],
            "cols": [list(map(float, x))] + [list(map(float, y)) for y in ys], "rowTitles": [], "xTitle": "X"}


class Gauss3(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_certified_values(self):
        for o in ({"centres": "110, 140"}, {"find": "deriv"}):  # centres typed in, or found as dips of the second derivative
            b = signal.baseline(X3, G3, "line")
            found = [(110.0, 90.0, 40.0, 0.0), (140.0, 70.0, 35.0, 0.0)] if "centres" in o else [(c, h, w, 0.0) for c, h, w in signal.by_derivative(X3, G3 - b, 0.1)]
            self.assertEqual(len(found), 2, o)
            r = signal.fit_peaks(X3, G3, b, 1.0, found, {}, "gauss", "exp")
            P = r["result"].params
            got = [P["b_amplitude"].value, 1 / P["b_decay"].value, P["p1_height"].value, P["p1_center"].value, P["p1_sigma"].value * math.sqrt(2),
                   P["p2_height"].value, P["p2_center"].value, P["p2_sigma"].value * math.sqrt(2)]
            np.testing.assert_allclose(got, B, rtol=2e-7, err_msg=str(o))
            np.testing.assert_allclose([P["p1_center"].stderr, P["p2_center"].stderr, P["p1_amplitude"].stderr / P["p1_amplitude"].value],
                                       [SE[3], SE[6], math.hypot(SE[2] / B[2], SE[4] / B[4])], rtol=0.3)  # the area's SE: correlated, so only near
            np.testing.assert_allclose(P["p1_center"].stderr, SE[3], rtol=1e-4)
            np.testing.assert_allclose(r["fwhm"], [2 * math.sqrt(math.log(2)) * B[4], 2 * math.sqrt(math.log(2)) * B[7]], rtol=5e-7)
            np.testing.assert_allclose(r["areas"], [B[2] * B[4] * math.sqrt(math.pi), B[5] * B[7] * math.sqrt(math.pi)], rtol=1e-6)

    def test_the_report(self):
        r = A.run("peaks", table(X3, G3), [0], {"baseline": "line", "fit": "gauss", "fitBase": "exp", "find": "deriv"})
        fit = r["tabs"][0]["tables"][1]["rows"]
        self.assertEqual([f[3] for f in fit], ["111.64 ± 0.353", "147.76 ± 0.405"])
        self.assertEqual([f[7] for f in fit], ["61.8", "38.2"])  # % of area
        self.assertEqual(r["tabs"][0]["tables"][2]["rows"][0][3:7], ["250", "8", "an exponential, fitted with the peaks", "yes"])
        self.assertEqual(sum(1 for c in r["curves"] if c.get("dot")), 2)  # each peak drawn, then the sum
        self.assertIn("<svg", graph.render(table(X3, G3), {"overlays": [1]}, [{"id": 1, "kind": "peaks", "sets": [0], "options": {"fit": "gauss", "fitBase": "exp", "find": "deriv"}}])["svg"])


class Shapes(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_each_shape_recovers_its_peaks(self):
        from lmfit import models as M
        x = np.linspace(0, 100, 1001)
        for shape, cls, kw in (("lorentz", M.LorentzianModel, {}), ("voigt", M.VoigtModel, {}), ("pvoigt", M.PseudoVoigtModel, {"fraction": 0.4}),
                               ("emg", M.ExponentialGaussianModel, {"gamma": 0.3}), ("pearson7", M.Pearson7Model, {"expon": 2.0}),
                               ("skewgauss", M.SkewedGaussianModel, {"gamma": 1.5}), ("lognormal", M.LognormalModel, {})):
            if shape == "lognormal":
                p1, p2 = dict(center=math.log(30), sigma=0.08, amplitude=300), dict(center=math.log(60), sigma=0.06, amplitude=200)
            else:
                p1, p2 = dict(center=30, sigma=3, amplitude=300, **kw), dict(center=60, sigma=4, amplitude=200, **kw)
            y = 2 + cls().eval(x=x, **p1) + cls().eval(x=x, **p2)
            r = A.run("peaks", table(x, y), [0], {"baseline": "line", "fit": shape, "fitBase": "line"})
            fit = r["tabs"][0]["tables"][1]["rows"]
            self.assertEqual(len(fit), 2, shape)
            self.assertAlmostEqual(float(fit[0][6].split(" ±")[0]), 300, delta=3, msg=shape)
            self.assertAlmostEqual(float(fit[1][6].split(" ±")[0]), 200, delta=3, msg=shape)
            self.assertGreater(float(r["tabs"][0]["tables"][2]["rows"][0][1]), 0.9999, shape)

    def test_mixed_shapes_same_width_fixed_and_limited(self):
        from lmfit import models as M
        x = np.linspace(0, 100, 801)
        y = M.GaussianModel().eval(x=x, center=40, sigma=5, amplitude=100) + M.LorentzianModel().eval(x=x, center=55, sigma=5, amplitude=80)
        r = A.run("peaks", table(x, y), [0], {"baseline": "none", "fit": "gauss", "shapes": "gauss, lorentz", "centres": "40, 55"})
        fit = r["tabs"][0]["tables"][1]["rows"]
        self.assertEqual([f[2] for f in fit], ["Gaussian", "Lorentzian"])
        self.assertEqual([f[6].split(" ±")[0] for f in fit], ["100", "80"])
        y = M.GaussianModel().eval(x=x, center=40, sigma=4, amplitude=100) + M.GaussianModel().eval(x=x, center=60, sigma=4, amplitude=50)
        r = A.run("peaks", table(x, y), [0], {"baseline": "none", "fit": "gauss", "sameWidth": True, "fixed": {"p2_center": 61}, "upper": {"p1_amplitude": 90}})
        P = r["tabs"][0]["tables"][2]["rows"][0]
        self.assertEqual(P[4], "4")  # 2 centres + 2 areas; one width shared, one centre fixed: 6 − 1 − 1
        fit = r["tabs"][0]["tables"][1]["rows"]
        self.assertEqual(fit[1][3].split(" ±")[0], "61")
        self.assertLessEqual(float(fit[0][6].split(" ±")[0]), 90)
        self.assertEqual(fit[0][5], fit[1][5])  # the same FWHM


if __name__ == "__main__":
    unittest.main()
