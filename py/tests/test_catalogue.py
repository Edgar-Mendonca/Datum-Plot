"""0.4.45: the catalogue of analyses (crates/core/src/analyses.json), which the window's Analyze dialogs and the AI
Link both read, names every analysis the engine has, and each runs with its default options (a ValueError, the
engine's plain message about unsuitable data, is fine; any other error means a default the engine does not know).
Run: python -m unittest discover -s py/tests"""
import json
import warnings
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402

CAT = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "crates", "core", "src", "analyses.json"), encoding="utf-8"))
X = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
Y = [[2.1, 3.9, 6.2, 7.8, 10.1, 12.2, 13.8, 16.1, 18.0, 20.2, 21.9, 24.1], [1.0, 2.2, 2.9, 4.1, 5.2, 5.8, 7.1, 8.0, 9.2, 9.9, 11.1, 12.0]]
COL = [[5.1, 4.8, 5.6, 5.0, 4.9, 5.3, 5.2, 4.7], [6.0, 6.4, 5.8, 6.6, 6.1, 6.3, 5.9, 6.2], [5.5, 5.9, 5.2, 5.7, 5.4, 5.6, 5.8, 5.3]]


def table(kind):
    if kind == "column":
        return {"kind": "column", "rows": 8, "sets": [{"title": t, "entry": "rep", "reps": 1} for t in "ABC"], "cols": [[None] * 8] + COL, "excluded": []}
    return {"kind": "xy", "rows": 12, "sets": [{"title": t, "entry": "rep", "reps": 1} for t in "AB"], "cols": [X] + Y, "excluded": [], "xTitle": "X", "yTitle": "Y"}


class Catalogue(unittest.TestCase):
    def test_every_kind_is_known(self):
        self.assertEqual(set(CAT), set(A.more_kinds()))

    def test_defaults_run(self):
        for kind, c in CAT.items():
            for tk in ("xy", "column"):
                if c["tables"] is not None and tk not in c["tables"]:
                    continue
                sets = [0, 1] if kind in ("ttest", "blandaltman", "roc") else []
                with self.subTest(kind=kind, table=tk), warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    try:
                        r = A.run(kind, table(tk), sets, dict(c["options"]))
                        self.assertIn("answer", r)
                    except ValueError:
                        pass


if __name__ == "__main__":
    unittest.main()
