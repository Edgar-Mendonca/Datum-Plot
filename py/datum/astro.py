"""Astronomy (0.5.8, K7): a light curve's period. The generalised (floating-mean, weighted) Lomb-Scargle periodogram of
Zechmeister & Kürster (2009) on the frequency grid of VanderPlas (2018), the false-alarm probability of the highest
peak by Baluev (2008), the best sinusoid with its amplitude, the period's standard error, and the curve folded on it.
Checked against astropy's LombScargle (power, grid and false-alarm probability)."""
import math

import numpy as np
from scipy.optimize import curve_fit
from scipy.special import gammaln

from . import stats
from .analysis import COLORS, g, name_of, result, small_plot


def series(table, k):
    """Time, brightness and uncertainty (None without) of data set k of an XY table; excluded and empty rows left out.
    Mean/SD/N data sets give their SD as the uncertainty; replicates are averaged."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    c0, w = stats.set_columns(table)[k]
    rep = table["sets"][k]["entry"] == "rep"
    t, y, e = [], [], []
    for r in range(table["rows"]):
        x = stats.value(table, r, 0, ex)
        if rep:
            v = [u for u in (stats.value(table, r, c, ex) for c in range(c0, c0 + w)) if u is not None and math.isfinite(u)]
            yv, ev = (float(np.mean(v)) if v else None), None
        else:
            yv, ev = stats.value(table, r, c0, ex), stats.value(table, r, c0 + 1, ex)
        if x is None or yv is None or not math.isfinite(x) or not math.isfinite(yv):
            continue
        t.append(x); y.append(yv); e.append(ev if ev is not None and ev > 0 else None)
    dy = np.array(e, float) if e and all(v is not None for v in e) else None
    return np.array(t, float), np.array(y, float), dy


def grid(t, pmin=None, pmax=None, spp=10, nyq=5):
    """Frequencies from 1/pmax (or half a peak width) to 1/pmin (or five times the average Nyquist frequency)."""
    T = t.max() - t.min()
    df = 1.0 / T / spp
    fmin = 1.0 / pmax if pmax else 0.5 * df
    fmax = 1.0 / pmin if pmin else nyq * 0.5 * len(t) / T
    n = 1 + int(round((fmax - fmin) / df))
    if n > 400000:  # very long baselines: a coarser grid, still several points per peak
        n, df = 400000, (fmax - fmin) / 399999
    return fmin + df * np.arange(n)


def power(t, y, dy, f):
    """Generalised Lomb-Scargle power ('standard' normalisation, 0 to 1) at each frequency."""
    w = np.ones_like(y) if dy is None else 1.0 / dy ** 2
    w = w / w.sum()
    t = t - t.min()  # phases stay precise for times such as Julian dates
    y = y - np.dot(w, y)
    YY = np.dot(w, y * y)
    out = np.empty(len(f))
    for i in range(0, len(f), 2000):
        wt = 2 * np.pi * np.outer(f[i:i + 2000], t)
        c, s = np.cos(wt), np.sin(wt)
        C, S = c @ w, s @ w
        YC, YS = c @ (w * y), s @ (w * y)
        CC = (c * c) @ w - C * C
        SS = (s * s) @ w - S * S
        CS = (c * s) @ w - C * S
        D = CC * SS - CS * CS
        out[i:i + 2000] = (SS * YC ** 2 + CC * YS ** 2 - 2 * CS * YC * YS) / (YY * D)
    return out


def fap(z, fmax, t, dy):
    """Baluev's (2008) false-alarm probability of the highest peak of power z (standard normalisation)."""
    n = len(t)
    w = np.ones_like(t) if dy is None else 1.0 / dy ** 2
    var_t = np.dot(w, t * t) / w.sum() - (np.dot(w, t) / w.sum()) ** 2
    W = fmax * math.sqrt(4 * math.pi * var_t)
    gam = math.sqrt(2 / (n - 1)) * math.exp(gammaln((n - 1) / 2) - gammaln((n - 2) / 2))
    tau = gam * W * (1 - z) ** (0.5 * (n - 4)) * math.sqrt(0.5 * (n - 1) * z)
    single = (1 - z) ** (0.5 * (n - 3))
    return float(min(1.0, -math.expm1(-tau) + single * math.exp(-tau)))


def peaks(p, k=5):
    """The k highest local maxima of the periodogram (indices)."""
    i = np.where((p[1:-1] > p[:-2]) & (p[1:-1] >= p[2:]))[0] + 1
    return list(i[np.argsort(p[i])[::-1]][:k])


def lightcurve(table, ks, o):
    t, y, dy = series(table, ks[0])
    if len(t) < 10:
        raise ValueError("A light curve needs at least ten times with a brightness.")
    if np.ptp(t) <= 0:
        raise ValueError("The times are all equal.")
    mag = o.get("unit", "mag") == "mag"
    num = lambda k: float(o[k]) if str(o.get(k, "")).strip() not in ("", "None") else None
    pmin, pmax = num("pmin"), num("pmax")
    if (pmin is not None and pmin <= 0) or (pmax is not None and pmax <= 0) or (pmin and pmax and pmin >= pmax):
        raise ValueError("The shortest period must be positive and below the longest.")
    f = grid(t, pmin, pmax)
    p = power(t, y, dy, f)
    top = peaks(p) or [int(np.argmax(p))]
    b = top[0]
    f0, P0 = float(f[b]), float(1 / f[b])
    prob = fap(float(p[b]), float(f[-1]), t, dy)
    model = lambda tt, ff, c, a, s_: c + a * np.cos(2 * np.pi * ff * tt) + s_ * np.sin(2 * np.pi * ff * tt)
    t0 = float(t.min())
    (ff, c, a, s_), cov = curve_fit(model, t - t0, y, p0=[f0, float(np.mean(y)), 0.0, 0.0], sigma=dy, absolute_sigma=dy is not None)
    se = np.sqrt(np.diag(cov))
    P = 1 / ff
    sP = se[0] / ff ** 2
    amp = math.hypot(a, s_)
    s_amp = math.sqrt((a * se[2]) ** 2 + (s_ * se[3]) ** 2) / amp if amp > 0 else float("nan")
    ph0 = math.atan2(s_, a) / (2 * np.pi * ff)  # time after t0 of the model's maximum
    tmax = t0 + ph0 % P
    tbright = tmax if not mag else tmax + P / 2  # magnitudes: brightest at the minimum
    res = y - model(t - t0, ff, c, a, s_)
    T = float(np.ptp(t))
    cycles = T / P
    dt = np.median(np.diff(np.sort(t)))
    rows = [["Period", g(P, 6), g(sP, 2), "from the sinusoid fitted at the highest peak"],
            ["Frequency", g(ff, 6), g(se[0], 2), "cycles per time unit"],
            ["Semi-amplitude", g(amp, 4), g(s_amp, 2), "of the brightness"],
            ["Mean brightness", g(c, 6), g(se[1], 2), ""],
            ["Time of greatest brightness", g(tbright, 8), "", "the model's brightest point (the epoch for folding)"],
            ["Highest power", g(float(p[b]), 4), "", "generalised Lomb-Scargle, 0 to 1"],
            ["False-alarm probability", g(prob, 3), "", "of a peak this high from noise alone (Baluev 2008)"],
            ["Residual SD", g(float(np.std(res, ddof=4)), 4), "", "after the sinusoid"]]
    others = [[str(i + 1), g(float(1 / f[j]), 6), g(float(p[j]), 4), g(fap(float(p[j]), float(f[-1]), t, dy), 3)] for i, j in enumerate(top)]
    how = [["Times", f"{len(t)} from {g(t.min(), 8)} to {g(t.max(), 8)}", f"a baseline of {g(T, 5)}; median spacing {g(dt, 3)}"],
           ["Uncertainties", "used as weights (1/σ²)" if dy is not None else "none given: equal weights", ""],
           ["Frequency grid", f"{len(f)} frequencies, {g(f[0], 4)} to {g(f[-1], 4)}", f"periods {g(1 / f[-1], 4)} to {g(1 / f[0], 4)}"]]
    ylab = name_of(table, ks[0])

    def pgram(ax):
        ax.plot(1 / f, p, color=COLORS[0], lw=0.7)
        ax.plot([P0], [p[b]], "v", color="#D55E00", ms=5)
        ax.set_xscale("log")
        ax.set_xlabel("Period")
        ax.set_ylabel("Power")

    def folded(ax):
        ph = ((t - tbright) / P) % 1
        for k in (0, 1):
            if dy is not None:
                ax.errorbar(ph + k, y, yerr=dy, fmt="o", ms=2.5, color=COLORS[0], ecolor="#8A96A3", elinewidth=0.5, alpha=0.8 if k == 0 else 0.4)
            else:
                ax.plot(ph + k, y, "o", ms=2.5, color=COLORS[0], alpha=0.8 if k == 0 else 0.4)
        q = np.linspace(0, 2, 400)
        ax.plot(q, model(tbright - t0 + q * P, ff, c, a, s_), color="#D55E00", lw=1.0)
        ax.set_xlabel(f"Phase (P = {g(P, 6)})")
        ax.set_ylabel(ylab)
        if mag:
            ax.invert_yaxis()

    def raw(ax):
        ax.plot(t, y, "o", ms=2, color=COLORS[0])
        q = np.linspace(t.min(), t.max(), min(4000, max(400, int(40 * cycles))))
        ax.plot(q, model(q - t0, ff, c, a, s_), color="#D55E00", lw=0.6)
        ax.set_xlabel(table.get("xTitle") or "Time")
        ax.set_ylabel(ylab)
        if mag:
            ax.invert_yaxis()

    checks = [(prob < 0.01, f"False-alarm probability {g(prob, 3)}: " + ("the period is unlikely to come from noise." if prob < 0.01 else "the peak could come from noise; more data, or a narrower period range, may settle it.")),
              (cycles >= 3, f"The data span {g(cycles, 3)} cycles" + ("." if cycles >= 3 else ": fewer than three, so the period is poorly fixed."))]
    if pmin is None and P < 2 * dt:
        checks.append((None, f"The period is shorter than twice the median spacing ({g(dt, 3)}): it may be an alias of a longer one; look at the other peaks."))
    if len(top) > 1 and p[top[1]] > 0.8 * p[b]:
        checks.append((None, f"A second peak at P = {g(float(1 / f[top[1]]), 6)} is nearly as high: check both by folding."))
    ans = f"Period {g(P, 6)} ± {g(sP, 2)} (frequency {g(ff, 6)}), semi-amplitude {g(amp, 3)}; false-alarm probability {g(prob, 3)}."
    tabs = [{"name": "Period", "tables": [{"title": "Best period", "columns": ["", "Value", "SE", ""], "rows": rows},
                                          {"title": "Highest peaks", "columns": ["Peak", "Period", "Power", "False-alarm probability"], "rows": others},
                                          {"title": "How the numbers were found", "columns": ["", "Value", ""], "rows": how}]}]
    return result("Light curve", ans, tabs, checks, plots=[small_plot("Periodogram", pgram, 120, 55), small_plot("Folded light curve", folded, 120, 60), small_plot("Light curve and model", raw, 120, 55)],
                  methods="The period was found with the generalised (floating-mean" + (", 1/σ²-weighted" if dy is not None else "") + ") Lomb-Scargle periodogram (Zechmeister & Kürster 2009), the false-alarm probability of the highest peak by Baluev (2008), and the period's standard error from a sinusoid fitted by least squares at that peak. Datum Plot (NumPy, SciPy).",
                  code="import numpy as np\nfrom scipy.signal import lombscargle\nt, m = np.asarray(x, float), np.asarray(y, float)\nf = np.linspace(1 / np.ptp(t), 2.5 * len(t) / np.ptp(t), 20000)\np = lombscargle(t, m - m.mean(), 2 * np.pi * f, normalize=True)\nprint('Period', 1 / f[p.argmax()])")
