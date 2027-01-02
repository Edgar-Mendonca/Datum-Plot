"""Help › Verification (J4, 0.7.0): the NIST Statistical Reference Datasets (StRD, public domain, www.itl.nist.gov/
div898/strd) run through the app's own analyses, each result compared with its certified value.

Each value is scored by the digits that agree: LRE = −log10(|got − certified| / |certified|) (the absolute error when
the certified value is 0), at most the digits NIST gives. A case passes when every value reaches its group's bar. The
data files ship with the app (datum/nist/*.dat, as published); `run()` reads them, runs the analyses and returns the
cases and a plain-text report."""
import math
import os
import re
import warnings

import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "nist")
# name → (group, analysis, options); the groups in the order NIST lists them
LINEAR = dict(zip("Norris Pontius NoInt1 NoInt2 Filip Longley Wampler1 Wampler2 Wampler3 Wampler4 Wampler5".split(),  # not text
                  ("line", 2, "origin", "origin", 10, "multi", 5, 5, 5, 5, 5)))
UNIV = "PiDigits Lottery Lew Mavro Michelso NumAcc1 NumAcc2 NumAcc3 NumAcc4".split()  # not text
ANOVA = "SiRstv SmLs01 SmLs02 SmLs03 AtmWtAg SmLs04 SmLs05 SmLs06 SmLs07 SmLs08 SmLs09".split()  # not text
MCMC = "mcmc01 mcmc02 mcmc03 mcmc04 mcmc05 mcmc06".split()  # not text
# NIST's MCMC index page rates 03–04 Average and 05–06 Higher; the data files all say Lower: the index page is kept
LEVELS = dict(zip(MCMC, "Lower Lower Average Average Higher Higher".split()))  # not text
NLS = ("Misra1a Chwirut2 Chwirut1 Lanczos3 Gauss1 Gauss2 DanWood Misra1b Kirby2 Hahn1 MGH17 Lanczos1 Lanczos2 Gauss3 "  # not text
       "Misra1c Misra1d Roszman1 ENSO MGH09 Nelson Thurber BoxBOD Rat42 MGH10 Eckerle4 Rat43 Bennett5").split()  # not text
# the digits a value must reach: summary statistics, linear regression and ANOVA are direct computations (linear
# regression 6, as a polynomial's powers of X are nearly parallel); a nonlinear fit stops at a tolerance, so its
# estimates and sums of squares need 5 digits and the standard errors 4
BAR = {"Summary statistics": 9, "Linear regression": 6, "One-way ANOVA": 7, "Bayesian estimate of a mean": 9}
# cases whose data hold fewer digits than a computer number can carry through: the bar they can reach, and why
LIMITS = {
    "SmLs07": (3, "The values have 13 digits before the decimal point; a computer number keeps about 16, so only 3 to 4 digits of the differences between groups survive."),
    "Lanczos1": (2, "The data fit the model to about 1e-13, so the residuals, and the standard errors and sums of squares made from them, keep only 2 to 3 digits in a computer number."),
}
LIMITS["SmLs08"] = LIMITS["SmLs09"] = LIMITS["SmLs07"]
LIMITS["NumAcc4"] = (8, "The values differ from each other only in their eighth digit (10000000.2 and so on); a computer number keeps about 16, so about 8 digits of their spread survive.")
NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][-+]?\d+)?").pattern


def lines(name):
    with open(os.path.join(HERE, name + ".dat"), encoding="latin-1") as f:
        return f.read().split("\n")


def data(L):
    m = re.search(r"Data\s*\(?:?\s*\(?lines\s+(\d+)\s+to\s+(\d+)", "\n".join(L[:20]))
    a, b = int(m.group(1)), int(m.group(2))
    return [[float(v) for v in l.split()] for l in L[a - 1:b] if l.strip()]


def level(L):
    m = re.search(r"(Lower|Average|Higher) Level of Difficulty", "\n".join(L))  # not text
    return m.group(1) if m else ""


def digits(cert):
    """The significant digits NIST gives for a value (at most 15; 15 for an exact value or zero)."""
    if "exact" in cert or float(re.sub(r"\s*\(.*", "", cert)) == 0:
        return 15
    s = re.sub(r"[EeDd].*$", "", cert.lstrip("+-")).replace(".", "").lstrip("0")
    return min(15, max(1, len(s)))


def lre(got, cert, most):
    if got is None or not isinstance(got, (int, float)) or not math.isfinite(got):
        return 0.0
    c = float(re.sub(r"\s*\(.*", "", cert))
    err = abs(got - c) / abs(c) if c != 0 else abs(got)
    return float(most) if err == 0 else max(0.0, min(float(most), -math.log10(err)))


def pick(r, tab, row, col=1, title=None):
    """A full-precision value from an analysis result: the first table (with `title` in its title) in `tab` whose
    first column is `row`."""
    for t in r["tabs"]:
        if t["name"] != tab:
            continue
        for tb in t["tables"]:
            if title and title not in tb.get("title", ""):
                continue
            for cells, vals in zip(tb["rows"], tb.get("values") or []):
                if cells and cells[0] == row and col < len(vals):
                    return vals[col]
    return None


def table_xy(rows, ycol=0, xcol=1):
    return {"kind": "xy", "rows": len(rows), "excluded": [], "rowTitles": [], "sets": [{"title": "y", "entry": "rep", "reps": 1}],
            "cols": [[r[xcol] for r in rows], [r[ycol] for r in rows]]}


def univariate(name, L):
    from . import analysis
    vals = [v for r in data(L) for v in r]
    T = {"kind": "column", "rows": len(vals), "excluded": [], "rowTitles": [], "sets": [{"title": name, "entry": "rep", "reps": 1}], "cols": [[None] * len(vals), vals]}
    r = analysis.run("describe", T, [0], {})
    text = "\n".join(L)
    out = []
    for label, pat, row in (("Mean", r"ybar:\s*(" + NUM + r"(?:\s*\(exact\))?)", "Mean"), ("Standard deviation", r"\bs:\s*(" + NUM + r"(?:\s*\(exact\))?)", "Std. deviation")):  # not text
        c = re.search(pat, text).group(1)
        out.append((label, c, pick(r, "Summary", row)))
    return "Descriptive statistics", out


def linear(name, L):
    from . import analysis
    rows, how = data(L), LINEAR[name]
    text = "\n".join(L)
    est = re.findall(r"^\s*B(\d+)\s+(" + NUM + r")\s+(" + NUM + ")", text, re.M)
    sd = re.search(r"Standard Deviation\s+(" + NUM + ")", text).group(1)
    r2 = re.search(r"R-Squared\s+(" + NUM + ")", text).group(1)
    out = []
    if how == "multi":
        k = len(rows[0])
        T = {"kind": "multi", "rows": len(rows), "excluded": [], "rowTitles": [], "sets": [{"title": "y" if j == 0 else f"x{j}", "entry": "rep", "reps": 1} for j in range(k)],
             "cols": [[None] * len(rows)] + [[r[j] for r in rows] for j in range(k)]}
        r = analysis.run("multireg", T, [], {})
        names = ["Intercept"] + [f"x{j}" for j in range(1, k)]
        for (i, b, s) in est:
            out += [(f"B{i}", b, pick(r, "Summary", names[int(i)])), (f"SE of B{i}", s, pick(r, "Summary", names[int(i)], 2))]
        out += [("Residual SD", sd, pick(r, "Summary", "Residual SD (Sy.x)")), ("R squared", r2, pick(r, "Summary", "R squared"))]
        return "Multiple linear regression", out
    o = {"model": "line"} if how == "line" else {"model": "origin"} if how == "origin" else {"model": "poly", "order": how}
    r = analysis.run("linear", table_xy(rows), [0], o)
    row = {"line": {"0": "Y-intercept", "1": "Slope"}, "origin": {"1": "Slope"}}.get(how)
    for (i, b, s) in est:
        key = row[i] if row else f"B{i}"
        out += [(f"B{i}", b, pick(r, "Summary", key)), (f"SE of B{i}", s, pick(r, "Summary", key, 2))]
    out += [("Residual SD", sd, pick(r, "Summary", "Sy.x")), ("R squared", r2, pick(r, "Summary", "R squared"))]
    what = {"line": "Linear regression (straight line)", "origin": "Linear regression through the origin"}.get(how, f"Polynomial regression (order {how})")
    return what, out


def anova(name, L):
    from . import analysis
    groups = {}
    for g, v in data(L):
        groups.setdefault(g, []).append(v)
    n = max(len(v) for v in groups.values())
    T = {"kind": "column", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": f"{g:g}", "entry": "rep", "reps": 1} for g in groups],
         "cols": [[None] * n] + [v + [None] * (n - len(v)) for v in groups.values()]}
    r = analysis.run("anova", T, list(range(len(groups))), {})
    text = "\n".join(L)
    b = re.search(r"^Between.*$", text, re.M).group(0).split()[-4:]
    w = re.search(r"^Within.*$", text, re.M).group(0).split()[-3:]
    r2 = re.search(r"R-Squared\s+(" + NUM + ")", text).group(1)
    tb, rs = "Treatment (between columns)", "Residual (within columns)"
    out = [("Between-groups SS", b[1], pick(r, "Summary", tb, 1, "ANOVA table")), ("Between-groups MS", b[2], pick(r, "Summary", tb, 3, "ANOVA table")),
           ("F", b[3], pick(r, "Summary", tb, 4, "ANOVA table")), ("Within-groups SS", w[1], pick(r, "Summary", rs, 1, "ANOVA table")),
           ("Within-groups MS", w[2], pick(r, "Summary", rs, 3, "ANOVA table")), ("R squared", r2, pick(r, "Summary", "R squared (η²)"))]
    return "One-way ANOVA", out


def bayesian(name, L):
    """0.7.2: NIST's MCMC cases: the posterior of μ and σ from Descriptive statistics' Bayesian estimate. The spread
    (the posterior SDs and σ) keeps only 16 − k digits when the values share k leading digits, as the file says."""
    from . import analysis
    vals = [v for r in data(L) for v in r]
    T = {"kind": "column", "rows": len(vals), "excluded": [], "rowTitles": [], "sets": [{"title": name, "entry": "rep", "reps": 1}], "cols": [[None] * len(vals), vals]}
    r = analysis.run("describe", T, [0], {"bayes": True})
    text = "\n".join(L)
    k = int(re.search(r"(\d+)\s+Constant Leading Digits", text).group(1))
    rows = (("Posterior mean of mu", "Posterior mean of the mean"), ("Posterior standard deviation of mu", "Posterior SD of the mean"),  # not text
            ("2.5% posterior quantile of mu", "2.5% quantile of the mean"), ("50.0% posterior quantile of mu", "Median of the mean"),  # not text
            ("97.5% posterior quantile of mu", "97.5% quantile of the mean"), ("Posterior mean of sigma", "Posterior mean of the SD"),  # not text
            ("Posterior standard deviation of sigma", "Posterior SD of the SD"), ("2.5% posterior quantile of sigma", "2.5% quantile of the SD"),  # not text
            ("50.0% posterior quantile of sigma", "Median of the SD"), ("97.5% posterior quantile of sigma", "97.5% quantile of the SD"))  # not text
    out = []
    for nist, mine in rows:
        c = re.search(re.escape(nist) + r"\s+(" + NUM + ")", text).group(1)
        cap = 16 - k if ("sigma" in nist or "deviation" in nist) else None
        out.append((mine, c, pick(r, "Summary", mine, 1, "Bayesian"), cap))
    return "Bayesian estimate of a mean and SD (Descriptive statistics)", out, "", (f"The values share {k} leading digits; a computer number keeps about 16, so about {16 - k} digits of their spread survive." if k > 8 else "")


# ---------- 0.7.3: the NIST/SEMATECH e-Handbook of Statistical Methods, section 1.3.5 (worked examples) ----------
# The handbook prints rounded, single-precision results, so a value needs its printed digits less one (at most 5).
HB = "https://www.itl.nist.gov/div898/handbook/eda/section3/"  # not text


def hb_data(name):
    """A handbook data file (as published, saved as hb_<name>.dat: Windows does not tell NIST's Lew.dat from the
    handbook's lew.dat): the rows after the dashed line."""
    with open(os.path.join(HERE, "hb_" + name + ".dat"), encoding="latin-1") as f:
        L = f.read().split("\n")
    i = max(j for j, s in enumerate(L) if s.strip() and set(s.strip()) == {"-"})
    return [[float(v) for v in s.split()] for s in L[i + 1:] if s.strip()]


def hb_series(name, col=None):
    """A handbook series: one column, or (col None) every value in reading order, as Dataplot reads it."""
    rows = hb_data(name)
    return [v for r in rows for v in r] if col is None else [r[col] for r in rows]


def eda_case(name, sec, what, col, printed):
    """One univariate case study: the app's descriptive statistics, straight line on run order, autocorrelation and
    runs test, normality tests and Grubbs' test on the handbook's data."""
    from . import analysis as A
    y = hb_series(name, col)
    n = len(y)
    X = {"kind": "xy", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": "Y", "entry": "rep", "reps": 1}], "cols": [list(range(1, n + 1)), y]}
    d = A.run("describe", hb_column(y), [0], {})
    ln = A.run("linear", X, [0], {"model": "line"})
    ts = A.run("timeseries", X, [0], {"view": "acf", "lags": "5"})
    nm = A.run("normality", hb_column(y), [0], {})
    ol = A.run("outliers", hb_column(y), [0], {})
    got = [hb_cell(d, "Mean"), hb_cell(d, "Median"), hb_cell(d, "Std. deviation"), hb_cell(ln, "Y-intercept"), hb_cell(ln, "Slope"), hb_cell(ln, "Slope", 2),
           hb_cell(ln, "Sy.x"), hb_cell(ts, "1", 1), hb_cell(ts, "Z"), hb_cell(nm, "Anderson-Darling A2"), hb_cell(nm, "Normal probability plot correlation (PPCC)"),
           pick(ol, "Summary", "Y", 2, "Grubbs"), hb_cell(d, "Lower 95% CI of mean"), hb_cell(d, "Upper 95% CI of mean"), hb_cell(d, "Lower 95% CI of SD"), hb_cell(d, "Upper 95% CI of SD")]
    labels = ["Mean", "Median", "Standard deviation", "Straight line on run order: B0", "B1 (slope)", "SE of B1", "Residual SD", "Lag-1 autocorrelation",
              "Runs test Z", "Anderson-Darling A²", "Normal PPCC", "Grubbs' G", "Lower 95% CI of mean", "Upper 95% CI of mean", "Lower 95% CI of SD", "Upper 95% CI of SD"]
    tied = int(np.sum(np.asarray(y) == np.median(y)))  # the runs test with values equal to the median depends on a convention
    return [(lab, c, gv) for lab, c, gv in zip(labels, printed.split(), got) if c != "-" and not (tied and lab == "Runs test Z")]


def hb_column(vals, title="Y"):
    return {"kind": "column", "rows": len(vals), "excluded": [], "rowTitles": [], "sets": [{"title": title, "entry": "rep", "reps": 1}], "cols": [[None] * len(vals), list(vals)]}


def hb_groups(groups, titles):
    n = max(len(v) for v in groups)
    return {"kind": "column", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": s, "entry": "rep", "reps": 1} for s in titles],
            "cols": [[None] * n] + [list(v) + [None] * (n - len(v)) for v in groups]}


def hb_cell(r, row, col=1, title=None):
    v = pick(r, "Summary", row, col, title)
    return v if v is not None else pick(r, "ANOVA", row, col, title)


def handbook_cases():
    """(name, section, what, run) for each worked example whose data and results the handbook publishes."""
    from . import analysis as A
    gear = hb_data("gear")
    gear_t = hb_groups([[y for y, b in gear if b == k] for k in range(1, 11)], [str(k) for k in range(1, 11)])
    jah = hb_data("jahanmi2")
    auto = hb_data("auto83b")
    lew = [r[0] for r in hb_data("lew")]
    zarr = [r[0] for r in hb_data("zarr13")]

    def zarr_summary():
        r = A.run("describe", hb_column(zarr), [0], {})
        return [("Mean", "9.261460", hb_cell(r, "Mean")), ("Standard deviation", "0.022789", hb_cell(r, "Std. deviation")),
                ("Lower 95% CI of mean", "9.258242", hb_cell(r, "Lower 95% CI of mean")), ("Upper 95% CI of mean", "9.264679", hb_cell(r, "Upper 95% CI of mean"))]

    def zarr_t():
        r = A.run("ttest", hb_column(zarr), [0], {"test": "one", "mu": 5})
        return [("t", "2611.284", pick(r, "Summary", "Y", 3))]

    def two(groups, titles, welch=False):
        return A.run("ttest", hb_groups(groups, titles), [0, 1], {"test": "unpaired", "welch": welch})

    def auto_t():
        r = two([[a for a, _ in auto], [b for _, b in auto if b != -999]], ["U.S. cars", "Japanese cars"])
        return [("t", "12.62059", hb_cell(r, "t, df")), ("Mean of U.S. cars", "20.14458", hb_cell(r, "Mean of U.S. cars")), ("Mean of Japanese cars", "30.48101", hb_cell(r, "Mean of Japanese cars"))]

    def jah_f():
        r = two([[x[4] for x in jah if x[13] == 1], [x[4] for x in jah if x[13] == 2]], ["Batch 1", "Batch 2"])
        return [("F", "1.123037", hb_cell(r, "F test (equal SDs?)")), ("Mean of Batch 1", "688.9987", hb_cell(r, "Mean of Batch 1")), ("Mean of Batch 2", "611.1559", hb_cell(r, "Mean of Batch 2"))]

    def gear_anova():
        r = A.run("anova", gear_t, list(range(10)), {})
        tb, rs = "Treatment (between columns)", "Residual (within columns)"
        out = [("Between-batch SS", "0.000729", hb_cell(r, tb, 1, "ANOVA table")), ("Within-batch SS", "0.003174", hb_cell(r, rs, 1, "ANOVA table")),
               ("Between-batch MS", "0.000081", hb_cell(r, tb, 3, "ANOVA table")), ("Within-batch MS", "0.000035", hb_cell(r, rs, 3, "ANOVA table")), ("F", "2.2969", hb_cell(r, tb, 4, "ANOVA table"))]
        means = "0.99800 0.99910 0.99540 0.99820 0.99190 0.99880 1.00150 1.00040 0.99830 0.99480".split()  # not text
        return out + [(f"Mean of batch {k + 1}", m, hb_cell(r, "Mean", k + 1, "Groups")) for k, m in enumerate(means)]

    def gear_bartlett():
        return [("Bartlett's T", "20.78580", hb_cell(A.run("anova", gear_t, list(range(10)), {}), "Bartlett's test (equal SDs?)"))]

    def gear_levene():
        return [("Levene's W (median)", "1.705910", hb_cell(A.run("anova", gear_t, list(range(10)), {}), "Brown-Forsythe test (equal SDs?)"))]

    def jah_nway():
        n = len(jah)
        T = {"kind": "multi", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": s, "entry": "rep", "reps": 1} for s in ("Strength", "Table speed", "Down feed rate", "Wheel grit", "Batch")],
             "cols": [[None] * n] + [[x[c] for x in jah] for c in (4, 5, 6, 7, 13)]}
        r = A.run("nway", T, [0, 1, 2, 3, 4], {"y": 0, "order": "1"})
        ss = (("Table speed", "26672.73", "6.7080"), ("Down feed rate", "11524.05", "2.8982"), ("Wheel grit", "14380.63", "3.6166"), ("Batch", "727143.1", "182.8703"))
        return [(f"SS {f}", s, hb_cell(r, f, 1)) for f, s, _ in ss] + [("SS residual", "1888732", hb_cell(r, "Residual", 1))] + [(f"F {f}", F, hb_cell(r, f, 4)) for f, _, F in ss]

    def lew_acf():
        X = {"kind": "xy", "rows": len(lew), "excluded": [], "rowTitles": [], "sets": [{"title": "Deflection", "entry": "rep", "reps": 1}], "cols": [list(range(1, len(lew) + 1)), lew]}
        r = A.run("timeseries", X, [0], {"view": "acf", "lags": "10"})
        acf = "-0.31 -0.74 0.77 0.21 -0.90 0.38 0.63 -0.77 -0.12 0.82".split()  # not text
        return [(f"Autocorrelation at lag {k + 1}", a, hb_cell(r, str(k + 1), 1)) for k, a in enumerate(acf)]

    def lew_runs():
        X = {"kind": "xy", "rows": len(lew), "excluded": [], "rowTitles": [], "sets": [{"title": "Deflection", "entry": "rep", "reps": 1}], "cols": [list(range(1, len(lew) + 1)), lew]}
        return [("Runs test Z", "2.6938", hb_cell(A.run("timeseries", X, [0], {"view": "acf", "lags": "10"}), "Z"))]

    def grubbs():
        r = A.run("outliers", hb_column([199.31, 199.53, 200.19, 200.82, 201.92, 201.95, 202.18, 245.57]), [0], {})
        return [("Grubbs' G", "2.4687", pick(r, "Summary", "Y", 2, "Grubbs"))]

    def load_cell():  # 0.7.5: 4.6.1.10, the quadratic calibration of NIST's Pontius data, used for a new deflection
        from .verify import data as strd, lines
        rows = strd(lines("Pontius"))
        n = len(rows)
        T = {"kind": "xy", "rows": n + 1, "excluded": [], "rowTitles": [""] * n + ["New"], "sets": [{"title": "Deflection", "entry": "rep", "reps": 1}, {"title": "Unknown", "entry": "rep", "reps": 1}],
             "cols": [[r[1] for r in rows] + [None], [r[0] for r in rows] + [None], [None] * n + [1.239722]]}
        r = A.run("calibration", T, [0, 1], {"model": "quadratic"})
        import scipy.stats as st
        sx0 = pick(r, "Calibration", "New", 4, "Unknown")
        return [("Load for a deflection of 1.239722", "1705106", pick(r, "Calibration", "New", 3, "Unknown")),
                ("Half-width of its 95% interval", "593", None if sx0 is None else sx0 * float(st.t.ppf(0.975, n - 3)))]

    def pipeline(weighted):  # 0.7.5: 4.6.2.3 and 4.6.2.5, the Alaska pipeline defects, plain and weighted 1/X^1.5
        b = hb_data("berger1")
        X = {"kind": "xy", "rows": len(b), "excluded": [], "rowTitles": [], "sets": [{"title": "Field", "entry": "rep", "reps": 1}], "cols": [[r[1] for r in b], [r[0] for r in b]]}
        r = A.run("linear", X, [0], {"model": "line", **({"weight": "xpower", "wpower": 1.5} if weighted else {})})
        vals = ("2.35234 0.54312 0.80636 0.02265 0.36459" if weighted else "4.99368 1.12566 0.73111 0.02455 6.08092").split()  # not text
        got = [hb_cell(r, "Y-intercept"), hb_cell(r, "Y-intercept", 2), hb_cell(r, "Slope"), hb_cell(r, "Slope", 2), hb_cell(r, "Sy.x")]
        return list(zip(["B0", "SE of B0", "B1", "SE of B1", "Residual SD"], vals, got))

    def multi(cols, titles):
        n = len(cols[0])
        return {"kind": "multi", "rows": n, "excluded": [], "rowTitles": [], "sets": [{"title": s, "entry": "rep", "reps": 1} for s in titles], "cols": [[None] * n] + [list(c) for c in cols]}

    def ceramic():  # 0.7.6: 5.4.7.1, a 2^5 full factorial, the model up to three-factor interactions (N-way ANOVA, order 3)
        d = hb_data("ceramic")
        f = ["Speed", "Feed", "Grit", "Direction", "Batch"]  # not text
        r = A.run("nway", multi([[x[5] for x in d]] + [[x[j] for x in d] for j in range(5)], ["Strength"] + f), list(range(6)), {"y": 0, "order": "3"})
        ss = ("1 894.33|2 3497.20|1 2 4872.57|3 12663.96|1 3 1838.76|2 3 307.46|1 2 3 357.05|4 315132.65|1 4 1637.21|2 4 1972.71|1 2 4 5895.62|3 4 3158.34|1 3 4 2.12|2 3 4 44.49|"  # not text
              "5 33653.91|1 5 465.05|2 5 199.15|1 2 5 144.71|3 5 29.36|1 3 5 30.36|2 3 5 25.58|4 5 1328.83|1 4 5 544.58|2 4 5 167.31|3 4 5 32.46").split("|")  # not text
        out = [(k, v, hb_cell(r, k, 1, "Goodness")) for k, v in (("R²", "0.995127"), ("Adjusted R²", "0.974821"), ("Residual SD (root mean square error)", "17.81632"), ("Mean of the response", "546.8959"))]
        for item in ss:
            *js, v = item.split()
            term = " × ".join(f[int(j) - 1] for j in js)
            out.append((f"SS {term}", v, hb_cell(r, term, 1, "ANOVA table")))
        return out

    def catapult():  # 0.7.6: 5.4.7.2, a 2^(5-1) design with centre points: coefficients (half the effects) and their SEs
        with open(os.path.join(HERE, "hb_catapult.dat"), encoding="latin-1") as fh:
            L = fh.read().split("\n")
        i = max(j for j, s in enumerate(L) if s.strip() and set(s.strip()) == {"-"})
        d = [[float(v) for v in s.split()[:11]] for s in L[i + 1:] if s.strip()]
        f = ["h", "s", "b", "l", "e"]  # not text
        r = A.run("doe", multi([[x[j] for x in d] for j in range(6, 11)] + [[x[0] for x in d]], f + ["Distance"]), list(range(6)), {})
        coef = ("h 13.4844 3.3196|s -11.0781 3.3196|b 19.4125 2.9691|l 20.1406 3.3196|e 12.0469 3.3196|h s -2.7656 3.3196|h b 4.6406 3.3196|h l 4.7031 3.3196|"  # not text
                "h e 0.1094 3.3196|s b -3.1719 3.3196|s l -1.1094 3.3196|s e 2.6719 3.3196|b l 7.6094 3.3196|b e 2.8281 3.3196|l e 3.1406 3.3196").split("|")  # not text
        out = [("Intercept", "57.5375", hb_cell(r, "Intercept", 1, "Model")), ("R²", "0.9709", hb_cell(r, "R²", 1, "Model")), ("Adjusted R²", "0.8619", hb_cell(r, "Adjusted R²", 1, "Model")),
               ("Residual SD", "13.28", hb_cell(r, "Residual SD", 1, "Model"))]
        for item in coef:
            *js, c, s = item.split()
            term = " × ".join(js)
            out += [(f"Coefficient {term}", c, hb_cell(r, term, 2, "Effects")), (f"SE of {term}", s, hb_cell(r, term, 4, "Effects"))]
        return out

    def improve():  # 0.7.6: 5.4.7.3, a response surface in two factors (Surface fit, full quadratic, coded units)
        d = hb_data("improve")
        r = A.run("surface", multi([[x[5] for x in d], [x[6] for x in d], [x[3] for x in d]], ["Pressure", "H2/WF6", "Uniformity"]), [0, 1, 2], {"model": "quad"})
        est = (("1", "Intercept", "5.86613", "0.41773"), ("x", "Pressure", "-1.90967", "0.36103"), ("y", "H2/WF6", "-0.22408", "0.36103"),  # not text
               ("xy", "Pressure × H2/WF6", "1.68617", "0.71766"), ("x²", "Pressure²", "0.13373", "0.60733"), ("y²", "(H2/WF6)²", "0.03373", "0.60733"))  # not text
        out = []
        for key, lab, c, s in est:
            out += [(lab, c, hb_cell(r, key, 1)), (f"SE of {lab}", s, hb_cell(r, key, 2))]
        return out + [(k, v, hb_cell(r, k, 1, "Goodness")) for k, v in (("R²", "0.8716"), ("Adjusted R²", "0.7431"), ("Residual SD", "0.7235"))]

    def aerosol(ma):  # 0.7.7: 6.6.2.3, the differenced particle sizes as AR(2) or MA(1) with a constant (ARIMA with drift)
        y = [r[2] for r in hb_data("negiz4")]
        X = {"kind": "xy", "rows": len(y), "excluded": [], "rowTitles": [], "sets": [{"title": "Size", "entry": "rep", "reps": 1}], "cols": [list(range(1, len(y) + 1)), y]}
        r = A.run("timeseries", X, [0], {"view": "arima", "order": "0,1,1" if ma else "2,1,0", "drift": True})
        pars = (("drift", "-0.0051", "0.0114"), ("ma.L1", "-0.3921", "0.0366")) if ma else (("drift", "-0.0050", "0.0119"), ("ar.L1", "-0.4064", "0.0419"), ("ar.L2", "-0.1649", "0.0419"))  # not text
        out = []
        for key, v, s in pars:
            out += [(key, v, pick(r, "Summary", key, 1, "Parameters")), (f"SE of {key}", s, pick(r, "Summary", key, 2, "Parameters"))]
        return out + [("Residual SD", "0.4434" if ma else "0.4423", hb_cell(r, "Residual SD (σ)"))]

    def fatigue():  # 0.7.7: 1.4.2.9, fatigue life of aluminium specimens: maximum-likelihood gamma, Birnbaum-Saunders, 3-parameter Weibull
        b = hb_series("birnsaun")
        r = A.run("distfit", hb_column(b, "Cycles"), [0], {"dists": ["gamma", "birnbaum", "weibull3"], "mc": 0})
        want = (("Gamma", "shape", "11.85"), ("Gamma", "rate", "0.00846"), ("Birnbaum-Saunders (fatigue life)", "shape", "0.310"), ("Birnbaum-Saunders (fatigue life)", "scale", "1337"),  # not text
                ("Weibull (3-parameter)", "location", "181"), ("Weibull (3-parameter)", "shape", "3.43"), ("Weibull (3-parameter)", "scale", "1357"))  # not text
        t = [tb for tab in r["tabs"] for tb in tab["tables"] if tb["title"] == "Parameters"][0]
        got = {(c[1], c[2]): v[3] for c, v in zip(t["rows"], t["values"])}
        return [(f"{d}: {p_}", c, got.get((d, p_))) for d, p_, c in want]

    def tolerance():  # 0.7.7: 7.2.6.3, the tolerance factors for N = 43, 90 % of the population, 99 % confidence
        k2, k1 = A.tolerance_factors(43, 0.90, 0.99)
        return [("k2, two-sided (Howe)", "2.217", k2), ("k1, one-sided (non-central t)", "1.8740", k1)]

    return [("ZARR13", "1.3.5.2", "Mean, SD and 95% confidence interval (heat flow meter)", zarr_summary),  # not text
            ("ZARR13", "1.3.5.2", "One-sample t-test against 5", zarr_t),  # not text
            ("AUTO83B", "1.3.5.3", "Two-sample t-test, equal SDs (car mileage)", auto_t),  # not text
            ("JAHANMI2", "1.3.5.9", "F test for equal variances (ceramic strength, two batches)", jah_f),  # not text
            ("GEAR", "1.3.5.4", "One-way ANOVA (gear diameter, ten batches)", gear_anova),  # not text
            ("GEAR", "1.3.5.7", "Bartlett's test for equal variances", gear_bartlett),  # not text
            ("GEAR", "1.3.5.10", "Levene's test for equal variances (median)", gear_levene),  # not text
            ("JAHANMI2", "1.3.5.5", "Four-factor ANOVA, main effects (ceramic strength)", jah_nway),  # not text
            ("LEW", "1.3.5.12", "Autocorrelation (beam deflection)", lew_acf),  # not text
            ("LEW", "1.3.5.13", "Runs test for randomness", lew_runs),  # not text
            ("Tietjen-Moore", "1.3.5.17.1", "Grubbs' test for an outlier (uranium isotope)", grubbs),  # not text
            ("Pontius", "4.6.1.10", "Quadratic calibration: load for a new deflection, with its 95% interval (load cell)", load_cell),  # not text
            ("BERGER1", "4.6.2.3", "Straight line (Alaska pipeline defects)", lambda: pipeline(False)),  # not text
            ("BERGER1", "4.6.2.5", "Straight line weighted 1/X^1.5 (Alaska pipeline defects)", lambda: pipeline(True)),  # not text
            ("CERAMIC", "5.4.7.1", "2^5 full factorial, model to three-factor interactions (ceramic strength)", ceramic),  # not text
            ("CATAPULT", "5.4.7.2", "2^(5-1) fractional factorial with centre points (catapult distance)", catapult),  # not text
            ("IMPROVE", "5.4.7.3", "Response surface, full quadratic in two factors (deposition uniformity)", improve),  # not text
            ("BIRNSAUN", "1.4.2.9", "Fatigue life: gamma, Birnbaum-Saunders and 3-parameter Weibull by maximum likelihood", fatigue),  # not text
            ("NEGIZ4", "6.6.2.3", "ARIMA(2,1,0) with drift (aerosol particle size)", lambda: aerosol(False)),  # not text
            ("NEGIZ4", "6.6.2.3", "ARIMA(0,1,1) with drift (aerosol particle size)", lambda: aerosol(True)),  # not text
            ("Tolerance factors", "7.2.6.3", "Normal tolerance factors: 90 % of the population with 99 % confidence, N = 43", tolerance)]  # not text


def model(L, left=False):
    """The NIST model as an equation in X, e.g. "b1*(1-exp(-b2*X))"; with `left`, (left side, right side) in Y and
    X1, X2 … (Nelson: "log(Y)", "b1 - b2*X1 * exp(-b3*X2)")."""
    text = "\n".join(L)
    m = re.search(r"^\s*((?:log\[)?y\]?)\s*=(.*?)\+\s*e\s*$", text, re.M | re.S)
    eq = " ".join(m.group(2).split()).replace("[", "(").replace("]", ")")
    eq = re.sub(r"\bx(\d)\b", r"X\1", re.sub(r"\bx\b", "X", eq))
    return (m.group(1).replace("[", "(").replace("]", ")").replace("y", "Y"), eq) if left else eq


def nonlinear(name, L, which):
    from . import analysis
    text = "\n".join(L)
    ps = re.findall(r"^\s*(b\d+)\s*=\s*(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + ")", text, re.M)
    ss = re.search(r"Residual Sum of Squares:\s*(" + NUM + ")", text).group(1)
    sd = re.search(r"Residual Standard Deviation:\s*(" + NUM + ")", text).group(1)
    lhs, eq = model(L, True)
    init = {p[0]: float(p[which]) for p in ps}
    rows = data(L)
    if len(rows[0]) > 2:  # 0.7.1: several X variables (Nelson): Multiple regression's nonlinear model
        k = len(rows[0])
        T = {"kind": "multi", "rows": len(rows), "excluded": [], "rowTitles": [], "sets": [{"title": "y" if j == 0 else f"x{j}", "entry": "rep", "reps": 1} for j in range(k)],
             "cols": [[None] * len(rows)] + [[r[j] for r in rows] for j in range(k)]}
        r = analysis.run("multireg", T, list(range(k)), {"model": "nonlinear", "y": 0, "equation": f"{lhs} = {eq}", "init": init})
    else:
        r = analysis.run("fit", table_xy(rows), [0], {"model": "custom", "equation": "Y = " + eq, "init": init})
    out = []
    for p in ps:
        out += [(p[0], p[3], pick(r, "Summary", p[0])), (f"SE of {p[0]}", p[4], pick(r, "Summary", p[0], 2))]
    out += [("Residual sum of squares", ss, pick(r, "Summary", "Sum of squares")), ("Residual SD", sd, pick(r, "Summary", "Sy.x"))]
    status = next((row[1] for t in r["tabs"][:1] for tb in t["tables"] for row in tb["rows"] if row and row[0] == "Fit status"), "")
    return f"Nonlinear fit from start {which}: {lhs} = {eq}", out, status


def case(group, name, run, bar):
    L = lines(name)
    status = ""
    cap, note = LIMITS.get(name, (None, ""))
    try:
        what, vals, *more = run(L)
        status, err = (more[0] if more else ""), ""
        if len(more) > 1 and more[1]:
            note = more[1]
    except Exception as e:  # a case that cannot run fails, with the reason
        what, vals, err = "", [], str(e) or type(e).__name__
    rows = []
    for label, cert, got, *own in vals:
        most = digits(cert)
        need = min(bar(label), most)
        if cap is not None and (group != "Nonlinear regression" or label.startswith(("SE", "Residual"))):
            need = min(need, cap)
        if own and own[0] is not None:  # the case's own limit for this value
            need = min(need, own[0])
        d = lre(got, cert, most)
        rows.append({"label": label, "certified": cert, "got": got, "digits": round(d, 1), "need": need, "pass": d >= need})
    ok = not err and bool(rows) and all(x["pass"] for x in rows)
    # a fit that did not pass but said so itself (did not converge, ambiguous) gave no wrong answer silently
    flagged = not ok and bool(status) and not status.startswith("Converged; uncertainty usable")
    return {"group": group, "name": name, "level": LEVELS.get(name) or level(L), "what": what, "error": err, "values": rows, "pass": ok,
            "digits": round(min((x["digits"] for x in rows), default=0.0), 1), "note": note, "status": status, "flagged": flagged}


HANDBOOK = "NIST/SEMATECH e-Handbook: worked examples"
EDA = "NIST/SEMATECH e-Handbook: case studies"
# 0.7.4: the univariate case studies of 1.4.2 (data, section, what, column (None: every value in reading order), values as
# printed: mean, median, SD, the straight line on run order B0, B1, SE of B1 and residual SD, lag-1 autocorrelation, runs Z,
# Anderson-Darling A², normal PPCC, Grubbs' G, 95% CI of the mean and of the SD; "" where the handbook does not print it, or
# where it is left out (see EDA_NOTES))
EDA_CASES = [  # not text
    ("randn", "1.4.2.1", "Normal random numbers", None, "-0.2935997E-02 -0.9300000E-01 1.021041 0.699127E-02 -0.396298E-04 0.3167E-03 1.02205 0.045 -1.0744 1.0612 0.996 3.368068 -0.09266 0.086779 0.961437 1.088585"),  # not text
    ("randu", "1.4.2.2", "Uniform random numbers", None, "0.5078304 0.5183650 0.2943252 0.522923 -0.602478E-04 0.9125E-04 0.2944917 - 0.2686 - 0.9771602 - 0.48197 0.533692 0.277144 0.313796"),  # not text
    ("randwalk", "1.4.2.3", "Random walk", 0, "3.216681 3.612030 2.078675 1.83351 0.552164E-02 0.5953E-03 1.9214 - -20.3239 - - - - - - -"),  # not text
    ("soulen", "1.4.2.4", "Josephson junction cryothermometry", None, "2898.562 2899.000 1.305 - 1.071E-03 2.409E-04 1.288 0.31 -13.4162 - 0.97484 2.729201 2898.465 2898.658 1.240007 1.377169"),  # not text
    ("lew", "1.4.2.5", "Beam deflections", 0, "-177.4350 -162.0000 277.3322 - - - 278.0313 -0.31 2.6938 - - - - - - -"),  # not text
    ("mavro", "1.4.2.6", "Filter transmittance", 0, "2.001857 2.0018 0.0004 2.00138 0.185E-04 0.3309E-05 0.3376404E-03 0.93 -5.3246 - - - 2.001735 2.001979 0.000359 0.000535"),  # not text
    ("dziuba1", "1.4.2.7", "Standard resistor", 3, "28.01634 28.02910 0.06349 27.9114 0.20967E-03 0.2092E-05 0.1909796E-01 0.97 -30.5629 - - - 28.0124 28.02029 0.060829 0.066407"),  # not text
    ("zarr13", "1.4.2.8", "Heat flow meter", 0, "9.261460 9.261952 0.022789 9.26699 -0.56412E-04 0.2878E-04 0.2262372E-01 0.281 -3.2306 - - 2.918673 9.258242 9.264679 0.02073 0.025307"),  # not text
]
TIES = ("Left out: the runs test. Some values equal the median, and the handbook does not say which side they count on; Datum Plot "
        "leaves them out and says how many.")
EDA_NOTES = {
    "1.4.2.2": "Left out: the lag-1 autocorrelation (printed as 0.03; the data give −0.031) and the Anderson-Darling statistic (5.765 printed; 5.720 here, which no usual form of the statistic turns into 5.765).",
    "1.4.2.4": "Left out: the Anderson-Darling statistic: the data are whole numbers with many ties, and the statistic then depends on how ties are handled (16.858 printed, 16.763 here). " + TIES,
    "1.4.2.6": TIES, "1.4.2.7": TIES, "1.4.2.8": TIES,
}


HB_LIMITS = {**{c[1]: (4, "Dataplot's printed values are single precision: about 4 digits survive in the sums over hundreds of values.") for c in EDA_CASES}, "1.3.5.5": (4, "The handbook's table comes from single-precision arithmetic, good to about 4 to 5 digits here: exact (rational) arithmetic on the published data gives SS 26673.39372 for table speed, where the handbook prints 26672.73.")}


def hb_case(data_name, sec, what, fn, group=None):
    """A handbook case: each value needs its printed significant digits less one (the handbook prints rounded,
    single-precision results), at most 5."""
    try:
        vals, err = fn(), ""
    except Exception as e:  # noqa: BLE001 (a case that cannot run fails, with the reason)
        vals, err = [], str(e) or type(e).__name__
    cap, note = HB_LIMITS.get(sec, (5, ""))
    note = " ".join(s for s in (note, EDA_NOTES.get(sec, "")) if s)
    rows = []
    for label, cert, got in vals:
        most = digits(cert)
        need = max(1, min(most - 1, cap))
        d = lre(got, cert, most)
        rows.append({"label": label, "certified": cert, "got": got, "digits": round(d, 1), "need": need, "pass": d >= need})
    ok = not err and bool(rows) and all(x["pass"] for x in rows)
    return {"group": group or HANDBOOK, "name": f"{data_name} ({sec})", "level": "", "what": what, "error": err, "values": rows, "pass": ok,
            "digits": round(min((x["digits"] for x in rows), default=0.0), 1), "note": " ".join(s for s in (note, f"Source: {HB} (section {sec}).") if s), "status": "", "flagged": False}


def run(groups=None):
    """Every case (or those of the groups named), in NIST's order, and a summary."""
    warnings.simplefilter("ignore")
    todo = []
    todo += [("Summary statistics", n, lambda L, n=n: univariate(n, L)) for n in UNIV]
    todo += [("Linear regression", n, lambda L, n=n: linear(n, L)) for n in LINEAR]
    todo += [("One-way ANOVA", n, lambda L, n=n: anova(n, L)) for n in ANOVA]
    todo += [("Bayesian estimate of a mean", n, lambda L, n=n: bayesian(n, L)) for n in MCMC]
    todo += [("Nonlinear regression", f"{n} (start {s})", lambda L, n=n, s=s: nonlinear(n, L, s)) for n in NLS for s in (1, 2)]
    cases = []
    for group, label, fn in todo:
        if groups and group not in groups:
            continue
        name = label.split(" (")[0]
        bar = (lambda lab, g=group: BAR[g]) if group in BAR else (lambda lab: 4 if lab.startswith("SE of") else 5)
        c = case(group, name, fn, bar)
        c["name"] = label
        cases.append(c)
    if not groups or HANDBOOK in groups:
        for data_name, sec, what, fn in handbook_cases():
            cases.append(hb_case(data_name, sec, what, fn))
    if not groups or EDA in groups:
        for name, sec, what, col, printed in EDA_CASES:
            cases.append(hb_case(name.upper(), sec, what, lambda a=(name, sec, what, col, printed): eda_case(*a), EDA))
    n_ok, n_flag = sum(c["pass"] for c in cases), sum(c["flagged"] for c in cases)
    rest = len(cases) - n_ok - n_flag
    s = f"{n_ok} of {len(cases)} reference cases agree with their certified values."
    if n_flag:
        s += f" {n_flag} more did not reach the answer from NIST's starting values and said so: no wrong answer was given silently."
    if rest:
        s += f" Disagreeing: {rest}."
    return {"cases": cases, "passed": n_ok, "flagged": n_flag, "failed": rest, "total": len(cases), "summary": s}


def report_text(r, app=""):
    """The verification as plain text, one line per value."""
    out = [f"Datum Plot {app} — verification against the NIST Statistical Reference Datasets".replace("  ", " "), r["summary"], "",  # not text
           "Digits = the significant digits that agree with the certified value (LRE); Need = the digits required.", ""]  # not text
    for c in r["cases"]:
        out.append(f"{'PASS' if c['pass'] else 'FLAG' if c['flagged'] else 'FAIL'}  {c['group']} · {c['name']} ({c['level'] or '—'} difficulty) · {c['what']}")  # not text
        if c["note"]:
            out.append(f"      note: {c['note']}")  # not text
        if c["flagged"]:
            out.append(f"      the fit said: {c['status']}")  # not text
        if c["error"]:
            out.append(f"      could not run: {c['error']}")  # not text
        for v in c["values"]:
            got = "—" if v["got"] is None else repr(float(v["got"]))
            out.append(f"      {'ok ' if v['pass'] else 'BAD'} {v['label']}: certified {v['certified']}, got {got}, digits {v['digits']:g} (need {v['need']})")  # not text
    return "\n".join(out) + "\n"
