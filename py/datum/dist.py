"""Distribution fitting (B50, 0.4.71): each data set fitted by maximum likelihood to normal, log-normal, Weibull, gamma,
exponential, logistic and Gumbel distributions; parameters with standard errors (observed information), log-likelihood,
AIC and BIC; Kolmogorov-Smirnov and Anderson-Darling statistics with P values by a parametric bootstrap (the parameters
are estimated from the same data, so the usual tables would be too lenient); a histogram with the fitted densities and a
Q-Q plot of the best fit."""
import math

import numpy as np
from scipy import stats as st

from .analysis import COLORS, g, name_of, result, small_plot, values
from .groups import p_text

# name, scipy distribution, positive values only, parameter names, (data → scipy args), (scipy args → shown parameters)
DISTS = {
    "normal": ("Normal", st.norm, False, ("mean", "SD")),
    "lognormal": ("Log-normal", st.lognorm, True, ("meanlog", "sdlog")),
    "weibull": ("Weibull", st.weibull_min, True, ("shape", "scale")),
    "gamma": ("Gamma", st.gamma, True, ("shape", "rate")),
    "exponential": ("Exponential", st.expon, True, ("rate",)),
    "logistic": ("Logistic", st.logistic, False, ("location", "scale")),
    "gumbel": ("Gumbel (largest)", st.gumbel_r, False, ("location", "scale")),
    # 0.7.7 (NIST e-Handbook 1.4.2.9, fatigue life): chosen on request, not by default (the 3-parameter fit is slow)
    "birnbaum": ("Birnbaum-Saunders (fatigue life)", st.fatiguelife, True, ("shape", "scale")),
    "weibull3": ("Weibull (3-parameter)", st.weibull_min, True, ("location", "shape", "scale")),
}
DEFAULT = ["normal", "lognormal", "weibull", "gamma", "exponential", "logistic", "gumbel"]


def frozen(d, p):
    """The scipy distribution for shown parameters p."""
    D = DISTS[d][1]
    return {"normal": lambda: D(p[0], p[1]), "lognormal": lambda: D(p[1], scale=math.exp(p[0])), "weibull": lambda: D(p[0], scale=p[1]),
            "gamma": lambda: D(p[0], scale=1 / p[1]), "exponential": lambda: D(scale=1 / p[0]), "logistic": lambda: D(p[0], p[1]), "gumbel": lambda: D(p[0], p[1]),
            "birnbaum": lambda: D(p[0], scale=p[1]), "weibull3": lambda: D(p[1], loc=p[0], scale=p[2])}[d]()


def mle(d, x):
    """Maximum-likelihood parameters (as shown), in closed form where there is one."""
    if d == "normal":
        return [float(x.mean()), float(x.std())]  # the MLE: SD with n, not n − 1
    if d == "lognormal":
        lx = np.log(x)
        return [float(lx.mean()), float(lx.std())]
    if d == "exponential":
        return [float(1 / x.mean())]
    if d == "weibull":
        c, _, s = st.weibull_min.fit(x, floc=0)
        return [float(c), float(s)]
    if d == "gamma":
        a, _, s = st.gamma.fit(x, floc=0)
        return [float(a), float(1 / s)]
    if d == "birnbaum":
        c, _, s = st.fatiguelife.fit(x, floc=0)
        return [float(c), float(s)]
    if d == "weibull3":  # the location below the smallest value, started from the 2-parameter fit
        c0, _, s0 = st.weibull_min.fit(x, floc=0)
        c, loc, s = st.weibull_min.fit(x, c0, loc=0.5 * float(x.min()), scale=s0)
        if not (loc < x.min() and c > 0 and s > 0):
            raise ValueError("no 3-parameter Weibull fit")
        return [float(loc), float(c), float(s)]
    loc, sc = DISTS[d][1].fit(x)
    return [float(loc), float(sc)]


def nll(d, p, x):
    if d == "weibull3":
        return -float(np.sum(frozen(d, p).logpdf(x))) if all(math.isfinite(v) for v in p) and p[1] > 0 and p[2] > 0 and p[0] < float(np.min(x)) else math.inf
    if any(not math.isfinite(v) for v in p) or (d != "normal" and d != "logistic" and d != "gumbel" and min(p) <= 0) or (d in ("normal", "logistic", "gumbel") and p[1] <= 0):
        return math.inf
    return -float(np.sum(frozen(d, p).logpdf(x)))


def hessian_se(d, p, x):
    """Standard errors from the observed information: the inverse of the Hessian of −log-likelihood (central differences)."""
    k, p = len(p), np.array(p, float)
    h = 1e-4 * np.maximum(np.abs(p), 1e-3)
    H = np.zeros((k, k))
    f0 = nll(d, p, x)
    for i in range(k):
        for j in range(i, k):
            ei, ej = np.eye(k)[i] * h[i], np.eye(k)[j] * h[j]
            if i == j:
                H[i, i] = (nll(d, p + ei, x) - 2 * f0 + nll(d, p - ei, x)) / h[i] ** 2
            else:
                H[i, j] = H[j, i] = (nll(d, p + ei + ej, x) - nll(d, p + ei - ej, x) - nll(d, p - ei + ej, x) + nll(d, p - ei - ej, x)) / (4 * h[i] * h[j])
    try:
        cov = np.linalg.inv(H)
        return [math.sqrt(v) if v > 0 else float("nan") for v in np.diag(cov)]
    except np.linalg.LinAlgError:
        return [float("nan")] * k


def ks_ad(F, x):
    """Kolmogorov-Smirnov D and Anderson-Darling A² of sorted data x against the CDF F."""
    n = len(x)
    u = np.clip(F(np.sort(x)), 1e-300, 1 - 1e-16)
    i = np.arange(1, n + 1)
    D = max(float(np.max(i / n - u)), float(np.max(u - (i - 1) / n)))
    A2 = -n - float(np.sum((2 * i - 1) * (np.log(u) + np.log(1 - u[::-1])))) / n
    return D, A2


def fit_one(d, x, mc, rng):
    p = mle(d, x)
    F = frozen(d, p)
    D, A2 = ks_ad(F.cdf, x)
    ll = -nll(d, p, x)
    k, n = len(p), len(x)
    pD = pA = None
    if mc:  # parametric bootstrap: samples from the fitted distribution, refitted, the same statistics
        hD = hA = 0
        for _ in range(mc):
            s = F.rvs(size=n, random_state=rng)
            try:
                q = frozen(d, mle(d, s))
                d_, a_ = ks_ad(q.cdf, s)
            except Exception:
                continue
            hD += d_ >= D
            hA += a_ >= A2
        pD, pA = (hD + 1) / (mc + 1), (hA + 1) / (mc + 1)
    return {"p": p, "se": hessian_se(d, p, x), "ll": ll, "aic": 2 * k - 2 * ll, "bic": k * math.log(n) - 2 * ll, "D": D, "A2": A2, "pD": pD, "pA": pA, "F": F}


def distfit(table, ks, o):
    want = [d for d in (o.get("dists") or DEFAULT) if d in DISTS]
    mc = max(0, min(9999, int(o.get("mc", 199) or 0)))  # 199: about a second per data set; raise it for finer P values
    rows, ans, plots, skipped, prows = [], [], [], set(), []
    for k in ks:
        x = np.array([v for v, _ in values(table, k)], float)
        x = x[np.isfinite(x)]
        name = name_of(table, k)
        if len(x) < 5:
            ans.append(f"{name}: too few values (at least 5)"); continue
        fits = {}
        for d in want:
            if DISTS[d][2] and np.any(x <= 0):
                skipped.add(DISTS[d][0]); continue
            try:
                fits[d] = fit_one(d, x, mc, np.random.default_rng(12345))
            except Exception:
                skipped.add(DISTS[d][0])
        if not fits:
            ans.append(f"{name}: no distribution could be fitted"); continue
        best = min(fits, key=lambda d: fits[d]["aic"])
        for d in sorted(fits, key=lambda d: fits[d]["aic"]):
            f = fits[d]
            pars = ", ".join(f"{nm} {g(v, 5)} ± {g(s, 3)}" for nm, v, s in zip(DISTS[d][3], f["p"], f["se"]))
            rows.append([name, DISTS[d][0], pars, g(f["ll"], 6), g(f["aic"], 6), g(f["aic"] - fits[best]["aic"], 3), g(f["D"], 4) + (f" ({p_text(f['pD'])})" if f["pD"] is not None else ""),
                         g(f["A2"], 4) + (f" ({p_text(f['pA'])})" if f["pA"] is not None else "")])
            prows += [[name, DISTS[d][0], nm, g(v, 6), g(s, 4)] for nm, v, s in zip(DISTS[d][3], f["p"], f["se"])]  # 0.7.7: one number a cell
        fb = fits[best]
        ans.append(f"{name}: {DISTS[best][0].lower()} fits best by AIC" + (f" (Anderson-Darling {p_text(fb['pA'])})" if fb["pA"] is not None else ""))
        c = COLORS[k % 8]
        def hist(ax, x=x, fits=fits, c=c):
            ax.hist(x, bins=min(30, max(5, int(math.sqrt(len(x))))), density=True, color=c, alpha=0.35, edgecolor="white")
            xs = np.linspace(x.min() - 0.1 * np.ptp(x), x.max() + 0.1 * np.ptp(x), 200)
            for i, (d, f) in enumerate(sorted(fits.items(), key=lambda t: t[1]["aic"])[:3]):
                ax.plot(xs, f["F"].pdf(xs), lw=1.2, ls=["-", "--", ":"][i], color="#333333", label=DISTS[d][0])
            ax.legend(fontsize=6, frameon=False)
        def qq(ax, x=x, F=fb["F"], c=c):
            xs = np.sort(x)
            q = F.ppf((np.arange(1, len(xs) + 1) - 0.5) / len(xs))
            ax.plot(q, xs, "o", ms=3, color=c)
            lo, hi = min(q.min(), xs.min()), max(q.max(), xs.max())
            ax.plot([lo, hi], [lo, hi], color="#8D9AAB", lw=0.8)
            ax.set_xlabel("Fitted quantiles"); ax.set_ylabel("Data")
        plots += [small_plot(f"Fits · {name}"[:40], hist), small_plot(f"Q–Q, {DISTS[best][0]} · {name}"[:40], qq)]
    if not rows:
        raise ValueError("; ".join(ans) or "Choose a data set with values.")
    checks = [(None, "Lower AIC is better; a ΔAIC under 2 means the two fit about equally well. Small P values (KS, AD) say the data stray from that distribution.")]
    if mc:
        checks.append((None, f"P values by a parametric bootstrap ({mc} samples from each fitted distribution, refitted each time), because the parameters were estimated from the same data."))
    if skipped:
        checks.append((None, f"Not fitted: {', '.join(sorted(skipped))} (needs values above 0)."))
    return result("Distribution fit", "; ".join(ans) + ".", [{"name": "Summary", "tables": [{"title": "Fits, best first", "columns": ["Data set", "Distribution", "Parameters ± SE", "Log-likelihood", "AIC", "ΔAIC", "Kolmogorov-Smirnov D (P)", "Anderson-Darling A² (P)"], "rows": rows},
                                                                                {"title": "Parameters", "columns": ["Data set", "Distribution", "Parameter", "Estimate", "SE"], "rows": prows}]}],
                  checks, plots=plots, methods="Distributions were fitted by maximum likelihood (SciPy); standard errors from the observed information; Kolmogorov-Smirnov and Anderson-Darling statistics"
                  + (f" with P values from a parametric bootstrap of {mc} samples" if mc else "") + "; models compared by AIC, in Datum Plot.",
                  code="from scipy import stats\nc, loc, scale = stats.weibull_min.fit(x, floc=0)\nprint(stats.goodness_of_fit(stats.weibull_min, x, known_params={'loc': 0}, statistic='ad'))")
