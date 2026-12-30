"""Analytical chemistry (0.5.6, K5): calibration against Miller & Miller's worked example (Statistics and Chemometrics
for Analytical Chemistry: fluorescence standards 0-12 pg/mL, unknowns at 2.9, 13.5 and 23.0) and the guided task.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis, chem, workflows  # noqa: E402

X = [0, 2, 4, 6, 8, 10, 12]
Y = [2.1, 5.0, 9.0, 12.6, 17.3, 21.0, 24.7]
U = [2.9, 13.5, 23.0]


def table(x=X, y=Y, u=U, reps=1):
    n = len(x) + len(u)
    return {"id": 1, "name": "Cal", "kind": "xy", "rows": n, "xTitle": "Conc", "xUnits": "pg/mL", "yTitle": "F", "excluded": [],
            "rowTitles": [""] * len(x) + [f"S{i + 1}" for i in range(len(u))], "sets": [{"title": "Standards", "entry": "rep", "reps": reps}, {"title": "Unknowns", "entry": "rep", "reps": 1}],
            "cols": [list(x) + [None] * len(u), list(y) + [None] * len(u)] + ([[v + 0.3 * (-1) ** i for i, v in enumerate(y)] + [None] * len(u)] if reps == 2 else []) + [[None] * len(x) + list(u)]}


def rows(r, i=0):
    return {row[0]: row for row in r["tabs"][0]["tables"][i]["rows"]}


class Calibration(unittest.TestCase):
    def test_miller_and_miller(self):
        r = chem.calibration(table(), [0, 1], {})
        line = rows(r)
        self.assertEqual((line["Slope"][1], line["Slope"][2], line["Intercept"][1], line["Intercept"][2]), ("1.9304", "0.0409", "1.5179", "0.295"))  # b = 1.93 ± 0.0409, a = 1.52 ± 0.2950
        self.assertEqual(line["Sy.x (residual SD)"][1], "0.4328")  # s_y/x = 0.4329 (theirs, rounded from 0.43285)
        self.assertEqual((line["LOD (3.3σ/S)"][1], line["LOQ (10σ/S)"][1]), ("0.74 pg/mL", "2.242 pg/mL"))
        unk = rows(r, 1)
        for name, x0, sx0 in (("S1", "0.716", "0.265"), ("S2", "6.207", "0.24"), ("S3", "11.13", "0.263")):  # x0 = 0.72, 6.21, 11.13; s_x0 = 0.26, 0.24, 0.26
            self.assertEqual((unk[name][3], unk[name][4]), (x0, sx0), name)
        self.assertEqual((unk["S1"][6], unk["S2"][6]), ("below the LOD", "within the standards"))

    def test_other_lines_and_weights(self):
        line = rows(chem.calibration(table(), [0, 1], {"model": "origin"}))
        self.assertNotIn("Intercept", line)
        q = chem.calibration(table(x=[1, 2, 3, 4, 5], y=[1.1, 4.0, 9.2, 15.9, 25.1], u=[9.0]), [0, 1], {"model": "quadratic"})
        self.assertAlmostEqual(float(rows(q, 1)["S1"][3]), 3.0, delta=0.05)  # y ≈ x²
        w = rows(chem.calibration(table(x=[1, 2, 4, 6, 8, 10, 12], y=[2.9, 5.0, 9.0, 12.6, 17.3, 21.0, 24.7]), [0, 1], {"weight": "1/x2"}))
        self.assertIn("R squared (weighted)", w)
        with self.assertRaises(ValueError):
            chem.calibration(table(), [0, 1], {"weight": "1/x"})  # a blank at 0 cannot be weighted 1/x
        with self.assertRaises(ValueError):
            chem.calibration(table(x=[1, 2], y=[1, 2], u=[]), [0], {})

    def test_lack_of_fit_with_replicated_standards(self):
        r = chem.calibration(table(reps=2), [0, 1], {})
        self.assertTrue(any("Lack of fit" in c[1] for c in r["checks"]), r["checks"])
        self.assertEqual(analysis.full_values(r), analysis.run("calibration", table(reps=2), [0, 1], {}, None))  # the same through the app's dispatch (0.6.41: which adds the full values)

    def test_guided_task_reads_a_run_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "run.csv")
            with open(p, "w") as f:
                f.write("Sample,Concentration (pg/mL),Fluorescence\nBlank,,2.1\n" + "".join(f"Std {x},{x},{y}\n" for x, y in zip(X[1:], Y[1:])) + "S1,,2.9\nS2,,13.5\nS3,,23.0\n")
            r = workflows.run("calib", [p], {})
        t, pl = r["tables"][0], r["plan"][0]
        self.assertEqual((t["xUnits"], t["rowTitles"][-3:], pl["sets"]), ("pg/mL", ["S1", "S2", "S3"], [0, 1]))
        self.assertIn("7 standards and 3 unknowns", r["status"][0][3])
        unk = rows(analysis.run("calibration", t, pl["sets"], pl["options"], None), 1)
        self.assertEqual(unk["S2"][3], "6.207")


if __name__ == "__main__":
    unittest.main()
