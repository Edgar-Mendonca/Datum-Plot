"""3D graphs (D46): light shading, surfaces from scattered points and contour shadows on the walls.

matplotlib draws 3D as flat polygons sorted by depth; shading each polygon by its angle to a light makes the shape
readable, and the shadows (filled contours projected onto the floor and two walls) show where the peaks are."""
import matplotlib
import math

import numpy as np

LIGHT = np.array([-0.45, -0.55, 0.70])  # from the upper left front, as most programs light 3D
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def z_axis(graph):
    """0.5.21 (#110): the Z axis's own settings (Format Graph › Z Axis); a graph made before them follows Y as it did."""
    za = graph.get("z") or {}
    set_ = any(za.get(k) not in (None, "", False) for k in ("title", "step", "minor", "min", "max", "minorStep", "minorCount", "format")) or za.get("auto") is False
    return za if set_ else (graph.get("y") or {})


def view(ax, graph):
    """The graph's view: tilt (elevation) and turn (azimuth) in degrees; its minor ticks and tick length; 0.5.21: each
    axis's major tick spacing, the Z axis's range and title, and the minor ticks' own length."""
    ax.view_init(elev=float(graph["elev"]) if graph.get("elev") is not None else 28.0, azim=float(graph["azim"]) if graph.get("azim") is not None else -60.0)
    xa, ya, za = graph.get("x") or {}, graph.get("y") or {}, z_axis(graph)
    from matplotlib.ticker import MultipleLocator
    from .graph import grid_kw
    major = grid_kw(graph) if (graph.get("gridWidth") or graph.get("gridColor") or graph.get("gridAlpha")) else None
    mg = grid_kw(graph, True) if float(graph.get("minorGridWidth") or 0) else None
    tl = float(graph.get("tickLength") or 0) or 4.0
    frac = min(1.0, (float(graph.get("minorLength") or 0) or tl / 2) / tl)  # 0.5.21 (#111): a minor tick's length, as a share of a major one's
    from .graph import own_range
    if own_range(za):  # 0.6.18 (#134): a lone minimum or maximum too
        ax.set_zlim(*own_range(za))
    if (graph.get("z") or {}).get("title"):
        ax.set_zlabel(graph["z"]["title"], fontweight="bold" if graph.get("boldTitles", True) else "normal", labelpad=2)
    for axis, a, lim in ((ax.xaxis, xa, ax.get_xlim()), (ax.yaxis, ya, ax.get_ylim()), (ax.zaxis, za, ax.get_zlim())):
        step = a.get("step")
        if isinstance(step, (int, float)) and step > 0 and abs(lim[1] - lim[0]) / step <= 200:  # 0.5.21 (#110): Major ticks every
            axis.set_major_locator(MultipleLocator(step))
        if a.get("format") or a.get("factor") or a.get("decimals") is not None:  # 0.6.10 (#124): numbers, factor, decimals
            from .graph import number_format
            number_format(axis, a.get("format") or "", False, a)
        if major:  # 0.4.73 (#81): your gridlines' width, colour and opacity
            axis._axinfo["grid"].update(color=major["color"], linewidth=major["linewidth"])
        if a.get("minor") or mg:
            minor(axis, a, mg, marks=bool(a.get("minor")), frac=frac)
    # 0.4.72 (#79): the Graph page's tick length reaches the 3D axes (their ticks are a share of the axis, not points:
    # matplotlib's own shares at the usual 4 pt); widths and the axis lines already follow it
    k = (float(graph.get("tickLength") or 0) or 4.0) / 4.0
    # 0.6.5 (#119): the ticks follow the tick direction (the graph style's, or Format Graph › Graph › Frame sides: X and
    # Y follow the bottom side, Z the left one) and start at the axis line; before, every tick reached 0.2 inside and
    # 0.1 outside it. "Ticks off" on that side hides them. The length is as before (0.3 of the axis' share).
    sides = graph.get("sides") or {}
    for axis, side, rc in ((ax.xaxis, "bottom", "xtick.direction"), (ax.yaxis, "bottom", "xtick.direction"), (ax.zaxis, "left", "ytick.direction")):
        s = sides.get(side) or {}
        total = 0.0 if s.get("ticks") == "off" else 0.3 * k
        inward, outward = {"in": (total, 0.0), "inout": (total / 2, total / 2)}.get(s.get("dir") or matplotlib.rcParams[rc], (0.0, total))
        axis._axinfo["tick"].update(inward_factor=inward, outward_factor=outward)


def minor(axis, a=None, mg=None, marks=True, frac=0.5):
    """0.4.58 (tester): minor ticks on a 3D axis. matplotlib draws them as long as the major ticks and adds a gridline
    for each; here they are `frac` as long (0.5.21, #111: the Graph page's minor tick length; half by default) and the
    grid stays on the major ticks. 0.4.73 (#81): `mg` (colour, width) draws
    minor gridlines too, in their own lighter style; `marks` False hides the minor ticks themselves."""
    from .graph import minor_locator
    axis.set_minor_locator(minor_locator(a or {}))
    upd, grid, ticks = axis._update_ticks, axis.draw_grid, axis._get_updated_ticks

    def major_only():
        return [t for t in upd() if t in axis.majorTicks]

    def draw_grid(renderer):
        axis._update_ticks = major_only
        try:
            grid(renderer)
        finally:
            del axis._update_ticks
        if mg:
            keep = dict(axis._axinfo["grid"])
            axis._update_ticks = lambda: [t for t in upd() if t in axis.minorTicks]
            axis._axinfo["grid"].update(color=mg["color"], linewidth=mg["linewidth"])
            try:
                grid(renderer)
            finally:
                del axis._update_ticks
                axis._axinfo["grid"].update(keep)

    def updated(*a, **k):
        out = ticks(*a, **k)
        for t in out:
            if t in axis.minorTicks:
                if not marks:
                    t.tick1line.set_visible(False)
                    continue
                xs, ys = t.tick1line.get_data()
                if len(xs) == 2:  # outer end, inner end: shortened around the axis line, so it still starts there (#119)
                    f_ = axis._axinfo["tick"]
                    o_, i_ = f_["outward_factor"], f_["inward_factor"]
                    at = o_ / (o_ + i_) if o_ + i_ > 0 else 0.0
                    lx, ly = xs[0] + (xs[1] - xs[0]) * at, ys[0] + (ys[1] - ys[0]) * at
                    t.tick1line.set_data([lx + (xs[0] - lx) * frac, lx + (xs[1] - lx) * frac], [ly + (ys[0] - ly) * frac, ly + (ys[1] - ly) * frac])
        return out
    axis.draw_grid, axis._get_updated_ticks = draw_grid, updated


def axes3d(fig, ax):
    """Replaces the flat axes with 3D ones, panes clear."""
    ax.remove()
    ax = fig.add_subplot(projection="3d")
    ax.patch.set_alpha(0)
    for a in (ax.xaxis, ax.yaxis, ax.zaxis):
        a.pane.set_alpha(0)
    return ax


def light(look):
    """0.6.35 (#142): the light's direction from the Plot page (`lightAzim`, `lightElev`, degrees), else LIGHT."""
    look = look or {}
    if not isinstance(look.get("lightAzim"), (int, float)) and not isinstance(look.get("lightElev"), (int, float)):
        return LIGHT
    a = math.radians(float(look["lightAzim"]) if isinstance(look.get("lightAzim"), (int, float)) else -129.3)
    e = math.radians(float(look["lightElev"]) if isinstance(look.get("lightElev"), (int, float)) else 44.6)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def shade(rgba, normals, to=None):
    """Colours lit by LIGHT (or `to`): 55 % ambient plus 45 % by the angle of each face (both sides lit, as surfaces are seen from either)."""
    n = normals / np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-12)
    k = 0.55 + 0.45 * np.abs(n @ (LIGHT if to is None else to))
    out = np.array(rgba, float)
    out[..., :3] *= k[..., None]
    return out


def scaled(*v):
    """Coordinates scaled to 0–1 each, so the light sees the shape as drawn (not in data units)."""
    out = []
    for a in v:
        a = np.asarray(a, float)
        lo, hi = np.nanmin(a), np.nanmax(a)
        out.append((a - lo) / (hi - lo) if hi > lo else a * 0)
    return out


def surface(ax, X, Y, Z, cmap, flat=False, look=None, levels=None):
    """A grid surface coloured by Z (lit unless flat); returns a mappable for the colour bar. 0.6.12 (D76): `look` (the
    graph's Plot page) gives its opacity, grid lines (colour or none, width) and every nth grid line. 0.6.38 (#154):
    `levels` draws contour lines into the surface itself, so the surface's own depth order hides the lines behind it
    (matplotlib sorts whole layers, so separate lines were either all hidden or all on top). 0.6.42 (DP-032): on a grid
    of about CELLS cells a side whatever the data's size (finer than a small grid, coarser than a large one, so the
    work is bounded), with the grid lines painted into it every nth line as set, and a gap removing only the lines
    next to it (one empty cell used to turn every line off)."""
    look = look or {}
    lw, ec = edges(look, 0.2 if flat else 0.15, "#FFFFFF55" if flat else "#FFFFFF33")
    kw = {"alpha": look.get("alpha"), **strides(look)}
    from matplotlib import cm, colors as mc
    lines, at = levels is not None and len(levels) and Z.shape[0] > 1 and Z.shape[1] > 1 and np.isfinite(Z).sum() >= 4, None
    if lines:
        r = resample(X, Y, Z)
        if r is None:
            lines = False
        else:
            n0 = Z.shape
            X, Y, Z, at = r
            kw = {"alpha": look.get("alpha"), "rcount": Z.shape[0], "ccount": Z.shape[1]}  # every cell, so no level is skipped
            every = int(look["stride"]) if isinstance(look.get("stride"), (int, float)) and look["stride"] >= 1 else None
            grid = (lw, ec, every or max(1, -(-(n0[0] - 1) // 50)), every or max(1, -(-(n0[1] - 1) // 50)))  # matplotlib's own: ≤ 50 lines
            lw, ec = 0.0, "none"  # the fine grid's own lines would cover the surface; the data's are painted below
    Zm = np.ma.masked_invalid(Z)
    rng = getattr(cmap, "_datum_range", None) or (None, None)  # 0.5.22 (#113): the colour bar's range
    norm = mc.Normalize(rng[0] if rng[0] is not None else float(np.nanmin(Z)), rng[1] if rng[1] is not None else float(np.nanmax(Z)))
    sm = cm.ScalarMappable(norm=norm, cmap=cmap)
    if flat and not lines:
        ax.plot_surface(X, Y, Zm, cmap=cmap, norm=norm, linewidth=lw, edgecolor=ec, antialiased=True, **kw)
        return sm
    rgba = cmap(norm(np.where(np.isfinite(Z), Z, np.nanmin(Z))))
    if not flat:  # the facets' colours (mean Z of each cell) lit by their normals; plot_surface takes one colour per grid point
        xs, ys, zs = scaled(X, Y, np.where(np.isfinite(Z), Z, np.nanmean(Z)))
        dzdy, dzdx = np.gradient(zs)  # down the rows (Y) and across (X)
        with np.errstate(divide="ignore", invalid="ignore"):
            nx, ny = -np.nan_to_num(dzdx / np.gradient(xs, axis=1)), -np.nan_to_num(dzdy / np.gradient(ys, axis=0))
        rgba = shade(rgba, np.dstack([nx, ny, np.ones_like(nx)]), light(look))
    if lines:
        rgba = np.array(rgba, float)
        cells = rgba[:-1, :-1]
        glw, gec, sr, sc = grid
        if glw and gec != "none":  # the data's grid lines, every nth as set, blended in at their own opacity
            gc = np.array(mc.to_rgba(gec))
            (iy, ix), (h, w) = at, cells.shape[:2]
            for i in sorted({min(int(i), h - 1) for i in iy[::sr]}):
                cells[i] = cells[i] * (1 - gc[3]) + gc * gc[3]
            for j in sorted({min(int(j), w - 1) for j in ix[::sc]}):
                cells[:, j] = cells[:, j] * (1 - gc[3]) + gc * gc[3]
            cells[..., 3] = rgba[:-1, :-1, 3]
        c = np.stack([Z[:-1, :-1], Z[1:, :-1], Z[:-1, 1:], Z[1:, 1:]])  # each cell a level runs through, where all four corners have data
        with np.errstate(invalid="ignore"):
            lo, hi = c.min(0), c.max(0)
            on = np.zeros(lo.shape, bool)
            for v in levels:
                on |= (lo < v) & (v <= hi)
        cells[on & np.isfinite(c).all(0)] = mc.to_rgba(look.get("edge") if look.get("edge") not in (None, "", "none") else "#222222")
    ax.plot_surface(X, Y, Zm, facecolors=rgba, linewidth=lw, edgecolor=ec, antialiased=not lines, shade=False, **kw)
    return sm


CELLS = 100  # 0.6.42 (DP-032): the cells a side of a surface with contour lines (~10 000 cells at most)


def resample(X, Y, Z, cells=CELLS):
    """0.6.42 (DP-032): a grid of about `cells` cells a side through the data (bilinear: a small grid keeps its corners
    and shape; a large one is read at evenly spaced points), and where the data's own rows and columns fall on it.
    An empty value leaves only the cells around it empty. None when X or Y does not increase."""
    from scipy.interpolate import RegularGridInterpolator
    x, y = X[0], Y[:, 0]
    if not (np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0)):
        return None

    def axis(v):
        n = len(v) - 1
        if n >= cells:
            return np.linspace(v[0], v[-1], cells + 1)
        k = max(1, cells // n)
        return np.unique(np.concatenate([np.linspace(a, b, k + 1) for a, b in zip(v[:-1], v[1:])]))
    xf, yf = axis(x), axis(y)
    Xf, Yf = np.meshgrid(xf, yf)
    Zf = RegularGridInterpolator((y, x), Z)(np.stack([Yf, Xf], -1))
    near = lambda f, v: np.clip(np.searchsorted(f, v), 0, len(f) - 1)
    return Xf, Yf, Zf, (near(yf, y), near(xf, x))


def edges(look, width, colour):
    """0.6.12 (D76): grid or edge lines from the Plot page: (width, colour); "none" hides them."""
    e = look.get("edge") or ""
    if e == "none":
        return 0.0, "none"
    w = look.get("edgeWidth")
    return (float(w) if isinstance(w, (int, float)) and w >= 0 else (width if not e else max(width, 0.5))), (e or colour)


def strides(look):
    """Every nth grid line of a surface or wireframe (0.6.12, D76), else matplotlib's own."""
    s = look.get("stride")
    return {"rstride": int(s), "cstride": int(s)} if isinstance(s, (int, float)) and s >= 1 else {}


def shadows(ax, X, Y, Z, cmap, levels=10):
    """Filled contours of Z on the floor, and the profiles' outline on the back walls (D46)."""
    zmin, zmax = float(np.nanmin(Z)), float(np.nanmax(Z))
    pad = 0.25 * (zmax - zmin or 1.0)
    floor = zmin - pad
    Zf = np.ma.masked_invalid(Z)
    ax.contourf(X, Y, Zf, levels=levels, zdir="z", offset=floor, cmap=cmap, alpha=0.55)
    xb, yb = float(np.nanmin(X)), float(np.nanmax(Y))
    # the back walls (as seen from the default view): the upper envelope of Z along X and along Y, filled faintly
    zx, zy = np.nanmax(Z, axis=0), np.nanmax(Z, axis=1)
    x1, y1 = X[0, :], Y[:, 0]
    ax.plot(x1, np.full_like(x1, yb), zx, color="#5A6B7D", linewidth=0.9, alpha=0.8)
    ax.plot(np.full_like(y1, xb), y1, zy, color="#5A6B7D", linewidth=0.9, alpha=0.8)
    ax.add_collection3d(wall(x1, zx, floor, "x", yb))
    ax.add_collection3d(wall(y1, zy, floor, "y", xb))
    floor_at(ax, floor, zmin, zmax)


def floor_at(ax, floor, lo, hi):
    """Room under the data for the shadows; the Z numbers stay within the data."""
    from matplotlib.ticker import MaxNLocator
    ax.set_zlim(floor, hi + 0.05 * (hi - lo or 1.0))
    ax.set_zticks([v for v in MaxNLocator(5).tick_values(lo, hi) if lo - 1e-9 * abs(hi - lo) <= v <= hi + 1e-9 * abs(hi - lo)])


def wall(u, z, floor, along, at):
    """A faint filled profile on a back wall: under the curve z(u), down to the floor."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    ok = np.isfinite(z)
    u, z = np.asarray(u)[ok], np.asarray(z)[ok]
    pts = list(zip(u, z)) + [(u[-1], floor), (u[0], floor)] if len(u) else []
    verts = [[(a, at, b) for a, b in pts]] if along == "x" else [[(at, a, b) for a, b in pts]]
    return Poly3DCollection(verts, facecolor="#8D9AAB", alpha=0.18, edgecolor="none")


def trisurf(ax, x, y, Zs, cmap, flat=False, colors=None, look=None, maps=None):
    """Surfaces through scattered points (D46, D47): Delaunay triangles in the X–Y plane, one surface per Z in Zs.
    One surface is coloured by its mean Z (a mappable is returned for the colour bar); several take one colour each
    (colors). All triangles go in one collection, so matplotlib sorts them together where surfaces cross. 0.6.43
    (#155): `maps[k]`, a colour map for surface k, colours it by its own Z range; then the second value returned is a
    list of (k, mappable), one colour bar each."""
    from matplotlib import cm, colors as mc
    from matplotlib.tri import Triangulation
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    tri = Triangulation(x, y)
    t = tri.triangles
    allz = np.concatenate(Zs)
    rng = getattr(cmap, "_datum_range", None) or (None, None)  # 0.5.22 (#113)
    norm = mc.Normalize(rng[0] if rng[0] is not None else float(np.min(allz)), rng[1] if rng[1] is not None else float(np.max(allz)))
    verts, rgba, bars = [], [], []
    for k, z in enumerate(Zs):
        one = len(Zs) == 1 and not (look or {}).get("color") and not maps  # 0.6.13 (D78): one colour instead of the map
        own = maps[k] if maps and k < len(maps) else None
        if own is not None:  # 0.6.43 (#155): this surface's own map over its own range
            nk = mc.Normalize(float(np.min(z)), float(np.max(z)) if np.ptp(z) else float(np.min(z)) + 1)
            col = own(nk(z[t].mean(axis=1)))
            a = mc.to_rgba(colors[k % len(colors)])[3] if colors else 1.0  # the series list's opacity stays
            col[:, 3] = a
            bars.append((k, cm.ScalarMappable(norm=nk, cmap=own)))
        else:
            col = cmap(norm(z[t].mean(axis=1))) if one else np.tile(mc.to_rgba(colors[k % len(colors)]), (len(t), 1))
        if not flat:
            xs, ys, zs = scaled(x, y, z)
            P = np.dstack([xs[t], ys[t], zs[t]])
            col = shade(col, np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), light(look))
        verts.append(np.dstack([x[t], y[t], z[t]]))
        rgba.append(col)
    lw, ec = edges(look or {}, 0.15, "#FFFFFF33")
    pc = Poly3DCollection(np.concatenate(verts), facecolors=np.concatenate(rgba), edgecolor=ec, linewidths=lw)
    if (look or {}).get("alpha") is not None:
        pc.set_alpha(look["alpha"])
    ax.add_collection3d(pc)
    ax.auto_scale_xyz(x, y, allz)
    if maps:
        return tri, bars
    return tri, (cm.ScalarMappable(norm=norm, cmap=cmap) if len(Zs) == 1 and not (look or {}).get("color") else None)

def lines(ax, P, c, cmap):
    """A 3D line through the points P (n × 3) in row order (D47), each segment coloured by c; returns the mappable
    for the colour bar."""
    from matplotlib import colors as mc
    from mpl_toolkits.mplot3d.art3d import Line3DCollection
    seg = np.stack([P[:-1], P[1:]], axis=1)
    lc = Line3DCollection(seg, cmap=cmap, norm=mc.Normalize(float(np.min(c)), float(np.max(c))), linewidths=1.6)
    lc.set_array((c[:-1] + c[1:]) / 2)
    ax.add_collection3d(lc)
    return lc


def bars(ax, H, colors, xlabels, ylabels, size, look=None):
    """3D bars (D47): H[i, j] tall at row i (along X) and column j (along Y), each in its colour, lit by matplotlib's
    own bar shading; missing cells are left out. Labels name the rows and columns."""
    i, j = np.nonzero(np.isfinite(H))
    h = H[i, j]
    base = np.minimum(h, 0)
    look = look or {}
    w = min(1.0, max(0.1, float(look.get("barWidth") or 0.6)))  # 0.6.12 (D76): the bars' width, opacity and edges
    lw, ec = edges(look, 0.3, "#FFFFFF55")
    d = min(1.0, max(0.05, float(look["depth"]))) if isinstance(look.get("depth"), (int, float)) else w  # 0.6.32 (#139): depth of its own
    ax.bar3d(i - w / 2, j - d / 2, base, w, d, np.abs(h), color=[colors[a][b] for a, b in zip(i, j)], shade=True, edgecolor=ec, linewidth=lw, alpha=look.get("alpha"))
    ax.set_xticks(range(H.shape[0]), xlabels, fontsize=size * 0.7)
    ax.set_yticks(range(H.shape[1]), ylabels, fontsize=size * 0.7)
    lo, hi = float(min(0.0, np.nanmin(H))), float(max(0.0, np.nanmax(H)))
    ax.set_zlim(lo, hi + 0.05 * (hi - lo or 1.0))


def waterfall(ax, x, y, Z, cmap, look=None, own=None, fills=None):
    """A 3D waterfall (D49): the curve Z[k] along X drawn at depth y[k], each in its colour from the colour map (or its
    own, `own[k]`, 0.6.21), with a faint fill down to the lowest Z so the curves in front hide those behind; returns
    the mappable for the colour bar."""
    from matplotlib import cm, colors as mc
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    norm = mc.Normalize(float(np.min(y)), float(np.max(y)) if np.max(y) > np.min(y) else float(np.min(y)) + 1)
    base = float(np.nanmin(Z))
    for k in np.argsort(-y):  # the back first
        ok = np.isfinite(Z[k])
        if ok.sum() < 2:
            continue
        u, z, c = x[ok], Z[k][ok], mc.to_rgba(own[k]) if own and own[k] else cmap(norm(y[k]))
        look = look or {}  # 0.6.12 (D76): the curves' width and the fill's opacity
        fa = fills[k] if fills and k < len(fills) and fills[k] is not None else look.get("alpha")  # 0.6.30 (#136): a curve's own
        ax.add_collection3d(Poly3DCollection([list(zip(u, np.full_like(u, y[k]), z)) + [(u[-1], y[k], base), (u[0], y[k], base)]], facecolor=(*c[:3], 0.18 if fa is None else float(fa)), edgecolor="none"))
        ax.plot(u, np.full_like(u, y[k]), z, color=c, linewidth=float(look.get("lineWidth") or 1.3))
    ax.set_zlim(base, float(np.nanmax(Z)) + 0.05 * (float(np.nanmax(Z)) - base or 1.0))
    return cm.ScalarMappable(norm=norm, cmap=cmap)
