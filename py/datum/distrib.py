"""Distribution graphs (0.5.15, D50). Column tables: a raincloud (half violin, box and the points), a ridgeline (each
data set's density on its own baseline, overlapping) and kernel densities overlaid. Tables of many variables: a
scatter matrix, a scatter plot with its marginal distributions, and a 2D density (contours of a two-dimensional kernel
density over the points). Densities are Gaussian kernels with Scott's bandwidth (× the graph's `bw`)."""
import math

import numpy as np
from scipy import stats as sst

from .special import title, variables


def kde(v, graph, n=256, lo=None, hi=None):
    """(grid, density) of a Gaussian kernel density of v; Scott's bandwidth × `bw` (default 1)."""
    v = np.asarray(v, float)
    k = sst.gaussian_kde(v, bw_method="scott")
    k.set_bandwidth(k.factor * float(graph.get("bw") or 1))
    sd = float(np.std(v, ddof=1)) if len(v) > 1 else 1.0
    pad = 3 * k.factor * (sd or 1.0)
    xs = np.linspace(v.min() - pad if lo is None else lo, v.max() + pad if hi is None else hi, n)
    return xs, k(xs)


def column_sets(table, graph, colors):
    from .graph import ordered, style_of
    from .groups import summary
    shown = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])
    out = []
    for k in shown:
        v = summary(table, k)[0]
        if v is not None and len(v) > 1 and np.ptp(v) > 0:
            out.append((k, np.asarray(v, float), table["sets"][k].get("title") or f"Data set {chr(65 + k)}", style_of(graph, k, colors)))
    if not out:
        raise ValueError("These graphs need data sets with at least two different values each.")
    return out


def labels(ax, graph, size, xt, yt):
    from .graph import axis_title
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    ax.set_xlabel(axis_title(graph.get("x") or {}, xt, ""), fontsize=size, fontweight=bold)
    ax.set_ylabel(axis_title(graph.get("y") or {}, yt, ""), fontsize=size, fontweight=bold)
    ax.tick_params(labelsize=size * 0.85)


def own_axes(ax, graph, which="xy"):
    """0.6.24 (#138): the X and Y axes' own range and gridlines, which these graphs used to ignore."""
    from .graph import grid_kw, own_range
    for a in which:
        s = graph.get(a) or {}
        rg = own_range(s)
        if rg:
            lo, hi = (ax.get_xlim if a == "x" else ax.get_ylim)()
            (ax.set_xlim if a == "x" else ax.set_ylim)(rg[0] if rg[0] is not None else lo, rg[1] if rg[1] is not None else hi)
        if s.get("grid"):
            ax.grid(True, axis=a, **grid_kw(graph))
            ax.set_axisbelow(True)


def x_range(graph):
    """The X axis's own range as (lo, hi), either None: a density is worked out across it."""
    from .graph import own_range
    return own_range(graph.get("x") or {}) or (None, None)


def raincloud_figure(fig, ax, table, graph, colors, size):
    """Each group: half a violin above its line, a narrow box on the line, and the points jittered below it. 0.6.31
    (#138), from `plot`: the cloud on the `side` "" right or "left" (the points then on the right); the box in white or
    in the group's colour (`boxColor` "group") and its width (`boxWidth`, 0.08); the points' spread (`spreadWidth`,
    0.16) and the legend of the groups (Format Graph › Legend › groups)."""
    from matplotlib.patches import Patch, Rectangle
    from .graph import SYMBOLS, rgba
    look = graph.get("plot") or {}
    sets = column_sets(table, graph, colors)
    rng = np.random.default_rng(7)
    points, handles = [], []
    sgn = -1 if look.get("side") == "left" else 1
    bw = min(0.3, max(0.02, float(look["boxWidth"]))) if isinstance(look.get("boxWidth"), (int, float)) else 0.08
    sw = min(0.4, max(0.02, float(look["spreadWidth"]))) if isinstance(look.get("spreadWidth"), (int, float)) else 0.16
    for i, (k, v, name, st) in enumerate(sets):
        xs, d = kde(v, graph)
        d = 0.38 * d / d.max()
        ax.fill_betweenx(xs, i, i + sgn * d, color=rgba(st["fill"], 0.45 if st["alpha"] is None else st["alpha"]), linewidth=0, zorder=1)
        ax.plot(i + sgn * d, xs, color=st["edge"], lw=0.9, zorder=2)
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        iqr = q3 - q1
        lo, hi = v[v >= q1 - 1.5 * iqr].min(), v[v <= q3 + 1.5 * iqr].max()
        own = look.get("boxColor") == "group"
        ax.add_patch(Rectangle((i - bw / 2, q1), bw, q3 - q1, facecolor=rgba(st["fill"], 0.85) if own else "white", edgecolor=st["edge"] if own else "#222222", lw=0.9, zorder=3))
        ax.plot([i - bw / 2, i + bw / 2], [med, med], color="white" if own else "#222222", lw=1.4, zorder=4)
        ax.plot([i, i], [lo, q1], color="#222222", lw=0.8, zorder=3)
        ax.plot([i, i], [q3, hi], color="#222222", lw=0.8, zorder=3)
        jx = i - sgn * (bw / 2 + 0.04 + sw * rng.random(len(v)))
        if st["symbol"] != "none":  # 0.6.24 (#138): each data set's symbol, or none
            ax.plot(jx, v, SYMBOLS.get(st["symbol"], "o") or "o", ms=st["size"] * 0.6, color=st["color"], alpha=0.75, mec="none", zorder=2)
        handles.append(Patch(facecolor=rgba(st["fill"], 0.6), edgecolor=st["edge"], label=name))
        points.append([k, float(i), float(np.mean(v)), len(v), float(np.std(v, ddof=1)), 0])
    ax.set_xticks(range(len(sets)), [s[2] for s in sets])
    ax.set_xlim(-0.5 if sgn > 0 else -0.55, len(sets) - 0.45 if sgn > 0 else len(sets) - 0.5)
    ax.tick_params(axis="x", length=0)
    labels(ax, graph, size, "", table.get("yTitle") or "")
    own_axes(ax, graph, "y")
    lg = graph.get("legend") or {}
    leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0, fontsize=size * 0.8) if lg.get("groups") and lg.get("show", True) else None
    title(ax, graph, size)
    return fig, ax, leg, points


def ridgeline_figure(fig, ax, table, graph, colors, size):
    """Each data set's density on its own baseline, the first at the top, overlapping by `overlap` (default 0.6).
    0.6.31 (#138), from `plot`: the fill's opacity (`alpha`), the line's width (`lineWidth`), quartile lines
    (`inner` "quartiles"), a rug of the values (`rug`) and colours from the colour map (`colorBy` "map")."""
    from .graph import colormap, rgba
    look = graph.get("plot") or {}
    sets = column_sets(table, graph, colors)
    allv = np.concatenate([s[1] for s in sets])
    sd = float(np.std(allv, ddof=1)) or 1.0
    lo, hi = allv.min() - 0.5 * sd, allv.max() + 0.5 * sd
    rlo, rhi = x_range(graph)  # 0.6.24 (#138): the X axis's own range
    lo, hi = rlo if rlo is not None else lo, rhi if rhi is not None else hi
    dens = [kde(v, graph, lo=lo, hi=hi) for _, v, _, _ in sets]
    top = max(d.max() for _, d in dens)
    step = 1 - float(graph.get("overlap") if graph.get("overlap") is not None else 0.6) * 0.9
    n = len(sets)
    cm_ = colormap(graph) if look.get("colorBy") == "map" else None
    lw = float(look["lineWidth"]) if isinstance(look.get("lineWidth"), (int, float)) and look["lineWidth"] > 0 else 1.0
    for i, ((k, v, name, st), (xs, d)) in enumerate(zip(sets, dens)):
        base = (n - 1 - i) * step
        y = base + d / top
        fill, edge = (cm_(i / max(n - 1, 1)),) * 2 if cm_ else (st["fill"], st["edge"])
        a = look.get("alpha") if isinstance(look.get("alpha"), (int, float)) else (0.6 if st["alpha"] is None else st["alpha"])
        ax.fill_between(xs, base, y, color=rgba(fill, a) if isinstance(fill, str) else (*fill[:3], a), linewidth=0, zorder=2 * i + 1)
        ax.plot(xs, y, color=edge, lw=lw, zorder=2 * i + 2)
        ax.axhline(base, color="#8A96A3", lw=0.5, zorder=0)
        mark = "#222222" if cm_ else edge  # dark on a colour-map fill, where the curve's own colour would vanish
        if look.get("inner") == "quartiles":  # the quartiles as lines up to the curve
            for q, ls in zip(np.percentile(v, [25, 50, 75]), ("--", "-", "--")):
                ax.plot([q, q], [base, base + float(np.interp(q, xs, d)) / top], color=mark, lw=0.8, ls=ls, zorder=2 * i + 2)
        if look.get("rug"):
            ax.plot(v, np.full(len(v), base), "|", color=mark, ms=5, zorder=2 * i + 2)
    ax.set_yticks([(n - 1 - i) * step for i in range(n)], [s[2] for s in sets])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(lo, hi)
    ax.set_ylim(-0.05, (n - 1) * step + 1.1)
    for s in ("left",):
        ax.spines[s].set_visible(False)
    labels(ax, graph, size, table.get("yTitle") or "", "")
    own_axes(ax, graph, "x")
    title(ax, graph, size)
    return fig, ax, None, []


def kde_figure(fig, ax, table, graph, colors, size):
    """The data sets' kernel densities overlaid (area 1 each), with a rug of the values. 0.6.24 (#138), from Format
    Graph › Data Sets (`plot`): `lineWidth`; `fill` "none" for lines only; `points` "hide" for no rug; `scale` ""
    density, "count" (density × n: the count per unit of X) or "max" (each curve's top at 1); the axes' own ranges
    and gridlines."""
    from .graph import rgba
    look = graph.get("plot") or {}
    sets = column_sets(table, graph, colors)
    lo, hi = x_range(graph)
    how = look.get("scale") or ""
    lw = float(look["lineWidth"]) if isinstance(look.get("lineWidth"), (int, float)) and look["lineWidth"] > 0 else 1.4
    handles = []
    for i, (k, v, name, st) in enumerate(sets):
        xs, d = kde(v, graph, lo=lo, hi=hi)
        if look.get("hist"):  # 0.6.31 (#138): a histogram behind, on the curves' own scale
            hv, he = np.histogram(v, bins="auto", density=True)
            hv = hv * len(v) if how == "count" else hv / max(d.max(), 1e-300) if how == "max" else hv
            ax.bar(he[:-1], hv, width=np.diff(he), align="edge", color=rgba(st["fill"], 0.18), edgecolor=rgba(st["edge"], 0.5), linewidth=0.5, zorder=0)
        d = d * len(v) if how == "count" else d / d.max() if how == "max" and d.max() > 0 else d
        if look.get("fill") != "none":
            ax.fill_between(xs, 0, d, color=rgba(st["fill"], 0.2 if st["alpha"] is None else st["alpha"]), linewidth=0)
        h, = ax.plot(xs, d, color=st["color"], lw=lw, label=name)
        handles.append(h)
        if look.get("points") != "hide":
            ax.plot(v, np.full(len(v), -0.02 * (i + 1)), "|", color=st["color"], ms=5, transform=ax.get_xaxis_transform())
    ax.set_ylim(bottom=0)
    if lo is not None or hi is not None:
        ax.set_xlim(lo if lo is not None else ax.get_xlim()[0], hi if hi is not None else ax.get_xlim()[1])
    labels(ax, graph, size, table.get("yTitle") or "", {"count": "Count per unit", "max": "Density (scaled to 1)"}.get(how, "Density"))
    own_axes(ax, graph)
    leg = ax.legend(fontsize=size * 0.8, frameon=False) if len(sets) > 1 and (graph.get("legend") or {}).get("show", True) else None
    title(ax, graph, size)
    return fig, ax, leg, []


def matrix_figure_vars(fig, ax, table, graph, colors, size):
    """Every pair of variables (up to 8): scatter plots below the diagonal, densities on it, and the correlation r
    above it. 0.6.28 (#142), from Format Graph › Plot (`plot`): `diag` "" density, "hist" or "name"; `upper` "" r,
    "scatter" or "none"; r in a fixed size (`fixedR`) and with `decimals`; a least-squares line in each scatter (`fit`).
    The first row's panel carries its Y label too."""
    from .graph import SYMBOLS
    look = graph.get("plot") or {}  # 0.6.14 (D79, #123): one colour, the symbols, their size and opacity
    colors = [look.get("color") or colors[0]] + list(colors[1:])
    n = min(len(table["sets"]), 8)
    V, names = variables(table, n)
    gs = fig.add_gridspec(n, n, hspace=0.08, wspace=0.08)
    ax.set_subplotspec(gs[n - 1, 0])
    axes = {}
    diag, upper = look.get("diag") or "", look.get("upper") if look.get("upper") in ("scatter", "none") else ""
    dec = int(look["decimals"]) if isinstance(look.get("decimals"), (int, float)) and 0 <= look["decimals"] <= 6 else 2
    mk = SYMBOLS.get(look.get("symbol") or "circle", "o") or "o"

    def scatter(a, j, i):
        a.plot(V[:, j], V[:, i], mk, ms=float(look.get("size") or 2.2), color=colors[0], alpha=0.7 if look.get("alpha") is None else look["alpha"], mec="none")
        if look.get("fit") and len(V) > 2 and np.ptp(V[:, j]) > 0:
            b1, b0 = np.polyfit(V[:, j], V[:, i], 1)
            xx = np.array([V[:, j].min(), V[:, j].max()])
            a.plot(xx, b0 + b1 * xx, color="#222222", lw=0.9)
    for i in range(n):
        for j in range(n):
            a = ax if (i, j) == (n - 1, 0) else fig.add_subplot(gs[i, j])
            axes[i, j] = a
            a.tick_params(labelsize=size * 0.7)
            if i == j:  # 0.6.21 (#136): a variable given its own colour shows it here
                s = (graph.get("sets") or [{}] * n)[i] if i < len(graph.get("sets") or []) else {}
                c = s.get("color") if s.get("color") and s.get("_own", True) and not look.get("color") else colors[0]
                if diag == "name":
                    a.text(0.5, 0.5, names[i], ha="center", va="center", transform=a.transAxes, fontsize=size * 0.9, fontweight="bold")
                    a.set_xticks([])
                elif diag == "hist":
                    a.hist(V[:, i], bins="auto", color=c, alpha=s.get("alpha") if isinstance(s.get("alpha"), (int, float)) else 0.5, edgecolor="white", linewidth=0.4)
                else:
                    xs, d = kde(V[:, i], graph) if np.ptp(V[:, i]) > 0 else (V[:2, i], np.zeros(2))
                    a.fill_between(xs, 0, d, color=c, alpha=s.get("alpha") if isinstance(s.get("alpha"), (int, float)) else 0.35, lw=0)  # 0.6.30 (#136): its own opacity
                    a.plot(xs, d, color=c, lw=1)
                a.set_yticks([])
            elif i > j or upper == "scatter":
                scatter(a, j, i)
            else:
                if upper != "none":
                    r = float(np.corrcoef(V[:, j], V[:, i])[0, 1]) if len(V) > 2 else float("nan")
                    grow = 0.8 if look.get("fixedR") else (0.7 + 0.5 * abs(r) if math.isfinite(r) else 0.8)
                    a.text(0.5, 0.5, f"r = {r:.{dec}f}".replace("-", "−"), ha="center", va="center", transform=a.transAxes, fontsize=size * grow)
                a.set_xticks([]); a.set_yticks([])
                for s in a.spines.values():
                    s.set_visible(False)
            if i < n - 1:
                a.tick_params(labelbottom=False)
            else:
                a.set_xlabel(names[j], fontsize=size * 0.8)
            if j > 0 or (i == 0 and diag != "name"):
                a.tick_params(labelleft=False)
            if j == 0 and (i > 0 or diag != "name"):  # 0.6.28 (#142): the first row's label too
                a.set_ylabel(names[i], fontsize=size * 0.8)
            for s in ("top", "right"):
                a.spines[s].set_visible(False)
    if graph.get("title") and graph.get("showTitle", True):
        fig.suptitle(graph["title"], fontweight="bold", fontsize=size * 1.15)
    return fig, ax, None, []


def marginal_figure(fig, ax, table, graph, colors, size):
    """The first variable on X, the second on Y, with each one's distribution along its edge: a histogram, a box plot
    or a density (`margin`)."""
    V, names = variables(table, 2)
    x, y = V[:, 0], V[:, 1]
    look = graph.get("plot") or {}  # 0.6.14 (D79, #123): one colour, the symbols, their size and opacity
    colors = [look.get("color") or colors[0]] + list(colors[1:])
    from .graph import SYMBOLS
    ax.plot(x, y, SYMBOLS.get(look.get("symbol") or "circle", "o") or "o", ms=float(look.get("size") or 3.2), color=colors[0], alpha=0.75 if look.get("alpha") is None else look["alpha"], mec="white", mew=0.4)
    # 0.6.34 (#142): the margins' size (`marginSize`, a share of the plot, 0.22), bins (`marginBins`) and colour (`marginColor`)
    ms = min(0.6, max(0.05, float(look["marginSize"]))) if isinstance(look.get("marginSize"), (int, float)) else 0.22
    top, right = ax.inset_axes([0, 1.03, 1, ms], sharex=ax), ax.inset_axes([1.03, 0, ms, 1], sharey=ax)
    how = graph.get("margin") or "hist"
    mc = look.get("marginColor") or colors[0]
    bins = int(look["marginBins"]) if isinstance(look.get("marginBins"), (int, float)) and 2 <= look["marginBins"] <= 200 else "auto"
    for a, v, horiz in ((top, x, False), (right, y, True)):
        if how == "box":
            a.boxplot(v, vert=not horiz, widths=0.6, patch_artist=True, boxprops={"facecolor": mc, "alpha": 0.4}, medianprops={"color": "#222222"}, flierprops={"markersize": 2})
        elif how == "kde" and np.ptp(v) > 0:
            xs, d = kde(v, graph)
            (a.fill_betweenx(xs, 0, d, color=mc, alpha=0.35, lw=0) if horiz else a.fill_between(xs, 0, d, color=mc, alpha=0.35, lw=0))
        else:
            a.hist(v, bins=bins, orientation="horizontal" if horiz else "vertical", color=mc, alpha=0.5, edgecolor="white")
        a.tick_params(labelbottom=False, labelleft=False)
        for s in ("top", "right") + (("left",) if not horiz else ("bottom",)):
            a.spines[s].set_visible(False)
        if horiz:
            a.set_xticks([])
        else:
            a.set_yticks([])
    labels(ax, graph, size, names[0], names[1])
    if graph.get("title") and graph.get("showTitle", True):
        fig.suptitle(graph["title"], fontweight="bold", fontsize=size * 1.15)
    return fig, ax, None, [[0, float(a), float(b), 0, 0, 0, 0] for a, b in zip(x, y)]


def density2d_figure(fig, ax, table, graph, colors, size):
    """The first two variables' two-dimensional kernel density as filled contours, with the points over it."""
    from .graph import colorbar, colormap
    V, names = variables(table, 2)
    x, y = V[:, 0], V[:, 1]
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        raise ValueError("A 2D density needs at least three points that are not on one line.")
    k = sst.gaussian_kde(np.vstack([x, y]), bw_method="scott")
    k.set_bandwidth(k.factor * float(graph.get("bw") or 1))
    px, py = 0.15 * np.ptp(x), 0.15 * np.ptp(y)
    gx, gy = np.meshgrid(np.linspace(x.min() - px, x.max() + px, 120), np.linspace(y.min() - py, y.max() + py, 120))
    z = k(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
    look = graph.get("plot") or {}  # 0.6.22 (#135): filled, lines or both; the lowest level; the points' look
    lv = np.linspace(0.0 if look.get("fillLow") else 0.03 * z.max(), z.max(), int(graph.get("levels") or 10) + 1)  # usually the empty background stays clear
    how, cmap = look.get("contour") or "", colormap(graph)
    if how == "lines":
        cs = ax.contour(gx, gy, z, levels=lv[1:], cmap=cmap, linewidths=float(look.get("lineWidth") or 1.0), zorder=2)
    else:
        cs = ax.contourf(gx, gy, z, levels=lv, cmap=cmap, zorder=1)
        if how != "filled":
            ax.contour(gx, gy, z, levels=cs.levels, colors=look.get("edge") if look.get("edge") not in (None, "", "none") else "white",
                       linewidths=float(look.get("lineWidth") or 0.3), alpha=0.6, zorder=2)
    if graph.get("points", "each") != "none" and look.get("points") != "hide":
        from .graph import SYMBOLS
        ax.plot(x, y, SYMBOLS.get(look.get("symbol") or "circle", "o") or "o", ms=float(look.get("size") or 2), color=look.get("color") or "#222222",
                alpha=0.5 if look.get("alpha") is None else look["alpha"], mec="none", zorder=3)
    colorbar(fig, cs, ax, graph, "Density", {"fontsize": size * 0.85}, size * 0.75)
    labels(ax, graph, size, names[0], names[1])
    title(ax, graph, size)
    return fig, ax, None, [[0, float(a), float(b), 0, 0, 0, 0] for a, b in zip(x, y)]
