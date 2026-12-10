"""Matrix tools (A30, 0.4.70): gridding scattered X, Y, Z points into a matrix (linear, cubic, nearest or radial basis),
and on a matrix table: transpose, mirror, rotate by 90° steps about the grid's centre, expand (finer, interpolated),
shrink (block means), crop, and the profile of Z along a line (a new XY table). Each gives a new table."""
import math

import numpy as np

from .analysis import g, result
from .graph import matrix_grid
from .stats import value


def matrix_table(t, name, x, y, Z):
    """A matrix table: X down the rows, one data set per Y (its title the Y value), Z[y, x] in the cells."""
    cell = lambda v: None if not np.isfinite(v) else float(v)
    return {"name": name[:80], "kind": "matrix", "xTitle": t.get("xTitle", "X"), "xUnits": t.get("xUnits", ""), "yTitle": t.get("yTitle", "Y"), "yUnits": t.get("yUnits", ""),
            "rows": len(x), "rowTitles": [], "sets": [{"title": f"{float(v):.10g}", "entry": "rep", "reps": 1} for v in y],  # Y lives in the titles: 10 digits survive round trips
            "cols": [[float(v) for v in x]] + [[cell(v) for v in Z[j]] for j in range(len(y))]}


def title_of(t, c):
    """The title of grid column c: the X title, or its data set's."""
    from .analysis import name_of
    from .stats import set_columns
    if c == 0:
        return t.get("xTitle") or "X"
    return next((name_of(t, k) for k, (c0, w) in enumerate(set_columns(t)) if c0 <= c < c0 + w), "Y")


def interp(x, y, Z, method="linear"):
    """A function (xs, ys) → Z on the grid, NaN outside it (empty cells stay empty)."""
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((y, x), Z, method=method if len(x) > 3 and len(y) > 3 else "linear", bounds_error=False, fill_value=np.nan)
    return lambda xs, ys: f(np.column_stack([np.ravel(ys), np.ravel(xs)])).reshape(np.shape(xs))


def matrixtools(table, ks, o):
    t = table
    op = o.get("op") or ("transpose" if t.get("kind") == "matrix" else "grid")
    tname = t.get("name", "Data")
    new, ans = None, ""
    if op == "grid":
        ex = {tuple(e) for e in t.get("excluded", [])}
        cx, cy, cz = (o.get(k) for k in ("x", "y", "z"))
        if None in (cx, cy, cz) or "" in (cx, cy, cz):
            raise ValueError("Choose the columns that hold X, Y and Z.")
        pts = [(value(t, r, int(cx), ex), value(t, r, int(cy), ex), value(t, r, int(cz), ex)) for r in range(int(t.get("rows") or 0))]
        pts = np.array([p for p in pts if None not in p], float).reshape(-1, 3)
        if len(pts) < 4:
            raise ValueError("Gridding needs at least four points with X, Y and Z.")
        nx, ny = (max(3, min(400, int(o.get(k) or 30))) for k in ("nx", "ny"))
        x = np.linspace(pts[:, 0].min(), pts[:, 0].max(), nx)
        y = np.linspace(pts[:, 1].min(), pts[:, 1].max(), ny)
        X, Y = np.meshgrid(x, y)
        how = o.get("method") or "linear"
        if how == "rbf":
            from scipy.interpolate import RBFInterpolator
            sx, sy = np.ptp(pts[:, 0]) or 1, np.ptp(pts[:, 1]) or 1  # on scaled axes, so X and Y in different units weigh alike
            f = RBFInterpolator(pts[:, :2] / [sx, sy], pts[:, 2], kernel="thin_plate_spline", smoothing=float(o.get("smooth") or 0))
            Z = f(np.column_stack([X.ravel() / sx, Y.ravel() / sy])).reshape(X.shape)
        else:
            from scipy.interpolate import griddata
            Z = griddata((pts[:, 0] / (np.ptp(pts[:, 0]) or 1), pts[:, 1] / (np.ptp(pts[:, 1]) or 1)), pts[:, 2],
                         (X / (np.ptp(pts[:, 0]) or 1), Y / (np.ptp(pts[:, 1]) or 1)), method=how if how in ("linear", "cubic", "nearest") else "linear")
        new = matrix_table(t, f"{tname} gridded", x, y, Z)
        new["xTitle"], new["yTitle"] = title_of(t, int(cx)), title_of(t, int(cy))
        empty = int(np.sum(~np.isfinite(Z)))
        ans = f"{len(pts)} points onto a {nx} × {ny} grid ({ {'linear': 'linear', 'cubic': 'cubic', 'nearest': 'nearest point', 'rbf': 'radial basis (thin-plate spline)'}.get(how, how) } interpolation)" \
              + (f"; {empty} cells outside the points stay empty" if empty else "") + "."
    else:
        if t.get("kind") != "matrix":
            raise ValueError("This works on a matrix table (Z on an X–Y grid). To make one from scattered X, Y, Z points, choose Grid.")
        x, y, Z = matrix_grid(t)
        if not len(x) or not len(y):
            raise ValueError("The matrix is empty.")
        cx, cy = (x[0] + x[-1]) / 2, (y[0] + y[-1]) / 2
        if op == "transpose":
            new = matrix_table(t, f"{tname} transposed", y, x, Z.T)
            new["xTitle"], new["yTitle"] = t.get("yTitle", "Y"), t.get("xTitle", "X")
            ans = f"X and Y swapped: {len(y)} rows × {len(x)} columns."
        elif op == "flip":
            if o.get("axis") == "y":
                new = matrix_table(t, f"{tname} mirrored in Y", x, y, Z[::-1, :])
            else:
                new = matrix_table(t, f"{tname} mirrored in X", x, y, Z[:, ::-1])
            ans = f"Mirrored {'top to bottom' if o.get('axis') == 'y' else 'left to right'}, on the same X and Y."
        elif op == "rotate":
            turn = int(o.get("angle") or 90) % 360
            if turn == 180:
                new = matrix_table(t, f"{tname} rotated 180°", x, y, Z[::-1, ::-1])
            elif turn in (90, 270):  # about the grid's centre: (x, y) → (cx − (y − cy), cy + (x − cx)) counterclockwise
                if turn == 90:
                    nx_, ny_, Zr = cx - (y[::-1] - cy), cy + (x - cx), Z[::-1, :].T
                else:
                    nx_, ny_, Zr = cx + (y - cy), cy - (x[::-1] - cx), Z[:, ::-1].T
                new = matrix_table(t, f"{tname} rotated {turn}°", nx_, ny_, Zr)
            else:
                raise ValueError("Rotate by 90, 180 or 270 degrees.")
            ans = f"Rotated {turn}° counterclockwise about the centre of the grid ({g(cx, 4)}, {g(cy, 4)})."
        elif op == "expand":
            k = max(2, min(10, int(o.get("factor") or 2)))
            xe, ye = np.linspace(x[0], x[-1], (len(x) - 1) * k + 1), np.linspace(y[0], y[-1], (len(y) - 1) * k + 1)
            XE, YE = np.meshgrid(xe, ye)
            new = matrix_table(t, f"{tname} expanded ×{k}", xe, ye, interp(x, y, Z, o.get("method") or "linear")(XE, YE))
            ans = f"{len(x)} × {len(y)} → {len(xe)} × {len(ye)}, the new cells by {o.get('method') or 'linear'} interpolation."
        elif op == "shrink":
            k = max(2, min(50, int(o.get("factor") or 2)))
            nx_, ny_ = len(x) // k, len(y) // k
            if nx_ < 1 or ny_ < 1:
                raise ValueError(f"The matrix is smaller than {k} × {k}.")
            with np.errstate(all="ignore"):
                Zs = np.nanmean(Z[:ny_ * k, :nx_ * k].reshape(ny_, k, nx_, k), axis=(1, 3))
            new = matrix_table(t, f"{tname} shrunk ÷{k}", x[:nx_ * k].reshape(nx_, k).mean(1), y[:ny_ * k].reshape(ny_, k).mean(1), Zs)
            ans = f"{len(x)} × {len(y)} → {nx_} × {ny_}: each cell the mean of a {k} × {k} block" + (" (the last rows or columns that do not fill a block are left out)" if len(x) % k or len(y) % k else "") + "."
        elif op == "crop":
            lo = lambda k_, d: float(o[k_]) if o.get(k_) not in (None, "") else d
            mx = (x >= lo("xmin", -math.inf)) & (x <= lo("xmax", math.inf))
            my = (y >= lo("ymin", -math.inf)) & (y <= lo("ymax", math.inf))
            if not mx.any() or not my.any():
                raise ValueError("No cell lies inside those limits.")
            new = matrix_table(t, f"{tname} cropped", x[mx], y[my], Z[np.ix_(my, mx)])
            ans = f"{int(mx.sum())} × {int(my.sum())} of {len(x)} × {len(y)} cells kept."
        elif op == "profile":
            p = [float(o[k_]) if o.get(k_) not in (None, "") else d for k_, d in (("x0", x[0]), ("y0", y[0]), ("x1", x[-1]), ("y1", y[-1]))]
            n = max(2, min(2000, int(o.get("n") or 100)))
            s = np.linspace(0, 1, n)
            px, py = p[0] + (p[2] - p[0]) * s, p[1] + (p[3] - p[1]) * s
            z = interp(x, y, Z)(px, py)
            dist = s * math.hypot(p[2] - p[0], p[3] - p[1])
            new = {"name": f"{tname} profile", "kind": "xy", "xTitle": "Distance along the line", "xUnits": "", "yTitle": t.get("zTitle") or "Z", "yUnits": "", "rows": n, "rowTitles": [],
                   "sets": [{"title": "Z", "entry": "rep", "reps": 1}, {"title": "X", "entry": "rep", "reps": 1}, {"title": "Y", "entry": "rep", "reps": 1}],
                   "cols": [dist.tolist(), [None if not np.isfinite(v) else float(v) for v in z], px.tolist(), py.tolist()]}
            ans = f"Z at {n} points from ({g(p[0], 4)}, {g(p[1], 4)}) to ({g(p[2], 4)}, {g(p[3], 4)}), by linear interpolation" + (f"; {int(np.sum(~np.isfinite(z)))} lie outside the grid" if not np.all(np.isfinite(z)) else "") + "."
        else:
            raise ValueError(f"Unknown matrix tool {op!r}.")
    title = {"grid": "Gridding", "transpose": "Transpose", "flip": "Mirror", "rotate": "Rotate", "expand": "Expand", "shrink": "Shrink", "crop": "Crop", "profile": "Profile"}[op]
    from .reshape import peek
    return result(title, ans + " Make it a new data table from the result.", [{"name": "Summary", "tables": [peek(new, 20)]}],
                  methods=f"The matrix was made or changed ({title.lower()}) in Datum Plot (NumPy, SciPy).", table=new,
                  code="from scipy.interpolate import griddata, RBFInterpolator\nZ = griddata((x, y), z, (X, Y), method='linear')")
