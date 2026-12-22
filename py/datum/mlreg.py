"""Machine learning, second step (0.6.2, B60): regression by a random forest or a small neural network with
cross-validated R², RMSE and MAE beside least squares on the same predictors, permutation importance on the held-out
rows; redundancy analysis (RDA: regression of several responses on explanatory variables, then PCA of the fitted
values; Legendre & Legendre 2012 §11.1, as R's vegan::rda) with permutation tests of the model and of each axis
(the forward test of Legendre, Oksanen & ter Braak 2011) and a triplot; and Predict New Rows, which calls an analysis
kind's `predict(table, options, new_table, sets=None) -> (columns, rows)` (the module of the kind's function)
generically.

Shared contract for Predict New Rows: `options` are the model analysis's own options (plus `_sets` and `_kind`),
`sets` its chosen data sets ([] = all); the model is refitted on every complete row of `table` with the same options and seed,
and the new table's columns are found by the predictors' names."""
import functools
import math
import sys
import warnings

import numpy as np

from .analysis import COLORS, g, name_of, result, small_plot
from .groups import p_text
from .regress import frame
from .stats import set_columns, value

METHOD = {"rf": "Random forest", "mlp": "Neural network"}


# ---------- regression (B60) ----------
def one_thread(f):
    """0.6.22: fitting with the linear algebra on one thread, so the same seed gives the same numbers on every machine:
    a neural network's training followed how the BLAS split its sums between threads (R² 0.9755, then 0.9761, on the
    same data and seed on an Intel Mac)."""
    @functools.wraps(f)
    def run(*a, **k):
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            return f(*a, **k)
    return run


def seed_of(o):
    v = o.get("seed", 1)
    try:
        return 1 if v in ("", None) else int(v)
    except (TypeError, ValueError):
        raise ValueError("The seed must be a whole number.")


def make(method, o):
    """A fresh model of `method` (rf, mlp or ols) with the options' sizes and seed."""
    from sklearn.linear_model import LinearRegression
    seed = seed_of(o)
    if method == "ols":
        return LinearRegression()
    if method == "rf":
        from sklearn.ensemble import RandomForestRegressor
        trees = int(o.get("trees") or 200)
        if not 10 <= trees <= 2000:
            raise ValueError("Choose 10 to 2000 trees.")
        return RandomForestRegressor(n_estimators=trees, random_state=seed, n_jobs=1)
    if method == "mlp":
        from sklearn.compose import TransformedTargetRegressor
        from sklearn.neural_network import MLPRegressor
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        try:
            hidden = tuple(int(v) for v in str(o.get("hidden") or "20").replace(";", ",").split(",") if v.strip())
        except ValueError:
            raise ValueError("Give the hidden layers' sizes as whole numbers, for example 20 or 20, 10.")
        if not hidden or len(hidden) > 3 or not all(1 <= h <= 500 for h in hidden):
            raise ValueError("Give one to three hidden layers of 1 to 500 units, for example 20 or 20, 10.")
        net = MLPRegressor(hidden_layer_sizes=hidden, solver="lbfgs", alpha=1e-3, max_iter=5000, random_state=seed)
        return TransformedTargetRegressor(regressor=make_pipeline(StandardScaler(), net), transformer=StandardScaler())
    raise ValueError("Choose the method: random forest or neural network.")


def setup(table, ks, o):
    """(answer values, predictor matrix, rows used, rows left out, answer name, predictor names)."""
    y = int(o.get("y", 0))
    if not 0 <= y < len(table["sets"]):
        raise ValueError("Choose the answer: the column to predict.")
    xs = [k for k in ks if k != y]
    if not xs:
        raise ValueError("Choose at least one predictor besides the answer.")
    yv, X, rows, left = frame(table, y, xs)
    if len(yv) < 6:
        raise ValueError(f"Too few complete rows: {len(yv)} (machine learning needs at least 6, and many more to be useful).")
    if np.ptp(yv) == 0:
        raise ValueError("The answer does not vary: there is nothing to predict.")
    return yv, X, rows, left, name_of(table, y), [name_of(table, k) for k in xs]


def folds_of(n, o):
    """The cross-validation folds: k-fold (5 by default, shuffled by the seed) or leave-one-out."""
    from sklearn.model_selection import KFold, LeaveOneOut
    f = str(o.get("folds", 5))
    if f == "loo":
        if n > 40:
            raise ValueError("Leave-one-out is for small tables (at most 40 rows); choose 5 or 10 folds.")
        return list(LeaveOneOut().split(np.zeros(n))), "leave-one-out"
    k = int(f) if f.isdigit() else 5
    k = max(2, min(k, n))
    return list(KFold(n_splits=k, shuffle=True, random_state=seed_of(o)).split(np.zeros(n))), f"{k}-fold"


def scores(y, p):
    """R² (1 − residual SS / total SS about the mean), RMSE and MAE."""
    r = y - p
    return 1 - float(np.sum(r ** 2) / np.sum((y - y.mean()) ** 2)), math.sqrt(float(np.mean(r ** 2))), float(np.mean(np.abs(r)))


def cross(method, o, X, y, folds):
    """Cross-validated predictions of every row, and the model fitted in each fold."""
    from sklearn.exceptions import ConvergenceWarning
    pred, fitted, slow = np.empty(len(y)), [], False
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always", ConvergenceWarning)
        for tr, te in folds:
            m = make(method, o).fit(X[tr], y[tr])
            pred[te] = m.predict(X[te])
            fitted.append(m)
        slow = any(issubclass(x.category, ConvergenceWarning) for x in w)
    return pred, fitted, slow


def importance(fitted, folds, X, y, r2, seed, repeats=10):
    """Permutation importance on held-out rows: each predictor shuffled over all rows, each fold's model predicting its
    own test rows from the shuffled values; the drop in cross-validated R² (mean and SD over the repeats)."""
    rng = np.random.default_rng(seed)
    n, p = X.shape
    perm = [[rng.permutation(n) for _ in range(repeats)] for _ in range(p)]
    pred = np.empty((p, repeats, n))
    for m, (_, te) in zip(fitted, folds):  # one call per fold: every shuffled copy of its test rows at once
        big = np.repeat(X[te][None, None], p, 0).repeat(repeats, 1)
        for j in range(p):
            for r in range(repeats):
                big[j, r, :, j] = X[perm[j][r][te], j]
        pred[:, :, te] = m.predict(big.reshape(-1, p)).reshape(p, repeats, len(te))
    out = np.array([[r2 - scores(y, pred[j, r])[0] for r in range(repeats)] for j in range(p)])
    return out.mean(axis=1), out.std(axis=1, ddof=1)


def row_names(table, rows):
    rt = table.get("rowTitles") or []
    return [(rt[r].strip() if r < len(rt) and rt[r] and str(rt[r]).strip() else str(r + 1)) for r in rows]


@one_thread
def mlreg(table, ks, o):
    method = o.get("method", "rf")
    if method not in METHOD:
        raise ValueError("Choose the method: random forest or neural network.")
    y, X, rows, left, yn, names = setup(table, ks, o)
    n, seed, mname = len(y), seed_of(o), METHOD[method]
    folds, how = folds_of(n, o)
    pred, fitted, slow = cross(method, o, X, y, folds)
    pols = cross("ols", o, X, y, folds)[0]
    r2, rmse, mae = scores(y, pred)
    r2o, rmseo, maeo = scores(y, pols)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r2t = scores(y, make(method, o).fit(X, y).predict(X))[0]
    imp, isd = importance(fitted, folds, X, y, r2, seed)
    order = list(np.argsort(-imp))
    perf = [[mname, g(r2, 4), g(rmse, 4), g(mae, 4)], ["Least squares (same predictors)", g(r2o, 4), g(rmseo, 4), g(maeo, 4)],
            [f"{mname}, fitted to every row (not cross-validated)", g(r2t, 4), "", ""]]
    itab = [[names[j], g(imp[j], 3), g(isd[j], 2), str(i + 1)] for i, j in enumerate(order)]
    each = [[rn, g(a, 5), g(b, 5), g(a - b, 4), g(c, 5)] for rn, a, b, c in zip(row_names(table, rows), y, pred, pols)]
    better = r2 > r2o + 0.02
    checks = [(None, f"{n} rows used, {len(names)} predictor{'s' * (len(names) > 1)}; {how} cross-validation: every prediction is of a row the model did not learn from.")]
    if left:
        checks.append((None, f"{left} row{'s' * (left > 1)} with a missing value {'were' if left > 1 else 'was'} left out."))
    if n < 30:
        checks.append((False, f"Only {n} rows: machine learning needs many rows; the scores are rough."))
    checks.append((r2 > 0, f"Cross-validated R² {g(r2, 3)}: the model predicts new rows better than their mean." if r2 > 0 else
                   f"Cross-validated R² {g(r2, 3)}: no better than predicting the mean of the answer."))
    what = "random forest" if method == "rf" else "neural network"
    checks.append((None, f"The {what} does better than least squares (R² {g(r2o, 3)})." if better else
                   f"The {what} does not beat least squares (R² {g(r2o, 3)}): the simpler model is enough."))
    if r2t - r2 > 0.2:
        checks.append((None, f"R² is {g(r2t, 3)} on the rows it learned from but {g(r2, 3)} on held-out rows: the model learns noise too (overfitting)."))
    if method == "mlp":
        checks.append((None, "Predictors and the answer were scaled to mean 0 and SD 1 for the neural network (within each fold)."))
        if slow:
            checks.append((False, "The neural network stopped before it settled in some folds; try fewer hidden units."))
    checks.append((None, f"Random steps use the seed {seed}: the same data give the same numbers. Another seed gives slightly different ones."))

    def pvm(ax):
        lo, hi = float(min(y.min(), pred.min(), pols.min())), float(max(y.max(), pred.max(), pols.max()))
        ax.plot([lo, hi], [lo, hi], color="#8D9AAB", lw=0.8)
        ax.plot(y, pols, "o", ms=3.5, mfc="none", color="#8D9AAB", label="Least squares")
        ax.plot(y, pred, "o", ms=3.5, color=COLORS[0], label=mname)
        ax.set_xlabel("Measured"); ax.set_ylabel("Predicted (cross-validated)")
        ax.legend(fontsize=6, frameon=False)

    def bars(ax):
        k = order[::-1]
        ax.barh(range(len(k)), imp[k], xerr=isd[k], color=COLORS[0], error_kw={"lw": 0.8})
        ax.set_yticks(range(len(k)), [names[j][:16] for j in k])
        ax.axvline(0, color="#8D9AAB", lw=0.8)
        ax.set_xlabel("Drop in R² when shuffled")

    ans = (f"The {what} predicts {yn} with a cross-validated R² of {g(r2, 3)} (RMSE {g(rmse, 4)}); least squares on the same "
           f"predictors gives {g(r2o, 3)}. {names[order[0]]} matters most.")
    sk = "make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(20,), solver='lbfgs', alpha=1e-3, max_iter=5000, random_state=seed))" if method == "mlp" else \
        "RandomForestRegressor(n_estimators=200, random_state=seed)"
    return result("Machine learning regression", ans, [
        {"name": "Summary", "tables": [{"title": "Cross-validated performance", "columns": ["Model", "R²", "RMSE", "MAE"], "rows": perf},
                                       {"title": "Which predictors matter (permutation importance, held-out rows)", "columns": ["Predictor", "Drop in R²", "SD", "Rank"], "rows": itab}]},
        {"name": "Predictions", "tables": [{"title": "Each row, predicted by a model that did not learn from it", "columns": ["Row", "Measured", "Predicted (random forest)" if method == "rf" else "Predicted (neural network)", "Residual", "Predicted (least squares)"], "rows": each}]}],
        checks, plots=[small_plot("Predicted vs measured", pvm, 80, 65), small_plot("Which predictors matter", bars, 80, max(45, 12 + 6 * len(names)))],
        methods=(f"{yn} was predicted from {', '.join(names)} (n = {n}) by a {mname.lower()} "
                 + (f"({int(o.get('trees') or 200)} trees)" if method == "rf" else f"(hidden layers {o.get('hidden') or 20}, L-BFGS, predictors and answer standardised)")
                 + f" in Datum Plot (scikit-learn), with {how} cross-validation (seed {seed}); R², RMSE and MAE are of the cross-validated predictions, compared with "
                 "ordinary least squares on the same folds. Importance is the drop in cross-validated R² when a predictor is shuffled (10 repeats)."),
        code=("import numpy as np\nfrom sklearn.ensemble import RandomForestRegressor\nfrom sklearn.neural_network import MLPRegressor\nfrom sklearn.pipeline import make_pipeline\n"
              "from sklearn.preprocessing import StandardScaler\nfrom sklearn.model_selection import KFold, cross_val_predict\nfrom sklearn.metrics import r2_score\n"
              f"seed = {seed}\nmodel = {sk}\nfolds = KFold(5, shuffle=True, random_state=seed)\npred = cross_val_predict(model, X, y, cv=folds)\nprint(r2_score(y, pred))"),
        seed=seed)


def columns_by_name(new, names):
    """The new table's column of each predictor, found by its name (case and spaces ignored)."""
    key = lambda s: " ".join(str(s or "").split()).lower()
    have = {key(name_of(new, k)): k for k in range(len(new.get("sets", [])))}
    miss = [nm for nm in names if key(nm) not in have]
    if miss:
        raise ValueError(f"The table of new rows has no column called {', '.join('“' + m + '”' for m in miss)}: name its columns as the model's predictors.")
    return [have[key(nm)] for nm in names]


@one_thread
def predict(table, o, new, sets=None):
    """Refit on every complete row of `table` (its data sets `sets`, None or [] = all) and predict the rows of `new`
    (the shared contract, as 0.6.1's mlclass.predict)."""
    ks = [k for k in (sets or o.get("_sets") or range(len(table["sets"]))) if 0 <= k < len(table["sets"])]
    method = o.get("method", "rf")
    y, X, _, _, yn, names = setup(table, ks, o)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = make(method, o).fit(X, y)
    at = columns_by_name(new, names)
    cols, ex = set_columns(new), {tuple(e) for e in new.get("excluded", [])}
    lo, hi = X.min(axis=0), X.max(axis=0)
    rows = []
    for r in range(int(new.get("rows") or 0)):
        v = [value(new, r, cols[k][0], ex) for k in at]
        if all(a is None for a in v):
            continue
        if any(a is None for a in v):
            rows.append([row_names(new, [r])[0]] + [g(a) if a is not None else "—" for a in v] + ["—", "missing a predictor"])
            continue
        x = np.array(v, float)
        inside = bool(np.all((x >= lo) & (x <= hi)))
        rows.append([row_names(new, [r])[0]] + [g(a) for a in v] + [g(float(m.predict(x[None, :])[0]), 5), "Yes" if inside else "No"])
    return ["Row", *names, f"Predicted {yn}", "Within the training range"], rows


@one_thread
def predict_rows(table, ks, o):
    """Predict New Rows: the model analysis (kind and options copied into these options, its table as `other`) applied
    to this table's rows."""
    from . import analysis
    train, kind = o.get("_other"), o.get("kind")
    if not kind:
        raise ValueError("Choose the model: an analysis that learned from a table (machine learning regression or classification).")
    if train is None:
        raise ValueError("The model's table no longer exists: choose the model again.")
    fn = analysis.more_kinds().get(kind)
    pf = getattr(sys.modules.get(getattr(fn, "__module__", ""), None), "predict", None)
    if pf is None:
        raise ValueError("That analysis cannot predict new rows.")
    if train.get("kind") != "multi":
        raise ValueError("The model's table must be a table of many variables.")
    sets = list(o.get("sets") or [])
    cols, rows = pf(train, {**(o.get("of") or {}), "_sets": sets, "_kind": kind}, table, sets=sets)
    if not rows:
        raise ValueError("The table of new rows has no values in the model's predictor columns.")
    model = o.get("modelName") or "the model"
    done = rows
    checks = [(None, f"The model was fitted again to every complete row of its table, with its own options and seed, then applied to {len(rows)} new row{'s' * (len(rows) > 1)}.")]
    if "Within the training range" in cols:
        j = cols.index("Within the training range")
        out = sum(1 for r in rows if r[j] == "No")
        gap = sum(1 for r in rows if r[j] == "missing a predictor")
        if out:
            checks.append((False, f"{out} row{'s' * (out > 1)} lie{'s' * (out == 1)} outside the range the model learned from: a random forest cannot extrapolate, and other models are unreliable there."))
        if gap:
            checks.append((False, f"{gap} row{'s' * (gap > 1)} could not be predicted: a predictor is missing."))
        done = [r for r in rows if r[j] != "missing a predictor"]
    return result("Predict new rows", f"{len(done)} new row{'s' * (len(done) != 1)} predicted by {model}.",
                  [{"name": "Predictions", "tables": [{"title": f"New rows predicted by {model}", "columns": cols, "rows": rows}]}], checks,
                  methods=f"New rows were predicted by {model}, refitted to every complete row of its table with the same options and seed, in Datum Plot (scikit-learn).",
                  code="model.fit(X, y)  # every complete row of the model's table\nprint(model.predict(X_new))")


# ---------- redundancy analysis (B60) ----------
def projector(Xc, tol=1e-10):
    """An orthonormal basis of the centred explanatory columns' span (rank-revealing SVD)."""
    U, s, _ = np.linalg.svd(Xc, full_matrices=False)
    keep = s > tol * max(s[0], 1e-300) if len(s) else np.zeros(0, bool)
    return U[:, keep]


def rda_core(Yc, Xc):
    """Constrained and unconstrained parts of centred Y on centred X: (basis of X, fitted, residual, eigenvalues and
    axes of the fitted values, of the residuals). Inertia is variance (sums of squares / (n − 1)), as vegan::rda."""
    n = len(Yc)
    Q = projector(Xc)
    F = Q @ (Q.T @ Yc)
    R = Yc - F
    _, s, vt = np.linalg.svd(F / math.sqrt(n - 1), full_matrices=False)
    k = int(np.sum(s > 1e-10 * max(s[0], 1e-300))) if len(s) else 0
    _, su, vut = np.linalg.svd(R / math.sqrt(n - 1), full_matrices=False)
    ku = int(np.sum(su > 1e-10 * max(su[0], 1e-300))) if len(su) else 0
    return Q, F, R, s[:k] ** 2, vt[:k].T, su[:ku] ** 2, vut[:ku].T


def rda_tests(Yc, Xc, lam, V, perms, seed):
    """Permutation tests (rows of Y permuted freely): the whole model's pseudo-F = (constrained / rank) / (residual /
    (n − rank − 1)), and each axis by the forward test (earlier axes' LC scores as covariables), F = λ / (residual /
    (n − rank − 1)). P = (extreme permuted statistics + 1) / (permutations + 1)."""
    n = len(Yc)
    Q = projector(Xc)
    q = Q.shape[1]
    df = n - q - 1
    tot = float(np.sum(Yc ** 2))
    rng = np.random.default_rng(seed)
    P = [rng.permutation(n) for _ in range(perms)]

    def model_F(Yp):
        c = float(np.sum((Q.T @ Yp) ** 2))
        return (c / q) / ((float(np.sum(Yp ** 2)) - c) / df)

    F0 = model_F(Yc)
    Fm = np.array([model_F(Yc[p]) for p in P])
    out = [("Model", q, float(np.sum(lam)), F0, (int(np.sum(Fm >= F0 * (1 - 1e-9))) + 1) / (perms + 1))]
    LC = Yc @ V  # proportional to the fitted values' scores on each axis (F V = Q Qᵀ Y V)
    LC = Q @ (Q.T @ LC)
    for j in range(min(len(lam), 10)):
        Z = projector(LC[:, :j]) if j else np.zeros((n, 0))
        res = lambda A: A - Z @ (Z.T @ A)
        Yr, Qr = res(Yc), projector(res(Xc))

        def axis_F(Yp):
            Yp = res(Yp)
            Fp = Qr @ (Qr.T @ Yp)
            l1 = float(np.linalg.svd(Fp, compute_uv=False)[0] ** 2) if Fp.size else 0.0
            return l1 / ((float(np.sum(Yp ** 2)) - float(np.sum(Fp ** 2))) / df)

        F0 = axis_F(Yr)
        Fp = np.array([axis_F(Yr[p]) for p in P])
        out.append((f"RDA{j + 1}", 1, float(lam[j]), F0, (int(np.sum(Fp >= F0 * (1 - 1e-9))) + 1) / (perms + 1)))
    return out, df, tot / (n - 1)


def rda(table, ks, o):
    xs = [int(k) for k in (o.get("x") or [])]
    ys = [k for k in ks if k not in xs]
    xs = [k for k in xs if 0 <= k < len(table["sets"])]
    if not xs:
        raise ValueError("Choose the explanatory variables (the ones that explain).")
    if not ys:
        raise ValueError("Choose the response variables (the ones to explain) besides the explanatory ones.")
    use = ys + xs
    a0, A, rows, left = frame(table, use[0], use[1:])
    M = np.column_stack([a0, A])
    Y, X = M[:, :len(ys)], M[:, len(ys):]
    n, p, q = len(M), len(ys), len(xs)
    if n < q + 3:
        raise ValueError(f"Too few complete rows: {n} for {q} explanatory variable{'s' * (q > 1)} (need at least {q + 3}).")
    yn, xn = [name_of(table, k) for k in ys], [name_of(table, k) for k in xs]
    Yc = Y - Y.mean(axis=0)
    scale = bool(o.get("scale", False))
    sd = Yc.std(axis=0, ddof=1)
    if np.any(sd <= 0):
        raise ValueError(f"{', '.join(n_ for n_, s in zip(yn, sd) if s <= 0)} does not vary.")
    if scale:
        Yc = Yc / sd
    Xc = X - X.mean(axis=0)
    Q, Fit, Res, lam, V, lamu, Vu = rda_core(Yc, Xc)
    rank = Q.shape[1]
    if n - rank - 1 < 1 or not len(lam):
        raise ValueError("The explanatory variables leave no residual: use fewer of them or more rows.")
    perms = int(o.get("perms") or 999)
    if not 99 <= perms <= 99999:
        raise ValueError("Choose 99 to 99999 permutations.")
    seed = seed_of(o)
    tests, df, tot = rda_tests(Yc, Xc, lam, V, perms, seed)
    con, unc = float(np.sum(lam)), float(np.sum(lamu))
    r2 = con / tot
    r2a = 1 - (1 - r2) * (n - 1) / (n - rank - 1)
    # scaling 2: response scores u√λ, site scores (weighted sums of the responses) Y u / √λ; arrows: the explanatory
    # variables' correlations with the constrained (LC) site scores
    k2 = min(2, len(lam))
    Vs, ls = V[:, :k2], lam[:k2]
    if k2 < 2 and len(lamu):  # one constrained axis: the second is the residuals' first principal component
        Vs, ls = np.column_stack([Vs, Vu[:, 0]]), np.append(ls, lamu[0])
    sp = Vs * np.sqrt(ls)
    site = (Yc @ Vs) / np.sqrt(ls)
    LC = Fit @ V[:, :k2]
    bp = np.array([[float(np.corrcoef(Xc[:, i], LC[:, j])[0, 1]) if np.std(Xc[:, i]) > 0 else 0.0 for j in range(k2)] for i in range(q)])
    labs = [f"RDA{j + 1}" for j in range(len(lam))]
    alab = labs[:k2] + (["PC1"] if k2 < Vs.shape[1] else [])
    axes = [[labs[j], g(lam[j], 5), g(lam[j] / tot, 4), g(float(np.sum(lam[:j + 1])) / tot, 4)] for j in range(len(lam))] + \
           [[f"PC{j + 1}", g(lamu[j], 5), g(lamu[j] / tot, 4), g((con + float(np.sum(lamu[:j + 1]))) / tot, 4)] for j in range(min(4, len(lamu)))]
    var = [["Total", g(tot, 5), "1"], ["Constrained (explained)", g(con, 5), g(r2, 4)], ["Unconstrained (residual)", g(unc, 5), g(unc / tot, 4)],
           ["R²", g(r2, 4), ""], ["Adjusted R²", g(r2a, 4), "Ezekiel's adjustment"]]
    tt = [[nm, str(d), g(v, 5), g(f, 5), p_text(pp)] for nm, d, v, f, pp in tests]
    sp_rows = [[nm] + [g(float(v), 4) for v in sp[i]] for i, nm in enumerate(yn)]
    bp_rows = [[nm] + [g(float(v), 4) for v in bp[i]] for i, nm in enumerate(xn)]
    site_rows = [[rn] + [g(float(v), 4) for v in site[i]] for i, rn in enumerate(row_names(table, rows))]
    pm = tests[0][4]
    checks = [(None, f"{n} rows, {p} response{'s' * (p > 1)}, {q} explanatory variable{'s' * (q > 1)}.")]
    if left:
        checks.append((None, f"{left} row{'s' * (left > 1)} with a missing value {'were' if left > 1 else 'was'} left out."))
    if rank < q:
        checks.append((False, f"The explanatory variables are collinear: they span {rank} dimension{'s' * (rank > 1)}, not {q}."))
    checks.append((None, "The responses were scaled to SD 1 (a correlation RDA): each counts equally whatever its units." if scale else
                   "The responses were centred, not scaled (a covariance RDA): responses with large variance count most; scale them when the units differ."))
    checks.append((pm <= 0.05, f"The model is {'significant' if pm <= 0.05 else 'not significant'} ({p_text(pm)}, {perms} permutations, seed {seed})."))
    if p == 1:
        checks.append((None, "With one response, RDA is multiple regression; its one axis is the fitted values."))

    def tri(ax):
        ax.axhline(0, color="#C9D1DA", lw=0.6); ax.axvline(0, color="#C9D1DA", lw=0.6)
        ax.plot(site[:, 0], site[:, 1], "o", ms=2.5, color="#8D9AAB")
        m = max(float(np.abs(site).max()), 1e-12)
        sm = m / max(float(np.abs(sp).max()), 1e-12) * 0.9
        for i, nm in enumerate(yn):
            ax.annotate("", xy=(sp[i, 0] * sm, sp[i, 1] * sm), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": "#D55E00", "lw": 0.8})
            ax.text(sp[i, 0] * sm, sp[i, 1] * sm, nm[:14], color="#D55E00", fontsize=6)
        b2 = bp if bp.shape[1] > 1 else np.column_stack([bp, np.zeros(len(bp))])
        bm = m / max(float(np.abs(b2).max()), 1e-12) * 0.8
        for i, nm in enumerate(xn):
            ax.annotate("", xy=(b2[i, 0] * bm, b2[i, 1] * bm), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": COLORS[0], "lw": 1})
            ax.text(b2[i, 0] * bm, b2[i, 1] * bm, nm[:14], color=COLORS[0], fontsize=6, fontweight="bold")
        ax.set_xlim(-1.25 * m, 1.25 * m); ax.set_ylim(-1.25 * m, 1.25 * m)
        for x in ax.texts:
            x.set_clip_on(True)
        ax.set_xlabel(f"{alab[0]} ({g(100 * ls[0] / tot, 3)}%)"); ax.set_ylabel(f"{alab[1]} ({g(100 * ls[1] / tot, 3)}%)" if len(alab) > 1 else "")

    def share(ax):
        allv = list(lam) + list(lamu[:4])
        ax.bar(range(len(allv)), np.array(allv) / tot * 100, color=[COLORS[0]] * len(lam) + ["#8D9AAB"] * min(4, len(lamu)))
        ax.set_xticks(range(len(allv)), labs + [f"PC{j + 1}" for j in range(min(4, len(lamu)))], fontsize=6)
        ax.set_ylabel("% of the total variance")

    plots = [small_plot("Triplot (scaling 2)", tri, 90, 80), small_plot("Variance on each axis", share, 70, 50)] if len(alab) > 1 else [small_plot("Variance on each axis", share, 70, 50)]
    ans = (f"{', '.join(xn)} explain{'s' * (q == 1)} {g(100 * r2, 3)}% of the variance of {', '.join(yn)} (adjusted R² {g(r2a, 3)}); the model is "
           f"{'significant' if pm <= 0.05 else 'not significant'} ({p_text(pm)}). RDA1 carries {g(100 * lam[0] / tot, 3)}% of the total.")
    return result("Redundancy analysis", ans, [
        {"name": "Summary", "tables": [{"title": "Variance (inertia)", "columns": ["", "Variance", "Proportion"], "rows": var},
                                       {"title": "Axes", "columns": ["Axis", "Eigenvalue", "Proportion", "Cumulative"], "rows": axes},
                                       {"title": f"Permutation tests ({perms} permutations)", "columns": ["Test", "df", "Variance", "F", "P value"], "rows": tt}]},
        {"name": "Scores", "tables": [{"title": "Response variables (scaling 2)", "columns": ["Variable"] + alab, "rows": sp_rows},
                                      {"title": "Explanatory variables (correlations with the constrained axes)", "columns": ["Variable"] + labs[:k2], "rows": bp_rows},
                                      {"title": "Rows (site scores, scaling 2)", "columns": ["Row"] + alab, "rows": site_rows}]}],
        checks, plots=plots,
        methods=(f"Redundancy analysis of {', '.join(yn)} ({'standardised' if scale else 'centred'}) on {', '.join(xn)} (n = {n}) was done in Datum Plot (NumPy) as in "
                 f"Legendre & Legendre (2012) and R's vegan::rda: the model and each canonical axis were tested by {perms} free permutations of the rows "
                 f"(axes by the forward test of Legendre, Oksanen & ter Braak 2011; seed {seed}); the triplot uses scaling 2."),
        code=("import numpy as np\nYc = Y - Y.mean(0); Xc = X - X.mean(0)\nQ = np.linalg.svd(Xc, full_matrices=False)[0]\nF = Q @ (Q.T @ Yc)  # fitted values\n"
              "lam = np.linalg.svd(F / np.sqrt(len(Y) - 1), compute_uv=False) ** 2  # the RDA axes' eigenvalues\nprint(lam, lam.sum() / (Yc ** 2).sum() * (len(Y) - 1))  # R²"),
        seed=seed)
