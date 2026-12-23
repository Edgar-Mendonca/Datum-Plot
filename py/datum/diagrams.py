"""Diagrams and more 3D (0.5.17, D69). Column tables: a Venn diagram (two or three data sets of items, each value an
item; circles sized by their counts, overlaps by their shared items) and a Taylor diagram (the first data set the
reference, the others models compared row by row: standard deviation, correlation and centred RMS difference). XY
tables: 3D ribbons and walls (each data set at its own depth). Tables of many variables: a parametric surface (U, V,
X, Y, Z in grid order, as Analyze › Parametric Surface makes). Matrices: a surface over its contour map."""
import math

import numpy as np

from .special import title, variables


# ---------- Venn ----------
def lens(r1, r2, d):
    """The area shared by two circles of radii r1, r2 whose centres are d apart."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a1 = r1 * r1 * math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1))
    a2 = r2 * r2 * math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
    return a1 + a2 - 0.5 * math.sqrt(max(0.0, (-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2)))


def gap_for(r1, r2, area):
    """The distance between the centres that makes the shared area `area` (bisection)."""
    lo, hi = abs(r1 - r2), r1 + r2
    if area <= 0:
        return hi
    if area >= math.pi * min(r1, r2) ** 2:
        return lo
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lens(r1, r2, mid) > area else (lo, mid)
    return (lo + hi) / 2


def venn_sets(table, graph, colors):
    from .graph import ordered, style_of
    from .groups import column
    ks = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])[:3]
    if len(ks) < 2:
        raise ValueError("A Venn diagram needs two or three data sets: each value is an item (a gene number, a sample ID).")
    items = [{round(float(v), 9) for v in column(table, k) if v is not None and math.isfinite(v)} for k in ks]
    names = [table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in ks]
    return ks, items, names


def venn_figure(fig, ax, table, graph, colors, size):
    """Circles whose areas are the sets' sizes; each pair's overlap area its shared items (exact for two sets, the
    best fit to the pairs for three); each region labelled with its count. 0.6.23 (#135), from Format Graph › Plot
    (`plot`): `proportional` "off" draws equal circles in the usual places; `alpha` the fill; `edge` ("" each set's
    colour, "none" or a colour) and `edgeWidth` the border; `regions` "" counts, "percent" (of all items), "both" or
    "none"; `names` "" outside, "inside", "legend" or "none"."""
    from matplotlib.patches import Circle, Patch
    from .graph import style_of
    look = graph.get("plot") or {}
    ks, items, names = venn_sets(table, graph, colors)
    n = len(items)
    if look.get("proportional") == "off":  # the classic picture: equal circles, the overlaps not to scale
        r = [1.0] * n
        cen = [(0.0, 0.0), (1.1, 0.0)] if n == 2 else [(0.0, 0.0), (1.1, 0.0), (0.55, -0.95)]
    else:
        r = [math.sqrt(max(len(s), 1) / math.pi) for s in items]
        if n == 2:
            d = gap_for(r[0], r[1], len(items[0] & items[1]))
            cen = [(0.0, 0.0), (d, 0.0)]
        else:
            d01, d02, d12 = (gap_for(r[i], r[j], len(items[i] & items[j])) for i, j in ((0, 1), (0, 2), (1, 2)))
            # the third centre from its two distances (clamped so the triangle exists)
            d02 = min(max(d02, abs(d01 - d12) + 1e-9), d01 + d12 - 1e-9) if d01 > 0 else d02
            cx = (d02 ** 2 - d12 ** 2 + d01 ** 2) / (2 * d01) if d01 > 0 else 0.0
            cy = -math.sqrt(max(d02 ** 2 - cx ** 2, 0.0))
            cen = [(0.0, 0.0), (d01, 0.0), (cx, cy)]
    edge, ew = look.get("edge") or "", float(look["edgeWidth"]) if isinstance(look.get("edgeWidth"), (int, float)) else 1.4
    fa = 0.35 if look.get("alpha") is None else float(look["alpha"])
    for i, k in enumerate(ks):
        c = style_of(graph, k, colors)["color"]
        from matplotlib.colors import to_rgba
        ax.add_patch(Circle(cen[i], r[i], facecolor=to_rgba(c, fa), edgecolor="none" if edge == "none" else (edge or c), lw=0 if edge == "none" else ew))
    # each region's count, written where its sampled points gather
    lo = np.min([[c[0] - q, c[1] - q] for c, q in zip(cen, r)], axis=0)
    hi = np.max([[c[0] + q, c[1] + q] for c, q in zip(cen, r)], axis=0)
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], 300), np.linspace(lo[1], hi[1], 300))
    inside = [((gx - c[0]) ** 2 + (gy - c[1]) ** 2) <= q * q for c, q in zip(cen, r)]
    total = len(set().union(*items)) or 1
    how = look.get("regions") or ""
    for mask in range(1, 2 ** n) if how != "none" else []:
        mem = [bool(mask >> i & 1) for i in range(n)]
        count = len(set.intersection(*[items[i] for i in range(n) if mem[i]]) - set().union(*[items[i] for i in range(n) if not mem[i]]))
        pct = f"{100 * count / total:.0f}%"
        text = pct if how == "percent" else f"{count}\n{pct}" if how == "both" else str(count)
        region = np.logical_and.reduce([inside[i] if mem[i] else ~inside[i] for i in range(n)])
        if region.any():
            ax.text(float(gx[region].mean()), float(gy[region].mean()), text, ha="center", va="center", fontsize=size * 0.95, fontweight="bold" if sum(mem) == n else "normal")
        elif count:
            ax.text(*cen[mem.index(True)], text, ha="center", va="center", fontsize=size * 0.95)
    place, leg = look.get("names") or "", None
    label = [f"{names[i]} ({len(items[i])})" for i in range(n)]
    for i in range(n) if place in ("", "inside") else []:
        dx, dy = cen[i][0] - float(np.mean([c[0] for c in cen])), cen[i][1] - float(np.mean([c[1] for c in cen]))
        norm = math.hypot(dx, dy) or 1.0
        f = 1.15 if place == "" else 0.72  # outside the circle, or inside it near its far edge
        ax.text(cen[i][0] + dx / norm * r[i] * f, cen[i][1] + dy / norm * r[i] * f, label[i], ha="center", va="center", fontsize=size * 0.85,
                color=style_of(graph, ks[i], colors)["color"], fontweight="bold")
    if place == "legend" and (graph.get("legend") or {}).get("show", True):
        leg = ax.legend(handles=[Patch(facecolor=style_of(graph, k, colors)["color"], alpha=max(fa, 0.35), label=label[i]) for i, k in enumerate(ks)],
                        loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.8)
    ax.set_aspect("equal")
    room = 0.9 if place == "" else 0.15
    ax.set_xlim(lo[0] - room * max(r), hi[0] + room * max(r)); ax.set_ylim(lo[1] - (0.45 if place == "" else 0.1) * max(r), hi[1] + (0.45 if place == "" else 0.1) * max(r))  # room for the names
    ax.axis("off")
    title(ax, graph, size)
    return fig, ax, leg, []


# ---------- Taylor ----------
def taylor_stats(ref, m):
    """(SD of the model, correlation with the reference, centred RMS difference); population SDs, as Taylor (2001)."""
    ref, m = np.asarray(ref, float), np.asarray(m, float)
    sr, sm = ref.std(), m.std()
    r = float(np.corrcoef(ref, m)[0, 1]) if sr > 0 and sm > 0 else float("nan")
    e = math.sqrt(max(float(np.mean(((m - m.mean()) - (ref - ref.mean())) ** 2)), 0.0))
    return float(sm), r, e


def taylor_figure(fig, ax, table, graph, colors, size):
    """The reference on the X axis at its SD; each model at radius = its SD and angle = arccos(r); arcs of equal
    centred RMS difference around the reference (E² = σr² + σm² − 2σrσm·r). 0.6.19 (#132): correlation ticks thinned
    on small pictures (or as typed, `plot.ticks`), standard-deviation ticks by the X axis's step and maximum, the
    "Correlation" label clear of its ticks, the legend in the graph's place with or without the statistics, hidden
    data sets left out and each in its own symbol; the same for column tables and tables of many variables."""
    from .graph import LEGEND, SYMBOLS, own_range, style_of
    from .groups import column
    if len(table["sets"]) < 2:
        raise ValueError("A Taylor diagram needs the reference (the first data set) and at least one model.")
    look = graph.get("plot") or {}
    ref = column(table, 0)
    st_ = []
    for k in range(1, len(table["sets"])):
        if not style_of(graph, k, colors)["show"]:
            continue
        m = column(table, k)
        pr = [(a, b) for a, b in zip(ref, m) if a is not None and b is not None]
        if len(pr) > 2:
            st_.append((k, *taylor_stats([a for a, _ in pr], [b for _, b in pr])))
    sref = float(np.std([v for v in ref if v is not None]))
    if not st_ or sref <= 0:
        raise ValueError("A Taylor diagram needs at least three rows where the reference and a model both have values.")
    unit = bool(look.get("normalize"))  # 0.6.22 (#135): standard deviations and RMSD as shares of the reference's
    if unit:
        st_ = [(k, sm / sref, r, e / sref) for k, sm, r, e in st_]
        sref = 1.0
    neg = any(s[2] < 0 for s in st_)
    small = float(graph.get("width") or 80) < 100
    fig.delaxes(ax)
    ax = fig.add_subplot(projection="polar")
    ax.set_thetamin(0); ax.set_thetamax(180 if neg else 90)
    xa = graph.get("x") or {}
    rg = own_range(xa)
    smax = rg[1] if rg and rg[1] else 1.25 * max(sref, *(s[1] for s in st_))
    ax.set_rlim(0, smax)
    from matplotlib.ticker import MaxNLocator, MultipleLocator
    step = xa.get("step")
    ax.yaxis.set_major_locator(MultipleLocator(step) if isinstance(step, (int, float)) and step > 0 and smax / step <= 40 else MaxNLocator(4 if small else 6))
    typed = [float(v) for v in str(look.get("ticks") or "").replace(";", ",").split(",") if v.strip() and _num(v) is not None and -1 <= float(v) <= 1]
    rs = np.array(typed or (([0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.99] if small else [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]) + ([-0.5, -0.9] if neg else [])))
    ax.set_thetagrids(np.degrees(np.arccos(rs)), [f"{v:g}" for v in rs], fontsize=size * 0.7)
    th = np.linspace(0, math.pi if neg else math.pi / 2, 200)
    ax.plot(th, np.full_like(th, sref), color="#333333", lw=0.8, ls="--")
    for e in np.linspace(0, smax, 6)[1:] if look.get("arcs") != "off" else []:  # centred RMS arcs around the reference
        t = np.linspace(0, math.pi, 300)
        x, y = sref + e * np.cos(t), e * np.sin(t)
        rr, tt = np.hypot(x, y), np.arctan2(y, x)
        ok = (rr <= smax) & (tt <= (math.pi if neg else math.pi / 2))
        ax.plot(tt[ok], rr[ok], color="#5B9BD5", lw=0.6, alpha=0.7)
    stats = look.get("stats") == "on" or (look.get("stats") != "off" and not small)
    ax.plot([0], [sref], "*", ms=size * 1.4, color="#222222", label=f"{table['sets'][0].get('title') or 'Reference'} (reference)")
    for k, sm, r, e in st_:
        st = style_of(graph, k, colors)
        name = table["sets"][k].get("title") or f"Model {k}"
        ax.plot([math.acos(max(-1.0, min(1.0, r)))], [sm], SYMBOLS.get(st["symbol"], "o") or "o", ms=st["size"], color=st["color"],
                markerfacecolor=(st.get("face") or st["color"]) if st["filled"] else "none", label=f"{name} (r = {r:.2f}, RMSD = {e:.3g})" if stats else name)
    ax.set_xlabel(xa.get("title") or ("Normalised standard deviation" if unit else "Standard deviation"), fontsize=size * 0.85, labelpad=size * 0.3)
    # the arc's title just outside its tick labels, at its middle
    mid = math.radians(90 if neg else 45)
    name_r = (graph.get("y") or {}).get("title") or "Correlation"
    if neg:
        ax.annotate(name_r, xy=(mid, smax), xytext=(0, size * 2.0), textcoords="offset points", ha="center", va="bottom", fontsize=size * 0.85)
    else:
        ax.annotate(name_r, xy=(mid, smax), xytext=(size * 1.7, size * 1.7), textcoords="offset points", rotation=-45, ha="center", va="center", fontsize=size * 0.85, rotation_mode="anchor")
    ax.tick_params(axis="y", labelsize=size * 0.7)
    lg = graph.get("legend") or {}
    leg = None
    if lg.get("show", True):
        loc = lg.get("loc") or "outside"
        leg = ax.legend(fontsize=size * 0.7, frameon=False, **({"loc": LEGEND[loc]} if loc in LEGEND else {"loc": "upper left", "bbox_to_anchor": (1.02, 1)}))
    title(ax, graph, size)
    return fig, ax, leg, []


def _num(v):
    try:
        return float(v)
    except ValueError:
        return None


# ---------- 3D ribbons and walls ----------
def ribbons_figure(fig, ax, table, graph, colors, size, walls=False):
    """Each data set of an XY table at its own depth: a ribbon (a band of width 0.6) or a wall (filled down to the
    floor)."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from . import stats, three
    from .graph import axis_title, centre_of, own_range, style_of
    ax = three.axes3d(fig, ax)
    summary = stats.summarize(table)
    shown = [k for k, pts in enumerate(summary) if pts and style_of(graph, k, colors)["show"]]
    if not shown:
        raise ValueError("Enter X and Y values in the data table.")
    ys = [np.array([centre_of(p, graph.get("error", "sd")) for p in summary[k]], float) for k in shown]
    look = graph.get("plot") or {}  # 0.6.23 (#135): width, opacity, edges, one fill colour, Z range, a legend
    rz = own_range(graph.get("z") or {}) or own_range(graph.get("y") or {}) or (None, None)
    floor = rz[0] if rz[0] is not None else min(0.0, float(min(np.nanmin(y) for y in ys)))
    half = (min(1.0, max(0.05, float(look["barWidth"]))) if isinstance(look.get("barWidth"), (int, float)) else 0.6) / 2
    alpha = float(look["alpha"]) if isinstance(look.get("alpha"), (int, float)) else (0.55 if walls else 0.85)
    from matplotlib.patches import Patch
    handles = []
    for depth, (k, y) in enumerate(zip(shown, ys)):
        x = np.array([p["x"] for p in summary[k]], float)
        o = np.argsort(x)
        x, y = x[o], y[o]
        c = style_of(graph, k, colors)["color"]
        fill = look.get("fill") or c  # the faces in one colour of their own, the lines in each data set's
        lw, ec = three.edges(look, 0.8 if walls else 0.2, c)
        if walls:
            verts = [list(zip(x, np.full_like(x, depth), y)) + [(x[-1], depth, floor), (x[0], depth, floor)]]
            ax.add_collection3d(Poly3DCollection(verts, facecolor=fill, alpha=alpha, edgecolor=ec, linewidth=lw))
            ax.plot(x, np.full_like(x, depth), y, color=c, lw=1.2)
        else:
            X = np.vstack([x, x]); Y = np.vstack([np.full_like(x, depth - half), np.full_like(x, depth + half)]); Z = np.vstack([y, y])
            ax.plot_surface(X, Y, Z, color=fill, alpha=alpha, linewidth=lw, edgecolor=ec, shade=True)
        handles.append(Patch(facecolor=fill, edgecolor=c, label=table["sets"][k].get("title") or f"Data set {chr(65 + k)}"))
    allx = np.concatenate([[p["x"] for p in summary[k]] for k in shown])
    ax.set_xlim(float(np.min(allx)), float(np.max(allx)))
    ax.set_ylim(-0.6, len(shown) - 0.4)
    top = float(max(np.nanmax(y) for y in ys))
    ax.set_zlim(floor, rz[1] if rz[1] is not None else (top * 1.05 if top > 0 else 1))
    leg = None
    if look.get("names") == "legend":  # the data sets in a legend, the depth axis left bare
        ax.set_yticks([])
        if (graph.get("legend") or {}).get("show", True):
            leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=size * 0.8)
    else:
        ax.set_yticks(range(len(shown)), [h.get_label() for h in handles], fontsize=size * 0.7)
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    ax.set_xlabel(axis_title(graph.get("x") or {}, table.get("xTitle") or "X", table.get("xUnits") or ""), fontweight=bold, fontsize=size * 0.85)
    ax.set_zlabel(axis_title(graph.get("y") or {}, table.get("yTitle") or "Y", table.get("yUnits") or ""), fontweight=bold, fontsize=size * 0.85)
    ax.tick_params(labelsize=size * 0.75, pad=0)
    ax.set_box_aspect(None, zoom=0.8)
    three.view(ax, graph)
    title(ax, graph, size)
    return fig, ax, leg, []


# ---------- parametric surfaces ----------
def param3d_figure(fig, ax, table, graph, colors, size):
    """U, V, X, Y, Z (the first five variables) in grid order: the surface X(U, V), Y(U, V), Z(U, V), coloured by Z."""
    from . import three
    from .graph import colorbar, colormap
    V, names = variables(table, 5)
    nu = len(np.unique(V[:, 0]))
    nv = len(V) // nu if nu else 0
    if nu < 2 or nv < 2 or nu * nv != len(V):
        raise ValueError("A parametric surface needs U, V, X, Y and Z in grid order (as Analyze › Parametric Surface makes).")
    ax = three.axes3d(fig, ax)
    Xg, Yg, Zg = (V[:, i].reshape(nu, nv) for i in (2, 3, 4))
    look = graph.get("plot") or {}  # 0.6.23 (#135): one colour or the map, opacity, grid lines and their density, shape
    cmap = colormap(graph)
    if look.get("color"):
        from matplotlib.colors import ListedColormap
        cmap = ListedColormap([look["color"]])
    m = three.surface(ax, Xg, Yg, Zg, cmap, bool(graph.get("flat")), look)
    if not look.get("color"):
        colorbar(fig, m, ax, graph, names[4], {}, shrink=0.6, pad=0.12)
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    ax.set_xlabel(names[2], fontweight=bold, fontsize=size * 0.85); ax.set_ylabel(names[3], fontweight=bold, fontsize=size * 0.85); ax.set_zlabel(names[4], fontweight=bold, fontsize=size * 0.85)
    ax.set_box_aspect((np.ptp(Xg) or 1, np.ptp(Yg) or 1, np.ptp(Zg) or 1), zoom=0.78) if look.get("aspect") != "box" else ax.set_box_aspect(None, zoom=0.78)
    ax.tick_params(labelsize=size * 0.75, pad=0)
    three.view(ax, graph)
    title(ax, graph, size)
    return fig, ax, None, []


def contour_below(ax, X, Y, Z, cmap, levels=12):
    """A surface's contour map drawn on the floor beneath it (the Z axis extended down to make room)."""
    zlo, zhi = float(np.nanmin(Z)), float(np.nanmax(Z))
    floor = zlo - 0.6 * ((zhi - zlo) or 1.0)
    ax.contourf(X, Y, Z, levels=levels, zdir="z", offset=floor, cmap=cmap, alpha=0.9)
    ax.set_zlim(floor, zhi)
