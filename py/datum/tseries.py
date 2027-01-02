"""Time series (0.5.12, B56): a series at evenly spaced times (X, or the row order) and one of three views: its
autocorrelation (ACF and PACF with the white-noise band, the Ljung-Box test), an ARIMA model fitted by maximum
likelihood with a forecast and its 95 % interval (the order chosen by AICc over a small grid, or typed), and a
seasonal decomposition (STL, or moving averages) into trend, season and remainder. statsmodels; checked against R's
arima, acf and Box.test."""
import math

import numpy as np
from scipy import stats as st

from .analysis import COLORS, g, name_of, pv, result, small_plot, points


def series(table, k):
    x, y, _ = points(table, k, {"points": "mean"})
    o = np.argsort(x)
    x, y = np.asarray(x, float)[o], np.asarray(y, float)[o]
    if len(y) < 8:
        raise ValueError("A time series needs at least 8 values.")
    d = np.diff(x)
    if len(d) and (np.any(d <= 0) or np.ptp(d) > 1e-6 * max(abs(float(np.median(d))), 1e-12) + 0.01 * abs(float(np.median(d)))):
        raise ValueError("The times (X) must be evenly spaced, each once: fill the gaps (Data › Interpolate) or keep one value per time.")
    return x, y, float(np.median(d)) if len(d) else 1.0


def runs_median(y):
    """0.7.3 (NIST e-Handbook 1.3.5.13, Wald-Wolfowitz): runs of values above and below the median (values equal to
    it left out), with the normal approximation: (runs, n above, n below, Z, two-sided P), or None if too few."""
    y = np.asarray(y, float)
    s = y[y != np.median(y)] > np.median(y)
    n1, n2 = int(s.sum()), int(len(s) - s.sum())
    if n1 < 2 or n2 < 2:
        return None
    R = 1 + int(np.sum(s[1:] != s[:-1]))
    m = 2 * n1 * n2 / (n1 + n2) + 1
    v = 2 * n1 * n2 * (2 * n1 * n2 - n1 - n2) / ((n1 + n2) ** 2 * (n1 + n2 - 1))
    z = (R - m) / math.sqrt(v)
    return R, n1, n2, z, float(2 * st.norm.sf(abs(z)))


def acf_view(x, y, name, nl):
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.tsa.stattools import acf, pacf
    n = len(y)
    nl = int(min(nl or min(10 * math.log10(n), n - 1), n // 2 - 1, n - 1))
    a, p_ = acf(y, nlags=nl, fft=False), pacf(y, nlags=nl, method="ywm")
    band = 1.96 / math.sqrt(n)
    lb = acorr_ljungbox(y, lags=[nl], return_df=True)
    Q, pq = float(lb["lb_stat"].iloc[0]), float(lb["lb_pvalue"].iloc[0])
    rows = [[str(k), g(a[k], 4), g(p_[k], 4), "Yes" if abs(a[k]) > band else ""] for k in range(1, nl + 1)]

    def bars(vals, lab):
        def draw(ax):
            ks = np.arange(1, nl + 1)
            ax.vlines(ks, 0, vals[1:], color=COLORS[0], lw=1.4)
            ax.axhline(0, color="#333333", lw=0.6)
            for s in (band, -band):
                ax.axhline(s, color="#D55E00", lw=0.8, ls="--")
            ax.set_xlabel("Lag"); ax.set_ylabel(lab)
        return draw
    sig = [r[0] for r in rows if r[3]]
    ans = (f"{name}: " + (f"autocorrelation at lag{'s' if len(sig) > 1 else ''} {', '.join(sig[:6])}" if sig else "no autocorrelation beyond the white-noise band")
           + f"; Ljung-Box Q = {g(Q, 4)} over {nl} lags, P {pv(pq) if pv(pq).startswith('<') else '= ' + pv(pq)}.")
    tabs = [{"title": f"Autocorrelation · {name} (band ±{g(band, 3)} = ±1.96/√n)", "columns": ["Lag", "ACF", "PACF", "Beyond the band?"], "rows": rows},
            {"title": "Ljung-Box test: is the series white noise?", "columns": ["", "Value"], "rows": [["Q", g(Q, 5)], ["Lags", str(nl)], ["P value", pv(pq)], ["Answer", "No: it is autocorrelated" if pq < 0.05 else "No evidence of autocorrelation"]]}]
    rt = runs_median(y)
    if rt:  # 0.7.3 (NIST e-Handbook 1.3.5.13): the runs test, values above and below the median
        R, n1, n2, z, pz = rt
        ties = int(np.sum(np.asarray(y, float) == np.median(y)))
        tabs.append({"title": "Runs test: is the order random? (values above and below the median)", "columns": ["", "Value"],
                     "rows": [["Runs", str(R)], ["Above, below the median", f"{n1}, {n2}"], ["Equal to the median (left out)", str(ties)], ["Z", g(z, 5)], ["P value (two-tailed)", pv(pz)], ["Answer", "No: not in random order" if pz < 0.05 else "No evidence against a random order"]]})
    return ans, tabs, [small_plot(f"ACF · {name}", bars(a, "Autocorrelation"), 100, 50), small_plot(f"PACF · {name}", bars(p_, "Partial autocorrelation"), 100, 50)], []


def arima_view(x, y, step, name, o, k):
    import warnings
    from statsmodels.tsa.arima.model import ARIMA
    order = [int(v) for v in str(o.get("order") or "").replace(" ", "").split(",") if v.strip().lstrip("-").isdigit()]
    m = int(o.get("season") or 0)
    seas = [int(v) for v in str(o.get("sorder") or "").replace(" ", "").split(",") if v.strip().lstrip("-").isdigit()]
    h = int(o.get("ahead") or 10)
    n = len(y)

    def fit(od, so):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # 0.7.7 (NIST e-Handbook 6.6.2.3): with a difference, a drift (the differenced series' constant) on request
            diffs = od[1] + (so[1] if so else 0)
            trend = "c" if diffs == 0 else ("t" if diffs == 1 and o.get("drift") else "n")
            r = ARIMA(y, order=tuple(od), seasonal_order=(*so, m) if so and m > 1 else (0, 0, 0, 0), trend=trend).fit(cov_type="approx")  # the numerical Hessian, as R's arima
        kpar = len(r.params)
        aicc = r.aic + 2 * kpar * (kpar + 1) / max(n - kpar - 1, 1)
        return r, aicc
    tried = []
    if len(order) == 3:
        best = fit(order, seas if len(seas) == 3 else None) + (tuple(order),)
    else:
        best = None
        for d in (0, 1):
            for p_ in range(3):
                for q in range(3):
                    try:
                        r, a = fit((p_, d, q), seas if len(seas) == 3 else None)
                    except Exception:
                        continue
                    tried.append(((p_, d, q), a))
                    if best is None or a < best[1]:
                        best = (r, a, (p_, d, q))
        if best is None:
            raise ValueError("No ARIMA model could be fitted to this series.")
    r, aicc, od = best
    fc = r.get_forecast(h)
    mean, ci = np.asarray(fc.predicted_mean, float), np.asarray(fc.conf_int(alpha=0.05), float)
    xf = x[-1] + step * np.arange(1, h + 1)
    names = list(r.param_names) if hasattr(r, "param_names") else [f"p{i}" for i in range(len(r.params))]
    se = np.sqrt(np.diag(np.asarray(r.cov_params(), float))) if np.size(r.cov_params()) else np.full(len(r.params), np.nan)
    shown = {"x1": "drift"}  # 0.7.7: the drift row by its name
    prow = [[shown.get(nm, nm), g(float(v), 5), g(float(s_), 4), f"{g(float(v) - 1.96 * float(s_))} to {g(float(v) + 1.96 * float(s_))}"] for nm, v, s_ in zip(names, r.params, se)]
    lab = f"ARIMA({od[0]},{od[1]},{od[2]})" + (f"({seas[0]},{seas[1]},{seas[2]})[{m}]" if len(seas) == 3 and m > 1 else "")
    from statsmodels.stats.diagnostic import acorr_ljungbox
    res = np.asarray(r.resid, float)[max(od[1], 1):]
    nl = int(min(10, len(res) // 2 - 1))
    pq = float(acorr_ljungbox(res, lags=[nl], return_df=True)["lb_pvalue"].iloc[0]) if nl >= 1 else float("nan")
    rows = [["Model", lab + (" (chosen by AICc)" if tried else "")], ["Log likelihood", g(float(r.llf), 6)], ["AIC", g(float(r.aic), 6)], ["AICc", g(float(aicc), 6)], ["Residual variance (σ²)", g(float(r.params[-1]) if names[-1] == "sigma2" else float(np.var(res)), 5)],
            ["Residual SD (σ)", g(math.sqrt(float(r.params[-1]) if names[-1] == "sigma2" else float(np.var(res))), 5)],
            ["Residuals: Ljung-Box P", pv(pq) if math.isfinite(pq) else ""]]
    tabs = [{"title": f"{lab} · {name}", "columns": ["", "Value"], "rows": rows},
            {"title": "Parameters", "columns": ["Parameter", "Estimate", "Std. error", "95% CI"], "rows": prow},
            {"title": f"Forecast, {h} steps ahead", "columns": ["X", "Forecast", "95% interval"], "rows": [[g(a_), g(b_), f"{g(c_[0])} to {g(c_[1])}"] for a_, b_, c_ in zip(xf, mean, ci)]}]
    if tried:
        tabs.append({"title": "Models tried (AICc; lower is better)", "columns": ["Order (p, d, q)", "AICc"], "rows": [[str(t_[0]), g(t_[1], 6)] for t_ in sorted(tried, key=lambda t_: t_[1])]})
    checks = [(not math.isfinite(pq) or pq >= 0.05, f"{name}: the residuals {'look like white noise' if not math.isfinite(pq) or pq >= 0.05 else 'are still autocorrelated (Ljung-Box P = ' + pv(pq) + '): try another order'}.")]
    curve = {"set": k, "x": [float(x[-1]), *xf.tolist()], "y": [float(y[-1]), *mean.tolist()], "lo": [float(y[-1]), *ci[:, 0].tolist()], "hi": [float(y[-1]), *ci[:, 1].tolist()], "label": f"{lab} forecast", "dash": True}
    ans = f"{name}: {lab}; the next value is forecast at {g(float(mean[0]), 4)} (95% interval {g(float(ci[0, 0]), 4)} to {g(float(ci[0, 1]), 4)})."
    return ans, tabs, [], [curve], checks


def decompose_view(x, y, name, o, k):
    m = int(o.get("season") or 0)
    if m < 2 or len(y) < 2 * m:
        raise ValueError("Give the season's length in steps (e.g. 12 for months in a year) and at least two full seasons.")
    if o.get("method", "stl") == "stl":
        from statsmodels.tsa.seasonal import STL
        r = STL(y, period=m, robust=True).fit()
        how = "STL (robust loess)"
    else:
        from statsmodels.tsa.seasonal import seasonal_decompose
        r = seasonal_decompose(y, period=m, model="multiplicative" if o.get("method") == "mult" else "additive")
        how = "moving averages (" + ("multiplicative" if o.get("method") == "mult" else "additive") + ")"
    tr, se_, re_ = (np.asarray(v, float) for v in (r.trend, r.seasonal, r.resid))
    ok = np.isfinite(re_) & np.isfinite(tr)
    var = lambda v: float(np.nanvar(v))
    fs = max(0.0, 1 - var(re_[ok]) / var((se_ + re_)[ok])) if o.get("method") != "mult" else float("nan")
    ft = max(0.0, 1 - var(re_[ok]) / var((tr + re_)[ok])) if o.get("method") != "mult" else float("nan")
    one = np.array([np.nanmean(se_[i::m]) for i in range(m)])  # each step's effect, averaged over the seasons
    rows = [["Method", how], ["Season length", str(m)], ["Strength of trend (0–1)", g(ft, 3)], ["Strength of season (0–1)", g(fs, 3)], ["Largest seasonal effect", f"step {int(np.nanargmax(one)) + 1} of {m}: {g(float(np.nanmax(one)), 4)}"],
            ["Smallest seasonal effect", f"step {int(np.nanargmin(one)) + 1} of {m}: {g(float(np.nanmin(one)), 4)}"]]
    plots = []
    for lab_, v in (("Trend", tr), ("Season", se_), ("Remainder", re_)):
        def draw(ax, v=v, lab_=lab_):
            ax.plot(x, v, color=COLORS[0] if lab_ != "Remainder" else "#8A96A3", lw=1)
            if lab_ == "Remainder":
                ax.axhline(0 if o.get("method") != "mult" else 1, color="#333333", lw=0.6)
            ax.set_ylabel(lab_)
        plots.append(small_plot(f"{lab_} · {name}", draw, 120, 40))
    curve = {"set": k, "x": x[np.isfinite(tr)].tolist(), "y": tr[np.isfinite(tr)].tolist(), "label": "Trend", "dash": True}
    ans = f"{name}: trend strength {g(ft, 2)}, season strength {g(fs, 2)} (season of {m} steps; {how})."
    return ans, [{"title": f"Seasonal decomposition · {name}", "columns": ["", "Value"], "rows": rows},
                 {"title": "Seasonal effect at each step", "columns": ["Step", "Effect"], "rows": [[str(i + 1), g(float(v), 4)] for i, v in enumerate(one)]}], plots, [curve]


def timeseries(table, ks, o):
    view = o.get("view", "acf")
    answers, tabs, plots, curves, checks = [], [], [], [], []
    for k in ks:
        name = name_of(table, k)
        try:
            x, y, step = series(table, k)
        except ValueError as e:
            checks.append((False, f"{name}: {e}"))
            continue
        if view == "arima":
            a, t, p_, c, ch = arima_view(x, y, step, name, o, k)
            checks += ch
        elif view == "decompose":
            a, t, p_, c = decompose_view(x, y, name, o, k)
        else:
            a, t, p_, c = acf_view(x, y, name, int(o.get("lags") or 0))
        answers.append(a); tabs += t; plots += p_; curves += c
    if not answers:
        raise ValueError(checks[0][1] if checks else "Choose a data set.")
    what = {"acf": "the autocorrelation and partial autocorrelation functions with the Ljung-Box test", "arima": "an ARIMA model fitted by maximum likelihood (order by AICc unless given), with a forecast and its 95% interval",
            "decompose": "a seasonal decomposition (" + ("STL" if o.get("method", "stl") == "stl" else "moving averages") + ")"}[view]
    return result("Time series", " ".join(answers), [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"Each series was analysed by {what} in Datum Plot (statsmodels).",
                  legend={"arima": "Dashed: the forecast; shaded: its 95% interval.", "decompose": "Dashed: the trend."}.get(view, ""),
                  code="import numpy as np\nfrom statsmodels.tsa.arima.model import ARIMA\nr = ARIMA(np.asarray(y, float), order=(1, 0, 0)).fit()\nprint(r.summary())\nprint(r.get_forecast(10).summary_frame())")
