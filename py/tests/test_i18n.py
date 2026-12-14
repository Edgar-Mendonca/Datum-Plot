"""0.6.0 (J18): languages. The graphs' own text is drawn in the window's language when asked (`_tr`), never the text
the user typed; the catalogue tool collects the engine's text but not docstrings, Methods texts or codes.
Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import matplotlib
from matplotlib.figure import Figure

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "scripts"))
from datum import graph  # noqa: E402
import i18n_py  # noqa: E402


class GraphText(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_own_text_kept(self):
        f = Figure()
        ax = f.add_subplot()
        auto, typed = ax.set_xlabel("Number at risk"), ax.set_title("Residuals")
        tr = {"Number at risk": "风险人数", "Residuals": "残差"}
        graph.translate_texts(f, {"_tr": tr, "title": "Residuals"}, {"sets": [], "xTitle": "Time"})
        self.assertEqual((auto.get_text(), typed.get_text()), ("风险人数", "Residuals"))
        f2 = Figure(); a2 = f2.add_subplot(); x = a2.set_xlabel("Number at risk")
        graph.translate_texts(f2, {}, {"sets": []})  # no map: English
        self.assertEqual(x.get_text(), "Number at risk")

    def test_whole_graph(self):
        t = {"kind": "xy", "rows": 3, "xTitle": "Dose", "excluded": [], "rowTitles": [], "sets": [{"title": "Control", "entry": "rep", "reps": 1}], "cols": [[1, 2, 3], [2, 4, 5]]}
        g = {"title": "My dose", "_tr": {"Dose": "剂量", "Control": "对照"}}
        with matplotlib.rc_context(graph.rc_for(g)):
            f, ax, *_ = graph.figure(t, g, [])
        texts = {x.get_text() for x in f.findobj(matplotlib.text.Text)}
        self.assertIn("Dose", texts)  # the X title and the data set's name are the user's, kept
        self.assertNotIn("剂量", texts)


class Catalogue(unittest.TestCase):
    def test_engine_text(self):
        keys = i18n_py.scan(os.path.join(ROOT, "datum"))
        self.assertIn("Descriptive statistics", keys)
        self.assertIn("Std. deviation", keys)
        self.assertIn("{0}: mean {1} ± {2} (SD), n = {3}.", keys)  # an f-string as a pattern
        self.assertFalse(any(k.startswith("Descriptive statistics (mean, standard deviation") for k in keys))  # Methods stay English
        self.assertNotIn("contour", keys)  # codes are not text


if __name__ == "__main__":
    unittest.main()
