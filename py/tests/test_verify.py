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
        self.assertEqual(self.r["total"], 83)
        self.assertEqual(len({c["group"] for c in self.r["cases"]}), 4)

    def test_out_of_reach_fits_say_so(self):
        for c in self.r["cases"]:
            if c["name"] in FLAGGED:
                self.assertTrue(c["pass"] or c["flagged"], c["name"])
        self.assertEqual(self.r["failed"], 0)

    def test_scoring(self):
        self.assertEqual(verify.lre(1.0, "1.00000000000000", 15), 15.0)
        self.assertAlmostEqual(verify.lre(1.001, "1", 15), 3.0, places=6)
        self.assertEqual(verify.digits("0.429796848199937E-03"), 15)
        self.assertEqual(verify.digits("2.3894212918E+02"), 11)
        self.assertEqual(verify.digits("1 (exact)"), 15)
        self.assertEqual(verify.lre(None, "1", 15), 0.0)
        self.assertIn("81 of 83", verify.report_text(self.r, "0.7.0"))


if __name__ == "__main__":
    unittest.main()
