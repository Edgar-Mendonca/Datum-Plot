"""Machine learning: classification (B59, 0.6.1, PLAN-0.5.24). A table of many variables: the Answer is a group (the
row titles, or a variable that numbers the groups), the predictors the other chosen variables. Support vector machine
(RBF or linear kernel), random forest or k-nearest neighbours (scikit-learn); the predictors are scaled for the SVM and
k-NN. Stratified k-fold cross-validation (or leave-one-out): accuracy, balanced accuracy, Cohen's kappa, each group's
precision, recall and F1, the confusion matrix; permutation importance on the held-out rows; decision regions for two
predictors. Every random step uses the seed (1 by default), so the same data give the same numbers.
`predict(table, options, new_table, sets)` refits on every row and gives new rows' groups and class probabilities."""
import math
import warnings

import numpy as np
from scipy import stats as st

from .analysis import COLORS, g, name_of, pv, result, small_plot
from .groups import p_text
from .stats import set_columns, value

METHODS = {"svm": "Support vector machine", "forest": "Random forest", "knn": "k-nearest neighbours"}


def answer_of(o):
    """The Answer: "rows" (the row titles) or a variable's number (from 0)."""
    y = o.get("y", "rows")
    return "rows" if y in (None, "", "rows") else int(y)


def frame(table, ks, o, need_answer=True):
    """(X rows × predictors, group of each row (text), predictor names, groups, rows used, rows left out)."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    cols = set_columns(table)
    y = answer_of(o)
    if y != "rows" and not 0 <= y < len(table["sets"]):
        raise ValueError("Choose the Answer: the row titles or a variable that numbers the groups.")
    xs = [k for k in ks if k != y]
    if not xs:
        raise ValueError("Choose at least one predictor besides the Answer.")
    rt = table.get("rowTitles") or []
    X, G, used, left = [], [], [], 0
    for r in range(int(table.get("rows") or 0)):
        v = [value(table, r, cols[k][0], ex) for k in xs]
        gv = (rt[r].strip() if r < len(rt) and rt[r] and rt[r].strip() else None) if y == "rows" else value(table, r, cols[y][0], ex)
        if all(a is not None for a in v) and (gv is not None or not need_answer):
            X.append(v); G.append(gv if isinstance(gv, str) or gv is None else g(gv)); used.append(r)
        elif any(a is not None for a in v) or gv is not None:
            left += 1
    X = np.array(X, float).reshape(-1, len(xs))
    levels = list(dict.fromkeys(G))
    if y != "rows":  # group numbers in order
        levels.sort(key=float)
    return X, np.array(G, object), [name_of(table, k) for k in xs], levels, used, left


def model(o, n_min=None, proba=False):
    """The scikit-learn classifier the options describe (scaled first for the SVM and k-NN)."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    how, seed = o.get("method", "svm"), seed_of(o)
    if how == "forest":
        return RandomForestClassifier(n_estimators=max(10, int(o.get("trees") or 200)), random_state=seed)
    if how == "knn":
        k = max(1, int(o.get("k") or 5))
        if n_min is not None and k > n_min:
            raise ValueError(f"k = {k} neighbours is more than the rows each training set has ({n_min}); choose a smaller k.")
        return make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))
    if how != "svm":
        raise ValueError(f"Unknown method {how}: svm, forest or knn.")
    return make_pipeline(StandardScaler(), SVC(kernel=kernel_of(o), C=float(o.get("cost") or 1), gamma="scale", probability=proba, random_state=seed))


def kernel_of(o):
    return "linear" if o.get("kernel") == "linear" else "rbf"


def seed_of(o):
    s = o.get("seed", 1)
    return 1 if s in (None, "") else int(s)


def splits(o, y, seed):
    """The cross-validation: stratified k-fold (shuffled with the seed) or leave-one-out; the folds actually used."""
    from sklearn.model_selection import LeaveOneOut, StratifiedKFold
    small = int(np.bincount(y).min())
    if str(o.get("folds", 5)) == "loo":
        return LeaveOneOut(), "loo", len(y)
    k = min(max(2, int(o.get("folds") or 5)), small)
    return StratifiedKFold(n_splits=k, shuffle=True, random_state=seed), "kfold", k


def scores(y, pred, ng):
    """Confusion matrix (rows actual, columns predicted), accuracy, balanced accuracy, Cohen's kappa, and per group
    precision, recall, F1, support (by hand, as the textbooks define them)."""
    C = np.zeros((ng, ng), int)
    np.add.at(C, (y, pred), 1)
    n = C.sum()
    acc = np.trace(C) / n
    sup, col = C.sum(axis=1), C.sum(axis=0)
    rec = np.divide(np.diag(C), sup, out=np.zeros(ng), where=sup > 0)
    prec = np.divide(np.diag(C), col, out=np.full(ng, np.nan), where=col > 0)
    f1 = np.where(np.isfinite(prec) & (prec + rec > 0), 2 * prec * rec / np.where(prec + rec > 0, prec + rec, 1), 0.0)
    pe = float(sup @ col) / n ** 2
    kappa = (acc - pe) / (1 - pe) if pe < 1 else float("nan")
    return C, float(acc), float(rec[sup > 0].mean()), float(kappa), prec, rec, f1, sup


def mlclass(table, ks, o):
    from sklearn.base import clone
    from sklearn.inspection import permutation_importance
    X, G, names, levels, used, left = frame(table, ks, o)
    n, p, ng = X.shape[0], X.shape[1], len(levels)
    if ng < 2:
        raise ValueError("The Answer needs at least two groups: give the rows a group (their titles, or a variable of group numbers).")
    y = np.array([levels.index(v) for v in G])
    counts = np.bincount(y, minlength=ng)
    if counts.min() < 2:
        raise ValueError(f"Each group needs at least two rows for cross-validation; {levels[int(counts.argmin())]} has {int(counts.min())}.")
    seed, how = seed_of(o), o.get("method", "svm")
    cv, kind, nf = splits(o, y, seed)
    folds = list(cv.split(X, y))
    base = model(o, min(len(tr) for tr, _ in folds))
    pred, checks = np.empty(n, int), []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fold_models = []
        for tr, te in folds:
            fold_models.append(clone(base).fit(X[tr], y[tr]))
            pred[te] = fold_models[-1].predict(X[te])
        full = clone(base).fit(X, y)
        fitted = full.predict(X)
        # Which predictors matter: the drop in accuracy on held-out rows when one predictor is shuffled (k-fold);
        # leave-one-out holds out one row at a time, so its importance uses 5 stratified folds with the same seed.
        if kind != "kfold":
            from sklearn.model_selection import StratifiedKFold
            folds = list(StratifiedKFold(n_splits=min(5, int(counts.min())), shuffle=True, random_state=seed).split(X, y))
            fold_models = [clone(base).fit(X[tr], y[tr]) for tr, _ in folds]
        reps = max(1, int(o.get("repeats") or 10))
        drops = [permutation_importance(m, X[te], y[te], scoring="accuracy", n_repeats=reps, random_state=seed + i).importances
                 for i, (m, (_, te)) in enumerate(zip(fold_models, folds))]
    D = np.concatenate(drops, axis=1)  # predictors × (folds·repeats)
    C, acc, bal, kappa, prec, rec, f1, sup = scores(y, pred, ng)
    acc_fit = float(np.mean(fitted == y))
    nir = float(counts.max() / n)
    p_nir = float(st.binom.sf(int(round(acc * n)) - 1, n, nir))  # one-sided: accuracy above guessing the largest group
    title = METHODS.get(how, how)
    cvname = "leave-one-out" if kind == "loo" else f"{nf}-fold stratified"
    cost = g(float(o.get("cost") or 1))
    if how == "svm":
        detail = f"Linear kernel, C = {cost}" if kernel_of(o) == "linear" else f"RBF kernel, C = {cost}"
    elif how == "forest":
        detail = f"{max(10, int(o.get('trees') or 200))} trees"
    else:
        detail = f"k = {max(1, int(o.get('k') or 5))}"
    pct = lambda v: g(100 * v, 4)
    summary = [["Method", title], ["Settings", detail], ["Predictors scaled", "Yes (to mean 0, SD 1, in each training set)" if how in ("svm", "knn") else "No (trees do not need it)"],
               ["Cross-validation", cvname], ["Seed", str(seed)], ["Rows used", g(n)], ["Groups", g(ng)], ["Predictors", g(p)],
               ["Accuracy (cross-validated)", f"{pct(acc)}%"], ["Balanced accuracy", f"{pct(bal)}%"], ["Cohen's kappa", g(kappa, 4)],
               ["No-information rate (largest group)", f"{pct(nir)}%"], ["  P (accuracy > no-information rate)", pv(p_nir)],
               ["Accuracy on the rows it was trained on", f"{pct(acc_fit)}%"]]
    groups = [[str(lv), g(int(sup[i])), "—" if not math.isfinite(prec[i]) else g(prec[i], 4), g(rec[i], 4), g(f1[i], 4)] for i, lv in enumerate(levels)]
    groups.append(["Mean (macro)", g(n), g(float(np.nanmean(prec)), 4), g(float(rec.mean()), 4), g(float(f1.mean()), 4)])
    conf = [[str(lv)] + [str(int(C[i, j])) for j in range(ng)] + [g(100 * C[i, i] / sup[i], 4)] for i, lv in enumerate(levels)]
    imp_m, imp_sd = D.mean(axis=1), D.std(axis=1, ddof=1) if D.shape[1] > 1 else np.zeros(p)
    order = np.argsort(-imp_m)
    imp = [[names[j], g(float(imp_m[j]), 4), g(float(imp_sd[j]), 4), g(int(D.shape[1]))] for j in order]

    plots = [small_plot("Confusion matrix (cross-validated)", lambda ax: heat(ax, C, levels), 80, 70),
             small_plot("Permutation importance", lambda ax: bars(ax, [names[j] for j in order], imp_m[order], imp_sd[order]), 80, max(40, 18 + 7 * p))]
    if p == 2:
        plots.append(small_plot("Decision regions", lambda ax: regions(ax, full, X, y, pred, names, levels), 90, 75))
    # checks
    if p_nir < 0.05:
        checks.append((True, f"The cross-validated accuracy ({pct(acc)}%) is above what guessing the largest group gives ({pct(nir)}%, {p_text(p_nir)})."))
    else:
        checks.append((False, f"The cross-validated accuracy ({pct(acc)}%) is not clearly above what guessing the largest group gives ({pct(nir)}%, {p_text(p_nir)})."))
    if how != "forest" and acc_fit - acc > 0.15:  # a forest always fits its own rows: not a sign there
        checks.append((False, f"On the rows it was trained on the model is right {pct(acc_fit)}% of the time, but only {pct(acc)}% on rows it has not seen: it learns the rows more than the pattern (overfitting)."))
    if kind == "kfold" and nf < int(o.get("folds") or 5):
        checks.append((None, f"The smallest group has {int(counts.min())} rows, so {nf} folds were used."))
    if counts.max() > 3 * counts.min():
        checks.append((None, "The groups are of very different sizes: read the balanced accuracy and each group's recall, not only the accuracy."))
    if n < 10 * ng:
        checks.append((None, f"Only {n} rows for {ng} groups: the accuracy is uncertain; leave-one-out cross-validation uses the most of a small table."))
    if left:
        checks.append((None, f"{left} row{'s' if left > 1 else ''} with a missing value left out."))
    checks.append((None, f"Seed {seed}: every random step uses it (the folds, the shuffles for importance and a random forest's trees), so the same data give the same numbers."))
    top = names[order[0]]
    if kind == "loo":
        ans = f"{title} classifies {pct(acc)}% of the rows correctly in leave-one-out cross-validation (balanced accuracy {pct(bal)}%, Cohen's kappa {g(kappa, 3)}); guessing the largest group gives {pct(nir)}%. {top} matters most."
    else:
        ans = f"{title} classifies {pct(acc)}% of the rows correctly in {nf}-fold cross-validation (balanced accuracy {pct(bal)}%, Cohen's kappa {g(kappa, 3)}); guessing the largest group gives {pct(nir)}%. {top} matters most."
    imp_title = "Permutation importance (drop in accuracy when a predictor is shuffled, on held-out rows)"
    return result("Classification", ans, [
        {"name": "Summary", "tables": [{"title": "Cross-validated performance", "columns": ["", "Value"], "rows": summary},
                                       {"title": "Confusion matrix (rows: actual group; columns: predicted)", "columns": ["Group"] + [str(v) for v in levels] + ["Correct (%)"], "rows": conf}]},
        {"name": "Groups", "tables": [{"title": "Each group (cross-validated)", "columns": ["Group", "Rows", "Precision", "Recall", "F1"], "rows": groups}]},
        {"name": "Importance", "tables": [{"title": imp_title, "columns": ["Predictor", "Mean drop", "SD", "Shuffles"], "rows": imp}]},
        {"name": "Predictions", "tables": [{"title": "Each row: actual and cross-validated group", "columns": ["Row", "Actual", "Predicted", "Correct"],
                                            "rows": [[row_name(table, r), str(levels[y[i]]), str(levels[pred[i]]), "Yes" if y[i] == pred[i] else "No"] for i, r in enumerate(used)]}]}],
        checks, plots=plots,
        methods=f"Rows were classified into {ng} groups from {p} predictor{'s' * (p > 1)} ({', '.join(names)}; n = {n}) by a {title.lower()} ({detail}"
                f"{'; predictors standardised within each training set' if how in ('svm', 'knn') else ''}) in scikit-learn, in Datum Plot. Performance was estimated by {cvname} "
                f"cross-validation (seed {seed}): accuracy, balanced accuracy, Cohen's kappa and per-group precision, recall and F1. Predictor importance is the mean drop in "
                f"held-out accuracy over {reps} random permutations of each predictor per fold.",
        code=code(how, o, "LeaveOneOut()" if kind == "loo" else f"StratifiedKFold(n_splits={nf}, shuffle=True, random_state={seed})", seed))


def row_name(table, r):
    rt = table.get("rowTitles") or []
    return rt[r].strip() if r < len(rt) and rt[r] and rt[r].strip() else str(r + 1)


def code(how, o, cv, seed):
    m = {"svm": f"make_pipeline(StandardScaler(), SVC(kernel='{kernel_of(o)}', C={float(o.get('cost') or 1)}, probability=True, random_state={seed}))",
         "forest": f"RandomForestClassifier(n_estimators={max(10, int(o.get('trees') or 200))}, random_state={seed})",
         "knn": f"make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors={max(1, int(o.get('k') or 5))}))"}[how]
    return ("import numpy as np\nfrom sklearn.pipeline import make_pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.svm import SVC\n"
            "from sklearn.ensemble import RandomForestClassifier\nfrom sklearn.neighbors import KNeighborsClassifier\n"
            "from sklearn.model_selection import StratifiedKFold, LeaveOneOut, cross_val_predict\n"
            "from sklearn.metrics import accuracy_score, balanced_accuracy_score, cohen_kappa_score, confusion_matrix, classification_report\n"
            "from sklearn.inspection import permutation_importance\n"
            "X = np.array([...])  # rows × predictors\ny = np.array([...])  # each row's group\n"
            f"model = {m}\npred = cross_val_predict(model, X, y, cv={cv})\n"
            "print(accuracy_score(y, pred), balanced_accuracy_score(y, pred), cohen_kappa_score(y, pred))\n"
            "print(confusion_matrix(y, pred)); print(classification_report(y, pred))")


# ---------- pictures ----------
def heat(ax, C, levels):
    ng = len(levels)
    share = C / np.maximum(C.sum(axis=1, keepdims=True), 1)
    ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
    for i in range(ng):
        for j in range(ng):
            ax.text(j, i, str(int(C[i, j])), ha="center", va="center", fontsize=7, color="white" if share[i, j] > 0.6 else "#1A2433")
    lab = [str(v)[:10] for v in levels]
    ax.set_xticks(range(ng), lab, rotation=30 if ng > 3 else 0); ax.set_yticks(range(ng), lab)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    for s in ("top", "right"):
        ax.spines[s].set_visible(True)


def bars(ax, names, m, sd):
    yy = np.arange(len(names))[::-1]
    ax.barh(yy, m, xerr=sd, color=COLORS[0], ecolor="#5A6878", capsize=2, height=0.6)
    ax.axvline(0, color="#8D9AAB", lw=0.8)
    ax.set_yticks(yy, [s[:16] for s in names])
    ax.set_xlabel("Drop in accuracy")


def regions(ax, full, X, y, pred, names, levels):
    from matplotlib.colors import ListedColormap
    ng = len(levels)
    lo, hi = X.min(axis=0), X.max(axis=0)
    pad = 0.06 * np.where(hi > lo, hi - lo, 1)
    gx, gy = np.meshgrid(np.linspace(lo[0] - pad[0], hi[0] + pad[0], 160), np.linspace(lo[1] - pad[1], hi[1] + pad[1], 160))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        Z = full.predict(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape)
    cols = [COLORS[i % 8] for i in range(ng)]
    ax.contourf(gx, gy, Z, levels=np.arange(ng + 1) - 0.5, cmap=ListedColormap(cols), alpha=0.18)
    for i, lv in enumerate(levels):
        ok, bad = (y == i) & (pred == i), (y == i) & (pred != i)
        ax.plot(X[ok, 0], X[ok, 1], "o", ms=3.5, color=cols[i], label=str(lv)[:14])
        ax.plot(X[bad, 0], X[bad, 1], "x", ms=4.5, color=cols[i])
    if np.any(y != pred):
        ax.plot([], [], "x", ms=4.5, color="#5A6878", label="Wrong in cross-validation")
    ax.set_xlabel(names[0]); ax.set_ylabel(names[1])
    ax.legend(fontsize=6, frameon=False)


# ---------- Predict New Rows (the shared contract with 0.6.2) ----------
def predict(table, options, new_table, sets=None):
    """The model the options describe, refitted on every row of `table` (the same seed), applied to `new_table`'s rows:
    (columns, rows), each row its name, the predicted group and each group's probability. The new table's predictors are
    found by their data sets' titles, else in the same order."""
    o = options or {}
    ks = list(range(len(table["sets"]))) if not sets else list(sets)
    X, G, names, levels, _, _ = frame(table, ks, o)
    y = np.array([levels.index(v) for v in G])
    if len(levels) < 2:
        raise ValueError("The Answer needs at least two groups.")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = model(o, len(y), proba=True).fit(X, y)
    y0 = answer_of(o)
    xs = [k for k in ks if k != y0]
    titles = [name_of(new_table, k) for k in range(len(new_table["sets"]))]
    at = [titles.index(nm) if nm in titles else None for nm in names]
    if any(a is None for a in at):  # by position: the same layout as the training table
        if len(new_table["sets"]) <= max(xs):
            raise ValueError(f"The new table needs the predictors {', '.join(names)}.")
        at = xs
    ex = {tuple(e) for e in new_table.get("excluded", [])}
    cols = set_columns(new_table)
    rows, full = [], []
    for r in range(int(new_table.get("rows") or 0)):
        v = [value(new_table, r, cols[k][0], ex) for k in at]
        if any(a is not None for a in v):
            rows.append([row_name(new_table, r), "—"] + ["—"] * len(levels))
            if all(a is not None for a in v):
                full.append((len(rows) - 1, v))
    if full:
        Xn = np.array([v for _, v in full], float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            P, K = m.predict_proba(Xn), m.predict(Xn)
        for (i, _), k, pr in zip(full, K, P):
            rows[i][1:] = [str(levels[int(k)])] + [g(float(q), 4) for q in pr]
    return ["Row", "Predicted group"] + [f"P({lv})" for lv in levels], rows
