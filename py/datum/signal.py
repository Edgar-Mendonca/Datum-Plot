"""Peaks and signals on XY data: peak finding with a baseline, heights, widths and areas, optionally
fitted as Gaussian, Lorentzian or Voigt peaks (B24); and signal processing: the Fourier spectrum,
low-, high- and band-pass filters and even resampling (B25); and time–frequency analysis (B36, 0.4.0): the
spectrogram (short-time Fourier transform) and the Morlet wavelet scalogram (Torrence & Compo 1998)."""
import math

import numpy as np

from .analysis import COLORS, g, name_of, points, result, small_plot
from .tools import new_table, preview


def series(table, k, o):
    """(x, y) of data set k: the means at each X, sorted by X."""
    x, y, _ = points(table, k, {**o, "points": "mean"})
    i = np.argsort(x)
    return x[i], y[i]


def baseline(x, y, how, order=2, o=None, anchors=None):
    """none, min, line (first to last point), poly (a polynomial fitted again and again to the points below it), and
    (0.4.64, B47) als (asymmetric least squares), ball (a rolling ball) and anchors (a curve through anchor points: the
    lowest point of each stretch of X, or `anchors`, [[x, y], ...] placed by hand). Always under the data (turn the
    curve over for dips)."""
    o = o or {}
    if how == "line":
        return y[0] + (y[-1] - y[0]) * (x - x[0]) / (x[-1] - x[0] if x[-1] != x[0] else 1)
    if how == "min":
        return np.full_like(y, y.min())
    if how == "poly":
        t = (x - x.mean()) / (np.ptp(x) or 1)
        keep = np.ones(len(x), bool)
        for _ in range(60):  # refit to the points not lifted by peaks (within the noise of the fit), until they settle
            f = np.polyval(np.polyfit(t[keep], y[keep], order), t)
            new = y <= f + np.std(y[keep] - f[keep])
            if new.sum() <= order + 1 or np.array_equal(new, keep):
                break
            keep = new
        return np.polyval(np.polyfit(t[keep], y[keep], order), t)
    if how == "als":
        return als(y, float(o.get("lam") or 1e5), float(o.get("p") or 0.01))
    if how == "ball":
        return ball(y, float(o.get("radius") or 10) / 100)
    if how == "anchors":
        a = np.array(anchors if anchors is not None and len(anchors) >= 2 else find_anchors(x, y, int(o.get("anchorCount") or 8)), float)
        a = a[np.argsort(a[:, 0])]
        if o.get("interp") == "line" or len(a) < 3:
            return np.interp(x, a[:, 0], a[:, 1])
        from scipy.interpolate import PchipInterpolator
        return PchipInterpolator(a[:, 0], a[:, 1], extrapolate=True)(x)  # smooth, without overshooting between anchors
    return np.zeros_like(y)


def als(y, lam=1e5, p=0.01, niter=50):
    """Asymmetric least squares (Eilers & Boelens 2005): a smooth curve (second differences weighted by `lam`) that
    points above it pull on with weight p and points below with 1 − p, so it settles under the peaks."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    n = len(y)
    if n < 4:
        return np.full_like(y, y.min())
    D = sparse.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(n - 2, n))
    P = lam * (D.T @ D)
    w = np.ones(n)
    for _ in range(niter):
        z = spsolve(sparse.csc_matrix(sparse.diags(w) + P), w * y)
        w2 = np.where(y > z, p, 1 - p)
        if np.array_equal(w2, w):
            break
        w = w2
    return np.asarray(z, float)


def ball(y, r=0.1):
    """A rolling ball under the curve: the highest a ball can reach from below at each point (a grey opening with a
    round element). Its radius `r` is a fraction of the data's width and, so it looks round on the graph, the same
    fraction of the data's height."""
    from scipy.ndimage import grey_opening
    n = len(y)
    w = max(1, int(round(r * n)))
    h = r * (np.ptp(y) or 1)
    j = np.arange(-w, w + 1) / w
    return grey_opening(y, structure=h * (np.sqrt(np.clip(1 - j ** 2, 0, None)) - 1), mode="nearest")


def find_anchors(x, y, count=8):
    """The first and last points, and the lowest point of each of `count` equal stretches of X (of a lightly smoothed
    copy, so a noise spike is not an anchor): where the baseline is likely free of peaks."""
    from scipy.signal import savgol_filter
    w = min(len(y) // 100 * 2 + 3, len(y) - (1 - len(y) % 2))  # odd; a local straight line, exact on a sloping baseline
    sm = savgol_filter(y, w, 1, mode="interp") if w >= 3 else np.asarray(y, float)
    edges = np.linspace(x[0], x[-1], max(1, count) + 1)
    out = {0: sm[0], len(x) - 1: sm[-1]}
    for a, b in zip(edges, edges[1:]):
        i = np.flatnonzero((x >= a) & (x <= b))
        if len(i):
            k = int(i[np.argmin(sm[i])]); out[k] = sm[k]
    return [[float(x[k]), float(v)] for k, v in sorted(out.items())]


def at(x, i):
    """X at a fractional index."""
    return float(np.interp(i, np.arange(len(x)), x))


SHAPES = {"gauss": "Gaussian", "lorentz": "Lorentzian", "voigt": "Voigt", "pvoigt": "pseudo-Voigt", "emg": "exponentially modified Gaussian",
          "pearson7": "Pearson VII", "lognormal": "log-normal", "skewgauss": "skewed Gaussian"}


def shape_model(shape, j, cx, h, fw, x):
    """0.4.65 (B48): peak number j (from 1) as an lmfit model of `shape` with starting values from its centre, height and
    FWHM. Every shape's amplitude is its area."""
    from lmfit import models as M
    cls = {"gauss": M.GaussianModel, "lorentz": M.LorentzianModel, "voigt": M.VoigtModel, "pvoigt": M.PseudoVoigtModel, "emg": M.ExponentialGaussianModel,
           "pearson7": M.Pearson7Model, "lognormal": M.LognormalModel, "skewgauss": M.SkewedGaussianModel}[shape]
    m, fw = cls(prefix=f"p{j}_"), max(fw, 1e-12)
    if shape == "lognormal":
        cx = max(cx, 1e-12)
        sig = max(fw / (2.3548 * cx), 1e-3)
        pars = m.make_params(center=math.log(cx) + sig * sig, sigma=sig, amplitude=max(h * cx * sig * 2.5066, 1e-12))
        return m, pars
    sig = fw / {"lorentz": 2.0, "voigt": 3.6, "pvoigt": 2.0, "pearson7": 2.0}.get(shape, 2.3548)
    pars = m.make_params(center=cx, sigma=sig, amplitude=max(h * fw * 1.0645, 1e-12))
    if shape == "emg":
        pars[f"p{j}_gamma"].set(value=2.0 / fw, min=1e-9)
    if shape == "skewgauss":
        pars[f"p{j}_gamma"].set(value=0.0)
    pars[f"p{j}_center"].set(min=x[0] - np.ptp(x), max=x[-1] + np.ptp(x))
    return m, pars


def shape_of(comp, xf, f):
    """Height, the X of the top, and FWHM of one fitted peak: from its sampled curve `f` on `xf`, refined on the peak's
    own function `comp` (x → value), so they do not depend on the grid."""
    from scipy.optimize import brentq, minimize_scalar
    k = int(np.argmax(f))
    lo, hi = xf[max(k - 1, 0)], xf[min(k + 1, len(xf) - 1)]
    m = minimize_scalar(lambda v: -comp(v), bounds=(lo, hi), method="bounded", options={"xatol": 1e-10 * (abs(hi) + 1)})
    cx, h = (float(m.x), float(-m.fun)) if -m.fun >= f[k] else (float(xf[k]), float(f[k]))
    below = np.flatnonzero(f < h / 2)
    left, right = below[below < k], below[below > k]
    if not len(left) or not len(right):
        return h, cx, float("nan")
    half = lambda v: comp(v) - h / 2
    return h, cx, float(brentq(half, cx, xf[right[0]]) - brentq(half, xf[left[-1]], cx))


def by_derivative(x, yc, prom):
    """0.4.65: peaks and shoulders as the dips of the second derivative (of a smoothed copy): each one's centre, height
    and an FWHM from where the second derivative crosses zero (±σ for a Gaussian)."""
    from scipy.signal import find_peaks, savgol_filter
    w = min(max(len(x) // 30 * 2 + 5, 7), len(x) - 1 if len(x) % 2 == 0 else len(x) - 2)
    if w < 5:
        return []
    d2 = -savgol_filter(yc, w, 3, deriv=2)
    idx, _ = find_peaks(d2, prominence=prom * (np.ptp(d2) or 1))
    out = []
    for i in idx:
        if yc[i] <= prom * np.ptp(yc):
            continue
        a = i
        while a > 0 and d2[a] > 0:
            a -= 1
        b_ = i
        while b_ < len(x) - 1 and d2[b_] > 0:
            b_ += 1
        out.append((float(x[i]), float(yc[i]), 1.1774 * float(x[b_] - x[a])))
    return out


def peaks(table, ks, o):
    from scipy.signal import find_peaks, peak_widths, savgol_filter
    how, sign = o.get("baseline", "line"), -1.0 if o.get("direction") == "down" else 1.0
    prom, fit = float(o.get("prominence", 10) or 10) / 100, o.get("fit", "none")
    find, base_fit = o.get("find") or "prominence", (o.get("fitBase") or "") if fit != "none" else ""
    given = [float(v) for v in str(o.get("centres") or "").replace(";", ",").split(",") if v.strip()]
    rows, fits, stats, curves, plots, ans, cols = [], [], [], [], [], [], []
    for k in ks:
        x, y = series(table, k, o)
        if len(x) < 5:
            continue
        mine = (o.get("anchors") or {}).get(str(k)) if how == "anchors" else None  # 0.4.64: anchors placed or dragged on the graph
        if mine and len(mine) >= 2:
            b = baseline(x, y, how, o=o, anchors=mine)
        else:
            b = sign * baseline(x, sign * y, how, int(o.get("order", 2) or 2), o) if how in ("poly", "als", "ball", "anchors") else baseline(x, y, how, int(o.get("order", 2) or 2))
        yc = sign * (y - b)
        name = name_of(table, k)
        cols.append((name, x, sign * yc))
        found = []
        if given or find == "deriv":  # 0.4.65: centres typed in, or peaks and shoulders from the second derivative
            cand = [(c, float(np.interp(c, x, yc)), 0.0) for c in given] if given else by_derivative(x, yc, prom)
            for j, (cx, h, fw) in enumerate(cand):
                if not fw:  # typed centre: the width where the curve falls to half this height, else a twentieth of the range
                    i0 = int(np.argmin(np.abs(x - cx)))
                    try:
                        fw = at(x, peak_widths(yc, [i0], rel_height=0.5)[3][0]) - at(x, peak_widths(yc, [i0], rel_height=0.5)[2][0])
                    except Exception:
                        fw = 0.0
                    fw = fw if fw > 0 else float(np.ptp(x)) / 20
                found.append((cx, h, fw, float("nan")))
                rows.append([name, str(j + 1), g(cx, 5), g(sign * h, 4), g(float(np.interp(cx, x, y)), 4), g(fw, 4), "—"])
        else:
            w = min(len(x) // 60 * 2 + 5, len(x) - 1 if len(x) % 2 == 0 else len(x) - 2)  # odd, and shorter than the data
            sm = savgol_filter(yc, w, 2) if w >= 5 else yc
            idx, pr = find_peaks(sm, prominence=prom * (np.ptp(sm) or 1), width=2, distance=max(1, int(o.get("distance", 1) or 1)))  # found on a lightly smoothed copy, so noise is not a peak
            idx = np.array([max(i - 3, 0) + int(np.argmax(yc[max(i - 3, 0):i + 4])) for i in idx], int)
            idx = np.unique(idx[np.argsort(-pr["prominences"])][:int(o.get("max", 20) or 20)])
            if len(idx):
                w50 = peak_widths(yc, idx, rel_height=0.5)
                wb = peak_widths(yc, idx, rel_height=1.0)
            for j, i in enumerate(idx):
                vl = idx[j - 1] + int(np.argmin(yc[idx[j - 1]:i + 1])) if j else 0  # neighbouring peaks split at the lowest point between them
                vr = i + int(np.argmin(yc[i:idx[j + 1] + 1])) if j + 1 < len(idx) else len(x) - 1
                l_, r_ = at(x, max(wb[2][j], vl)), at(x, min(wb[3][j], vr))
                m = (x >= l_) & (x <= r_)
                xs, ys = np.concatenate([[l_], x[m], [r_]]), np.concatenate([[np.interp(l_, x, yc)], yc[m], [np.interp(r_, x, yc)]])
                area = float(np.trapezoid(ys, xs)) if hasattr(np, "trapezoid") else float(np.trapz(ys, xs))
                fw = at(x, w50[3][j]) - at(x, w50[2][j])
                found.append((float(x[i]), float(yc[i]), fw, area))
                rows.append([name, str(j + 1), g(x[i], 5), g(sign * yc[i], 4), g(y[i], 4), g(fw, 4), g(sign * area, 4)])
        if not found:
            ans.append(f"{name}: no peaks above {100 * prom:g}% of the range"); continue
        ans.append(f"{name}: {len(found)} peak{'s' * (len(found) > 1)}, the largest at {g(max(found, key=lambda f: f[1])[0], 4)}")
        marks = [[p[0], float(np.interp(p[0], x, y)), str(j + 1), sign < 0] for j, p in enumerate(found)]
        bc = {"set": k, "x": x.tolist(), "y": b.tolist(), "label": "", "dash": True, "marks": marks,
              **({"handles": [[float(a), float(v)] for a, v in (mine if mine and len(mine) >= 2 else [[p[0], sign * p[1]] for p in find_anchors(x, sign * y, int(o.get("anchorCount") or 8))])]} if how == "anchors" else {})}
        curves.append(bc)
        if fit in SHAPES:
            r = fit_peaks(x, y, b, sign, found, o, fit, base_fit)
            names_ = [SHAPES[sh] for sh in r["shapes"]]
            total = sum(abs(a) for a in r["areas"]) or 1.0
            for j in range(len(found)):
                fits.append([name, str(j + 1), names_[j][0].upper() + names_[j][1:], f"{g(r['centres'][j], 5)} ± {r['cse'][j]}", g(sign * r["heights"][j], 4), g(r["fwhm"][j], 4),
                             f"{g(sign * r['areas'][j], 4)} ± {r['ase'][j]}", g(100 * abs(r["areas"][j]) / total, 3)])
            stats.append([name, g(r["r2"], 5), g(r["sd"], 4), str(r["n"]), str(r["p"]), r["base"] or "subtracted first", "yes" if r["ok"] else "no"])
            ans[-1] += f"; fitted as {len(found)} {', '.join(sorted(set(names_)))} peak{'s' * (len(found) > 1)} (R² {g(r['r2'], 4)})"
            if r["base"]:
                bc["y"] = r["bline"].tolist()
            for c in r["parts"]:
                curves.append({"set": k, "x": r["xf"].tolist(), "y": c.tolist(), "label": "", "dot": True})
            curves.append({"set": k, "x": r["xf"].tolist(), "y": r["sum"].tolist(), "label": ""})
            plots.append(small_plot(f"Residuals · {name}"[:40], lambda ax, x=x, e=r["resid"], c=COLORS[k % 8]: (ax.plot(x, e, color=c, lw=0.8), ax.axhline(0, color="#8D9AAB", lw=0.6),
                                                                                                    ax.set_xlabel(table.get("xTitle", "X")[:20]))))
        else:
            plots.append(small_plot(f"Baseline-corrected · {name}"[:40], lambda ax, x=x, yc=yc, f=found, c=COLORS[k % 8]: (ax.plot(x, yc, color=c, lw=1), ax.plot([p[0] for p in f], [p[1] for p in f], "v", ms=4, color="#D55E00"),
                                                                                                      ax.axhline(0, color="#8D9AAB", lw=0.6), ax.set_xlabel(table.get("xTitle", "X")[:20]))))
    if not cols:
        raise ValueError("Each data set needs at least five points.")
    tabs = [{"title": "Peaks", "columns": ["Data set", "Peak", "Position (X)", "Height above baseline", "Y at peak", "Width at half height", "Area above baseline"], "rows": rows}]
    if fits:
        tabs.append({"title": "Peak fit", "columns": ["Data set", "Peak", "Shape", "Centre ± SE", "Height", "FWHM", "Area ± SE", "% of area"], "rows": fits})
        tabs.append({"title": "Goodness of fit", "columns": ["Data set", "R²", "Residual SD", "Points", "Parameters", "Baseline", "Converged"], "rows": stats})
    xs = max((c[1] for c in cols), key=len)
    tb = new_table(table, f"{table.get('name', 'Data')} baseline-corrected", [c[0] for c in cols], xs.tolist(), [np.interp(xs, c[1], c[2]).tolist() for c in cols])
    bname = {"none": "no baseline", "min": "the minimum as baseline", "line": "a straight baseline from the first to the last point", "poly": f"an iterative polynomial baseline (order {o.get('order', 2)})",
             "als": f"an asymmetric least squares baseline (Eilers and Boelens; smoothness {g(float(o.get('lam') or 1e5))}, asymmetry {g(float(o.get('p') or 0.01))})",
             "ball": f"a rolling-ball baseline (radius {g(float(o.get('radius') or 10))}% of the data's width and height)",
             "anchors": f"a baseline through anchor points ({'straight lines' if o.get('interp') == 'line' else 'a monotone cubic'}{'; placed by hand' if o.get('anchors') else '; the lowest point of each of ' + str(int(o.get('anchorCount') or 8)) + ' stretches of X'})"}.get(how, how)
    how_found = "at the centres given" if given else "as the dips of the second derivative (shoulders and overlapping peaks too)" if find == "deriv" else f"as maxima rising at least {100 * prom:g}% of the range above their surroundings"
    return result("Peak analysis", "; ".join(ans) + ".", [{"name": "Summary", "tables": tabs}, {"name": "Corrected data", "tables": [preview(tb)]}],
                  [(None, f"Peaks are {how_found}{' (minima: the curve was turned over)' if sign < 0 else ''}; areas run between the points where each peak meets the baseline.")]
                  + ([(None, "Each peak is drawn dotted, their sum solid; the % of area is each peak's share of all the fitted peaks.")] if fits else []),
                  plots=plots, curves=curves, table=tb, legend=f"Peaks found above {bname}; numbers mark each peak" + ("; dotted lines are the fitted peaks and the solid line their sum." if fits else "."),
                  methods=f"Peaks were found {how_found} after subtracting {bname} (SciPy)" + ("; widths are full widths at half height and areas trapezoidal integrals above the baseline" if not (given or find == "deriv") else "")
                          + (f"; the peaks were fitted together as a sum of {', '.join(sorted({SHAPES[s_] for s_ in [fit] + [t.strip() for t in str(o.get('shapes') or '').split(',') if t.strip() in SHAPES]}))} functions"
                             + (f" on a {'straight' if base_fit == 'line' else 'exponential'} baseline fitted with them" if base_fit else "") + " by nonlinear least squares (lmfit, Levenberg-Marquardt); standard errors from the covariance matrix" if fits else "") + " in Datum Plot.",
                  code="from scipy.signal import find_peaks, peak_widths\nidx, _ = find_peaks(y - base, prominence=0.05 * np.ptp(y))\nprint(x[idx], peak_widths(y - base, idx, 0.5)[0])")


def fit_peaks(x, y, b, sign, found, o, fit, base_fit):
    """0.4.65 (B48): all the peaks fitted at once, each its own shape (`shapes`, \"gauss, lorentz\", else `fit`), widths shared
    (`sameWidth`), parameters fixed or limited (`fixed`, `lower`, `upper` by name: p1_center, p2_sigma…), and the baseline
    either subtracted first or fitted with them (`fitBase`: line | exp)."""
    from lmfit import models as M
    want = [t.strip() for t in str(o.get("shapes") or "").split(",")]
    shapes = [want[j] if j < len(want) and want[j] in SHAPES else fit for j in range(len(found))]
    model = pars = None
    for j, (cx, h, fw, _) in enumerate(found):
        mj, pj = shape_model(shapes[j], j + 1, cx, h, fw, x)
        model, pars = (mj, pj) if model is None else (model + mj, pars.update(pj) or pars)
    data = sign * (y - b)
    if base_fit:  # the baseline fitted with the peaks: the data as they are (turned over for dips)
        data = sign * y
        if base_fit == "exp":
            bm = M.ExponentialModel(prefix="b_")
            bp = bm.guess(np.clip(sign * b, 1e-12, None), x=x)
        else:
            bm = M.LinearModel(prefix="b_")
            sl, ic = np.polyfit(x, sign * b, 1)
            bp = bm.make_params(slope=sl, intercept=ic)
        model, pars = model + bm, pars.update(bp) or pars
    if o.get("sameWidth"):
        for j in range(2, len(found) + 1):
            if shapes[j - 1] == shapes[0]:
                pars[f"p{j}_sigma"].set(expr="p1_sigma")
    for key, how in (("fixed", "value"), ("lower", "min"), ("upper", "max")):
        for nm, v in (o.get(key) or {}).items():
            nm = nm.strip().replace(".", "_")
            if nm in pars and v not in (None, ""):
                if how == "value":
                    pars[nm].set(value=float(v), vary=False)
                else:
                    pars[nm].set(**{how: float(v)})
    try:
        r = model.fit(data, pars, x=x, max_nfev=20000)
    except Exception as e:
        raise ValueError(f"The peak fit did not converge: {e}")
    xf = np.linspace(x[0], x[-1], 800)
    comps = r.eval_components(x=xf)
    bl = sign * comps["b_"] if base_fit else np.interp(xf, x, b)
    cen, hts, fws, areas, cse, ase, parts = [], [], [], [], [], [], []
    for j in range(1, len(found) + 1):
        f = comps[f"p{j}_"]
        h, cx, fw = shape_of(lambda v, j=j: float(r.eval_components(x=np.array([v]))[f"p{j}_"][0]), xf, f)
        P = lambda n: r.params[f"p{j}_{n}"]
        se = lambda n: g(P(n).stderr, 3) if P(n).stderr is not None and np.isfinite(P(n).stderr) else "—"
        cen.append(cx); hts.append(h); fws.append(fw); areas.append(float(P("amplitude").value))
        cse.append(se("center") if shapes[j - 1] in ("gauss", "lorentz", "voigt", "pvoigt", "pearson7") else "—"); ase.append(se("amplitude"))
        parts.append(bl + sign * f)
    ss = float(np.sum(r.residual ** 2)); st = float(np.sum((data - data.mean()) ** 2))
    n, p = len(x), r.nvarys
    return {"shapes": shapes, "centres": cen, "heights": hts, "fwhm": fws, "areas": areas, "cse": cse, "ase": ase, "parts": parts, "xf": xf,
            "sum": sign * r.eval(x=xf) + (0 if base_fit else np.interp(xf, x, b)), "bline": np.interp(x, xf, bl), "resid": sign * (data - r.best_fit),
            "r2": 1 - ss / st if st else float("nan"), "sd": math.sqrt(ss / (n - p)) if n > p else float("nan"), "n": n, "p": p, "ok": bool(r.success),
            "base": {"line": "a straight line, fitted with the peaks", "exp": "an exponential, fitted with the peaks"}.get(base_fit, ""), "result": r}


def even(x, y):
    """Evenly spaced copies (linear interpolation onto as many points) when the spacing varies by more than 1 %."""
    d = np.diff(x)
    if len(d) and np.ptp(d) <= 0.01 * abs(d.mean()):
        return x, y, False
    xe = np.linspace(x[0], x[-1], len(x))
    return xe, np.interp(xe, x, y), True


W0 = 6.0  # the Morlet wavelet's frequency: the usual choice, nearly admissible
FOURIER = 4 * math.pi / (W0 + math.sqrt(2 + W0 ** 2))  # Fourier period of a scale (Torrence & Compo, table 1)


def morlet(y, dt, freqs):
    """Wavelet power |W|² / σ² of the Morlet transform at each frequency (rows) and point (columns), computed by
    the FFT with zero padding; and the cone of influence (the longest period each point can trust)."""
    n = len(y)
    pad = 1 << (int(math.ceil(math.log2(n))) + 1)
    yf = np.fft.fft(y - y.mean(), pad)
    w = 2 * math.pi * np.fft.fftfreq(pad, dt)
    var = float(np.var(y)) or 1.0
    power = np.empty((len(freqs), n))
    for i, f in enumerate(freqs):
        s = 1 / (f * FOURIER)
        psi = math.sqrt(2 * math.pi * s / dt) * math.pi ** -0.25 * np.exp(-((s * w - W0) ** 2) / 2) * (w > 0)
        power[i] = np.abs(np.fft.ifft(yf * psi)[:n]) ** 2 / var
    edge = np.minimum(np.arange(n), np.arange(n)[::-1]) * dt
    coi = FOURIER / math.sqrt(2) * np.maximum(edge, dt * 0.5)  # periods longer than this feel the ends
    return power, coi


def timefreq(table, ks, o):
    """Spectrogram or wavelet scalogram of each data set: a heat map of time against frequency, and the strongest
    frequency at each time (the ridge) as a table to graph."""
    from scipy.signal import spectrogram
    op = o.get("op", "cwt")
    xt = table.get("xTitle") or "X"
    ridges, plots, ans, uneven, xs = [], [], [], False, None
    for k in ks:
        x, y = series(table, k, o)
        if len(x) < 16:
            continue
        name, (x, y, u) = name_of(table, k), even(x, y)
        uneven |= u
        dt = float(x[1] - x[0])
        fs, span = 1 / dt, float(x[-1] - x[0])
        lo = float(o["low"]) if o.get("low") not in (None, "") else 2 / span
        hi = float(o["high"]) if o.get("high") not in (None, "") else fs / 2
        if not 0 < lo < hi:
            raise ValueError(f"The lowest frequency must be above 0 and below the highest ({g(fs / 2, 4)} per {xt} at most: half the sampling rate).")
        if op == "stft":
            m = int(o.get("window") or 0) or 1 << max(4, int(round(math.log2(len(y) / 8))))
            m = max(8, min(m, len(y)))
            f, tt, p = spectrogram(y - y.mean(), fs=fs, nperseg=m, noverlap=m * 3 // 4, scaling="spectrum")
            keep = (f >= lo) & (f <= hi)
            f, p, t = f[keep], p[keep], x[0] + tt
            if len(f) < 2:
                raise ValueError("Too few frequencies in that range for this window: widen the range or lengthen the window.")
            coi = None
        else:
            f = np.geomspace(lo, hi, int(o.get("nfreq") or 64))
            p, coi = morlet(y, dt, f)
            t = x
        ridge = f[np.argmax(p, axis=0)]
        trusted = p if coi is None else np.where((1 / f)[:, None] <= coi[None, :], p, 0)  # inside the cone of influence
        i, j = np.unravel_index(int(np.argmax(trusted if trusted.any() else p)), p.shape)
        ans.append(f"{name}: strongest at {g(f[i], 4)} per {xt} (period {g(1 / f[i], 4)}) around {xt} = {g(t[j], 4)}; "
                   f"the strongest frequency runs from {g(ridge[0], 3)} to {g(ridge[-1], 3)}")
        ridges.append((name, t, ridge))
        xs = t if xs is None or len(t) > len(xs) else xs

        def draw(ax, t=t, f=f, p=p, coi=coi, name=name):
            mesh = ax.pcolormesh(t, f, p, shading="auto", cmap="viridis", rasterized=True)
            if coi is not None:  # outside the cone of influence the ends of the record distort the power
                ax.fill_between(t, 1 / coi, f[0], where=1 / coi > f[0], color="white", alpha=0.45, linewidth=0)
                ax.set_yscale("log")
            ax.set_ylim(f[0], f[-1])
            ax.set_xlabel(xt[:20]); ax.set_ylabel(f"Frequency (per {xt[:10]})")
            ax.figure.colorbar(mesh, ax=ax, label="Power / variance" if coi is not None else "Power")
        plots.append(small_plot(f"{'Scalogram' if op == 'cwt' else 'Spectrogram'} · {name}"[:40], draw, w=110, h=60))
    if not ridges:
        raise ValueError("Each data set needs at least 16 points for a time–frequency picture.")
    title = "Wavelet scalogram" if op == "cwt" else "Spectrogram"
    tb = new_table(table, f"{table.get('name', 'Data')} strongest frequency", [r[0] for r in ridges], xs.tolist(), [np.interp(xs, r[1], r[2]).tolist() for r in ridges],
                   y_title=f"Strongest frequency (per {xt})")
    checks = [(None, "The data were not evenly spaced, so they were first interpolated onto even steps.")] if uneven else []
    if op == "cwt":
        checks.append((None, "The pale area at the ends (the cone of influence) is where the start and end of the record distort the power: read it with care."))
    else:
        checks.append((None, "A short window follows fast changes but blurs frequency; a long one separates frequencies but blurs time (Window, in points)."))
    how = ("the continuous wavelet transform with the Morlet wavelet (ω0 = 6; Torrence & Compo 1998), power normalised by the variance"
           if op == "cwt" else "the short-time Fourier transform (Hann window, 75 % overlap)")
    return result(title, "; ".join(ans) + ". The strongest frequency at each time can become a data table to graph.", [{"name": "Summary", "tables": [preview(tb)]}], checks, plots=plots, table=tb,
                  methods=f"Time–frequency analysis used {how} in Datum Plot (NumPy, SciPy).",
                  code="import numpy as np\n# Morlet wavelet power by FFT (Torrence & Compo 1998), w0 = 6\nf = np.geomspace(lo, hi, 64); s = 1 / (f * 4 * np.pi / (6 + np.sqrt(38)))\n"
                       "# for each s: psi = sqrt(2*pi*s/dt) * pi**-0.25 * exp(-(s*w - 6)**2 / 2) * (w > 0); W = ifft(fft(y - y.mean()) * psi)\n"
                       "from scipy.signal import spectrogram  # the short-time Fourier alternative")


def signal(table, ks, o):
    from scipy.signal import butter, sosfiltfilt
    op = o.get("op", "fft")
    if op in ("cwt", "stft"):
        return timefreq(table, ks, o)
    lo, hi = (float(o[k]) if o.get(k) not in (None, "") else None for k in ("low", "high"))
    xt = table.get("xTitle") or "X"
    out, curves, ans, plots, uneven = [], [], [], [], False
    for k in ks:
        x, y = series(table, k, o)
        if len(x) < 8:
            continue
        name = name_of(table, k)
        if op == "resample":
            n = int(o.get("n") or len(x))
            xe = np.linspace(x[0], x[-1], max(n, 2))
            out.append((name, xe, np.interp(xe, x, y)))
            ans.append(f"{name}: {len(x)} points → {len(xe)} evenly spaced")
            continue
        x, y, u = even(x, y)
        uneven |= u
        dx = float(x[1] - x[0])
        fs = 1 / dx
        if op == "fft":
            f = np.fft.rfftfreq(len(y), dx)
            a = 2 * np.abs(np.fft.rfft(y - y.mean())) / len(y)
            out.append((name, f, a))
            top = int(np.argmax(a[1:]) + 1) if len(a) > 1 else 0
            ans.append(f"{name}: the strongest frequency is {g(f[top], 4)} per {xt} (period {g(1 / f[top], 4)}, amplitude {g(a[top], 4)})")
            plots.append(small_plot(f"Spectrum · {name}"[:40], lambda ax, f=f, a=a, c=COLORS[k % 8]: (ax.plot(f, a, color=c, lw=1), ax.set_xlabel(f"Frequency (per {xt[:12]})"), ax.set_ylabel("Amplitude"))))
            continue
        nyq = fs / 2
        cut = {"lowpass": hi, "highpass": lo, "bandpass": [lo, hi]}[op]
        if cut is None or (op == "bandpass" and None in cut):
            raise ValueError("Enter the cut-off frequency (cycles per X unit)." if op != "bandpass" else "Enter the low and high cut-off frequencies.")
        c = np.atleast_1d(cut) / nyq
        if np.any(c <= 0) or np.any(c >= 1) or (op == "bandpass" and c[0] >= c[1]):
            raise ValueError(f"Cut-offs must lie between 0 and {g(nyq, 4)} (half the sampling rate of {g(fs, 4)} per {xt}).")
        sos = butter(int(o.get("order", 4) or 4), c if op == "bandpass" else c[0], btype={"lowpass": "low", "highpass": "high", "bandpass": "band"}[op], output="sos")
        yf = sosfiltfilt(sos, y)
        out.append((name, x, yf))
        curves.append({"set": k, "x": x.tolist(), "y": yf.tolist(), "label": ""})
        ans.append(f"{name}: filtered")
    if not out:
        raise ValueError("Each data set needs at least eight points.")
    xs = max((c[1] for c in out), key=len)
    title = {"fft": "Fourier spectrum", "lowpass": "Low-pass filter", "highpass": "High-pass filter", "bandpass": "Band-pass filter", "resample": "Resample"}[op]
    tb = new_table(table, f"{table.get('name', 'Data')} {title.lower()}", [c[0] for c in out], xs.tolist(), [np.interp(xs, c[1], c[2]).tolist() for c in out],
                   x_title=f"Frequency (per {xt})" if op == "fft" else None, y_title="Amplitude" if op == "fft" else None)
    checks = [(None, "The data were not evenly spaced, so they were first interpolated onto even steps.")] if uneven else []
    if op in ("lowpass", "highpass", "bandpass"):
        checks.append((None, "A Butterworth filter run forwards and backwards: no shift in X, but the edges of the curve are less reliable. Run twice, it halves the amplitude at the cut-off (−6 dB, not −3 dB)."))
    how = {"fft": "the amplitude spectrum by the fast Fourier transform (mean removed)", "lowpass": f"a low-pass Butterworth filter (cut-off {hi:g}, order {o.get('order', 4)})" if hi else "",
           "highpass": f"a high-pass Butterworth filter (cut-off {lo:g}, order {o.get('order', 4)})" if lo else "", "bandpass": f"a band-pass Butterworth filter ({lo:g} to {hi:g}, order {o.get('order', 4)})" if lo and hi else "",
           "resample": "linear interpolation onto evenly spaced points"}[op]
    return result(title, "; ".join(ans) + ". Make it a data table to graph or analyse it.", [{"name": "Summary", "tables": [preview(tb)]}], checks, plots=plots, curves=curves, table=tb,
                  methods=f"Signals were processed with {how}{', run forwards and backwards (zero phase)' if op in ('lowpass', 'highpass', 'bandpass') else ''} in Datum Plot (NumPy, SciPy).",
                  code="import numpy as np\nfrom scipy.signal import butter, sosfiltfilt\nf = np.fft.rfftfreq(len(y), dx); a = 2 * abs(np.fft.rfft(y - y.mean())) / len(y)\nyf = sosfiltfilt(butter(4, cut / (fs / 2), output='sos'), y)")
