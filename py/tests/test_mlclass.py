"""0.6.1 (B59): machine learning, classification. k-nearest neighbours against R 4.3's class::knn (predictors scaled
with the training rows' mean and SD, as the app does); the scores against hand counts; the SVM and random forest by
what does not depend on the library's random steps: the same seed gives the same numbers, clear groups are found and
pure noise is not. The data are made up (normal draws with a fixed seed)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A  # noqa: E402
from datum import mlclass as M  # noqa: E402

TRAIN = np.array([[5.02, 3.54, 1.37], [4.74, 2.88, 0.84], [5.28, 2.98, 1.22], [4.08, 3.63, 0.97], [5.34, 2.95, 0.89], [5.23, 3.33, 0.94], [4.92, 3.27, 0.74], [4.24, 3.16, 0.8], [4.04, 2.67, 0.86], [4.4, 2.4, 1.01],
                  [6.45, 2.71, 3.7], [6.19, 3.09, 3.88], [6.27, 3.22, 3.92], [5.59, 2.94, 4.1], [6.55, 2.29, 3.74], [5.58, 2.11, 4.05], [6.26, 2.5, 4.55], [6.41, 3.05, 4.16], [6.48, 2.27, 4.25], [6.3, 2.09, 4.14],
                  [6.45, 3.23, 5.28], [6.59, 3.1, 5.06], [6.96, 2.97, 5.75], [6.29, 3.33, 5.8], [6.49, 3.19, 6.13], [7.67, 2.53, 5.94], [6.88, 2.97, 5.0], [7.35, 2.62, 5.78], [7.38, 2.52, 5.35], [5.81, 3.07, 6.26]])
NEW = np.array([[7.42, 2.29, 2.58], [6.36, 3.63, 4.17], [5.2, 3.12, 3.47], [5.64, 2.71, 4.12], [6.05, 2.96, 3.15], [4.77, 2.81, 5.43], [5.65, 2.42, 5.64], [6.22, 3.84, 3.6]])
CL = [1] * 10 + [2] * 10 + [3] * 10
# R: s <- scale(train); knn(s, scale(new, attr(s, "scaled:center"), attr(s, "scaled:scale")), factor(cl), k, prob = TRUE)
R_KNN = {1: (["2", "2", "2", "2", "2", "2", "2", "2"], [1.0] * 8),
         3: (["2", "3", "2", "2", "2", "2", "2", "3"], [1.0, 0.6666667, 1.0, 1.0, 1.0, 0.6666667, 1.0, 0.6666667]),
         5: (["2", "3", "2", "2", "2", "2", "2"], [0.8, 0.6, 0.8, 1.0, 1.0, 0.8, 1.0])}  # the 8th row is a 2–2 tie, broken at random by R


def multi(cols, names, titles=()):
    n = len(cols[0])
    return {"name": "T", "kind": "multi", "rows": n, "rowTitles": list(titles), "excluded": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in names],
            "cols": [[None] * n] + [list(c) for c in cols]}


def train_table():
    return multi([CL] + [TRAIN[:, j] for j in range(3)], ["Kind", "Length", "Width", "Depth"])


def blobs(n=15, sep=4.0, p=2, seed=5):
    rng = np.random.default_rng(seed)
    X = np.r_[rng.normal(0, 1, (n, p)), rng.normal(sep, 1, (n, p)), rng.normal(-sep, 1, (n, p))]
    return multi([[1] * n + [2] * n + [3] * n] + [X[:, j] for j in range(p)], ["Group"] + [f"V{j + 1}" for j in range(p)])


def rows(r, tab, i=0):
    return next(t for t in r["tabs"] if t["name"] == tab)["tables"][i]["rows"]


def summary(r, label):
    return next(v for k, v in rows(r, "Summary") if k == label)


class Classification(unittest.TestCase):
    def setUp(self):
        A.more_kinds()
        warnings.simplefilter("ignore")

    def test_knn_as_r(self):
        new = multi([[None] * 8] + [NEW[:, j] for j in range(3)], ["Kind", "Length", "Width", "Depth"])
        for k, (cls, prob) in R_KNN.items():
            cols, out = M.predict(train_table(), {"y": 0, "method": "knn", "k": k}, new)
            self.assertEqual(cols, ["Row", "Predicted group", "P(1)", "P(2)", "P(3)"])
            got = out[:len(cls)]
            self.assertEqual([o[1] for o in got], cls, k)
            np.testing.assert_allclose([max(float(v) for v in o[2:]) for o in got], prob, atol=1e-4)

    def test_scores_by_hand(self):
        y = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
        pred = np.array([0, 0, 1, 0, 1, 1, 2, 2, 2, 0])
        C, acc, bal, kappa, prec, rec, f1, sup = M.scores(y, pred, 3)
        self.assertEqual(C.tolist(), [[3, 1, 0], [0, 2, 1], [1, 0, 2]])
        self.assertAlmostEqual(acc, 0.7)
        self.assertAlmostEqual(bal, (3 / 4 + 2 / 3 + 2 / 3) / 3)
        pe = (4 * 4 + 3 * 3 + 3 * 3) / 100  # row totals × column totals
        self.assertAlmostEqual(kappa, (0.7 - pe) / (1 - pe))
        np.testing.assert_allclose(prec, [3 / 4, 2 / 3, 2 / 3])
        np.testing.assert_allclose(rec, [3 / 4, 2 / 3, 2 / 3])
        np.testing.assert_allclose(f1, [3 / 4, 2 / 3, 2 / 3])
        from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score
        self.assertAlmostEqual(bal, balanced_accuracy_score(y, pred))
        self.assertAlmostEqual(kappa, cohen_kappa_score(y, pred))

    def test_folds_and_confusion_matrix(self):
        r = A.run("mlclass", train_table(), [], {"y": 0, "method": "knn", "k": 3})
        conf = rows(r, "Summary", 1)
        self.assertEqual([c[0] for c in conf], ["1", "2", "3"])
        self.assertEqual([sum(int(v) for v in c[1:4]) for c in conf], [10, 10, 10])  # every row predicted once
        pr = rows(r, "Predictions")
        self.assertEqual(len(pr), 30)
        right = sum(p[3] == "Yes" for p in pr)
        self.assertEqual(right, sum(int(conf[i][i + 1]) for i in range(3)))
        self.assertEqual(summary(r, "Accuracy (cross-validated)"), f"{A.g(100 * right / 30, 4)}%")
        self.assertEqual(summary(r, "Cross-validation"), "5-fold stratified")
        # stratified: each held-out fold of 6 rows has two of each group
        from sklearn.model_selection import StratifiedKFold
        for _, te in StratifiedKFold(5, shuffle=True, random_state=1).split(TRAIN, CL):
            self.assertEqual(np.bincount(np.array(CL)[te]).tolist(), [0, 2, 2, 2])

    def test_same_seed_same_numbers(self):
        for how in ("svm", "forest", "knn"):
            o = {"y": 0, "method": how, "seed": 7, "trees": 50}
            a, b = A.run("mlclass", train_table(), [], o), A.run("mlclass", train_table(), [], o)
            self.assertEqual(a["tabs"], b["tabs"], how)
            self.assertEqual(summary(a, "Seed"), "7")
        f1 = A.run("mlclass", blobs(sep=1.2), [], {"y": 0, "method": "forest", "seed": 1, "trees": 30})
        f2 = A.run("mlclass", blobs(sep=1.2), [], {"y": 0, "method": "forest", "seed": 2, "trees": 30})
        self.assertNotEqual(rows(f1, "Importance"), rows(f2, "Importance"))  # the seed is used

    def test_clear_groups_are_found(self):
        for how, extra in (("svm", {}), ("svm", {"kernel": "linear"}), ("forest", {"trees": 50}), ("knn", {})):
            r = A.run("mlclass", blobs(), [], {"y": 0, "method": how, **extra})
            self.assertEqual(summary(r, "Accuracy (cross-validated)"), "100%", how)
            self.assertEqual(summary(r, "Cohen's kappa"), "1")
            self.assertTrue(r["checks"][0][0])
            self.assertEqual(len(r["plots"]), 3)  # confusion matrix, importance, decision regions (two predictors)

    def test_noise_is_not(self):
        rng = np.random.default_rng(2)
        n = 60
        t = multi([rng.integers(1, 3, n)] + [rng.normal(0, 1, n) for _ in range(3)], ["G", "a", "b", "c"])
        for how in ("svm", "forest", "knn"):
            r = A.run("mlclass", t, [], {"y": 0, "method": how, "trees": 50})
            acc = float(summary(r, "Accuracy (cross-validated)").rstrip("%"))
            self.assertLess(acc, 70, how)
            self.assertFalse(r["checks"][0][0], how)
            self.assertEqual(len(r["plots"]), 2)  # three predictors: no decision regions

    def test_importance_finds_the_useful_predictor(self):
        rng = np.random.default_rng(4)
        n = 40
        g = np.repeat([1, 2], n // 2)
        t = multi([g, rng.normal(0, 1, n), g * 3 + rng.normal(0, 0.5, n)], ["G", "Noise", "Signal"])
        for how in ("svm", "forest", "knn"):
            imp = rows(A.run("mlclass", t, [], {"y": 0, "method": how, "trees": 50}), "Importance")
            self.assertEqual(imp[0][0], "Signal", how)
            self.assertEqual(imp[0][3], "50")  # 5 folds × 10 shuffles
            self.assertGreater(float(imp[0][1]), 0.3)

    def test_row_titles_missing_values_and_leave_one_out(self):
        t = multi([TRAIN[:, 0], TRAIN[:, 2]], ["Length", "Depth"], ["a"] * 10 + ["b"] * 10 + ["c"] * 10)
        t["cols"][1][3] = None
        r = A.run("mlclass", t, [], {"method": "knn", "folds": "loo"})
        self.assertEqual(summary(r, "Rows used"), "29")
        self.assertEqual(summary(r, "Cross-validation"), "leave-one-out")
        self.assertEqual(rows(r, "Summary", 1)[0][0], "a")
        self.assertTrue(any("1 row with a missing value left out" in c[1] for c in r["checks"]))
        # leave-one-out with k-NN: each row predicted from all the others (scaled without it)
        from sklearn.model_selection import LeaveOneOut, cross_val_predict
        X = np.delete(TRAIN[:, [0, 2]], 3, axis=0)
        y = np.delete(np.repeat([0, 1, 2], 10), 3)
        ref = cross_val_predict(M.model({"method": "knn"}), X, y, cv=LeaveOneOut())
        self.assertEqual([p[2] for p in rows(r, "Predictions")], [["a", "b", "c"][i] for i in ref])

    def test_small_groups_and_errors(self):
        t = multi([[1, 1, 1, 2, 2, 2, 2, 2, 2, 2], list(range(10))], ["G", "x"])
        r = A.run("mlclass", t, [], {"y": 0, "method": "knn", "k": 1})
        self.assertEqual(summary(r, "Cross-validation"), "3-fold stratified")
        self.assertTrue(any("3 folds were used" in c[1] for c in r["checks"]))
        with self.assertRaises(ValueError):
            A.run("mlclass", multi([[1] * 6, list(range(6))], ["G", "x"]), [], {"y": 0})
        with self.assertRaises(ValueError):
            A.run("mlclass", multi([[1, 1, 1, 2], list(range(4))], ["G", "x"]), [], {"y": 0})
        with self.assertRaises(ValueError):
            A.run("mlclass", multi([[1, 1, 2, 2]], ["G"]), [], {"y": 0})

    def test_predict_by_title_and_position(self):
        new = multi([NEW[:, 2], NEW[:, 0], NEW[:, 1]], ["Depth", "Length", "Width"], [f"s{i}" for i in range(8)])
        new["cols"][1][7] = None
        for how in ("svm", "forest", "knn"):
            cols, out = M.predict(train_table(), {"y": 0, "method": how, "trees": 50}, new)
            self.assertEqual([o[0] for o in out], [f"s{i}" for i in range(8)])
            self.assertEqual(out[7][1:], ["—"] * 4)  # a missing predictor: no prediction
            for o in out[:7]:
                self.assertAlmostEqual(sum(float(v) for v in o[2:]), 1, places=3)
                self.assertIn(o[1], ("1", "2", "3"))
        same = multi([[None] * 8] + [NEW[:, j] for j in range(3)], ["", "", "", ""])
        a = M.predict(train_table(), {"y": 0, "method": "knn", "k": 3}, same)[1]
        self.assertEqual([o[1] for o in a], R_KNN[3][0])


if __name__ == "__main__":
    unittest.main()
