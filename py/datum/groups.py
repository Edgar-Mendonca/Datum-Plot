"""Comparing groups (column tables, or the data sets of any table): t-tests, nonparametric tests,
one-way ANOVA with multiple comparisons and effect sizes, correlation, and power. Every function
has the analysis signature (table, ks, options) and returns analysis.result(...)."""
import functools
import math
from itertools import combinations

import numpy as np
from scipy import stats as st

from . import stats
from .analysis import ALPHA, COLORS, g, name_of, num_text, pv, result, small_plot, stars, values

Z95 = 1.959963984540054  # the normal 97.5 % point, as R qnorm(0.975)


# ---------- data ----------
def column(table, k):
    """The values of data set k by row (the mean of its sub-columns), None where empty: for paired tests."""
    c0, w = stats.set_columns(table)[k]
    w = w if table["sets"][k]["entry"] == "rep" else 1
    ex = {tuple(e) for e in table.get("excluded", [])}
    out = []
    for r in range(table["rows"]):
        v = [x for x in (stats.value(table, r, c, ex) for c in range(c0, c0 + w)) if x is not None and math.isfinite(x)]
        out.append(float(np.mean(v)) if v else None)
    return out


def summary(table, k):
    """(values or None, n, mean, sd): from the values, or from an entered mean with SD/SEM and N (its first row)."""
    s = table["sets"][k]
    if s["entry"] == "rep":
        v = np.array([a for a, _ in values(table, k)], float)
        return v, len(v), float(v.mean()) if len(v) else float("nan"), float(v.std(ddof=1)) if len(v) > 1 else float("nan")
    c0 = stats.set_columns(table)[k][0]
    ex = {tuple(e) for e in table.get("excluded", [])}
    for r in range(table["rows"]):
        d = stats.from_summary(stats.value(table, r, c0, ex), stats.value(table, r, c0 + 1, ex), stats.value(table, r, c0 + 2, ex), s["entry"], stats.where_(table, s, r))
        if d:
            return None, d["n"], d["mean"], d["sd"]
    return None, 0, float("nan"), float("nan")


def cells(table):
    """A grouped table: the rows that hold data as [(row, label)], and {(set, row): [values]}."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    cv, rows = {}, []
    titles = table.get("rowTitles") or []
    for k, (c0, w) in enumerate(stats.set_columns(table)):
        w = w if table["sets"][k]["entry"] == "rep" else 1
        for r in range(table["rows"]):
            v = [x for x in (stats.value(table, r, c, ex) for c in range(c0, c0 + w)) if x is not None and math.isfinite(x)]
            if v:
                cv[(k, r)] = v
    for r in range(table["rows"]):
        if any((k, r) in cv for k in range(len(table["sets"]))):
            rows.append((r, (titles[r] if r < len(titles) else "") or f"Row {r + 1}"))
    return rows, cv


def pairs_of(table, a, b):
    """Rows where both data sets have a value: (x, y) arrays."""
    x, y = column(table, a), column(table, b)
    keep = [(u, v) for u, v in zip(x, y) if u is not None and v is not None]
    return np.array([u for u, _ in keep], float), np.array([v for _, v in keep], float)


def p_text(p):
    t = pv(p)
    return f"P {t}" if t.startswith("<") else f"P = {t}"


def ci_text(lo, hi):
    return f"{g(lo)} to {g(hi)}"


def need(raw, n, what):
    if raw is None:
        raise ValueError(f"{what} needs the individual values; enter them as replicates, not as mean, SD and N.")
    if n < 2:
        raise ValueError(f"{what} needs at least two values in each group.")


def adjust(ps, method):
    """Multiplicity-adjusted P values (Bonferroni, Šidák, Holm-Šidák, Holm or none)."""
    from statsmodels.stats.multitest import multipletests
    if method in ("none", "lsd") or not ps:
        return list(ps)
    m = {"bonferroni": "bonferroni", "sidak": "sidak", "holm": "holm-sidak", "holm-b": "holm", "fdr": "fdr_bh"}[method]
    return list(multipletests(ps, method=m)[1])


def effect_rows(a, b, paired=False):
    """Mean difference, Cohen's d and Hedges' g with approximate 95 % CIs."""
    if paired:
        d = b - a
        n = len(d)
        dz = d.mean() / d.std(ddof=1) if d.std(ddof=1) > 0 else float("nan")
        se = math.sqrt(1 / n + dz * dz / (2 * n))
        return [["Cohen's dz (paired)", g(dz, 4), ci_text(dz - Z95 * se, dz + Z95 * se)]]
    n1, n2 = len(a), len(b)
    sp = math.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    d = (b.mean() - a.mean()) / sp if sp > 0 else float("nan")
    se = math.sqrt((n1 + n2) / (n1 * n2) + d * d / (2 * (n1 + n2)))
    J = 1 - 3 / (4 * (n1 + n2) - 9)
    return [["Cohen's d", g(d, 4), ci_text(d - Z95 * se, d + Z95 * se)], ["Hedges' g", g(J * d, 4), ci_text(J * (d - Z95 * se), J * (d + Z95 * se))]]


def size_word(d):
    d = abs(d)
    return "negligible" if d < 0.2 else "small" if d < 0.5 else "medium" if d < 0.8 else "large"


def dot_plot(title, groups, names):
    """A small scatter plot of the groups for the results sheet."""
    def draw(ax):
        for i, v in enumerate(groups):
            if v is None or not len(v):
                continue
            jit = (np.arange(len(v)) % 7 - 3) * 0.04
            ax.plot(i + jit, v, "o", ms=3.2, color=COLORS[i % 8], alpha=0.85)
            ax.hlines(np.mean(v), i - 0.25, i + 0.25, color="#3A4655", lw=1.2)
        ax.set_xticks(range(len(groups)), [n[:12] for n in names], fontsize=7)
    return small_plot(title, draw)


def forest(title, rows):
    """A forest plot: one row per comparison, its estimate and 95 % CI, and a line at zero (D10)."""
    def draw(ax):
        for i, (lab, d, lo, hi) in enumerate(rows[::-1]):
            ax.plot([lo, hi], [i, i], color=COLORS[0], lw=1.4)
            ax.plot(d, i, "s", color=COLORS[0], ms=4.5)
        ax.axvline(0, color="#8D9AAB", lw=0.8, ls="--")
        ax.set_yticks(range(len(rows)), [r[0][:28] for r in rows[::-1]], fontsize=7)
        ax.set_xlabel("Difference")
    return small_plot(title, draw, 95, 18 + 9 * len(rows))


# ---------- t-tests and effect sizes (B4, B8) ----------
def bayes_of(o):
    """0.4.4 (B37): (wanted?, width name, t-test scale, ANOVA scale) from the options."""
    from .bayes import WIDTH
    w = o.get("prior") if o.get("prior") in WIDTH else "medium"
    return bool(o.get("bayes")), w, *WIDTH[w]


BAYES_METHODS = (" Bayes factors used the default priors (JZS: a Cauchy prior on the effect size, Rouder et al. 2009 and 2012; "
                 "a uniform prior on ρ, Ly et al. 2016).")


def ttest(table, ks, o):
    test, alpha = o.get("test", "unpaired"), float(o.get("alpha", ALPHA))
    want_bf, width, r_t, _ = bayes_of(o)
    from . import bayes
    rows, checks, brackets = [], [], []
    if test == "one":
        mu = float(o.get("mu", 0) or 0)
        out = []
        for k in ks:
            v, n, m, sd = summary(table, k)
            if v is None:
                t = (m - mu) / (sd / math.sqrt(n)) if n > 1 and sd > 0 else float("nan")
                p, df = 2 * st.t.sf(abs(t), n - 1), n - 1
            else:
                need(v, n, "A one-sample t-test")
                r = st.ttest_1samp(v, mu)
                t, p, df = float(r.statistic), float(r.pvalue), n - 1
            h = st.t.ppf(0.975, df) * sd / math.sqrt(n)
            out.append([name_of(table, k), g(m), ci_text(m - h, m + h), g(t, 4), g(df), p_text(p), stars(p)] + ([bayes.text(bf := bayes.t_bf(t, n, df, r_t)), bayes.words(bf)] if want_bf else []))
            rows.append(f"{name_of(table, k)}: mean {g(m, 4)} differs from {g(mu)} ({p_text(p)})." if p < alpha else f"{name_of(table, k)}: no evidence the mean differs from {g(mu)} ({p_text(p)}).")
        tab = {"title": f"One-sample t-test against {g(mu)}", "columns": ["Data set", "Mean", "95% CI of mean", "t", "df", "P value", "Summary"] + (["Bayes factor BF₁₀", "Evidence"] if want_bf else []), "rows": out}
        return result("One-sample t-test", " ".join(rows), [{"name": "Summary", "tables": [tab]}], checks,
                      methods=f"Each mean was compared with {g(mu)} by a two-tailed one-sample t-test (α = {alpha:g}) in Datum Plot (SciPy)." + (BAYES_METHODS + f" Prior width: {width}." if want_bf else ""),
                      code=f"from scipy import stats\nprint(stats.ttest_1samp(v, {mu}))")
    if len(ks) < 2:
        raise ValueError("Choose two data sets to compare.")
    if len(ks) > 2:
        checks.append((None, f"Only the first two data sets ({name_of(table, ks[0])} and {name_of(table, ks[1])}) are compared; use one-way ANOVA for three or more."))
    a_, b_ = ks[0], ks[1]
    na, nb = name_of(table, a_), name_of(table, b_)
    va, n1, m1, s1 = summary(table, a_)
    vb, n2, m2, s2 = summary(table, b_)
    eff, plots = [], []
    if test in ("paired", "ratio"):
        x, y = pairs_of(table, a_, b_)
        if test == "ratio":
            if np.any(x <= 0) or np.any(y <= 0):
                raise ValueError("A ratio t-test needs positive values.")
            x, y = np.log(x), np.log(y)
        n = len(x)
        if n < 2:
            raise ValueError("A paired test needs at least two rows with values in both data sets.")
        r = st.ttest_rel(y, x)
        d = y - x
        df = n - 1
        h = st.t.ppf(0.975, df) * d.std(ddof=1) / math.sqrt(n)
        t, p = float(r.statistic), float(r.pvalue)
        if test == "ratio":
            what, diff, ci = "Geometric mean of ratios", g(math.exp(d.mean()), 4), ci_text(math.exp(d.mean() - h), math.exp(d.mean() + h))
        else:
            what, diff, ci = "Mean of differences", g(d.mean()), ci_text(d.mean() - h, d.mean() + h)
        rc = float(np.corrcoef(x, y)[0, 1]) if n > 2 else float("nan")
        rows = [["Test", "Ratio paired t-test" if test == "ratio" else "Paired t-test"], ["t, df", f"t = {g(t, 4)}, df = {df}"], ["P value (two-tailed)", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"],
                [f"{what} ({nb} − {na})" if test != "ratio" else f"{what} ({nb} / {na})", diff], ["95% CI", ci], ["Number of pairs", g(n)], ["Correlation of the pairs (r)", g(rc, 4)]]
        eff = effect_rows(x, y, paired=True)
        bf = bayes.t_bf(t, n, df, r_t) if want_bf else None
        sw = st.shapiro(d) if n >= 3 else None
        if sw is not None:
            checks.append((sw.pvalue > alpha, f"The differences {'look' if sw.pvalue > alpha else 'do not look'} normally distributed (Shapiro-Wilk {p_text(sw.pvalue)}).{' Consider the Wilcoxon test.' if sw.pvalue <= alpha else ''}"))
        if n > 2 and rc < 0.2:
            checks.append((None, "The pairs are hardly correlated, so pairing gains little; check that the rows really match."))
        plots.append(small_plot("Before and after", lambda ax: ([ax.plot([0, 1], [u, v], "-o", ms=3, color="#8D9AAB", lw=0.8) for u, v in zip(*pairs_of(table, a_, b_))], ax.set_xticks([0, 1], [na[:12], nb[:12]]))))
        ans = f"{'The ratio' if test == 'ratio' else 'The mean difference'} {nb} vs {na} is {diff} (95% CI {ci}); {'significant' if p < alpha else 'not significant'}, {p_text(p)}."
        methods = f"{na} and {nb} were compared by a two-tailed {'ratio ' if test == 'ratio' else ''}paired t-test (α = {alpha:g}) in Datum Plot (SciPy)."
        code = "from scipy import stats\nprint(stats.ttest_rel(after, before))"
    else:
        welch = bool(o.get("welch", True))
        if va is not None and vb is not None:
            need(va, n1, "A t-test"); need(vb, n2, "A t-test")
        r = st.ttest_ind_from_stats(m2, s2, n2, m1, s1, n1, equal_var=not welch)
        t, p = float(r.statistic), float(r.pvalue)
        if welch:
            v1, v2 = s1 * s1 / n1, s2 * s2 / n2
            df = (v1 + v2) ** 2 / (v1 * v1 / (n1 - 1) + v2 * v2 / (n2 - 1))
            se = math.sqrt(v1 + v2)
        else:
            df = n1 + n2 - 2
            se = math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / df * (1 / n1 + 1 / n2))
        h = st.t.ppf(0.975, df) * se
        diff = m2 - m1
        bf = None
        if want_bf:  # the JZS Bayes factor assumes equal SDs: it uses Student's t
            sp = math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / (n1 + n2 - 2))
            bf = bayes.t_bf(diff / (sp * math.sqrt(1 / n1 + 1 / n2)) if sp > 0 else float("nan"), n1 * n2 / (n1 + n2), n1 + n2 - 2, r_t)
        rows = [["Test", "Welch's t-test (unequal SDs)" if welch else "Student's t-test (equal SDs)"], ["t, df", num_text(f"t = {g(t, 4)}, df = {g(df, 4)}", t)], ["P value (two-tailed)", pv(p)],
                ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"], [f"Mean of {na}", g(m1)], [f"Mean of {nb}", g(m2)], [f"Difference ({nb} − {na})", g(diff)], ["95% CI of the difference", ci_text(diff - h, diff + h)],
                ["SD of each", f"{g(s1)}, {g(s2)}"], ["n of each", f"{n1}, {n2}"]]
        if s2 > 0 and n1 > 1 and n2 > 1:  # 0.7.3 (NIST e-Handbook 1.3.5.9): the F test of equal variances, first over second (as R's var.test)
            F = s1 * s1 / (s2 * s2)
            pf = float(2 * min(st.f.cdf(F, n1 - 1, n2 - 1), st.f.sf(F, n1 - 1, n2 - 1)))
            rows.append(["F test (equal SDs?)", num_text(f"F = {g(F, 4)}, DFn = {n1 - 1}, DFd = {n2 - 1}, {p_text(pf)}", F)])
        if va is not None and vb is not None:
            eff = effect_rows(va, vb)
            f = st.levene(va, vb, center="median")
            if not welch and f.pvalue < alpha:
                checks.append((False, f"The SDs differ (Brown-Forsythe {p_text(f.pvalue)}); Welch's t-test is safer."))
            for v, nm in ((va, na), (vb, nb)):
                if len(v) >= 3:
                    sw = st.shapiro(v)
                    checks.append((sw.pvalue > alpha, f"{nm} {'looks' if sw.pvalue > alpha else 'does not look'} normally distributed (Shapiro-Wilk {p_text(sw.pvalue)})."))
            plots.append(dot_plot("The two groups", [va, vb], [na, nb]))
        else:
            checks.append((None, "Calculated from the entered means, SDs and Ns."))
        brackets.append([a_, b_, p])
        ans = f"{nb} − {na} = {g(diff, 4)} (95% CI {g(diff - h, 4)} to {g(diff + h, 4)}); {'significant' if p < alpha else 'not significant'}, {p_text(p)}."
        methods = f"{na} and {nb} were compared by a two-tailed {'Welch' if welch else 'Student'} unpaired t-test (α = {alpha:g}) in Datum Plot (SciPy)."
        code = f"from scipy import stats\nprint(stats.ttest_ind(b, a, equal_var={not welch}))"
    if eff:
        d = float(eff[0][1]) if eff[0][1] not in ("—",) else float("nan")
        rows.append(["Effect size", f"{eff[0][0]} = {eff[0][1]} ({size_word(d)})" if math.isfinite(d) else "—"])
    if bf is not None:
        if math.isnan(bf):
            checks.append((None, bayes.NOTE))
        rows += bayes.rows(bf, width)
        ans += f" Bayes factor BF₁₀ = {bayes.text(bf)}: {bayes.words(bf)}."
        methods += BAYES_METHODS + f" Prior width: {width}."
    tabs = [{"name": "Summary", "tables": [{"title": f"{na} vs {nb}", "columns": ["", "Value"], "rows": rows}]}]
    if eff:
        tabs.append({"name": "Effect size", "tables": [{"title": "Effect sizes (95% CI)", "columns": ["", "Value", "95% CI"], "rows": eff}]})
    return result("t-test", ans, tabs, checks, methods=methods, code=code, plots=plots, brackets=brackets if test == "unpaired" else [[a_, b_, p]],
                  legend="Bars show mean and SD; stars: * P < 0.05, ** P < 0.01, *** P < 0.001.")


# ---------- exact or approximate P values of rank tests (0.4.35, the full check against R) ----------
def ties_in(*vs):
    v = np.concatenate([np.asarray(x, float) for x in vs])
    return len(np.unique(v)) < len(v)


def mw_p(a, b, how="exact"):
    """Mann-Whitney U (of b) and two-tailed P: exact when both groups have fewer than 50 values and there are no
    ties (as R's wilcox.test), otherwise the normal approximation with continuity correction."""
    exact = how == "exact" and len(a) < 50 and len(b) < 50 and not ties_in(a, b)
    r = st.mannwhitneyu(b, a, alternative="two-sided", method="exact" if exact else "asymptotic")
    return float(r.statistic), float(r.pvalue), exact


def ks_p(a, b, how="exact"):
    """Two-sample Kolmogorov-Smirnov D and P: exact, also with ties (counting the orderings that keep the
    distributions within D at every change of value, as R ≥ 4.2), when m·n < 10 000; otherwise asymptotic."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m, n = len(a), len(b)
    D = float(st.ks_2samp(a, b).statistic)
    if how != "exact" or m * n >= 10000:
        return D, float(st.ks_2samp(a, b, method="asymp").pvalue), False
    z = np.sort(np.concatenate([a, b]))
    dmn = round(D * m * n)
    edge = [k == m + n or z[k - 1] != z[k] for k in range(m + n + 1)]  # a boundary after k values
    row = [1] + [0] * n
    for j in range(1, n + 1):
        row[j] = row[j - 1] if (not edge[j] or j * m < dmn) else 0
    for i in range(1, m + 1):
        row[0] = row[0] if (not edge[i] or i * n < dmn) else 0
        for j in range(1, n + 1):
            row[j] = row[j] + row[j - 1] if (not edge[i + j] or abs(i * n - j * m) < dmn) else 0
    return D, max(0.0, min(1.0, 1 - row[n] / math.comb(m + n, m))), True


def kendall_p(x, y, how="exact"):
    """Kendall's τ and P: exact for fewer than 50 pairs without ties (as R's cor.test), otherwise the normal
    approximation with the variance corrected for ties."""
    exact = how == "exact" and len(x) < 50 and not ties_in(x) and not ties_in(y)
    r = st.kendalltau(x, y, method="exact" if exact else "asymptotic")
    return float(r.statistic), float(r.pvalue), exact


# ---------- nonparametric tests (B5) ----------
def brown_forsythe(groups):
    """0.4.27: the Brown-Forsythe (1974) ANOVA for unequal SDs, as R's and most programs report it: F* with k − 1 and
    Satterthwaite's denominator df. (Mehrotra's 1997 variant, which also corrects the numerator df, is "bfm".)"""
    n = np.array([len(x) for x in groups], float)
    m = np.array([np.mean(x) for x in groups])
    v = np.array([np.var(x, ddof=1) for x in groups])
    N, gm = n.sum(), float(np.concatenate(groups).mean())
    w = (1 - n / N) * v
    F = float((n * (m - gm) ** 2).sum() / w.sum())
    c = w / w.sum()
    return F, float(len(groups) - 1), float(1 / (c ** 2 / (n - 1)).sum())


def dunn(groups, method="bonferroni"):
    """Dunn's test after Kruskal-Wallis: [(i, j, mean rank difference, z, adjusted P)]."""
    allv = np.concatenate(groups)
    ranks = st.rankdata(allv)
    N = len(allv)
    _, t = np.unique(allv, return_counts=True)
    tie = np.sum(t ** 3 - t) / (12 * (N - 1))
    idx = np.cumsum([0] + [len(x) for x in groups])
    mr = [ranks[idx[i]:idx[i + 1]].mean() for i in range(len(groups))]
    out = []
    for i, j in combinations(range(len(groups)), 2):
        se = math.sqrt((N * (N + 1) / 12 - tie) * (1 / len(groups[i]) + 1 / len(groups[j])))
        z = (mr[i] - mr[j]) / se  # 0.4.27: "A vs B" is A − B, as in the other comparisons
        out.append([i, j, mr[i] - mr[j], z, 2 * st.norm.sf(abs(z))])
    adj = adjust([x[4] for x in out], method)
    return [x[:4] + [min(1.0, a)] for x, a in zip(out, adj)]


def nonparam(table, ks, o):
    test, alpha, how = o.get("test", "mw"), float(o.get("alpha", ALPHA)), o.get("exactp", "exact")
    used = None
    names = [name_of(table, k) for k in ks]
    vals = []
    for k in ks:
        v, n, *_ = summary(table, k)
        need(v, n, "A nonparametric test")
        vals.append(v)
    checks, tabs, brackets, plots = [], [], [], [dot_plot("The groups", vals, names)]
    meds = [["Median", *[g(np.median(v)) for v in vals]], ["Number of values", *[g(len(v)) for v in vals]]]
    tabs.append({"title": "Medians", "columns": ["", *names], "rows": meds})
    if test in ("mw", "ks", "wilcoxon"):
        if len(ks) < 2:
            raise ValueError("Choose two data sets to compare.")
        a, b = vals[0], vals[1]
        if test == "mw":
            U, p, used = mw_p(a, b, how)
            hl = float(np.median(np.subtract.outer(b, a)))
            rows = [["Test", "Mann-Whitney U"], ["U", g(U)], [f"P value (two-tailed, {'exact' if used else 'normal approximation'})", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"],
                    [f"Hodges-Lehmann difference ({names[1]} − {names[0]})", g(hl)]]
            what = f"the distributions of {names[0]} and {names[1]}"
        elif test == "ks":
            D, p, used = ks_p(a, b, how)  # 0.4.35: exact also with ties (SciPy's exact P assumes none)
            rows = [["Test", "Kolmogorov-Smirnov (two samples)"], ["D", g(D, 4)], [f"P value ({'exact' if used else 'asymptotic'})", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"]]
            what = f"the cumulative distributions of {names[0]} and {names[1]}"
        else:
            x, y = pairs_of(table, ks[0], ks[1])
            if len(x) < 2:
                raise ValueError("The Wilcoxon test needs at least two rows with values in both data sets.")
            d = y - x
            exact = how == "exact" and len(np.unique(np.abs(d))) == len(d) and np.all(d != 0) and len(d) < 50  # as R: exact below 50 pairs without ties or zeros
            r = st.wilcoxon(y, x, correction=True, method="exact" if exact else "approx")
            used = exact
            nz = d[d != 0]
            wplus = float(st.rankdata(np.abs(nz))[nz > 0].sum())  # 0.4.35: SciPy's statistic is the smaller sum, not the positive one
            rows = [["Test", "Wilcoxon matched-pairs signed rank"], [f"W (sum of positive ranks of {names[1]} − {names[0]})", g(wplus)], [f"P value (two-tailed, {'exact' if exact else 'normal approximation'})", pv(r.pvalue)],
                    ["Significant?", f"{'Yes' if r.pvalue < alpha else 'No'} ({stars(r.pvalue)})"], ["Median of differences", g(np.median(y - x))], ["Number of pairs", g(len(x))]]
            p, what = float(r.pvalue), f"the paired values of {names[0]} and {names[1]}"
        brackets.append([ks[0], ks[1], p])
        tabs.insert(0, {"title": f"{names[0]} vs {names[1]}", "columns": ["", "Value"], "rows": rows})
        ans = f"{'There is' if p < alpha else 'No'} evidence that {what} differ ({p_text(p)})."
        meth = {"mw": "a two-tailed Mann-Whitney test", "ks": "a two-sample Kolmogorov-Smirnov test", "wilcoxon": "a two-tailed Wilcoxon matched-pairs signed rank test"}[test] + (" (exact P)" if used else " (P from the " + ("asymptotic distribution)" if test == "ks" else "normal approximation)"))
    else:
        if len(ks) < 2:
            raise ValueError("Choose at least two data sets.")
        if test == "friedman":
            cols = [column(table, k) for k in ks]
            rowsv = [[c[r] for c in cols] for r in range(table["rows"]) if all(c[r] is not None for c in cols)]
            if len(rowsv) < 2 or len(ks) < 3:
                raise ValueError("Friedman's test needs three or more data sets and two or more complete rows.")
            m = np.array(rowsv)
            r = st.friedmanchisquare(*m.T)
            p = float(r.pvalue)
            rows = [["Test", "Friedman (repeated measures)"], ["Friedman statistic", g(float(r.statistic), 4)], ["P value", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"], ["Number of rows (subjects)", g(len(m))]]
            meth = "Friedman's test"
        else:
            r = st.kruskal(*vals)
            p = float(r.pvalue)
            rows = [["Test", "Kruskal-Wallis"], ["Kruskal-Wallis H", g(float(r.statistic), 4)], ["Degrees of freedom", g(len(vals) - 1)], ["P value", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"]]
            meth = "the Kruskal-Wallis test followed by Dunn's multiple comparisons (Bonferroni-adjusted)"
            dn = dunn(vals)
            tabs.append({"title": "Dunn's multiple comparisons", "columns": ["Comparison", "Mean rank difference", "z", "Adjusted P", "Summary"],
                         "rows": [[f"{names[i]} vs {names[j]}", g(d), g(z, 4), pv(q), stars(q)] for i, j, d, z, q in dn]})
            brackets += [[ks[i], ks[j], q] for i, j, _, _, q in dn]
        tabs.insert(0, {"title": "Test", "columns": ["", "Value"], "rows": rows})
        ans = f"{'The groups differ' if p < alpha else 'No evidence the groups differ'} ({p_text(p)})."
    return result("Nonparametric test", ans, [{"name": "Summary", "tables": tabs}], checks, plots=plots, brackets=brackets,
                  methods=f"Groups were compared with {meth} (α = {alpha:g}) in Datum Plot (SciPy).", code="from scipy import stats\nprint(stats.mannwhitneyu(b, a), stats.kruskal(a, b, c))",
                  legend="Lines show medians; stars: * P < 0.05, ** P < 0.01, *** P < 0.001.")


# ---------- one-way ANOVA, multiple comparisons, effect sizes (B6, B7, B8) ----------
def anova(table, ks, o):
    kind, post, alpha = o.get("anova", "ordinary"), o.get("posthoc", "tukey"), float(o.get("alpha", ALPHA))
    vs = o.get("vs") or ("control" if post == "dunnett" else "all")
    if (post == "tukey" and vs != "all") or (post == "dunnett" and vs != "control"):  # 0.4.20: each test for its own design
        post = "holm"
    want_bf, width, _, r_a = bayes_of(o)
    if len(ks) < 2:
        raise ValueError("Choose at least two data sets.")
    names = [name_of(table, k) for k in ks]
    sm_ = [summary(table, k) for k in ks]
    raw = all(s[0] is not None for s in sm_)
    if kind == "rm" and not raw:
        raise ValueError("Repeated measures ANOVA needs the individual values.")
    n = np.array([s[1] for s in sm_], float)
    m = np.array([s[2] for s in sm_], float)
    sd = np.array([s[3] for s in sm_], float)
    if np.any(n < 2):
        raise ValueError("Every group needs at least two values.")
    checks, plots, tabs, brackets = [], [], [], []
    N, kk = n.sum(), len(ks)
    mc = m
    if raw and len(sm_[0][0]):  # 0.7.0 (NIST SmLs07–09): values far from zero lose their last digits when summed: work about one of them
        ref = float(sm_[0][0][0])
        dev = [np.asarray(s[0], float) - ref for s in sm_]
        mc, sd = np.array([d.mean() for d in dev]), np.array([d.std(ddof=1) for d in dev])
        m = mc + ref
    grand = float((n * mc).sum() / N)
    ssb = float((n * (mc - grand) ** 2).sum())
    ssw = float(((n - 1) * sd ** 2).sum())
    if kind == "rm":
        cols = [column(table, k) for k in ks]
        M = np.array([[c[r] for c in cols] for r in range(table["rows"]) if all(c[r] is not None for c in cols)])
        s_, nr = M.shape[0], M.shape[0]
        if s_ < 2:
            raise ValueError("Repeated measures ANOVA needs two or more complete rows (subjects).")
        gm = M.mean()
        fitted = M.mean(1, keepdims=True) + M.mean(0, keepdims=True) - gm  # subject + treatment (0.4.22: residual plots)
        rmres = (fitted.ravel(), (M - fitted).ravel())
        ss_t = float(((M.mean(0) - gm) ** 2).sum() * nr)
        ss_s = float(((M.mean(1) - gm) ** 2).sum() * kk)
        ss_e = float(((M - gm) ** 2).sum()) - ss_t - ss_s
        df1, df2 = kk - 1, (kk - 1) * (nr - 1)
        F = (ss_t / df1) / (ss_e / df2) if ss_e > 0 else float("inf")
        # Geisser-Greenhouse epsilon from the covariance of the treatments.
        S = np.cov(M.T)
        C = np.eye(kk) - 1 / kk
        D = C @ S @ C
        eps = min(1.0, float(np.trace(D) ** 2 / ((kk - 1) * np.sum(D * D)))) if np.sum(D * D) > 0 else 1.0
        p = float(st.f.sf(F, df1 * eps, df2 * eps))
        rows = [["Test", "Repeated measures one-way ANOVA (Geisser-Greenhouse corrected)"], ["F", g(F, 4)], ["DFn, DFd", f"{g(df1 * eps, 4)}, {g(df2 * eps, 4)}"], ["Geisser-Greenhouse ε", g(eps, 4)], ["P value", pv(p)],
                ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"], ["Number of subjects", g(nr)]]
        ss_tot = ss_t + ss_s + ss_e
        tabs.append({"title": "ANOVA table", "columns": ["Source", "SS", "DF", "MS", "F", "P"], "rows": [["Treatment (between columns)", g(ss_t), g(df1), g(ss_t / df1), g(F, 4), pv(p)],
                     ["Subjects (rows)", g(ss_s), g(nr - 1), g(ss_s / (nr - 1)), "", ""], ["Residual", g(ss_e), g(df2), g(ss_e / df2), "", ""], ["Total", g(ss_tot), g(kk * nr - 1), "", "", ""]]})
        eta = ss_t / (ss_t + ss_e) if ss_t + ss_e > 0 else float("nan")
        mse, dfe = ss_e / df2, df2
        meth = "repeated measures one-way ANOVA with the Geisser-Greenhouse correction"
    else:
        df1, df2 = kk - 1, N - kk
        if kind in ("welch", "bf", "bfm") and raw:
            if kind == "bf":
                F, d1, d2 = brown_forsythe([s[0] for s in sm_])
                p = float(st.f.sf(F, d1, d2))
            else:
                # Welch's ANOVA, or (0.4.27) Brown-Forsythe with Mehrotra's (1997) corrected numerator df
                from statsmodels.stats.oneway import anova_oneway
                r = anova_oneway([s[0] for s in sm_], use_var="unequal" if kind == "welch" else "bf", welch_correction=True)
                F, p = float(r.statistic), float(r.pvalue)
                d1, d2 = (float(x) for x in r.df)
            if not (math.isfinite(F) and math.isfinite(p)):  # 0.4.35 (step 3): a group without spread; R gives NaN too
                raise ValueError(f"{'Welch' if kind == 'welch' else 'Brown-Forsythe'} ANOVA needs some spread in every group: "
                                 + ", ".join(n for n, s_ in zip(names, sm_) if np.std(s_[0]) == 0) + " has the same value throughout. Use ordinary ANOVA, or check the data.")
            meth = {"welch": "Welch's ANOVA", "bf": "Brown-Forsythe ANOVA", "bfm": "Brown-Forsythe ANOVA with Mehrotra's correction"}[kind]
            rows = [["Test", meth], ["F" if kind == "welch" else "F*", g(F, 4)], ["DFn, DFd", f"{g(d1, 4)}, {g(d2, 4)}"], ["P value", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"]]
        else:
            F = (ssb / df1) / (ssw / df2)
            p = float(st.f.sf(F, df1, df2))
            rows = [["Test", "Ordinary one-way ANOVA"], ["F", g(F, 4)], ["DFn, DFd", f"{g(df1)}, {g(df2)}"], ["P value", pv(p)], ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"]]
            meth = "ordinary one-way ANOVA"
        tabs.append({"title": "ANOVA table", "columns": ["Source", "SS", "DF", "MS", "F", "P"], "rows": [["Treatment (between columns)", g(ssb), g(df1), g(ssb / df1), g((ssb / df1) / (ssw / df2), 4), pv(float(st.f.sf((ssb / df1) / (ssw / df2), df1, df2)))],
                     ["Residual (within columns)", g(ssw), g(df2), g(ssw / df2), "", ""], ["Total", g(ssb + ssw), g(N - 1), "", "", ""]]})
        eta = ssb / (ssb + ssw)
        mse, dfe = ssw / df2, df2
        if raw:
            bf, bart = st.levene(*[s[0] for s in sm_], center="median"), st.bartlett(*[s[0] for s in sm_])
            ok = bf.pvalue > alpha
            checks.append((ok if kind == "ordinary" else True, f"The SDs {'are similar' if ok else 'differ'} (Brown-Forsythe {p_text(bf.pvalue)}; Bartlett {p_text(bart.pvalue)}).{' Consider Welch’s ANOVA.' if not ok and kind == 'ordinary' else ''}"))
            res = np.concatenate([s[0] - s[2] for s in sm_])
            if len(res) >= 3:
                sw = st.shapiro(res)
                checks.append((sw.pvalue > alpha, f"The residuals {'look' if sw.pvalue > alpha else 'do not look'} normally distributed (Shapiro-Wilk {p_text(sw.pvalue)}).{'' if sw.pvalue > alpha else ' Consider the Kruskal-Wallis test.'}"))
            # 0.7.3 (NIST e-Handbook 1.3.5.7, 1.3.5.10): each test's statistic with its P
            rows.append(["Brown-Forsythe test (equal SDs?)", num_text(f"W = {g(float(bf.statistic), 4)}, {p_text(bf.pvalue)}", float(bf.statistic))])
            rows.append(["Bartlett's test (equal SDs?)", num_text(f"T = {g(float(bart.statistic), 4)}, {p_text(bart.pvalue)}", float(bart.statistic))])
    omega = (ssb - df1 * (ssw / max(N - kk, 1))) / (ssb + ssw + ssw / max(N - kk, 1)) if kind != "rm" else float("nan")
    rows += [["R squared (η²)", g(eta, 4)]] + ([["ω²", g(omega, 4)]] if kind != "rm" else [])
    bf = None
    if want_bf and kind == "rm":
        checks.append((None, "Bayes factors are given for independent groups only, not yet for repeated measures."))
    elif want_bf:
        from . import bayes
        bf = bayes.anova_bf(n, m, ssw, r_a)
        if math.isnan(bf):
            checks.append((None, bayes.NOTE))
        rows += bayes.rows(bf, width)
        if kind != "ordinary":
            checks.append((None, "The Bayes factor assumes equal SDs, like the ordinary ANOVA."))
    tabs.insert(0, {"title": "One-way ANOVA", "columns": ["", "Value"], "rows": rows})
    tabs.append({"title": "Groups", "columns": ["", *names], "rows": [["Mean", *[g(x) for x in m]], ["SD", *[g(x) for x in sd]], ["n", *[g(int(x)) for x in n]]]})
    comps = []
    if post != "none":
        comps, label = posthoc(table, ks, sm_, post, mse, dfe, kind, o, names)
        tabs.append({"title": label, "columns": ["Comparison", "Mean difference", "95% CI", "Adjusted P", "Summary"], "rows": [[f"{names[i]} vs {names[j]}", g(d), ci, pv(q), stars(q)] for i, j, d, ci, q in comps]})
        plots.append(forest("Differences with 95% CI", [(f"{names[i]} − {names[j]}", d, *map(float, ci.split(" to "))) for i, j, d, ci, q in comps]))
        brackets = [[ks[i], ks[j], q] for i, j, _, _, q in comps]
    if o.get("trend") and kk > 2:
        w = np.arange(kk) - (kk - 1) / 2
        L = float((w * m).sum())
        se = math.sqrt(mse * float((w * w / n).sum()))
        t = L / se
        pt = 2 * float(st.t.sf(abs(t), dfe))
        tabs.append({"title": "Test for linear trend (columns in order)", "columns": ["", "Value"], "rows": [["Slope of the trend (per column)", g(L / float((w * w).sum()))], ["t", g(t, 4)], ["P value", pv(pt)], ["Significant?", f"{'Yes' if pt < alpha else 'No'} ({stars(pt)})"]]})
    if raw:
        plots.append(dot_plot("The groups", [s[0] for s in sm_], names))
    sig = [f"{names[i]} vs {names[j]}" for i, j, *_, q in comps if q < alpha]
    ans = f"The means {'differ' if p < alpha else 'do not differ significantly'} ({meth}, F = {g(F, 4)}, {p_text(p)})." + (f" Different pairs: {', '.join(sig)}." if sig else "")
    if bf is not None:
        from . import bayes
        ans += f" Bayes factor BF₁₀ = {bayes.text(bf)}: {bayes.words(bf)}."
    if o.get("resplots") and kind == "rm":
        plots += residual_plots(*rmres)
    elif o.get("resplots") and all(s[0] is not None for s in sm_):
        plots += residual_plots(np.concatenate([np.full(len(s[0]), s[2]) for s in sm_]), np.concatenate([s[0] - s[2] for s in sm_]))
    return result("One-way ANOVA", ans, [{"name": "Summary", "tables": tabs}], checks, plots=plots, brackets=brackets,
                  methods=f"Groups were compared by {meth}{'' if post == 'none' else ' with ' + POSTNAME[post] + ' multiple comparisons'} (α = {alpha:g}) in Datum Plot (SciPy, statsmodels)." + (BAYES_METHODS + f" Prior width: {width}." if bf is not None else ""),
                  legend="Stars: * P < 0.05, ** P < 0.01, *** P < 0.001 (multiplicity-adjusted).",
                  code="from scipy import stats\nprint(stats.f_oneway(a, b, c))\nprint(stats.tukey_hsd(a, b, c))")


POSTNAME = {"gameshowell": "Games-Howell", "t2": "Tamhane's T2", "t3": "Dunnett's T3", "tukey": "Tukey's", "dunnett": "Dunnett's", "bonferroni": "Bonferroni", "sidak": "Šidák", "holm": "Holm-Šidák", "lsd": "Fisher's LSD (unadjusted)",
            "fdr": "Benjamini-Hochberg false discovery rate (q values)"}


def residual_plots(fitted, resid):
    """0.4.22: the residuals against the fitted values, their size against the fitted values (equal spread?) and a
    normal QQ plot, as small pictures for the results sheet."""
    fitted, resid = np.asarray(fitted, float), np.asarray(resid, float)
    if len(resid) < 3:
        return []
    grey = "#3B4859"

    def rv(ax):
        ax.axhline(0, color="#8D9AAB", lw=0.8, ls="--")
        ax.plot(fitted, resid, "o", ms=3, color=COLORS[0], mfc="none")
        ax.set_xlabel("Fitted value"), ax.set_ylabel("Residual")

    def spread(ax):
        ax.plot(fitted, np.abs(resid), "o", ms=3, color=COLORS[0], mfc="none")
        ax.set_xlabel("Fitted value"), ax.set_ylabel("|Residual|"), ax.set_ylim(bottom=0)

    def qq(ax):
        (q, v), (slope, icpt, _) = st.probplot(resid)
        ax.plot(q, v, "o", ms=3, color=COLORS[0], mfc="none")
        ax.plot(q, slope * np.asarray(q) + icpt, color=grey, lw=0.8)
        ax.set_xlabel("Normal quantile"), ax.set_ylabel("Residual")
    return [small_plot("Residuals: is the model right?", rv), small_plot("Spread: equal variance?", spread), small_plot("Normal QQ: normal residuals?", qq)]


FAMILY = {"rows": "within each row", "sets": "within each data set", "cells": "between the cells", "mainsets": "of the data sets' means (main effect)",
          "mainrows": "of the rows' means (main effect)"}


def families(compare):
    """0.4.19 (#61), 0.4.20 (B40): the families of two-way comparisons asked for: "rows", "sets", "cells", "mainsets" and
    "mainrows" joined by "+" (the older "both" is rows and sets)."""
    if compare == "both":
        return ["rows", "sets"]
    return [f for f in str(compare or "rows").split("+") if f in FAMILY] or ["rows"]


def plan(o, ks, rows, sname):
    """0.4.20 (B40): the two-way comparisons asked for, as families [(title, [(label, cells A, cells B, bracket, factor)])].
    A side is the unweighted mean of its cells (set, row); the bracket is [set, set, None, row, row] (None for main
    effects); the factor ("A" rows, "B" data sets, None both) picks the error term under repeated measures.
    `vs`: every pair ("all"), each against a control ("control": `controlSet`, `controlRow`), or chosen pairs ("pairs":
    `pairs` as [set, row, set, row])."""
    vs, rid, rl = o.get("vs", "all"), [r for r, _ in rows], dict(rows)
    cs = o.get("controlSet") if o.get("controlSet") in ks else ks[0]
    cr = o.get("controlRow") if o.get("controlRow") in rl else rid[0]
    cell = lambda k, r: f"{rl[r]} · {sname(k)}"  # 0.4.23 (#67): the row first, as a grouped table is read
    if vs == "pairs":
        ps = [(f"{cell(a, ra)} vs {cell(b, rb)}", [(a, ra)], [(b, rb)], [a, b, None, ra, rb], None)
              for a, ra, b, rb in (p for p in (o.get("pairs") or []) if isinstance(p, (list, tuple)) and len(p) == 4)
              if a in ks and b in ks and ra in rl and rb in rl and (a, ra) != (b, rb)]
        if not ps:
            raise ValueError("Choose at least one pair of cells to compare (Comparisons › Only the pairs I choose).")
        return [("of the chosen pairs of cells", ps)]
    ctrl = vs == "control"
    first = lambda xs, c: [c] + [x for x in xs if x != c] if ctrl else list(xs)
    pairs = lambda xs: [(xs[0], x) for x in xs[1:]] if ctrl else list(combinations(xs, 2))
    out = []
    for fam in families(o.get("compare", "rows")):
        if fam == "rows":
            comps = [(f"{rl[r]} · {sname(a)} vs {sname(b)}", [(a, r)], [(b, r)], [a, b, None, r], "B") for r in rid for a, b in pairs(first(ks, cs))]
        elif fam == "sets":
            comps = [(f"{sname(k)} · {rl[a]} vs {rl[b]}", [(k, a)], [(k, b)], [k, k, None, a, b], "A") for k in ks for a, b in pairs(first(rid, cr))]
        elif fam == "cells":
            comps = [(f"{cell(*a)} vs {cell(*b)}", [a], [b], [a[0], b[0], None, a[1], b[1]], None) for a, b in pairs(first([(k, r) for r in rid for k in ks], (cs, cr)))]
        elif fam == "mainsets":
            comps = [(f"{sname(a)} vs {sname(b)}", [(a, r) for r in rid], [(b, r) for r in rid], None, "B") for a, b in pairs(first(ks, cs))]
        else:
            comps = [(f"{rl[a]} vs {rl[b]}", [(k, a) for k in ks], [(k, b) for k in ks], None, "A") for a, b in pairs(first(rid, cr))]
        against = {"rows": sname(cs), "mainsets": sname(cs), "sets": rl[cr], "mainrows": rl[cr], "cells": cell(cs, cr)}[fam]
        out.append((FAMILY[fam] + (f", each against {against}" if ctrl else ""), comps))
    return out


def run_families(fams, est, post, tabs):
    """0.4.20 (B40): each family of comparisons corrected on its own, a table each; `est(cells A, cells B, factor)` gives
    (mean of A, mean of B, the SE of A − B, its df). The difference is A − B, first minus second (0.4.23, #67: as
    other programs and R report "A vs B"); the means are the model's predicted (least-squares) means. Returns the
    brackets [set, set, P, row, row]."""
    brackets = []
    for title, comps in fams:
        out = [(c, *est(c[1], c[2], c[4])) for c in comps]
        raw = [2 * float(st.t.sf(abs((m1 - m2) / se), ddf)) if se > 0 else float("nan") for _, m1, m2, se, ddf in out]
        adj = adjust(raw, post)
        q = 1 - 0.95 ** (1 / len(out)) if post in ("sidak", "holm") else 0.05 / len(out) if post == "bonferroni" else 0.05
        tabs.append({"title": f"{POSTNAME.get(post, 'Šidák')} multiple comparisons {title}",
                     "columns": ["Comparison", "Mean difference", "95% CI", "Adjusted P", "Summary", "Predicted mean 1", "Predicted mean 2", "SE of difference", "t", "DF"],
                     "rows": [[c[0], g(m1 - m2), ci_text(m1 - m2 - st.t.ppf(1 - q / 2, ddf) * se, m1 - m2 + st.t.ppf(1 - q / 2, ddf) * se), pv(p), stars(p), g(m1), g(m2), g(se), g((m1 - m2) / se, 4) if se > 0 else "", g(ddf, 4)]
                              for (c, m1, m2, se, ddf), p in zip(out, adj)]})
        brackets += [[*c[3][:2], float(p), *c[3][3:]] for (c, *_), p in zip(out, adj) if c[3]]
    return brackets


def posthoc(table, ks, sm_, post, mse, dfe, kind, o=None, names=None):
    """Multiple comparisons after ANOVA: [(i, j, difference, CI text, adjusted P)] and a title. 0.4.20 (B40): `vs` every
    pair ("all"), each against a control group ("control", `control` a data set), or chosen pairs ("pairs", `pairs` as
    [set, set]); Tukey only for every pair and Dunnett only against a control (otherwise Holm-Šidák)."""
    o, kk = o or {}, len(ks)
    m = [s[2] for s in sm_]
    n = [s[1] for s in sm_]
    raw = all(s[0] is not None for s in sm_)
    vs = o.get("vs") or ("control" if post == "dunnett" else "all")
    c = ks.index(o["control"]) if o.get("control") in ks else 0
    if vs == "pairs":
        pairs = list(dict.fromkeys((ks.index(a), ks.index(b)) for a, b in (p for p in (o.get("pairs") or []) if isinstance(p, (list, tuple)) and len(p) == 2) if a in ks and b in ks and a != b))
        if not pairs:
            raise ValueError("Choose at least one pair of groups to compare (Comparisons › Only the pairs I choose).")
    else:
        pairs = [(c, j) for j in range(kk) if j != c] if vs == "control" else list(combinations(range(kk), 2))
    if kind == "rm" or (post == "tukey" and vs != "all") or (post == "dunnett" and vs != "control"):
        post = "holm" if post in ("tukey", "dunnett", *UNEQUAL) else post
    if post in UNEQUAL:  # 0.5.9 (B53): without equal SDs
        against = f", each against {names[c]}" if vs == "control" and names else " of the chosen pairs" if vs == "pairs" else ""
        return unequal(sm_, pairs, post, kk), f"{UNEQUAL[post]} multiple comparisons{against} (SDs not assumed equal)"
    if post == "tukey" and raw:
        r = st.tukey_hsd(*[s[0] for s in sm_])
        ci = r.confidence_interval(0.95)
        # 0.4.23 (#67): "A vs B" is A − B, first minus second
        return [(i, j, m[i] - m[j], ci_text(ci.low[i, j], ci.high[i, j]), float(r.pvalue[i, j])) for i, j in pairs], "Tukey's multiple comparisons"
    if post == "dunnett" and raw:
        others = [j for j in range(kk) if j != c]
        r = st.dunnett(*[sm_[j][0] for j in others], control=sm_[c][0], rng=20261121)  # 0.4.35: the same P every time (its integral is estimated by quasi-random points)
        ci = r.confidence_interval(0.95)
        who = names[c] if names else "the control group"
        return [(c, j, m[c] - m[j], ci_text(-ci.high[i], -ci.low[i]), float(r.pvalue[i])) for i, j in enumerate(others)], f"Dunnett's multiple comparisons (against {who})"
    out = []
    for i, j in pairs:
        if kind == "rm":
            x, y = pairs_of(table, ks[i], ks[j])
            d = x - y
            se, df = d.std(ddof=1) / math.sqrt(len(d)), len(d) - 1
            diff = float(d.mean())
        else:
            se, df, diff = math.sqrt(mse * (1 / n[i] + 1 / n[j])), dfe, m[i] - m[j]
        out.append([i, j, diff, se, df, 2 * float(st.t.sf(abs(diff / se), df)) if se > 0 else float("nan")])
    adj = adjust([x[5] for x in out], {"tukey": "holm", "dunnett": "holm"}.get(post, post))
    against = f", each against {names[c]}" if vs == "control" and names else " of the chosen pairs" if vs == "pairs" else ""
    mult = {"bonferroni": len(out), "sidak": None}.get(post)
    res = []
    for (i, j, diff, se, df, _), q in zip(out, adj):
        a = 0.05 / mult if mult else 1 - 0.95 ** (1 / len(out)) if post in ("sidak", "holm") else 0.05
        h = st.t.ppf(1 - a / 2, df) * se
        res.append((i, j, diff, ci_text(diff - h, diff + h), float(q)))
    return res, f"{POSTNAME.get(post, 'Holm-Šidák')} multiple comparisons{against}"


def smm_cdf(c, m, df):
    """The studentized maximum modulus: P(max of m |t| ≤ c) for independent normals over one chi with df degrees of
    freedom (Dunnett's T3)."""
    if not math.isfinite(df) or df > 1e5:
        return float((2 * st.norm.cdf(c) - 1) ** m)
    from scipy.integrate import quad
    lg = 0.5 * df * math.log(df / 2) - math.lgamma(df / 2) + math.log(2)
    f = lambda s: (2 * st.norm.cdf(c * s) - 1) ** m * math.exp(lg + (df - 1) * math.log(s) - df * s * s / 2) if s > 0 else 0.0
    sd = 1 / math.sqrt(2 * df)
    return min(1.0, quad(f, 0, 1, limit=200)[0] + quad(f, 1, 1 + 40 * sd + 10, limit=200)[0])


def smm_ppf(q, m, df):
    from scipy.optimize import brentq
    return brentq(lambda c: smm_cdf(c, m, df) - q, 0.01, 100)


UNEQUAL = {"gameshowell": "Games-Howell", "t2": "Tamhane's T2", "t3": "Dunnett's T3"}


def unequal(sm_, pairs, post, kk):
    """0.5.9 (B53): comparisons that do not assume equal SDs: each pair's Welch t (its own SE and Welch-Satterthwaite
    df), with P and 95 % intervals from the studentized range (Games-Howell), Šidák over the comparisons (Tamhane's
    T2) or the studentized maximum modulus (Dunnett's T3). [(i, j, difference, CI text, adjusted P)]."""
    m_ = len(pairs)
    out = []
    for i, j in pairs:
        (_, ni, mi, si), (_, nj, mj, sj) = sm_[i][:4], sm_[j][:4]
        vi, vj = si * si / ni, sj * sj / nj
        se = math.sqrt(vi + vj)
        df = (vi + vj) ** 2 / (vi * vi / (ni - 1) + vj * vj / (nj - 1)) if vi + vj > 0 else float("inf")
        d = mi - mj
        t = abs(d) / se if se > 0 else float("inf")
        if post == "gameshowell":
            p = float(st.studentized_range.sf(t * math.sqrt(2), kk, df))
            h = float(st.studentized_range.ppf(0.95, kk, df)) / math.sqrt(2) * se
        elif post == "t2":
            p = float(-math.expm1(m_ * math.log1p(-min(1.0, 2 * float(st.t.sf(t, df))))) if t > 0 else 1.0)
            h = float(st.t.ppf(1 - (1 - 0.95 ** (1 / m_)) / 2, df)) * se
        else:
            p = 1 - smm_cdf(t, m_, df)
            h = smm_ppf(0.95, m_, df) * se
        out.append((i, j, d, ci_text(d - h, d + h), min(1.0, max(0.0, p))))
    return out


# ---------- correlation (B16) ----------
@functools.lru_cache(maxsize=None)
def _rho_counts(n):
    """The sum of squared rank differences over all n! orderings (n ≤ 9), sorted."""
    from itertools import permutations
    p = np.array(list(permutations(range(n))), dtype=np.int16)
    return np.sort(((p - np.arange(n)) ** 2).sum(1))


def _prho(n, s, lower):
    """AS 89 (Best & Roberts 1975), as R's cor.test uses: P(S ≥ s), or P(S < s) when `lower`; exact for
    n ≤ 9, an Edgeworth series above."""
    pv = 0.0 if lower else 1.0
    if s <= 0:
        return pv
    if s > n * (n * n - 1) / 3:
        return 1 - pv
    if n <= 9:
        c = _rho_counts(n)
        up = float(np.sum(c >= s))
        return (len(c) - up if lower else up) / len(c)
    b = 1 / n
    x = (6 * (s - 1) * b / (n * n - 1) - 1) * math.sqrt(1 / b - 1)
    y = x * x
    u = x * b * (0.2274 + b * (0.2531 + 0.1745 * b) + y * (-0.0758 + b * (0.1033 + 0.3932 * b) - y * b * (0.0879 + 0.0151 * b - y * (0.0072 - 0.0831 * b + y * b * (0.0131 - 4.6e-4 * y)))))
    pv = min(max(u / math.exp(y / 2) + st.norm.sf(x), 0.0), 1.0)
    return 1 - pv if lower else pv


def spearman_p(x, y, rs, how="exact"):
    """0.4.33: Spearman's two-tailed P: exact (AS 89, R's default, when there are no ties and n ≤ 1290) or
    from the t distribution (SciPy's; always with ties). Returns (P, the method used)."""
    n = len(x)
    if how == "exact" and n <= 1290 and len(set(x)) == n and len(set(y)) == n:
        q = (n ** 3 - n) * (1 - rs) / 6
        p = _prho(n, round(q), False) if q > (n ** 3 - n) / 6 else _prho(n, round(q) + 2, True)
        return min(2 * p, 1.0), "exact"
    return float(st.spearmanr(x, y).pvalue), "t"


def correlation(table, ks, o):
    alpha = float(o.get("alpha", ALPHA))
    want_bf = bool(o.get("bayes"))
    from . import bayes
    xy = table.get("kind", "xy") == "xy" and not o.get("between")
    pairs = []
    if xy:
        from .analysis import points
        for k in ks:
            x, y, _ = points(table, k, {"points": "each"})
            pairs.append((table.get("xTitle") or "X", name_of(table, k), x, y))
    else:
        if len(ks) < 2:
            raise ValueError("Choose at least two data sets to correlate.")
        for a, b in combinations(ks, 2):
            x, y = pairs_of(table, a, b)
            pairs.append((name_of(table, a), name_of(table, b), x, y))
    rows, plots, ans, used = [], [], [], set()
    for i, (na, nb, x, y) in enumerate(pairs):
        n = len(x)
        if n < 3:
            rows.append([f"{na} vs {nb}", "—", "—", "—", "—", "—", g(n)] + (["—", "—"] if want_bf else [])); continue
        r, p = st.pearsonr(x, y)
        z, se = math.atanh(min(max(r, -0.999999), 0.999999)), 1 / math.sqrt(n - 3) if n > 3 else float("inf")
        lo, hi = math.tanh(z - Z95 * se), math.tanh(z + Z95 * se)
        rs = float(st.spearmanr(x, y).statistic)
        ps, sp_how = spearman_p(x, y, rs, o.get("spearmanp", "exact"))
        used.add(sp_how)
        tau, pk, k_ex = kendall_p(x, y, o.get("spearmanp", "exact"))
        used.add("exact" if k_ex else "t")
        bf = bayes.corr_bf(float(r), n) if want_bf else None
        rows.append([f"{na} vs {nb}", g(r, 4), ci_text(lo, hi), p_text(p), f"{g(rs, 4)} ({p_text(ps)})", f"{g(tau, 4)} ({p_text(pk)})", g(n)] + ([bayes.text(bf), bayes.words(bf).replace("difference", "correlation")] if want_bf else []))
        ans.append(f"{na} vs {nb}: r = {g(r, 4)} (95% CI {g(lo, 3)} to {g(hi, 3)}), {p_text(p)}" + (f"; BF₁₀ = {bayes.text(bf)}." if want_bf else "."))
        if i < 6:
            plots.append(small_plot(f"{nb} vs {na}"[:40], lambda ax, x=x, y=y, c=COLORS[i % 8]: (ax.plot(x, y, "o", ms=3.2, color=c), ax.set_xlabel(na[:20]), ax.set_ylabel(nb[:20]))))
    tabs = [{"title": "Correlation", "columns": ["Pair", "Pearson r", "95% CI of r", "P value", "Spearman rs", "Kendall τ", "Number of pairs"] + (["Bayes factor BF₁₀", "Evidence"] if want_bf else []), "rows": rows}]
    if not xy and len(ks) > 2:
        cols = [column(table, k) for k in ks]
        mat = [[name_of(table, a)] + [g(st.pearsonr(*pairs_of(table, a, b))[0], 3) if a != b and len(pairs_of(table, a, b)[0]) > 2 else "1" if a == b else "—" for b in ks] for a in ks]
        tabs.append({"title": "Correlation matrix (Pearson r)", "columns": ["", *[name_of(table, k) for k in ks]], "rows": mat})
        del cols
    ctrl = [int(v) - 1 for v in str(o.get("control") or "").replace(";", ",").split(",") if v.strip().isdigit()]
    ctrl = [c for c in ctrl if 0 <= c < len(table["sets"])]
    if ctrl and not xy:  # 0.4.71 (B50): partial correlation, holding the control variables constant
        rest = [k for k in ks if k not in ctrl]
        if len(rest) < 2:
            raise ValueError("Partial correlation needs two variables besides the ones held constant.")
        cols = {k: column(table, k) for k in rest + ctrl}
        prows = []
        for a, b in combinations(rest, 2):
            keep = [r for r in range(len(cols[a])) if all(r < len(cols[c]) and cols[c][r] is not None for c in (a, b, *ctrl))]
            n, q = len(keep), len(ctrl)
            if n - q < 4:
                prows.append([f"{name_of(table, a)} vs {name_of(table, b)}", "—", "—", g(n)]); continue
            Zm = np.column_stack([np.ones(n)] + [[cols[c][r] for r in keep] for c in ctrl])
            res = lambda v: v - Zm @ np.linalg.lstsq(Zm, v, rcond=None)[0]
            ra, rb = res(np.array([cols[a][r] for r in keep], float)), res(np.array([cols[b][r] for r in keep], float))
            pr = float(np.dot(ra, rb) / math.sqrt(np.dot(ra, ra) * np.dot(rb, rb))) if np.dot(ra, ra) > 0 and np.dot(rb, rb) > 0 else float("nan")
            df = n - 2 - q
            tt = pr * math.sqrt(df / max(1 - pr * pr, 1e-300))
            pp = float(2 * st.t.sf(abs(tt), df))
            prows.append([f"{name_of(table, a)} vs {name_of(table, b)}", g(pr, 4), p_text(pp), g(n)])
            ans.append(f"Holding {', '.join(name_of(table, c) for c in ctrl)} constant, {name_of(table, a)} vs {name_of(table, b)}: partial r = {g(pr, 4)}, {p_text(pp)}.")
        tabs.append({"title": f"Partial correlation, holding {', '.join(name_of(table, c) for c in ctrl)} constant", "columns": ["Pair", "Partial r", "P value", "Number of rows"], "rows": prows})
    return result("Correlation", " ".join(ans) or "Not enough pairs.", [{"name": "Summary", "tables": tabs}], [(None, "Correlation measures how two variables move together; it does not show that one causes the other.")], plots=plots,
                  methods=f"Pearson's r (with a 95% CI from Fisher's z), Spearman's rank and Kendall's τ correlations (P {'exact' if used == {'exact'} else 'from the t or normal approximation' if used == {'t'} else 'exact where there are no ties, otherwise from the t or normal approximation'}) were calculated in Datum Plot (SciPy), α = {alpha:g}." + (" Bayes factors for Pearson's r used a uniform prior on ρ (Ly, Verhagen & Wagenmakers 2016)." if want_bf else ""),
                  code="from scipy import stats\nprint(stats.pearsonr(x, y), stats.spearmanr(x, y), stats.kendalltau(x, y))")


# ---------- power and sample size (B23) ----------
def power(table, ks, o):
    from statsmodels.stats import power as pw
    test, alpha, want = o.get("test", "t2"), float(o.get("alpha", ALPHA)), float(o.get("power", 0.8))
    eff, src = o.get("effect"), "entered"
    eff = float(eff) if eff not in (None, "") else None
    if eff is None:
        src = "from the data"
        sm_ = [summary(table, k) for k in ks]
        if test in ("t2", "paired") and len(sm_) >= 2:
            if test == "paired":
                x, y = pairs_of(table, ks[0], ks[1])
                d = y - x
                eff = abs(d.mean() / d.std(ddof=1)) if len(d) > 2 and d.std(ddof=1) > 0 else None
            else:
                (_, n1, m1, s1), (_, n2, m2, s2) = sm_[:2]
                sp = math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / max(n1 + n2 - 2, 1))
                eff = abs(m2 - m1) / sp if sp > 0 else None
        elif test == "anova" and len(sm_) >= 2:
            m = np.array([s[2] for s in sm_]); sd = np.array([s[3] for s in sm_])
            eff = float(m.std() / math.sqrt(np.mean(sd ** 2))) if np.all(sd > 0) else None
        if eff is None:
            raise ValueError("Type an effect size, or choose data sets that give one.")
    kk = max(2, len(ks)) if test == "anova" else 2
    solver = {"t2": pw.TTestIndPower(), "paired": pw.TTestPower(), "anova": pw.FTestAnovaPower(), "prop": pw.NormalIndPower()}[test]
    kw = {"k_groups": kk} if test == "anova" else {}
    have = o.get("n")
    have = int(float(have)) if have not in (None, "") else None
    def n_for(p):
        n = float(solver.solve_power(effect_size=eff, alpha=alpha, power=p, **kw))
        return n / kk if test == "anova" else n
    def pow_for(n):
        return float(solver.power(eff, n * kk if test == "anova" else n, alpha, **kw))
    unit = {"t2": "per group", "paired": "pairs", "anova": "per group", "prop": "per group"}[test]
    ename = {"t2": "Cohen's d", "paired": "Cohen's dz", "anova": "Cohen's f", "prop": "Cohen's h"}[test]
    rows = [["Test", {"t2": "Unpaired t-test", "paired": "Paired t-test", "anova": f"One-way ANOVA, {kk} groups", "prop": "Two proportions"}[test]], [f"Effect size ({ename}, {src})", g(eff, 4)], ["α (two-tailed)", g(alpha)]]
    if have:
        pw_ = pow_for(have)
        rows += [[f"Sample size ({unit})", g(have)], ["Power", f"{g(100 * pw_, 3)}%"]]
        ans = f"With n = {have} {unit}, the power to detect {ename} = {g(eff, 3)} is {g(100 * pw_, 3)}%."
    else:
        need_n = math.ceil(n_for(want))
        rows += [["Power wanted", f"{g(100 * want, 3)}%"], [f"Sample size needed ({unit})", g(need_n)]]
        ans = f"To detect {ename} = {g(eff, 3)} with {g(100 * want, 3)}% power at α = {g(alpha)}, you need n = {need_n} {unit}."
    ns = np.arange(2, max(40, int((have or n_for(want)) * 2.5)) + 1)
    curve = [pow_for(n) for n in ns]
    plot = small_plot("Power against sample size", lambda ax: (ax.plot(ns, np.array(curve) * 100, color=COLORS[0], lw=1.4), ax.axhline(100 * want, color="#8D9AAB", lw=0.8, ls="--"), ax.set_xlabel(f"n {unit}"), ax.set_ylabel("Power (%)"), ax.set_ylim(0, 100)))
    table_rows = [[g(int(n)), f"{g(100 * pow_for(n), 3)}%"] for n in [n for n in (3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100) if n <= ns[-1]]]
    return result("Power and sample size", ans, [{"name": "Summary", "tables": [{"title": "Power analysis", "columns": ["", "Value"], "rows": rows}, {"title": "Power for other sample sizes", "columns": [f"n {unit}", "Power"], "rows": table_rows}]}],
                  [(None, "Effect sizes: about 0.2 is small, 0.5 medium and 0.8 large for d (0.1, 0.25 and 0.4 for f).")], plots=[plot],
                  methods=f"Sample size was calculated for a two-tailed {rows[0][1].lower()} (α = {g(alpha)}, effect size {ename} = {g(eff, 3)}) with statsmodels in Datum Plot.",
                  code=f"from statsmodels.stats.power import TTestIndPower\nprint(TTestIndPower().solve_power(effect_size={g(eff, 4)}, alpha={alpha}, power={want}))")


# ---------- two-way ANOVA (B15) ----------
def twoway(table, ks, o):
    """Two-way ANOVA of a grouped table: rows are one factor, data sets the other, replicates in each
    cell. Type III sums of squares (sum-to-zero contrasts), so unbalanced designs are handled as in
    R's car::Anova; then multiple comparisons within each row (or within each data set)."""
    import pandas as pd
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    alpha, post, within = float(o.get("alpha", ALPHA)), o.get("posthoc", "sidak"), o.get("compare", "rows")
    if post not in ("bonferroni", "sidak", "holm", "holm-b", "fdr", "none", "lsd"):  # 0.4.36 (step 4): Tukey or Dunnett from elsewhere gave a bare KeyError
        post = "sidak"
    if o.get("rm") in ("rows", "sets", "both"):  # repeated measures (B32)
        from .repeated import twoway_rm
        return twoway_rm(table, ks, o)
    if any(table["sets"][k]["entry"] != "rep" for k in ks):
        raise ValueError("Two-way ANOVA needs the individual values; enter them as replicates.")
    rows, cv = cells(table)
    data = [(lab, name_of(table, k), v) for r, lab in rows for k in ks for v in cv.get((k, r), [])]
    if len({d[0] for d in data}) < 2 or len({d[1] for d in data}) < 2:
        raise ValueError("Two-way ANOVA needs at least two rows and two data sets with values.")
    df = pd.DataFrame(data, columns=["A", "B", "y"])
    empty = [f"{lab} × {name_of(table, k)}" for r, lab in rows for k in ks if len(cv.get((k, r), [])) == 0]
    if empty:
        raise ValueError(f"Every row needs values in every data set (missing: {', '.join(empty[:4])}).")
    inter = bool(o.get("interaction", True)) and df.groupby(["A", "B"]).size().min() > 1
    m = smf.ols("y ~ C(A, Sum) * C(B, Sum)" if inter else "y ~ C(A, Sum) + C(B, Sum)", data=df).fit()
    a = anova_lm(m, typ=3)
    rowname, colname = o.get("rowname") or "Row factor", o.get("colname") or "Column factor"
    label = {"C(A, Sum)": rowname, "C(B, Sum)": colname, "C(A, Sum):C(B, Sum)": "Interaction", "Residual": "Residual"}
    tot = float(((df.y - df.y.mean()) ** 2).sum())
    res_ms = float(a.loc["Residual", "sum_sq"] / a.loc["Residual", "df"])
    dfe = float(a.loc["Residual", "df"])
    tab, ans, ps = [], [], {}
    for key in ["C(A, Sum):C(B, Sum)", "C(A, Sum)", "C(B, Sum)", "Residual"]:
        if key not in a.index:
            continue
        ss, d = float(a.loc[key, "sum_sq"]), float(a.loc[key, "df"])
        if key == "Residual":
            tab.append([label[key], g(ss), g(d), g(ss / d), "", "", ""]); continue
        F, p = float(a.loc[key, "F"]), float(a.loc[key, "PR(>F)"])
        ps[key] = p
        tab.append([label[key], g(ss), g(d), g(ss / d), g(F, 4), pv(p), f"{g(100 * ss / tot, 3)}%"])
        ans.append(f"{label[key]}: {'significant' if p < alpha else 'not significant'} ({p_text(p)})")
    eta = [[label[k], g(float(a.loc[k, "sum_sq"]) / (float(a.loc[k, "sum_sq"]) + float(a.loc["Residual", "sum_sq"])), 4)] for k in ps]
    tabs = [{"title": "Two-way ANOVA (Type III)", "columns": ["Source of variation", "SS", "DF", "MS", "F", "P value", "% of total variation"], "rows": tab},
            {"title": "Effect sizes (partial η²)", "columns": ["", "Partial η²"], "rows": eta},
            {"title": "Cell means", "columns": ["", *[name_of(table, k) for k in ks]], "rows": [[lab, *[f"{g(np.mean(cv[(k, r)]))} (n = {len(cv[(k, r)])})" for k in ks]] for r, lab in rows]}]
    checks, brackets = [], []
    if not inter and o.get("interaction", True):
        checks.append((None, "Only one value per cell, so the interaction cannot be tested; the model has main effects only."))
    if ps.get("C(A, Sum):C(B, Sum)", 1) < alpha:
        checks.append((None, "The interaction is significant: the effect of one factor depends on the other, so compare within each row rather than the main effects."))
    groups = [np.asarray(cv[(k, r)]) for r, _ in rows for k in ks if len(cv[(k, r)]) > 1]
    if len(groups) > 1:
        bf = st.levene(*groups, center="median")
        checks.append((bf.pvalue > alpha, f"The SDs of the cells {'are similar' if bf.pvalue > alpha else 'differ'} (Brown-Forsythe {p_text(bf.pvalue)})."))
    if len(m.resid) >= 3:
        sw = st.shapiro(m.resid)
        checks.append((sw.pvalue > alpha, f"The residuals {'look' if sw.pvalue > alpha else 'do not look'} normally distributed (Shapiro-Wilk {p_text(sw.pvalue)})."))
    if post != "none":
        # 0.4.19 (#61), 0.4.20 (B40): the families asked for, each corrected on its own. A side is the unweighted mean
        # of its cells; its variance is the residual mean square over each cell's n.
        # 0.4.23 (#67): every mean is the fitted model's prediction for its cells (least-squares means), so without the
        # interaction the comparisons follow the main-effects model, as they must; with it they are the cells' means.
        from patsy import dmatrix
        design = dmatrix("C(A, Sum) * C(B, Sum)" if inter else "C(A, Sum) + C(B, Sum)", df, return_type="dataframe").design_info
        assert list(design.column_names) == list(m.params.index)  # the model's own coding
        b, V = m.params.to_numpy(), m.cov_params().to_numpy()
        rowlab = dict(rows)
        xrow = lambda c: dmatrix(design, pd.DataFrame({"A": [rowlab[c[1]]], "B": [name_of(table, c[0])]}), return_type="dataframe").to_numpy()[0]
        contrast = lambda cs_: np.mean([xrow(c) for c in cs_], axis=0)

        def est(a_, b_, _f):
            La, Lb = contrast(a_), contrast(b_)
            return float(La @ b), float(Lb @ b), float(math.sqrt(max((La - Lb) @ V @ (La - Lb), 0))), dfe
        brackets = run_families(plan(o, ks, rows, lambda k: name_of(table, k)), est, post, tabs)
    return result("Two-way ANOVA", "; ".join(ans) + ".", [{"name": "Summary", "tables": tabs}], checks, brackets=brackets,
                  plots=residual_plots(m.fittedvalues, m.resid) if o.get("resplots") else [],
                  methods=f"Data were analysed by two-way ANOVA ({rowname} × {colname}{'' if inter else ', main effects only'}; Type III sums of squares){'' if post == 'none' else ' with ' + POSTNAME.get(post, 'Šidák') + ' multiple comparisons'} (α = {alpha:g}) in Datum Plot (statsmodels).",
                  legend="Bars show mean and SD; stars: * P < 0.05, ** P < 0.01, *** P < 0.001 (multiplicity-adjusted).",
                  code="import statsmodels.formula.api as smf\nfrom statsmodels.stats.anova import anova_lm\nm = smf.ols('y ~ C(A, Sum) * C(B, Sum)', data=df).fit()\nprint(anova_lm(m, typ=3))")


# ---------- contingency tables (B17) ----------
def contingency(table, ks, o):
    """Counts in rows × data sets: chi-square, Fisher's exact test (2 × 2), relative risk and odds ratio."""
    from scipy.stats import contingency as ct
    alpha = float(o.get("alpha", ALPHA))
    rows, cv = cells(table)
    M = np.array([[sum(cv.get((k, r), [0])) for k in ks] for r, _ in rows], float)
    rn, cn = [lab for _, lab in rows], [name_of(table, k) for k in ks]
    if M.shape[0] < 2 or M.shape[1] < 2:
        raise ValueError("A contingency table needs at least two rows and two data sets of counts.")
    if np.any(M < 0) or np.any(M != np.round(M)):
        raise ValueError("Enter counts: whole numbers of zero or more.")
    keep_r, keep_c = M.sum(1) > 0, M.sum(0) > 0
    M, rn, cn = M[keep_r][:, keep_c], [x for x, k in zip(rn, keep_r) if k], [x for x, k in zip(cn, keep_c) if k]
    yates = bool(o.get("yates", False))
    chi2, p, dof, E = st.chi2_contingency(M, correction=yates and M.shape == (2, 2))
    n = M.sum()
    V = math.sqrt(chi2 / (n * (min(M.shape) - 1))) if n > 0 else float("nan")
    rows_out = [["Chi-square" + (" (Yates' correction)" if yates and M.shape == (2, 2) else ""), g(chi2, 4)], ["Degrees of freedom", g(int(dof))], ["P value", pv(p)],
                ["Significant?", f"{'Yes' if p < alpha else 'No'} ({stars(p)})"], ["Cramér's V", g(V, 3)], ["Total count", g(int(n))]]
    checks, tabs = [], []
    small = int(np.sum(E < 5))
    checks.append((small == 0, "Every expected count is 5 or more, so the chi-square test is reliable." if not small else f"{small} expected count{'s are' if small > 1 else ' is'} below 5: {'use Fisher’s exact test.' if M.shape == (2, 2) else 'combine rows or columns, as the chi-square P value may be wrong.'}"))
    ans = f"Chi-square = {g(chi2, 4)}, df = {int(dof)}, {p_text(p)}: the proportions {'differ' if p < alpha else 'do not differ significantly'} between the rows."
    if M.shape == (2, 2):
        (a, b), (c, d) = M
        orr, pf = st.fisher_exact(M)
        rows_out = [["Fisher's exact test, P value (two-tailed)", pv(pf)], ["Significant (Fisher)?", f"{'Yes' if pf < alpha else 'No'} ({stars(pf)})"]] + rows_out
        tab2 = []
        if (a + b) > 0 and (c + d) > 0 and c > 0:
            rr = ct.relative_risk(int(a), int(a + b), int(c), int(c + d))
            lo, hi = rr.confidence_interval(0.95)
            tab2.append([f"Relative risk ({rn[0]} vs {rn[1]})", g(rr.relative_risk, 4), ci_text(lo, hi)])
        if b * c > 0:
            od = ct.odds_ratio(M.astype(int), kind="sample")
            lo, hi = od.confidence_interval(0.95)
            tab2.append(["Odds ratio", g(od.statistic, 4), ci_text(lo, hi)])
        tab2 += [[f"{cn[0]} in {rn[0]}", f"{g(100 * a / (a + b), 4)}%" if a + b else "—", ""], [f"{cn[0]} in {rn[1]}", f"{g(100 * c / (c + d), 4)}%" if c + d else "—", ""],
                 ["Difference of proportions", f"{g(100 * (a / (a + b) - c / (c + d)), 4)}%" if a + b and c + d else "—", ""]]
        if o.get("diagnostic"):
            tab2 += [["Sensitivity", f"{g(100 * a / (a + c), 4)}%" if a + c else "—", ""], ["Specificity", f"{g(100 * d / (b + d), 4)}%" if b + d else "—", ""],
                     ["Positive predictive value", f"{g(100 * a / (a + b), 4)}%" if a + b else "—", ""], ["Negative predictive value", f"{g(100 * d / (c + d), 4)}%" if c + d else "—", ""]]
        tabs.append({"title": "Effect size (95% CI)", "columns": ["", "Value", "95% CI"], "rows": tab2})
        ans = f"Fisher's exact test {p_text(pf)}: {'the proportions differ' if pf < alpha else 'no evidence the proportions differ'}" + (f" (relative risk {tab2[0][1]}, 95% CI {tab2[0][2]})." if tab2 and tab2[0][0].startswith("Relative") else ".")
    tabs.insert(0, {"title": "Test", "columns": ["", "Value"], "rows": rows_out})
    tabs.append({"title": "Observed (expected) counts", "columns": ["", *cn, "Total"], "rows": [[rn[i], *[f"{g(int(M[i, j]))} ({g(E[i, j], 3)})" for j in range(len(cn))], g(int(M[i].sum()))] for i in range(len(rn))]
                 + [["Total", *[g(int(M[:, j].sum())) for j in range(len(cn))], g(int(n))]]})
    tabs.append({"title": "Row percentages", "columns": ["", *cn], "rows": [[rn[i], *[f"{g(100 * M[i, j] / M[i].sum(), 3)}%" if M[i].sum() else "—" for j in range(len(cn))]] for i in range(len(rn))]})
    two = M.shape == (2, 2)
    return result("Contingency", ans, [{"name": "Summary", "tables": tabs}], checks,
                  methods=f"Counts were analysed with {'Fisher’s exact test and ' if two else ''}the chi-square test{' with Yates’ correction' if yates and two else ''} (α = {alpha:g}){', with the relative risk (Koopman CI) and odds ratio' if two else ''} in Datum Plot (SciPy).",
                  code="from scipy import stats\nprint(stats.chi2_contingency(M), stats.fisher_exact(M))")


# ---------- parts of whole (A6) ----------
def parts(table, ks, o):
    """Fractions of the total: each row (a part) as a share of its data set (the whole), with 95 %
    confidence intervals when the values are counts (Wilson)."""
    from statsmodels.stats.proportion import proportion_confint
    rows, cv = cells(table)
    if not rows:
        raise ValueError("Enter the parts in the rows and the wholes in the data sets.")
    tabs, ans = [], []
    for k in ks:
        v = np.array([sum(cv.get((k, r), [0])) for r, _ in rows], float)
        tot = v[v > 0].sum()
        if tot <= 0:
            continue
        counts = bool(np.all(v == np.round(v)) and np.all(v >= 0))
        out = []
        for (r, lab), x in zip(rows, v):
            row = [lab, g(x), f"{g(100 * x / tot, 4)}%"]
            if counts:
                lo, hi = proportion_confint(int(x), int(tot), method="wilson")
                lo, hi = (0.0 if x == 0 else lo), (1.0 if x == tot else hi)
                row.append(f"{g(100 * lo, 3)}% to {g(100 * hi, 3)}%")
            out.append(row)
        out.append(["Total", g(tot), "100%"] + ([""] if counts else []))
        tabs.append({"title": name_of(table, k), "columns": ["Part", "Value", "Fraction of total"] + (["95% CI (counts)"] if counts else []), "rows": out})
        i = int(np.argmax(v))
        ans.append(f"{name_of(table, k)}: {rows[i][1]} is the largest part ({g(100 * v[i] / tot, 3)}%).")
    if not tabs:
        raise ValueError("The data sets have no positive values.")
    return result("Fractions of total", " ".join(ans), [{"name": "Summary", "tables": tabs}], [(None, "Negative values are left out of the total.")],
                  methods="Each part was expressed as a fraction of its total; for counts, 95% confidence intervals are Wilson score intervals (statsmodels), in Datum Plot.",
                  code="import numpy as np\nfrom statsmodels.stats.proportion import proportion_confint\nprint(v / v.sum(), proportion_confint(v, v.sum(), method='wilson'))")


# ---------- Bland-Altman and ROC (B18, D10) ----------
def blandaltman(table, ks, o):
    """Agreement of two methods measured on the same items (paired by row): bias, limits of agreement
    with their 95 % CIs (Bland & Altman 1999), and a test for proportional bias."""
    if len(ks) < 2:
        raise ValueError("Choose the two data sets (methods) to compare.")
    na, nb = name_of(table, ks[0]), name_of(table, ks[1])
    x, y = pairs_of(table, ks[0], ks[1])
    if len(x) < 3:
        raise ValueError("Bland-Altman needs at least three rows measured by both methods.")
    mode = o.get("diff", "diff")
    m = (x + y) / 2
    if mode in ("ratio", "logratio") and (np.any(x <= 0) or np.any(y <= 0)):
        raise ValueError("Ratios need values above zero in both data sets.")
    # 0.4.32: ratios two ways: from logs (Bland & Altman 1999, the default) or the plain mean of the ratios
    d = (y - x) if mode == "diff" else 100 * (y - x) / m if mode == "pct" else np.log(y / x) if mode == "logratio" else y / x
    n, bias, sd = len(d), float(d.mean()), float(d.std(ddof=1))
    t = st.t.ppf(0.975, n - 1)
    lo, hi = bias - Z95 * sd, bias + Z95 * sd
    se_b, se_l = sd / math.sqrt(n), sd * math.sqrt(3 / n)
    unit = {"diff": "", "pct": " %", "ratio": "", "logratio": ""}[mode]
    what = {"diff": f"{nb} − {na}", "pct": f"({nb} − {na}) / mean × 100", "ratio": f"{nb} / {na}", "logratio": f"{nb} / {na}"}[mode]
    reg = st.linregress(m, d)
    tr = np.exp if mode == "logratio" else (lambda v: v)
    bias_t, lo_t, hi_t = float(tr(bias)), float(tr(lo)), float(tr(hi))
    ci = lambda a, b: ci_text(float(tr(a)), float(tr(b)))
    name = {"diff": ("Bias (mean difference)", "SD of the differences", "bias"), "pct": ("Bias (mean difference, %)", "SD of the differences (%)", "bias"),
            "ratio": ("Mean ratio", "SD of the ratios", "mean"), "logratio": ("Geometric mean ratio", "SD of the log ratios", "from logs: mean")}[mode]
    rows = [[name[0], g(bias_t), ci(bias - t * se_b, bias + t * se_b)], [name[1], g(sd), ""],
            [f"Lower limit of agreement ({name[2]} − 1.96 SD)", g(lo_t), ci(lo - t * se_l, lo + t * se_l)], [f"Upper limit of agreement ({name[2]} + 1.96 SD)", g(hi_t), ci(hi - t * se_l, hi + t * se_l)],
            ["Slope of difference against mean" if mode in ("diff", "pct") else "Slope of ratio against mean" if mode == "ratio" else "Slope of log ratio against mean", g(reg.slope, 4), p_text(reg.pvalue)], ["Number of pairs", g(n), ""]]
    dshow = np.exp(d) if mode == "logratio" else d
    checks = [(reg.pvalue >= ALPHA, "No proportional bias: the difference does not change with the size of the values." if reg.pvalue >= ALPHA else f"Proportional bias: the difference changes with the size of the values ({p_text(reg.pvalue)}); try differences as % of the mean.")]
    if n >= 3:
        sw = st.shapiro(d)
        checks.append((sw.pvalue > ALPHA, f"The differences {'look' if sw.pvalue > ALPHA else 'do not look'} normally distributed (Shapiro-Wilk {p_text(sw.pvalue)}); the limits assume they are."))
    def draw(ax):
        ax.plot(m, dshow, "o", ms=3.5, color=COLORS[0])
        for v, ls, lab in ((bias_t, "-", f"{'Bias' if mode in ('diff', 'pct') else 'Mean'} {g(bias_t, 3)}"), (lo_t, "--", f"−1.96 SD {g(lo_t, 3)}"), (hi_t, "--", f"+1.96 SD {g(hi_t, 3)}")):
            ax.axhline(v, color="#3A4655", lw=0.9, ls=ls)
            ax.text(max(m), v, f" {lab}", va="bottom", ha="right", fontsize=7, color="#3A4655")
        if mode == "diff":
            ax.axhline(0, color="#B8C0CA", lw=0.6)
        ax.set_xlabel(f"Mean of {na} and {nb}"[:40]); ax.set_ylabel("Difference" if mode == "diff" else "Difference (%)" if mode == "pct" else "Ratio")
    plot = small_plot("Bland-Altman plot", draw, 95, 70)
    from .tools import new_table
    tb = new_table(table, f"{table.get('name', 'Data')} Bland-Altman", [what], m.tolist(), [dshow.tolist()], x_title=f"Mean of {na} and {nb}", y_title="Difference" if mode == "diff" else "Difference (%)" if mode == "pct" else "Ratio")
    lead = {"diff": "Bias", "pct": "Bias", "ratio": "Mean ratio", "logratio": "Geometric mean ratio"}[mode]
    how = {"diff": "", "pct": "", "ratio": ", the mean and SD of the ratios", "logratio": ", from the logarithms of the ratios, back-transformed"}[mode]
    return result("Bland-Altman", f"{lead} {g(bias_t, 4)}{unit}; 95% limits of agreement {g(lo_t, 4)} to {g(hi_t, 4)}{unit} ({what}).", [{"name": "Summary", "tables": [{"title": f"Agreement of {na} and {nb}", "columns": ["", "Value", "95% CI"], "rows": rows}]}],
                  checks, plots=[plot], table=tb,
                  methods=f"Agreement between {na} and {nb} was assessed by Bland-Altman analysis ({what}{how}); limits of agreement are {'bias' if mode in ('diff', 'pct') else 'mean'} ± 1.96 SD, with 95% CIs after Bland and Altman (1999), in Datum Plot.",
                  legend="Bland-Altman plot: the solid line is the bias, dashed lines the 95% limits of agreement.",
                  code="import numpy as np\nd = b - a; m = (a + b) / 2\nbias, sd = d.mean(), d.std(ddof=1)\nprint(bias, bias - 1.96 * sd, bias + 1.96 * sd)")


def roc(table, ks, o):
    """ROC curve of a test: the first data set holds the values of the controls (negatives), the second of
    the patients or failures (positives). AUC with its SE (Hanley & McNeil) and the best cut-off (Youden)."""
    if len(ks) < 2:
        raise ValueError("Choose two data sets: the controls (negatives) first, then the cases (positives).")
    neg, pos = (np.array([a for a, _ in values(table, k)], float) for k in ks[:2])
    if len(neg) < 2 or len(pos) < 2:
        raise ValueError("Each group needs at least two values.")
    higher = o.get("direction", "higher") == "higher"
    s_neg, s_pos = (neg, pos) if higher else (-neg, -pos)
    cuts = np.unique(np.concatenate([s_neg, s_pos]))[::-1]
    sens = np.array([0.0] + [float(np.mean(s_pos >= c)) for c in cuts])
    fpr = np.array([0.0] + [float(np.mean(s_neg >= c)) for c in cuts])
    U = st.mannwhitneyu(s_pos, s_neg, alternative="two-sided")
    auc = float(U.statistic) / (len(pos) * len(neg))
    # 0.4.31: the AUC's SE by DeLong et al. (1988, R's pROC; the default) or Hanley & McNeil (1982), the user's choice
    how = "hanley" if o.get("aucci") == "hanley" else "delong"
    if how == "delong":
        psi = (s_pos[:, None] > s_neg[None, :]) + 0.5 * (s_pos[:, None] == s_neg[None, :])
        v10, v01 = psi.mean(axis=1), psi.mean(axis=0)
        se = math.sqrt(np.var(v10, ddof=1) / len(pos) + np.var(v01, ddof=1) / len(neg))
    else:
        q1, q2 = auc / (2 - auc), 2 * auc * auc / (1 + auc)
        se = math.sqrt((auc * (1 - auc) + (len(pos) - 1) * (q1 - auc * auc) + (len(neg) - 1) * (q2 - auc * auc)) / (len(pos) * len(neg)))
    who = "DeLong" if how == "delong" else "Hanley & McNeil"
    p = mw_p(s_neg, s_pos)[1]  # 0.4.35: exact as R's wilcox.test when it can be
    j = int(np.argmax(sens[1:] - fpr[1:])) + 1
    best = cuts[j - 1] if higher else -cuts[j - 1]
    rows = [["Area under the ROC curve (AUC)", g(auc, 4), ci_text(max(0.0, auc - Z95 * se), min(1.0, auc + Z95 * se))], [f"Std. error ({who})", g(se, 3), ""],
            ["P value (AUC = 0.5, Mann-Whitney)", pv(p), ""], ["Best cut-off (Youden)", f"{'≥' if higher else '≤'} {g(best)}", ""],
            ["  Sensitivity at the cut-off", f"{g(100 * sens[j], 4)}%", ""], ["  Specificity at the cut-off", f"{g(100 * (1 - fpr[j]), 4)}%", ""], ["Controls, cases", f"{len(neg)}, {len(pos)}", ""]]
    cut_rows = [[f"{'≥' if higher else '≤'} {g(c if higher else -c)}", f"{g(100 * s_, 4)}%", f"{g(100 * (1 - f_), 4)}%", g(s_ / f_, 3) if f_ > 0 else "∞"] for c, s_, f_ in zip(cuts, sens[1:], fpr[1:])][:60]
    plot = small_plot("ROC curve", lambda ax: (ax.plot(100 * fpr, 100 * sens, color=COLORS[0], lw=1.6, drawstyle="steps-post"), ax.plot([0, 100], [0, 100], color="#B8C0CA", lw=0.8, ls="--"),
                                                ax.plot(100 * fpr[j], 100 * sens[j], "o", color=COLORS[3], ms=5), ax.set_xlabel("100 − specificity (%)"), ax.set_ylabel("Sensitivity (%)"),
                                                ax.set_xlim(0, 100), ax.set_ylim(0, 102), ax.set_aspect("equal")), 80, 80)
    from .tools import new_table
    tb = new_table(table, f"{table.get('name', 'Data')} ROC", ["ROC curve"], (100 * fpr).tolist(), [(100 * sens).tolist()], x_title="100 − specificity (%)", y_title="Sensitivity (%)")
    return result("ROC curve", f"AUC = {g(auc, 3)} (95% CI {rows[0][2]}), {p_text(p)}; best cut-off {rows[3][1]} (sensitivity {rows[4][1]}, specificity {rows[5][1]}).",
                  [{"name": "Summary", "tables": [{"title": f"{name_of(table, ks[1])} (cases) against {name_of(table, ks[0])} (controls)", "columns": ["", "Value", "95% CI"], "rows": rows}]},
                   {"name": "Cut-offs", "tables": [{"title": "Sensitivity and specificity at each cut-off", "columns": ["Positive if", "Sensitivity", "Specificity", "Likelihood ratio"], "rows": cut_rows}]}],
                  [(None, f"Values {'above' if higher else 'below'} the cut-off count as positive; change the direction if the test works the other way.")], plots=[plot], table=tb,
                  methods=f"The ROC curve was computed from the values of the controls and cases; the AUC equals the Mann-Whitney U statistic over n1·n2, with its standard error after {'DeLong et al. (1988)' if how == 'delong' else 'Hanley and McNeil (1982)'}, in Datum Plot (SciPy).",
                  code="from scipy import stats\nU = stats.mannwhitneyu(cases, controls)\nauc = U.statistic / (len(cases) * len(controls))")
