"""Module tasks (0.5.4 on): Compare Tensile Tests reads specimen files by their headings and units, gives each its
values from its own points and a status, and compares lots. Synthetic curves: E = 200 GPa, a known yield and UTS.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import workflows as W  # noqa: E402


def curve(E=200000.0, sy=300.0, uts=450.0, emax=0.15, n=3000):
    """Linear to the yield, then hardening towards the UTS (strain as a fraction, stress in MPa)."""
    e = np.linspace(0, emax, n)
    return e, np.where(e < sy / E, E * e, sy + (uts - sy) * (1 - np.exp(-(e - sy / E) / 0.03)))


class TensileTask(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        d = self.d.name
        for i in (1, 2, 3):
            e, s = curve(uts=450 + 5 * i)
            with open(os.path.join(d, f"Lot A_{i}.csv"), "w") as f:
                if i == 2:  # the columns in the other order
                    f.write("Stress (MPa),Strain (%)\n" + "".join(f"{b},{a * 100}\n" for a, b in zip(e, s)))
                else:
                    f.write("Strain (%),Stress (MPa)\n" + "".join(f"{a * 100},{b}\n" for a, b in zip(e, s)))
        for i in (1, 2):  # load in kN and extension in mm: area 20 mm², gauge 50 mm
            e, s = curve(uts=500 + 5 * i, sy=350)
            with open(os.path.join(d, f"Lot B_{i}.csv"), "w") as f:
                f.write("Extension (mm),Load (kN)\n" + "".join(f"{a * 50},{b * 20 / 1000}\n" for a, b in zip(e, s)))
        with open(os.path.join(d, "odd.csv"), "w") as f:
            f.write("Strain,Strain rate,Stress\n0,1,0\n")
        self.paths = sorted(os.path.join(d, x) for x in os.listdir(d))

    def tearDown(self):
        self.d.cleanup()

    def test_values_status_and_lots(self):
        r = W.run("tensile", self.paths, {"area": 20, "gauge": 50})
        rows = {x[0]: x for x in r["rows"]}
        for k in ("Lot A_1", "Lot A_2", "Lot A_3", "Lot B_1", "Lot B_2"):
            self.assertAlmostEqual(float(rows[k][2]), 200, delta=0.5, msg=k)  # E in GPa, from each specimen's own points
        self.assertAlmostEqual(float(rows["Lot A_2"][3]), 309.7, delta=1.0)  # Rp0.2: 300 + the hardening by 0.2 % offset
        self.assertAlmostEqual(float(rows["Lot B_1"][4]), 505, delta=2.0)  # UTS, from kN on 20 mm²
        st = {x[0]: x for x in r["status"]}
        self.assertEqual(st["odd"][2], "skipped")
        self.assertIn("two columns could be the strain", st["odd"][3])
        self.assertIn("load / 20 mm²", st["Lot B_1"][3])
        self.assertEqual([t["name"] for t in r["tables"]], ["Lot A curves", "Lot B curves", "Young's modulus by lot", "Yield strength Rp0.2 by lot", "Ultimate tensile strength by lot"])
        self.assertEqual([p["analysis"] for p in r["plan"]], ["tensile", "tensile", "ttest", "ttest", "ttest"])
        self.assertEqual(r["tables"][0]["sets"][0]["reps"], 3)
        self.assertIn("5 of 6 specimens used", r["summary"])

    def test_geometry_and_sparse_curves_are_reported(self):
        r = W.run("tensile", self.paths, {})  # no area or gauge: the load files cannot be used
        st = {x[0]: x for x in r["status"]}
        self.assertEqual(st["Lot B_1"][2], "skipped")
        self.assertIn("area and gauge length", st["Lot B_1"][3])
        d = self.d.name
        e, s = curve(n=300)  # too few points in the elastic part
        with open(os.path.join(d, "sparse_1.csv"), "w") as f:
            f.write("Strain (%),Stress (MPa)\n" + "".join(f"{a * 100},{b}\n" for a, b in zip(e, s)))
        r = W.run("tensile", [os.path.join(d, "sparse_1.csv")], {})
        self.assertEqual(r["status"][0][2], "used with a note")
        self.assertIn("modulus is not reliable", r["status"][0][3])
        with self.assertRaises(ValueError):
            W.run("tensile", [os.path.join(d, "odd.csv")], {})  # nothing usable: says why



class DoseTask(unittest.TestCase):
    """0.5.5 (K4): dose-response files read by their headings and units, each compound fitted, their IC50s compared."""

    def test_compounds_units_controls_and_fits(self):
        from datum import analysis
        doses = [0, 1, 3, 10, 30, 100, 300, 1000]
        f = lambda c, ic: 100 / (1 + c / ic) if c > 0 else 100.0
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "plate.csv"), "w") as fh:  # raw signal: vehicle 2100, blank 100
                fh.write("Dose (nM),Drug A rep1,Drug A rep2,Drug B 1,Drug B 2,Vehicle,Blank\n")
                for c in doses:
                    fh.write(f"{c},{20 * f(c, 30) + 100},{20 * f(c, 30) + 100},{20 * f(c, 200) + 100},{20 * f(c, 200) + 100},2100,100\n")
            with open(os.path.join(d, "Drug C.csv"), "w") as fh:  # already in %, in µM
                fh.write("Concentration (µM),Response\n" + "".join(f"{c / 1000},{f(c, 80)}\n" for c in doses))
            with open(os.path.join(d, "bad.csv"), "w") as fh:
                fh.write("Time,Response\n1,2\n")
            r = W.run("dose", [os.path.join(d, x) for x in ("plate.csv", "Drug C.csv", "bad.csv")], {"normalize": "controls"})
        t = r["tables"][0]
        self.assertEqual(([s_["title"] for s_ in t["sets"]], t["xUnits"], t["cols"][0][0]), (["Drug A", "Drug B", "Drug C"], "nM", 1.0))  # dose 0 left out
        st = {x[0]: x for x in r["status"]}
        self.assertIn("0 % = blank mean 100, 100 % = vehicle mean 2100", st["plate"][3])
        self.assertIn("dose in µM, shown in nM", st["Drug C"][3])
        self.assertEqual(st["bad"][2], "skipped")
        self.assertEqual((r["plan"][0]["analysis"], r["plan"][0]["options"]["compare"], r["plan"][0]["graph"]), ("ic50", True, {"x": {"scale": "log"}}))
        ans = analysis.run("ic50", t, [], r["plan"][0]["options"], None)["answer"]
        for name, ic in (("Drug A", "30"), ("Drug B", "200"), ("Drug C", "80")):
            self.assertIn(f"{name}: IC50 = {ic} nM", ans)


if __name__ == "__main__":
    unittest.main()
