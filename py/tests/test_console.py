"""The Python console (H1) and notebook export (H5): tables as DataFrames, printed output and the last
value, figures, new tables, errors reported with their line, a namespace that lasts, and a notebook that
is valid JSON. Run: python -m unittest discover -s py/tests"""
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import console  # noqa: E402

T = {"id": 1, "name": "Growth", "kind": "xy", "xTitle": "Time", "rows": 4, "rowTitles": [], "excluded": [],
     "sets": [{"title": "Control", "entry": "rep", "reps": 2}, {"title": "Drug", "entry": "rep", "reps": 1}],
     "cols": [[0, 1, 2, None], [1.0, 2.0, 4.0, None], [1.2, 2.2, 3.8, None], [1.0, 1.5, 2.0, None]]}
P = {"name": "P", "tables": [T], "graphs": [], "analyses": [{"id": 2, "table": 1, "name": "Fit", "kind": "linear", "sets": [], "options": {}}]}


def export(project):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "p.ipynb")
        r = console.notebook(project, p)
        with open(p, encoding="utf-8") as f:
            nb = json.load(f)
    assert nb["nbformat"] == 4 and r["cells"] == len(nb["cells"])
    return nb


def run_all(nb):
    """Runs every code cell in order, as a reader of the notebook would (plots closed, output kept out)."""
    import contextlib
    import io
    import warnings
    import matplotlib
    matplotlib.use("Agg")
    ns = {}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                exec(c["source"].replace("plt.show()", "plt.close('all')"), ns)
    return ns


class Console(unittest.TestCase):
    def setUp(self):
        console.reset()

    def test_tables_output_and_last_value(self):
        r = console.run(P, "df = tables['Growth']\nprint(list(df.columns))\ndf['Control 1'].sum()")
        self.assertFalse(r["error"])
        self.assertIn("['Time', 'Control 1', 'Control 2', 'Drug']", r["out"])
        self.assertIn("7.0", r["out"])  # rows with no value at all are left out
        self.assertEqual(console.run(P, "len(table(0))")["out"].strip(), "3")
        self.assertIn("slope", console.run(P, "result('Fit')['answer']")["out"])

    def test_namespace_lasts_figures_and_new_tables(self):
        console.run(P, "a = 21")
        self.assertEqual(console.run(P, "a * 2")["out"].strip(), "42")
        r = console.run(P, "plt.plot([1, 2], [3, 4])\nnew_table('Doubled', {'x': [1, 2, 3], 'y': np.array([2, 4, 6])})")
        self.assertEqual(len(r["figures"]), 1)
        self.assertTrue(r["figures"][0].lstrip().startswith("<?xml") or "<svg" in r["figures"][0])
        t = r["tables"][0]
        self.assertEqual((t["name"], t["kind"], t["xTitle"], t["cols"], t["sets"][0]["title"]), ("Doubled", "xy", "x", [[1.0, 2.0, 3.0], [2.0, 4.0, 6.0]], "y"))
        self.assertEqual(console.reset()["error"], False)
        self.assertIn("NameError", console.run(P, "a")["out"])

    def test_errors_keep_the_engine_alive(self):
        r = console.run(P, "x = 1\n1 / 0")
        self.assertTrue(r["error"])
        self.assertIn("Line 2: ZeroDivisionError", r["out"])
        self.assertIn("Line 1:", console.run(P, "def (")["out"])
        self.assertIn("No table is called", console.run(P, "tables['Nope']")["out"])
        self.assertIn("SystemExit", console.run(P, "import sys\nsys.exit()")["out"])
        self.assertIn("not shown", console.run(P, "print('x' * 200000)")["out"])


class Notebook(unittest.TestCase):
    def test_notebook_is_valid_and_has_the_data_and_analyses(self):
        nb = export(P)
        src = "\n".join(c["source"] for c in nb["cells"] if c["cell_type"] == "code")
        for words in ("t1 = pd.DataFrame", "Control 1", "sm.OLS"):
            self.assertIn(words, src)
        self.assertNotIn("[...]", src)
        self.assertIn("## Fit", "\n".join(c["source"] for c in nb["cells"]))

    def test_notebook_runs_on_the_data_each_analysis_used(self):
        # 0.5.0 (the review): the code took the table's first two columns (B's regression gave A's slope), and a
        # missing value was written as JSON null, which Python cannot run; now every code cell is run here
        T2 = {"id": 1, "name": "T", "kind": "xy", "rows": 5, "xTitle": "X", "yTitle": "Y", "excluded": [[4, 2]], "rowTitles": [],
              "sets": [{"title": "A", "entry": "rep", "reps": 1}, {"title": "B", "entry": "rep", "reps": 1}], "cols": [[0, 1, 2, 3, 4], [0, 2, 4, 6, 8], [0, 10, 20, None, 999]]}
        ns = run_all(export({"name": "p", "tables": [T2], "graphs": [], "analyses": [{"id": 2, "table": 1, "name": "Lin", "kind": "linear", "sets": [1], "options": {}}]}))
        self.assertAlmostEqual(ns["r"].params[1], 10.0)  # B's slope, the missing value and the excluded 999 left out
        self.assertTrue(math.isnan(ns["t1"]["B"].iloc[3]))

    def test_notebook_gives_the_numbers_of_the_app(self):
        # the cell's result equals the analysis's own (ROC: the first data set holds the controls)
        from datum import analysis
        C = {"id": 1, "name": "C", "kind": "column", "rows": 5, "rowTitles": [], "excluded": [], "xTitle": "", "yTitle": "",
             "sets": [{"title": "neg", "entry": "rep", "reps": 1}, {"title": "pos", "entry": "rep", "reps": 1}], "cols": [[None] * 5, [1, 2, 3, 2.5, 4], [3, 5, 4, 6, 5.5]]}
        ns = run_all(export({"name": "p", "tables": [C], "graphs": [], "analyses": [{"id": 2, "table": 1, "name": "ROC", "kind": "roc", "sets": [], "options": {}}]}))
        r = analysis.run("roc", C, [], {}, None)
        auc = next(row for t in r["tabs"][0]["tables"] for row in t["rows"] if str(row[0]).startswith("Area"))
        self.assertAlmostEqual(ns["auc"], float(str(auc[1]).split()[0]), places=3)

    def test_notebooks_of_other_tables_and_the_sample_project_run(self):
        G = {"id": 1, "name": "G", "kind": "grouped", "rows": 2, "rowTitles": ["Low", "High"], "excluded": [], "xTitle": "", "yTitle": "",
             "sets": [{"title": "M", "entry": "rep", "reps": 3}, {"title": "F", "entry": "rep", "reps": 3}], "cols": [[None, None], [1, 4], [2, 5], [3, 7], [2, 6], [3, 8], [4, 9]]}
        C = {"id": 3, "name": "C", "kind": "column", "rows": 4, "rowTitles": [], "excluded": [], "xTitle": "", "yTitle": "",
             "sets": [{"title": "a", "entry": "rep", "reps": 1}, {"title": "b", "entry": "rep", "reps": 1}], "cols": [[None] * 4, [1, 2, 3, None], [2, 3, 5, 6]]}
        run_all(export({"name": "p", "tables": [G, C], "graphs": [], "analyses": [{"id": 4, "table": 1, "name": "Two-way", "kind": "anova2", "sets": [], "options": {}},
                                                                                  {"id": 5, "table": 3, "name": "t", "kind": "ttest", "sets": [], "options": {}}]}))
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tests_ui", "fixture.json"), encoding="utf-8") as f:
            fx = json.load(f)
        run_all(export(fx["state"]["project"]))
