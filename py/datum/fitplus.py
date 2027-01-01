"""Fitting depth (0.5.13, B57): curves defined by a differential equation, segmented (piecewise linear) fits with fitted
breakpoints, fits convolved with an instrument response, and every library model fitted and ranked by AICc. Least
squares by lmfit (Levenberg-Marquardt), the differential equation by SciPy's solve_ivp (LSODA)."""
import ast
import math
from itertools import product

import numpy as np
from scipy import stats as st

from .analysis import ALPHA, COLORS, aicc_of, g, grid, name_of, points, pv, residual_plot, result, runs_test

FUNCS = {"exp": np.exp, "log": np.log, "log10": np.log10, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "abs": np.abs,
         "tanh": np.tanh, "step": lambda v: (np.asarray(v) >= 0).astype(float), "min": np.minimum, "max": np.maximum}
CONST = {"pi": math.pi, "e": math.e}
OK_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Name, ast.Load, ast.Constant, ast.Call, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Mod)


def compile_rhs(text, given):
    """An expression in `given` (X, Y…) and parameters, checked node by node (names, numbers, arithmetic and the
    functions in FUNCS only), as a function of a namespace; and its parameter names in order of appearance."""
    src = str(text).split("=", 1)[-1].strip().replace("^", "**")
    if not src:
        raise ValueError("Type the equation.")
    try:
        tree = ast.parse(src, mode="eval")
    except SyntaxError:
        raise ValueError(f"The equation “{src}” cannot be read.") from None
    names = []
    for node in ast.walk(tree):
        if not isinstance(node, OK_NODES):
            raise ValueError(f"“{type(node).__name__}” is not allowed in an equation: use numbers, names, + − × ÷ ^ and {', '.join(FUNCS)}.")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCS):
            raise ValueError(f"Only these functions can be used: {', '.join(FUNCS)}.")
        if isinstance(node, ast.Name) and node.id not in FUNCS and node.id not in CONST and node.id not in given and node.id not in names:
            names.append(node.id)
    code = compile(tree, "<equation>", "eval")
    return (lambda ns: eval(code, {"__builtins__": {}}, {**FUNCS, **CONST, **ns})), names  # noqa: S307 (checked above)


def pairs(v):
    if isinstance(v, dict):
        return {k: float(x) for k, x in v.items() if x not in (None, "")}
    out = {}
    for part in str(v or "").replace(";", ",").split(","):
        if "=" in part:
            k, x = part.split("=", 1)
            out[k.strip()] = float(x)
    return out


def lsq(resid, names, starts, fixed=None, bounds=None):
    """Least squares over `names` from the best of `starts` (dicts): (values, SEs, covariance, SS, converged)."""
    from lmfit import Parameters, minimize
    fixed, bounds = fixed or {}, bounds or {}
    best = None
    for s in starts:
        P = Parameters()
        for n in names:
            lo, hi = bounds.get(n, (-np.inf, np.inf))
            P.add(n, value=float(fixed.get(n, s.get(n, 1.0))), vary=n not in fixed, min=lo, max=hi)
        try:
            with np.errstate(all="ignore"):
                r = minimize(lambda p: resid({k: p[k].value for k in names}), P, nan_policy="raise")
        except Exception:  # noqa: BLE001
            continue
        ss = float(np.sum(r.residual ** 2))
        if math.isfinite(ss) and (best is None or ss < best[3]):
            best = (r, None, None, ss)
    if best is None:
        raise ValueError("the fit failed from every starting point; give starting values")
    r = best[0]
    vals = {n: float(r.params[n].value) for n in names}
    ses = {n: (float(r.params[n].stderr) if r.params[n].stderr is not None else None) for n in names}
    return vals, ses, r.covar, best[3], bool(r.success), r


def param_rows(names, vals, ses, df, fixed):
    t = st.t.ppf(0.975, max(df, 1))
    return [[n, g(vals[n]), "fixed" if n in fixed else (g(ses[n]) if ses[n] is not None else "—"),
             f"{g(vals[n] - t * ses[n])} to {g(vals[n] + t * ses[n])}" if n not in fixed and ses[n] is not None else ""] for n in names]


def fit_rows(y, fy, ss, n, k, ok):
    r2 = 1 - ss / float(np.sum((y - y.mean()) ** 2)) if np.ptp(y) else float("nan")
    df = max(n - k, 1)
    return [["R squared", g(r2, 4), "", ""], ["Sy.x", g(math.sqrt(ss / df)), "", ""], ["Sum of squares", g(ss), "", ""], ["Degrees of freedom", g(df), "", ""],
            ["AICc", g(aicc_of(ss, n, k)), "", ""], ["Number of points", g(n), "", ""], ["Converged", "Yes" if ok else "No", "", ""]], r2


def scale_starts(names, given, extra=None, guesses=(0.01, 0.1, 1.0, 10.0)):
    """Starting points: the given values, and for the others every combination of a few scales (at most 81)."""
    free = [n for n in names if n not in given]
    base = {**(extra or {}), **given}
    if not free:
        return [base]
    combos = list(product(guesses, repeat=min(len(free), 3)))
    return [base] + [{**{n: 1.0 for n in free}, **dict(zip(free[:3], c)), **base} for c in combos]


# ---------- differential equations ----------
def odefit(table, ks, o):
    """dY/dX = f(X, Y, parameters), Y(X0) = Y0 (fitted unless fixed); X0 the first X unless given."""
    from scipy.integrate import solve_ivp
    f, names = compile_rhs(o.get("equation", ""), ("X", "Y"))
    names = [n for n in names if n != "Y0"] + ["Y0"]
    init, fixed = pairs(o.get("init")), pairs(o.get("fixed"))
    answers, tabs, curves, checks, plots = [], [], [], [], []
    for k in ks:
        name = name_of(table, k)
        x, y, _ = points(table, k, o)
        x, y = np.asarray(x, float), np.asarray(y, float)
        if len(x) <= len(names):
            checks.append((False, f"{name}: {len(x)} points cannot fit {len(names)} parameters.")); continue
        x0 = float(o["x0"]) if str(o.get("x0", "")).strip() not in ("", "None") else float(x.min())
        if x0 > x.min():
            checks.append((False, f"{name}: the start X0 must not be after the first X.")); continue

        big = 1e6 * (float(np.max(np.abs(y))) or 1.0)

        def solve(v, xs):
            ts = np.unique(np.concatenate([[x0], np.asarray(xs, float)]))
            ns = {n: v[n] for n in names if n != "Y0"}
            calls = [0]

            def rhs(t, yy):
                calls[0] += 1
                if calls[0] > 20000:  # a trial that makes the equation stiff or explode: give up on it
                    raise OverflowError
                return np.atleast_1d(f({**ns, "X": t, "Y": yy[0]}))
            blow = lambda t, yy: abs(yy[0]) - big
            blow.terminal = True
            try:
                s = solve_ivp(rhs, (x0, ts[-1]), [v["Y0"]], t_eval=ts, method="LSODA", rtol=1e-8, atol=1e-10 * big / 1e6, events=blow)
            except OverflowError:
                return np.full(len(xs), np.nan)
            if not s.success or len(s.t) < len(ts):  # stopped early: the solution ran away
                return np.full(len(xs), np.nan)
            return np.interp(xs, s.t, s.y[0])
        resid = lambda v: solve(v, x) - y
        given = {**init, **({"Y0": float(y[np.argmin(x)])} if "Y0" not in init else {})}
        try:
            vals, ses, cov, ss, ok, _ = lsq(resid, names, scale_starts(names, given), fixed)
        except Exception as e:  # noqa: BLE001
            checks.append((False, f"{name}: {e}.")); continue
        nfree = len([n for n in names if n not in fixed])
        rows = param_rows(names, vals, ses, len(x) - nfree, fixed)
        more, r2 = fit_rows(y, None, ss, len(x), nfree, ok)
        tabs.append({"title": name, "columns": ["Parameter", "Best-fit value", "Std. error", "95% CI"], "rows": rows + more})
        xs = grid(np.concatenate([x, [x0]]))
        curves.append({"set": k, "x": xs.tolist(), "y": solve(vals, xs).tolist(), "label": f"R² = {g(r2, 4)}"})
        res = y - solve(vals, x)
        _, prun = runs_test(res[np.argsort(x)])
        checks.append((prun is None or prun >= ALPHA, f"{name}: {'residuals scatter randomly around the curve' if prun is None or prun >= ALPHA else 'the curve misses a trend in the data (runs test P = ' + pv(prun) + ')'}."))
        plots.append(residual_plot(f"Residuals · {name}", x, res, COLORS[k % 8]))
        answers.append(f"{name}: " + ", ".join(f"{n} = {g(vals[n], 4)}" for n in names[:3]) + f" (R² = {g(r2, 4)}).")
    eq = str(o.get("equation", "")).strip()
    return result("Differential-equation fit", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"The differential equation {eq} with Y(X0) = Y0 was solved numerically (SciPy solve_ivp, LSODA, relative tolerance 10⁻⁸) and fitted by least squares (lmfit, Levenberg-Marquardt) in Datum Plot; 95% confidence intervals are asymptotic.",
                  legend="Curves show the solution of the fitted equation.",
                  code="from scipy.integrate import solve_ivp\nfrom scipy.optimize import least_squares\n# solve dY/dX for each trial parameter set, compare with the data, minimise the squared differences")


# ---------- segmented (piecewise linear) fits ----------
def seg_design(x, psi):
    return np.column_stack([np.ones_like(x), x] + [np.maximum(x - p, 0) for p in psi])


def segmented(table, ks, o):
    """A continuous broken line with `breaks` (1–3) breakpoints, all fitted: Y = b0 + b1·X + Σ dj·(X − ψj)+. The
    breakpoints start from a grid search (the best placement by least squares), then everything is fitted together;
    the slopes of the segments and the F test against one straight line."""
    nb = max(1, min(int(o.get("breaks") or 1), 3))
    answers, tabs, curves, checks, plots = [], [], [], [], []
    for k in ks:
        name = name_of(table, k)
        x, y, _ = points(table, k, o)
        x, y = np.asarray(x, float), np.asarray(y, float)
        ux = np.unique(x)
        if len(ux) < 2 * nb + 3:
            checks.append((False, f"{name}: {len(ux)} different X values are too few for {nb} breakpoint{'s' if nb > 1 else ''}.")); continue
        inner = ux[1:-1]
        cand = np.linspace(inner[0], inner[-1], min(60, 10 * len(inner))) if len(inner) > 2 else inner
        best = None
        for psi in (c for c in product(cand, repeat=nb) if all(a < b for a, b in zip(c, c[1:]))):
            D = seg_design(x, psi)
            beta, *_ = np.linalg.lstsq(D, y, rcond=None)
            ss = float(np.sum((D @ beta - y) ** 2))
            if best is None or ss < best[0]:
                best = (ss, psi, beta)
        names = ["b0", "b1"] + [f"d{j + 1}" for j in range(nb)] + [f"Break{j + 1}" if nb > 1 else "Break" for j in range(nb)]
        pn = names[2 + nb:]
        model = lambda v, xx: seg_design(xx, [v[p] for p in pn]) @ np.array([v[n] for n in names[:2 + nb]])
        s0 = {**dict(zip(names[:2 + nb], best[2])), **dict(zip(pn, best[1]))}
        lo, hi = float(ux[0]), float(ux[-1])
        vals, ses, cov, ss, ok, r = lsq(lambda v: model(v, x) - y, names, [s0], bounds={p: (lo, hi) for p in pn})
        order = np.argsort([vals[p] for p in pn])
        n, kpar = len(x), len(names)
        df = n - kpar
        rows = param_rows(names, vals, ses, df, {})
        # the slope of each segment: b1 + d1 + … (its SE from the covariance)
        C = np.asarray(cov, float) if cov is not None else np.full((kpar, kpar), np.nan)
        t = st.t.ppf(0.975, max(df, 1))
        slopes = []
        for j in range(nb + 1):
            idx = [1] + [2 + int(order[i]) for i in range(j)]
            sl = sum(vals[names[i]] for i in idx)
            se = math.sqrt(float(sum(C[a, b] for a in idx for b in idx))) if np.all(np.isfinite(C[np.ix_(idx, idx)])) else float("nan")
            slopes.append([f"Segment {j + 1}" + (" (before the first break)" if j == 0 else ""), g(sl), g(se), f"{g(sl - t * se)} to {g(sl + t * se)}" if math.isfinite(se) else ""])
        D1 = np.column_stack([np.ones_like(x), x])
        b, *_ = np.linalg.lstsq(D1, y, rcond=None)
        ss1 = float(np.sum((D1 @ b - y) ** 2))
        F = ((ss1 - ss) / (2 * nb)) / (ss / df) if df > 0 and ss > 0 else float("nan")
        pF = float(st.f.sf(F, 2 * nb, df)) if math.isfinite(F) else float("nan")
        more, r2 = fit_rows(y, None, ss, n, kpar, ok)
        tabs.append({"title": name, "columns": ["Parameter", "Best-fit value", "Std. error", "95% CI"], "rows": rows + more})
        tabs.append({"title": f"Slopes · {name}", "columns": ["", "Slope", "Std. error", "95% CI"], "rows": slopes})
        tabs.append({"title": f"Does the line bend? · {name}", "columns": ["", "Value"], "rows": [["One straight line: SS", g(ss1)], [f"{nb} breakpoint{'s' if nb > 1 else ''}: SS", g(ss)],
                     ["F (DFn, DFd)", f"{g(F, 4)} ({2 * nb}, {df})"], ["P value", pv(pF)], ["AICc: one line, broken line", f"{g(aicc_of(ss1, n, 2))}, {g(aicc_of(ss, n, kpar))}"]]})
        if pF >= ALPHA:
            checks.append((False, f"{name}: the broken line is not significantly better than one straight line (P = {pv(pF)}); the breakpoint is not supported by the data."))
        if any(min(abs(vals[p] - lo), abs(vals[p] - hi)) < 1e-9 * max(1, abs(hi)) for p in pn):
            checks.append((False, f"{name}: a breakpoint sits at the end of the data: there is no bend inside the range."))
        xs = np.unique(np.concatenate([grid(x), [vals[p] for p in pn]]))
        curves.append({"set": k, "x": xs.tolist(), "y": model(vals, xs).tolist(), "label": f"R² = {g(r2, 4)}"})
        plots.append(residual_plot(f"Residuals · {name}", x, y - model(vals, x), COLORS[k % 8]))
        answers.append(f"{name}: breakpoint{'s' if nb > 1 else ''} at X = " + ", ".join(f"{g(vals[p], 4)} ± {g(ses[p], 2) if ses[p] is not None else '—'}" for p in pn)
                       + f"; slopes {', '.join(s_[1] for s_ in slopes)} (bend: P {pv(pF) if pv(pF).startswith('<') else '= ' + pv(pF)}).")
    return result("Segmented regression", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"A continuous piecewise-linear model with {nb} breakpoint{'s' if nb > 1 else ''} was fitted by least squares, the breakpoints started from a grid search and fitted with the other parameters (lmfit), as R's segmented package; the bend was tested against one straight line by an F test. Datum Plot.",
                  legend="Lines show the fitted broken line.",
                  code="import numpy as np\nfrom scipy.optimize import least_squares\nf = lambda p, x: p[0] + p[1]*x + p[2]*np.maximum(x - p[3], 0)\nr = least_squares(lambda p: f(p, x) - y, [y[0], 1, 0, np.median(x)])")


# ---------- convolution fits ----------
def convfit(table, ks, o):
    """Y = (f ⊗ IRF)(X): a model in X convolved with an instrument response, a Gaussian of width Sigma (fitted unless
    fixed) or a measured one (a data set of the same table, normalised to area 1). Evaluated on a fine even grid."""
    f, names = compile_rhs(o.get("equation", ""), ("X",))
    irf_set = o.get("irf", "gauss")
    gauss = irf_set in ("gauss", "", None)
    if gauss and "Sigma" not in names:
        names = names + ["Sigma"]
    init, fixed = pairs(o.get("init")), pairs(o.get("fixed"))
    answers, tabs, curves, checks, plots = [], [], [], [], []
    irf = None
    if not gauss:
        kk = int(irf_set)
        xi, yi, _ = points(table, kk, {"points": "mean"})
        irf = (np.asarray(xi, float), np.asarray(yi, float))
        ks = [k for k in ks if k != kk]
    for k in ks:
        name = name_of(table, k)
        x, y, _ = points(table, k, o)
        x, y = np.asarray(x, float), np.asarray(y, float)
        if len(x) <= len(names):
            checks.append((False, f"{name}: {len(x)} points cannot fit {len(names)} parameters.")); continue
        n_g = int(min(max(8 * len(np.unique(x)), 1024), 8192))
        xg = np.linspace(x.min(), x.max(), n_g)
        h = xg[1] - xg[0]

        def model(v, xs):
            # a step becomes a ramp one grid cell wide, so the onset moves smoothly between grid points
            m = np.asarray(f({**v, "X": xg, "step": lambda u: np.clip(np.asarray(u, float) / h + 0.5, 0.0, 1.0)}), float) * np.ones_like(xg)
            if gauss:
                s = abs(v["Sigma"])
                half = int(min(math.ceil(6 * s / h), n_g - 1))
                tt = np.arange(-half, half + 1) * h
                kern = np.exp(-0.5 * (tt / max(s, 1e-12 * max(h, 1e-300))) ** 2)
                kern = kern / kern.sum()
                c = np.convolve(m, kern, mode="full")[half:half + n_g]
            else:
                kern = np.interp(irf[0].min() + np.arange(n_g) * h, irf[0], irf[1], right=0.0)
                kern = np.clip(kern, 0, None)
                kern = kern / kern.sum() if kern.sum() > 0 else kern
                c = np.convolve(m, kern, mode="full")[:n_g]
            return np.interp(xs, xg, c)
        given = {**init, **({"Sigma": 3 * h} if gauss and "Sigma" not in init else {})}
        try:
            vals, ses, cov, ss, ok, _ = lsq(lambda v: model(v, x) - y, names, scale_starts(names, given), fixed)
        except Exception as e:  # noqa: BLE001
            checks.append((False, f"{name}: {e}.")); continue
        nfree = len([n for n in names if n not in fixed])
        more, r2 = fit_rows(y, None, ss, len(x), nfree, ok)
        tabs.append({"title": name, "columns": ["Parameter", "Best-fit value", "Std. error", "95% CI"], "rows": param_rows(names, vals, ses, len(x) - nfree, fixed) + more})
        curves.append({"set": k, "x": xg.tolist(), "y": model(vals, xg).tolist(), "label": f"R² = {g(r2, 4)}"})
        curves.append({"set": k, "x": xg.tolist(), "y": (np.asarray(f({**vals, "X": xg}), float) * np.ones_like(xg)).tolist(), "label": "Before the instrument response", "dot": True})
        plots.append(residual_plot(f"Residuals · {name}", x, y - model(vals, x), COLORS[k % 8]))
        answers.append(f"{name}: " + ", ".join(f"{n} = {g(vals[n], 4)}" for n in names[:3]) + f" (R² = {g(r2, 4)}).")
    if not answers and not checks:
        raise ValueError("Choose the data set to fit (and, for a measured response, another data set as the response).")
    what = "a Gaussian instrument response of fitted width Sigma" if gauss else "the measured instrument response (normalised to area 1)"
    return result("Convolution fit", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"The model Y = {str(o.get('equation', '')).split('=', 1)[-1].strip()} was convolved with {what} on an even grid and fitted by least squares (lmfit, Levenberg-Marquardt) in Datum Plot.",
                  legend="Solid: the fit (the model convolved with the instrument response); dotted: the model before it.",
                  code="import numpy as np\nkern = np.exp(-0.5 * (t / sigma) ** 2); kern /= kern.sum()\nfit = np.convolve(model(x), kern, mode='same')")


# ---------- fit and rank ----------
def rankfit(table, ks, o):
    """Every library model (or one category's) fitted to each data set and ranked by AICc, with Akaike weights."""
    from .analysis import fit_one, make_model
    from .models import CATEGORY, LIBRARY, MODELS
    cat = o.get("category") or ""
    ids = [m[0] for m in LIBRARY if (not cat or CATEGORY[m[0]] == cat) and m[0] != "constant"]
    if not ids:
        raise ValueError("No model in that category.")
    answers, tabs, curves, checks = [], [], [], []
    for k in ks:
        name = name_of(table, k)
        x, y, _ = points(table, k, o)
        x, y = np.asarray(x, float), np.asarray(y, float)
        rows = []
        for mid in ids:
            title, eq, guess, _ = MODELS[mid]
            try:
                model, _ = make_model(eq)
                npar = len(model.param_names)
                if len(x) <= npar + 1:
                    continue
                with np.errstate(all="ignore"):
                    r = fit_one(model, guess, x, y, {"starts": 0})
            except Exception:  # noqa: BLE001
                continue
            ss = float(np.sum((y - r.best_fit) ** 2))
            if not (math.isfinite(ss) and r.success):
                continue
            rows.append((aicc_of(ss, len(x), npar), mid, title, npar, ss, r))
        if not rows:
            checks.append((False, f"{name}: no model could be fitted.")); continue
        # 0.7.0: fits now agree to 1e-13, so two ways of writing one curve tie exactly; the library's order breaks the tie
        order = {m: i for i, m in enumerate(ids)}
        rows.sort(key=lambda t_: (round(t_[0], 6), order[t_[1]]))
        a0 = rows[0][0]
        tss = float(np.sum((y - y.mean()) ** 2)) or float("nan")
        same = {}  # a model that is another written differently: the same curve, the same sum of squares
        for i, t_ in enumerate(rows):
            twin = next((u for u in rows[:i] if u[3] == t_[3] and abs(u[4] - t_[4]) <= 1e-7 * max(u[4], 1e-300) and u[1] not in same), None)
            if twin:
                same[t_[1]] = twin[2]
        raw = np.array([0.0 if t_[1] in same else math.exp(-0.5 * (t_[0] - a0)) for t_ in rows])  # each distinct curve counted once
        wts = raw / raw.sum()
        tabs.append({"title": f"Models ranked by AICc · {name}", "columns": ["Rank", "Model", "Parameters", "R²", "AICc", "ΔAICc", "Akaike weight"],
                     "rows": [[str(i + 1), t_[2] + (f" (the same curve as {same[t_[1]]})" if t_[1] in same else ""), str(t_[3]), g(1 - t_[4] / tss, 4), g(t_[0], 5), g(t_[0] - a0, 3), "" if t_[1] in same else f"{100 * w:.1f}%"] for i, (t_, w) in enumerate(zip(rows[:25], wts[:25]))]})
        best = rows[0]
        xs = grid(x)
        curves.append({"set": k, "x": xs.tolist(), "y": np.asarray(best[5].eval(x=xs), float).tolist(), "label": best[2]})
        close = [t_[2] for t_ in rows[1:] if t_[0] - a0 < 2 and t_[1] not in same]
        if close:
            checks.append((None, f"{name}: {', '.join(close[:4])} {'is' if len(close) == 1 else 'are'} within 2 AICc of the best: the data do not clearly prefer one."))
        answers.append(f"{name}: the best model is {best[2]} (Akaike weight {100 * wts[0]:.0f}% among {len(rows) - len(same)} different curves fitted).")
    return result("Fit and rank models", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, curves=curves,
                  methods=f"Each of {len(ids)} library models{' (' + cat + ')' if cat else ''} was fitted by least squares (lmfit) and the models ranked by AICc, with Akaike weights (Burnham & Anderson), in Datum Plot.",
                  legend="The curve is the best model by AICc.", code="# fit each model, then AICc = n·ln(SS/n) + 2K + 2K(K+1)/(n−K−1), K = parameters + 1")
