"""Analyses on a data table. `run(kind, table, sets, options)` returns one shape for every kind:

    {"title", "answer", "tabs": [{"name", "tables": [{"title", "columns", "rows"}]}], "checks": [[ok, text]],
     "methods", "legend", "code", "plots": [{"title", "svg"}], "curves": [...], "cells": [[row, col]]}

`curves` are drawn on the table's graphs (fitted lines with bands and an equation label); `cells`
are values an analysis suggests excluding (outliers). Numbers in tables are already formatted text.
"""
import io
import contextvars
import math
from itertools import combinations

import numpy as np
from scipy import stats as st

from . import stats
from .models import MODELS, R

ALPHA = 0.05


# ---------- formatting ----------
class Num(str):
    """0.6.41 (DP-011): a number shown as text that keeps its full value (`v`): result tables show the text, and
    `run` adds each table's full-precision numbers beside it (`values`), for exports, study replay and the AI Link."""
    v: float


def num_text(text, v):
    s = Num(text)
    s.v = v
    return s


def g(v, d=5):
    """A number with `d` significant digits, as text (0.6.41: a Num keeping the full value)."""
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "—"
    if isinstance(v, (int, np.integer)):
        return num_text(str(int(v)), int(v))
    v = float(v)
    if v == 0:
        return num_text("0", 0.0)
    if not 1e-4 <= abs(v) < 1e7:
        return num_text(f"{v:.{d - 1}e}", v)
    places = d - 1 - math.floor(math.log10(abs(v)))
    dec = max(0, places)
    out = f"{round(v, places):.{dec}f}"
    return num_text(out.rstrip("0").rstrip(".") if "." in out else out, v)


def full_values(r):
    """0.6.41 (DP-011): each result table gets `values`, its cells' full-precision numbers (null where a cell is not a
    single number), so nothing downstream has to read back the rounded text."""
    for tab in r.get("tabs") or []:
        for t in tab.get("tables") or []:
            vals = [[c.v if isinstance(c, Num) and math.isfinite(c.v) else None for c in row] for row in t.get("rows") or []]
            if any(v is not None for row in vals for v in row):
                t["values"] = vals
    return r


def pv(p):
    """APA-style P value: exact, or < 0.0001."""
    return "—" if p is None or not math.isfinite(p) else "< 0.0001" if p < 1e-4 else f"{p:.4f}"


# 0.4.25 (#69): the analysis being run asked for a fourth star (**** for P ≤ 0.0001), some journals' style
FOUR = contextvars.ContextVar("four_stars", default=False)


def stars(p, four=None):
    """ns for P > 0.05, * for P ≤ 0.05, ** ≤ 0.01, *** ≤ 0.001, and **** ≤ 0.0001 when asked (0.4.25, #69: ≤, as journals
    write the thresholds)."""
    four = FOUR.get() if four is None else four
    if p is None or not math.isfinite(p) or p > 0.05:
        return "ns"
    return "*" if p > 0.01 else "**" if p > 0.001 else "***" if not four or p > 0.0001 else "****"


def star_legend(text, four):
    """A figure legend's star key, with ≤ and the fourth star when asked."""
    key = "* P ≤ 0.05, ** P ≤ 0.01, *** P ≤ 0.001" + (", **** P ≤ 0.0001" if four else "")
    return text.replace("* P < 0.05, ** P < 0.01, *** P < 0.001", key)


def name_of(table, k):
    return table["sets"][k].get("title") or f"Data set {chr(65 + k)}"


def chosen(table, sets):
    n = len(table["sets"])
    return [k for k in (sets or range(n)) if 0 <= k < n]


# ---------- data ----------
def points(table, k, o):
    """(x, y, cells) of data set k: every replicate (or the means), inside the fit range."""
    pts = stats.summarize(table)[k]
    lo, hi = o.get("xmin"), o.get("xmax")
    xs, ys, cells = [], [], []
    c0 = stats.set_columns(table)[k][0]
    ex = {tuple(e) for e in table.get("excluded", [])}
    for p in pts:
        if (lo is not None and p["x"] < lo) or (hi is not None and p["x"] > hi):
            continue
        if o.get("points", "each") == "mean" or table["sets"][k]["entry"] != "rep" or stats.set_columns(table)[k][1] == 1:  # one value per row: the mean is the value
            xs.append(p["x"]); ys.append(p["mean"]); cells.append([p["row"], c0])
        else:
            for j in range(stats.set_columns(table)[k][1]):
                v = stats.value(table, p["row"], c0 + j, ex)
                if v is not None:
                    xs.append(p["x"]); ys.append(v); cells.append([p["row"], c0 + j])
    return np.asarray(xs, float), np.asarray(ys, float), cells


def values(table, k):
    """Every Y value of data set k with its cell, for column statistics."""
    c0, w = stats.set_columns(table)[k]
    ex = {tuple(e) for e in table.get("excluded", [])}
    out = [(stats.value(table, r, c, ex), [r, c]) for r in range(table["rows"]) for c in range(c0, c0 + (w if table["sets"][k]["entry"] == "rep" else 1))]
    return [(v, cell) for v, cell in out if v is not None and math.isfinite(v)]


def grid(x, n=200):
    lo, hi = float(np.min(x)), float(np.max(x))
    return np.geomspace(lo, hi, n) if lo > 0 and hi / lo > 50 else np.linspace(lo, hi, n)


def small_plot(title, draw, w=70, h=50):
    """A small matplotlib picture (residuals, QQ…) as SVG for the results sheet."""
    import matplotlib
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    with matplotlib.rc_context({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 8, "svg.fonttype": "none", "svg.hashsalt": "datum-plot"}):
        fig = Figure(figsize=(w / 25.4, h / 25.4), dpi=72, layout="constrained")
        FigureCanvasAgg(fig)
        ax = fig.add_subplot()
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        draw(ax)
        for ln in ax.get_lines():  # thousands of points become a picture inside the SVG (D17)
            if len(ln.get_xdata()) > 5000:
                ln.set_rasterized(True)
        buf = io.StringIO()
        fig.savefig(buf, format="svg", metadata={"Date": None})
    return {"title": title, "svg": buf.getvalue()}


def residual_plot(title, x, res, color):
    def draw(ax):
        ax.axhline(0, color="#8D9AAB", lw=0.8)
        ax.plot(x, res, "o", ms=3.5, color=color)
        ax.set_xlabel("X"); ax.set_ylabel("Residual")
    return small_plot(title, draw)


COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]


def result(title, answer, tabs, checks=(), methods="", legend="", code="", plots=(), curves=(), cells=(), **extra):
    """`extra`: `brackets` ([set, set, P] drawn over column graphs) and `table` (a new data table the result can become)."""
    return {"title": title, "answer": answer, "tabs": tabs, "checks": [[None if c[0] is None else bool(c[0]), c[1]] for c in checks], "methods": methods, "legend": legend, "code": code,
            "plots": list(plots), "curves": list(curves), "cells": list(cells), **extra}


def by_set(table, ks, rows):
    """A summary table: one row per statistic, one column per data set."""
    return {"title": "", "columns": [""] + [name_of(table, k) for k in ks], "rows": rows}


# ---------- descriptive statistics (B1) ----------
def tolerance_factors(n, p, conf):
    """0.7.7 (NIST e-Handbook 7.2.6.3): the normal tolerance factors for a proportion p with confidence conf: two-sided
    k2 by Howe's method (z(1+p)/2 · √(ν(1 + 1/n)/χ²(1 − conf, ν)), as the handbook computes it) and one-sided k1
    exactly from the non-central t (t(conf; n − 1, z_p·√n)/√n)."""
    nu = n - 1
    k2 = float(st.norm.ppf((1 + p) / 2) * math.sqrt(nu * (1 + 1 / n) / st.chi2.ppf(1 - conf, nu)))
    k1 = float(st.nct.ppf(conf, nu, st.norm.ppf(p) * math.sqrt(n)) / math.sqrt(n))
    return k2, k1


def bayes_mean(v):
    """0.7.2 (NIST StRD MCMC): the exact posterior of a normal sample's mean μ and SD σ under the prior p(μ, σ) ∝ 1/σ:
    μ = ȳ + (s/√n)·t(n − 1) and σ² = (n − 1)s²/χ²(n − 1). Returns [mean, SD, 2.5 %, 50 %, 97.5 % of μ, the same of
    σ] (None where the moment does not exist: the SDs need n ≥ 4), or None below 2 values. The values are taken
    about the first one, so data with many equal leading digits keep what the numbers hold."""
    v = np.asarray(v, float)
    n = len(v)
    if n < 2 or not np.ptp(v):
        return None
    ref = float(v[0])
    d = v - ref
    m, s = float(d.mean()), float(d.std(ddof=1))
    se, nu = s / math.sqrt(n), n - 1
    tq = [float(st.t.ppf(q, nu)) for q in (0.025, 0.5, 0.975)]
    mu = [ref + m, se * math.sqrt(nu / (nu - 2)) if nu > 2 else None] + [ref + m + se * q for q in tq]
    es = s * math.sqrt(nu / 2) * math.exp(math.lgamma((nu - 1) / 2) - math.lgamma(nu / 2)) if nu > 1 else None
    sd_s = math.sqrt(max(nu * s * s / (nu - 2) - es * es, 0.0)) if nu > 2 else None
    sig = [es, sd_s] + [s * math.sqrt(nu / float(st.chi2.ppf(1 - q, nu))) for q in (0.025, 0.5, 0.975)]
    return mu + sig


def describe(table, ks, o):
    names = ["Number of values", "Mean", "Std. deviation", "Std. error of mean", "Lower 95% CI of mean", "Upper 95% CI of mean", "Lower 95% CI of SD", "Upper 95% CI of SD", "Minimum", "25% percentile", "Median",
             "75% percentile", "Maximum", "Range", "Coefficient of variation", "Geometric mean", "Geometric SD factor", "Skewness", "Kurtosis", "Sum"]
    cols, checks = [], []
    for k in ks:
        v = np.array([a for a, _ in values(table, k)])
        n = len(v)
        if n == 0:
            cols.append(["0"] + ["—"] * (len(names) - 1)); continue
        m, sd = v.mean(), v.std(ddof=1) if n > 1 else 0.0
        sem = sd / math.sqrt(n) if n > 1 else 0.0
        t = st.t.ppf(0.975, n - 1) if n > 1 else float("nan")
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        pos = bool(np.all(v > 0))
        gm = float(np.exp(np.log(v).mean())) if pos else None
        gsd = float(np.exp(np.log(v).std(ddof=1))) if pos and n > 1 else None
        # 0.6.41 (DP-006): one value has no SD, SEM or CI ("—", not 0)
        # 0.7.4 (NIST e-Handbook 1.3.5.8): the 95% CI of the SD from the chi-square distribution
        sdl = sd * math.sqrt((n - 1) / st.chi2.ppf(0.975, n - 1)) if n > 1 else None
        sdu = sd * math.sqrt((n - 1) / st.chi2.ppf(0.025, n - 1)) if n > 1 else None
        cols.append([g(n), g(m), g(sd) if n > 1 else "—", g(sem) if n > 1 else "—", g(m - t * sem), g(m + t * sem), g(sdl) if n > 1 else "—", g(sdu) if n > 1 else "—", g(v.min()), g(q1), g(med), g(q3), g(v.max()), g(np.ptp(v)),
                     f"{g(100 * sd / m, 4)}%" if m and n > 1 else "—", g(gm), g(gsd), g(st.skew(v, bias=False)) if n > 2 else "—", g(st.kurtosis(v, bias=False)) if n > 3 else "—", g(v.sum())])
        if n < 3:
            checks.append((False, f"{name_of(table, k)} has only {n} value{'s' if n != 1 else ''}; most statistics need at least 3."))
    rows = [[nm] + [c[i] for c in cols] for i, nm in enumerate(names)]
    tabs = [{"name": "Summary", "tables": [by_set(table, ks, rows)]}]
    if o.get("tol"):  # 0.7.7 (NIST e-Handbook 7.2.6.3): normal tolerance intervals
        pp, cf = float(o.get("tolp") or 0.95), float(o.get("tolconf") or 0.95)
        if not (0 < pp < 1 and 0 < cf < 1):
            raise ValueError("The proportion and the confidence of a tolerance interval are between 0 and 1 (e.g. 0.95).")
        trows = [[lab] for lab in ("k, two-sided", "Lower limit (two-sided)", "Upper limit (two-sided)", "k, one-sided", "Lower limit (one-sided)", "Upper limit (one-sided)")]
        for k in ks:
            v = np.array([a for a, _ in values(table, k)])
            if len(v) < 2:
                cells = ["—"] * 6
            else:
                k2, k1 = tolerance_factors(len(v), pp, cf)
                m, s = float(v.mean()), float(v.std(ddof=1))
                cells = [g(k2, 5), g(m - k2 * s), g(m + k2 * s), g(k1, 5), g(m - k1 * s), g(m + k1 * s)]
            for row, c in zip(trows, cells):
                row.append(c)
        tabs[0]["tables"].append(dict(by_set(table, ks, trows), title=f"Tolerance interval (normal): {g(100 * pp, 4)}% of the population with {g(100 * cf, 4)}% confidence"))
    if o.get("bayes"):  # 0.7.2 (NIST MCMC, PLAN-0.7.1): the exact posterior of the mean and SD
        post = [bayes_mean([a for a, _ in values(table, k)]) for k in ks]
        labels = ["Posterior mean of the mean", "Posterior SD of the mean", "2.5% quantile of the mean", "Median of the mean", "97.5% quantile of the mean",
                  "Posterior mean of the SD", "Posterior SD of the SD", "2.5% quantile of the SD", "Median of the SD", "97.5% quantile of the SD"]
        brows = [[lab] + [g(p_[i]) if p_ and p_[i] is not None else "—" for p_ in post] for i, lab in enumerate(labels)]
        tabs[0]["tables"].append(dict(by_set(table, ks, brows), title="Bayesian estimate (noninformative prior: flat for the mean and for log SD)"))
        if any(p_ is None for p_ in post):
            checks.append((False, "A Bayesian estimate needs at least 2 values (4 for the posterior SDs)."))
    k0 = ks[0] if ks else 0
    answer = f"{name_of(table, k0)}: mean {cols[0][1]} ± {cols[0][2]} (SD), n = {cols[0][0]}." if cols else "No data."
    return result("Descriptive statistics", answer, tabs, checks,
                  methods="Descriptive statistics (mean, standard deviation, standard error and 95% confidence interval of the mean) were calculated in Datum Plot." + (" The posterior of the mean and SD was computed exactly for normal data under the noninformative prior p(μ, σ) ∝ 1/σ (Gelman et al., Bayesian Data Analysis, §3.2): the mean follows the sample mean plus s/√n times Student's t with n − 1 df, and σ² follows (n − 1)s² divided by a χ² with n − 1 df." if o.get("bayes") else ""),
                  code="import numpy as np\nfrom scipy import stats\nv = np.array([...])  # the values of one data set\nprint(v.mean(), v.std(ddof=1), stats.sem(v), stats.t.interval(0.95, len(v) - 1, v.mean(), stats.sem(v)))")


# ---------- normality (B2) ----------
def normality(table, ks, o):
    alpha = float(o.get("alpha", ALPHA))
    # 0.4.29 (validation against R): a list, not a dict keyed by label: the repeated "  P value" rows had collapsed, so
    # every value after D'Agostino's K2 showed on the wrong row
    rows = [[n] for n in ["Shapiro-Wilk W", "  P value", "  Passed (normal)?", "D'Agostino-Pearson K2", "  P value", "  Passed (normal)?", "Anderson-Darling A2", "  P value", "  Passed (normal)?", "Kolmogorov-Smirnov D (Lilliefors)", "  P value", "  Passed (normal)?", "Normal probability plot correlation (PPCC)", "Number of values"]]
    plots, checks, fails = [], [], []
    for i, k in enumerate(ks):
        v = np.array([a for a, _ in values(table, k)])
        res = []
        if len(v) >= 3:
            w, p = st.shapiro(v); res += [g(w, 4), pv(p), "Yes" if p > alpha else "No"]
            if p <= alpha:
                fails.append(name_of(table, k))
        else:
            res += ["—", "—", "Too few"]
        if len(v) >= 8:
            k2, p = st.normaltest(v); res += [g(k2, 4), pv(p), "Yes" if p > alpha else "No"]
        else:
            res += ["—", "—", "n < 8"]
        if len(v) >= 4:
            from statsmodels.stats.diagnostic import normal_ad, lilliefors
            a2, p = normal_ad(v); res += [g(a2, 4), pv(p), "Yes" if p > alpha else "No"]
            d, p = lilliefors(v, dist="norm", pvalmethod="table"); res += [g(d, 4), pv(p), "Yes" if p > alpha else "No"]
        else:
            res += ["—", "—", "Too few"] * 2
        # 0.7.3 (NIST e-Handbook 1.3.3.21): the correlation of the normal probability plot (Filliben's medians)
        res.append(g(float(st.probplot(v)[1][2]), 5) if len(v) >= 3 and np.ptp(v) else "—")
        res.append(g(len(v)))
        for row, r in zip(rows, res):
            row.append(r)
        if len(v) >= 3:
            (osm, osr), (slope, icpt, _) = st.probplot(v)
            plots.append(small_plot(f"QQ plot · {name_of(table, k)}", lambda ax, osm=osm, osr=osr, slope=slope, icpt=icpt, c=COLORS[k % 8]: (
                ax.plot(osm, slope * osm + icpt, color="#8D9AAB", lw=0.8), ax.plot(osm, osr, "o", ms=3.5, color=c), ax.set_xlabel("Normal quantile"), ax.set_ylabel("Value"))))
        if len(v) < 8:
            checks.append((None, f"{name_of(table, k)}: with {len(v)} values, normality tests have little power; a QQ plot is a better guide."))
    ans = (f"Shapiro-Wilk: {', '.join(fails)} {'does' if len(fails) == 1 else 'do'} not look normally distributed (P ≤ {alpha:g})." if fails
           else f"Shapiro-Wilk finds no evidence against normality in {'any data set' if len(ks) > 1 else name_of(table, ks[0])} (P > {alpha:g}).")
    return result("Normality tests", ans, [{"name": "Summary", "tables": [by_set(table, ks, rows)]}], checks, plots=plots,
                  methods=f"Normality was tested with the Shapiro-Wilk, D'Agostino-Pearson, Anderson-Darling and Kolmogorov-Smirnov (Lilliefors) tests (α = {alpha:g}).",
                  code="from scipy import stats\nprint(stats.shapiro(v), stats.normaltest(v))")


# ---------- outliers (B3) ----------
def grubbs(v, alpha, steps=None):
    """Iterative two-sided Grubbs' test: indices of outliers in v. 0.7.3: `steps` (a list) receives each step's
    (value tested, G, critical G, n), the last one the step that stopped."""
    idx, out = list(range(len(v))), []
    while len(idx) > 2:
        a = np.array([v[i] for i in idx])
        sd = a.std(ddof=1)
        if sd == 0:
            break
        j = int(np.argmax(np.abs(a - a.mean())))
        G, n = abs(a[j] - a.mean()) / sd, len(a)
        t = st.t.ppf(1 - alpha / (2 * n), n - 2)
        crit = (n - 1) / math.sqrt(n) * math.sqrt(t * t / (n - 2 + t * t))
        if steps is not None:
            steps.append((float(a[j]), float(G), float(crit), n))
        if G <= crit:
            break
        out.append(idx.pop(j))
    return out


def outliers(table, ks, o):
    alpha = float(o.get("alpha", ALPHA))
    rows, cells, found, srows = [], [], 0, []
    for k in ks:
        vals = values(table, k)
        steps = []
        for i in grubbs([v for v, _ in vals], alpha, steps):
            v, cell = vals[i]
            rows.append([name_of(table, k), g(v), str(cell[0] + 1), cell[1]])
            cells.append(cell)
            found += 1
        srows += [[name_of(table, k), g(v), g(G), g(c), str(n), "Yes" if G > c else "No"] for v, G, c, n in steps]
    ans = f"Grubbs' test found {found} outlier{'s' if found != 1 else ''} (α = {alpha:g})." if found else f"Grubbs' test found no outliers (α = {alpha:g})."
    tab = {"title": "Outliers", "columns": ["Data set", "Value", "Row", "Column"], "rows": [[r[0], r[1], r[2], str(r[3])] for r in rows] or [["No outliers found", "", "", ""]]}
    tabs = [tab] + ([{"title": f"Grubbs' test, step by step (two-sided, α = {alpha:g})", "columns": ["Data set", "Value tested", "G", "Critical G", "n", "Outlier?"], "rows": srows}] if srows else [])
    return result("Outliers", ans, [{"name": "Summary", "tables": tabs}],
                  [(None, "Exclude outliers only with a reason; Grubbs' test assumes the other values are normally distributed.")] if found else [],
                  methods=f"Outliers were identified with the iterative two-sided Grubbs' test (α = {alpha:g}).", cells=cells,
                  code="# Grubbs: G = max|x - mean| / sd, compared with the critical value from the t distribution")


# ---------- linear regression (B9, B13) ----------
def runs_test(res):
    s = np.sign(res[res != 0])
    if len(s) < 3:
        return None, None
    runs = 1 + int(np.sum(s[1:] != s[:-1]))
    n1, n2 = int(np.sum(s > 0)), int(np.sum(s < 0))
    if n1 == 0 or n2 == 0:
        return runs, None
    mu = 2 * n1 * n2 / (n1 + n2) + 1
    var = 2 * n1 * n2 * (2 * n1 * n2 - n1 - n2) / ((n1 + n2) ** 2 * (n1 + n2 - 1))
    return runs, float(st.norm.cdf((runs - mu) / math.sqrt(var))) if var > 0 else None


def ols(x, y, model, order, w=None):
    """Least squares: returns (statsmodels result, design function)."""
    import statsmodels.api as sm
    if model == "poly":  # 0.7.0 (NIST Filip, Wampler): each power scaled to unit length, or high orders lose every digit
        s = np.linalg.norm(np.vander(np.asarray(x, float), order + 1, increasing=True), axis=0)
        s[s == 0] = 1.0
        X = lambda t: np.vander(np.asarray(t, float), order + 1, increasing=True) / s
    elif model == "origin":
        X = lambda t: np.asarray(t, float)[:, None]
    else:
        X = lambda t: sm.add_constant(np.asarray(t, float), has_constant="add")
    r = (sm.WLS(y, X(x), weights=w) if w is not None else sm.OLS(y, X(x))).fit()
    r.datum_scale = s if model == "poly" else np.ones(len(r.params))  # the coefficients are r.params / datum_scale
    return r, X


def deming(x, y, ratio=1.0):
    """Deming regression (errors in X and Y, variance ratio `ratio`): slope, intercept and jackknife SEs."""
    def fit(x, y):
        mx, my = x.mean(), y.mean()
        sxx, syy, sxy = np.mean((x - mx) ** 2), np.mean((y - my) ** 2), np.mean((x - mx) * (y - my))
        b = (syy - ratio * sxx + math.sqrt((syy - ratio * sxx) ** 2 + 4 * ratio * sxy ** 2)) / (2 * sxy)
        return b, my - b * mx
    b, a = fit(x, y)
    n = len(x)
    jk = np.array([fit(np.delete(x, i), np.delete(y, i)) for i in range(n)])
    se = np.sqrt((n - 1) / n * np.sum((jk - jk.mean(0)) ** 2, axis=0))
    return b, a, se[0], se[1]


def weights(y, o, sd=None, x=None):
    """The weight of each point's squared residual: 1/Y² (relative errors), 1/Y (Poisson, counts; 0.4.56) or 1/SD²
    (0.4.56: the SD of each X's replicates or the SD typed in; `sd` given), 0.7.5 (NIST e-Handbook 4.6.2.5) 1/X^k
    ("xpower", k = wpower; `x` given, every X above 0), or None (ordinary least squares)."""
    w = o.get("weight")
    if w == "xpower" and x is not None:
        x = np.asarray(x, float)
        if np.any(x <= 0):
            raise ValueError("Weights 1/X^k need every X above 0.")
        return 1 / x ** float(o.get("wpower") or 1)
    if w == "1/y2":
        return 1 / np.maximum(y * y, 1e-300)
    if w == "1/y":
        return 1 / np.maximum(np.abs(y), 1e-300)
    if w == "sd" and sd is not None:
        return 1 / np.maximum(np.asarray(sd, float) ** 2, 1e-300)
    return None


def points_sd(table, k, o):
    """0.4.56: (x, mean, SD) at each X of data set k inside the fit range, for 1/SD² weights: the SD of the replicates
    or the SD typed in (mean, SD, N entry)."""
    lo, hi = o.get("xmin"), o.get("xmax")
    pts = [p for p in stats.summarize(table)[k] if not ((lo is not None and p["x"] < lo) or (hi is not None and p["x"] > hi))]
    return tuple(np.asarray([p[f] for p in pts], float) for f in ("x", "mean", "sd"))


def wss(y, fit, o, sd=None):
    """0.4.32: the sum of squares a fit minimises (weighted when chosen), as R's deviance() reports it."""
    w = weights(np.asarray(y, float), o, sd)
    return float(np.sum((w if w is not None else 1.0) * (np.asarray(y, float) - fit) ** 2))


def linear(table, ks, o):
    model, order = o.get("model", "line"), int(o.get("order", 2))
    cols, details, plots, curves, checks, answers, interp = [], [], [], [], [], [], []
    per = " per day" if table.get("xFormat") in ("date", "datetime") else ""  # 0.3.11: X in days since 1970
    if per:
        checks.append((None, "X holds dates (days since 1 Jan 1970), so slopes are per day; the Y-intercept is the value on 1 Jan 1970, so the fit also gives Y at the first date, and the X-intercept as a date."))
    fits = []
    for k in ks:
        x, y, _ = points(table, k, o)
        name, c = name_of(table, k), COLORS[k % 8]
        npar = order + 1 if model == "poly" else 1 if model == "origin" else 2
        if len(x) < npar + 1:
            cols.append(None); checks.append((False, f"{name}: not enough points to fit ({len(x)}).")); continue
        if model == "poly" and len(np.unique(x)) < order + 1:  # 0.4.35 (step 3): R drops a term here; we said nothing and fitted anyway
            cols.append(None); checks.append((False, f"{name}: a polynomial of order {order} needs at least {order + 1} different X values ({len(np.unique(x))} here).")); continue
        if model == "deming":
            b, a, sb, sa = deming(x, y, float(o.get("ratio", 1.0)))
            n, t = len(x), st.t.ppf(0.975, len(x) - 2)
            pred = a + b * x
            res = y - pred
            ss = float(np.sum(res ** 2))
            r2 = 1 - ss / float(np.sum((y - y.mean()) ** 2))
            cols.append([("Slope", g(b), g(sb), f"{g(b - t * sb)} to {g(b + t * sb)}"), ("Y-intercept", g(a), g(sa), f"{g(a - t * sa)} to {g(a + t * sa)}"),
                         ("X-intercept", day_text(-a / b, table) if b else "—", "", ""), *([(f"Y on {day_text(x.min(), table)}", g(a + b * x.min()), "", "")] if per else []), ("R squared (of Y on X)", g(r2, 4), "", ""), ("Number of points", g(n), "", "")])
            eq = f"Y = {g(b, 4)}·X {'+' if a >= 0 else '−'} {g(abs(a), 4)}"
            xs = grid(x)
            curves.append({"set": k, "x": xs.tolist(), "y": (a + b * xs).tolist(), "label": eq})
            answers.append(f"{name}: slope {g(b, 4)}{per} (95% CI {g(b - t * sb, 4)} to {g(b + t * sb, 4)}).")
            fits.append((k, x, y, lambda v, a=a, b=b: a + b * v, None))
            plots.append(residual_plot(f"Residuals · {name}", x, res, c))
            continue
        w = weights(y, o, x=x)
        r, X = ols(x, y, model, order, w)
        n, p = len(x), len(r.params)
        t = st.t.ppf(0.975, r.df_resid)
        ci = r.conf_int(0.05)
        labels = ["Y-intercept", "Slope"] if model == "line" else ["Slope"] if model == "origin" else [f"B{i}" for i in range(p)]
        sc = r.datum_scale
        coef, bse, ci = np.asarray(r.params) / sc, np.asarray(r.bse) / sc, np.asarray(ci) / sc[:, None]
        rows = [(lab, g(v), g(se), f"{g(lo)} to {g(hi)}") for lab, v, se, (lo, hi) in zip(labels, coef, bse, ci)]
        if model == "line":
            rows = [rows[1], rows[0]]
            b, a = r.params[1], r.params[0]
            rows += [("X-intercept", day_text(-a / b, table) if b else "—", "", ""), ("1/slope", g(1 / b) if b else "—", "", "")]
            if per:  # 0.3.12: the value at the first date means more than the one on 1 Jan 1970
                x0 = float(x.min())
                rows.append((f"Y on {day_text(x0, table)}", g(a + b * x0), "", ""))
        syx = math.sqrt(r.ssr / r.df_resid) if r.df_resid > 0 else float("nan")
        r2 = r.rsquared
        rows += [("R squared", g(r2, 4), "", ""), ("Adjusted R squared", g(r.rsquared_adj, 4), "", ""), ("Sy.x", g(syx), "", ""), ("Number of points", g(n), "", "")]
        if model != "poly":
            pf = float(r.f_pvalue) if model == "line" else float(r.pvalues[0])
            rows += [("Is the slope different from zero?", f"P {pv(pf)}" if pv(pf).startswith("<") else f"P = {pv(pf)}", stars(pf), "Yes" if pf < ALPHA else "No")]
        res = y - r.fittedvalues
        runs, prun = runs_test(res[np.argsort(x)])
        if prun is not None and prun < ALPHA:
            checks.append((False, f"{name}: the runs test says the points do not scatter randomly around the line (P = {pv(prun)}); try a curve."))
        else:
            checks.append((True, f"{name}: residuals scatter randomly around the fit (runs test)."))
        if n < 6:
            checks.append((None, f"{name}: only {n} points; confidence intervals are wide."))
        cols.append(rows)
        details.append({"title": f"ANOVA · {name}", "columns": ["Source", "SS", "DF", "MS", "F", "P"],
                        "rows": [["Regression", g(r.ess), g(int(r.df_model)), g(r.ess / max(r.df_model, 1)), g(r.fvalue) if r.fvalue is not None else "—", pv(float(r.f_pvalue)) if r.f_pvalue is not None else "—"],
                                 ["Residual", g(r.ssr), g(int(r.df_resid)), g(r.ssr / max(r.df_resid, 1)), "", ""], ["Total", g(r.ssr + r.ess), g(int(r.df_model + r.df_resid)), "", "", ""]]})
        details.append({"title": f"Runs test · {name}", "columns": ["Runs", "P (too few runs)"], "rows": [[g(runs), pv(prun)]]})
        xs = grid(x)
        # 0.4.32: a weighted line's prediction band; 0.7.5 (the audit's A8): with the weights the fit used, 1/Ŷ² or 1/X^k
        pw = None if w is None else (weights(None, o, x=np.maximum(xs, 1e-300)) if o.get("weight") == "xpower" else 1 / np.maximum(r.predict(X(xs)) ** 2, 1e-300))
        pr = r.get_prediction(X(xs), weights=pw).summary_frame(alpha=0.05)
        if model == "line":
            eq = f"Y = {g(b, 4)}·X {'+' if a >= 0 else '−'} {g(abs(a), 4)}"
            answers.append(f"{name}: slope {g(b, 4)}{per} (95% CI {g(ci[1][0], 4)} to {g(ci[1][1], 4)}), R² = {g(r2, 4)}.")
        elif model == "origin":
            eq = f"Y = {g(r.params[0], 4)}·X"
            answers.append(f"{name}: slope {g(r.params[0], 4)}{per} through the origin, R² = {g(r2, 4)}.")
        else:
            eq = "Y = " + " + ".join(f"{g(v, 4)}·X^{i}" if i > 1 else f"{g(v, 4)}·X" if i == 1 else g(v, 4) for i, v in enumerate(coef))
            answers.append(f"{name}: polynomial of order {order}, R² = {g(r2, 4)}.")
        curves.append({"set": k, "x": xs.tolist(), "y": pr["mean"].tolist(), "lo": pr["mean_ci_lower"].tolist(), "hi": pr["mean_ci_upper"].tolist(),
                       "plo": pr["obs_ci_lower"].tolist(), "phi": pr["obs_ci_upper"].tolist(), "label": f"{eq}, R² = {g(r2, 4)}"})
        fits.append((k, x, y, lambda v, r=r, X=X: r.predict(X(np.atleast_1d(v))), (r, X)))
        plots.append(residual_plot(f"Residuals · {name}", x, res, c))
    heads = ["Best-fit value", "Std. error", "95% CI"]
    tabs = [{"name": "Summary", "tables": [{"title": name_of(table, k), "columns": ["", *heads], "rows": [list(rw) for rw in rows]} for k, rows in zip(ks, cols) if rows]}]
    if model in ("line", "origin") and len(fits) > 1 and o.get("compare", True):
        tabs[0]["tables"].append(compare_lines(table, fits, model, o))
    if details:
        tabs.append({"name": "Details", "tables": details})
    if o.get("unknowns"):
        tabs.append({"name": "Interpolated", "tables": [interpolate(table, fits, o["unknowns"])]})
    what = {"line": "a straight line by least squares", "origin": "a straight line through the origin", "poly": f"a polynomial of order {order}", "deming": "Deming regression (errors in X and Y)"}[model]
    rng = "" if o.get("xmin") is None and o.get("xmax") is None else f" over X from {g(o.get('xmin')) if o.get('xmin') is not None else 'the start'} to {g(o.get('xmax')) if o.get('xmax') is not None else 'the end'}"
    return result("Linear regression", " ".join(answers) or "No fit.", tabs, checks, plots=plots, curves=curves,
                  methods=f"Data were fitted with {what}{rng} ({'every replicate' if o.get('points', 'each') == 'each' else 'means'}{', weighted by 1/Y²' if o.get('weight') == '1/y2' else f", weighted by 1/X^{g(float(o.get('wpower') or 1), 3)}" if o.get('weight') == 'xpower' else ''}) using Datum Plot (Python, statsmodels).",
                  legend="Lines show the best fit; shaded bands the 95% confidence interval of the line.",
                  code="import numpy as np, statsmodels.api as sm\nx, y = np.array([...]), np.array([...])\nr = sm.OLS(y, sm.add_constant(x)).fit()\nprint(r.summary())")


def compare_lines(table, fits, model, o=None):
    """F tests: are the slopes equal, then (if so) the intercepts? (Zar, Biostatistical Analysis.)
    0.4.32: with 1/Y² weighting the three fits are weighted too, as R's anova() of weighted lm fits."""
    import statsmodels.api as sm
    xs = np.concatenate([f[1] for f in fits]); ys = np.concatenate([f[2] for f in fits])
    g_ = np.concatenate([np.full(len(f[1]), i) for i, f in enumerate(fits)])
    m = len(fits)
    D = np.eye(m)[g_]
    w = weights(ys, o or {})
    fit = lambda X: (sm.WLS(ys, X, weights=w) if w is not None else sm.OLS(ys, X)).fit()
    sep = fit(np.column_stack([D, D * xs[:, None]]))      # own slope and intercept
    common_slope = fit(np.column_stack([D, xs]))          # own intercepts, one slope
    one = fit(sm.add_constant(xs))                        # one line
    def ftest(big, small):
        dfn = small.df_resid - big.df_resid
        F = ((small.ssr - big.ssr) / dfn) / (big.ssr / big.df_resid)
        return F, dfn, big.df_resid, float(st.f.sf(F, dfn, big.df_resid))
    F, a, b, p = ftest(sep, common_slope)
    rows = [["Are the slopes equal?", f"F = {g(F, 4)}", f"DFn = {int(a)}, DFd = {int(b)}", f"P = {pv(p)}" if not pv(p).startswith("<") else f"P {pv(p)}", "No, they differ" if p < ALPHA else "Yes (no evidence they differ)"]]
    if p >= ALPHA:
        F2, a2, b2, p2 = ftest(common_slope, one)
        rows.append(["Are the intercepts (elevations) equal?", f"F = {g(F2, 4)}", f"DFn = {int(a2)}, DFd = {int(b2)}", f"P = {pv(p2)}" if not pv(p2).startswith("<") else f"P {pv(p2)}", "No, they differ" if p2 < ALPHA else "Yes (no evidence they differ)"])
        rows.append(["Pooled slope", g(common_slope.params[-1]), "", "", ""])
    if m == 2 and model == "line" and fits[0][4] is not None and fits[1][4] is not None:  # 0.5.10 (B54): where the two lines cross
        cross = intersection(fits)
        if cross:
            rows.append(["Where the lines cross", f"X = {g(cross[0])}", f"Y = {g(cross[1])}", f"95% CI of X: {g(cross[3])} to {g(cross[4])}", f"SE of X = {g(cross[2])}"])
    return {"title": "Comparing the lines", "columns": ["Question", "F", "Degrees of freedom", "P value", "Answer"], "rows": rows}


def day_text(v, table):
    """0.3.12: an X value as a date ("5 Nov 2026", with the time on date-and-time columns) when X holds dates."""
    import datetime
    if table.get("xFormat") not in ("date", "datetime") or not math.isfinite(v) or abs(v) > 2.9e6:
        return g(v)
    d = datetime.datetime(1970, 1, 1) + datetime.timedelta(days=round(v) if table.get("xFormat") == "date" else round(v * 1440) / 1440)
    return f"{d.day} {d:%b %Y}" + (f" {d:%H:%M}" if table.get("xFormat") == "datetime" else "")


def interpolate(table, fits, unknowns):
    """X for each unknown Y, read off each fitted line or curve (inside the data range)."""
    from scipy.optimize import brentq
    ys = [float(v) for v in str(unknowns).replace(";", ",").split(",") if v.strip()]
    rows = []
    for k, x, y, f, _ in fits:
        xs = grid(x, 400)
        fy = np.asarray(f(xs), float)
        for u in ys:
            s = np.sign(fy - u)
            i = np.where(s[:-1] * s[1:] <= 0)[0]
            if len(i):
                x0 = brentq(lambda v: float(np.asarray(f(v)).ravel()[0]) - u, xs[i[0]], xs[i[0] + 1]) if s[i[0]] != 0 else xs[i[0]]
                rows.append([name_of(table, k), g(u), day_text(x0, table)])
            else:
                rows.append([name_of(table, k), g(u), "outside the curve"])
    return {"title": "Unknowns read off the fit", "columns": ["Data set", "Y (unknown)", "X (interpolated)"], "rows": rows}


# ---------- nonlinear curve fitting (B10, B11) ----------
def expression(o):
    """(equation in X, guess function, model name) from the options."""
    if o.get("model", "exp_decay") == "custom":
        eq = str(o.get("equation", "")).split("=", 1)[-1].strip()
        if not eq:
            raise ValueError("Type an equation such as Y = A*exp(-k*X) + C.")
        return eq, None, "your equation"
    name, eq, guess, _ = MODELS[o.get("model", "exp_decay")]
    return eq, guess, name


def make_model(eq):
    import re
    from lmfit.models import ExpressionModel
    py = re.sub(r"\bX\b", "x", eq.replace("^", "**"))
    return ExpressionModel(py, independent_vars=["x"]), py


def start(model, guess, x, y, o):
    """Starting values: 1, then the model's guess, then the user's values and fixed parameters."""
    p = model.make_params(**{n: 1.0 for n in model.param_names})
    if guess:
        try:
            for n, v in guess(x, y).items():
                if n in p and math.isfinite(v):
                    p[n].set(value=float(v))
        except Exception:
            pass
    for n, v in (o.get("init") or {}).items():
        if n in p and v not in (None, ""):
            p[n].set(value=float(v))
    for n, v in (o.get("fixed") or {}).items():
        if n in p and v not in (None, ""):
            p[n].set(value=float(v), vary=False)
    # 0.4.56 (B44): limits; a start outside them moves inside
    for key, side in (("min", "min"), ("max", "max")):
        for n, v in (o.get(key) or {}).items():
            if n in p and v not in (None, "") and p[n].vary:
                p[n].set(**{side: float(v)})
                if (side == "min" and p[n].value < float(v)) or (side == "max" and p[n].value > float(v)):
                    p[n].set(value=float(v))
    for n in p:
        if p[n].vary and math.isfinite(p[n].min) and math.isfinite(p[n].max) and p[n].min >= p[n].max:
            raise ValueError(f"the lower limit of {n} is not below its upper limit")
    return p


def tried_starts(model, p0, free, x, y, n, seed=0):
    """0.5.1 (B52): starting points for a search: the given one, then `n` drawn from the data's own scales (the range
    and size of Y, of X and their inverses, and powers of ten) with either sign, for the free parameters."""
    rng = np.random.default_rng(seed)
    ax, ay = np.abs(x[np.isfinite(x)]), np.abs(y[np.isfinite(y)])
    scales = [1.0, 0.1, 10.0, 0.01, 100.0, 1e-3, 1e3]
    for v in (np.ptp(y), ay.max() if ay.size else 0, np.ptp(x), np.median(ax) if ax.size else 0):
        if v and np.isfinite(v):
            scales += [float(v), 1.0 / float(v)]
    out = [p0]
    for _ in range(n):
        p = p0.copy()
        for nm in free:
            v = scales[rng.integers(len(scales))] * (1 if rng.random() < 0.75 else -1)
            lo, hi = p[nm].min, p[nm].max
            p[nm].set(value=float(min(max(v, lo), hi)) if math.isfinite(lo) or math.isfinite(hi) else v)
        out.append(p)
    return out


def fit_one(model, guess, x, y, o, sd=None):
    w = weights(y, o, sd, x)
    w = None if w is None else np.sqrt(w)  # lmfit weighs the residual itself
    p0 = start(model, guess, x, y, o)
    init = o.get("init") or {}
    free = [n for n in model.param_names if p0[n].vary and init.get(n) in (None, "")]
    many = int(o.get("starts") or 0)
    # 0.5.1 (B52, the review): your own equation started every parameter at 1, and a poor start could stop at
    # nonsense marked "converged". It now searches (as does Try Several Starts for any model): many starting points
    # drawn from the data's scales are scored, the best few are fitted, and the best usable fit is kept.
    search = bool(free) and (many > 0 or guess is None)
    # 0.4.32: "propagate", not "omit"; 0.7.0 (NIST StRD): stops at 1e-12, not 1.5e-8, so the estimates keep 8 or more digits
    fit = lambda p: model.fit(y, p, x=x, weights=w, nan_policy="propagate", fit_kws={"xtol": 1e-12, "ftol": 1e-12})
    if not search:
        r = fit(p0)
        r.datum_origin = "yours" if init and all(init.get(n) not in (None, "") for n in model.param_names if p0[n].vary) else "the model's own guess" + (" and yours" if init else "") if guess else "1 for each" + (" (yours where given)" if init else "")
    else:
        tries = tried_starts(model, p0, free, np.asarray(x, float), np.asarray(y, float), max(many, 60))
        scored = []
        with np.errstate(all="ignore"):
            for i, p in enumerate(tries):
                try:
                    e = np.asarray(model.eval(p, x=x), float) - y
                    sse = float(np.sum((e if w is None else e * w) ** 2))
                except Exception:  # noqa: BLE001
                    sse = math.inf
                scored.append((sse if math.isfinite(sse) else math.inf, i))
        best, fits = sorted(scored)[:6], []
        for sse, i in best:
            if not math.isfinite(sse) and fits:
                continue
            try:
                r_ = fit(tries[i])
            except Exception:  # noqa: BLE001
                continue
            if np.all(np.isfinite(r_.best_fit)):
                usable = not ambiguous(r_, model.param_names)
                fits.append((not usable, float(r_.chisqr), i, r_))
        if not fits:
            raise ValueError("no starting point gave a curve that can be computed at every X; give starting values")
        _, _, i, r = min(fits, key=lambda f: (f[0], f[1]))
        r.datum_origin = f"searched: {len(tries)} starting points tried, the best {len(fits)} fitted" + (" (yours kept where given)" if init else "")
    polish(r, model, x, y, w)
    if not np.all(np.isfinite(r.best_fit)):
        raise ValueError("the curve cannot be computed at every X with the best-fit values; give starting values")
    return r


def refine(res, b, lo=None, hi=None):
    """0.7.0 (NIST StRD): Gauss–Newton steps on the residuals `res(b)` with central-difference derivatives, then
    (JᵀJ)⁻¹ at the final point by QR. Returns (b, residuals, sum of squares, (JᵀJ)⁻¹ or None), or None when it
    cannot start. A step is kept only if it lowers the sum of squares and stays within `lo`–`hi`."""
    b = np.asarray(b, float).copy()
    lo = np.full(len(b), -np.inf) if lo is None else np.asarray(lo, float)
    hi = np.full(len(b), np.inf) if hi is None else np.asarray(hi, float)
    def jac(b):
        J = None
        for i in range(len(b)):
            h = 6e-6 * max(abs(b[i]), 1e-12)  # about eps^(1/3): the step that makes central differences most exact
            a, c = b.copy(), b.copy()
            a[i] += h
            c[i] -= h
            col = (res(a) - res(c)) / (a[i] - c[i])
            J = np.empty((len(col), len(b))) if J is None else J
            J[:, i] = col
        return J
    try:
        with np.errstate(all="ignore"):
            e = res(b)
            ss = float(e @ e)
            if not math.isfinite(ss) or len(e) <= len(b):
                return None
            for _ in range(12):
                J = jac(b)
                if not np.all(np.isfinite(J)):
                    return None
                step = np.linalg.lstsq(J, -e, rcond=None)[0]
                nb = b + step
                if np.any(nb < lo) or np.any(nb > hi):
                    break
                ne = res(nb)
                nss = float(ne @ ne)
                if not math.isfinite(nss) or nss > ss:
                    break
                small = np.all(np.abs(step) <= 1e-13 * np.maximum(np.abs(b), 1e-300))
                b, e, ss = nb, ne, nss
                if small:
                    break
            R = np.linalg.qr(jac(b), mode="r")
            d = np.abs(np.diag(R))
            C = None
            if np.all(np.isfinite(R)) and d.min() > 1e-13 * d.max():
                Ri = np.linalg.inv(R)
                C = Ri @ Ri.T
    except (np.linalg.LinAlgError, ValueError, TypeError, ZeroDivisionError):
        return None
    return b, e, ss, C


def polish(r, model, x, y, w=None):
    """0.7.0 (NIST StRD): after the fit, `refine`: Gauss–Newton steps with central-difference derivatives, then the
    standard errors from the Jacobian at that point. MINPACK stops on forward differences and reports the covariance
    of an earlier Jacobian: 5 digits in the estimates and 4 in the standard errors on the NIST cases, 8 to 11 with
    this. A failure leaves the fit as it was."""
    names = [n for n in model.param_names if r.params[n].vary]
    if not r.success or not names or len(y) <= len(names):
        return
    fixed = {n: r.params[n].value for n in model.param_names if not r.params[n].vary}
    ww = 1.0 if w is None else np.asarray(w, float)
    f = lambda b: np.asarray(model.eval(x=x, **fixed, **dict(zip(names, b))), float)
    out = refine(lambda b: (y - f(b)) * ww, [r.params[n].value for n in names], [r.params[n].min for n in names], [r.params[n].max for n in names])
    if out is None:
        return
    b, e, ss, C = out
    cov = None if C is None else C * (ss / (len(y) - len(names)) if getattr(r, "scale_covar", True) else 1.0)
    for i, m in enumerate(names):
        par = r.params[m]
        par.value = float(b[i])
        if cov is not None:
            par.stderr = float(math.sqrt(cov[i, i]))
            par.correl = {m2: float(cov[i, j] / math.sqrt(cov[i, i] * cov[j, j])) for j, m2 in enumerate(names) if j != i}
    if cov is not None:
        r.covar, r.var_names = cov, names
    r.best_fit, r.residual = f(b), -e
    r.chisqr = ss
    r.redchi = ss / max(len(y) - len(names), 1)


def fit_status(r, names):
    """0.5.1 (B52): one line that says whether the fit can be used: converged or not, at a limit, or with
    unavailable standard errors (a fit can stop "converged" while its uncertainty cannot be computed)."""
    at = [pn for pn in names if r.params[pn].vary and any(math.isfinite(b) and abs(r.params[pn].value - b) <= 1e-9 * max(1.0, abs(b)) for b in (r.params[pn].min, r.params[pn].max))]
    if not r.success:
        return "Did not converge: the values are not a best fit"
    if at:
        return f"Converged with {', '.join(at)} on a limit: uncertainty not reliable"
    if ambiguous(r, names):
        return "Converged, but the standard errors cannot be computed (ambiguous fit): uncertainty unavailable"
    return "Converged; uncertainty usable"


def ambiguous(r, names):
    """Parameters the data cannot tell apart: no standard error, one far larger than the value (10⁶ ×), or two
    parameters correlated to ±1 (so only a combination of them is estimated)."""
    for pn in names:
        p = r.params[pn]
        if not p.vary:
            continue
        if p.stderr is None or not math.isfinite(p.stderr) or p.stderr > 1e6 * max(abs(p.value), 1e-300):
            return True
        if any(abs(c) > 0.99999 for c in (p.correl or {}).values()):
            return True
    return False


def odr(r, model, x, y, o, sd=None):
    """0.4.62 (B46): errors in X and Y: orthogonal distance regression. Each point may move along X by δ as well as
    along Y; the fit minimises Σ (Y − f(X + δ))²/σy² + δ²/σx², with σx = `xyratio` × σy (σy from the weighting, else 1),
    as ODRPACK does. The ordinary fit `r` is the start; `r` is updated in place (values, standard errors from the
    β block of the full problem's covariance, scaled by the residual variance over n − p, and its correlations),
    so the rest of the report, the curve and its band work as for any fit. Returns (sum of squares, the X shifts)."""
    from scipy import sparse
    from scipy.optimize import least_squares
    names = [n for n in model.param_names if r.params[n].vary]
    fixed = {n: r.params[n].value for n in model.param_names if not r.params[n].vary}
    ratio = float(o.get("xyratio") or 1)
    if not math.isfinite(ratio) or ratio <= 0:
        raise ValueError("the ratio of the SD of X to the SD of Y must be above 0")
    w = weights(y, o, sd, x)
    sy = np.ones_like(y) if w is None else 1 / np.sqrt(w)
    sx = ratio * sy
    n, p = len(x), len(names)
    f = lambda xv, b: np.asarray(model.eval(x=xv, **fixed, **dict(zip(names, b))), float)
    res = lambda z: np.concatenate([(y - f(x + z[p:], z[:p])) / sy, z[p:] / sx])
    I = sparse.identity(n, format="csr")
    S = sparse.vstack([sparse.hstack([sparse.csr_matrix(np.ones((n, p))), I]), sparse.hstack([sparse.csr_matrix((n, p)), I])])
    lo = [r.params[m].min for m in names] + [-np.inf] * n
    hi = [r.params[m].max for m in names] + [np.inf] * n
    z0 = np.concatenate([[r.params[m].value for m in names], np.zeros(n)])
    sol = least_squares(res, z0, jac_sparsity=S, bounds=(lo, hi), x_scale="jac", method="trf", max_nfev=200 * (p + n))
    J = sol.jac.tocsr() if sparse.issparse(sol.jac) else sparse.csr_matrix(sol.jac)
    A, d1, d2 = J[:n, :p].toarray(), J[:n, p:].diagonal(), J[n:, p:].diagonal()
    ss = float(2 * sol.cost)
    s2 = ss / max(n - p, 1)
    try:  # the β block of (JᵀJ)⁻¹: the X shifts eliminated (Schur complement)
        cov = np.linalg.inv(A.T @ (A * (d2 ** 2 / (d1 ** 2 + d2 ** 2))[:, None])) * s2
    except np.linalg.LinAlgError:
        cov = np.full((p, p), np.nan)
    for i, m in enumerate(names):
        par = r.params[m]
        par.value = float(sol.x[i])
        par.stderr = float(math.sqrt(cov[i, i])) if cov[i, i] >= 0 else None
        par.correl = {m2: float(cov[i, j] / math.sqrt(cov[i, i] * cov[j, j])) for j, m2 in enumerate(names) if j != i and cov[i, i] > 0 and cov[j, j] > 0}
    r.covar, r.var_names, r.success = cov, names, bool(sol.success)
    r.best_fit = f(x, sol.x[:p])
    return ss, sol.x[p:]


def aicc_of(ss, n, k):
    """AICc of a least-squares fit with k fitted parameters. 0.4.28 (validation against R): the residual variance counts
    as a parameter too (K = k + 1), as R's AIC and other programs count it; before, K was k."""
    k = k + 1
    return n * math.log(ss / n) + 2 * k + (2 * k * (k + 1) / (n - k - 1) if n - k - 1 > 0 else float("inf")) if ss > 0 else float("nan")


WEIGHTED = {"xpower": ", weighted by 1/X^k", "1/y2": ", weighted by 1/Y²", "1/y": ", weighted by 1/Y (Poisson)", "sd": " to the means at each X, weighted by 1/SD²"}
BANDS = {"ci": "shaded bands the 95% confidence band", "pi": "dashed lines the 95% prediction band", "both": "shaded bands the 95% confidence band and dashed lines the 95% prediction band", "none": "no bands"}


def nonlinear(table, ks, o):
    eq, guess, mname = expression(o)
    model, py = make_model(eq)
    tabs_rows, checks, plots, curves, answers, fits, details, done, start1, per = [], [], [], [], [], [], [], [], {}, []
    for k in ks:
        name, c = name_of(table, k), COLORS[k % 8]
        sd = None
        if o.get("weight") == "sd":  # 0.4.56: the means at each X, weighted by 1/SD²
            x, y, sd = points_sd(table, k, o)
            if not len(sd) or np.any(~np.isfinite(sd)) or np.any(sd <= 0):
                checks.append((False, f"{name}: weighting by 1/SD² needs an SD above 0 at every X (replicates, or a mean, SD, N table).")); continue
        else:
            x, y, _ = points(table, k, o)
        npar = len(model.param_names)
        if len(x) <= npar:
            checks.append((False, f"{name}: {len(x)} points cannot fit {npar} parameters.")); continue
        try:
            r = fit_one(model, guess, x, y, o, sd)
            ortho = odr(r, model, x, y, o, sd) if o.get("xerr") == "odr" else None
        except Exception as e:
            checks.append((False, f"{name}: the fit failed ({e}).")); continue
        if o.get("outliers") == "remove" and not ortho and sd is None:  # 0.5.10 (B54): a robust fit finds outliers, least squares fits the rest
            free = [pn for pn in model.param_names if r.params[pn].vary]
            try:
                rv, out_mask, rsdr = robust_outliers(r, x, y, free, float(o.get("q") or 1))
            except Exception:
                out_mask = np.zeros(len(x), bool)
            if out_mask.any() and (~out_mask).sum() > len(model.param_names):
                at_r = lambda a, P=_with(r.params, free, rv): float(np.asarray(r.model.eval(params=P, x=np.array([a]))).ravel()[0])
                details.append({"title": f"Outliers left out · {name}", "columns": ["X", "Y", "Residual from the robust fit", "Residual / robust SD"],
                                "rows": [[g(a), g(b), g(b - at_r(a)), g(abs(b - at_r(a)) / rsdr, 3)] for a, b in zip(x[out_mask], y[out_mask])]})
                x, y = x[~out_mask], y[~out_mask]
                r = fit_one(model, guess, x, y, o, sd)
                checks.append((None, f"{name}: {int(out_mask.sum())} outlier{'s' if out_mask.sum() != 1 else ''} left out (robust fit, Q = {g(float(o.get('q') or 1))} %); the fit uses the other {len(x)} points."))
            else:
                checks.append((True, f"{name}: no outliers found (robust fit, Q = {g(float(o.get('q') or 1))} %)."))
        n, nv = len(x), r.nvarys
        df = max(n - nv, 1)
        t = st.t.ppf(0.975, df)
        rows = []
        prof = {}
        if o.get("ci") == "profile" and not ortho:  # 0.5.10 (B54): profile-likelihood intervals (as R's confint for nls)
            try:
                prof = {k_: (float(v_[0][1]), float(v_[-1][1])) for k_, v_ in r.conf_interval(sigmas=[0.95]).items()}
            except Exception:
                checks.append((None, f"{name}: the profile intervals could not be found; the asymptotic ones are shown."))
        for pn in model.param_names:
            par = r.params[pn]
            se = par.stderr
            ci = f"{g(prof[pn][0])} to {g(prof[pn][1])}" if pn in prof else f"{g(par.value - t * se)} to {g(par.value + t * se)}" if se is not None and par.vary else ""
            rows.append([pn, g(par.value), g(se) if se is not None and par.vary else ("fixed" if not par.vary else "—"), ci])
        res = y - r.best_fit
        ss = wss(y, r.best_fit, o, sd)  # 0.4.32: weighted when chosen, as R's nls reports
        ww = weights(y, o, sd, x)
        ww = np.ones_like(y) if ww is None else ww
        ybar = float(np.sum(ww * y) / np.sum(ww))
        r2 = 1 - ss / float(np.sum(ww * (y - ybar) ** 2)) if np.ptp(y) else float("nan")
        aicc = aicc_of(ss, n, nv)
        done.append((k, x, y, ss, nv, sd))
        start1[k] = {pn: float(r.params[pn].value) for pn in model.param_names}
        wtag = " (weighted)" if o.get("weight") in ("1/y2", "1/y", "sd") else ""
        if ortho:  # 0.4.62: errors in X and Y: what the fit minimised, and how far X moved
            rows += [["R squared (vertical)" + wtag, g(r2, 4), "", ""], ["Orthogonal sum of squares", g(ortho[0]), "", ""], ["Residual SD", g(math.sqrt(ortho[0] / df)), "", ""],
                     ["X shifts (RMS)", g(float(np.sqrt(np.mean(ortho[1] ** 2)))), "", ""], ["Degrees of freedom", g(df), "", ""], ["Number of points", g(n), "", ""], ["Converged", "Yes" if r.success else "No", "", ""]]
        else:
            rows += [["R squared" + wtag, g(r2, 4), "", ""], ["Sy.x" + wtag, g(math.sqrt(ss / df)), "", ""], ["Sum of squares" + wtag, g(ss), "", ""], ["Degrees of freedom", g(df), "", ""], ["AICc", g(aicc), "", ""],
                     ["Number of points", g(n), "", ""], ["Converged", "Yes" if r.success else "No", "", ""]]
        # 0.5.1 (B52): the status, why it stopped and where it started, beside the values
        rows += [["Fit status", fit_status(r, model.param_names), "", ""], ["Stopped because", str(getattr(r, "message", "") or "").rstrip("."), "", ""],
                 ["Starting values", getattr(r, "datum_origin", ""), "", ""]]
        if not r.success:
            checks.append((False, f"{name}: the fit did not converge; give better starting values or fix a parameter."))
        at = [pn for pn in model.param_names if r.params[pn].vary and any(math.isfinite(b) and abs(r.params[pn].value - b) <= 1e-9 * max(1.0, abs(b)) for b in (r.params[pn].min, r.params[pn].max))]
        if at:  # 0.4.56: a best fit on a limit is not a free estimate
            checks.append((False, f"{name}: {', '.join(at)} stopped at {'its limit' if len(at) == 1 else 'their limits'}; the best fit may lie beyond it, and its error and CI are not reliable."))
        elif ambiguous(r, model.param_names):
            checks.append((False, f"{name}: some parameters could not be estimated (ambiguous fit); fix one or use a simpler model."))
        lof = lack_of_fit(x, y, ss, nv) if (o.get("weight") or "none") == "none" and not ortho else None
        if lof:  # 0.5.10 (B54): the replicates test
            F_, d1, d2, plof, _ = lof
            rows.append(["Replicates test (lack of fit)", f"F = {g(F_, 4)} ({d1}, {d2})", "", f"P = {pv(plof)}" if not pv(plof).startswith("<") else f"P {pv(plof)}"])
            checks.append((plof >= ALPHA, f"{name}: the curve {'is as close to the data as the replicates are to each other' if plof >= ALPHA else 'misses the data by more than the replicates scatter (replicates test P = ' + pv(plof) + '): try another model'}."))
        if o.get("hougaard") and not ortho:
            free = [pn for pn in model.param_names if r.params[pn].vary]
            try:
                hs = hougaard(r, x, free)
                word = lambda v: "very close to linear" if abs(v) < 0.1 else "reasonably close to linear" if abs(v) < 0.25 else "apparent nonlinearity" if abs(v) < 1 else "considerable nonlinearity"
                details.append({"title": f"Hougaard's skewness · {name}", "columns": ["Parameter", "Skewness", "Meaning"], "rows": [[pn, g(v, 3), word(v)] for pn, v in zip(free, hs)]})
            except Exception:
                checks.append((None, f"{name}: Hougaard's skewness could not be found."))
        per.append((k, {pn: (float(r.params[pn].value), r.params[pn].stderr) for pn in model.param_names if r.params[pn].vary}, df))
        if int(o.get("boot") or 0) > 0 and not ortho:  # 0.5.11 (B55): residual bootstrap of the parameters
            bt = boot_params(model, guess, x, y, r, o, int(o["boot"]))
            if bt:
                details.append({"title": f"Bootstrap 95% intervals · {name} ({bt[1]} of {int(o['boot'])} resamples fitted)", "columns": ["Parameter", "Best-fit value", "Bootstrap SE", "95% interval (percentile)"],
                                "rows": [[pn, g(r.params[pn].value), g(float(np.std(v_, ddof=1))), f"{g(float(np.percentile(v_, 2.5)))} to {g(float(np.percentile(v_, 97.5)))}"] for pn, v_ in bt[0].items()]})
        runs, prun = runs_test(res[np.argsort(x)])
        checks.append((prun is None or prun >= ALPHA, f"{name}: {'residuals scatter randomly around the curve' if prun is None or prun >= ALPHA else 'the curve misses a trend in the data (runs test P = ' + pv(prun) + ')'}."))
        tabs_rows.append({"title": name, "columns": ["Parameter", "Best-fit value", "Std. error", "95% CI"], "rows": rows})
        xs = grid(x)
        fit_y = r.eval(x=xs)
        cur = {"set": k, "x": xs.tolist(), "y": np.asarray(fit_y, float).tolist(), "label": f"R² = {g(r2, 4)}"}
        try:
            band = r.eval_uncertainty(x=xs, sigma=float(t))
            cur["lo"], cur["hi"] = (fit_y - band).tolist(), (fit_y + band).tolist()
        except Exception:
            band = np.zeros_like(fit_y)
        # 0.4.56 (B44): the 95% prediction band: where a new point is expected, the curve's uncertainty plus the scatter
        # (s² = weighted SS / df, divided by the weight a point would have at that X)
        fy = np.asarray(fit_y, float)
        wx = weights(fy, o, np.interp(xs, x[np.argsort(x)], sd[np.argsort(x)]) if sd is not None else None)
        pb = np.sqrt(np.asarray(band, float) ** 2 + t * t * (ss / df) / (1.0 if wx is None else wx))
        if not ortho:  # with errors in X a new point's band is not a vertical one: none is drawn
            cur["plo"], cur["phi"] = (fy - pb).tolist(), (fy + pb).tolist()
        curves.append(cur)
        fits.append((k, x, y, lambda v, r=r: r.eval(x=np.atleast_1d(np.asarray(v, float))), None))
        plots.append(residual_plot(f"Residuals · {name}", x, res, c))
        main = [pn for pn in model.param_names if r.params[pn].vary][:2]
        answers.append(f"{name}: " + ", ".join(f"{pn} = {g(r.params[pn].value, 4)}" for pn in main) + f" (R² = {g(r2, 4)}).")
        details.append({"title": f"Correlation of parameters · {name}", "columns": ["", *[pn for pn in model.param_names if r.params[pn].vary]],
                        "rows": [[a] + [g((r.params[a].correl or {}).get(b, 1.0 if a == b else float("nan")), 3) for b in model.param_names if r.params[b].vary] for a in model.param_names if r.params[a].vary]})
    if len(per) > 1 and o.get("pcompare"):
        details.insert(0, param_compare(table, per))
    tabs = [{"name": "Summary", "tables": tabs_rows}, {"name": "Details", "tables": details}]
    shared = [n.strip() for n in str(o.get("shared", "")).replace(";", ",").split(",") if n.strip() in model.param_names]
    if o.get("xerr") == "odr" and (shared or o.get("model2")):  # 0.4.62: those tests assume errors in Y only
        checks.append((None, "With errors in X and Y, the global fit and the model comparison are not done (they assume errors in Y only)."))
        shared, o = [], {**o, "model2": ""}
    if shared and len(done) > 1:
        gt, gc, ga = global_fit(table, model, guess, done, o, shared)
        tabs.insert(1, {"name": "Global fit", "tables": gt})
        curves, answers = gc, [ga]
    if o.get("model2") and done:
        ct, ca = compare_models(table, model, done, o, start1)
        tabs.insert(1, {"name": "Model comparison", "tables": [ct]})
        answers.append(ca)
    if o.get("unknowns") and fits:
        tabs.append({"name": "Interpolated", "tables": [interpolate(table, fits, o["unknowns"])]})
    return result("Nonlinear regression", " ".join(answers) or "No fit.", tabs, checks, plots=plots, curves=curves,
                  methods=(f"Data were fitted by orthogonal distance regression (errors in X and Y, SD of X = {g(float(o.get('xyratio') or 1))} × SD of Y; {mname}: Y = {eq}){WEIGHTED.get(o.get('weight'), '')} with Datum Plot (Python, SciPy least squares, as ODRPACK); standard errors from the linearised covariance; 95% confidence intervals are asymptotic." if o.get("xerr") == "odr" else
                  f"Data were fitted by nonlinear least squares ({mname}: Y = {eq}){WEIGHTED.get(o.get('weight'), '')}{' with limits on ' + ', '.join(sorted(set(o.get('min') or {}) | set(o.get('max') or {}))) if o.get('min') or o.get('max') else ''} with Datum Plot (Python, lmfit/SciPy, Levenberg-Marquardt)"
                  + (f"; outliers were found by a robust (Lorentzian) fit and the false discovery rate (Q = {g(float(o.get('q') or 1))} %; Motulsky & Brown 2006) and left out" if o.get("outliers") == "remove" else "")
                  + ("; 95% confidence intervals are profile-likelihood intervals (asymmetric)." if o.get("ci") == "profile" else "; 95% confidence intervals are asymptotic.")),
                  legend=f"Curves show the best fit; {BANDS.get(o.get('bands', 'ci'), BANDS['ci'])}.",
                  code=f"import numpy as np\nfrom lmfit.models import ExpressionModel\nm = ExpressionModel('{py}')\nr = m.fit(y, m.make_params(...), x=x)\nprint(r.fit_report())")


# ---------- 0.5.10 (B54): fit precision ----------
def boot_params(model, guess, x, y, r, o, n):
    """The residual bootstrap: n data sets made of the fitted curve plus resampled residuals (scaled up by
    √(n/(n − K))), each fitted from the best fit; ({parameter: values}, fits that converged)."""
    free = [pn for pn in model.param_names if r.params[pn].vary]
    fit_y, res = np.asarray(r.best_fit, float), y - np.asarray(r.best_fit, float)
    res = res * math.sqrt(len(y) / max(len(y) - len(free), 1))
    rng = np.random.default_rng(20261213)
    o2 = {**o, "init": {pn: float(r.params[pn].value) for pn in model.param_names}, "starts": 0}
    out = {pn: [] for pn in free}
    ok = 0
    for _ in range(min(n, 5000)):
        try:
            b = fit_one(model, guess, x, fit_y + rng.choice(res, len(res), replace=True), o2)
        except Exception:
            continue
        if b.success:
            ok += 1
            for pn in free:
                out[pn].append(float(b.params[pn].value))
    return ({pn: np.array(v_) for pn, v_ in out.items()}, ok) if ok >= 20 else None


def hougaard(r, x, names):
    """Hougaard's (1985) skewness of each fitted parameter (Ratkowsky 1990): near 0 the estimate behaves as in a linear
    model; |g1| over 0.25 means its interval is noticeably asymmetric, over 1 strongly. From the Jacobian and the
    Hessian of the curve at each X (central differences)."""
    v = np.array([r.params[n].value for n in names], float)
    p = len(v)
    f = lambda th: np.asarray(r.model.eval(params=_with(r.params, names, th), x=x), float)
    h = np.maximum(np.abs(v) * 1e-4, 1e-8)
    J = np.column_stack([(f(v + h[i] * np.eye(p)[i]) - f(v - h[i] * np.eye(p)[i])) / (2 * h[i]) for i in range(p)])
    H = np.zeros((len(x), p, p))
    for i in range(p):
        for j in range(i, p):
            ei, ej = h[i] * np.eye(p)[i], h[j] * np.eye(p)[j]
            H[:, i, j] = H[:, j, i] = (f(v + ei + ej) - f(v + ei - ej) - f(v - ei + ej) + f(v - ei - ej)) / (4 * h[i] * h[j])
    L = np.linalg.inv(J.T @ J)
    s2 = float(np.sum((r.data - r.best_fit) ** 2)) / max(len(x) - p, 1) if getattr(r, "data", None) is not None else float(r.redchi)
    W = np.einsum("uj,ukl->jkl", J, H)
    S = W + W.transpose(1, 0, 2) + W.transpose(2, 1, 0)  # W_jkl + W_kjl + W_ljk
    out = []
    for i in range(p):
        e3 = -s2 * s2 * np.einsum("j,k,l,jkl->", L[i], L[i], L[i], S)
        out.append(float(e3 / (s2 * L[i, i]) ** 1.5))
    return out


def _with(params, names, th):
    q = params.copy()
    for n, t in zip(names, th):
        q[n].value = float(t)
    return q


def lack_of_fit(x, y, ss, nv):
    """The replicates test: is the curve as close to the data as the replicates are to each other? (None without
    replicates.) Pure error from the scatter at each X; lack of fit from what remains."""
    xs, inv = np.unique(x, return_inverse=True)
    dfp = len(x) - len(xs)
    dfl = len(xs) - nv
    if dfp < 1 or dfl < 1:
        return None
    ssp = float(sum(np.sum((y[inv == i] - y[inv == i].mean()) ** 2) for i in range(len(xs))))
    if ssp <= 0:
        return None
    F = ((ss - ssp) / dfl) / (ssp / dfp)
    return F, dfl, dfp, float(st.f.sf(F, dfl, dfp)), ssp


def robust_outliers(r, x, y, names, q=1.0):
    """A robust fit (Lorentzian: least squares on log(1 + (residual/scale)²), the scale the residuals' 68th percentile
    × n/(n − K)), then outliers found by the false discovery rate Q (%) on each residual's t (Motulsky & Brown 2006).
    Returns (robust values, outlier mask, the scale)."""
    from scipy.optimize import least_squares
    v = np.array([r.params[n].value for n in names], float)
    K, n = len(v), len(x)
    f = lambda th: np.asarray(r.model.eval(params=_with(r.params, names, th), x=x), float) - y
    lo = [r.params[m].min for m in names]
    hi = [r.params[m].max for m in names]
    scale = None
    for _ in range(5):
        res = f(v)
        scale = max(float(np.percentile(np.abs(res), 68.27)) * n / max(n - K, 1), 1e-12 * max(1.0, float(np.max(np.abs(y)))))
        v = least_squares(f, v, loss="cauchy", f_scale=scale, bounds=(lo, hi)).x
    res = f(v)
    scale = max(float(np.percentile(np.abs(res), 68.27)) * n / max(n - K, 1), 1e-300)
    P = 2 * st.t.sf(np.abs(res) / scale, max(n - K, 1))
    order = np.argsort(P)
    ok = [i for i, k in enumerate(order) if P[k] <= (i + 1) * q / 100 / n]
    mask = np.zeros(n, bool)
    if ok:
        mask[order[:ok[-1] + 1]] = True
    return v, mask, scale


def param_compare(table, per):
    """Each parameter compared between every two data sets: the difference, its SE (from both fits), t and P
    (unadjusted). `per`: [(set, {name: (value, se)}, df)]."""
    rows = []
    for (ka, pa, da), (kb, pb, db) in combinations(per, 2):
        for n in pa:
            if n in pb and pa[n][1] is not None and pb[n][1] is not None:
                d, se = pa[n][0] - pb[n][0], math.hypot(pa[n][1], pb[n][1])
                t = d / se if se > 0 else float("nan")
                df = da + db
                p = 2 * float(st.t.sf(abs(t), df)) if math.isfinite(t) else float("nan")
                h = float(st.t.ppf(0.975, df)) * se
                rows.append([n, f"{name_of(table, ka)} − {name_of(table, kb)}", g(d), f"{g(d - h)} to {g(d + h)}", g(t, 4), g(df), pv(p)])
    return {"title": "Each parameter between the data sets (unadjusted)", "columns": ["Parameter", "Difference", "Value", "95% CI", "t", "DF", "P"], "rows": rows}


def intersection(fits):
    """Where two straight lines cross: X and Y, with the 95 % CI of X (delta method, the two fits independent)."""
    (r1, _), (r2, _) = fits[0][4], fits[1][4]
    a1, b1 = (float(v) for v in r1.params)
    a2, b2 = (float(v) for v in r2.params)
    if b1 == b2:
        return None
    xs = (a2 - a1) / (b1 - b2)
    gr = lambda s: np.array([-1.0, -xs]) / (b1 - b2) * s  # d x / d (a, b) of each line
    C1, C2 = np.asarray(r1.cov_params(), float), np.asarray(r2.cov_params(), float)
    se = math.sqrt(float(gr(1) @ C1 @ gr(1) + gr(-1) @ C2 @ gr(-1)))
    df = float(r1.df_resid + r2.df_resid)
    h = float(st.t.ppf(0.975, df)) * se
    return xs, a1 + b1 * xs, se, xs - h, xs + h


def global_fit(table, model, guess, done, o, shared):
    """One fit of every data set with `shared` parameters in common (B12), and the F test of
    whether those parameters differ between the data sets (global against separate fits)."""
    from lmfit import Parameters, minimize
    starts = [start(model, guess, x, y, o) for _, x, y, _, _, _ in done]
    P = Parameters()
    for n in model.param_names:
        if n in shared:
            P.add(n, value=float(np.mean([s_[n].value for s_ in starts])), vary=starts[0][n].vary)
        else:
            for i, s_ in enumerate(starts):
                P.add(f"{n}_{i}", value=s_[n].value, vary=s_[n].vary)
    vals = lambda P, i: {n: P[n].value if n in shared else P[f"{n}_{i}"].value for n in model.param_names}
    wy = [1.0 if (w := weights(y, o, sd, x)) is None else np.sqrt(w) for _, x, y, _, _, sd in done]  # 0.4.32: weighted as the separate fits
    r = minimize(lambda P: np.concatenate([(model.eval(x=x, **vals(P, i)) - y) * wy[i] for i, (_, x, y, _, _, _) in enumerate(done)]), P)
    ssg, N = float(np.sum(r.residual ** 2)), sum(len(d[1]) for d in done)
    dfg = N - r.nvarys
    sss, dfs = sum(d[3] for d in done), sum(len(d[1]) - d[4] for d in done)
    rows = []
    for n in model.param_names:
        for key, where in [(n, "All data sets")] if n in shared else [(f"{n}_{i}", name_of(table, d[0])) for i, d in enumerate(done)]:
            par = r.params[key]
            rows.append([f"{n}{' (shared)' if n in shared else ''}", where, g(par.value), g(par.stderr) if par.stderr is not None and par.vary else "fixed" if not par.vary else "—"])
    out = [{"title": "Global fit: shared parameters in common", "columns": ["Parameter", "Data set", "Best-fit value", "Std. error"], "rows": rows}]
    ans = f"Global fit: {', '.join(f'{n} = {g(r.params[n].value, 4)}' for n in shared)} (shared)."
    if dfg > dfs and dfs > 0 and sss > 0:
        F = ((ssg - sss) / (dfg - dfs)) / (sss / dfs)
        p = float(st.f.sf(F, dfg - dfs, dfs))
        out.append({"title": f"Does {', '.join(shared)} differ between the data sets?", "columns": ["", "Value"], "rows": [["Separate fits: SS, DF", f"{g(sss)}, {dfs}"], ["Global fit: SS, DF", f"{g(ssg)}, {dfg}"],
                    ["F (DFn, DFd)", f"{g(F, 4)} ({dfg - dfs}, {dfs})"], ["P value", pv(p)], ["Answer", f"{'Yes, it differs' if p < ALPHA else 'No evidence it differs'} (P {'<' if p < 1e-4 else '='} {pv(p).lstrip('< ')})"]]})
        ans += f" {'The shared parameter differs' if p < ALPHA else 'No evidence the shared parameter differs'} between data sets (extra sum-of-squares F test, P {'<' if p < 1e-4 else '='} {pv(p).lstrip('< ')})."
    curves = []
    for i, (k, x, y, _, _, _) in enumerate(done):
        xs = grid(x)
        curves.append({"set": k, "x": xs.tolist(), "y": np.asarray(model.eval(x=xs, **vals(r.params, i)), float).tolist(), "label": f"{name_of(table, k)} (global)"})
    return out, curves, ans


def compare_models(table, model, done, o, start1=None):
    """Fits a second model to each data set and compares the two (extra sum-of-squares F test and AICc)."""
    if o["model2"] == "custom":
        eq2, guess2, name2 = str(o.get("equation2", "")).split("=", 1)[-1].strip(), None, "your second equation"
        if not eq2:
            raise ValueError("Type the second equation.")
    else:
        name2, eq2, guess2, _ = MODELS[o["model2"]]
    m2, _ = make_model(eq2)
    name1 = expression(o)[2]
    rows, prefer = [], []
    for k, x, y, ss1, k1, sd in done:
        try:
            # 0.4.32: the second model starts from the first's best-fit values where the names match
            init2 = {pn: v for pn, v in (start1 or {}).get(k, {}).items() if pn in m2.param_names} if guess2 is None else {}
            r2 = fit_one(m2, guess2, x, y, {**o, "init": init2, "fixed": {}}, sd)
        except Exception:
            rows.append([name_of(table, k), "the second model did not fit", "", "", "", ""]); continue
        n, k2 = len(x), r2.nvarys
        ss2 = wss(y, r2.best_fit, o, sd)
        a1, a2 = aicc_of(ss1, n, k1), aicc_of(ss2, n, k2)
        d = a2 - a1
        p1 = 1 / (1 + math.exp(-0.5 * d)) if math.isfinite(d) and abs(d) < 700 else (1.0 if d > 0 else 0.0)
        Ftxt = "—"
        if k1 != k2:
            (sa, ka), (sb, kb) = sorted([(ss1, k1), (ss2, k2)], key=lambda t: t[1])
            if n - kb > 0 and sb > 0:
                F = max(0.0, ((sa - sb) / (kb - ka)) / (sb / (n - kb)))  # 0.4.28: no tiny negative F when the fits are equal
                pf = float(st.f.sf(F, kb - ka, n - kb))
                Ftxt = f"F = {g(F, 4)}, P {pv(pf)}" if pv(pf).startswith("<") else f"F = {g(F, 4)}, P = {pv(pf)}"
        best = name1 if p1 >= 0.5 else name2
        prefer.append(f"{name_of(table, k)}: {best}")
        rows.append([name_of(table, k), f"{g(ss1)} / {g(ss2)}", f"{g(a1, 4)} / {g(a2, 4)}", f"{g(100 * p1, 3)}% / {g(100 * (1 - p1), 3)}%", Ftxt, best])
    tab = {"title": f"{name1} (1) against {name2} (2)", "columns": ["Data set", "Sum of squares 1 / 2", "AICc 1 / 2", "Probability correct 1 / 2", "F test (nested models)", "Preferred"], "rows": rows}
    return tab, "Preferred model: " + "; ".join(prefer) + "."


# ---------- Arrhenius (B28) ----------
def arrhenius(table, ks, o):
    import statsmodels.api as sm
    celsius, unit = o.get("tunit", "C") == "C", o.get("eunit", "kJ/mol")
    conv = {"kJ/mol": 1e-3, "eV": 1 / 96485.33212, "J/mol": 1.0, "kcal/mol": 1 / 4184}[unit]
    tabs, checks, plots, curves, answers = [], [], [], [], []
    for k in ks:
        T, kk, _ = points(table, k, o)
        T = T + 273.15 if celsius else T
        m = (T > 0) & (kk > 0)
        T, kk = T[m], kk[m]
        name = name_of(table, k)
        if len(T) < 3:
            checks.append((False, f"{name}: needs at least 3 positive rates at different temperatures.")); continue
        X, Y = 1 / T, np.log(kk)
        r = sm.OLS(Y, sm.add_constant(X)).fit()
        (a, b), (sa, sb) = r.params, r.bse
        t = st.t.ppf(0.975, r.df_resid)
        Ea, sEa = -b * R * conv, sb * R * conv
        A = math.exp(a)
        tabs.append({"title": name, "columns": ["", "Value", "Std. error", "95% CI"], "rows": [
            [f"Activation energy Ea ({unit})", g(Ea), g(sEa), f"{g(Ea - t * sEa)} to {g(Ea + t * sEa)}"],
            ["Pre-exponential factor A", g(A), "", f"{g(math.exp(a - t * sa))} to {g(math.exp(a + t * sa))}"],
            ["Slope of ln(k) against 1/T (K)", g(b), g(sb), ""], ["R squared", g(r.rsquared, 4), "", ""], ["Number of points", g(len(T)), "", ""]]})
        answers.append(f"{name}: Ea = {g(Ea, 4)} {unit} (95% CI {g(Ea - t * sEa, 4)} to {g(Ea + t * sEa, 4)}).")
        checks.append((r.rsquared > 0.98, f"{name}: the Arrhenius plot is {'straight' if r.rsquared > 0.98 else 'curved or scattered'} (R² = {g(r.rsquared, 4)})."))
        Ts = np.linspace(T.min(), T.max(), 200)
        curves.append({"set": k, "x": (Ts - 273.15 if celsius else Ts).tolist(), "y": (A * np.exp(-(-b) / Ts)).tolist(), "label": f"Ea = {g(Ea, 4)} {unit}"})
        plots.append(small_plot(f"Arrhenius plot · {name}", lambda ax, X=X, Y=Y, a=a, b=b, c=COLORS[k % 8]: (
            ax.plot(1000 * X, Y, "o", ms=3.5, color=c), ax.plot(1000 * np.sort(X), a + b * np.sort(X), color=c, lw=1), ax.set_xlabel("1000/T (1/K)"), ax.set_ylabel("ln(k)"))))
    return result("Arrhenius analysis", " ".join(answers) or "No fit.", [{"name": "Summary", "tables": tabs}], checks, plots=plots, curves=curves,
                  methods=f"Activation energies were obtained from a linear least-squares fit of ln(k) against 1/T (T in kelvin), Ea = −slope·R, R = 8.314 J/(mol·K), in Datum Plot.",
                  legend="Curves show k = A·exp(−Ea/RT) with the fitted Ea and A.",
                  code="import numpy as np, statsmodels.api as sm\nT = np.array([...]) + 273.15; k = np.array([...])\nr = sm.OLS(np.log(k), sm.add_constant(1 / T)).fit()\nEa = -r.params[1] * 8.314462618  # J/mol")


KINDS = {"describe": describe, "normality": normality, "outliers": outliers, "linear": linear, "fit": nonlinear, "arrhenius": arrhenius}


def more_kinds():
    """The analyses in groups.py and tools.py (imported here, as they use the helpers above)."""
    from . import astro, chem, fitplus, tseries, dist, dose, groups, implicit, many, matrix, multivar, more, nested, quality, regress, reshape, signal, surface, survival, thermal, tools
    KINDS.update({"control": quality.control, "process": quality.process, "odefit": fitplus.odefit, "segmented": fitplus.segmented, "convfit": fitplus.convfit, "rankfit": fitplus.rankfit, "timeseries": tseries.timeseries, "lightcurve": astro.lightcurve, "doe": quality.doe, "multit": many.multit, "threeway": more.threeway, "nway": more.nway, "ancova": more.ancova, "agreement": more.agreement, "bootstrap": more.bootstrap, "surface": surface.surface, "thermal": thermal.thermal, "implicit": implicit.implicit, "reshape": reshape.reshape, "matrixtools": matrix.matrixtools, "distfit": dist.distfit, "manova": multivar.manova, "lda": multivar.lda, "factor": multivar.factor, "sn": thermal.sn, "peaks": signal.peaks, "signal": signal.signal, "nested": nested.nested, "survival": survival.survival, "multireg": regress.multireg, "pca": regress.pca, "cluster": regress.cluster, "ttest": groups.ttest, "ic50": dose.ic50, "nonparam": groups.nonparam, "anova": groups.anova, "correlation": groups.correlation, "power": groups.power, "twoway": groups.twoway, "contingency": groups.contingency, "parts": groups.parts, "blandaltman": groups.blandaltman, "roc": groups.roc,
                  "transform": tools.transform, "check": tools.check, "frequency": tools.frequency, "auc": tools.auc, "smooth": tools.smooth, "tensile": tools.tensile, "weibull": tools.weibull,
                  "calibration": chem.calibration})  # 0.5.6 (K5)
    from . import mlclass; KINDS.update({"mlclass": mlclass.mlclass})  # 0.6.1 (B59): machine learning, classification
    from . import mlreg  # 0.6.2 (B60): machine learning regression, redundancy analysis, Predict New Rows
    KINDS.update({"mlreg": mlreg.mlreg, "rda": mlreg.rda, "predict": mlreg.predict_rows})
    return KINDS


# Analyses that compare data sets: empty ones are left out (a new column table starts with three).
COMPARE = {"multit", "bootstrap", "nested", "pca", "cluster", "ttest", "nonparam", "anova", "correlation", "power", "blandaltman", "roc", "weibull", "describe", "normality", "outliers"}


def other_of(project, a):
    """0.4.69 (A29): the second table an analysis reads (Reshape › Join), named by its `other` option."""
    i = (a.get("options") or {}).get("other")
    return next((t for t in project.get("tables", []) if t.get("id") == i), None) if i not in (None, "") else None


def run(kind, table, sets, options, other=None):
    if other is not None:
        options = {**(options or {}), "_other": other}
    if table.get("kind") == "multi" and kind not in ("multireg", "correlation", "pca", "cluster", "surface", "reshape", "matrixtools", "manova", "lda", "factor", "mlclass", "mlreg", "rda", "predict"):
        from .regress import xy_view
        table = xy_view(table)  # the first variable is X for every other analysis
    if table.get("kind") == "sheet" and kind not in ("multireg", "correlation", "pca", "cluster", "surface", "reshape", "matrixtools", "manova", "lda", "factor", "mlclass", "mlreg", "rda", "predict"):
        from .sheet import sheet_view
        table = sheet_view(table)  # the worksheet's X column is X; Y columns are the data sets
        if not sets:
            sets = [k for k in range(len(table["sets"])) if k not in table["hidden"]]
    if table.get("fromMulti") and not sets and kind in ("linear", "fit", "arrhenius", "auc", "smooth", "tensile", "transform", "peaks", "signal", "thermal", "sn"):
        sets = list(range(1, len(table["sets"])))
    ks = chosen(table, sets)
    empty = [k for k in ks if kind in COMPARE and not values(table, k)]
    ks = [k for k in ks if k not in empty]
    if not ks:
        raise ValueError("Choose at least one data set." if not empty else "The chosen data sets have no values yet.")
    four = (options or {}).get("ptext") == "stars4"
    token = FOUR.set(four)
    try:
        r = (KINDS if kind in KINDS else more_kinds())[kind](table, ks, options or {})
    except ZeroDivisionError:
        raise ValueError("The values do not vary (they are all the same, or a group has only one value), so this cannot be worked out.")
    except OverflowError:
        raise ValueError("Some numbers are too large or too small to work with; try other units (for example kPa instead of Pa).")
    finally:
        FOUR.reset(token)
    if isinstance(r.get("legend"), str):
        r["legend"] = star_legend(r["legend"], four)
    if empty:
        r["checks"].append([None, f"Left out because {'it is' if len(empty) == 1 else 'they are'} empty: {', '.join(name_of(table, k) for k in empty)}."])
    return full_values(r)


def model_list():
    """[id, name, equation, what it means, category, small picture (0.4.57)] of every library model."""
    from .models import CATEGORY, shape
    return [[k, v[0], v[1], v[3], CATEGORY[k], shape(k)] for k, v in MODELS.items()]
