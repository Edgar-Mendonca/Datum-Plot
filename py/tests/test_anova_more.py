"""0.5.9 (B53): comparisons without equal SDs (Games-Howell equal to pingouin's pairwise_gameshowell; the studentized
maximum modulus of Dunnett's T3 equal to its published table and to simulation), compact letters, and N-way ANOVA
(sums of squares equal to the textbook formulas for a balanced design). Run: python -m unittest discover -s py/tests"""
import itertools
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402
from datum import graph, groups  # noqa: E402

D = [[10.1891, 9.4773, 9.5869, 7.5585, 11.7997, 11.1442, 9.6746, 10.7738], [11.8436, 9.3385, 13.9327, 10.0683, 10.0135, 8.6236, 12.3649, 10.7024, 12.6359, 9.1784, 11.3805, 8.3232], [13.4207, 13.094, 13.1653, 13.2053, 12.4946, 13.3916], [14.6134, 7.2231, 7.0412, 7.4903, 12.1829, 10.7574, 12.6567, 11.9449, 10.9211, 11.0681]]


def cols(*gs):
    n = max(map(len, gs))
    return {"kind": "column", "rows": n, "sets": [{"title": f"G{k}", "entry": "rep", "reps": 1} for k in range(len(gs))], "rowTitles": [], "excluded": [],
            "cols": [[None] * n] + [list(x) + [None] * (n - len(x)) for x in gs]}


def adj_p(r):
    return [float(row[3].replace("< ", "")) for row in r["tabs"][0]["tables"][-1]["rows"]]


class UnequalSDs(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_games_howell_equals_pingouin(self):
        r = A.run("anova", cols(*D), [0, 1, 2, 3], {"anova": "welch", "posthoc": "gameshowell"})
        np.testing.assert_allclose(adj_p(r), [0.756621, 0.000757, 0.927787, 0.002514, 0.999416, 0.049217], atol=2e-4)
        self.assertIn("Games-Howell", r["tabs"][0]["tables"][-1]["title"])

    def test_t2_and_t3(self):
        self.assertAlmostEqual(groups.smm_ppf(0.95, 2, 10), 2.61, places=2)  # Stoline & Ury's table
        rng = np.random.default_rng(0)
        z = np.abs(rng.normal(size=(400000, 6))).max(1) / np.sqrt(rng.chisquare(10, 400000) / 10)
        self.assertAlmostEqual(groups.smm_cdf(3.0, 6, 10), float((z <= 3.0).mean()), delta=0.002)
        g_, t2, t3 = (adj_p(A.run("anova", cols(*D), [0, 1, 2, 3], {"anova": "welch", "posthoc": p})) for p in ("gameshowell", "t2", "t3"))
        for a, b in zip(t3, t2):  # T3 is less conservative than T2 for all pairs
            self.assertLessEqual(a, b + 1e-4)
        sm = [(np.array(x), len(x), np.mean(x), np.std(x, ddof=1)) for x in D]
        d, se = sm[2][2] - sm[3][2], np.hypot(sm[2][3] / np.sqrt(6), sm[3][3] / np.sqrt(10))
        df = (sm[2][3] ** 2 / 6 + sm[3][3] ** 2 / 10) ** 2 / ((sm[2][3] ** 2 / 6) ** 2 / 5 + (sm[3][3] ** 2 / 10) ** 2 / 9)
        from scipy import stats as st
        self.assertAlmostEqual(t2[5], 1 - (1 - 2 * st.t.sf(abs(d) / se, df)) ** 6, delta=2e-4)  # Šidák over 6 Welch tests

    def test_letters(self):
        self.assertEqual(graph.letters(list("ABCD"), [("A", "C"), ("A", "D"), ("B", "D")]), {"A": "a", "B": "ab", "C": "bc", "D": "c"})
        self.assertEqual(graph.letters(list("ABC"), []), {"A": "a", "B": "a", "C": "a"})
        t = cols([4.1, 5.2, 3.3, 4.4, 5.5], [6.1, 7.2, 5.9, 6.8, 7.7], [4.0, 5.5, 4.9, 6.0, 5.2], [9.0, 9.6, 8.7, 10.2, 9.9])
        svg = graph.render(t, {"overlays": [1], "column": "bars", "underTable": "n,mean"}, [{"id": 1, "kind": "anova", "sets": [0, 1, 2, 3], "options": {"posthoc": "tukey", "brackets": "letters"}}])["svg"]
        import re
        self.assertEqual(re.findall(r">([a-d]{1,3})</text>", svg)[:4], ["c", "b", "c", "a"])
        self.assertIn(">Mean</text>", svg)
        self.assertIn(">9.48</text>", svg)


class NWay(unittest.TestCase):
    def test_balanced_three_way(self):
        warnings.simplefilter("ignore")
        rng = np.random.default_rng(4)
        R = np.array([(a + 1, b + 1, c + 1, 10 + 2 * a + b * (1 + a) + 0.5 * c + rng.normal(0, 1)) for a, b, c in itertools.product(range(2), range(3), range(2)) for _ in range(3)])
        t = {"kind": "multi", "rows": len(R), "rowTitles": [], "excluded": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in ("Temp", "Dose", "Line", "Yield")],
             "cols": [[None] * len(R)] + [list(R[:, j]) for j in range(4)]}
        r = A.run("nway", t, [0, 1, 2, 3], {"y": 3})
        rows = {x[0]: x for x in r["tabs"][0]["tables"][0]["rows"]}
        y, gm = R[:, 3], R[:, 3].mean()
        ssA = sum(((y[R[:, 0] == v].mean() - gm) ** 2) * (R[:, 0] == v).sum() for v in (1, 2))
        ssAB = sum(((m := (R[:, 0] == a) & (R[:, 1] == b)).sum() * (y[m].mean() - y[R[:, 0] == a].mean() - y[R[:, 1] == b].mean() + gm) ** 2) for a in (1, 2) for b in (1, 2, 3))
        self.assertAlmostEqual(float(rows["Temp"][1]), ssA, delta=1e-3 * ssA)
        self.assertAlmostEqual(float(rows["Temp × Dose"][1]), ssAB, delta=1e-3 * ssAB)
        self.assertEqual((rows["Temp × Dose × Line"][2], rows["Residual"][2]), ("2", "24"))
        self.assertEqual(len(r["tabs"][0]["tables"][1]["rows"]), 12)
        r2 = A.run("nway", t, [0, 1, 2, 3], {"y": 3, "order": "1", "ss": "2"})
        self.assertEqual([x[0] for x in r2["tabs"][0]["tables"][0]["rows"]], ["Temp", "Dose", "Line", "Residual"])
        with self.assertRaises(ValueError):
            A.run("nway", t, [3], {"y": 3})


if __name__ == "__main__":
    unittest.main()
