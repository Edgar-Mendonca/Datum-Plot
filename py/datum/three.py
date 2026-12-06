"""3D graphs (D46): light shading, surfaces from scattered points and contour shadows on the walls.

matplotlib draws 3D as flat polygons sorted by depth; shading each polygon by its angle to a light makes the shape
readable, and the shadows (filled contours projected onto the floor and two walls) show where the peaks are."""
import numpy as np

LIGHT = np.array([-0.45, -0.55, 0.70])  # from the upper left front, as most programs light 3D
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def view(ax, graph):
    """The graph's view: tilt (elevation) and turn (azimuth) in degrees."""
    ax.view_init(elev=float(graph["elev"]) if graph.get("elev") is not None else 28.0, azim=float(graph["azim"]) if graph.get("azim") is not None else -60.0)


def axes3d(fig, ax):
    """Replaces the flat axes with 3D ones, panes clear."""
    ax.remove()
    ax = fig.add_subplot(projection="3d")
    ax.patch.set_alpha(0)
    for a in (ax.xaxis, ax.yaxis, ax.zaxis):
        a.pane.set_alpha(0)
    return ax


def shade(rgba, normals):
    """Colours lit by LIGHT: 55 % ambient plus 45 % by the angle of each face (both sides lit, as surfaces are seen from either)."""
    n = normals / np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-12)
    k = 0.55 + 0.45 * np.abs(n @ LIGHT)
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


def surface(ax, X, Y, Z, cmap, flat=False):
    """A grid surface coloured by Z (lit unless flat); returns a mappable for the colour bar."""
    from matplotlib import cm, colors as mc
    Zm = np.ma.masked_invalid(Z)
    norm = mc.Normalize(float(np.nanmin(Z)), float(np.nanmax(Z)))
    sm = cm.ScalarMappable(norm=norm, cmap=cmap)
    if flat:
        ax.plot_surface(X, Y, Zm, cmap=cmap, norm=norm, linewidth=0.2, edgecolor="#FFFFFF55", antialiased=True)
        return sm
    # the facets' colours (mean Z of each cell) lit by their normals; plot_surface takes one colour per grid point
    xs, ys, zs = scaled(X, Y, np.where(np.isfinite(Z), Z, np.nanmean(Z)))
    dzdy, dzdx = np.gradient(zs)  # down the rows (Y) and across (X)
    with np.errstate(divide="ignore", invalid="ignore"):
        nx, ny = -np.nan_to_num(dzdx / np.gradient(xs, axis=1)), -np.nan_to_num(dzdy / np.gradient(ys, axis=0))
    rgba = shade(cmap(norm(np.where(np.isfinite(Z), Z, np.nanmin(Z)))), np.dstack([nx, ny, np.ones_like(nx)]))
    ax.plot_surface(X, Y, Zm, facecolors=rgba, linewidth=0.15, edgecolor="#FFFFFF33", antialiased=True, shade=False)
    return sm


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


def trisurf(ax, x, y, z, cmap, flat=False):
    """A surface through scattered (x, y, z) points (D46): Delaunay triangles in the X–Y plane, each coloured by its
    mean Z and lit by its normal. Returns the triangulation and a mappable for the colour bar."""
    from matplotlib import cm, colors as mc
    from matplotlib.tri import Triangulation
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    tri = Triangulation(x, y)
    t = tri.triangles
    norm = mc.Normalize(float(np.min(z)), float(np.max(z)))
    rgba = cmap(norm(z[t].mean(axis=1)))
    if not flat:
        xs, ys, zs = scaled(x, y, z)
        P = np.dstack([xs[t], ys[t], zs[t]])
        rgba = shade(rgba, np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    verts = np.dstack([x[t], y[t], z[t]])
    ax.add_collection3d(Poly3DCollection(verts, facecolors=rgba, edgecolor="#FFFFFF33", linewidths=0.15))
    ax.auto_scale_xyz(x, y, z)
    return tri, cm.ScalarMappable(norm=norm, cmap=cmap)
