"""0.6.40: numbers an independent review of 0.6.39 found wrong (made-up data): the FFT's Nyquist amplitude (DP-031),
study replay passing a trimmed or empty study (DP-001), DSC enthalpy units (DP-003), entered SD and N (DP-005),
infinity in the large-table path (DP-004) and TGA labels without percent (DP-002)."""
import json
import os
import sys
import tempfile
import unittest
import warnings
import zipfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import analysis, graph, stats, study  # noqa: E402
from datum.signal import spectrum  # noqa: E402
from datum.thermal import enthalpy_unit  # noqa: E402

from test_study import P  # noqa: E402


class FFT(unittest.TestCase):
    def test_one_sided_amplitudes(self):
        n, fs = 1024, 1024.0
        t = np.arange(n) / fs
        f, a = spectrum(1.5 * np.sin(2 * np.pi * 64 * t), 1 / fs)
        self.assertAlmostEqual(float(a[np.argmin(abs(f - 64))]), 1.5, places=9)  # an interior bin, as before
        f, a = spectrum((-1.0) ** np.arange(n), 1 / fs)  # the even Nyquist bin: was 2
        self.assertEqual(f[-1], 512.0)
        self.assertAlmostEqual(float(a[-1]), 1.0, places=9)
        m = 1023  # odd: the last bin is not the Nyquist frequency and has a twin
        f, a = spectrum(np.cos(2 * np.pi * 511 * np.arange(m) / m), 1 / m)
        self.assertAlmostEqual(float(a[-1]), 1.0, places=9)
        self.assertAlmostEqual(float(spectrum(np.full(16, 3.0), 1)[1][0]), 0.0)  # the mean is removed

    def test_the_signal_analysis_reports_it(self):
        n = 64
        T = {"kind": "xy", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": "S", "entry": "rep", "reps": 1}],
             "cols": [list(np.arange(n) / 64.0), list((-1.0) ** np.arange(n))]}
        r = analysis.run("signal", T, [0], {"op": "fft"})
        self.assertIn("amplitude 1)", json.dumps(r["answer"]) if "answer" in r else json.dumps(r))


class Replay(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.d.name, "s.zip")
        study.export(P, self.path, "0.6.40")

    def tearDown(self):
        self.d.cleanup()

    def edit(self, drop=(), add=None, manifest=None):
        with zipfile.ZipFile(self.path) as z:
            files = {n: z.read(n) for n in z.namelist() if n not in drop}
        if add:
            files.update(add)
        if manifest:
            files["manifest.json"] = json.dumps(manifest(json.loads(files["manifest.json"]))).encode()
        with zipfile.ZipFile(self.path, "w") as z:
            for n, v in files.items():
                z.writestr(n, v)

    def bad(self):
        r = study.replay(self.path)
        self.assertFalse(r["ok"], r)
        return [c[1] for c in r["checks"] if c[0] is False]

    def test_a_missing_result_fails(self):
        self.edit(drop=["results/Line B.json"])
        b = self.bad()
        self.assertTrue(any("results/Line B.json is missing" in x for x in b) and any("saved result is missing" in x for x in b), b)

    def test_a_missing_data_file_or_an_added_file_fails(self):
        self.edit(drop=["data/Growth.csv"], add={"results/extra.json": b"{}"})
        b = self.bad()
        self.assertTrue(any("data/Growth.csv is missing" in x for x in b) and any("results/extra.json was added" in x for x in b), b)

    def test_an_empty_manifest_is_refused(self):
        self.edit(manifest=lambda m: {})
        with self.assertRaises(ValueError):
            study.replay(self.path)

    def test_nothing_to_check_is_not_a_pass(self):
        def strip(m):
            return {**m, "tables": [], "analyses": [], "sha256": {"project.dplot": m["sha256"]["project.dplot"]}}
        with zipfile.ZipFile(self.path) as z:
            keep = {n: z.read(n) for n in ("project.dplot", "manifest.json")}
        with zipfile.ZipFile(self.path, "w") as z:
            for n, v in keep.items():
                z.writestr(n, v)
        self.edit(manifest=strip)
        self.assertTrue(any("nothing to check" in x for x in self.bad()))


class Units(unittest.TestCase):
    def test_enthalpy_units(self):
        self.assertEqual(enthalpy_unit("W/g")[:2], (1.0, "J/g"))
        self.assertEqual(enthalpy_unit("mW/g")[:2], (1e-3, "J/g"))
        self.assertEqual(enthalpy_unit("mW")[:2], (1e-3, "J"))
        f, u, _ = enthalpy_unit("mW", 5.0)
        self.assertEqual(u, "J/g")
        self.assertAlmostEqual(f, 1e-3 / 0.005)
        self.assertEqual(enthalpy_unit("")[1], "J/g")
        self.assertEqual(enthalpy_unit("a.u.")[1], "a.u.·s")

    def test_dsc_in_mw_per_g(self):
        x = np.linspace(50, 150, 401)
        peak = 1000 * np.exp(-0.5 * ((x - 100) / 5) ** 2)  # mW/g; area ≈ 1000 · 5 · √(2π) ≈ 12533 mW/g · K
        T = {"kind": "xy", "rows": len(x), "excluded": [], "rowTitles": [], "yUnits": "mW/g", "sets": [{"title": "S", "entry": "rep", "reps": 1}], "cols": [list(x), list(peak)]}
        r = analysis.run("thermal", T, [0], {"mode": "dsc", "direction": "up", "rate": 10})
        h = next(row[6] for tab in r["tabs"][0]["tables"] for row in tab["rows"])
        val = float(h.split()[0].replace("−", "-"))
        self.assertTrue(h.endswith("J/g"), h)
        self.assertAlmostEqual(val, 12533.1 / 1000 / (10 / 60), delta=2.0)  # ≈ 75 J/g, not 75 000


class Entered(unittest.TestCase):
    def table(self, sd, n):
        return {"kind": "xy", "rows": 1, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "msn", "reps": 3}], "cols": [[1.0], [10.0], [sd], [n]]}

    def test_negative_sd_or_fractional_n_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Data set “A”, row 1: the SD is negative"):
            stats.summarize(self.table(-2.0, 3))
        with self.assertRaisesRegex(ValueError, "N is 2.5"):
            stats.summarize(self.table(2.0, 2.5))
        self.assertAlmostEqual(stats.summarize(self.table(2.0, 4))[0][0]["sem"], 1.0)  # a valid row as before


class LargeTables(unittest.TestCase):
    def test_infinity_is_empty_in_the_fast_path(self):
        n = 2001
        T = {"kind": "xy", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 2}],
             "cols": [list(range(n)), [1.0] * n, [float("inf")] + [2.0] * (n - 1)]}
        d = stats.summarize(T)[0][0]
        self.assertEqual((d["n"], d["mean"], d["max"]), (1, 1.0, 1.0))


class TGA(unittest.TestCase):
    def test_raw_mass_is_not_labelled_percent(self):
        warnings.simplefilter("ignore")
        x = np.linspace(30, 600, 300)
        m = 10 - 2 / (1 + np.exp(-(x - 350) / 15))  # mg, 10 → 8
        T = {"kind": "xy", "rows": len(x), "excluded": [], "rowTitles": [], "yUnits": "mg", "sets": [{"title": "S", "entry": "rep", "reps": 1}], "cols": [list(x), list(m)]}
        r = analysis.run("thermal", T, [0], {"mode": "tga", "percent": False})
        summary = next(t for t in r["tabs"][0]["tables"] if t["title"].endswith("summary"))
        self.assertTrue(summary["rows"][0][1].endswith(" mg"), summary)
        r = analysis.run("thermal", T, [0], {"mode": "tga"})
        summary = next(t for t in r["tabs"][0]["tables"] if t["title"].endswith("summary"))
        self.assertEqual((summary["rows"][0][1], summary["rows"][2][1]), ("80%", "20%"))


if __name__ == "__main__":
    unittest.main()
