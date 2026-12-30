"""0.6.41 (DP-011, DP-006): results keep full-precision numbers beside the rounded text; study replay compares those;
the workbook export writes them; one value has no SD, SEM, CI or CV (made-up data)."""
import json
import math
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import analysis, io, study  # noqa: E402
from datum.analysis import Num, g  # noqa: E402

T = {"id": 1, "name": "N", "kind": "column", "rows": 3, "excluded": [], "rowTitles": [], "sets": [{"title": "A", "entry": "rep", "reps": 1, "uid": 1}],
     "cols": [[None] * 3, [10000001.0, 10000003.0, 10000002.0]]}


class FullValues(unittest.TestCase):
    def test_g_keeps_the_value(self):
        s = g(10000002.0)
        self.assertEqual((s, s.v), ("1.0000e+07", 10000002.0))
        self.assertIsInstance(g(3), Num)
        self.assertEqual(g(float("nan")), "—")

    def test_results_carry_values(self):
        t = analysis.run("describe", T, [0], {})["tabs"][0]["tables"][0]
        mean = t["rows"].index(next(r for r in t["rows"] if r[0] == "Mean"))
        self.assertEqual(t["rows"][mean][1], "1.0000e+07")
        self.assertEqual(t["values"][mean][1], 10000002.0)  # the exact mean (the text is rounded)
        self.assertIsNone(t["values"][mean][0])  # the row's name is not a number
        json.dumps(t, allow_nan=False)  # as the engine sends it

    def test_one_value_has_no_spread(self):
        one = dict(T, rows=1, cols=[[None], [5.0]])
        rows = {r[0]: r[1] for r in analysis.run("describe", one, [0], {})["tabs"][0]["tables"][0]["rows"]}
        self.assertEqual([rows[k] for k in ("Mean", "Std. deviation", "Std. error of mean", "Lower 95% CI of mean", "Coefficient of variation")], ["5", "—", "—", "—", "—"])

    def test_the_workbook_gets_full_numbers(self):
        self.assertEqual(io.num(g(10000002.0)), 10000002.0)
        self.assertEqual(io.num("12.5"), 12.5)  # plain text numbers as before


class Replay(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.d.name, "s.zip")
        P = {"name": "S", "tables": [T], "graphs": [], "analyses": [{"id": 2, "table": 1, "name": "D", "kind": "describe", "sets": [0], "options": {}}]}
        study.export(P, self.path, "0.6.41")

    def tearDown(self):
        self.d.cleanup()

    def change_value(self, f):
        """The saved result with one full value changed (and the checksum refreshed, so only the numbers can tell)."""
        import hashlib
        with zipfile.ZipFile(self.path) as z:
            files = {n: z.read(n) for n in z.namelist()}
        r = json.loads(files["results/D.json"])
        t = r["tables"][0]
        i = next(i for i, row in enumerate(t["rows"]) if row[0] == "Mean")
        t["values"][i][1] = f(t["values"][i][1])
        files["results/D.json"] = json.dumps(r).encode()
        m = json.loads(files["manifest.json"])
        m["sha256"]["results/D.json"] = hashlib.sha256(files["results/D.json"]).hexdigest()
        files["manifest.json"] = json.dumps(m).encode()
        with zipfile.ZipFile(self.path, "w") as z:
            for n, v in files.items():
                z.writestr(n, v)

    def test_full_values_are_compared(self):
        self.assertTrue(study.replay(self.path)["ok"])
        self.change_value(lambda v: v * (1 + 2e-5))  # the shown text (5 digits) would still agree
        r = study.replay(self.path)
        self.assertFalse(r["ok"])
        self.assertTrue(any("Mean" in c[1] for c in r["checks"] if c[0] is False), r["checks"])

    def test_a_tiny_difference_between_computers_agrees(self):
        self.change_value(lambda v: v * (1 + 1e-9))
        self.assertTrue(study.replay(self.path)["ok"])


if __name__ == "__main__":
    unittest.main()
