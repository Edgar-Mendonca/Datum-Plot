"""0.4.57 (B45), 0.5.14 (B58, 120 models): every model of the library fits data made from its own curve (with 0.5 % noise) from its automatic
starting values, and has a small picture."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, models as M  # noqa: E402


class Library(unittest.TestCase):
    def test_120_models_in_categories(self):
        self.assertGreaterEqual(len(M.LIBRARY), 120)  # 0.5.14 (B58)
        self.assertGreaterEqual(len({m[1] for m in M.LIBRARY}), 11)
        self.assertEqual(len({m[0] for m in M.LIBRARY}), len(M.LIBRARY))
        self.assertEqual(len(A.model_list()[0]), 6)  # id, name, equation, what, category, picture

    def test_each_model_fits_its_own_curve(self):
        rng = np.random.default_rng(1)
        for mid, _, _, eq, _, _, P, xr in M.LIBRARY:
            with self.subTest(model=mid):
                x = np.linspace(*xr, 30)
                mod, _ = A.make_model(eq)
                y = np.asarray(mod.eval(x=x, **P), float) * np.ones_like(x)
                y = y + rng.normal(0, 0.005 * (np.ptp(y) or 1), len(x))
                t = {"rows": 30, "sets": [{"title": "S", "entry": "rep", "reps": 1}], "cols": [list(x), list(y)], "excluded": [], "xTitle": "X", "yTitle": "Y"}
                r = A.run("fit", t, [0], {"model": mid})
                c = r["curves"][0]
                true = np.asarray(mod.eval(x=np.array(c["x"]), **P), float) * np.ones(len(c["x"]))
                self.assertLess(float(np.sqrt(np.mean((np.array(c["y"]) - true) ** 2))) / (np.ptp(true) or 1), 0.01)
                self.assertIn(["Converged", "Yes", "", ""], r["tabs"][0]["tables"][0]["rows"])

    def test_pictures(self):
        for m in M.LIBRARY:
            s = M.shape(m[0])
            self.assertEqual(len(s), 32)
            self.assertTrue(all(0 <= v <= 1 for v in s), m[0])


if __name__ == "__main__":
    unittest.main()
