"""Control charts and design of experiments (B35).

Control charts, in time order (rows):
  imr  — individuals and moving range: the first data set's values, one per row;
  xbar — X̄ and R (subgroups up to 10) or X̄ and S charts: each row a subgroup, its values in the sub-columns;
  p    — proportion defective: per row, the first data set holds defectives and the second the number inspected.
Limits are the mean ± 3σ (σ from the ranges or SDs within subgroups, as in ASTM E2587); points beyond the limits
and runs of 8 on one side of the centre are flagged; with specification limits, Cp and Cpk are given.

Design of experiments: a table of many variables whose last variable is the response and the others the
factors (coded −1/+1, or any two levels, which are coded). Effects and their t tests from the model with all
two-factor interactions; without replicates (no residual degrees of freedom), Lenth's pseudo standard error."""
import math

import numpy as np
import scipy.stats as st

from . import stats
from .analysis import COLORS, g, name_of, pv, result, small_plot

# Control chart constants for subgroup size n (d2, d3: ASTM E2587 / Montgomery Table VI).
D2 = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704, 8: 2.847, 9: 2.970, 10: 3.078}
D3 = {2: 0.853, 3: 0.888, 4: 0.880, 5: 0.864, 6: 0.848, 7: 0.833, 8: 0.820, 9: 0.808, 10: 0.797}


def c4(n):
    return math.sqrt(2 / (n - 1)) * math.exp(math.lgamma(n / 2) - math.lgamma((n - 1) / 2))


def rows_of(table, k):
    """Each row's values of data set k (sub-columns), excluded and empty cells left out."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    c0, w = stats.set_columns(table)[k]
    out = []
    for r in range(table["rows"]):
        v = [x for x in (stats.value(table, r, c, ex) for c in range(c0, c0 + w)) if x is not None and math.isfinite(x)]
        out.append(v)
    return out


def flags(x, centre, lo, hi):
    """Indices beyond the limits, and the ends of runs of 8 or more on one side of the centre."""
    out = [i for i, v in enumerate(x) if (hi is not None and v > hi) or (lo is not None and v < lo)]
    run, side = 0, 0
    runs = []
    for i, v in enumerate(x):
        s = 1 if v > centre else -1 if v < centre else 0
        run = run + 1 if s == side and s != 0 else (1 if s != 0 else 0)
        side = s
        if run == 8:
            runs.append(i)
    return out, runs


def chart(title, ylab, x, centre, lo, hi, bad, runs):
    def draw(ax):
        i = np.arange(1, len(x) + 1)
        ax.plot(i, x, "-", color="#8A96A3", lw=0.8)
        ax.plot(i, x, "o", color=COLORS[0], ms=3)
        if bad:
            ax.plot(i[bad], np.asarray(x)[bad], "o", color="#D55E00", ms=5, label="Beyond the limits")
        if runs:
            ax.plot(i[runs], np.asarray(x)[runs], "s", mfc="none", mec="#D55E00", ms=6, label="8 in a row on one side")
        for v, ls in ((centre, "-"), (lo, "--"), (hi, "--")):
            if v is not None:
                ax.axhline(v, color="#333333" if ls == "-" else "#D55E00", lw=0.8, ls=ls)
                ax.annotate(g(v, 4), (len(x) + 0.5, v), fontsize=6, va="center", annotation_clip=False)
        ax.set_xlabel("Sample")
        ax.set_ylabel(ylab)
        from matplotlib.ticker import MaxNLocator
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))  # samples are whole numbers
        if bad or runs:
            ax.legend(fontsize=6, frameon=False, loc="best")
    return small_plot(title, draw, 120, 55)


def control(table, ks, o):
    kind = o.get("chart", "imr")
    lsl, usl = (float(o[k]) if str(o.get(k, "")).strip() not in ("", "None") else None for k in ("lsl", "usl"))
    plots, limits, checks, sigma, mean_all = [], [], [], None, None
    if kind == "imr":
        x = np.array([v for row in rows_of(table, ks[0]) for v in row], float)
        if len(x) < 5:
            raise ValueError("An individuals chart needs at least five values in time order.")
        mr = np.abs(np.diff(x))
        mrbar, xbar = mr.mean(), x.mean()
        sigma, mean_all = mrbar / D2[2], xbar
        lo, hi = xbar - 3 * sigma, xbar + 3 * sigma
        bad, runs = flags(x, xbar, lo, hi)
        mbad, _ = flags(mr, mrbar, None, 3.267 * mrbar)
        plots += [chart("Individuals", name_of(table, ks[0]), x, xbar, lo, hi, bad, runs), chart("Moving range", "Moving range", mr, mrbar, None, 3.267 * mrbar, mbad, [])]
        limits = [["Individuals", g(xbar, 5), g(lo, 5), g(hi, 5)], ["Moving range", g(mrbar, 5), "0", g(3.267 * mrbar, 5)]]
        name, n_out = "Individuals and moving range", len(bad) + len(mbad)
    elif kind in ("xbar", "xbar_s"):
        groups = [r for r in rows_of(table, ks[0]) if r]
        sizes = {len(r) for r in groups}
        if len(groups) < 5 or min(sizes) < 2:
            raise ValueError("X̄ charts need at least five subgroups (rows), each with two or more values in the sub-columns.")
        if len(sizes) > 1:
            raise ValueError(f"Every subgroup needs the same number of values (found {sorted(sizes)}); exclude or fill values so they match.")
        n = sizes.pop()
        m = np.array([np.mean(r) for r in groups])
        xbb = m.mean()
        use_s = kind == "xbar_s" or n > 10
        if use_s:
            s = np.array([np.std(r, ddof=1) for r in groups])
            sbar = s.mean()
            sigma = sbar / c4(n)
            b = 3 * math.sqrt(1 - c4(n) ** 2) / c4(n)
            slo, shi = max(0.0, sbar * (1 - b)), sbar * (1 + b)
            spread, sname, sc, slo_, shi_ = s, "S", sbar, slo, shi
        else:
            rr = np.array([max(r) - min(r) for r in groups])
            rbar = rr.mean()
            sigma = rbar / D2[n]
            rlo, rhi = max(0.0, rbar * (1 - 3 * D3[n] / D2[n])), rbar * (1 + 3 * D3[n] / D2[n])
            spread, sname, sc, slo_, shi_ = rr, "R", rbar, rlo, rhi
        lo, hi = xbb - 3 * sigma / math.sqrt(n), xbb + 3 * sigma / math.sqrt(n)
        bad, runs = flags(m, xbb, lo, hi)
        sbad, _ = flags(spread, sc, slo_, shi_)
        plots += [chart("X̄ (subgroup means)", name_of(table, ks[0]), m, xbb, lo, hi, bad, runs), chart(f"{sname} (subgroup {'SDs' if sname == 'S' else 'ranges'})", sname, spread, sc, slo_, shi_, sbad, [])]
        limits = [["X̄", g(xbb, 5), g(lo, 5), g(hi, 5)], [sname, g(sc, 5), g(slo_, 5), g(shi_, 5)]]
        name, n_out, mean_all = f"X̄ and {sname} (subgroups of {n})", len(bad) + len(sbad), xbb
        if n > 10 and kind == "xbar":
            checks.append((None, "Subgroups larger than 10 use the S chart instead of the R chart."))
    elif kind == "p":
        if len(ks) < 2:
            raise ValueError("A p chart needs two data sets: the number defective and the number inspected in each row.")
        d = [sum(r) for r in rows_of(table, ks[0])]
        nn = [sum(r) for r in rows_of(table, ks[1])]
        pairs = [(a, b) for a, b in zip(d, nn) if b > 0]
        if len(pairs) < 5 or any(a < 0 or a > b for a, b in pairs):
            raise ValueError("A p chart needs at least five rows with 0 ≤ defective ≤ inspected.")
        p = np.array([a / b for a, b in pairs])
        sizes = np.array([b for _, b in pairs], float)
        pbar = sum(a for a, _ in pairs) / sizes.sum()
        se = np.sqrt(pbar * (1 - pbar) / sizes)
        lo_i, hi_i = np.maximum(0, pbar - 3 * se), np.minimum(1, pbar + 3 * se)
        bad = [i for i in range(len(p)) if p[i] > hi_i[i] or p[i] < lo_i[i]]
        _, runs = flags(p, pbar, None, None)
        lo, hi = (float(lo_i[0]), float(hi_i[0])) if len(set(sizes)) == 1 else (None, None)
        def draw(ax):
            i = np.arange(1, len(p) + 1)
            ax.plot(i, p, "-o", color=COLORS[0], ms=3, lw=0.8)
            ax.step(i, hi_i, where="mid", color="#D55E00", lw=0.8, ls="--")
            ax.step(i, lo_i, where="mid", color="#D55E00", lw=0.8, ls="--")
            ax.axhline(pbar, color="#333333", lw=0.8)
            if bad:
                ax.plot(i[bad], p[bad], "o", color="#D55E00", ms=5)
            ax.set_xlabel("Sample")
            ax.set_ylabel("Proportion defective")
        plots.append(small_plot("p chart", draw, 120, 55))
        limits = [["p", g(pbar, 4), g(lo, 4) if lo is not None else "varies with n", g(hi, 4) if hi is not None else "varies with n"]]
        name, n_out = "p chart", len(bad)
    else:
        raise ValueError("Choose a chart: individuals, X̄ and R, X̄ and S, or p.")
    tabs = [{"title": "Control limits (3σ)", "columns": ["Chart", "Centre line", "Lower limit", "Upper limit"], "rows": limits}]
    cap = ""
    if sigma and (lsl is not None or usl is not None):
        rows = []
        if lsl is not None and usl is not None:
            rows.append(["Cp", g((usl - lsl) / (6 * sigma), 3)])
        parts = ([(usl - mean_all) / (3 * sigma)] if usl is not None else []) + ([(mean_all - lsl) / (3 * sigma)] if lsl is not None else [])
        cpk = min(parts)
        rows += [["Cpk", g(cpk, 3)], ["σ (within)", g(sigma, 4)]]
        tabs.append({"title": "Process capability", "columns": ["", "Value"], "rows": rows})
        cap = f" Cpk = {g(cpk, 3)} ({'capable' if cpk >= 1.33 else 'marginal' if cpk >= 1 else 'not capable'})."
    if runs:
        checks.append((False, f"{len(runs)} run{'s' if len(runs) > 1 else ''} of 8 points on one side of the centre line: the process mean may have shifted."))
    if n_out:
        state = f"{n_out} point{'s' if n_out != 1 else ''} beyond the limits"
    else:
        state = "within the limits, but with a run on one side" if runs else "in control"
    ans = f"{name}: {state}.{cap}"
    return result("Control chart", ans, [{"name": "Summary", "tables": tabs}], checks, plots=plots,
                  methods=f"A {name.lower()} chart was drawn with 3σ limits (σ estimated within subgroups), flagging points beyond the limits and runs of 8 on one side of the centre line, in Datum Plot (NumPy).",
                  code="import numpy as np\nmr = np.abs(np.diff(x)); sigma = mr.mean() / 1.128\nlimits = x.mean() - 3 * sigma, x.mean() + 3 * sigma")



# ---------- Quality › Assess a Process (K6, 0.5.7) ----------
def process(table, ks, o):
    """A process on one page: its control chart (individuals or subgroups, as the rows hold one value or several),
    capability within subgroups (Cp, Cpk) and overall (Pp, Ppk, Cpm with a target), the parts per million outside
    the specification (observed and expected), a capability histogram with both normal curves, a normal probability
    plot with the Anderson–Darling test, and how every number was found."""
    lsl, usl, target = (float(o[k]) if str(o.get(k, "")).strip() not in ("", "None") else None for k in ("lsl", "usl", "target"))
    if lsl is None and usl is None:
        raise ValueError("Type the specification limits (at least one of LSL and USL) to assess the process.")
    if lsl is not None and usl is not None and lsl >= usl:
        raise ValueError("The lower specification limit must be below the upper one.")
    groups = [r for r in rows_of(table, ks[0]) if r]
    sizes = sorted({len(r) for r in groups})
    x = np.array([v for r in groups for v in r], float)
    if len(x) < 10:
        raise ValueError("Assessing a process needs at least ten values in time order.")
    mean, s_all = float(x.mean()), float(np.std(x, ddof=1))
    how = []
    if sizes == [1]:
        mr = np.abs(np.diff(x))
        sigma = float(mr.mean()) / D2[2]
        how.append(["σ within", f"MR̄ / d₂ = {g(mr.mean(), 4)} / {D2[2]} = {g(sigma, 4)}", "the average moving range of neighbouring values"])
        lo, hi, centre, pts = mean - 3 * sigma, mean + 3 * sigma, mean, x
        chart_name, ylab = "Individuals", name_of(table, ks[0])
    else:
        n = sizes[0] if len(sizes) == 1 else None
        m = np.array([np.mean(r) for r in groups])
        if n and n <= 10:
            rr = np.array([max(r) - min(r) for r in groups])
            sigma = float(rr.mean()) / D2[n]
            how.append(["σ within", f"R̄ / d₂ = {g(rr.mean(), 4)} / {D2[n]} = {g(sigma, 4)}", f"the average range of subgroups of {n}"])
        else:
            sd = np.array([np.std(r, ddof=1) for r in groups if len(r) > 1])
            ns = np.array([len(r) for r in groups if len(r) > 1])
            sigma = float(math.sqrt(np.sum((ns - 1) * sd ** 2) / np.sum(ns - 1)))
            how.append(["σ within", f"pooled SD of the subgroups = {g(sigma, 4)}", "subgroups of " + (f"{n} (over 10)" if n else "different sizes")])
        nn = n or float(np.mean([len(r) for r in groups]))
        lo, hi, centre, pts = mean - 3 * sigma / math.sqrt(nn), mean + 3 * sigma / math.sqrt(nn), mean, m
        chart_name, ylab = f"X̄ (subgroup means{', n = ' + str(n) if n else ''})", name_of(table, ks[0])
    how.append(["σ overall", f"SD of all {len(x)} values = {g(s_all, 4)}", "includes any drift between subgroups"])
    bad, runs = flags(pts, centre, lo, hi)
    rows, ok = [], []
    def cap(name, val, formula):
        rows.append([name, g(val, 3), formula])
        return val
    tol = (usl - lsl) if lsl is not None and usl is not None else None
    if tol is not None:
        cap("Cp", tol / (6 * sigma), "(USL − LSL) / 6σ within")
        cap("Pp", tol / (6 * s_all), "(USL − LSL) / 6σ overall")
    sides = lambda s: ([(usl - mean) / (3 * s)] if usl is not None else []) + ([(mean - lsl) / (3 * s)] if lsl is not None else [])
    cpk = cap("Cpk", min(sides(sigma)), "the nearer limit's distance from the mean / 3σ within")
    ppk = cap("Ppk", min(sides(s_all)), "the same with σ overall")
    if target is not None and tol is not None:
        cap("Cpm", tol / (6 * math.sqrt(s_all ** 2 + (mean - target) ** 2)), "(USL − LSL) / 6√(σ² + (mean − target)²)")
    out_lo = int(np.sum(x < lsl)) if lsl is not None else 0
    out_hi = int(np.sum(x > usl)) if usl is not None else 0
    exp = lambda s: 1e6 * ((st.norm.cdf((lsl - mean) / s) if lsl is not None else 0) + (st.norm.sf((usl - mean) / s) if usl is not None else 0))
    ppm = [["Observed", g(1e6 * (out_lo + out_hi) / len(x), 4), f"{out_lo + out_hi} of {len(x)} values outside"], ["Expected (within)", g(exp(sigma), 4), "from the normal curve with σ within"],
           ["Expected (overall)", g(exp(s_all), 4), "from the normal curve with σ overall"]]
    ad = st.anderson(x, "norm")
    A2 = float(ad.statistic) * (1 + 0.75 / len(x) + 2.25 / len(x) ** 2)  # D'Agostino and Stephens' adjustment, for the P value
    p_ad = (1 - math.exp(-13.436 + 101.14 * A2 - 223.73 * A2 ** 2) if A2 < 0.2 else 1 - math.exp(-8.318 + 42.796 * A2 - 59.938 * A2 ** 2) if A2 < 0.34
            else math.exp(0.9177 - 4.279 * A2 - 1.38 * A2 ** 2) if A2 < 0.6 else math.exp(1.2937 - 5.709 * A2 + 0.0186 * A2 ** 2))
    p_ad = min(max(p_ad, 0.0), 1.0)
    how += [["Mean", g(mean, 5), f"of all {len(x)} values"], ["Normality (Anderson–Darling)", f"A² = {g(float(ad.statistic), 4)}, P = {g(p_ad, 3)}", "capability indices assume a normal process"]]
    lim = " and ".join(f"{n_} {g(v)}" for n_, v in (("LSL", lsl), ("USL", usl)) if v is not None)
    def hist(ax):
        ax.hist(x, bins="auto", density=True, color=COLORS[0], alpha=0.55, edgecolor="white")
        span = [v for v in (lsl, usl, x.min(), x.max()) if v is not None]
        xs = np.linspace(min(span) - 0.1 * (max(span) - min(span)), max(span) + 0.1 * (max(span) - min(span)), 300)
        ax.plot(xs, st.norm.pdf(xs, mean, sigma), color="#222222", lw=1.0, label="within")
        ax.plot(xs, st.norm.pdf(xs, mean, s_all), color="#D55E00", lw=1.0, ls="--", label="overall")
        for v, t_ in ((lsl, "LSL"), (usl, "USL"), (target, "Target")):
            if v is not None:
                ax.axvline(v, color="#C0392B" if t_ != "Target" else "#2E7D32", lw=1.0, ls=":")
                ax.text(v, ax.get_ylim()[1] * 0.98, t_, ha="center", va="top", fontsize=6, color="#C0392B" if t_ != "Target" else "#2E7D32")
        ax.legend(fontsize=6, frameon=False, loc="upper right")
        ax.set_xlabel(ylab)
        ax.set_yticks([])
    def prob(ax):
        (osm, osr), (slope, inter, _) = st.probplot(x, dist="norm")
        ax.plot(osr, osm, "o", ms=2.5, color=COLORS[0])
        ax.plot(slope * np.array(osm) + inter, osm, color="#222222", lw=0.8)
        ax.set_xlabel(ylab)
        ax.set_ylabel("Normal quantile")
    plots = [chart(chart_name, ylab, pts, centre, lo, hi, bad, runs), small_plot("Capability histogram", hist, 120, 60), small_plot("Normal probability plot", prob, 120, 60)]
    verdict = "capable" if cpk >= 1.33 else "marginally capable" if cpk >= 1.0 else "not capable"
    if bad:
        state = f"{len(bad)} point{'s' if len(bad) != 1 else ''} beyond the limits" + (" and a run on one side" if runs else "")
    else:
        state = "within the limits, with a run on one side" if runs else "in control"
    checks = [(not bad and not runs, f"The process is {state}: capability is only meaningful for a stable process." if bad or runs else "The process is in control (no point beyond the limits, no run of 8)."),
              (p_ad >= 0.05, f"Normality: Anderson–Darling P = {g(p_ad, 3)}" + (": the indices assume a normal process; treat them with care (or transform the data)." if p_ad < 0.05 else "."))]
    ans = f"The process is {state} and {verdict} (Cpk = {g(cpk, 3)}, Ppk = {g(ppk, 3)}; {lim}); about {g(exp(s_all), 3)} parts per million expected outside the specification."
    tabs = [{"name": "Process", "tables": [{"title": "Capability", "columns": ["Index", "Value", "How"], "rows": rows},
                                           {"title": "Parts per million outside the specification", "columns": ["", "PPM", ""], "rows": ppm},
                                           {"title": "How the numbers were found", "columns": ["", "Value", "Meaning"], "rows": how},
                                           {"title": "Control limits (3σ)", "columns": ["Chart", "Centre line", "Lower limit", "Upper limit"], "rows": [[chart_name, g(centre, 5), g(lo, 5), g(hi, 5)]]}]}]
    return result("Process assessment", ans, tabs, checks, plots=plots,
                  methods=f"The process was charted ({chart_name.lower()}, 3σ limits, σ within subgroups) and its capability assessed against {lim}: Cp and Cpk with σ within, Pp and Ppk with the overall SD; expected parts per million from the normal distribution; normality by the Anderson–Darling test (P after D'Agostino and Stephens). Datum Plot (NumPy, SciPy).",
                  code=f"import numpy as np\nfrom scipy import stats\nx = np.asarray(v, float)  # in time order\nlsl, usl = {lsl!r}, {usl!r}\ns = x.std(ddof=1)\nppk = min(d for d in ((usl - x.mean()) if usl is not None else None, (x.mean() - lsl) if lsl is not None else None) if d is not None) / (3 * s)\nprint('Ppk', ppk, stats.anderson(x, 'norm'))")


# ---------- design of experiments ----------
def doe(table, ks, o):
    """Effects of two-level factors (all variables but the last) on the response (the last variable)."""
    import pandas as pd
    import statsmodels.formula.api as smf
    from itertools import combinations
    ex = {tuple(e) for e in table.get("excluded", [])}
    spans = stats.set_columns(table)
    if len(spans) < 3:
        raise ValueError("A factorial design needs at least two factor columns and a response (the last column).")
    names = [s.get("title") or f"Variable {chr(65 + k)}" for k, s in enumerate(table["sets"])]
    rows = []
    for r in range(table["rows"]):
        v = [stats.value(table, r, c0, ex) for c0, _ in spans]
        if all(x is not None and math.isfinite(x) for x in v):
            rows.append(v)
    if len(rows) < 4:
        raise ValueError("A factorial design needs at least four runs with every factor and the response filled in.")
    V = np.array(rows, float)
    F, y = V[:, :-1], V[:, -1]
    coded = np.zeros_like(F)
    for j in range(F.shape[1]):
        lv = np.unique(F[:, j])
        lo, hi = lv.min(), lv.max()
        if lo == hi:
            raise ValueError(f"The factor “{names[j]}” has only one level.")
        mid = (lo + hi) / 2
        if not np.all(np.isclose(F[:, j], lo) | np.isclose(F[:, j], hi) | np.isclose(F[:, j], mid)):
            raise ValueError(f"The factor “{names[j]}” has more than two levels (and centre points); a two-level design is needed.")
        coded[:, j] = (F[:, j] - mid) / ((hi - lo) / 2)
    k = F.shape[1]
    letters = [f"X{j + 1}" for j in range(k)]
    df = pd.DataFrame(coded, columns=letters).assign(y=y)
    terms = letters + [f"{a}:{b}" for a, b in combinations(letters, 2)]
    while len(terms) + 1 > len(df):  # too few runs for every interaction: drop the last ones
        terms.pop()
    m = smf.ols("y ~ " + " + ".join(terms), data=df).fit()
    label = lambda t: " × ".join(names[letters.index(x)] for x in t.split(":"))
    eff = {t: 2 * float(m.params[t]) for t in terms}
    if m.df_resid >= 1:
        se = {t: 2 * float(m.bse[t]) for t in terms}
        p = {t: float(m.pvalues[t]) for t in terms}
        how, df_t = "t tests on the residual", m.df_resid
    else:  # Lenth's method for unreplicated designs
        a = np.abs(list(eff.values()))
        s0 = 1.5 * np.median(a)
        pse = 1.5 * np.median(a[a < 2.5 * s0]) if np.any(a < 2.5 * s0) else s0
        df_t = len(a) / 3
        se = {t: pse for t in terms}
        p = {t: 2 * float(st.t.sf(abs(eff[t]) / pse, df_t)) if pse > 0 else float("nan") for t in terms}
        how = "Lenth's pseudo standard error (no replicates)"
    order = sorted(terms, key=lambda t: -abs(eff[t] / se[t]) if se[t] > 0 else 0)
    # 0.7.6 (NIST e-Handbook 5.4.7.2): the regression coefficient too (half the effect, with half its SE), as most texts give it
    tab = [[label(t), g(eff[t], 4), g(eff[t] / 2, 5), g(se[t], 3), g(se[t] / 2, 4), g(eff[t] / se[t], 4) if se[t] > 0 else "", pv(p[t])] for t in order]
    crit = float(st.t.ppf(0.975, df_t))
    def pareto(ax):
        vals = [abs(eff[t] / se[t]) if se[t] > 0 else 0 for t in order][::-1]
        ax.barh(range(len(vals)), vals, color=[COLORS[0] if v > crit else "#B8C0CA" for v in vals])
        ax.set_yticks(range(len(vals)), [label(t) for t in order][::-1], fontsize=6)
        ax.axvline(crit, color="#D55E00", lw=0.8, ls="--")
        ax.set_xlabel("|Standardised effect|")
    def mains(ax):
        for j in range(k):
            lo_, hi_ = y[coded[:, j] < 0].mean(), y[coded[:, j] > 0].mean()
            ax.plot([j * 1.5, j * 1.5 + 1], [lo_, hi_], "-o", color=COLORS[j % 8], ms=3)
        ax.set_xticks([j * 1.5 + 0.5 for j in range(k)], names[:k], fontsize=6)
        ax.axhline(y.mean(), color="#B8C0CA", lw=0.6, ls=":")
        ax.set_ylabel(f"Mean {names[-1]}")
    plots = [small_plot("Pareto chart of the effects", pareto, 100, 60), small_plot("Main effects (low → high)", mains, 100, 55)]
    sig = [label(t) for t in order if p[t] < 0.05]
    ans = (f"Significant effects on {names[-1]}: " + ", ".join(sig) + "." if sig else f"No factor has a significant effect on {names[-1]} (P < 0.05).") + f" Largest: {label(order[0])} (effect {g(eff[order[0]], 4)})."
    return result("Factorial design", ans, [{"name": "Summary", "tables": [{"title": f"Effects (high − low), by size ({how})", "columns": ["Term", "Effect", "Coefficient", "SE of effect", "SE of coefficient", "t", "P value"], "rows": tab},
                                                                        {"title": "Model", "columns": ["", "Value"], "rows": [["Runs", str(len(y))], ["Factors", str(k)], ["Intercept", g(float(m.params["Intercept"]), 6)],
                                                                                                                              ["R²", g(m.rsquared, 4) if m.df_resid >= 1 else "saturated"]]
                                                                         + ([["Adjusted R²", g(m.rsquared_adj, 4)], ["Residual SD", g(math.sqrt(m.mse_resid), 5)], ["Residual df", g(m.df_resid)]] if m.df_resid >= 1 else [])}]}],
                  [(None, f"Factors coded −1 (low) and +1 (high); {len(terms) - k} two-factor interactions in the model.")], plots=plots,
                  methods=f"A two-level factorial design ({k} factors, {len(y)} runs) was analysed with main effects and two-factor interactions; effects were tested by {how}, in Datum Plot (statsmodels).",
                  code="import statsmodels.formula.api as smf\nm = smf.ols('y ~ (X1 + X2 + X3) ** 2', data=df).fit()\nprint(2 * m.params)")
