"""0.4.64 (B47): peak baselines: asymmetric least squares (checked against the pybaselines package's asls, computed
outside the app), the rolling ball and anchor points (found, or placed by hand and dragged on the graph)."""
import unittest

import numpy as np

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, graph, signal  # noqa: E402

X = np.arange(0, 100.5, 0.5)
BG = 5 + 0.05 * X + 3 * np.exp(-X / 30)
Y = BG + 20 * np.exp(-((X - 30) / 2) ** 2) + 12 * np.exp(-((X - 65) / 3) ** 2) + 0.1 * np.sin(7.3 * X)


def table(y=Y):
    return {"kind": "xy", "rows": len(X), "sets": [{"title": "S", "entry": "rep", "reps": 1}], "excluded": [], "cols": [X.tolist(), list(y)], "rowTitles": [], "xTitle": "X"}


class Baselines(unittest.TestCase):
    def setUp(self):
        A.more_kinds()

    def test_asymmetric_least_squares_as_the_reference(self):
        # pybaselines 1.2.1, whittaker.asls(y, lam, p, max_iter=200, tol=0), at points 0, 60, 100, 130, 200
        for lam, p, ref in ((1e5, 0.01, [7.234352, 7.659945, 8.086452, 8.605654, 9.885769]), (1e3, 0.05, [7.91831, 8.947907, 7.636454, 10.235139, 10.074814])):
            b = signal.als(Y, lam, p)
            np.testing.assert_allclose(b[[0, 60, 100, 130, 200]], ref, atol=2e-6)

    def test_rolling_ball_stays_under_narrow_peaks(self):
        y = np.full_like(X, 3.0) + 20 * np.exp(-((X - 50) / 2) ** 2)
        b = signal.ball(y, 0.1)
        np.testing.assert_allclose(b[np.abs(X - 50) > 8], 3.0, atol=1e-9)  # flat away from the peak
        self.assertLess(float(b.max()), 3.5)  # a ball wider than the peak only touches its foot
        self.assertTrue(np.all(signal.ball(Y, 0.1) <= Y + 1e-12))

    def test_anchors_found_and_placed(self):
        line = 2 + 0.1 * X
        np.testing.assert_allclose(signal.baseline(X, line, "anchors"), line, atol=1e-9)  # no peaks: the line itself
        b = signal.baseline(X, Y, "anchors")
        off = (np.abs(X - 30) > 10) & (np.abs(X - 65) > 12)
        self.assertLess(float(np.max(np.abs(b - BG)[off])), 0.25)
        mine = [[0, 1.0], [100, 11.0]]
        np.testing.assert_allclose(signal.baseline(X, Y, "anchors", o={"interp": "line"}, anchors=mine), 1 + 0.1 * X)

    def test_peaks_with_each_baseline_and_dips(self):
        for how in ("als", "ball", "anchors"):
            r = A.run("peaks", table(), [0], {"baseline": how})
            rows = r["tabs"][0]["tables"][0]["rows"]
            self.assertEqual([round(float(x[2])) for x in rows], [30, 65], how)
            self.assertAlmostEqual(float(rows[0][3]), 20, delta=0.6, msg=how)
            r = A.run("peaks", table(list(2 * BG - Y)), [0], {"baseline": how, "direction": "down"})  # the curve turned over
            self.assertEqual(len(r["tabs"][0]["tables"][0]["rows"]), 2, how)

    def test_placed_anchors_win_and_the_graph_offers_handles(self):
        o = {"baseline": "anchors", "interp": "line", "anchors": {"0": [[0, 1.0], [50, 6.0], [100, 11.0]]}}
        r = A.run("peaks", table(), [0], o)
        np.testing.assert_allclose(r["curves"][0]["y"], 1 + 0.1 * X)
        self.assertEqual(r["curves"][0]["handles"], [[0.0, 1.0], [50.0, 6.0], [100.0, 11.0]])
        g = graph.render(table(), {"overlays": [7]}, [{"id": 7, "kind": "peaks", "sets": [0], "options": o}])
        self.assertEqual([h[:2] for h in g["handles"]], [[7, 0]] * 3)
        g = graph.render(table(), {"overlays": [7]}, [{"id": 7, "kind": "peaks", "sets": [0], "options": {"baseline": "anchors"}}])
        self.assertGreaterEqual(len(g["handles"]), 8)  # found ones, ready to drag
        self.assertEqual(graph.render(table(), {}, [])["handles"], [])


if __name__ == "__main__":
    unittest.main()
