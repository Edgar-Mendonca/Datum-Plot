"""Implicit curve fits (B46, 0.4.62): curves given by f(X, Y) = 0, such as circles and ellipses, fitted to points.

A circle is fitted by its true geometric distances (distance from the centre minus the radius). An ellipse or your own
equation is fitted by the first-order geometric (Sampson) distance f / |∇f|, the usual stand-in for the distance to a
curve that has no closed form; on a circle the two agree to first order. Standard errors come from the Jacobian at the
best fit, scaled by the residual variance over n − p, as for any least-squares fit."""
import math
import re

import numpy as np
from scipy import stats as st

from .analysis import COLORS, g, name_of, points, result, small_plot


def kasa(x, y):
    """A circle through the points by linear least squares (Kåsa): a good start for the geometric fit."""
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    (a, b, c), *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    return {"x0": a, "y0": b, "R": math.sqrt(max(c + a * a + b * b, 1e-300))}


def ellipse_start(x, y):
    """Centre at the mean, axes and angle from the points' spread (for points spread around an ellipse the variance
    along an axis is half its square)."""
    C = np.cov(np.c_[x, y].T)
    vals, vecs = np.linalg.eigh(C)
    return {"x0": x.mean(), "y0": y.mean(), "a": math.sqrt(2 * max(vals[1], 1e-300)), "b": math.sqrt(2 * max(vals[0], 1e-300)), "theta": math.atan2(vecs[1, 1], vecs[0, 1])}


# id: (name, f(X, Y) as typed, start)
MODELS = {"circle": ("Circle", "(X - x0)^2 + (Y - y0)^2 - R^2", kasa),
          "ellipse": ("Ellipse", "((X - x0)*cos(theta) + (Y - y0)*sin(theta))^2/a^2 + ((Y - y0)*cos(theta) - (X - x0)*sin(theta))^2/b^2 - 1", ellipse_start)}


def equation(o):
    """(f(X, Y) as Python with x and y, its name, start function); "lhs = rhs" becomes lhs − (rhs)."""
    if o.get("model", "circle") == "custom":
        eq = str(o.get("equation", "")).strip()
        if not eq:
            raise ValueError("Type an equation in X and Y such as X^2/a^2 + Y^2/b^2 = 1.")
        if "=" in eq:
            lhs, rhs = eq.split("=", 1)
            eq = f"({lhs}) - ({rhs})" if rhs.strip() not in ("", "0") else lhs
        name, start = "your equation", None
    else:
        name, eq, start = MODELS[o.get("model", "circle")]
    py = re.sub(r"\bY\b", "y", re.sub(r"\bX\b", "x", eq.replace("^", "**")))
    return py, name, start


def implicit(table, ks, o):
    from lmfit.models import ExpressionModel
    py, mname, start = equation(o)
    try:
        model = ExpressionModel(py, independent_vars=["x", "y"])
    except Exception as e:
        raise ValueError(f"the equation cannot be read ({e})")
    names = list(model.param_names)
    if not names:
        raise ValueError("the equation has no parameters to fit")
    circle = o.get("model", "circle") == "circle"
    tabs, checks, plots, curves, answers = [], [], [], [], []
    for k in ks:
        name, c = name_of(table, k), COLORS[k % 8]
        x, y, _ = points(table, k, {**o, "points": "each"})
        n, p = len(x), len(names)
        if n <= p:
            checks.append((False, f"{name}: {n} points cannot fit {p} parameters.")); continue
        b0 = {m: 1.0 for m in names}
        if start:
            b0.update({m: v for m, v in start(x, y).items() if m in b0 and math.isfinite(v)})
        for m, v in (o.get("init") or {}).items():
            if m in b0 and v not in (None, ""):
                b0[m] = float(v)
        f = lambda xv, yv, b: np.asarray(model.eval(x=xv, y=yv, **dict(zip(names, b))), float)
        h = 1e-6 * max(float(np.ptp(x)), float(np.ptp(y)), 1e-12)

        def dist(b):
            if circle:  # the true distance to a circle
                i = names.index
                return np.hypot(x - b[i("x0")], y - b[i("y0")]) - abs(b[i("R")])
            fx = (f(x + h, y, b) - f(x - h, y, b)) / (2 * h)
            fy = (f(x, y + h, b) - f(x, y - h, b)) / (2 * h)
            return f(x, y, b) / np.maximum(np.hypot(fx, fy), 1e-300)
        from scipy.optimize import least_squares
        try:
            sol = least_squares(dist, [b0[m] for m in names], x_scale="jac", method="lm" if n >= p else "trf", max_nfev=2000 * p)
            if not np.all(np.isfinite(sol.fun)):
                raise ValueError("the curve cannot be computed at every point; give starting values")
        except Exception as e:
            checks.append((False, f"{name}: the fit failed ({e}).")); continue
        b, J, d = sol.x.copy(), sol.jac, sol.fun
        ss = float(np.sum(d * d))
        df = n - p
        s2 = ss / df if df > 0 else float("nan")
        try:
            cov = np.linalg.inv(J.T @ J) * s2
            se = np.sqrt(np.maximum(np.diag(cov), 0))
        except np.linalg.LinAlgError:
            se = np.full(p, np.nan)
        t = st.t.ppf(0.975, max(df, 1))
        vals = dict(zip(names, b))
        if circle:
            vals["R"] = abs(vals["R"])
        if "a" in vals and "b" in vals and o.get("model") == "ellipse":
            vals["a"], vals["b"] = abs(vals["a"]), abs(vals["b"])
            vals["theta"] = (vals["theta"] + math.pi / 2) % math.pi - math.pi / 2  # the same ellipse turned by 180°
        rows = [[m, g(vals[m]), g(se[i]) if math.isfinite(se[i]) else "—", f"{g(vals[m] - t * se[i])} to {g(vals[m] + t * se[i])}" if math.isfinite(se[i]) else ""] for i, m in enumerate(names)]
        if circle:
            rows += [["Diameter", g(2 * vals["R"]), g(2 * se[names.index("R")]), ""], ["Area", g(math.pi * vals["R"] ** 2), "", ""]]
        elif o.get("model") == "ellipse":
            A_, B_ = max(vals["a"], vals["b"]), min(vals["a"], vals["b"])
            rows += [["Angle of a (degrees)", g(math.degrees(vals["theta"])), g(math.degrees(se[names.index("theta")])), ""], ["Area", g(math.pi * A_ * B_), "", ""],
                     ["Eccentricity", g(math.sqrt(max(0.0, 1 - (B_ / A_) ** 2)), 4), "", ""]]
        rows += [["RMS distance", g(math.sqrt(ss / n)), "", ""], ["Residual SD", g(math.sqrt(s2)) if df > 0 else "—", "", ""], ["Degrees of freedom", g(df), "", ""],
                 ["Number of points", g(n), "", ""], ["Converged", "Yes" if sol.success else "No", "", ""]]
        if not sol.success:
            checks.append((False, f"{name}: the fit did not converge; give starting values."))
        if df > 0 and not np.all(np.isfinite(se)):
            checks.append((False, f"{name}: some parameters could not be estimated; the points may not pin the curve down (an arc too short, or too few points)."))
        tabs.append({"title": name, "columns": ["Parameter", "Best-fit value", "Std. error", "95% CI"], "rows": rows})
        for seg in trace(f, b, x, y, circle and vals, o.get("model") == "ellipse" and vals):
            curves.append({"set": k, "x": seg[0], "y": seg[1], "label": f"RMS distance {g(math.sqrt(ss / n))}" if not any(cv["set"] == k for cv in curves) else None})
        plots.append(small_plot(f"Distances · {name}", lambda ax, d=d, c=c: (ax.axhline(0, color="#9AA5B1", linewidth=0.8), ax.plot(np.arange(1, n + 1), d, "o", color=c, markersize=3),
                                                                             ax.set_xlabel("Point"), ax.set_ylabel("Distance to the curve"))))
        if circle:
            answers.append(f"{name}: centre ({g(vals['x0'], 4)}, {g(vals['y0'], 4)}), radius {g(vals['R'], 4)}.")
        elif o.get("model") == "ellipse":
            answers.append(f"{name}: centre ({g(vals['x0'], 4)}, {g(vals['y0'], 4)}), semi-axes {g(vals['a'], 4)} and {g(vals['b'], 4)}.")
        else:
            answers.append(f"{name}: " + ", ".join(f"{m} = {g(vals[m], 4)}" for m in names[:3]) + ".")
    how = "geometric distances (each point's distance to the circle)" if circle else "the first-order geometric (Sampson) distance f/|∇f| of each point"
    return result("Implicit curve fit", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"Points were fitted to the curve f(X, Y) = 0 ({mname}: {py.replace('**', '^')} = 0) by least squares of {how} with Datum Plot (Python, SciPy); 95% confidence intervals are asymptotic.",
                  legend="Curves show the best fit.", code=f"import numpy as np\nfrom scipy.optimize import least_squares\n# f(x, y) = {py}\n# minimise the distances f/|grad f| of the points to f = 0")


def trace(f, b, x, y, circle=None, ellipse=None):
    """The fitted curve as polylines: exact for a circle or an ellipse, else the zero line of f on a grid around the
    points (one polyline per piece)."""
    t = np.linspace(0, 2 * math.pi, 361)
    if circle:
        return [((circle["x0"] + circle["R"] * np.cos(t)).tolist(), (circle["y0"] + circle["R"] * np.sin(t)).tolist())]
    if ellipse:
        e = ellipse
        u, v = e["a"] * np.cos(t), e["b"] * np.sin(t)
        return [((e["x0"] + u * math.cos(e["theta"]) - v * math.sin(e["theta"])).tolist(), (e["y0"] + u * math.sin(e["theta"]) + v * math.cos(e["theta"])).tolist())]
    import contourpy
    wx, wy = max(float(np.ptp(x)), 1e-9), max(float(np.ptp(y)), 1e-9)
    X, Y = np.meshgrid(np.linspace(x.min() - 0.25 * wx, x.max() + 0.25 * wx, 240), np.linspace(y.min() - 0.25 * wy, y.max() + 0.25 * wy, 240))
    with np.errstate(all="ignore"):
        Z = f(X, Y, b)
    if not np.isfinite(Z).any():
        return []
    lines = contourpy.contour_generator(X, Y, np.where(np.isfinite(Z), Z, np.nan)).lines(0)
    return [(ln[:, 0].tolist(), ln[:, 1].tolist()) for ln in lines if len(ln) > 2][:20]
