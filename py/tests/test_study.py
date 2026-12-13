"""Study bundles and replay (G10, 0.5.2): a bundle holds the project, its data, the versions and settings, the
results and the figures; replay agrees with an untouched bundle and finds changed data and changed results.
Run: python -m unittest discover -s py/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import study  # noqa: E402

T = {"id": 1, "name": "Growth", "kind": "xy", "rows": 5, "xTitle": "X", "yTitle": "Y", "excluded": [], "rowTitles": [],
     "sets": [{"title": "A", "entry": "rep", "reps": 1, "uid": 1}, {"title": "B", "entry": "rep", "reps": 1, "uid": 2}],
     "cols": [[0, 1, 2, 3, 4], [0.1, 2.1, 3.9, 6.2, 7.9], [0, 10, 21, 29, 41]]}
P = {"name": "Study", "tables": [T], "graphs": [{"id": 3, "table": 1, "name": "Graph", "settings": {}}],
     "analyses": [{"id": 2, "table": 1, "name": "Line B", "kind": "linear", "sets": [1], "options": {}}]}


def rewrite(path, name, change):
    """A copy of the bundle with one file changed (as someone editing it by hand)."""
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    files[name] = change(files[name])
    with zipfile.ZipFile(path, "w") as z:
        for n, v in files.items():
            z.writestr(n, v)


class Study(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.d.name, "s.zip")
        self.info = study.export(P, self.path, "0.5.2")

    def tearDown(self):
        self.d.cleanup()

    def test_what_the_bundle_holds(self):
        with zipfile.ZipFile(self.path) as z:
            names = set(z.namelist())
            man = json.loads(z.read("manifest.json"))
            res = json.loads(z.read("results/Line B.json"))
        self.assertTrue({"project.dplot", "data/Growth.csv", "results/Line B.json", "results.csv", "figures/Graph.svg", "manifest.json", "README.txt"} <= names, names)
        self.assertEqual((man["app"]["version"], man["analyses"][0]["dataSets"], man["analyses"][0]["result"]), ("0.5.2", [1], "results/Line B.json"))
        self.assertIn("numpy", man["libraries"])
        slope = next(r for t in res["tables"] for r in t["rows"] if r[0] == "Slope")
        self.assertTrue(slope[1].startswith("10"), slope)  # data set B's slope, as in the app

    def test_replay_agrees_with_an_untouched_bundle(self):
        r = study.replay(self.path)
        self.assertTrue(r["ok"], r["checks"])
        self.assertTrue(any("Line B: all" in c[1] and "values agree" in c[1] for c in r["checks"]), r["checks"])

    def test_replay_finds_changed_data_and_results(self):
        def edit_data(b):
            p = json.loads(b)
            p["tables"][0]["cols"][2][4] = 45
            return json.dumps(p).encode()
        rewrite(self.path, "project.dplot", edit_data)
        r = study.replay(self.path)
        bad = [c[1] for c in r["checks"] if c[0] is False]
        self.assertFalse(r["ok"])
        self.assertTrue(any("project.dplot was changed" in b for b in bad) and any("its data differ" in b for b in bad) and any(b.startswith("Line B:") for b in bad), bad)

    def test_replay_finds_a_changed_result(self):
        def edit_result(b):
            r = json.loads(b)
            for t in r["tables"]:
                for row in t["rows"]:
                    if row[0] == "Slope":
                        row[1] = "12.5"
            return json.dumps(r).encode()
        rewrite(self.path, "results/Line B.json", edit_result)
        r = study.replay(self.path)
        self.assertFalse(r["ok"])
        self.assertTrue(any(c[0] is False and "Slope" in c[1] and "12.5" in c[1] for c in r["checks"]), r["checks"])

    def test_rounding_in_the_last_digit_is_the_same_value(self):
        # values shown to five digits can differ in the last one between computers: within 1 part in 10 000 they agree
        self.assertTrue(study.same("0.12455", "0.12456"))
        self.assertFalse(study.same("0.12455", "0.12475"))
        self.assertTrue(study.same("P = 0.0213", "P = 0.0213"))
        self.assertTrue(study.same("238.94212918", "238.94212919"))
        self.assertFalse(study.same("P < 0.0001", "P = 0.0213"))

    def test_command_line(self):
        out = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "replay.py"), self.path, os.path.join(self.d.name, "r.txt")],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("The study replays", out.stdout)
        with open(os.path.join(self.d.name, "r.txt"), encoding="utf-8") as f:
            self.assertIn("✓ Line B", f.read())
        bad = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "replay.py"), os.path.join(self.d.name, "missing.zip")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
