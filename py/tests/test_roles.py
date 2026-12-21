"""0.6.21 (#136, #137): which variable takes which role on a graph of many variables, and each series' own look
(made-up data)."""
import os
import sys
import unittest
import warnings

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datum import graph, viewer  # noqa: E402

RNG = np.random.default_rng(3)
N = 12
M = {"kind": "multi", "rows": N, "excluded": [[2, 2]], "rowTitles": ["ctrl"] * 6 + ["drug"] * 6,
     "sets": [{"title": t, "entry": "rep", "reps": 1, "uid": 10 + i} for i, t in enumerate("PQRS")],
     "cols": [[None] * N] + [list(RNG.random(N) * s + s) for s in (1, 10, 100, 1000)]}
W = {"kind": "matrix", "rows": 5, "excluded": [], "rowTitles": [], "sets": [{"title": t, "entry": "rep", "reps": 1} for t in ("1", "2", "3")],
     "cols": [[0.0, 1.0, 2.0, 3.0, 4.0]] + [list(RNG.random(5)) for _ in range(3)]}


def draw(t, g):
    fig, ax, leg, _ = graph.figure(t, g)
    fig.canvas.draw()
    return fig, ax, leg


class Roles(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_view_puts_roles_first(self):
        t, _, sm, _ = graph.role_view(M, {"column": "bubble", "roles": [12, 0, 10]})
        self.assertEqual([s["title"] for s in t["sets"]], ["R", "Q", "P", "S"])  # R on X, the next one on Y, P the size
        self.assertEqual(sm, [2, 1, 0, 3])
        t, g, sm, cm = graph.role_view(M, {"column": "scatter", "order": [2, 0]})
        self.assertEqual((sm, cm), ([2, 0, 1, 3], [0, 3, 1, 2, 4]))
        self.assertEqual(t["excluded"], [[2, 3]])  # the left-out cell follows its column
        self.assertEqual(g["sets"][1]["color"], graph.palette({}, 4)[-1])  # P keeps its colour (X's, unused)
        self.assertEqual(g["sets"][2]["color"], graph.palette({}, 4)[0])  # Q, the first Y, keeps the first colour
        self.assertEqual(graph.role_view(M, {"column": "bubble"})[2], None)  # nothing moves: the table as it is

    def test_hidden_and_order(self):
        t, _, sm, _ = graph.role_view(M, {"column": "parallel", "sets": [{}, {"show": False}], "order": [3, 2]})
        self.assertEqual(sm, [3, 2, 0])

    def test_scatter3d_axes_follow_roles(self):
        _, ax, _ = draw(M, {"column": "scatter3d", "roles": [13, 12, 11, -2]})
        self.assertEqual((ax.get_xlabel(), ax.get_ylabel(), ax.get_zlabel()), ("S", "R", "Q"))
        self.assertFalse(any(a.get_label() == "<colorbar>" for a in ax.figure.axes))  # colour: none

    def test_colour_by_groups(self):
        for col in ("scatter3d", "bubble"):
            _, _, leg = draw(M, {"column": col, "roles": [0, 0, 0, -1]})
            self.assertEqual([x.get_text() for x in leg.get_texts()], ["ctrl", "drug"], col)
        self.assertEqual([r[0] for r in viewer.mesh(M, {"column": "scatter3d", "roles": [0, 0, 0, -1]})["legend"]], ["ctrl", "drug"])

    def test_hover_reports_the_tables_own_sets(self):
        a = graph.render(M, {"column": "scatter"})["points"]
        b = graph.render(M, {"column": "scatter", "order": [2, 1, 0, 3]})["points"]  # R on X now
        self.assertEqual({p[0] for p in a if p}, {1, 2, 3})
        self.assertEqual({p[0] for p in b if p}, {1, 0, 3})  # each point names the table's own data set

    def test_waterfall_curves(self):
        a = graph.render(W, {"column": "waterfall3d"})["svg"]
        b = graph.render(W, {"column": "waterfall3d", "sets": [{}, {"show": False}]})["svg"]
        c = graph.render(W, {"column": "waterfall3d", "sets": [{"color": "#FF0000"}]})["svg"]
        self.assertNotEqual(a, b)
        self.assertIn("#ff0000", c.lower())
        self.assertEqual(len(viewer.mesh(W, {"column": "waterfall3d", "sets": [{}, {"show": False}]})["parts"]), 2)

    def test_trisurf_colours(self):
        svg = graph.render(M, {"column": "trisurf", "sets": [{}, {}, {"color": "#00FF00"}, {"color": "#0000FF"}]})["svg"].lower()
        self.assertIn("#0000ff", svg)


if __name__ == "__main__":
    unittest.main()
