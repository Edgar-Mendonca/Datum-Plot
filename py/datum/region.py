"""Region tools (E5): drag over part of a graph for the statistics, area, straight-line fit and highest
point of each curve between two X values."""
import math

import numpy as np
from scipy import stats as st

from .analysis import g, name_of, points


def view(table):
    """Worksheets and tables of many variables seen as XY tables, as their graphs draw them."""
    if table.get("kind") == "sheet":
        from .sheet import sheet_view
        return sheet_view(table)
    if table.get("kind") == "multi":
        from .regress import xy_view
        return xy_view(table)
    return table


def region(table, x0, x1, y0=None, y1=None):
    t = view(table)
    lo, hi = sorted((float(x0), float(x1)))
    rows = []
    for k in range(len(t["sets"])):
        if k in t.get("hidden", []) or (t.get("fromMulti") and k == 0):
            continue
        x, y, _ = points(t, k, {"points": "each", "xmin": lo, "xmax": hi})
        if y0 is not None and y1 is not None:
            a, b = sorted((float(y0), float(y1)))
            m = (y >= a) & (y <= b)
            x, y = x[m], y[m]
        if not len(x):
            continue
        i = np.argsort(x, kind="stable")
        x, y = x[i], y[i]
        n = len(y)
        ux, uy = (np.unique(x), np.array([y[x == v].mean() for v in np.unique(x)])) if n > 1 else (x, y)
        area = float(np.trapezoid(uy, ux)) if len(ux) > 1 else 0.0
        fit = st.linregress(x, y) if n > 2 and np.ptp(x) > 0 else None
        j = int(np.argmax(y))
        rows.append([name_of(t, k), g(n), g(float(y.mean()), 5), g(float(y.std(ddof=1)), 4) if n > 1 else "—", f"{g(float(y.min()), 4)} to {g(float(y.max()), 4)}", g(area, 5),
                     f"{g(fit.slope, 4)} (R² {g(fit.rvalue ** 2, 3)})" if fit else "—", f"{g(float(y[j]), 4)} at {g(float(x[j]), 4)}"])
    return {"x0": lo, "x1": hi, "columns": ["Data set", "Points", "Mean Y", "SD", "Range of Y", "Area", "Slope", "Highest"], "rows": rows}


MODES = ("stats", "integrate", "fit", "peaks", "fft")


def gadget(table, x0, x1, y0=None, y1=None, mode="stats", model="line"):
    """0.4.66 (E12): the region on the graph, worked out for its panel while it moves: `mode` stats (as `region`),
    integrate, fit (`model`: line or any library model), peaks or fft, for each data set between x0 and x1. Returns
    the panel's table, and curves ([set, xs, ys]) and marks ([set, x, y, label]) the window draws over the graph."""
    if mode not in MODES[1:]:
        return {**region(table, x0, x1, y0, y1), "curves": [], "marks": []}
    from . import analysis as A
    from .signal import even, series
    A.more_kinds()
    t = view(table)
    lo, hi = sorted((float(x0), float(x1)))
    o = {"xmin": lo, "xmax": hi}
    rows, curves, marks, cols = [], [], [], []
    for k in range(len(t["sets"])):
        if k in t.get("hidden", []) or (t.get("fromMulti") and k == 0):
            continue
        name = name_of(t, k)
        x, y = series(t, k, o)
        if mode == "integrate":
            cols = ["Data set", "From X", "To X", "Area", "Area above the line joining the ends", "Mean Y (area ÷ width)"]
            if len(x) < 2:
                continue
            area = float(np.trapezoid(y, x))
            chord = (y[0] + y[-1]) / 2 * (x[-1] - x[0])
            rows.append([name, g(x[0], 5), g(x[-1], 5), g(area, 5), g(area - chord, 5), g(area / (x[-1] - x[0]), 5)])
            curves.append([k, [float(x[0]), *map(float, x), float(x[-1])], [0.0, *map(float, y), 0.0]])
        elif mode == "fft":
            cols = ["Data set", "Points", "Strongest frequency", "Period", "Amplitude", "Next strongest"]
            if len(x) < 8:
                continue
            xe, ye, _ = even(x, y)
            f = np.fft.rfftfreq(len(ye), float(xe[1] - xe[0]))
            a = 2 * np.abs(np.fft.rfft(ye - ye.mean())) / len(ye)
            top = 1 + np.argsort(-a[1:])[:2]
            rows.append([name, g(len(x)), g(f[top[0]], 4), g(1 / f[top[0]], 4), g(a[top[0]], 4), f"{g(f[top[1]], 4)} (amplitude {g(a[top[1]], 4)})" if len(top) > 1 else "—"])
        else:
            if len(x) < (5 if mode == "peaks" else 3):
                continue
            try:
                if mode == "peaks":
                    r = A.run("peaks", t, [k], {**o, "baseline": "line"})
                else:
                    r = A.run("linear", t, [k], o) if model == "line" else A.run("fit", t, [k], {**o, "model": model, "bands": "none", "label": False})
            except Exception as e:
                rows.append([name, f"— ({str(e)[:80]})"]); continue
            tb = r["tabs"][0]["tables"][0]
            if mode == "peaks":
                cols = tb["columns"]
                rows += tb["rows"]
                for c in r["curves"]:
                    marks += [[k, m[0], m[1], m[2]] for m in c.get("marks", [])]
                    curves.append([k, c["x"], c["y"]])  # the baseline
            else:
                cols = ["Data set"] + tb["columns"]
                rows += [[name] + row for row in tb["rows"]]
                curves += [[k, c["x"], c["y"]] for c in r["curves"] if not c.get("dash")]
    return {"x0": lo, "x1": hi, "columns": cols or ["Data set"], "rows": rows, "curves": curves, "marks": marks}
