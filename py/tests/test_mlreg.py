"""Machine learning regression, redundancy analysis and Predict New Rows (0.6.2, B60), on made-up data. vegan is not
installed (CRAN is unreachable here), so RDA is checked by its algebra: the constrained variance is the trace of the
fitted values' covariance, its eigenvalues those of a PCA of the fitted values, total = constrained + unconstrained,
one response gives multiple regression's R², and the model's F is the formula's. Least squares under leave-one-out
equals the PRESS residuals e/(1 − h). Random forests and networks: the same seed gives the same numbers, a smooth
function is found, pure noise is not. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, mlreg  # noqa: E402


def multi(**cols):
    n = max(len(v) for v in cols.values())
    return {"name": "T", "kind": "multi", "rows": n, "sets": [{"title": k, "entry": "rep", "reps": 1} for k in cols],
            "cols": [[None] * n] + [[None if v is None else float(v) for v in c] for c in cols.values()], "excluded": [], "rowTitles": []}


def rows(r, tab=0, t=0):
    return {x[0]: x for x in r["tabs"][tab]["tables"][t]["rows"]}


rng = np.random.default_rng(7)
N = 60
X1, X2, X3 = rng.uniform(-2, 2, (3, N))
SMOOTH = 3 * np.sin(X1) + X2 ** 2 + rng.normal(0, 0.1, N)
NOISE = rng.normal(0, 1, N)


class Regression(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_smooth_function_found_noise_not(self):
        for m in ("rf", "mlp"):
            good = rows(A.run("mlreg", multi(y=SMOOTH, a=X1, b=X2, c=X3), [], {"y": 0, "method": m}))
            bad = rows(A.run("mlreg", multi(y=NOISE, a=X1, b=X2, c=X3), [], {"y": 0, "method": m}))
            name = mlreg.METHOD[m]
            self.assertGreater(float(good[name][1]), 0.85, m)
            self.assertGreater(float(good[name][1]), float(good["Least squares (same predictors)"][1]), m)  # curved: beats a plane
            self.assertLess(float(bad[name][1]), 0.15, m)

    def test_same_seed_same_numbers(self):
        t = multi(y=SMOOTH, a=X1, b=X2, c=X3)
        for m in ("rf", "mlp"):
            a, b = A.run("mlreg", t, [], {"y": 0, "method": m, "seed": 4, "trees": 50}), A.run("mlreg", t, [], {"y": 0, "method": m, "seed": 4, "trees": 50})
            self.assertEqual(a["tabs"], b["tabs"])
            c = A.run("mlreg", t, [], {"y": 0, "method": m, "seed": 5, "trees": 50})
            self.assertNotEqual(a["tabs"][1], c["tabs"][1])
            self.assertEqual(a["seed"], 4)

    def test_importance_finds_the_predictors_that_matter(self):
        r = A.run("mlreg", multi(y=SMOOTH, a=X1, b=X2, c=X3), [], {"y": 0, "method": "rf"})
        imp = rows(r, 0, 1)
        self.assertEqual(r["tabs"][0]["tables"][1]["rows"][-1][0], "c")  # the noise column matters least
        self.assertLess(abs(float(imp["c"][1])), 0.05)
        self.assertGreater(float(imp["a"][1]), 0.3)

    def test_least_squares_leave_one_out_equals_press(self):
        y = 1 + 2 * X1[:25] - X2[:25] + rng.normal(0, 0.5, 25)
        r = A.run("mlreg", multi(y=y, a=X1[:25], b=X2[:25]), [], {"y": 0, "folds": "loo", "trees": 20})
        D = np.column_stack([np.ones(25), X1[:25], X2[:25]])
        H = D @ np.linalg.solve(D.T @ D, D.T)
        e = y - H @ y
        press = e / (1 - np.diag(H))
        r2 = 1 - np.sum(press ** 2) / np.sum((y - y.mean()) ** 2)
        ls = rows(r)["Least squares (same predictors)"]
        self.assertAlmostEqual(float(ls[1]), r2, places=3)
        self.assertAlmostEqual(float(ls[2]), np.sqrt(np.mean(press ** 2)), places=3)
        self.assertAlmostEqual(float(ls[3]), np.mean(np.abs(press)), places=3)
        self.assertIn("leave-one-out", r["checks"][0][1])

    def test_k_fold_least_squares_by_hand(self):
        y = 1 + 2 * X1 - X2 + rng.normal(0, 0.5, N)
        folds, how = mlreg.folds_of(N, {"folds": 5, "seed": 1})
        self.assertEqual((how, len(folds)), ("5-fold", 5))
        self.assertEqual(sorted(np.concatenate([te for _, te in folds]).tolist()), list(range(N)))  # every row held out once
        p = np.empty(N)
        D = np.column_stack([np.ones(N), X1, X2])
        for tr, te in folds:
            p[te] = D[te] @ np.linalg.lstsq(D[tr], y[tr], rcond=None)[0]
        r = A.run("mlreg", multi(y=y, a=X1, b=X2), [], {"y": 0, "seed": 1})
        self.assertAlmostEqual(float(rows(r)["Least squares (same predictors)"][1]), 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2), places=3)

    def test_missing_rows_left_out_and_errors(self):
        y = list(SMOOTH[:30]); y[3] = None
        r = A.run("mlreg", multi(y=y, a=X1[:30], b=X2[:30]), [], {"y": 0, "trees": 20})
        self.assertTrue(r["checks"][0][1].startswith("29 rows used"))
        self.assertTrue(any("1 row with a missing value was left out" in c[1] for c in r["checks"]))
        with self.assertRaises(ValueError):
            A.run("mlreg", multi(y=SMOOTH, a=X1), [0], {"y": 0})  # no predictor
        with self.assertRaises(ValueError):
            A.run("mlreg", multi(y=SMOOTH, a=X1), [], {"y": 0, "folds": "loo"})  # leave-one-out: at most 40 rows
        self.assertEqual(len(r["plots"]), 2)


class Predict(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_predicts_as_the_model_fitted_to_every_row(self):
        t = multi(y=SMOOTH, a=X1, b=X2)
        new = multi(b=[0.5, -1, 1, None], a=[0, 1, 9, 2])  # the columns in another order, found by name
        cols, out = mlreg.predict(t, {"y": 0, "method": "mlp", "seed": 3, "_sets": []}, new)
        self.assertEqual(cols, ["Row", "a", "b", "Predicted y", "Within the training range"])
        m = mlreg.make("mlp", {"seed": 3}).fit(np.column_stack([X1, X2]), SMOOTH)
        self.assertAlmostEqual(float(out[0][3]), float(m.predict([[0, 0.5]])[0]), places=3)
        self.assertEqual([r[4] for r in out], ["Yes", "Yes", "No", "missing a predictor"])
        self.assertEqual(mlreg.predict(t, {"y": 0, "method": "mlp", "seed": 3}, new, sets=[0, 1, 2]), (cols, out))  # 0.6.1's signature: the sets apart
        r = A.run("predict", new, [], {"kind": "mlreg", "of": {"y": 0, "method": "mlp", "seed": 3}, "sets": [0, 1, 2], "modelName": "Net", "_other": t})
        self.assertEqual(r["answer"], "3 new rows predicted by Net.")
        self.assertEqual(r["tabs"][0]["tables"][0]["rows"], out)
        self.assertEqual([c[0] for c in r["checks"]], [None, False, False])

    def test_generic_and_its_errors(self):
        t = multi(y=SMOOTH, a=X1, b=X2)
        with self.assertRaises(ValueError):
            A.run("predict", multi(a=[1], c=[2]), [], {"kind": "mlreg", "of": {"y": 0}, "_other": t})  # no column b
        with self.assertRaises(ValueError):
            A.run("predict", multi(a=[1], b=[2]), [], {"kind": "mlreg", "of": {"y": 0}})  # the model's table is gone
        with self.assertRaises(ValueError):
            A.run("predict", multi(a=[1], b=[2]), [], {"kind": "pca", "of": {}, "_other": t})  # cannot predict
        with self.assertRaises(ValueError):
            A.run("predict", multi(a=[1], b=[2]), [], {})


class Redundancy(unittest.TestCase):
    def data(self, n=40, seed=2):
        r = np.random.default_rng(seed)
        e1, e2 = r.normal(size=(2, n))
        y1, y2 = 2 * e1 + r.normal(0, 0.5, n), e1 - e2 + r.normal(0, 0.5, n)
        y3, y4 = r.normal(size=(2, n))
        return e1, e2, np.column_stack([y1, y2, y3, y4])

    def test_algebra(self):
        e1, e2, Y = self.data()
        Yc, Xc = Y - Y.mean(0), np.column_stack([e1, e2]) - np.column_stack([e1, e2]).mean(0)
        Q, F, R, lam, V, lamu, Vu = mlreg.rda_core(Yc, Xc)
        n = len(Y)
        self.assertAlmostEqual(lam.sum(), np.trace(np.cov(F.T)), places=10)  # constrained = trace of the fitted values' covariance
        np.testing.assert_allclose(lam, np.sort(np.linalg.eigvalsh(np.cov(F.T)))[::-1][:2], rtol=1e-10)  # a PCA of the fitted values
        np.testing.assert_allclose(lamu, np.sort(np.linalg.eigvalsh(np.cov(R.T)))[::-1], rtol=1e-8)
        self.assertAlmostEqual(lam.sum() + lamu.sum(), np.sum(Yc ** 2) / (n - 1), places=10)  # total = constrained + unconstrained
        F2 = Xc @ np.linalg.lstsq(Xc, Yc, rcond=None)[0]
        np.testing.assert_allclose(F, F2, atol=1e-10)

    def test_results_match_the_formulas(self):
        e1, e2, Y = self.data()
        t = multi(y1=Y[:, 0], y2=Y[:, 1], y3=Y[:, 2], y4=Y[:, 3], e1=e1, e2=e2)
        r = A.run("rda", t, [], {"x": [4, 5], "perms": 199})
        v = rows(r)
        n = len(Y)
        tot = np.sum(np.var(Y, axis=0, ddof=1))
        F2 = np.column_stack([np.ones(n), e1, e2]) @ np.linalg.lstsq(np.column_stack([np.ones(n), e1, e2]), Y, rcond=None)[0]
        con = np.sum(np.var(F2, axis=0, ddof=1))
        self.assertAlmostEqual(float(v["Total"][1]), tot, delta=tot * 1e-4)
        self.assertAlmostEqual(float(v["Constrained (explained)"][1]), con, delta=con * 1e-4)
        self.assertAlmostEqual(float(v["Adjusted R²"][1]), 1 - (1 - con / tot) * (n - 1) / (n - 3), places=3)
        tests = rows(r, 0, 2)
        self.assertAlmostEqual(float(tests["Model"][3]), (con / 2) / ((tot - con) / (n - 3)), delta=0.01)
        self.assertEqual(tests["Model"][4], "P = 0.0050")  # 1/(199 + 1): no permutation beats a strong model
        lam = sorted(np.linalg.eigvalsh(np.cov(F2.T)))[::-1]
        self.assertAlmostEqual(float(tests["RDA1"][3]), lam[0] / ((tot - con) / (n - 3)), delta=0.01)  # the first axis's F
        self.assertEqual(len(r["plots"]), 2)
        self.assertEqual(r["seed"], 1)

    def test_one_response_is_multiple_regression(self):
        e1, e2, Y = self.data()
        r = A.run("rda", multi(y=Y[:, 0], e1=e1, e2=e2), [], {"x": [1, 2], "perms": 99})
        D = np.column_stack([np.ones(len(e1)), e1, e2])
        res = Y[:, 0] - D @ np.linalg.lstsq(D, Y[:, 0], rcond=None)[0]
        r2 = 1 - np.sum(res ** 2) / np.sum((Y[:, 0] - Y[:, 0].mean()) ** 2)
        self.assertAlmostEqual(float(rows(r)["R²"][1]), r2, places=3)

    def test_scaled_total_is_the_number_of_responses_and_noise_is_not_significant(self):
        e1, e2, Y = self.data(50, 9)
        r = A.run("rda", multi(y1=Y[:, 0], y2=Y[:, 1], y3=Y[:, 2], e1=e1, e2=e2), [], {"x": [3, 4], "scale": True, "perms": 99})
        self.assertAlmostEqual(float(rows(r)["Total"][1]), 3.0, places=6)
        q = np.random.default_rng(11).normal(size=(3, 50))
        noise = A.run("rda", multi(y1=Y[:, 2], y2=Y[:, 3], a=q[0], b=q[1], c=q[2]), [], {"x": [2, 3, 4], "perms": 499, "seed": 3})
        p = float(rows(noise, 0, 2)["Model"][4].split()[-1])
        self.assertGreater(p, 0.05)
        again = A.run("rda", multi(y1=Y[:, 2], y2=Y[:, 3], a=q[0], b=q[1], c=q[2]), [], {"x": [2, 3, 4], "perms": 499, "seed": 3})
        self.assertEqual(noise["tabs"], again["tabs"])  # the same seed, the same P values

    def test_biplot_scores_are_correlations_and_errors(self):
        e1, e2, Y = self.data()
        r = A.run("rda", multi(y1=Y[:, 0], y2=Y[:, 1], e1=e1, e2=e2), [], {"x": [2, 3], "perms": 99})
        bp = r["tabs"][1]["tables"][1]["rows"]
        self.assertTrue(all(abs(float(v)) <= 1 + 1e-9 for row in bp for v in row[1:]))
        with self.assertRaises(ValueError):
            A.run("rda", multi(y1=Y[:, 0], e1=e1), [], {"x": []})
        with self.assertRaises(ValueError):
            A.run("rda", multi(e1=e1, e2=e2), [], {"x": [0, 1]})


if __name__ == "__main__":
    unittest.main()
