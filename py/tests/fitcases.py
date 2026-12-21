"""Made-up tables and graphs of every kind, for the "everything inside its picture" check (0.6.19, #133)."""
import numpy as np

RNG = np.random.default_rng(7)


def sets(names, reps=1):
    return [{"title": n, "entry": "rep", "reps": reps} for n in names]


def cases():
    xy = {"kind": "xy", "rows": 9, "excluded": [], "rowTitles": [], "sets": sets(["Control", "Treated", "Recovery"]), "cols": [list(range(9))] + [list(RNG.random(9) * 5 + 1) for _ in range(3)]}
    col = {"kind": "column", "rows": 11, "excluded": [], "rowTitles": [], "sets": sets(["Group A", "Group B", "Group C", "Group D"]), "cols": [[None] * 11] + [list(RNG.normal(m, 1, 11)) for m in (4, 6, 9, 5)]}
    grp = {"kind": "grouped", "rows": 4, "excluded": [], "rowTitles": ["Day 1", "Day 3", "Day 7", "Day 14"], "sets": sets(["Low", "Mid", "High"], 3), "cols": [[None] * 4] + [list(RNG.random(4) * 10 + 10) for _ in range(9)]}
    parts = {"kind": "parts", "rows": 6, "excluded": [], "rowTitles": ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"], "sets": sets(["Whole"]), "cols": [[None] * 6, [5.0, 3, 2, 1, 0.5, 0.4]]}
    multi = {"kind": "multi", "rows": 16, "excluded": [], "rowTitles": [], "sets": sets(["V", "W", "X", "Y", "Z"]), "cols": [[None] * 16] + [list(RNG.random(16) * s) for s in (70, 45, 60, 55, 4)]}
    mat = {"kind": "matrix", "rows": 6, "excluded": [], "rowTitles": [], "sets": sets([str(k) for k in range(5)]), "cols": [list(np.arange(6.0))] + [list(np.sin(np.arange(6) + k)) for k in range(5)]}
    surv = {"kind": "survival", "rows": 12, "excluded": [], "rowTitles": [], "sets": sets(["Arm A", "Arm B"]), "cols": [list(np.arange(1.0, 13))] + [[1, 0, 1, 1, None, 1, None, 0, 1, None, 1, 1], [None, 1, None, 0, 1, None, 1, None, 0, 1, None, 1]]}
    out = []
    for t, kinds in ((xy, ["scatter", "waterfall"]), (col, ["scatter", "bars", "box", "violin", "taylor"]), (grp, ["bars", "stacked", "percent", "lines", "heatmap", "radar", "bars3d"]),
                     (parts, ["pie", "donut", "percent"]), (multi, ["scatter", "bubble", "scatter3d", "trisurf", "line3d", "ternary", "taylor"]),
                     (mat, ["contour", "heatmap", "surface", "wireframe", "bars3d", "waterfall3d"]), (surv, [""])):
        for k in kinds:
            out.append((t, {"column": k}))
    out.append((xy, {"polar": True}))
    out.append((col, {"column": "bars", "horizontal": True}))
    return out


LONG = {"title": "A rather long title for a small graph", "subtitle": "with a subtitle under it", "legend": {"show": True, "loc": "outside", "title": "Legend title", "frame": True}}
