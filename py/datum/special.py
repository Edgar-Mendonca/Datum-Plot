"""Ternary, bubble, waterfall and radar graphs (D19). Each returns (fig, ax, legend, points) like the other
figures in graph.py, whose helpers it uses.
  ternary   — a many-variables table: the first three variables of each row, as shares of their sum, on a triangle;
  bubble    — a many-variables table: X, Y, then the bubble's area (and a fourth variable as its colour);
  waterfall — an XY table: each data set's curve lifted above the previous one, labelled at its right end;
  radar     — a grouped table: the rows are the spokes, each data set a closed outline through its means;
  scatter3d — a many-variables table: X, Y, Z (and a fourth variable as colour), seen from the graph's view;
  vector    — a many-variables table: arrows at (X, Y) with components (U, V), coloured by length."""
import math

import numpy as np

from . import stats


def variables(table, n, kept=None):
    """The first n variables of a many-variables table as columns of floats (rows with all n values only), with their
    names; `kept`, a list, receives the numbers of the rows used."""
    ex = {tuple(e) for e in table.get("excluded", [])}
    spans = stats.set_columns(table)[:n]
    if len(spans) < n:
        raise ValueError(f"This graph needs {n} variables (columns) in the table; it has {len(spans)}.")
    rows = []
    for r in range(table["rows"]):
        v = [stats.value(table, r, c0, ex) for c0, _ in spans]
        if all(x is not None and math.isfinite(x) for x in v):
            rows.append(v)
            if kept is not None:
                kept.append(r)
    names = [s.get("title") or f"Variable {chr(65 + k)}" for k, s in enumerate(table["sets"][:n])]
    return np.array(rows, float).reshape(-1, n), names


def coloured_by(table, graph):
    """0.6.21 (#137): how the points take their colour: "var" (the variable after X, Y and Z or size; there is one and
    no role says otherwise), "rows" (the row titles as groups) or "none"."""
    by = graph.get("_colourBy")
    return by if by in ("rows", "none") else "var" if len(table["sets"]) >= 4 else "none"


def groups(table, rows, graph):
    """0.6.21 (#137): the row titles of the rows used, as groups in order of appearance, each with its colour."""
    from .graph import palette
    rt = table.get("rowTitles") or []
    lab = [(rt[r] if r < len(rt) else "") or "—" for r in rows]
    names = list(dict.fromkeys(lab))
    cols = palette(graph, len(names))
    return np.array(lab, object), [(g, cols[i % len(cols)]) for i, g in enumerate(names)]


def title(ax, graph, size):
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)


def ternary_figure(fig, ax, table, graph, colors, size):
    """The first three variables of each row as shares of their sum on a triangle. 0.6.34 (#142), from `plot`: coloured
    by a fourth variable (a colour bar) or by the row titles as groups (a legend), as 3D scatters are; each point named
    by its row title (`rowLabels` "show"); the grid every `gridStep` % (20); the scale 0–100 or 0–1 (`yScale`
    "fraction"); the points joined in row order (`join`)."""
    by, rows = graph.get("_colourBy"), []  # only when the Colour role names a variable or the row titles (the usual: one colour)
    by = by if by == "rows" or (by == "var" and len(table["sets"]) >= 4) else "none"
    V, names = variables(table, 4 if by == "var" else 3, rows)
    ok = (V[:, :3] >= 0).all(1) & (V[:, :3].sum(1) > 0)
    V, rows = V[ok], [r for r, o in zip(rows, ok) if o]
    f = V[:, :3] / V[:, :3].sum(1, keepdims=True)
    # Corners: first variable at the top, second bottom left, third bottom right.
    corner = np.array([[0.5, math.sqrt(3) / 2], [0.0, 0.0], [1.0, 0.0]])
    xy = f @ corner
    look = graph.get("plot") or {}
    ax.set_aspect("equal")
    ax.axis("off")
    ax.plot(*np.vstack([corner, corner[:1]]).T, color="#333333", lw=0.9)
    step = min(50.0, max(2.0, float(look["gridStep"]))) / 100 if isinstance(look.get("gridStep"), (int, float)) else 0.2
    frac = look.get("yScale") == "fraction"
    for t in np.arange(step, 1.0 - 1e-9, step):  # the grid
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            a, b = corner[i] * t + corner[j] * (1 - t), corner[i] * t + corner[k] * (1 - t)
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#D9DDE1", lw=0.5, zorder=0)
            ax.text(*(a + (a - corner[k]) * 0.04), f"{t:.2g}" if frac else f"{t * 100:.0f}", fontsize=size * 0.6, color="#8A96A3", ha="center", va="center")
    for (x, y), n, (ha, va, dx, dy) in zip(corner, names, [("center", "bottom", 0, 0.04), ("right", "top", -0.02, -0.03), ("left", "top", 0.02, -0.03)]):
        ax.text(x + dx, y + dy, n, fontsize=size, fontweight="bold" if graph.get("boldTitles", True) else "normal", ha=ha, va=va)
    st, look = point_look(graph, colors)  # 0.6.14 (D79, #123): Format Graph › Plot
    from .graph import SYMBOLS
    from .three import edges
    lw, ec = edges(look, 0.8, st["color"])
    kw = dict(s=(st["size"] * 0.9) ** 2, marker=SYMBOLS.get(st["symbol"], "o") or "o", edgecolors=ec, linewidths=lw, alpha=look.get("alpha"), zorder=3)
    if look.get("join") and len(xy) > 1:
        ax.plot(xy[:, 0], xy[:, 1], color=st["color"], lw=st["width"], linestyle=st["dash"], zorder=2)
    leg = None
    if by == "rows":
        lab, gs = groups(table, rows, graph)
        for g, c in gs:
            ax.scatter(xy[lab == g, 0], xy[lab == g, 1], color=c, label=g, **dict(kw, edgecolors="white" if look.get("edge") in (None, "") else ec))
        if (graph.get("legend") or {}).get("show", True):
            leg = ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.85)
    elif by == "var" and not look.get("color"):
        from .graph import colorbar, colormap
        sc = ax.scatter(xy[:, 0], xy[:, 1], c=V[:, 3], cmap=colormap(graph), **dict(kw, edgecolors="white" if look.get("edge") in (None, "") else ec))
        colorbar(fig, sc, ax, graph, names[3], {"fontsize": size * 0.85}, size * 0.75, shrink=0.7)
    else:
        ax.scatter(xy[:, 0], xy[:, 1], color=st["color"] if st["filled"] else "white", **kw)
    if look.get("rowLabels") == "show":
        rt = table.get("rowTitles") or []
        for (px, py), r in zip(xy, rows):
            if r < len(rt) and rt[r]:
                ax.annotate(rt[r], (px, py), xytext=(3, 3), textcoords="offset points", fontsize=size * 0.6, zorder=4)
    ax.set_xlim(-0.08, 1.08)
    ax.set_ylim(-0.1, math.sqrt(3) / 2 + 0.1)
    title(ax, graph, size)
    return fig, ax, leg, []


def bubble_figure(fig, ax, table, graph, colors, size):
    from .graph import axis_title
    by, rows = coloured_by(table, graph), []
    n = 4 if by == "var" else 3
    V, names = variables(table, n, rows)
    x, y, z = V[:, 0], V[:, 1], np.abs(V[:, 2])
    zmax = z.max() if len(z) and z.max() > 0 else 1.0
    look = graph.get("plot") or {}  # 0.6.14 (D79, #123): the largest bubble's size, one colour, opacity and edges
    big = (float(look.get("size") or 25.0) / 25.0) ** 2 * 600
    small = float(look["minSize"]) ** 2 if isinstance(look.get("minSize"), (int, float)) and look["minSize"] > 0 else 4.0  # 0.6.28 (#142): the smallest, pt across²
    diam = look.get("sizeBy") == "diameter"  # the value gives the bubble's width (else its area)
    sized = lambda zz: (math.sqrt(big) * zz / zmax) ** 2 + small if diam else big * zz / zmax + small
    area = sized(z)  # points²: the largest bubble about 25 pt across (or as set)
    from .three import edges
    lw, ec = edges(look, 0.6, "white")
    kw = dict(s=area, alpha=0.7 if look.get("alpha") is None else look["alpha"], edgecolors=ec, linewidths=lw, zorder=3)
    if look.get("color"):
        colors = [look["color"]]
    keys = None
    if by == "rows":  # 0.6.21 (#137): each group of rows in its colour, with a key
        lab, gs = groups(table, rows, graph)
        hs = [ax.scatter(x[lab == g], y[lab == g], color=c, label=g, **dict(kw, s=area[lab == g])) for g, c in gs]
        keys = (hs, [g for g, _ in gs])
    elif n == 4 and not look.get("color"):
        from .graph import colorbar, colormap
        sc = ax.scatter(x, y, c=V[:, 3], cmap=colormap(graph), **kw)
        colorbar(fig, sc, ax, graph, names[3], {"fontsize": size * 0.85}, size * 0.75, location="top", pad=0.02, fraction=0.05, aspect=30)  # above, so the size key has the right side
    else:
        ax.scatter(x, y, color=colors[0], **kw)
    xa, ya = graph.get("x") or {}, graph.get("y") or {}
    ax.set_xlabel(axis_title(xa, names[0], ""), fontsize=size, fontweight="bold" if graph.get("boldTitles", True) else "normal")
    ax.set_ylabel(axis_title(ya, names[1], ""), fontsize=size, fontweight="bold" if graph.get("boldTitles", True) else "normal")
    ax.tick_params(labelsize=size * 0.85)
    ax.margins(0.12)
    from .graph import own_range
    for a_, lim in ((xa, ax.set_xlim), (ya, ax.set_ylim)):  # 0.6.18 (#134): the axes' own ranges (also one side alone)
        if own_range(a_):
            lim(*own_range(a_))
    # A key of three bubble sizes.
    ref = [v for v in (zmax, zmax / 2, zmax / 4)]
    handles = [ax.scatter([], [], s=sized(v), color="#B8C0CA", edgecolors="white") for v in ref]
    leg = ax.legend(handles, [f"{v:.3g}" for v in ref], title=names[2], title_fontsize=size * 0.8, fontsize=size * 0.75, frameon=False, loc="upper left",
                    bbox_to_anchor=(1.02, 1), labelspacing=1.4, borderaxespad=0) if (graph.get("legend") or {}).get("show", True) and look.get("key") != "off" else None
    if look.get("rowLabels") == "show":  # each bubble named by its row title
        rt = table.get("rowTitles") or []
        for xx, yy, r in zip(x, y, rows):
            if r < len(rt) and rt[r]:
                ax.annotate(rt[r], (xx, yy), ha="center", va="center", fontsize=size * 0.6, zorder=4)
    if keys and leg is None and (graph.get("legend") or {}).get("show", True):  # the groups alone, the size key hidden
        leg = ax.legend(*keys, fontsize=size * 0.75, frameon=False, loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0, markerscale=0.5)
    elif keys and leg is not None:  # the groups below the size key
        ax.add_artist(leg)
        leg = ax.legend(*keys, fontsize=size * 0.75, frameon=False, loc="lower left", bbox_to_anchor=(1.02, 0), borderaxespad=0, markerscale=0.5)
    title(ax, graph, size)
    return fig, ax, leg, [[k, float(a), float(b), 0, 0, 0, 0] for k, (a, b) in enumerate(zip(x, y))]


def waterfall_figure(fig, ax, table, graph, colors, size, summary):
    from .graph import SYMBOLS, axis_title, style_of
    curves = []
    for k, (s, pts) in enumerate(zip(table["sets"], summary)):
        st = style_of(graph, k, colors)
        if st["show"] and pts:
            curves.append((k, s.get("title") or f"Data set {chr(65 + k)}", np.array([p["x"] for p in pts], float), np.array([p["mean"] for p in pts], float), st))
    if not curves:
        return fig, ax, None, []
    span = max(float(np.nanmax(c[3]) - np.nanmin(c[3])) for c in curves) or 1.0
    step = float(graph.get("offset") or 0) or 0.6 * span  # 0 = automatic
    look = graph.get("plot") or {}  # 0.6.27 (#141): fill under each curve, where the names go, colours from a colour map
    lo = min(float(np.nanmin(c[3])) for c in curves)
    if look.get("colorBy") == "map":
        from .graph import colormap
        cm_ = colormap(graph)
        tone = [cm_(i / max(len(curves) - 1, 1)) for i in range(len(curves))]
    else:
        tone = [c[4]["color"] for c in curves]
    handles = []
    # 0.6.33 (#141): each curve moved right by `shiftX` X units more than the one before (a slanted waterfall)
    sx = float(look["shiftX"]) if isinstance(look.get("shiftX"), (int, float)) else 0.0
    for i, (k, name, x, y, st) in enumerate(curves):
        lift = i * step
        x = x + i * sx
        o = np.argsort(x)
        h, = ax.plot(x, y + lift, color=tone[i], linewidth=st["width"] * 1.2, linestyle=st["dash"], marker=SYMBOLS.get(st["symbol"], "") if graph.get("points") == "each" else None,
                     markersize=st["size"] * 0.6, zorder=3 + 2 * i, label=name)
        handles.append(h)
        if look.get("fillUnder"):  # filled down to the curve's own baseline, so it hides what is behind it
            ax.fill_between(x[o], lo + lift, y[o] + lift, color=tone[i], alpha=0.25, linewidth=0, zorder=2 + 2 * i)
        j = int(np.nanargmax(x))
        if not look.get("labelPlace"):
            ax.annotate(name, (x[j], y[j] + lift), xytext=(4, 0), textcoords="offset points", fontsize=size * 0.75, color=tone[i], va="center")
    xa, ya = graph.get("x") or {}, graph.get("y") or {}
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    ax.set_xlabel(axis_title(xa, table.get("xTitle", ""), table.get("xUnits", "")), fontsize=size, fontweight=bold)
    ax.set_ylabel(axis_title(ya, table.get("yTitle", ""), table.get("yUnits", "")) + " (offset)", fontsize=size, fontweight=bold)
    ax.set_yticks([])
    ax.tick_params(labelsize=size * 0.85)
    ax.margins(x=0.12 if not look.get("labelPlace") else 0.03)
    sb = look.get("scaleBar")  # 0.6.33 (#141): a bar `scaleBar` Y units tall at the right, as the Y axis has no numbers
    if isinstance(sb, (int, float)) and sb > 0:
        from matplotlib.transforms import blended_transform_factory
        tr = blended_transform_factory(ax.transAxes, ax.transData)
        y0 = lo
        ax.plot([1.02, 1.02], [y0, y0 + sb], color="#222222", linewidth=1.6, transform=tr, clip_on=False, solid_capstyle="butt")
        ax.text(1.04, y0 + sb / 2, f"{sb:g}" + (f" {table['yUnits']}" if table.get("yUnits") else ""), transform=tr, ha="left", va="center", fontsize=size * 0.8, clip_on=False)
    leg = None
    if look.get("labelPlace") == "legend" and (graph.get("legend") or {}).get("show", True):
        leg = ax.legend(handles=handles[::-1], loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0, fontsize=size * 0.8)  # the top curve first
    title(ax, graph, size)
    return fig, ax, leg, []


def radar_figure(fig, ax, table, graph, colors, size):
    from .graph import SYMBOLS, style_of
    ex = {tuple(e) for e in table.get("excluded", [])}
    titles = table.get("rowTitles") or []
    spans = stats.set_columns(table)
    rows = [r for r in range(table["rows"]) if any(stats.value(table, r, c, ex) is not None for c0, w in spans for c in range(c0, c0 + w))]
    from .graph import shown_rows
    rows = [r for r, _ in shown_rows([(r, "") for r in rows], graph)]  # 0.6.18 (#134): hidden rows left out, the graph's order
    if len(rows) < 3:
        raise ValueError("A radar graph needs at least three rows (its spokes).")
    labels = [(titles[r] if r < len(titles) else "") or f"Row {r + 1}" for r in rows]
    ax.remove()
    ax = fig.add_subplot(projection="polar")
    ax.patch.set_alpha(0)
    look = graph.get("plot") or {}  # 0.6.25 (#139): fill, start and direction, the grid's shape, the radial labels
    if isinstance(look.get("start"), (int, float)) or look.get("clockwise"):  # the first spoke at `start` degrees clockwise from the top
        ax.set_theta_zero_location("N", offset=-float(look.get("start") or 0))
        ax.set_theta_direction(-1 if look.get("clockwise") else 1)
    th = np.linspace(0, 2 * np.pi, len(rows), endpoint=False)
    for k, (s, (c0, w)) in enumerate(zip(table["sets"], spans)):
        st = style_of(graph, k, colors)
        if not st["show"]:
            continue
        w = w if s.get("entry", "rep") == "rep" else 1
        m = [np.nanmean([v for c in range(c0, c0 + w) if (v := stats.value(table, r, c, ex)) is not None] or [np.nan]) for r in rows]
        if all(np.isnan(m)):
            continue
        mm = np.r_[m, m[:1]]
        tt = np.r_[th, th[:1]]
        # 0.6.32 (#139): symbols at the spokes can be hidden (`markers` "none") and sized (`markerSize` × 1)
        ms = st["size"] * 0.6 * (float(look["markerSize"]) if isinstance(look.get("markerSize"), (int, float)) and look["markerSize"] > 0 else 1.0)
        ax.plot(tt, mm, color=st["color"], linewidth=st["width"] * 1.3, linestyle=st["dash"], marker=None if look.get("markers") == "none" else SYMBOLS.get(st["symbol"], "o") or None, markersize=ms,
                label=s.get("title") or f"Data set {chr(65 + k)}", zorder=3)
        if look.get("band") in ("sd", "sem") and w > 1:  # 0.6.32 (#139): mean ± SD or SEM of the replicates as a band
            def e(r):
                v = [v for c in range(c0, c0 + w) if (v := stats.value(table, r, c, ex)) is not None]
                return np.std(v, ddof=1) / (math.sqrt(len(v)) if look["band"] == "sem" else 1) if len(v) > 1 else 0.0
            ee = np.array([e(r) for r in rows])
            ee = np.r_[ee, ee[:1]]
            ax.fill_between(tt, mm - ee, mm + ee, color=st["color"], alpha=0.2, linewidth=0, zorder=2)
        if look.get("fill") != "none":
            ax.fill(tt, mm, color=st["color"], alpha=0.12 if look.get("alpha") is None else float(look["alpha"]), zorder=2)
    ax.set_xticks(th)
    ax.set_xticklabels(labels, fontsize=size * 0.85)
    ax.tick_params(axis="y", labelsize=size * 0.65, colors="#8A96A3")
    ax.set_rlabel_position(180 / len(rows))  # the scale between the first two spokes, clear of their labels
    ax.grid(True, color="#D9DDE1", linewidth=0.6)
    ya = graph.get("y") or {}
    from .graph import own_range
    if own_range(ya):
        ax.set_ylim(bottom=min(0.0, ax.get_ylim()[0]))
        ax.set_ylim(*own_range(ya))
    else:
        ax.set_ylim(bottom=min(0.0, ax.get_ylim()[0]))
    if isinstance(ya.get("step"), (int, float)) and ya["step"] > 0:  # 0.6.18 (#134): the rings every Major ticks every
        lo, hi = ax.get_ylim()
        if (hi - lo) / ya["step"] <= 100:
            from matplotlib.ticker import MultipleLocator
            ax.yaxis.set_major_locator(MultipleLocator(ya["step"]))
    if look.get("radialLabels") == "off":
        ax.set_yticklabels([])
    if look.get("gridShape") == "polygon":  # straight rings between the spokes, the round ones hidden
        ax.yaxis.grid(False)
        ax.spines["polar"].set_visible(False)
        tt = np.r_[th, th[:1]]
        for rr in [y for y in ax.get_yticks() if ax.get_ylim()[0] < y <= ax.get_ylim()[1]] + [ax.get_ylim()[1]]:
            ax.plot(tt, np.full(len(tt), rr), color="#D9DDE1", linewidth=0.6, zorder=1)
    title(ax, graph, size)
    lg = graph.get("legend") or {}
    leg = ax.legend(loc="upper left", bbox_to_anchor=(1.1, 1.05), frameon=False, borderaxespad=0, fontsize=size * 0.85) if lg.get("show", True) and len(ax.get_lines()) > 1 else None
    return fig, ax, leg, []


def scatter3d_figure(fig, ax, table, graph, colors, size):
    """D20: the first three variables as X, Y and Z (a fourth, if any, colours the points), seen from the graph's view."""
    from .graph import SYMBOLS
    by, rows = coloured_by(table, graph), []
    n = 4 if by == "var" else 3
    V, names = variables(table, n, rows)
    ax.remove()
    ax = fig.add_subplot(projection="3d")
    ax.patch.set_alpha(0)
    st, look = point_look(graph, colors)  # 0.6.13 (D78, #123): Format Graph › Plot
    from .three import edges
    lw, ec = edges(look, 0.3, "white")
    kw = dict(s=(st["size"] * 0.9) ** 2, marker=SYMBOLS.get(st["symbol"], "o") or "o", depthshade=True, edgecolors=ec, linewidths=lw, alpha=look.get("alpha"))
    if look.get("drops"):  # a line from each point down to the floor, or (0.6.34, #142) to the plane Z = `dropLevel`
        lo = float(look["dropLevel"]) if isinstance(look.get("dropLevel"), (int, float)) else float(np.nanmin(V[:, 2]))
        for p_ in V:
            ax.plot([p_[0], p_[0]], [p_[1], p_[1]], [lo, p_[2]], color="#8D9AAB", linewidth=0.5, alpha=0.6)
    leg = None
    if by == "rows":  # 0.6.21 (#137): each group of rows in its colour, with a legend
        lab, gs = groups(table, rows, graph)
        for g, c in gs:
            ax.scatter(*V[lab == g, :3].T, color=c, label=g, **kw)
        if (graph.get("legend") or {}).get("show", True):
            leg = ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.85)
    elif n == 4 and not look.get("color"):
        from .graph import colorbar, colormap
        sc = ax.scatter(V[:, 0], V[:, 1], V[:, 2], c=V[:, 3], cmap=colormap(graph), **kw)
        colorbar(fig, sc, ax, graph, names[3], {"fontsize": size * 0.85}, size * 0.75, shrink=0.6, pad=0.2)  # clear of the Z axis title
    else:
        ax.scatter(V[:, 0], V[:, 1], V[:, 2], color=st["color"], **kw)
    labels3d(ax, names[:3], size, graph)
    elev = float(graph.get("elev", 28) if graph.get("elev") is not None else 28)
    azim = float(graph.get("azim", -60) if graph.get("azim") is not None else -60)
    ax.view_init(elev=elev, azim=azim)
    if look.get("walls"):  # 0.6.34 (#142): each point's shadow on the floor and on the two far walls
        xl, yl, zl = ax.get_xlim(), ax.get_ylim(), ax.get_zlim()
        fx = xl[0] if math.cos(math.radians(azim)) > 0 else xl[1]  # the walls away from the viewer
        fy = yl[0] if math.sin(math.radians(azim)) > 0 else yl[1]
        fz = zl[0] if elev >= 0 else zl[1]
        sk = dict(s=(st["size"] * 0.5) ** 2, color="#8D9AAB", alpha=0.45, depthshade=False, edgecolors="none", marker=kw["marker"])
        ax.scatter(V[:, 0], V[:, 1], np.full(len(V), fz), **sk)
        ax.scatter(np.full(len(V), fx), V[:, 1], V[:, 2], **sk)
        ax.scatter(V[:, 0], np.full(len(V), fy), V[:, 2], **sk)
        ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(*zl)
    title(ax, graph, size)
    return fig, ax, leg, []


def point_look(graph, colors):
    """0.6.13 (D78, #123): a 3D point or line graph's look: the first data set's style, with the Plot page's colour,
    symbol, size and line width over it; and the Plot page itself."""
    from .graph import style_of
    st, look = dict(style_of(graph, 0, colors)), graph.get("plot") or {}
    for k, v in (("color", look.get("color")), ("symbol", look.get("symbol")), ("size", look.get("size")), ("width", look.get("lineWidth"))):
        if v not in (None, "", 0):
            st[k] = v
    return st, look


def show_points(look, crowded):
    """The measured points on a 3D line or a surface from points: as usual (not when crowded), or as the Plot page says."""
    return look.get("points") == "show" or (look.get("points") != "hide" and not crowded)


def cmap_of(graph):
    from .graph import colormap
    return colormap(graph)


def labels3d(ax, names, size, graph=None):
    """The X, Y and Z titles: the axes' own (Format Graph › X, Y and Z Axis; 0.6.28, #142: they were ignored here), else
    the variables' names."""
    from .graph import axis_title
    g = graph or {}
    for set_label, nm, a in zip((ax.set_xlabel, ax.set_ylabel, ax.set_zlabel), names, ("x", "y", "z")):
        set_label(axis_title(g.get(a) or {}, nm, ""), fontsize=size * 0.9, labelpad=2)
    ax.tick_params(labelsize=size * 0.7, pad=0)


def colorbar3d(fig, ax, sm, name, size, graph=None):
    from .graph import colorbar
    colorbar(fig, sm, ax, graph or {}, name, {"fontsize": size * 0.85}, size * 0.75, shrink=0.6, pad=0.2)


def trisurf_figure(fig, ax, table, graph, colors, size):
    """D46, D47: surfaces through scattered points: the first two variables are X and Y, each further one a Z,
    joined by triangles in the X–Y plane (no grid needed) and lit; the measured points are shown on them. One Z is
    coloured by its value; several take one colour each, with a legend."""
    from . import three
    n = len(table["sets"])
    V, names = variables(table, max(3, n))
    x, y = V[:, 0], V[:, 1]
    Zs = [V[:, k] for k in range(2, V.shape[1])]
    if len(V) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        raise ValueError("A surface from points needs at least three points that do not lie on one line in X and Y.")
    ax = three.axes3d(fig, ax)
    cmap = cmap_of(graph)
    look = graph.get("plot") or {}  # 0.6.13 (D78, #123): one colour, opacity, edges and the points from Format Graph › Plot
    from .graph import style_of
    zc = colors[-2:] + colors[:-2]  # the first Z takes the first colour
    from matplotlib.colors import to_rgba
    # 0.6.21 (#136): or its own; 0.6.30 (#136): with its own opacity (the series list's Opacity)
    colors = [look["color"]] * len(Zs) if look.get("color") else [to_rgba(style_of(graph, 2 + k, zc)["color"], style_of(graph, 2 + k, zc)["alpha"]) for k in range(len(Zs))]
    # 0.6.43 (#155): a surface's own colour map (the series list's Colour map), with its own colour bar
    sets = graph.get("sets") or []
    wanted = [(sets[2 + k] or {}).get("cmap") if 2 + k < len(sets) and isinstance(sets[2 + k], dict) else "" for k in range(len(Zs))]
    maps = None
    if any(wanted) and not look.get("color"):
        from .graph import colormap
        maps = [colormap({**graph, "palette": m, "cbarMin": None, "cbarMax": None}) if m else None for m in wanted]
    try:
        tri, sm = three.trisurf(ax, x, y, Zs, cmap, bool(graph.get("flat")), colors, look, maps)
    except (RuntimeError, ValueError):  # every point on one line: no triangles
        raise ValueError("A surface from points needs at least three points that do not lie on one line in X and Y.") from None
    allz = np.concatenate(Zs)
    if graph.get("shadows"):
        lo, hi = float(allz.min()), float(allz.max())
        floor = lo - 0.25 * (hi - lo or 1.0)
        ax.tricontourf(tri, Zs[0], levels=10, zdir="z", offset=floor, cmap=cmap, alpha=0.55)
        three.floor_at(ax, floor, lo, hi)
    if show_points(look, False):
        ps = float(look.get("size") or 0) or 2.5
        for k, z in enumerate(Zs):
            ax.scatter(x, y, z, s=ps ** 2, color="#1F2A36", depthshade=False)
    leg = None
    if maps:  # a colour bar for each mapped surface, side by side, titled with its name; the others in the legend
        from .graph import colorbar
        n = len(sm)
        # each bar takes its room from the plot's side, so the last one made is nearest the plot: made in reverse, the
        # first surface's bar comes first, with the Z axis's room before it
        for i, (k, m) in enumerate(reversed(sm)):
            colorbar(fig, m, ax, graph, names[2 + k], {"fontsize": size * 0.85}, size * 0.75, shrink=0.6 if n == 1 else max(0.35, 0.7 / n + 0.2), pad=0.2 if i == n - 1 else 0.06)
        plain = [k for k in range(len(Zs)) if maps[k] is None]
        if plain:
            from matplotlib.patches import Patch
            leg = ax.legend(handles=[Patch(color=colors[k % len(colors)], label=names[2 + k]) for k in plain], loc="upper left", bbox_to_anchor=(0.0, 1.0), frameon=False, fontsize=size * 0.85)
    elif sm is not None:
        colorbar3d(fig, ax, sm, names[2], size, graph)
    else:
        from matplotlib.patches import Patch
        leg = ax.legend(handles=[Patch(color=colors[k % len(colors)], label=names[2 + k]) for k in range(len(Zs))], loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.85)
    labels3d(ax, names[:2] + [names[2] if len(Zs) == 1 else "Z"], size, graph)
    three.view(ax, graph)
    title(ax, graph, size)
    return fig, ax, leg, []


def line3d_figure(fig, ax, table, graph, colors, size):
    """D47: a 3D line (a path or trajectory) through the first three variables in row order; a fourth, if any,
    colours the line, with a colour bar. 0.6.34 (#142): with the row titles as groups (Colour by rows), one line per
    group in its colour with a legend; markers at each line's start and end (`ends`); an arrow head at each end
    (`arrows`)."""
    from . import three
    by, rows = coloured_by(table, graph), []
    n = 4 if by == "var" else 3
    V, names = variables(table, n, rows)
    if len(V) < 2:
        raise ValueError("A 3D line needs at least two rows with X, Y and Z.")
    ax = three.axes3d(fig, ax)
    st, look = point_look(graph, colors)  # 0.6.13 (D78, #123): colour, width, opacity and points from Format Graph › Plot
    lw = float(look.get("lineWidth") or st["width"] * 1.4)
    from .graph import SYMBOLS
    leg = None
    paths = []  # (points, colour, name)
    if by == "rows":
        lab, gs = groups(table, rows, graph)
        paths = [(V[lab == g, :3], c, g) for g, c in gs]
        for P, c, g in paths:
            ax.plot(*P.T, color=c, linewidth=lw, alpha=look.get("alpha"), label=g)
        if (graph.get("legend") or {}).get("show", True):
            leg = ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.85)
    elif n == 4 and not look.get("color"):
        lc = three.lines(ax, V[:, :3], V[:, 3], cmap_of(graph))
        lc.set_linewidth(lw)
        if look.get("alpha") is not None:
            lc.set_alpha(look["alpha"])
        colorbar3d(fig, ax, lc, names[3], size, graph)
        ax.auto_scale_xyz(V[:, 0], V[:, 1], V[:, 2])
        paths = [(V[:, :3], "#1F2A36", "")]
    else:
        ax.plot(V[:, 0], V[:, 1], V[:, 2], color=st["color"], linewidth=lw, alpha=look.get("alpha"))
        paths = [(V[:, :3], st["color"], "")]
    if show_points(look, len(V) > 60):  # the measured points, while they do not crowd the line
        for P, c, _ in paths:
            ax.scatter(*P.T, s=(st["size"] * 0.5) ** 2, marker=SYMBOLS.get(st["symbol"], "o") or "o", color=c if n == 3 or look.get("color") or by == "rows" else "#1F2A36", depthshade=False)
    for P, c, _ in paths:
        if len(P) < 2:
            continue
        if look.get("ends"):  # a hollow circle at the start, a filled one at the end
            ax.scatter(*P[0], s=(st["size"] * 1.1) ** 2, facecolors="white", edgecolors=c, linewidths=1.2, depthshade=False, zorder=5)
            ax.scatter(*P[-1], s=(st["size"] * 1.1) ** 2, color=c, depthshade=False, zorder=5)
        if look.get("arrows"):  # along the last step
            d = P[-1] - P[-2]
            ax.quiver(*P[-2], *d, color=c, linewidth=lw, arrow_length_ratio=0.6, normalize=False)
    labels3d(ax, names[:3], size, graph)
    three.view(ax, graph)
    title(ax, graph, size)
    return fig, ax, leg, []


def bars3d_figure(fig, ax, table, graph, colors, size):
    """D47: 3D bars of a grouped table: one bar per row (along X) and data set (along Y), as tall as the mean of its
    replicates, each data set in its colour."""
    from .groups import cells
    from . import three
    from .graph import shown_rows, style_of, ordered
    rows, cv = cells(table)
    rows = shown_rows(rows, graph)  # 0.6.18 (#134): hidden rows and data sets left out, the graph's orders, each data set's colour
    sets = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])
    if not rows or not sets:
        raise ValueError("Enter values in the data table.")
    H = np.array([[np.mean(cv[(k, r)]) if cv.get((k, r)) else np.nan for k in sets] for r, _ in rows], float)
    ax = three.axes3d(fig, ax)
    if (graph.get("plot") or {}).get("colorBy") == "height":  # 0.6.25 (#139): each bar coloured by its height, with a colour bar
        from matplotlib import cm, colors as mc
        from .graph import colormap
        norm, cmap = mc.Normalize(float(np.nanmin(H)), float(np.nanmax(H))), colormap(graph)
        cols = [[cmap(norm(h)) if np.isfinite(h) else "none" for h in row] for row in H]
    else:
        cols = [[style_of(graph, k, colors)["color"] for k in sets] for _ in rows]
    three.bars(ax, H, cols, [lab for _, lab in rows], [table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in sets], size, graph.get("plot"))
    if (graph.get("plot") or {}).get("colorBy") == "height":
        from .graph import colorbar
        colorbar(fig, cm.ScalarMappable(norm=norm, cmap=cmap), ax, graph, (graph.get("z") or {}).get("title") or table.get("yTitle") or "Mean", {}, shrink=0.6, pad=0.12)
    xa, ya = graph.get("x") or {}, graph.get("y") or {}
    if xa.get("title"):
        ax.set_xlabel(xa["title"], fontsize=size * 0.9, labelpad=2)
    if ya.get("title"):
        ax.set_ylabel(ya["title"], fontsize=size * 0.9, labelpad=2)
    ax.set_zlabel((graph.get("z") or {}).get("title") or table.get("yTitle") or "Mean", fontsize=size * 0.9, labelpad=2)
    ax.tick_params(axis="z", labelsize=size * 0.7, pad=0)
    three.view(ax, graph)
    title(ax, graph, size)
    return fig, ax, None, []

def vector_figure(fig, ax, table, graph, colors, size):
    """D20: arrows at (X, Y) with components (U, V) from the first four variables; the colour bar gives their length."""
    from .graph import axis_title
    V, names = variables(table, 4)
    x, y, u, v = V.T
    mag = np.hypot(u, v)
    ref = float(np.nanmax(mag)) if len(mag) else 1.0
    # The longest arrow is about as long as the typical distance between arrows.
    P = np.c_[x, y]
    gap = float(np.median([np.sort(np.hypot(*(P - p).T))[1] for p in P[:400]])) if len(P) > 1 else 1.0
    from .graph import colorbar, colormap
    look = graph.get("plot") or {}  # 0.6.14 (D79, #123): one colour (no colour bar), the arrows' width and opacity
    # 0.6.28 (#142): the arrows' length × `arrowScale`, all one length (`unit`: the colour still gives the length), their
    # `head` size × (1 = usual), where they turn (`pivot`: tail, middle, tip), and a reference arrow of `refArrow` units
    if look.get("unit"):
        with np.errstate(invalid="ignore", divide="ignore"):
            u, v = np.where(mag > 0, u / mag, 0) * ref, np.where(mag > 0, v / mag, 0) * ref
    k_ = float(look["arrowScale"]) if isinstance(look.get("arrowScale"), (int, float)) and look["arrowScale"] > 0 else 1.0
    scale = ref / (0.9 * gap) / k_ if ref > 0 and gap > 0 else None
    hd = float(look["head"]) if isinstance(look.get("head"), (int, float)) and look["head"] > 0 else 1.0
    piv = look.get("pivot") if look.get("pivot") in ("middle", "tip") else "tail"
    kw = dict(angles="xy", scale_units="xy", scale=scale, pivot=piv, width=0.005 * float(look.get("lineWidth") or 1.0), alpha=look.get("alpha"), zorder=3,
              headwidth=3 * hd, headlength=5 * hd, headaxislength=4.5 * hd)
    if look.get("color"):
        q = ax.quiver(x, y, u, v, color=look["color"], **kw)
    else:
        q = ax.quiver(x, y, u, v, mag, cmap=colormap(graph), **kw)
        colorbar(fig, q, ax, graph, f"Length of ({names[2]}, {names[3]})", {"fontsize": size * 0.8}, size * 0.75, pad=0.02, fraction=0.05)
    if isinstance(look.get("refArrow"), (int, float)) and look["refArrow"] > 0 and not look.get("unit"):
        ax.quiverkey(q, 0.88, 1.03, float(look["refArrow"]), f"{look['refArrow']:g}", labelpos="E", coordinates="axes", fontproperties={"size": size * 0.75})
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    ax.set_xlabel(axis_title(graph.get("x") or {}, names[0], ""), fontsize=size, fontweight=bold)
    ax.set_ylabel(axis_title(graph.get("y") or {}, names[1], ""), fontsize=size, fontweight=bold)
    ax.tick_params(labelsize=size * 0.85)
    ax.set_aspect("equal", adjustable="datalim")
    ax.margins(0.08)
    title(ax, graph, size)
    return fig, ax, None, [[k, float(a), float(b), 0, 0, 0, 0] for k, (a, b) in enumerate(zip(x, y))]
