"""Analytical chemistry (0.5.6, K5): calibration with standards, and the concentrations of unknown samples.

An XY table: X is the standards' concentration and the first data set their responses (replicates allowed); the
second data set holds the unknowns' responses, one sample per row (its row title the sample's name, X left empty).
The line follows Miller & Miller (Statistics and Chemometrics for Analytical Chemistry): least squares, optionally
weighted 1/x or 1/x² (weights scaled to sum to n), the unknowns' concentrations with their standard deviation
s_x0 and 95 % interval, and the limits of detection and quantitation as ICH Q2 defines them (3.3σ/S and 10σ/S, σ the
residual standard deviation of the line)."""
import math

import numpy as np
from scipy import stats as st

from . import stats
from .analysis import g, name_of, result


def quad_interval(beta, cov, s, t, y0, k, x0, w, span):
    """0.7.5: the single-use 95 % interval of a quadratic calibration's unknown: the concentrations either side of x0
    where the prediction bounds of a new mean of k responses meet y0 (NIST e-Handbook 4.6.1.10), or None."""
    from scipy.optimize import brentq
    f = lambda v: beta[0] + beta[1] * v + beta[2] * v * v
    def sp(v):
        r = np.array([1.0, v, v * v])
        return math.sqrt(s * s / (k * w(v)) + float(r @ cov @ r))
    up = lambda v: f(v) + t * sp(v) - y0
    dn = lambda v: f(v) - t * sp(v) - y0
    rising = beta[1] + 2 * beta[2] * x0 > 0
    a_fun, b_fun = (up, dn) if rising else (dn, up)  # on a rising curve the upper bound meets y0 below x0
    try:
        step = max(abs(span), abs(x0), 1e-12) * 1e-3
        def root(fun, sign):
            v = x0
            for _ in range(200):
                nv = v + sign * step
                if fun(nv) * fun(x0) < 0:
                    return brentq(fun, min(v, nv), max(v, nv), xtol=1e-14 * max(1.0, abs(x0)), maxiter=200)
                v = nv
            return None
        lo_, hi_ = root(a_fun, -1), root(b_fun, 1)
        return (lo_, hi_) if lo_ is not None and hi_ is not None else None
    except (ValueError, ZeroDivisionError):
        return None


def calibration(table, ks, o):
    if len(ks) < 1:
        raise ValueError("Choose the standards' data set (and the unknowns' as the second).")
    model, weight = o.get("model") or "linear", o.get("weight") or "none"
    ex = {tuple(e) for e in table.get("excluded", [])}
    spans, n_rows = stats.set_columns(table), table["rows"]
    c0, w = spans[ks[0]]
    x, y = [], []
    for r in range(n_rows):
        xv = stats.value(table, r, 0, ex)
        if xv is None:
            continue
        for c in range(c0, c0 + w):
            v = stats.value(table, r, c, ex)
            if v is not None:
                x.append(xv); y.append(v)
    x, y = np.asarray(x, float), np.asarray(y, float)
    levels = len(np.unique(x))
    npar = {"linear": 2, "origin": 1, "quadratic": 3}[model]
    if levels < npar + 1:
        raise ValueError(f"The standards need at least {npar + 1} concentrations for this line ({levels} here).")
    if weight != "none" and np.any(x <= 0):
        raise ValueError("Weighting by a power of x needs every standard's concentration above 0 (leave the blank out, or do not weight).")
    # 0.7.5 (NIST e-Handbook 4.6.2.5): any power of x, 1/x^k ("power", k = wpower); 1/x and 1/x² are k = 1 and 2
    kpow = 0.0 if weight == "none" else 1.0 if weight == "1/x" else 2.0 if weight == "1/x2" else float(o.get("wpower") or 1)
    wfun = (lambda v: np.ones_like(np.asarray(v, float))) if weight == "none" else (lambda v: 1 / np.asarray(v, float) ** kpow)
    wts = wfun(x)
    wscale = len(x) / wts.sum()
    wts = wts * wscale  # scaled to sum to n (Miller & Miller)
    cols = {"linear": [np.ones_like(x), x], "origin": [x], "quadratic": [np.ones_like(x), x, x ** 2]}[model]
    X = np.column_stack(cols)
    W = np.sqrt(wts)
    beta, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)
    fit = X @ beta
    df = len(x) - npar
    syx = math.sqrt(float(np.sum(wts * (y - fit) ** 2)) / df) if df > 0 else float("nan")
    cov = syx ** 2 * np.linalg.inv((X * wts[:, None]).T @ X)
    se = np.sqrt(np.diag(cov))
    names = {"linear": ["Intercept", "Slope"], "origin": ["Slope"], "quadratic": ["Intercept", "Slope", "Curvature (x²)"]}[model]
    t = st.t.ppf(0.975, df)
    ybar = float(np.sum(wts * y) / np.sum(wts))
    r2 = 1 - float(np.sum(wts * (y - fit) ** 2)) / float(np.sum(wts * (y - ybar) ** 2))
    rows = [[nm, g(b, 5), g(s, 3), f"{g(b - t * s, 4)} to {g(b + t * s, 4)}"] for nm, b, s in zip(names, beta, se)]
    rows += [["R squared" + (" (weighted)" if weight != "none" else ""), g(r2, 5), "", ""], ["Sy.x (residual SD)", g(syx, 4), "", ""],
             ["Standards", f"{len(x)} values at {levels} concentrations", "", ""]]
    slope = float(beta[1] if model != "origin" else beta[0])
    a = float(beta[0]) if model != "origin" else 0.0
    unit = table.get("xUnits") or ""
    checks = []
    lod = loq = None
    if model != "quadratic" and slope != 0:
        lod, loq = 3.3 * syx / abs(slope), 10 * syx / abs(slope)
        rows += [["LOD (3.3σ/S)", f"{g(lod, 4)} {unit}".strip(), "", ""], ["LOQ (10σ/S)", f"{g(loq, 4)} {unit}".strip(), "", ""]]
    lo, hi = float(x.min()), float(x.max())
    # lack of fit, when the standards are replicated
    reps = [(xv, y[x == xv]) for xv in np.unique(x)]
    if any(len(v) > 1 for _, v in reps) and levels > npar:
        ss_pe = sum(float(np.sum((v - v.mean()) ** 2)) for _, v in reps)
        df_pe = sum(len(v) - 1 for _, v in reps)
        ss_lof = float(np.sum((y - fit) ** 2)) - ss_pe
        df_lof = levels - npar
        if df_pe > 0 and df_lof > 0 and ss_pe > 0:
            F = (ss_lof / df_lof) / (ss_pe / df_pe)
            p = float(st.f.sf(F, df_lof, df_pe))
            checks.append((p >= 0.05, f"Lack of fit: F = {g(F, 4)}, P = {g(p, 3)}: {'the line describes the standards within their repeatability' if p >= 0.05 else 'the standards depart from the line more than their replicates scatter: try another model or a narrower range'}."))
    tabs = [{"name": "Calibration", "tables": [{"title": f"{['Straight line', 'Line through zero', 'Quadratic'][['linear', 'origin', 'quadratic'].index(model)]}" + ("" if weight == "none" else f", weighted {weight}"),
                                                "columns": ["", "Value", "Std. error", "95% CI"], "rows": rows}]}]
    ans = [f"Calibration: response = {g(a, 4)} + {g(slope, 4)} × concentration" if model == "linear" else f"Calibration: response = {g(slope, 4)} × concentration" if model == "origin" else f"Calibration: quadratic, R² = {g(r2, 4)}"]
    if model == "linear":
        ans[0] += f" (R² = {g(r2, 4)})"
    if lod is not None:
        ans.append(f"LOD {g(lod, 3)}, LOQ {g(loq, 3)} {unit}".strip() + ".")
    # the unknowns
    urows, flags = [], 0
    if len(ks) > 1:
        u0, uw = spans[ks[1]]
        titles = table.get("rowTitles") or []
        sxx = float(np.sum(wts * (x - float(np.sum(wts * x) / np.sum(wts))) ** 2))
        xw = float(np.sum(wts * x) / np.sum(wts))
        for r in range(n_rows):
            vals = [stats.value(table, r, c, ex) for c in range(u0, u0 + uw)]
            vals = [v for v in vals if v is not None]
            if not vals:
                continue
            nm = (titles[r] if r < len(titles) and titles[r] else f"Row {r + 1}")
            y0, kk = float(np.mean(vals)), len(vals)
            if model == "quadratic":
                c2, c1, cc = float(beta[2]), float(beta[1]), float(beta[0]) - y0
                disc = c1 * c1 - 4 * c2 * cc
                roots = [(-c1 + s * math.sqrt(disc)) / (2 * c2) for s in (1, -1)] if disc >= 0 and c2 != 0 else []
                inr = [v for v in roots if lo - 0.1 * (hi - lo) <= v <= hi + 0.1 * (hi - lo)]
                x0 = min(inr, key=lambda v: abs(v - (lo + hi) / 2)) if inr else (roots[0] if roots else float("nan"))
                # 0.7.5 (NIST e-Handbook 4.6.1.10): the interval inverts the 95 % prediction bounds of a new response:
                # the concentrations where f(x) ± t·σp(x) = y0, σp² = s²/(k·w(x)) + x'Cov x
                sx0 = float("nan")
                lo_hi = quad_interval(beta, cov, syx, t, y0, kk, x0, lambda v: float(wfun(v)) * wscale, hi - lo) if math.isfinite(x0) and (weight == "none" or x0 > 0) else None
                if lo_hi:
                    ci_q = lo_hi
                    sx0 = (lo_hi[1] - lo_hi[0]) / (2 * t)
            else:
                x0 = (y0 - a) / slope
                w0 = 1.0 if weight == "none" else float(wfun(x0)) * wscale if x0 > 0 else float("nan")
                term = 1 / (kk * w0) + (1 / np.sum(wts) if model == "linear" else 0) + (y0 - (a + slope * xw if model == "linear" else 0)) ** 2 / (slope ** 2 * (sxx if model == "linear" else float(np.sum(wts * x ** 2))))
                sx0 = abs(syx / slope) * math.sqrt(term) if math.isfinite(term) and term > 0 else float("nan")
            ci = (f"{g(ci_q[0], 4)} to {g(ci_q[1], 4)}" if model == "quadratic" else f"{g(x0 - t * sx0, 4)} to {g(x0 + t * sx0, 4)}") if math.isfinite(sx0) else "—"
            note = ("below the LOD" if lod is not None and x0 < lod else "below the LOQ" if loq is not None and x0 < loq else
                    "below the lowest standard (extrapolated)" if x0 < lo else "above the highest standard (extrapolated): dilute and measure again" if x0 > hi else "within the standards")
            flags += note != "within the standards"
            urows.append([nm, f"{kk}", g(y0, 5), g(x0, 4), g(sx0, 3) if math.isfinite(sx0) else "—", ci, note])
        if urows:
            tabs[0]["tables"].append({"title": "Unknown samples", "columns": ["Sample", "n", "Mean response", f"Concentration{' (' + unit + ')' if unit else ''}", "SD (s_x0)", "95% CI", "Note"], "rows": urows})
            ans.append(f"{len(urows)} unknown sample{'s' if len(urows) > 1 else ''} read off the line" + (f"; {flags} outside the calibrated range or below the limits (see Note)." if flags else ", all within the standards."))
            checks.append((not flags, f"{flags} sample{'s' if flags != 1 else ''} below the limits or outside the standards' range." if flags else "Every unknown lies within the standards' range and above the LOQ."))
    curves = [{"set": ks[0], "x": np.linspace(lo, hi, 60).tolist(), "y": [float(np.polyval(beta[::-1], v)) if model != "origin" else float(slope * v) for v in np.linspace(lo, hi, 60)], "label": f"R² = {g(r2, 4)}"}]
    return result("Calibration", " ".join(ans), tabs, checks, curves=curves,
                  methods=f"A calibration {'line' if model != 'quadratic' else 'curve'} was fitted to the standards by {'weighted (' + weight + ') ' if weight != 'none' else ''}least squares; unknown concentrations were read off it with their standard deviation s_x0 (Miller & Miller) and 95 % interval; LOD and LOQ are 3.3σ/S and 10σ/S (ICH Q2), σ the residual standard deviation. Datum Plot (NumPy, SciPy).",
                  legend="The line is the calibration fitted to the standards.",
                  code="import numpy as np\nb, a = np.polyfit(conc, response, 1)\nx0 = (y0 - a) / b")
