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


def clustermap_figure(fig, ax, table, graph, colors, size):
    """Rows × variables as colours (each variable standardised unless `scale` is off), rows and variables reordered
    by hierarchical clustering, with their dendrograms on the left and on top."""
    from scipy.cluster.hierarchy import dendrogram, linkage
    from .graph import colorbar, colormap
    V, names = all_vars(table)
    rows = row_names(table, V)
    Z = (V - V.mean(0)) / np.where(V.std(0, ddof=1) > 0, V.std(0, ddof=1), 1) if graph.get("scale", True) is not False else V
    lr = linkage(Z, "ward") if len(Z) > 1 else None
    lc = linkage(Z.T, "ward") if Z.shape[1] > 1 else None
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 5], height_ratios=[1, 5], wspace=0.01, hspace=0.01)
    ax.set_subplotspec(gs[1, 1])
    left, top = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[0, 1])
    ro = dendrogram(lr, orientation="left", ax=left, no_labels=True, color_threshold=0, above_threshold_color="#3A4655")["leaves"][::-1] if lr is not None else list(range(len(Z)))
    co = dendrogram(lc, ax=top, no_labels=True, color_threshold=0, above_threshold_color="#3A4655")["leaves"] if lc is not None else list(range(Z.shape[1]))
    for a in (left, top):
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
    M = Z[np.ix_(ro, co)]
    lim = float(np.nanmax(np.abs(M))) or 1.0
    im = ax.imshow(M, aspect="auto", cmap=colormap(graph) if graph.get("cmap") else "RdBu_r", vmin=-lim if graph.get("scale", True) is not False else None, vmax=lim if graph.get("scale", True) is not False else None, interpolation="nearest")
    ax.set_xticks(range(len(co)), [names[i] for i in co], rotation=90, fontsize=size * 0.75)
    if len(ro) <= 30:  # more rows than that are too many to read
        ax.set_yticks(range(len(ro)), [rows[i] for i in ro], fontsize=size * 0.65)
        ax.yaxis.tick_right()
    else:
        ax.set_yticks([])
    ax.tick_params(length=0)
    colorbar(fig, im, ax, graph, "z-score" if graph.get("scale", True) is not False else "Value", {"fontsize": size * 0.8}, size * 0.7, pad=0.12 if len(ro) <= 30 else 0.03)
    if graph.get("title") and graph.get("showTitle", True):
        fig.suptitle(graph["title"], fontweight="bold", fontsize=size * 1.15)
    return fig, ax, None, []


def corrplot_figure(fig, ax, table, graph, colors, size):
    """The correlation matrix (Pearson, or Spearman when `method` is spearman) as coloured circles whose size is |r|,
    with r written in the lower triangle; variables in cluster order unless `order` is off."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform
    from scipy.stats import spearmanr
    from .graph import colorbar
    V, names = all_vars(table)
    R = np.atleast_2d(spearmanr(V).statistic) if graph.get("method") == "spearman" else np.corrcoef(V, rowvar=False)
    if R.shape == ():
        R = np.array([[1.0]])
    n = len(names)
    order = list(range(n))
    if graph.get("order", True) is not False and n > 2:
        D = np.clip(1 - R, 0, 2)
        np.fill_diagonal(D, 0)
        order = list(leaves_list(linkage(squareform(D, checks=False), "average")))
    R = R[np.ix_(order, order)]
    names = [names[i] for i in order]
    import matplotlib
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    from matplotlib.patches import Circle
    norm, cmap = Normalize(-1, 1), matplotlib.colormaps["RdBu_r"]
    for i in range(n):
        for j in range(n):
            r = R[i, j]
            if j > i or i == j:
                ax.add_patch(Circle((j, i), 0.45 * math.sqrt(abs(r)), color=cmap(norm(r)), lw=0))
            else:
                ax.text(j, i, f"{r:.2f}".replace("-", "−"), ha="center", va="center", fontsize=size * 0.7, color=cmap(norm(r)) if abs(r) > 0.3 else "#555555")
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
    colorbar(fig, sm, ax, graph, "Spearman ρ" if graph.get("method") == "spearman" else "Pearson r", {"fontsize": size * 0.8}, size * 0.7)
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
    from each of 16 sectors, stacked by speed class (`classes`, default 5 equal steps up to the largest)."""
    from .graph import colormap
    V, names = variables(table, 2)
    d, v = V[:, 0] % 360, V[:, 1]
    fig.delaxes(ax)
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    nsec = int(graph.get("sectors") or 16)
    w = 2 * math.pi / nsec
    sec = np.floor(((d + 180 / nsec) % 360) / (360 / nsec)).astype(int) % nsec
    nb = int(graph.get("classes") or 5)
    edges = np.linspace(0, float(v.max()) if v.max() > 0 else 1.0, nb + 1)
    cls = np.clip(np.searchsorted(edges, v, side="right") - 1, 0, nb - 1)
    base = np.zeros(nsec)
    cmap = colormap(graph)
    for b in range(nb):
        f = np.array([np.sum((sec == s) & (cls == b)) for s in range(nsec)]) / len(d) * 100
        ax.bar(np.arange(nsec) * w, f, width=w * 0.95, bottom=base, color=cmap((b + 0.5) / nb), edgecolor="white", lw=0.4,
               label=f"{edges[b]:.3g}–{edges[b + 1]:.3g}")
        base += f
    ax.set_xticks(np.arange(0, 2 * math.pi, math.pi / 4), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"], fontsize=size * 0.8)
    ax.tick_params(axis="y", labelsize=size * 0.6)
    ax.set_rlabel_position(202.5)  # the percentages along a quiet direction, between sectors
    from matplotlib.ticker import FuncFormatter
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    leg = ax.legend(title=names[1], title_fontsize=size * 0.8, fontsize=size * 0.7, frameon=False, loc="upper left", bbox_to_anchor=(1.08, 1)) if (graph.get("legend") or {}).get("show", True) else None
    title(ax, graph, size)
    return fig, ax, leg, []
