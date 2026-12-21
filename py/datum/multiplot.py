"""Graphs of many variables (0.5.16, D51): a clustered heat map with dendrograms, a correlation plot, parallel
coordinates and a wind rose. Clustering is SciPy's hierarchical (Ward on the standardised values; for the correlation
plot, average linkage on 1 − r)."""
import math

import numpy as np

from .special import title, variables


def all_vars(table, most=40):
    n = min(len(table["sets"]), most)
    if n < 2:
        raise ValueError("This graph needs at least two variables (columns).")
    V, names = variables(table, n)
    if len(V) < 2:
        raise ValueError("This graph needs at least two rows with every value.")
    return V, names


def row_names(table, V):
    from .stats import set_columns, value
    rt = table.get("rowTitles") or []
    spans = set_columns(table)
    ex = {tuple(e) for e in table.get("excluded", [])}
    out = []
    for r in range(table["rows"]):
        v = [value(table, r, c0, ex) for c0, _ in spans[:V.shape[1]]]
        if all(x is not None and math.isfinite(x) for x in v):
            out.append(rt[r] if r < len(rt) and rt[r] else str(r + 1))
    return out


def diverging(graph):
    """0.6.22 (#135): the graph's colour map when you chose one, else red–blue around zero."""
    import matplotlib
    from .graph import CMAPS, colormap
    return colormap(graph) if (graph.get("palette") or "").strip() in CMAPS else matplotlib.colormaps["RdBu_r"].reversed() if graph.get("cmapReverse") else matplotlib.colormaps["RdBu_r"]


def clustermap_figure(fig, ax, table, graph, colors, size):
    """Rows × variables as colours, rows and variables reordered by hierarchical clustering, with their dendrograms on
    the left and on top. 0.6.22 (#135), from Format Graph › Plot (`plot`): `scale` "" each variable (z-scores), "rows"
    or "none"; `cluster` "" both, "rows", "cols" or "none"; `linkage` "" Ward, average, complete or single, with
    `distance` "" Euclidean, correlation or cityblock (Ward needs Euclidean); `dendro` the dendrograms' share of the
    picture; `values` each cell's value; `rowLabels` "" up to 30 rows, "show" or "hide"."""
    from scipy.cluster.hierarchy import dendrogram, linkage
    from .graph import colorbar, colormap
    look = graph.get("plot") or {}
    V, names = all_vars(table)
    rows = row_names(table, V)
    sc = look.get("scale") or ("none" if graph.get("scale") is False else "")
    sd = lambda a, ax_: np.where(a.std(ax_, ddof=1, keepdims=True) > 0, a.std(ax_, ddof=1, keepdims=True), 1)
    Z = (V - V.mean(0)) / sd(V, 0) if sc == "" else (V - V.mean(1, keepdims=True)) / sd(V, 1) if sc == "rows" and V.shape[1] > 1 else V
    how = look.get("linkage") if look.get("linkage") in ("average", "complete", "single") else "ward"
    dist = look.get("distance") if look.get("distance") in ("correlation", "cityblock") and how != "ward" else "euclidean"
    cl = look.get("cluster") or ""
    link = lambda A: linkage(A, how, metric=dist) if len(A) > 1 and np.isfinite(A).all() else None
    lr = link(Z) if cl in ("", "rows") else None
    lc = link(Z.T) if cl in ("", "cols") else None
    share = min(0.45, max(0.0, float(look["dendro"]))) if isinstance(look.get("dendro"), (int, float)) else 1 / 6
    w = [share, 1 - share] if share > 0 and lr is not None else [0.0001, 1]
    h = [share, 1 - share] if share > 0 and lc is not None else [0.0001, 1]
    gs = fig.add_gridspec(2, 2, width_ratios=w, height_ratios=h, wspace=0.01, hspace=0.01)
    ax.set_subplotspec(gs[1, 1])
    left, top = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[0, 1])
    dk = dict(no_labels=True, color_threshold=0, above_threshold_color="#3A4655")
    ro = dendrogram(lr, orientation="left", ax=left, **dk)["leaves"][::-1] if lr is not None else list(range(len(Z)))
    co = dendrogram(lc, ax=top, **dk)["leaves"] if lc is not None else list(range(Z.shape[1]))
    for a in (left, top):
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
        if (a is left and lr is None) or (a is top and lc is None) or share == 0:
            a.set_visible(False)
    M = Z[np.ix_(ro, co)]
    lim = float(np.nanmax(np.abs(M))) or 1.0
    z = sc != "none"
    im = ax.imshow(M, aspect="auto", cmap=diverging(graph) if z else colormap(graph), vmin=-lim if z else None, vmax=lim if z else None, interpolation="nearest")
    if look.get("values") and len(M) <= 40 and M.shape[1] <= 40:  # more are too small to read
        for (i, j), v in np.ndenumerate(M):
            ax.text(j, i, f"{v:.2g}".replace("-", "−"), ha="center", va="center", fontsize=size * 0.55, color="white" if z and abs(v) > 0.6 * lim else "#222222")
    ax.set_xticks(range(len(co)), [names[i] for i in co], rotation=90, fontsize=size * 0.75)
    shown = look.get("rowLabels") == "show" or (look.get("rowLabels") != "hide" and len(ro) <= 30)  # more rows than that are too many to read
    if shown:
        ax.set_yticks(range(len(ro)), [rows[i] for i in ro], fontsize=size * 0.65)
        ax.yaxis.tick_right()
    else:
        ax.set_yticks([])
    ax.tick_params(length=0)
    colorbar(fig, im, ax, graph, "z-score" if z else "Value", {"fontsize": size * 0.8}, size * 0.7, pad=0.12 if shown else 0.03)
    if graph.get("title") and graph.get("showTitle", True):
        fig.suptitle(graph["title"], fontweight="bold", fontsize=size * 1.15)
    return fig, ax, None, []


def corrplot_figure(fig, ax, table, graph, colors, size):
    """The correlation matrix (Pearson, or Spearman) as coloured shapes sized by |r|, with r written in the lower
    triangle; variables in cluster order unless `order` is off. 0.6.22 (#135), from Format Graph › Plot (`plot`):
    `method` pearson or spearman; `shape` "" circles, squares, ellipses (leaning with r) or "colour" (whole cells);
    `upper` and `lower` what each triangle shows ("shape", "number", "none"; usually shapes above, numbers below);
    `signif` a level: pairs with a larger p crossed out; `decimals`; the colour map when you chose one."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform
    from scipy.stats import spearmanr, t as tdist
    from .graph import colorbar
    look = graph.get("plot") or {}
    V, names = all_vars(table)
    spear = (look.get("method") or graph.get("method")) == "spearman"
    R = np.atleast_2d(spearmanr(V).statistic) if spear else np.corrcoef(V, rowvar=False)
    if R.shape == ():
        R = np.array([[1.0]])
    n, m = len(names), len(V)
    order = list(range(n))
    if graph.get("order", True) is not False and look.get("cluster") != "off" and n > 2:
        D = np.clip(1 - R, 0, 2)
        np.fill_diagonal(D, 0)
        order = list(leaves_list(linkage(squareform(D, checks=False), "average")))
    R = R[np.ix_(order, order)]
    names = [names[i] for i in order]
    with np.errstate(divide="ignore", invalid="ignore"):  # each pair's two-sided p (the same t for Spearman's ρ)
        T = R * np.sqrt((m - 2) / np.clip(1 - R ** 2, 1e-300, None))
        P = 2 * tdist.sf(np.abs(T), m - 2) if m > 2 else np.ones_like(R)
    alpha = look.get("signif") if isinstance(look.get("signif"), (int, float)) and 0 < look["signif"] < 1 else None
    d = int(look["decimals"]) if isinstance(look.get("decimals"), (int, float)) and 0 <= look["decimals"] <= 6 else 2
    shape, up, low = look.get("shape") or "", look.get("upper") or "shape", look.get("lower") or "number"
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    from matplotlib.patches import Circle, Ellipse, Rectangle
    norm, cmap = Normalize(-1, 1), diverging(graph)
    for i in range(n):
        for j in range(n):
            r = R[i, j]
            what = "shape" if i == j else up if j > i else low
            c = cmap(norm(r))
            if what == "shape":
                if shape == "colour":
                    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, color=c, lw=0))
                elif shape == "square":
                    h = 0.9 * math.sqrt(abs(r))
                    ax.add_patch(Rectangle((j - h / 2, i - h / 2), h, h, color=c, lw=0))
                elif shape == "ellipse":
                    ax.add_patch(Ellipse((j, i), 0.95, max(0.05, 0.95 * (1 - abs(r))), angle=-45 if r > 0 else 45, color=c, lw=0))
                else:
                    ax.add_patch(Circle((j, i), 0.45 * math.sqrt(abs(r)), color=c, lw=0))
            elif what == "number":  # a pair that is not significant: its number in light grey
                weak = alpha is not None and i != j and P[i, j] > alpha
                ax.text(j, i, f"{r:.{d}f}".replace("-", "−"), ha="center", va="center", fontsize=size * 0.7, color="#B8C0CA" if weak else c if abs(r) > 0.3 else "#555555")
            if alpha is not None and i != j and what == "shape" and P[i, j] > alpha:
                ax.plot([j - 0.3, j + 0.3], [i - 0.3, i + 0.3], color="#333333", lw=0.6)
                ax.plot([j - 0.3, j + 0.3], [i + 0.3, i - 0.3], color="#333333", lw=0.6)
    ax.set_xlim(-0.5, n - 0.5); ax.set_ylim(n - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.set_xticks(range(n), names, rotation=90, fontsize=size * 0.75)
    ax.set_yticks(range(n), names, fontsize=size * 0.75)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, n), minor=True); ax.set_yticks(np.arange(-0.5, n), minor=True)
    ax.grid(which="minor", color="#E3E7EC", lw=0.5); ax.tick_params(which="minor", length=0)
    sm = ScalarMappable(norm=norm, cmap=cmap)
    colorbar(fig, sm, ax, graph, "Spearman ρ" if spear else "Pearson r", {"fontsize": size * 0.8}, size * 0.7)
    if alpha is not None:
        ax.annotate(f"× / grey: p > {alpha:g}", (1, 1), xycoords="axes fraction", xytext=(0, size * 0.3), textcoords="offset points", ha="right", va="bottom", fontsize=size * 0.65, color="#555555")
    title(ax, graph, size)
    return fig, ax, None, []


def parallel_figure(fig, ax, table, graph, colors, size):
    """Each row a line across the variables, each variable scaled to its own range (its min and max written at the
    ends of its axis); rows coloured by their row title (a group), or by the first variable."""
    from .graph import colormap
    look = graph.get("plot") or {}  # 0.6.14 (D79, #123): one colour, the lines' width and opacity
    V, names = all_vars(table)
    rows = row_names(table, V)
    lo, hi = V.min(0), V.max(0)
    S = (V - lo) / np.where(hi > lo, hi - lo, 1)
    n = len(names)
    xs = np.arange(n)
    titled = bool(table.get("rowTitles")) and any(r for r in (table.get("rowTitles") or []))
    groups = list(dict.fromkeys(rows)) if titled and len(set(rows)) <= 12 else None
    handles = {}
    for i, s in enumerate(S):
        if groups:
            c = colors[groups.index(rows[i]) % len(colors)]
        else:
            c = colormap(graph)(float(S[i, 0]))
        h, = ax.plot(xs, s, color=look.get("color") or c, lw=float(look.get("lineWidth") or 0.8), alpha=0.6 if look.get("alpha") is None else look["alpha"])  # 0.6.14 (D79)
        if groups:
            handles.setdefault(rows[i], h)
    for j in xs:
        ax.axvline(j, color="#3A4655", lw=0.8, zorder=0)
        ax.text(j, 1.02, f"{hi[j]:.3g}".replace("-", "−"), ha="center", va="bottom", fontsize=size * 0.65)
        ax.text(j, -0.02, f"{lo[j]:.3g}".replace("-", "−"), ha="center", va="top", fontsize=size * 0.65)
    ax.set_xticks(xs, names, fontsize=size * 0.8)
    ax.tick_params(axis="x", length=0, pad=size * 0.9)
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlim(-0.2, n - 0.8)
    ax.set_ylim(-0.08, 1.08)
    leg = ax.legend(list(handles.values()), list(handles), fontsize=size * 0.75, frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1)) if handles and (graph.get("legend") or {}).get("show", True) else None
    title(ax, graph, size)
    return fig, ax, leg, []


def windrose_figure(fig, ax, table, graph, colors, size):
    """The first variable a direction in degrees (0 = north, clockwise), the second a speed: how often the wind blows
    from each sector, stacked by speed class. 0.6.22 (#135), from Format Graph › Plot (`plot`): `sectors` 8, 16 or 32;
    `bins` the classes' edges as typed ("2, 4, 8": below 2, 2–4, 4–8, 8 and more) or `classes` equal steps up to the
    largest (5); `radial` "" percent or "count", up to `rmax`; `calm` a speed below which the wind counts as calm,
    left out of the sectors and written in a circle at the middle."""
    from .graph import colormap
    look = graph.get("plot") or {}
    V, names = variables(table, 2)
    d, v = V[:, 0] % 360, V[:, 1]
    calm = float(look["calm"]) if isinstance(look.get("calm"), (int, float)) and look["calm"] > 0 else None
    total = len(d)
    if calm is not None:
        still = v < calm
        ncalm, d, v = int(still.sum()), d[~still], v[~still]
    fig.delaxes(ax)
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    nsec = int(look.get("sectors") or graph.get("sectors") or 16)
    nsec = nsec if nsec in (4, 8, 12, 16, 32, 36) else 16
    w = 2 * math.pi / nsec
    sec = np.floor(((d + 180 / nsec) % 360) / (360 / nsec)).astype(int) % nsec
    typed = sorted({float(x) for x in str(look.get("bins") or "").replace(";", ",").split(",") if _num(x) is not None and float(x) > 0})
    top = float(v.max()) if len(v) and v.max() > 0 else 1.0
    if typed:
        edges = np.array([calm or 0.0] + [x for x in typed if x > (calm or 0.0)] + [math.inf])
    else:
        nb = int(look.get("classes") or graph.get("classes") or 5)
        edges = np.linspace(calm or 0.0, top, max(1, min(12, nb)) + 1)
    nb = len(edges) - 1
    cls = np.clip(np.searchsorted(edges, v, side="right") - 1, 0, nb - 1)
    count = look.get("radial") == "count"
    base = np.zeros(nsec)
    cmap = colormap(graph)
    g = lambda x: f"{x:.3g}"
    for b in range(nb):
        f = np.array([np.sum((sec == s) & (cls == b)) for s in range(nsec)], float) / (1 if count else max(total, 1) / 100)
        lab = f"≥ {g(edges[b])}" if math.isinf(edges[b + 1]) else f"{g(edges[b])}–{g(edges[b + 1])}"
        ax.bar(np.arange(nsec) * w, f, width=w * 0.95, bottom=base, color=cmap((b + 0.5) / nb), edgecolor="white", lw=0.4, label=lab)
        base += f
    if isinstance(look.get("rmax"), (int, float)) and look["rmax"] > 0:
        ax.set_rlim(0, float(look["rmax"]))
    ax.set_xticks(np.arange(0, 2 * math.pi, math.pi / 4), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"], fontsize=size * 0.8)
    ax.tick_params(axis="y", labelsize=size * 0.6)
    ax.set_rlabel_position(202.5)  # the percentages along a quiet direction, between sectors
    from matplotlib.ticker import FuncFormatter
    if not count:
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    if calm is not None:  # the calm share in a circle at the middle, the sectors starting around it
        ax.set_yticks([y for y in ax.get_yticks() if 0 < y <= ax.get_rmax()])
        r0 = -0.22 * ax.get_rmax()
        ax.set_rorigin(r0)
        ax.plot(np.linspace(0, 2 * math.pi, 120), np.zeros(120), color="#8D9AAB", lw=0.6)
        share = f"{ncalm}" if count else f"{100 * ncalm / max(total, 1):.0f}%"
        ax.text(0, r0, f"Calm\n{share}", ha="center", va="center", fontsize=size * 0.55, clip_on=False)
    leg = ax.legend(title=names[1], title_fontsize=size * 0.8, fontsize=size * 0.7, frameon=False, loc="upper left", bbox_to_anchor=(1.08, 1)) if (graph.get("legend") or {}).get("show", True) else None
    title(ax, graph, size)
    return fig, ax, leg, []


def _num(x):
    try:
        return float(x)
    except ValueError:
        return None
