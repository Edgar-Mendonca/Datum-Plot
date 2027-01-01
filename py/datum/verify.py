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
