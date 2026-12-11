"""Multivariate statistics (B51, 0.4.75): MANOVA (Wilks, Pillai, Hotelling-Lawley, Roy, with the F approximations R's
summary.manova uses), linear discriminant analysis (as R's MASS::lda: coefficients, proportion of trace, the
classification table) and maximum-likelihood factor analysis with varimax rotation (as R's factanal: loadings,
uniquenesses and the chi-square test of fit). Groups come from the row titles or a grouping variable."""
import math

import numpy as np
from scipy import stats as st

from .analysis import COLORS, g, name_of, result, small_plot
from .groups import p_text
from .stats import set_columns, value


def data(table, ks, o, grouped=True):
    """(X rows × variables, group of each row, the variables' names, group names) of the rows with every value."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    cols = set_columns(table)
    gby = o.get("group") if grouped else None
    gk = int(gby) - 1 if grouped and gby not in (None, "", "rows") else None
    vs = [k for k in ks if k != gk]
    if len(vs) < 2:
        raise ValueError("Choose at least two variables" + (" besides the grouping one." if grouped else "."))
    rt = table.get("rowTitles") or []
    X, G = [], []
    for r in range(int(table.get("rows") or 0)):
        v = [value(table, r, cols[k][0], ex) for k in vs]
        if grouped:
            gv = (rt[r].strip() if r < len(rt) and rt[r] and rt[r].strip() else None) if gk is None else value(table, r, cols[gk][0], ex)
            if gv is None:
                continue
        else:
            gv = 0
        if all(a is not None and math.isfinite(a) for a in v):
            X.append(v); G.append(gv if isinstance(gv, str) else g(gv))
    X = np.array(X, float).reshape(-1, len(vs))
    names = [name_of(table, k) for k in vs]
    levels = list(dict.fromkeys(G))
    if grouped and len(levels) < 2:
        raise ValueError("Give the rows a group: the row titles, or choose the variable that numbers the groups (at least two groups).")
    return X, np.array(G, object), names, levels


def sscp(X, G, levels):
    """Within (E) and between (H) sums of squares and cross-products."""
    m = X.mean(axis=0)
    E = np.zeros((X.shape[1],) * 2)
    H = np.zeros_like(E)
    for lv in levels:
        Y = X[G == lv]
        d = Y - Y.mean(axis=0)
        E += d.T @ d
        c = (Y.mean(axis=0) - m)[:, None]
        H += len(Y) * (c @ c.T)
    return E, H


def manova(table, ks, o):
    X, G, names, levels = data(table, ks, o)
    n, p, q = len(X), X.shape[1], len(levels) - 1
    dfe = n - q - 1
    if dfe < p:
        raise ValueError(f"Too few rows ({n}) for {p} variables in {q + 1} groups.")
    E, H = sscp(X, G, levels)
    lam = np.sort(np.real(np.linalg.eigvals(np.linalg.solve(E, H))))[::-1]
    lam = np.clip(lam, 0, None)
    s, m_, nn = min(p, q), (abs(p - q) - 1) / 2, (dfe - p - 1) / 2
    rows = []
    # Pillai
    V = float(np.sum(lam / (1 + lam)))
    df1, df2 = s * (2 * m_ + s + 1), s * (2 * nn + s + 1)
    F = (2 * nn + s + 1) / (2 * m_ + s + 1) * V / (s - V)
    rows.append(("Pillai's trace", V, F, df1, df2))
    # Wilks (Rao's F)
    W = float(np.prod(1 / (1 + lam)))
    t = math.sqrt((p * p * q * q - 4) / (p * p + q * q - 5)) if p * p + q * q - 5 > 0 else 1.0
    w = dfe + q - (p + q + 1) / 2
    d1, d2 = p * q, w * t - (p * q - 2) / 2
    F = (1 - W ** (1 / t)) / W ** (1 / t) * d2 / d1
    rows.append(("Wilks' lambda", W, F, d1, d2))
    # Hotelling-Lawley
    T = float(np.sum(lam))
    d1, d2 = s * (2 * m_ + s + 1), 2 * (s * nn + 1)
    F = d2 * T / (s * s * (2 * m_ + s + 1))
    rows.append(("Hotelling-Lawley trace", T, F, d1, d2))
    # Roy (an upper bound)
    r_ = max(p, q)
    F = lam[0] * (dfe - r_ + q) / r_
    rows.append(("Roy's largest root", float(lam[0]), F, r_, dfe - r_ + q))
    out = [[nm, g(v, 5), g(f, 5), g(a, 4), g(b, 5), p_text(float(st.f.sf(f, a, b)))] for nm, v, f, a, b in rows]
    means = [[lv, str(int(np.sum(G == lv)))] + [g(float(X[G == lv][:, j].mean()), 4) for j in range(p)] for lv in levels]
    # each variable alone, for the follow-up (univariate ANOVAs)
    uni = []
    for j, nm in enumerate(names):
        fv, pv = st.f_oneway(*[X[G == lv][:, j] for lv in levels])
        uni.append([nm, g(float(fv), 5), f"{q}, {dfe}", p_text(float(pv))])
    pp = float(st.f.sf(rows[0][2], rows[0][3], rows[0][4]))
    ans = f"The {q + 1} groups {'differ' if pp < 0.05 else 'do not differ significantly'} on {', '.join(names)} taken together (Pillai's trace {g(V, 3)}, {p_text(pp)})."
    return result("MANOVA", ans, [{"name": "Summary", "tables": [{"title": "Multivariate tests", "columns": ["Test", "Value", "Approximate F", "df1", "df2", "P value"], "rows": out},
                                                             {"title": "Group means", "columns": ["Group", "n"] + names, "rows": means},
                                                             {"title": "Each variable alone (one-way ANOVA)", "columns": ["Variable", "F", "df", "P value"], "rows": uni}]}],
                  [(None, "Pillai's trace is the most robust to unequal group sizes and covariances; Roy's root is an upper bound (its P value is too small)."),
                   (None, "MANOVA assumes the variables are roughly normal within each group, with similar covariances.")],
                  methods=f"A one-way MANOVA of {', '.join(names)} by group ({q + 1} groups, n = {n}) was run in Datum Plot (NumPy, SciPy); F approximations as in R's summary.manova.",
                  code="import statsmodels.api as sm\nfrom statsmodels.multivariate.manova import MANOVA\nprint(MANOVA.from_formula('a + b + c ~ group', df).mv_test())")


def lda(table, ks, o):
    """Fisher's linear discriminant analysis, step for step as MASS::lda (method moment, priors the group proportions)."""
    X, G, names, levels = data(table, ks, o)
    n, p, ng = len(X), X.shape[1], len(levels)
    if n - ng < p:
        raise ValueError(f"Too few rows ({n}) for {p} variables in {ng} groups.")
    prior = np.array([np.mean(G == lv) for lv in levels])
    M = np.array([X[G == lv].mean(axis=0) for lv in levels])
    gi = np.array([levels.index(v) for v in G])
    R0 = X - M[gi]
    f1 = np.sqrt(np.var(R0, axis=0, ddof=1))
    if np.any(f1 < 1e-12):
        raise ValueError("A variable does not vary within the groups.")
    S = np.diag(1 / f1)
    Xs = math.sqrt(1 / (n - ng)) * R0 @ S
    _, d, vt = np.linalg.svd(Xs, full_matrices=False)
    rank = int(np.sum(d > 1e-4))
    S = S @ vt.T[:, :rank] @ np.diag(1 / d[:rank])
    xbar = prior @ M
    Xb = np.sqrt(n * prior / (ng - 1))[:, None] * ((M - xbar) @ S)
    _, d2, vt2 = np.linalg.svd(Xb, full_matrices=False)
    rank2 = int(np.sum(d2 > 1e-4 * d2[0]))
    scaling = S @ vt2.T[:, :rank2]
    sv = d2[:rank2]
    # classification (MASS predict.lda): distances in the discriminant space, less log prior
    Z, Mz = (X - xbar) @ scaling, (M - xbar) @ scaling
    dist = 0.5 * ((Z[:, None, :] - Mz[None, :, :]) ** 2).sum(axis=2) - np.log(prior)[None, :]
    post = np.exp(-(dist - dist.min(axis=1, keepdims=True)))
    post /= post.sum(axis=1, keepdims=True)
    pred = post.argmax(axis=1)
    conf = [[lv] + [str(int(np.sum((gi == i) & (pred == j)))) for j in range(ng)] + [g(100 * np.mean(pred[gi == i] == i), 3)] for i, lv in enumerate(levels)]
    acc = float(np.mean(pred == gi))
    coef = [[nm] + [g(float(scaling[j, k]), 5) for k in range(rank2)] for j, nm in enumerate(names)]
    prop = [[f"LD{k + 1}", g(float(sv[k] ** 2 / np.sum(sv ** 2)), 4)] for k in range(rank2)]
    plots = []
    if rank2 >= 1:
        def draw(ax, Z=Z, gi=gi):
            for i, lv in enumerate(levels):
                ax.plot(Z[gi == i, 0], Z[gi == i, 1] if Z.shape[1] > 1 else np.zeros(np.sum(gi == i)), "o", ms=3.5, color=COLORS[i % 8], label=str(lv)[:14])
            ax.set_xlabel("LD1"); ax.set_ylabel("LD2" if Z.shape[1] > 1 else "")
            ax.legend(fontsize=6, frameon=False)
        plots.append(small_plot("Discriminant scores", draw, 80, 60))
    ans = f"{rank2} discriminant{'s' * (rank2 > 1)} separate the {ng} groups; LD1 carries {g(100 * sv[0] ** 2 / np.sum(sv ** 2), 3)}% of the separation; {g(100 * acc, 3)}% of the rows are classified into their own group."
    return result("Discriminant analysis", ans, [{"name": "Summary", "tables": [
        {"title": "Coefficients of the linear discriminants", "columns": ["Variable"] + [f"LD{k + 1}" for k in range(rank2)], "rows": coef},
        {"title": "Proportion of trace", "columns": ["", "Share"], "rows": prop},
        {"title": "Classification (rows: actual group; columns: predicted)", "columns": ["Group"] + [str(v) for v in levels] + ["% correct"], "rows": conf}]}],
        [(None, "The classification is of the same rows the discriminants were found from, so it is optimistic; new rows will do somewhat worse."),
         (None, "Priors are the groups' shares of the rows.")], plots=plots,
        methods=f"Linear discriminant analysis of {', '.join(names)} ({ng} groups, n = {n}; priors the group proportions) was done as in R's MASS::lda in Datum Plot (NumPy).",
        code="from sklearn.discriminant_analysis import LinearDiscriminantAnalysis\nLinearDiscriminantAnalysis().fit(X, y)")


def varimax(L, tol=1e-12, it=5000):
    """Kaiser's varimax rotation with normalisation, as R's stats::varimax, run until it settles (R stops at eps 1e-5,
    where the result still depends a little on where it started)."""
    p, k = L.shape
    if k < 2:
        return L
    h = np.sqrt((L ** 2).sum(axis=1))
    A = L / h[:, None]
    R = np.eye(k)
    d = 0.0
    for _ in range(it):
        Z = A @ R
        B = A.T @ (Z ** 3 - Z @ np.diag((Z ** 2).sum(axis=0)) / p)
        u, s_, vt = np.linalg.svd(B)
        R = u @ vt
        dn = s_.sum()
        if dn < d * (1 + tol):
            break
        d = dn
    return (A @ R) * h[:, None]


def factor(table, ks, o):
    """Maximum-likelihood factor analysis of the correlation matrix (as R's factanal), varimax rotation."""
    from scipy.optimize import minimize
    X, _, names, _ = data(table, ks, o, grouped=False)
    n, p = X.shape
    k = max(1, int(o.get("factors") or 1))
    dof = ((p - k) ** 2 - (p + k)) / 2
    if dof < 0:
        raise ValueError(f"{k} factors are too many for {p} variables.")
    if n < p + 2:
        raise ValueError("Too few complete rows.")
    S = np.corrcoef(X, rowvar=False)

    def load(psi):
        sc = 1 / np.sqrt(psi)
        e, v = np.linalg.eigh(sc[:, None] * S * sc[None, :])
        e, v = e[::-1][:k], v[:, ::-1][:, :k]
        return np.sqrt(psi)[:, None] * v * np.sqrt(np.maximum(e - 1, 0))

    def obj(psi):  # factanal's FAfn: the ML discrepancy as a function of the uniquenesses
        sc = 1 / np.sqrt(psi)
        e = np.linalg.eigvalsh(sc[:, None] * S * sc[None, :])[::-1]
        e = e[k:]
        return float(-np.sum(np.log(e) - e) + k - p)

    start = (1 - 0.5 * k / p) / np.diag(np.linalg.inv(S))
    r = minimize(obj, start, method="L-BFGS-B", bounds=[(0.005, 1)] * p, options={"ftol": 1e-14, "gtol": 1e-10, "maxiter": 5000})
    psi = r.x
    L = load(psi)
    F = obj(psi)
    stat = (n - 1 - (2 * p + 5) / 6 - 2 * k / 3) * F
    pv = float(st.chi2.sf(stat, dof)) if dof > 0 else float("nan")
    rot = varimax(L) if o.get("rotation", "varimax") == "varimax" else L
    rot = rot * np.where(rot.sum(axis=0) < 0, -1, 1)  # each factor's loadings mostly positive, as factanal shows them
    ss = (rot ** 2).sum(axis=0)
    order = np.argsort(-ss)
    rot, ss = rot[:, order], ss[order]
    rows = [[nm] + [g(float(rot[j, f]), 3) for f in range(k)] + [g(float(psi[j]), 3)] for j, nm in enumerate(names)]
    var = [["SS loadings"] + [g(float(v), 4) for v in ss], ["Proportion of variance"] + [g(float(v / p), 4) for v in ss], ["Cumulative"] + [g(float(v), 4) for v in np.cumsum(ss) / p]]
    ans = f"{k} factor{'s' * (k > 1)} explain {g(100 * ss.sum() / p, 3)}% of the variance of {p} variables" + (f"; {k} {'is' if k == 1 else 'are'} {'enough' if pv >= 0.05 else 'not enough'} (χ² = {g(stat, 4)}, {g(dof)} df, {p_text(pv)})." if dof > 0 else ".")
    return result("Factor analysis", ans, [{"name": "Summary", "tables": [
        {"title": f"Loadings ({'varimax' if o.get('rotation', 'varimax') == 'varimax' else 'unrotated'})", "columns": ["Variable"] + [f"Factor {f + 1}" for f in range(k)] + ["Uniqueness"], "rows": rows},
        {"title": "Variance explained", "columns": [""] + [f"Factor {f + 1}" for f in range(k)], "rows": var},
        {"title": "Is the number of factors enough?", "columns": ["χ²", "df", "P value"], "rows": [[g(stat, 5), g(dof), p_text(pv)] if dof > 0 else ["—", "0", "—"]]}]}],
        [(None, "A small P value says more factors are needed. Uniqueness is the share of a variable's variance the factors do not explain.")],
        methods=f"Maximum-likelihood factor analysis of the correlation matrix of {', '.join(names)} (n = {n}, {k} factor{'s' * (k > 1)}, {o.get('rotation', 'varimax')} rotation) was done as in R's factanal in Datum Plot (NumPy, SciPy).",
        code="from statsmodels.multivariate.factor import Factor\nf = Factor(X, n_factor=2, method='ml').fit()\nf.rotate('varimax')\nprint(f.loadings)")
