"""The interactive 3D viewer's shapes (D48): the engine works out every vertex, colour, tick and title; the window
only draws them with the graphics card (true depth, so crossing surfaces are always right) and lets the user turn
the view. Coordinates are in data units; each axis gives its range and its ticks."""
import numpy as np

KINDS = {"matrix": ("surface", "wireframe", "bars3d", "waterfall3d"), "multi": ("scatter3d", "trisurf", "line3d"), "grouped": ("bars3d",), "contingency": ("bars3d",)}


def can_view(table, graph):
    """Is this graph a 3D graph the viewer draws?"""
    return (graph.get("column") or "") in KINDS.get(table.get("kind"), ())


def hexes(rgba):
    from matplotlib import colors as mc
    return [mc.to_hex(c) for c in rgba]


def axis(lo, hi, title, labels=None):
    """An axis: its range (a little padded when flat) and its ticks [[value, text]]."""
    from matplotlib.ticker import MaxNLocator
    lo, hi = float(lo), float(hi)
    if not hi > lo:
        lo, hi = lo - 0.5, hi + 0.5
    if labels is not None:  # named positions (bars): 0, 1, 2…
        return {"min": -0.5, "max": len(labels) - 0.5, "title": title, "ticks": [[k, str(s)] for k, s in enumerate(labels)]}
    ticks = [float(v) for v in MaxNLocator(5).tick_values(lo, hi) if lo - 1e-9 * (hi - lo) <= v <= hi + 1e-9 * (hi - lo)]
    return {"min": lo, "max": hi, "title": title, "ticks": [[v, f"{v:.6g}"] for v in ticks]}


def colorbar(cmap, lo, hi, title):
    return {"title": title, "min": float(lo), "max": float(hi), "colors": hexes(cmap(np.linspace(0, 1, 9)))}


def grid_part(X, Y, Z, rgba):
    """A grid surface as triangles: two per cell whose four corners have values."""
    ny, nx = Z.shape
    ok = np.isfinite(Z)
    idx = []
    for i in range(ny - 1):
        for j in range(nx - 1):
            if ok[i, j] and ok[i + 1, j] and ok[i, j + 1] and ok[i + 1, j + 1]:
                a, b, c, d = i * nx + j, i * nx + j + 1, (i + 1) * nx + j, (i + 1) * nx + j + 1
                idx += [a, b, d, a, d, c]
    pos = np.c_[X.ravel(), Y.ravel(), np.nan_to_num(Z).ravel()]
    return {"kind": "tris", "pos": pos.ravel().tolist(), "col": np.asarray(rgba)[..., :3].reshape(-1, 3).ravel().tolist(), "idx": idx}


def grid_wire(X, Y, Z, color):
    """A grid as line segments along X and along Y (cells with values only)."""
    seg = []
    ny, nx = Z.shape
    for i in range(ny):
        for j in range(nx):
            for di, dj in ((0, 1), (1, 0)):
                k, m = i + di, j + dj
                if k < ny and m < nx and np.isfinite(Z[i, j]) and np.isfinite(Z[k, m]):
                    seg += [X[i, j], Y[i, j], Z[i, j], X[k, m], Y[k, m], Z[k, m]]
    return {"kind": "wire", "pos": [float(v) for v in seg], "color": color}


def boxes(H, rgba):
    """3D bars as flat-shaded triangles: a box 0.6 wide at each finite cell (row i along X, column j along Y)."""
    pos, col = [], []
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4)]
    for i, j in zip(*np.nonzero(np.isfinite(H))):
        h = float(H[i, j])
        z0, z1 = min(0.0, h), max(0.0, h)
        x0, x1, y0, y1 = i - 0.3, i + 0.3, j - 0.3, j + 0.3
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        c = list(np.asarray(rgba[i][j])[:3])
        for a, b, cc, d in faces:
            for t in ((a, b, cc), (a, cc, d)):
                for q in t:
                    pos += v[q]
                    col += c
    return {"kind": "flat", "pos": [float(x) for x in pos], "col": [float(x) for x in col]}


def mesh(table, graph, overlays=()):
    """The viewer's scene for a 3D graph: {parts, axes, elev, azim, colorbar?, legend?}."""
    from matplotlib import colors as mc
    from . import special
    kind, tk = graph.get("column") or "", table.get("kind")
    if not can_view(table, graph):
        raise ValueError("The 3D viewer shows 3D surfaces, wireframes, bars, waterfalls, lines and 3D scatter graphs.")
    cmap = special.cmap_of(graph)
    out = {"elev": float(graph["elev"]) if graph.get("elev") is not None else 28.0, "azim": float(graph["azim"]) if graph.get("azim") is not None else -60.0, "parts": []}
    if tk == "matrix":
        from .graph import matrix_grid, axis_title
        x, y, Z = matrix_grid(table)
        if len(x) < 2 or len(y) < 2 or not np.isfinite(Z).any():
            raise ValueError("Enter X down the first column, Y values as the column titles, and Z in the cells.")
        ztitle = axis_title({}, table.get("yTitle") or "Z", table.get("yUnits") or "")
        xt, yt = axis_title(graph.get("x") or {}, table.get("xTitle") or "X", table.get("xUnits") or ""), axis_title(graph.get("y") or {}, "Y", "")
        lo, hi = float(np.nanmin(Z)), float(np.nanmax(Z))
        norm = mc.Normalize(lo, hi)
        if kind == "bars3d":
            out["parts"].append(boxes(Z.T, cmap(norm(np.nan_to_num(Z.T)))))
            out["axes"] = {"x": axis(0, 0, xt, [f"{v:g}" for v in x]), "y": axis(0, 0, yt, [f"{v:g}" for v in y]), "z": axis(min(0.0, lo), max(0.0, hi), ztitle)}
        elif kind == "waterfall3d":  # D49: a coloured line per Y value
            ynorm = mc.Normalize(float(y.min()), float(y.max()) if y.max() > y.min() else float(y.min()) + 1)
            from .graph import matrix_grid, palette, style_of
            st, cl = graph.get("sets") or [], palette(graph, len(table["sets"]))
            for k, j in enumerate(matrix_grid(table, True)[3]):  # 0.6.21 (#136): hidden curves left out, own colours kept
                ok = np.isfinite(Z[k])
                if ok.sum() >= 2 and style_of(graph, j, cl)["show"]:
                    c = mc.to_rgba(st[j]["color"]) if j < len(st) and (st[j] or {}).get("color") and not (graph.get("plot") or {}).get("color") else cmap(ynorm(y[k]))
                    out["parts"].append({"kind": "line", "pos": np.c_[x[ok], np.full(ok.sum(), y[k]), Z[k][ok]].ravel().tolist(), "col": list(c[:3]) * int(ok.sum())})
            out["axes"] = {"x": axis(x.min(), x.max(), xt), "y": axis(y.min(), y.max(), yt), "z": axis(lo, hi, ztitle)}
            out["colorbar"] = colorbar(cmap, y.min(), y.max(), yt)
            return out
        else:
            X, Y = np.meshgrid(x, y)
            if kind == "surface":
                out["parts"].append(grid_part(X, Y, Z, cmap(norm(np.nan_to_num(Z, nan=lo)))))
            else:
                out["parts"].append(grid_wire(X, Y, Z, (graph.get("sets") or [{}])[0].get("color") or "#0072B2"))
            from . import analysis
            for ov in overlays:  # fitted surfaces, as an orange net
                try:
                    f = analysis.run(ov["kind"], table, ov.get("sets", []), ov.get("options", {})).get("surface")
                except Exception:
                    f = None
                if f:
                    FX, FY = np.meshgrid(f["x"], f["y"])
                    out["parts"].append(grid_wire(FX, FY, np.array(f["z"], float), "#D55E00"))
            out["axes"] = {"x": axis(x.min(), x.max(), xt), "y": axis(y.min(), y.max(), yt), "z": axis(lo, hi, ztitle)}
        out["colorbar"] = colorbar(cmap, lo, hi, ztitle) if kind != "wireframe" else None
        return out
    if tk in ("grouped", "contingency"):
        from .graph import palette
        from .groups import cells
        rows, cv = cells(table)
        sets = range(len(table["sets"]))
        H = np.array([[np.mean(cv[(k, r)]) if cv.get((k, r)) else np.nan for k in sets] for r, _ in rows], float)
        if not H.size or not np.isfinite(H).any():
            raise ValueError("Enter values in the data table.")
        cols = palette(graph, len(table["sets"]))
        names = [s.get("title") or f"Data set {chr(65 + k)}" for k, s in enumerate(table["sets"])]
        out["parts"].append(boxes(H, [[mc.to_rgba(cols[k % len(cols)]) for k in sets] for _ in rows]))
        out["axes"] = {"x": axis(0, 0, "", [lab for _, lab in rows]), "y": axis(0, 0, "", names), "z": axis(min(0.0, np.nanmin(H)), max(0.0, np.nanmax(H)), table.get("yTitle") or "Mean")}
        out["legend"] = [[n, cols[k % len(cols)]] for k, n in enumerate(names)]
        return out
    # many variables, as the graph's roles and hidden variables say (0.6.21, #137)
    from .graph import palette, role_view
    table, graph = role_view(table, graph)[:2]
    n, rows = len(table["sets"]), []
    by = special.coloured_by(table, graph)
    V, names = special.variables(table, max(3, n) if kind == "trisurf" else 4 if by == "var" else 3, rows)
    if len(V) < 2:
        raise ValueError("Enter X, Y and Z in the data table.")
    cols = palette(graph, max(n, 1))
    if kind == "trisurf":
        from matplotlib.tri import Triangulation
        x, y, Zs = V[:, 0], V[:, 1], [V[:, k] for k in range(2, V.shape[1])]
        try:
            t = Triangulation(x, y).triangles
        except (RuntimeError, ValueError):
            raise ValueError("A surface from points needs at least three points that do not lie on one line in X and Y.") from None
        allz = np.concatenate(Zs)
        norm = mc.Normalize(float(allz.min()), float(allz.max()))
        from .graph import style_of
        cols = [style_of(graph, 2 + k, cols[-2:] + cols[:-2])["color"] for k in range(len(Zs))]  # 0.6.21 (#136): each Z its own colour
        sets = graph.get("sets") or []  # 0.6.43 (#155): a surface's own colour map, over its own Z range
        own = [(sets[2 + k] or {}).get("cmap") if 2 + k < len(sets) and isinstance(sets[2 + k], dict) else "" for k in range(len(Zs))]
        from .graph import colormap
        maps = {k: colormap({**graph, "palette": m, "cbarMin": None, "cbarMax": None}) for k, m in enumerate(own) if m}
        for k, z in enumerate(Zs):
            if k in maps:
                rgba = maps[k](mc.Normalize(float(z.min()), float(z.max()) if np.ptp(z) else float(z.min()) + 1)(z))
            else:
                rgba = cmap(norm(z)) if len(Zs) == 1 else np.tile(mc.to_rgba(cols[k % len(cols)]), (len(z), 1))
            out["parts"].append({"kind": "tris", "pos": np.c_[x, y, z].ravel().tolist(), "col": np.asarray(rgba)[:, :3].ravel().tolist(), "idx": t.ravel().tolist()})
            out["parts"].append({"kind": "points", "pos": np.c_[x, y, z].ravel().tolist(), "col": [0.12, 0.16, 0.21] * len(z), "size": 3})
        out["axes"] = {"x": axis(x.min(), x.max(), names[0]), "y": axis(y.min(), y.max(), names[1]), "z": axis(allz.min(), allz.max(), names[2] if len(Zs) == 1 else "Z")}
        if len(maps) == 1:  # one mapped surface: its colour bar (the viewer has room for one); the others in the legend
            (k, m), = maps.items()
            out["colorbar"] = colorbar(m, Zs[k].min(), Zs[k].max(), names[2 + k])
        elif len(Zs) == 1 and not maps:
            out["colorbar"] = colorbar(cmap, allz.min(), allz.max(), names[2])
        plain = [k for k in range(len(Zs)) if k not in maps]
        if len(Zs) > 1 and plain:
            out["legend"] = [[names[2 + k], cols[k % len(cols)]] for k in plain]
        return out
    P = V[:, :3]
    if by == "rows":
        lab, gs = special.groups(table, rows, graph)
        rgba = np.array([mc.to_rgba(dict(gs)[g]) for g in lab]).reshape(-1, 4)
        out["legend"] = [[g, c] for g, c in gs]
    elif V.shape[1] == 4:
        c = V[:, 3]
        rgba = cmap(mc.Normalize(float(c.min()), float(c.max()))(c))
        out["colorbar"] = colorbar(cmap, c.min(), c.max(), names[3])
    else:
        rgba = np.tile(mc.to_rgba(cols[0]), (len(P), 1))
    rgb = np.asarray(rgba)[:, :3].ravel().tolist()
    if kind == "line3d":
        out["parts"].append({"kind": "line", "pos": P.ravel().tolist(), "col": rgb})
    out["parts"].append({"kind": "points", "pos": P.ravel().tolist(), "col": rgb, "size": 6 if kind == "scatter3d" else 3})
    out["axes"] = {k: axis(P[:, i].min(), P[:, i].max(), names[i]) for i, k in enumerate("xyz")}
    return out
