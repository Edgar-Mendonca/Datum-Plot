"""Importing (A13, A14): a small .pzfx project written as the format stores it (namespaced XML, an XY
table with replicates and an excluded value, a one-way table with row titles), a 96-well plate block
inside a sheet, and several run files at once. Run: python -m unittest discover -s py/tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import imports, io  # noqa: E402

PZFX = """<?xml version="1.0" encoding="UTF-8"?>
<GraphPadPrismFile xmlns="http://graphpad.com/prism/Prism.htm" PrismXMLVersion="5.00">
<TableSequence><Ref ID="Table0"/><Ref ID="Table1"/></TableSequence>
<Table ID="Table0" XFormat="numbers" YFormat="replicates" Replicates="2" TableType="XY">
<Title>Growth</Title>
<XColumn Width="81" Subcolumns="1"><Title>Time</Title><Subcolumn><d>0</d><d>1</d><d>2</d></Subcolumn></XColumn>
<YColumn Width="162" Subcolumns="2"><Title>Control</Title>
<Subcolumn><d>1.0</d><d>2.0</d><d>4.1</d></Subcolumn><Subcolumn><d>1.1</d><d Excluded="1">9.9</d><d/></Subcolumn></YColumn>
</Table>
<Table ID="Table1" XFormat="none" YFormat="replicates" TableType="OneWay">
<Title>Strength</Title>
<RowTitlesColumn Width="40"><Subcolumn><d>s1</d><d>s2</d></Subcolumn></RowTitlesColumn>
<YColumn Subcolumns="1"><Title>Annealed</Title><Subcolumn><d>210</d><d>215</d></Subcolumn></YColumn>
<YColumn Subcolumns="1"><Title>Quenched</Title><Subcolumn><d>320</d><d>n/a</d></Subcolumn></YColumn>
</Table>
</GraphPadPrismFile>"""


def write(dirname, name, text):
    p = os.path.join(dirname, name)
    open(p, "w", encoding="utf-8").write(text)
    return p


class Imports(unittest.TestCase):
    def test_pzfx_tables(self):
        with tempfile.TemporaryDirectory() as d:
            r = io.read_file(write(d, "p.pzfx", PZFX))
        a, b = r["tables"]
        self.assertEqual((a["name"], a["kind"], a["xTitle"], a["sets"], a["rows"]), ("Growth", "xy", "Time", [{"title": "Control", "entry": "rep", "reps": 2}], 3))
        self.assertEqual(a["cols"], [[0, 1, 2], [1.0, 2.0, 4.1], [1.1, 9.9, None]])
        self.assertEqual(a["excluded"], [[1, 2]])
        self.assertEqual((b["kind"], [s["title"] for s in b["sets"]], b["rowTitles"], b["cols"][2]), ("column", ["Annealed", "Quenched"], ["s1", "s2"], [320.0, None]))

    def test_plate_block_in_a_sheet(self):
        rows = [["Plate 1", "", ""], ["", *[str(i) for i in range(1, 13)]]] + [[chr(65 + r), *[str(r * 12 + c) for c in range(12)]] for r in range(8)] + [["end"]]
        p = imports.plates([{"name": "Read", "rows": rows}])
        self.assertEqual(len(p), 1)
        t = p[0]
        self.assertEqual((t["kind"], t["rows"], len(t["sets"]), t["rowTitles"][7], t["cols"][1][1], t["cols"][12][7]), ("grouped", 8, 12, "H", 12.0, 95.0))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(io.read_file(write(d, "plate.csv", "\n".join(",".join(r) for r in rows)))["plates"]), 1)

    def test_several_runs(self):
        with tempfile.TemporaryDirectory() as d:
            a = write(d, "run1.csv", "Strain,Stress\n0,0\n0.1,50\n0.2,90\n")
            b = write(d, "run2.csv", "Strain,Stress\n0,0\n0.1,55\n0.2,95\n")
            c = write(d, "other.csv", "t,y\n0,1\n5,2\n")
            one = imports.read_many([a, b])
            self.assertEqual((len(one), one[0]["xTitle"], [s["title"] for s in one[0]["sets"]], one[0]["cols"][2]), (1, "Strain", ["run1", "run2"], [0.0, 55.0, 95.0]))
            two = imports.read_many([a, c])
            self.assertEqual([t["name"] for t in two], ["run1", "other"])


class Reports(unittest.TestCase):
    def test_slides_and_word_report(self):
        from test_groups import col
        from datum import report
        from docx import Document
        from pptx import Presentation
        t = {**col([4.2, 4.6, 4.4, 4.9], [5.6, 5.9, 5.4, 6.1]), "id": 1, "name": "Yield"}
        p = {"name": "P", "info": {"title": "Heat treatment", "experiment": "Two tempers."}, "tables": [t],
             "graphs": [{"id": 2, "table": 1, "name": "Yield graph", "settings": {"column": "scatter", "points": "each", "overlays": [3]}}],
             "analyses": [{"id": 3, "table": 1, "name": "t-test", "kind": "ttest", "sets": [], "options": {}}]}
        with tempfile.TemporaryDirectory() as d:
            s = report.slides(p, os.path.join(d, "s.pptx"))
            self.assertEqual((s["slides"], len(Presentation(os.path.join(d, "s.pptx")).slides)), (3, 3))
            w = report.word(p, os.path.join(d, "r.docx"))
            doc = Document(os.path.join(d, "r.docx"))
            text = "\n".join(x.text for x in doc.paragraphs)
            self.assertEqual((w["figures"], w["results"], len(doc.inline_shapes)), (1, 1, 1))
            for words in ("Heat treatment", "Figure 1. Yield graph", "t-test", "Methods"):
                self.assertIn(words, text)
            self.assertGreater(len(doc.tables[0].rows), 1)


class ImportAccounting(unittest.TestCase):
    """0.5.0 (the review): a file is never cut without a word, and batch import says what it did with each file."""

    def test_wide_and_long_files_say_what_was_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "wide.csv")
            with open(p, "w") as f:
                f.write(",".join(f"c{i}" for i in range(501)) + "\n" + ",".join(str(i) for i in range(501)) + "\n")
            sh = io.read_file(p)["sheets"][0]
            self.assertEqual((len(sh["rows"][0]), sh["size"]), (500, [2, 501]))
            self.assertIn("501 columns", sh["note"])
            self.assertIn("1 left out", sh["note"])
            p2 = os.path.join(d, "exact.csv")  # exactly at the limit: no note
            with open(p2, "w") as f:
                f.write(",".join(str(i) for i in range(500)) + "\n")
            self.assertEqual(io.read_file(p2)["sheets"][0]["note"], "")
            old = io.MAX_ROWS
            try:
                io.MAX_ROWS = 3
                p3 = os.path.join(d, "long.csv")
                with open(p3, "w") as f:
                    f.write("x,y\n" + "".join(f"{i},{i}\n" for i in range(5)))
                sh = io.read_file(p3)["sheets"][0]
                self.assertEqual((len(sh["rows"]), sh["size"][0]), (3, 6))
                self.assertIn("6 rows: the first 3 are loaded, 3 left out", sh["note"])
            finally:
                io.MAX_ROWS = old

    def test_workbooks_report_their_size_and_batch_notes_each_file(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "two.xlsx")
            wb = Workbook()
            wb.active.title = "Run"
            for r in ([1, 2], [2, 4], [3, 6]):
                wb.active.append(r)
            wb.create_sheet("Other").append([9, 9])
            wb.save(p)
            sheets = io.read_file(p)["sheets"]
            self.assertEqual([(s["name"], s["size"], s["note"]) for s in sheets], [("Run", [3, 2], ""), ("Other", [1, 2], "")])
            empty = os.path.join(d, "empty.csv")
            open(empty, "w").close()
            notes = []
            tables = imports.read_many([p, empty], notes=notes)
            self.assertEqual(len(tables), 1)
            self.assertTrue(any("two.xlsx" in n and "“Run” used" in n and "“Other”" in n for n in notes), notes)
            self.assertTrue(any(n.startswith("empty.csv: skipped") for n in notes), notes)


class ColumnsByMeaning(unittest.TestCase):
    """0.5.3 (A31): Batch Process finds X by the template's X title wherever it is, and can take every sheet as a run."""

    def test_x_by_its_heading_and_every_sheet(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.csv"), os.path.join(d, "b.csv")
            with open(a, "w") as f:
                f.write("Time (s),Force\n0,1\n1,3\n2,5\n")
            with open(b, "w") as f:  # the same columns, in another order
                f.write("Force,time\n2,0\n4,1\n6,2\n")
            notes = []
            ts = imports.read_many([a, b], True, notes, x_name="Time (min)")
            self.assertEqual([t["cols"][0] for t in ts], [[0, 1, 2], [0, 1, 2]])  # X found by name (units and case aside)
            self.assertEqual(ts[1]["cols"][1], [2, 4, 6])
            self.assertTrue(any("b.csv: X is the column “time” (column 2)" in n for n in notes), notes)
            notes = []
            imports.read_many([a], True, notes, x_name="Strain")
            self.assertTrue(any("no column is called “Strain”" in n for n in notes), notes)
            w = os.path.join(d, "w.xlsx")
            wb = Workbook()
            wb.active.title = "Run 1"
            for r in ([0, 1], [1, 2]):
                wb.active.append(r)
            ws = wb.create_sheet("Run 2")
            for r in ([0, 5], [1, 7]):
                ws.append(r)
            wb.save(w)
            self.assertEqual(len(imports.read_many([w], True, [])), 1)
            ts = imports.read_many([w], True, [], sheets="all")
            self.assertEqual([t["name"] for t in ts], ["w Run 1", "w Run 2"])
