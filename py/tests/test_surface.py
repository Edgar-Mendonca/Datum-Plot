"""3D and surface fits (A10, B26, D11) against surfaces known by construction: an exact quadratic
(coefficients and its maximum), a 2D Gaussian peak (centre and widths), and the matrix, polar and
broken column graphs drawing. Run: python -m unittest discover -s py/tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datum import analysis as A, graph  # noqa: E402

XS, YS = np.linspace(0, 10, 11), np.array([0, 2, 4, 6, 8])


def matrix(f):
    """X down the rows, Y values as the data sets' titles, Z in the cells."""
    return {"name": "M", "kind": "matrix", "rows": len(XS), "xTitle": "X", "yTitle": "Hardness", "yUnits": "HV", "excluded": [],
            "sets": [{"title": f"{y:g}", "entry": "rep", "reps": 1} for y in YS], "cols": [list(XS)] + [[float(f(x, y)) for x in XS] for y in YS]}


class Surfaces(unittest.TestCase):
    def test_quadratic_coefficients_and_maximum(self):
        f = lambda x, y: 50 + 4 * x + 6 * y - 0.4 * x * x + 0.1 * x * y - 0.5 * y * y
        r = A.run("surface", matrix(f), [], {"model": "quad"})
        p = [float(row[1]) for row in r["tabs"][0]["tables"][0]["rows"]]
        self.assertTrue(np.allclose(p, [50, 4, 6, -0.4, 0.1, -0.5], atol=1e-6))
        sp = {row[0]: row[1] for row in r["tabs"][0]["tables"][2]["rows"]}
        H = np.array([[-0.8, 0.1], [0.1, -1.0]])
        xs, ys = np.linalg.solve(H, [-4, -6])
        self.assertEqual(sp["Kind"], "maximum")
        self.assertAlmostEqual(float(sp["x"]), xs, 3)
        self.assertAlmostEqual(float(sp["y"]), ys, 3)
        self.assertEqual(len(r["surface"]["z"]), 40)

    def test_gaussian_peak(self):
        f = lambda x, y: 200 + 80 * np.exp(-((x - 4.5) ** 2 / (2 * 1.5 ** 2) + (y - 3.0) ** 2 / (2 * 2.0 ** 2)))
        r = A.run("surface", matrix(f), [], {"model": "gauss"})
        p = {row[0]: float(row[1]) for row in r["tabs"][0]["tables"][0]["rows"]}
        self.assertAlmostEqual(p["Centre x0"], 4.5, 3)
        self.assertAlmostEqual(p["Centre y0"], 3.0, 3)
        self.assertAlmostEqual(abs(p["Width σx"]), 1.5, 3)
        self.assertAlmostEqual(p["Height A"], 80, 2)

    def test_three_columns_of_a_table_of_many_variables(self):
        rng = np.random.default_rng(2)
        x, y = rng.uniform(0, 5, 30), rng.uniform(0, 5, 30)
        z = 3 + 2 * x - y
        t = {"name": "T", "kind": "multi", "rows": 30, "excluded": [], "sets": [{"title": n, "entry": "rep", "reps": 1} for n in "xyz"], "cols": [[None] * 30, list(x), list(y), list(z)]}
        r = A.run("surface", t, [], {"model": "plane"})
        self.assertEqual([row[1] for row in r["tabs"][0]["tables"][0]["rows"]], ["3", "2", "-1"])
        self.assertNotIn("surface", r)


class Graphs3D(unittest.TestCase):
    def test_matrix_kinds_and_fit_overlay(self):
        t = matrix(lambda x, y: x * y)
        for kind in ("contour", "heatmap", "surface", "wireframe"):
            out = graph.render(t, {"column": kind, "palette": "magma"}, [{"kind": "surface", "options": {"model": "quad"}}])
            self.assertIn("<svg", out["svg"], kind)
            self.assertIn("HV", out["svg"], kind)  # the colour bar or Z axis title

    def test_shading_shadows_and_surfaces_from_points(self):
        """D46: lit facets differ from flat ones; shadows sit on a floor under the data, Z numbers stay in the data;
        a surface from scattered points is Delaunay triangles through every point."""
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        from test_special import multi
        t = matrix(lambda x, y: 50 * np.exp(-((x - 5) ** 2 / 8 + (y - 4) ** 2 / 6)))
        lit = graph.figure(t, {"column": "surface"})[1]
        flat = graph.figure(t, {"column": "surface", "flat": True})[1]
        fc = lambda ax: [c for c in ax.collections if isinstance(c, Poly3DCollection)][0].get_facecolor()
        self.assertGreater(np.ptp(fc(lit)[:, :3].sum(axis=1)), 0)
        self.assertFalse(np.allclose(fc(lit), fc(flat)), "light shading changes the colours")
        ax = graph.figure(t, {"column": "surface", "shadows": True})[1]
        lo, hi = ax.get_zlim()
        self.assertLess(lo, 0, "the floor is under the lowest Z")
        self.assertTrue(all(0 - 1e-9 <= v <= 50 + 1e-6 for v in ax.get_zticks()), list(ax.get_zticks()))
        self.assertIn("<svg", graph.render(t, {"column": "wireframe", "shadows": True})["svg"])
        rng = np.random.default_rng(3)
        x, y = rng.uniform(0, 10, 40), rng.uniform(0, 8, 40)
        m = multi([[a, b, a + b] for a, b in zip(x, y)], ["X", "Y", "Z"])
        f, ax, _, _ = graph.figure(m, {"column": "trisurf", "shadows": True, "elev": 20, "azim": 45})
        self.assertEqual((ax.name, ax.elev, ax.azim), ("3d", 20, 45))
        from matplotlib.tri import Triangulation
        tris = [c for c in ax.collections if isinstance(c, Poly3DCollection) and len(c.get_facecolor()) == len(Triangulation(x, y).triangles)]
        self.assertEqual(len(tris), 1, "one triangle per Delaunay triangle")
        with self.assertRaises(ValueError):
            graph.figure(multi([[1, 1, 1], [2, 2, 2], [3, 3, 3]], ["X", "Y", "Z"]), {"column": "trisurf"})

    def test_lines_bars_and_several_surfaces(self):
        """D47: a 3D line in row order (coloured by a fourth variable); 3D bars as tall as the grouped table's means
        and the matrix's Z; several Z variables make several surfaces in one collection, with a legend."""
        from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
        from test_special import multi
        s = np.linspace(0, 6, 30)
        f, ax, _, _ = graph.figure(multi([[np.cos(a), np.sin(a), a, a * 2] for a in s], ["X", "Y", "Z", "T"]), {"column": "line3d"})
        lc = [c for c in ax.collections if isinstance(c, Line3DCollection)][0]
        self.assertEqual(len(lc._segments3d), 29)
        self.assertTrue(np.allclose(lc.get_array(), (s[:-1] + s[1:])))  # the mean of each segment's ends, × 2
        f, ax, _, _ = graph.figure(multi([[0, 0, 0], [1, 1, 1], [2, 0, 3]], ["X", "Y", "Z"]), {"column": "line3d"})
        self.assertTrue(np.allclose(ax.get_lines()[0].get_data_3d()[2], [0, 1, 3]))
        rows = [[1.0, 3.0, 10.0, 12.0], [2.0, 4.0, 20.0, 22.0]]
        g = {"kind": "grouped", "rows": 2, "rowTitles": ["Low", "High"], "excluded": [], "cols": [[None] * 2] + [[r[q] for r in rows] for q in range(4)], "yTitle": "Y",
             "sets": [{"title": "A", "entry": "rep", "reps": 2}, {"title": "B", "entry": "rep", "reps": 2}]}
        f, ax, _, _ = graph.figure(g, {"column": "bars3d"})
        bars = [c for c in ax.collections if isinstance(c, Poly3DCollection)][0]
        self.assertEqual(len(bars.get_facecolor()), 4 * 6, "four bars of six faces")
        self.assertEqual([x.get_text() for x in ax.get_xticklabels()], ["Low", "High"])
        self.assertAlmostEqual(ax.get_zlim()[1], 21 * 1.05, places=6)  # the tallest mean, (20 + 22) / 2
        t = matrix(lambda x, y: x + y)
        ax = graph.figure(t, {"column": "bars3d"})[1]
        self.assertEqual(len([c for c in ax.collections if isinstance(c, Poly3DCollection)][0].get_facecolor()), len(XS) * len(YS) * 6)
        rng = np.random.default_rng(5)
        x, y = rng.uniform(0, 1, 30), rng.uniform(0, 1, 30)
        f, ax, leg, _ = graph.figure(multi([[a, b, a, b, a * b] for a, b in zip(x, y)], ["X", "Y", "P", "Q", "R"]), {"column": "trisurf"})
        polys = [c for c in ax.collections if isinstance(c, Poly3DCollection)]
        from matplotlib.tri import Triangulation
        self.assertEqual((len(polys), len(polys[0].get_facecolor())), (1, 3 * len(Triangulation(x, y).triangles)))
        self.assertEqual([x.get_text() for x in leg.get_texts()], ["P", "Q", "R"])

    def test_viewer_mesh(self):
        """D48: the 3D viewer's shapes: two triangles per grid cell with values, colours per vertex, ticks inside each
        axis's range; bars as boxes; a legend for several surfaces; other graphs refused."""
        from datum import viewer
        from test_special import multi
        t = matrix(lambda x, y: x * y)
        t["cols"][1][3] = None  # one missing value: its four cells have no triangles
        m = viewer.mesh(t, {"column": "surface", "elev": 15, "azim": 40})
        part = m["parts"][0]
        self.assertEqual((m["elev"], m["azim"], part["kind"]), (15, 40, "tris"))
        self.assertEqual(len(part["idx"]), 6 * ((len(XS) - 1) * (len(YS) - 1) - 2))
        self.assertEqual(len(part["pos"]), len(part["col"]))
        for k in "xyz":
            a = m["axes"][k]
            self.assertTrue(all(a["min"] - 1e-9 <= v <= a["max"] + 1e-9 for v, _ in a["ticks"]), k)
        self.assertEqual(m["colorbar"]["title"], "Hardness (HV)")
        self.assertEqual(viewer.mesh(t, {"column": "wireframe"})["parts"][0]["kind"], "wire")
        b = viewer.mesh(matrix(lambda x, y: x + y), {"column": "bars3d"})
        self.assertEqual(len(b["parts"][0]["pos"]), len(XS) * len(YS) * 36 * 3, "a box of 12 triangles per cell")
        self.assertEqual([s for _, s in b["axes"]["y"]["ticks"]], ["0", "2", "4", "6", "8"])
        rng = np.random.default_rng(2)
        x, y = rng.uniform(0, 1, 20), rng.uniform(0, 1, 20)
        s = viewer.mesh(multi([[a, c, a, c] for a, c in zip(x, y)], ["X", "Y", "P", "Q"]), {"column": "trisurf"})
        self.assertEqual([n for n, _ in s["legend"]], ["P", "Q"])
        self.assertEqual([p["kind"] for p in viewer.mesh(multi([[0, 0, 0], [1, 1, 1]], ["X", "Y", "Z"]), {"column": "line3d"})["parts"]], ["line", "points"])
        with self.assertRaises(ValueError):
            viewer.mesh(t, {"column": "contour"})

    def test_waterfall3d(self):
        """D49: a 3D waterfall: one curve per Y value (a line in the viewer, coloured by Y), missing values left out."""
        from datum import viewer, three
        t = matrix(lambda x, y: x * y)
        t["cols"][1][3] = None
        m = viewer.mesh(t, {"column": "waterfall3d"})
        self.assertEqual([p["kind"] for p in m["parts"]], ["line"] * len(YS))
        self.assertEqual(len(m["parts"][0]["pos"]), 3 * (len(XS) - 1), "the missing value is left out")
        self.assertNotEqual(m["parts"][0]["col"][:3], m["parts"][-1]["col"][:3], "each curve in its colour")
        self.assertEqual(m["colorbar"]["min"], min(YS))
        self.assertIn("<svg", graph.render(t, {"column": "waterfall3d"})["svg"])

    def test_polar_and_broken_column_graph(self):
        from test_analysis import xy
        out = graph.render(xy([0, 90, 180, 270], [1, 2, 1, 2]), {"polar": True})
        self.assertIn("<svg", out["svg"])
        from test_groups import col
        out = graph.render(col([1, 2, 3], [2, 3, 4], [100, 110, 120]), {"column": "bars", "y": {"breakFrom": 10, "breakTo": 90}})
        self.assertEqual(len([p for p in out["points"] if p]), 3)
        self.assertIn("<svg", out["svg"])
