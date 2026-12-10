"""0.4.68 (A28): reshaping tables, on small made-up tables whose answers are known by hand."""
import unittest

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402

XY = {"name": "Growth", "kind": "xy", "rows": 3, "rowTitles": [], "excluded": [], "xTitle": "Day", "yTitle": "OD",
      "sets": [{"title": "A", "entry": "rep", "reps": 2}, {"title": "B", "entry": "rep", "reps": 1}],
      "cols": [[0, 1, 2], [1, 2, 3], [1.1, None, 3.1], [5, 6, None]]}


def run(t, **o):
    return A.run("reshape", t, [], o)


class Reshape(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_stack_then_unstack_gives_the_table_back(self):
        long = run(XY, op="stack")["table"]
        self.assertEqual((long["kind"], long["rows"]), ("multi", 7))  # 7 values, one per row (two cells were empty)
        self.assertEqual([s["title"] for s in long["sets"]], ["Day", "Group", "Row", "OD"])
        self.assertEqual(long["rowTitles"], ["A"] * 5 + ["B"] * 2)
        self.assertEqual(long["cols"][4], [1, 2, 3, 1.1, 3.1, 5, 6])
        back = run({**long, "excluded": []}, op="unstack", value=4, group="rows", x=1)["table"]
        self.assertEqual([(s["title"], s["reps"]) for s in back["sets"]], [("A", 2), ("B", 1)])
        self.assertEqual(back["cols"], [[0, 1, 2], [1, 2, 3], [1.1, None, 3.1], [5, 6, None]])
        self.assertEqual(back["xTitle"], "Day")

    def test_unstack_without_x_and_split(self):
        long = {**run(XY, op="stack")["table"], "excluded": []}
        col = run(long, op="unstack", value=4, group=2)["table"]  # grouped by the Group numbers: their row titles name them
        self.assertEqual((col["kind"], [s["title"] for s in col["sets"]]), ("column", ["A", "B"]))
        self.assertEqual(col["cols"][1:], [[1, 2, 3, 1.1, 3.1], [5, 6, None, None, None]])
        r = run(long, op="split", group="rows")
        self.assertEqual([(t["name"], t["rows"]) for t in r["tables"]], [("Growth stacked · A", 5), ("Growth stacked · B", 2)])
        r = run(XY, op="split")  # an XY table: one per data set, X kept
        self.assertEqual([t["cols"] for t in r["tables"]], [[[0, 1, 2], [1, 2, 3], [1.1, None, 3.1]], [[0, 1, 2], [5, 6, None]]])

    def test_reduce_dedupe_and_fill(self):
        self.assertEqual(run(XY, op="reduce", how="mean", n=2)["table"]["cols"], [[0.5, 2], [1.5, 3], [1.1, 3.1], [5.5, None]])
        self.assertEqual(run(XY, op="reduce", n=2)["table"]["cols"], [[0, 2], [1, 3], [1.1, 3.1], [5, None]])
        dup = {**XY, "rows": 4, "cols": [[0, 1, 1, 2], [1, 2, 2, 3], [1, 2, 2, 3], [5, 6, 6, None]]}
        self.assertEqual(run(dup, op="dedupe")["table"]["rows"], 3)
        self.assertEqual(run(dup, op="dedupe", key=1)["table"]["rows"], 3)  # by A's first replicate: 1, 2, 3
        gaps = {**XY, "rows": 4, "cols": [[0, 1, 3, 4], [1, None, None, 4], [None, 2, 3, None], [5, 6, 7, 8]]}
        f = run(gaps, op="fill")["table"]["cols"]
        self.assertEqual(f[1], [1, 1.75, 3.25, 4])  # by X (0, 1, 3, 4): the line from (0, 1) to (4, 4)
        self.assertEqual(f[2], [None, 2, 3, None])  # the ends stay empty
        self.assertEqual(run(gaps, op="fill", ends=True)["table"]["cols"][2], [2, 2, 3, 3])

    def test_excluded_values_count_as_empty(self):
        r = run({**XY, "excluded": [[0, 1]]}, op="stack")
        self.assertEqual(r["table"]["rows"], 6)
        self.assertIn("Excluded", r["checks"][0][1])


if __name__ == "__main__":
    unittest.main()
