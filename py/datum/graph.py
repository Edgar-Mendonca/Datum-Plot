"""Graphs with matplotlib in a clean publication style: what the window shows (SVG) and what is exported.

`render(table, graph)` returns the SVG plus where the plot area, the axes and the legend are
(in points from the top-left), so the window can map the mouse to data and open the right
part of Format Graph on a double-click.
"""
import base64
import functools
import io
import json
import logging
import math
import re

import matplotlib
import matplotlib.ticker  # noqa: E402  (0.6.10: tick locators of our own)
import numpy as np

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.ticker import AutoMinorLocator, MultipleLocator, LogLocator, NullLocator  # noqa: E402
from matplotlib.transforms import Bbox, BboxBase  # noqa: E402

from . import stats  # noqa: E402
from .files import write_bytes  # noqa: E402

OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]
SYMBOLS = {"circle": "o", "square": "s", "triangle": "^", "down": "v", "diamond": "D", "pentagon": "p", "hexagon": "h", "star": "*", "none": ""}
SYMBOL_ORDER = ["circle", "square", "triangle", "down", "diamond", "pentagon", "hexagon", "star"]
LEGEND = {"best": "best", "upper left": "upper left", "upper right": "upper right", "lower left": "lower left", "lower right": "lower right"}
MM = 1 / 25.4


def axis_title(a, title, units):
    if a.get("title"):
        return a["title"]
    return f"{title} ({units})" if title and units else title or ""


PALETTES = {"okabe": OKABE_ITO, "tableau": ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#BAB0AC"],
            "bright": ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"], "muted": ["#332288", "#88CCEE", "#44AA99", "#117733", "#999933", "#DDCC77", "#CC6677", "#882255", "#AA4499"],
            "dark": ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02", "#A6761D", "#666666"], "pastel": ["#A6CEE3", "#B2DF8A", "#FB9A99", "#FDBF6F", "#CAB2D6", "#FFFF99", "#1F78B4", "#33A02C"]}


def palette(graph, n):
    """The colours of a graph's data sets: a named scheme, a colour map spread over the data sets, or a list of #hex;
    a style file's colour cycle wins over all of them (0.4.61)."""
    cycle = style_rc(graph.get("mplstyle") or "").get("axes.prop_cycle")
    if cycle is not None and cycle.by_key().get("color") and "palette" not in mine(graph):  # 0.4.74: unless you chose the scheme
        import matplotlib.colors as mc
        return [mc.to_hex(c) for c in cycle.by_key()["color"]]
    name = (graph.get("palette") or "okabe").strip()
    if "#" in name:
        cols = [c.strip() for c in name.split(",") if c.strip().startswith("#")]
        return cols or OKABE_ITO
    if name in CMAPS:
        import matplotlib.colors as mc
        n = max(n, 1)
        ts = np.linspace(0.0, 0.62, n) if name == "grey" else np.linspace(0.05, 0.85, n) if n > 1 else [0.3]
        cmap = colormap({"palette": name})
        return [mc.to_hex(cmap(t)) for t in (ts[::-1] if graph.get("cmapReverse") else ts)]  # reversed: the same colours, last first
    return PALETTES.get(name, OKABE_ITO)


# 0.4.60 (tester): the colour maps offered, by the window's name; "grey" runs from black to white
CMAPS = {"viridis": "viridis", "cividis": "cividis", "magma": "magma", "plasma": "plasma", "inferno": "inferno", "turbo": "turbo", "grey": "Greys_r",
         "coolwarm": "coolwarm", "rdbu": "RdBu_r", "spectral": "Spectral_r", "ylgnbu": "YlGnBu", "terrain": "terrain"}


def colormap(graph):
    """A graph's colour map (viridis unless it names one), turned around when `cmapReverse` is set. 0.5.22 (#113): with
    the colour bar's range (`cbarMin`, `cbarMax`, kept on the map as `_datum_range`) and what is drawn beyond it at each
    end (`cbarOver`, `cbarUnder`: "" the end colour, "hide" left out, "colour" `cbarOverColor` / `cbarUnderColor`)."""
    from matplotlib import colormaps
    cmap = colormaps[CMAPS.get((graph.get("palette") or "").strip(), "viridis")]
    cmap = cmap.reversed() if graph.get("cmapReverse") else cmap
    rng = crange(graph)
    if rng:
        cmap._datum_range = rng
    for end, put, dflt in (("Over", cmap.set_over, "#FFFFFF"), ("Under", cmap.set_under, "#000000")):
        how = graph.get(f"cbar{end}") or ""
        if how == "hide":
            put((0, 0, 0, 0))
        elif how == "colour":
            put(graph.get(f"cbar{end}Color") or dflt)
    return cmap


def crange(graph):
    """0.5.22 (#113): the colour bar's range (lo, hi; either may be None), or None when it is automatic."""
    num_ = lambda v: float(v) if isinstance(v, (int, float)) and math.isfinite(v) else None
    lo, hi = num_(graph.get("cbarMin")), num_(graph.get("cbarMax"))
    if lo is not None and hi is not None and hi <= lo:
        return None
    return (lo, hi) if lo is not None or hi is not None else None


def apply_crange(fig, graph):
    """0.5.22 (#113): every colour-mapped part of the graph (maps, surfaces, coloured points, arrows) and its colour bar
    take the range you set; values beyond it get the colour chosen for that end."""
    rng = crange(graph)
    if not rng:
        return
    from matplotlib.cm import ScalarMappable
    for m in fig.findobj(lambda o: isinstance(o, ScalarMappable) and o.get_array() is not None and getattr(getattr(o, "axes", None), "_colorbar", None) is None):
        lo, hi = m.get_clim()
        m.set_clim(rng[0] if rng[0] is not None else lo, rng[1] if rng[1] is not None else hi)


def colorbar(fig, m, ax, graph, label, label_kw=None, tick=None, **kw):
    """0.4.60 (tester): a colour bar where the graph asks: `cbarLoc` right (the default unless the graph type has its
    own), left, top, bottom or none; `cbarLength` in % of the plot's side; `cbarWidth` in mm; `cbarTitle` instead of
    the automatic title. `kw` are the graph type's own defaults. 0.4.72 (#79, #80): `cbarPad`, the gap in mm added to
    the usual one (negative is closer); inside-ur, -ul, -lr, -ll inside the plot's corners; and the bar's own ticks
    (`cbarTickLength`, `cbarTickWidth` in pt, `cbarTickDir` in, out or inout) and outline (`cbarLineWidth`), so the
    graph's tick settings are the axes' (3D ones too) and no longer the colour bar's."""
    loc = graph.get("cbarLoc") or ""
    if loc == "none":
        return None
    if graph.get("cbarEnds") == "tri":  # 0.5.22 (#113): triangles at the ends that are cut by the range (both when automatic)
        rng = crange(graph) or (None, None)
        kw["extend"] = {(True, True): "both", (True, False): "min", (False, True): "max", (False, False): "both"}[(rng[0] is not None, rng[1] is not None)]
    mm = lambda px: px / fig.dpi * 25.4  # a layout's panel (SubFigure) has no get_size_inches (#78): its box does
    axw, axh = mm(ax.bbox.width) or 1, mm(ax.bbox.height) or 1
    length, width, pad = float(graph.get("cbarLength") or 0), float(graph.get("cbarWidth") or 0), float(graph.get("cbarPad") or 0)
    orient = graph.get("cbarOrient") or ""  # 0.4.77 (#80): horizontal or vertical; "" as the place suits
    if loc.startswith("inside-"):
        L, t = (min(length, 100) or 40) / 100, (width or 3.0)
        edge = max(0.5, 3.0 + pad)  # mm from the plot's edge
        if orient == "horizontal":
            w, h = L, t / axh
        else:
            w, h = t / axw, L
        x = edge / axw if loc.endswith("l") else 1 - edge / axw - w
        y = 1 - edge / axh - h if loc[7] == "u" else edge / axh
        cax = ax.inset_axes([x, y, w, h])
        cb = fig.colorbar(m, cax=cax, orientation="horizontal" if orient == "horizontal" else "vertical", **({"extend": kw["extend"]} if "extend" in kw else {}))
        if orient == "horizontal":
            if loc[7] == "l":  # the numbers face into the plot: above a bar at the bottom, below one at the top
                cax.xaxis.set_ticks_position("top"); cax.xaxis.set_label_position("top")
        elif loc.endswith("r"):  # the numbers face into the plot, away from its edge
            cax.yaxis.set_ticks_position("left"); cax.yaxis.set_label_position("left")
    else:
        if loc in ("left", "right", "top", "bottom"):
            kw["location"] = loc
        elif orient in ("horizontal", "vertical") and "location" not in kw:
            kw["location"] = "bottom" if orient == "horizontal" else "right"
        across = kw.get("location") in ("top", "bottom")
        if length > 0:
            kw["shrink"] = min(length, 100) / 100
        if width > 0:
            kw["aspect"] = max(2.0, (mm(fig.bbox.width) if across else mm(fig.bbox.height)) * 0.8 * kw.get("shrink", 1.0) / width)
        if pad:
            kw["pad"] = max(-0.5, kw.get("pad", 0.15 if across else 0.05) + pad / (axh if across else axw))
        cb = fig.colorbar(m, ax=ax, **kw)
    if cb.solids is not None and not graph.get("rasterize"):
        cb.solids.set_rasterized(False)  # 0.4.77 (#89): drawn as shapes, so the colours meet the frame exactly in SVG and PDF
    cb.set_label(graph.get("cbarTitle") or label, **(label_kw or {}))
    tl, tw = float(graph.get("cbarTickLength") or 0) or 4.0, float(graph.get("cbarTickWidth") or 0) or 1.0
    cb.ax.tick_params(which="major", length=tl, width=tw, direction=graph.get("cbarTickDir") or "out", **({"labelsize": tick} if tick else {}))
    cb.ax.tick_params(which="minor", length=tl / 2, width=tw * 0.6, direction=graph.get("cbarTickDir") or "out")
    cb.outline.set_linewidth(float(graph.get("cbarLineWidth") or 0) or 1.0)
    if graph.get("cbarFormat") or graph.get("cbarDecimals") is not None:  # 0.6.22 (#135): the bar's numbers, as on an axis
        number_format(cb.ax.yaxis if cb.orientation == "vertical" else cb.ax.xaxis, graph.get("cbarFormat") or "", a={"decimals": graph.get("cbarDecimals")})
    return cb


DASH = {"": "-", "dashed": "--", "dotted": ":", "dashdot": "-."}  # 0.6.27 (#141): a data set's line style


def smooth_line(xs, ys, n=300):
    """0.6.27 (#141): a smooth line through the points that never overshoots them (a monotone cubic, PCHIP); the
    points themselves when they cannot carry one (fewer than three, or X not increasing)."""
    from scipy.interpolate import PchipInterpolator
    x, y = np.asarray(xs, float), np.asarray(ys, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 3 or np.any(np.diff(x) <= 0):
        return x, y
    u = np.linspace(x[0], x[-1], n)
    return u, PchipInterpolator(x, y)(u)


def style_of(graph, k, colors=OKABE_ITO):
    """A data set's look: saved settings over the defaults for its position."""
    s = (graph.get("sets") or [])[k] if k < len(graph.get("sets") or []) else {}
    # 0.4.9 (#46): a style's look for all data sets fills what a data set leaves empty (later data sets included)
    look, own = graph.get("setLook") or {}, mine(graph)
    s = {**s, **{k_: v for k_, v in look.items() if k_ in ("errColor", "alpha", "edgeAlpha", "markerAlpha", "markerEdgeAlpha", "markerFilled")
                 and v not in (None, "") and s.get(k_) in (None, "")}}
    return {"show": s.get("show", True), "color": s.get("color") or colors[k % len(colors)], "symbol": s.get("symbol") or SYMBOL_ORDER[k % 8], "dash": DASH.get(s.get("dash") or "", "-"),
            # 0.4.61: a style file's line width and symbol size win over each data set's
            # 0.4.78 (#91): …unless you set them on this data set yourself
            "size": (None if f"sets.{k}.size" in own else graph.get("_ms")) or s.get("size") or 6, "filled": s.get("filled", True), "line": s.get("line"),
            "width": (None if f"sets.{k}.width" in own else graph.get("_lw")) or s.get("width") or 1.0,
            # 0.3.21 (#38): bars, boxes and violins, and the symbols, each take their colour from the scheme unless set,
            # so changing one leaves the others (older graphs are converted on loading so they look as before).
            "fill": s.get("fill") or colors[k % len(colors)], "edge": s.get("edge") or colors[k % len(colors)],
            "medge": s.get("markerEdge") or None, "face": s.get("face") or None, "alpha": s.get("alpha") if isinstance(s.get("alpha"), (int, float)) else None,
            # 0.5.19 (#108): "face", the symbols' own face colour (none: the symbol's colour)
            # 0.4.2 (#42, #43): the symbols' own fill switch (bar, box and violin graphs), the strengths of the bars' border
            # and of the symbols' fill and border, the error bars' colour, and the scheme's colour (an automatic symbol
            # border on those graphs follows it, not the symbol's fill).
            "mfilled": s.get("markerFilled") is not False, "ealpha": (s.get("edgeAlpha") if isinstance(s.get("edgeAlpha"), (int, float)) else None), "malpha": (s.get("markerAlpha") if isinstance(s.get("markerAlpha"), (int, float)) else None),
            "mealpha": (s.get("markerEdgeAlpha") if isinstance(s.get("markerEdgeAlpha"), (int, float)) else None), "err": s.get("errColor") or None, "base": colors[k % len(colors)],
            # 0.4.17 (#59): a fill pattern (a hatch) and its colour (the border's unless set)
            "hatch": HATCH.get(s.get("pattern") or ""), "hcol": rgba(s.get("patternColor") or darker(s.get("edge") or colors[k % len(colors)]), num(s.get("patternAlpha"))),
            # 0.4.18 (#63): the pattern's line thickness (points)
            "hwidth": num(s.get("patternWidth")) or 0.8}


def num(v):
    """A number from the settings, or None."""
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def darker(c, f=0.6):
    """A darker shade of a colour: a pattern's default colour, so it shows over a fill of the same colour."""
    from matplotlib.colors import to_rgb
    return tuple(x * f for x in to_rgb(c))


HATCH = {"diag": "///", "rdiag": "\\\\\\", "horiz": "---", "vert": "|||", "cross": "+++", "xcross": "xxx", "dots": "...", "circles": "ooo", "stars": "**"}


def hatched(artist, st):
    """0.4.17 (#59): put a data set's fill pattern on a bar, box, violin or legend patch."""
    if st.get("hatch"):
        artist.set_hatch(st["hatch"])
        artist.set_hatchcolor(st["hcol"])
        artist.set_hatch_linewidth(st.get("hwidth", 0.8))
    return artist


WHISKERS = {"": (0, 100), "tukey": 1.5, "p10": (10, 90), "p5": (5, 95), "p1": (1, 99)}


def whis(graph):
    """0.4.24 (#66): where box plots' whiskers end: the minimum and maximum (the default, as most programs draw them),
    1.5 × IQR (Tukey), or the 10th–90th, 5th–95th or 1st–99th percentiles; values beyond are drawn as points."""
    return WHISKERS.get(graph.get("whiskers") or "", (0, 100))


PERCENTILES = {"p10": (10, 90), "p5": (5, 95), "p1": (1, 99)}


def draw_box(ax, v, pos, width, graph, showfliers, **props):
    """One box and its whiskers (0.4.25, #66): percentile whiskers end exactly at the percentile, as other programs
    draw them (matplotlib's own end at the nearest value inside it, which with a few values is the box itself, so the
    whiskers vanished); values beyond the whiskers are the outliers."""
    from matplotlib import cbook
    v = np.asarray(v, float)
    st = cbook.boxplot_stats(v, whis=whis(graph))[0]
    pc = PERCENTILES.get(graph.get("whiskers") or "")
    if pc:
        st["whislo"], st["whishi"] = (float(x) for x in np.percentile(v, pc))
        st["fliers"] = v[(v < st["whislo"]) | (v > st["whishi"])]
    return ax.bxp([st], positions=[pos], widths=width, patch_artist=True, showfliers=showfliers, manage_ticks=False, **props)


def mark_dots(ax, k, xs, ys, cells):
    """0.4.19 (#65): remember where each value of data set k was drawn, and its cell in the table ([row, column], the
    column None when unknown), so hovering one point in the window can say which value it is."""
    f = ax.get_figure(root=True)
    if not hasattr(f, "datum_dots"):
        f.datum_dots = []
    f.datum_dots += [[k, float(x), float(y), *c] for x, y, c in zip(xs, ys, cells)]


def cell_cols(table, k, r):
    """The table columns holding data set k's values in row r, in order (missing and excluded ones left out)."""
    c0, w = stats.set_columns(table)[k]
    ex = {tuple(e) for e in table.get("excluded", [])}
    vs = ((c, stats.value(table, r, c, ex)) for c in range(c0, c0 + (w if table["sets"][k]["entry"] == "rep" else 1)))
    return [c for c, v in vs if v is not None and math.isfinite(v)]


def rgba(c, a=None):
    """A colour with a strength (0–1; none = full)."""
    from matplotlib.colors import to_rgba
    return to_rgba(c, 1.0 if a is None else a)


MEDIAN = ("median_iqr", "median_range", "median_ci")


def spread(v, kind):
    """(centre, below, above) of the values `v` for an error-bar kind: the mean with SD, SEM, 95 % CI or range, or
    (0.3.12) the median with the interquartile range, the range or a 95 % CI (order statistics, Conover 1999)."""
    from scipy import stats as sst
    v = np.sort(np.asarray(v, float))
    n = len(v)
    if kind in MEDIAN:
        m = float(np.median(v))
        if kind == "median_iqr":
            lo, hi = np.percentile(v, [25, 75])
        elif kind == "median_range":
            lo, hi = v[0], v[-1]
        else:  # ranks r and n + 1 - r with r the 2.5 % point of Binomial(n, 1/2): coverage ≥ 95 %
            r = max(1, int(sst.binom.ppf(0.025, n, 0.5)))
            lo, hi = v[r - 1], v[n - r]
        return m, max(0.0, m - float(lo)), max(0.0, float(hi) - m)
    m = float(v.mean())
    if kind == "range":
        return m, m - float(v[0]), float(v[-1]) - m
    sd = float(v.std(ddof=1)) if n > 1 else 0.0
    sem = sd / math.sqrt(n) if n > 1 else 0.0
    e = {"sd": sd, "sem": sem, "ci": float(sst.t.ppf(0.975, n - 1)) * sem if n > 1 else 0.0}.get(kind, 0.0)
    return m, e, e


def ordered(graph, ks):
    """The data sets `ks` in the graph's own order (0.3.15, #23); sets it does not name follow in table order."""
    order = [k for k in (graph.get("order") or []) if isinstance(k, int)]
    return sorted(ks, key=lambda k: (order.index(k) if k in order else len(order), k))


def error_of(d, kind):
    """(below, above) error bar lengths for a summary point."""
    if kind in MEDIAN:
        return spread(d["values"], kind)[1:] if d.get("values") and d["n"] > 1 else (0.0, 0.0)
    if kind == "range" and d.get("min") is not None:
        return d["mean"] - d["min"], d["max"] - d["mean"]
    e = d.get(kind, 0.0) if kind in ("sd", "sem", "ci") else 0.0
    return e, e


def fill_between_sets(ax, drawn, look):
    """0.6.33 (#141): the area between two data sets' curves (`between`, their two indices), where their X ranges overlap,
    in `betweenColor` (else the first one's colour) at `betweenAlpha` (0.25); both curves are read at every X of either."""
    pair = look.get("between") or []
    if len(pair) != 2 or pair[0] == pair[1] or not all(k in drawn for k in pair):
        return
    (xa, ya, ca), (xb, yb, _) = drawn[pair[0]], drawn[pair[1]]
    xa, ya, xb, yb = (np.asarray(v, float) for v in (xa, ya, xb, yb))
    oa, ob = np.argsort(xa), np.argsort(xb)
    xa, ya, xb, yb = xa[oa], ya[oa], xb[ob], yb[ob]
    lo, hi = max(xa.min(), xb.min()), min(xa.max(), xb.max())
    if not hi > lo:
        return
    x = np.unique(np.r_[xa, xb])
    x = x[(x >= lo) & (x <= hi)]
    al = float(look["betweenAlpha"]) if isinstance(look.get("betweenAlpha"), (int, float)) and 0 <= look["betweenAlpha"] <= 1 else 0.25
    ax.fill_between(x, np.interp(x, xa, ya), np.interp(x, xb, yb), color=look.get("betweenColor") or ca, alpha=al, linewidth=0, zorder=1)


def centre_of(d, kind):
    """The point drawn for a summary: its median for the median kinds (when the values are known), else its mean."""
    return float(np.median(d["values"])) if kind in MEDIAN and d.get("values") and d["n"] > 1 else d["mean"]


_FONTS = None


def installed_fonts(names):
    """The fonts of `names` that this computer has, in order, each once (0.6.6, #118)."""
    global _FONTS
    if _FONTS is None:
        from matplotlib import font_manager
        _FONTS = {f.name for f in font_manager.fontManager.ttflist}
    out = []
    for n in names:
        if n in _FONTS and n not in out:
            out.append(n)
    return out


def rc_for(graph):
    """matplotlib settings for a graph's font and style; they must be active while saving too."""
    font = graph.get("font") or "Arial"
    frame = graph.get("style") == "frame"
    rc = {"font.family": "sans-serif", "font.sans-serif": [font, "Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"], "font.serif": [font, "Times New Roman", "DejaVu Serif"],
          "font.size": float(graph.get("fontSize") or 10), "xtick.direction": "in" if frame else "out", "ytick.direction": "in" if frame else "out",
          "xtick.top": frame, "ytick.right": frame, "svg.fonttype": "none", "svg.hashsalt": "datum-plot", "axes.unicode_minus": True}
    serif = font in ("Times New Roman", "Georgia", "Cambria")
    # 0.6.6 (#118): the graph's text names its font (the first of these that is installed) before the generic family, so
    # a page drawn with another font (a layout's) keeps each graph's own; before, the generic family was looked up when
    # the page was saved, under the layout's settings, so every graph took the layout's font
    named = installed_fonts(rc["font.serif" if serif else "font.sans-serif"])
    rc["font.family"] = named + ["serif" if serif else "sans-serif"]
    # 0.4.84 (#96): styled text (**bold**, *italic*, ^sup^, ~sub~) is drawn as math text in the graph's own font
    fam = named[0] if named else ("serif" if serif else "sans")
    rc.update({"mathtext.rm": fam, "mathtext.it": f"{fam}:italic", "mathtext.bf": f"{fam}:bold", "mathtext.bfit": f"{fam}:italic:bold", "mathtext.cal": fam})
    # 0.4.59 (tester): the axis lines' width and the ticks' length and width in pt (0 = as before: 1, 4 × 1, 2 × 0.6)
    pt = lambda k, d: float(graph.get(k) or 0) or d
    tl, tw = pt("tickLength", 4.0), pt("tickWidth", 1.0)
    rc["axes.linewidth"] = pt("axisWidth", 1.0)
    for a in "xy":
        rc[f"{a}tick.major.size"], rc[f"{a}tick.major.width"] = tl, tw
        rc[f"{a}tick.minor.size"], rc[f"{a}tick.minor.width"] = pt("minorLength", tl / 2), pt("minorWidth", tw * 0.6)
    # 0.4.13 (#55): the axis numbers' and the legend's own sizes (the legend's boxes scale with its text)
    tick, leg = float(graph.get("tickSize") or 0), float(graph.get("legendSize") or 0)
    if tick > 0:
        rc["xtick.labelsize"] = rc["ytick.labelsize"] = tick
    if leg > 0:
        rc["legend.fontsize"] = leg
    st = style_rc(graph.get("mplstyle") or "")
    if st:
        own = {k: rc[k] for key in mine(graph) for k in KEY_RC.get(key, ()) if k in rc}
        rc.update(st)  # 0.4.61: a style file wins over all of the above…
        rc.update(own)  # 0.4.74 (#84): …except what you set yourself, unless the graph lets the style win
    return rc


# 0.4.74 (#84): the matplotlib settings each graph setting makes, so yours can win over a style file's
KEY_RC = {"font": ("font.family", "font.sans-serif", "font.serif"), "fontSize": ("font.size",), "style": ("xtick.direction", "ytick.direction", "xtick.top", "ytick.right"),
          "axisWidth": ("axes.linewidth",), "tickLength": ("xtick.major.size", "ytick.major.size"), "tickWidth": ("xtick.major.width", "ytick.major.width"),
          "minorLength": ("xtick.minor.size", "ytick.minor.size"), "minorWidth": ("xtick.minor.width", "ytick.minor.width"),
          "tickSize": ("xtick.labelsize", "ytick.labelsize"), "legendSize": ("legend.fontsize",)}


def mine(graph):
    """0.4.74 (#84): the settings you changed yourself (kept by the window), which a style leaves alone; none when the
    graph lets the style win (`styleWins`)."""
    return set() if graph.get("styleWins") else set(graph.get("mine") or [])


# 0.4.61 (tester): settings of a style file that would break drawing, saving or the window are left out
STYLE_SKIP = ("backend", "interactive", "toolbar", "timezone", "webagg", "tk.", "macosx", "figure.figsize", "figure.dpi", "figure.autolayout",
              "figure.constrained_layout", "figure.max_open_warning", "figure.raise_window", "savefig.", "svg.", "pdf.", "ps.", "text.usetex",
              "text.latex", "pgf.", "date.epoch", "animation.", "keymap.", "docstring.")


@functools.lru_cache(maxsize=16)
def style_rc(text):
    """A .mplstyle file's settings (read as matplotlib reads one; lines it cannot read are skipped), less the ones
    `STYLE_SKIP` leaves out (it includes what matplotlib itself ignores in style files)."""
    if not text.strip():
        return {}
    import os
    import tempfile
    import warnings
    with tempfile.NamedTemporaryFile("w", suffix=".mplstyle", delete=False, encoding="utf-8") as f:
        f.write(text)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            logging.getLogger("matplotlib").disabled, was = True, logging.getLogger("matplotlib").disabled
            try:
                rc = matplotlib.rc_params_from_file(f.name, fail_on_error=False, use_default_template=False)
            finally:
                logging.getLogger("matplotlib").disabled = was
    finally:
        os.unlink(f.name)
    return {k: v for k, v in rc.items() if not k.startswith(STYLE_SKIP)}


def styled(graph):
    """0.4.61 (tester): a style file wins over everything: besides matplotlib's own settings (in `rc_for`), the ones the
    graph draws with by hand follow it too: text size, framed or open axes, bold titles, gridlines, minor ticks, the
    data sets' colours (`palette`), line width and symbol size."""
    st = style_rc(graph.get("mplstyle") or "")
    if not st:
        return graph
    g, own = dict(graph), mine(graph)  # 0.4.74 (#84): what you set yourself stays
    if "font.size" in st and "fontSize" not in own:
        g["fontSize"] = float(st["font.size"])
    if ("axes.spines.top" in st or "axes.spines.right" in st) and "style" not in own:
        g["style"] = "frame" if st.get("axes.spines.top", True) and st.get("axes.spines.right", True) else "prism"
    if "axes.labelweight" in st and "boldTitles" not in own:
        g["boldTitles"] = str(st["axes.labelweight"]) in ("bold", "heavy", "black", "semibold", "demibold", "600", "700", "800", "900")
    for a in "xy":
        ax = dict(g.get(a) or {})
        if f"{a}tick.minor.visible" in st and f"{a}.minor" not in own:
            ax["minor"] = bool(st[f"{a}tick.minor.visible"])
        if "axes.grid" in st and f"{a}.grid" not in own:
            ax["grid"] = bool(st["axes.grid"]) and st.get("axes.grid.axis", "both") in ("both", a)
        g[a] = ax
    cycle = st.get("axes.prop_cycle")
    if cycle is not None and cycle.by_key().get("color") and "palette" not in own:
        g["sets"] = [dict(v or {}, **{c: "" for c in ("color", "fill", "edge") if f"sets.{i}.{c}" not in own}) for i, v in enumerate(g.get("sets") or [])]  # 0.4.78 (#91): yours stay
    if "lines.linewidth" in st:
        g["_lw"] = float(st["lines.linewidth"])
    if "lines.markersize" in st:
        g["_ms"] = float(st["lines.markersize"])
    return g


def rasterize(fig, graph):
    """0.4.61 (tester): heavy layers as pixels (at the file's DPI) in vector files, so heat maps and dense plots stay
    small while axes, lines and text stay sharp: images, meshes, filled contours, 3D polygons and any collection of
    more than 500 shapes (dense scatters). Off unless the graph asks."""
    if not graph.get("rasterize"):
        return
    from matplotlib.collections import Collection, QuadMesh
    from matplotlib.image import AxesImage
    for o in fig.findobj(lambda o: isinstance(o, (AxesImage, QuadMesh)) or (isinstance(o, Collection) and (len(o.get_paths()) > 500 or type(o).__name__ in ("Poly3DCollection", "TriMesh", "ContourSet")))):
        o.set_rasterized(True)


def letters(order, sig):
    """0.5.9 (B53): compact letter display (Piepho 2004, insert and absorb): groups sharing a letter do not differ.
    `order` the groups, the first getting "a"; `sig` the significant pairs."""
    cols = [frozenset(order)]
    for a, b in sig:
        new = []
        for c in cols:
            new += [c - {a}, c - {b}] if a in c and b in c else [c]
        new = list(dict.fromkeys(new))
        cols = [c for c in new if c and not any(c < d for d in new)]
    rank = {k: i for i, k in enumerate(order)}
    cols.sort(key=lambda c: sorted(rank[k] for k in c))
    abc = "abcdefghijklmnopqrstuvwxyz"
    return {k: "".join(abc[i % 26] for i, c in enumerate(cols) if k in c) for k in order}


def draw_letters(ax, brackets, pos, tops, size, o):
    """0.5.9 (B53): letters over each group instead of brackets, when every pair was compared (False otherwise)."""
    br = [b for b in brackets if len(b) == 3 and b[0] in pos and b[1] in pos]
    ks = sorted({k for b in br for k in b[:2]})
    if len(ks) < 2 or len({frozenset(b[:2]) for b in br}) < len(ks) * (len(ks) - 1) // 2:
        return False
    order = sorted(ks, key=lambda k: -tops[pos[k]])  # the highest gets a
    lab = letters(order, [tuple(b[:2]) for b in br if b[2] < 0.05])
    lo, hi = ax.get_ylim()
    room = ax.bbox.height * 72 / ax.figure.dpi
    fs, top = float(o.get("_sigSize") or 0) or size * 0.85, hi  # 0.6.29 (#144): their own size when set
    for _ in range(3):
        per_pt = (top - lo) / room
        ys = {k: tops[pos[k]] + (fs * 0.4 + float(o.get("_lift") or 0)) * per_pt for k in ks}
        top = max(hi, max(ys.values()) + fs * 1.5 * per_pt)
    for k in ks:
        ax.text(pos[k], ys[k], lab[k], ha="center", va="bottom", fontsize=fs, zorder=4)
    ax.set_ylim(lo, top)
    return True


def draw_brackets(ax, brackets, pos, tops, size, o):
    """Significance brackets over a column or grouped graph: stars (or P values), stacked so they never
    overlap. A bracket is [set, set, P], [set, set, P, row] within a row of a grouped graph, or
    [set, set, P, row, row] across its rows; `pos`
    maps set (or (set, row)) to its x position and `tops` maps x positions to the top of the data."""
    from .analysis import pv, stars
    show = o.get("brackets", "sig")
    if show == "letters" and draw_letters(ax, brackets, pos, tops, size, o):
        return
    show = "sig" if show == "letters" else show
    # 0.4.19 (#61): [set, set, P, row, row] joins one data set (or two) across rows of a grouped graph
    keys = lambda b: ((b[0], b[3]), (b[1], b[4])) if len(b) > 4 else ((b[0], b[3]), (b[1], b[3])) if len(b) > 3 else (b[0], b[1])
    br = [(pos[ka], pos[kb], b[2]) for b in brackets for ka, kb in [keys(b)] if ka in pos and kb in pos and show != "none" and (show == "all" or b[2] < 0.05)]
    if not br:
        return
    # 0.4.6 (#52): levels are spaced in printed points (a label's height plus a gap), not in data units, so many
    # brackets no longer squeeze their labels onto each other's lines once the axis grows to fit them. Each bracket
    # goes just above the data under it and above every bracket it overlaps; touching ends count as overlapping.
    br = [(min(a, b), max(a, b), p) for a, b, p in br]
    br.sort(key=lambda t: (t[1] - t[0], t[0]))
    lo, hi = ax.get_ylim()
    fs = float(o.get("_sigSize") or 0) or size * 0.85  # 0.6.29 (#144): the stars', ns' and P values' own size when set
    level, under = [], []
    for i, (x1, x2, _) in enumerate(br):  # how many brackets stack below each one (to size the labels)
        level.append(1 + max((level[j] for j in range(i) if br[j][0] <= x2 and x1 <= br[j][1]), default=-1))
        under.append(max(t for x, t in tops.items() if x1 - 1e-9 <= x <= x2 + 1e-9))
    room = ax.bbox.height * 72 / ax.figure.dpi  # the plot's height in points (also inside a layout's sub-figure)
    # The brackets take at most 80 % of the plot's height: with many levels on a short graph the labels shrink (to 55 %
    # at least) and, if they must, so does the spacing; so the axis always settles. A taller graph gives full size.
    shrink = min(1.0, 0.8 * room / (fs * (0.7 + 1.6 * (max(level) + 1))))
    step_pt, gap_pt, tick_pt = fs * 1.6 * shrink, fs * 0.4 * shrink, fs * 0.3 * shrink
    # 0.4.37 (#76): 1.6 label heights between stacked brackets (was 1.35), within 80 % of the plot (was 70 %): a label no longer almost touches the line above
    fs *= max(0.55, shrink)

    def place(span):
        per_pt = span / room
        out = []
        for (x1, x2, p), base in zip(br, under):
            y = base + (gap_pt + tick_pt + float(o.get("_lift") or 0)) * per_pt
            for a, b, yy, _ in out:
                if a <= x2 and x1 <= b:
                    y = max(y, yy + step_pt * per_pt)
            out.append((x1, x2, y, p))
        return out, max(y for *_, y, _ in out) + step_pt * per_pt

    span = hi - lo
    for _ in range(30):  # the axis top depends on the spacing and the spacing on the axis: settle both
        placed, top = place(span)
        new = max(top, hi) - lo
        if abs(new - span) <= 1e-6 * span:
            break
        span = new
    per_pt = span / room
    for x1, x2, y, p in placed:
        ax.plot([x1, x1, x2, x2], [y - tick_pt * per_pt, y, y, y - tick_pt * per_pt], color="#222222", linewidth=0.9, zorder=4)
        text = stars(p, o.get("ptext") == "stars4") if o.get("ptext") != "p" else (f"P {pv(p)}" if pv(p).startswith("<") else f"P = {pv(p)}")
        # "ns" is letters, the stars are small glyphs: ns a little smaller so neither crowds the other (#52)
        ax.text((x1 + x2) / 2, y + 0.4 * per_pt, text, ha="center", va="bottom", fontsize=fs * (0.85 if text == "ns" else 1.0), zorder=4)
    ax.set_ylim(lo, lo + span)


def draw_overlays(ax, table, graph, overlays, size, colors=OKABE_ITO, pos=None, tops=None, twin=None, label=True):
    """What analyses add to a graph: fitted curves with their 95 % bands and equation, shaded
    areas, and (column graphs) significance brackets."""
    from . import analysis
    labels = []
    for ov in overlays:
        try:
            res = analysis.run(ov["kind"], table, ov.get("sets", []), ov.get("options", {}))
        except Exception:
            continue
        o = ov.get("options", {})
        # 0.4.7 (#51): the graph's own choice of brackets (which pairs, stars or P values) wins over the analysis's
        view = (graph.get("bracketOpts") or {}).get(str(ov.get("id")), {})
        o = {**o, **{k: v for k, v in view.items() if k in ("brackets", "ptext") and v}, "_sigSize": graph.get("sigSize")}
        if graph.get("barLabels") in ("mean", "n", "meann") and (graph.get("column") or "") in ("bars", ""):
            # 0.4.41: values on bars: brackets start past them (their height upright; their width, about, sideways)
            o["_lift"] = size * 0.8 * ({"mean": 3.2, "n": 3.6, "meann": 7.6}[graph["barLabels"]] if isinstance(ax, Turn) else 1.3)
        if pos is not None:
            draw_brackets(ax, res.get("brackets", []), pos, tops, size, o)
            continue
        for c in res.get("curves", []):
            st = style_of(graph, c["set"], colors)
            if not st["show"]:
                continue
            col = st["color"]
            ax_ = ax
            if twin and c["set"] in twin[1]:
                ax, ax_ = twin[0], ax
            if c.get("fill"):
                ax.fill_between(c["x"], c["fill"], c["y"], color=col, alpha=0.18, linewidth=0, zorder=1)
                ax.plot(c["x"], c["fill"], color=col, linewidth=0.7, linestyle=":", zorder=2)
            else:
                ax.plot(c["x"], c["y"], color=col, linewidth=0.9 if c.get("dot") else 1.1 if c.get("dash") else 1.4, linestyle=":" if c.get("dot") else "--" if c.get("dash") else "-", zorder=2.5)
            bands = o.get("bands", "ci")
            if c.get("lo") and bands in ("ci", "both"):
                ax.fill_between(c["x"], c["lo"], c["hi"], color=col, alpha=0.14, linewidth=0, zorder=1)
            if c.get("plo") and bands in ("pi", "both"):
                ax.plot(c["x"], c["plo"], color=col, linewidth=0.8, linestyle="--", zorder=2)
                ax.plot(c["x"], c["phi"], color=col, linewidth=0.8, linestyle="--", zorder=2)
            for mx, my, mt, *down in c.get("marks", []):  # numbered peaks (below a dip)
                ax.annotate(mt, (mx, my), xytext=(0, -5 if down and down[0] else 4), textcoords="offset points", ha="center", va="top" if down and down[0] else "bottom", color=col, fontsize=size * 0.75, zorder=5)
            if c.get("handles"):  # 0.4.64 (B47): a baseline's anchor points, dragged in the window
                hx, hy = zip(*c["handles"])
                ax.plot(hx, hy, "s", ms=size * 0.45, mfc="white", mec=col, mew=1.1, zorder=6, clip_on=False)
                f = ax.figure.get_figure(root=True) if hasattr(ax.figure, "get_figure") else ax.figure
                f.datum_handles = getattr(f, "datum_handles", []) + [[ov.get("id"), c["set"], float(a), float(b)] for a, b in c["handles"]]
            ax = ax_ if twin and c["set"] in twin[1] else ax
            if o.get("label", True) and c.get("label"):
                labels.append((c["label"], col))
    if not labels or not label:
        return
    # The corner with the fewest data points gets the equations.
    ax.autoscale_view()
    pts = np.concatenate([np.column_stack([np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)]) for ln in ax.get_lines() if len(ln.get_xdata())] or [np.zeros((0, 2))])
    pts = pts[np.all(np.isfinite(pts), axis=1)]
    fr = ax.transAxes.inverted().transform(ax.transData.transform(pts)) if len(pts) else np.zeros((0, 2))
    h = 0.08 * len(labels) + 0.04
    corners = [(0.03, 0.97, "left", "top"), (0.97, 0.03 + h, "right", "top"), (0.97, 0.97, "right", "top"), (0.03, 0.03 + h, "left", "top")]
    def busy(c):
        x0 = c[0] if c[2] == "left" else c[0] - 0.55
        return int(np.sum((fr[:, 0] >= x0) & (fr[:, 0] <= x0 + 0.55) & (fr[:, 1] <= c[1]) & (fr[:, 1] >= c[1] - h)))
    x, y, ha, va = min(corners, key=busy)
    for i, (text, col) in enumerate(labels):
        ax.text(x, y - i * 0.08, text, transform=ax.transAxes, ha=ha, va=va, color=col, fontsize=size * 0.8, zorder=5,
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 0.6})


class BrokenData(matplotlib.transforms.Transform):
    """0.5.20 (#106): data coordinates on a broken axis: a point goes to the part its value falls in, and a value in the
    gap to a straight line across it, so notes keep their place whichever part they are on, and lines and boxes join
    the parts. Worked out when drawn, so it follows the layout."""
    input_dims = output_dims = 2

    def __init__(self, axis, lo, hi):
        super().__init__()
        self.k, self.lo, self.hi = (1 if axis == "y" else 0), lo, hi

    def transform_non_affine(self, values):
        v = np.atleast_2d(np.asarray(values, float))
        lim = (lambda a: sorted(a.get_ylim())) if self.k else (lambda a: sorted(a.get_xlim()))
        e0, e1 = lim(self.lo)[1], lim(self.hi)[0]  # the break: from, to
        c = v[:, self.k]
        out = np.where((c >= e1)[:, None], self.hi.transData.transform(v), self.lo.transData.transform(v))
        gap = (c > e0) & (c < e1)
        if gap.any() and e1 > e0:
            a_, b_ = v[gap].copy(), v[gap].copy()
            a_[:, self.k], b_[:, self.k] = e0, e1
            f = ((c[gap] - e0) / (e1 - e0))[:, None]
            out[gap] = self.lo.transData.transform(a_) * (1 - f) + self.hi.transData.transform(b_) * f
        return out


def draw_notes(ax, graph, size):
    """Annotations (D15): text, arrows, lines and boxes in data coordinates. 0.5.20 (#106): on a broken axis, in data
    units across its parts (`BrokenData`), and out of the layout, so a note never widens the gap."""
    from matplotlib.patches import Rectangle
    brk = getattr(ax, "_datum_break", None)
    tr = BrokenData(*brk) if brk else ax.transData
    made = []
    for i, n in enumerate(graph.get("notes") or []):
        col, fs = n.get("color") or "#222222", float(n.get("size") or 0) or size
        # 0.6.17 (#129): under the data (over the background and the gridlines) or over it; later notes over earlier ones
        zo = (0.8 if n.get("under") else 6.0) + i * 0.001
        x, y, x2, y2, kind = float(n.get("x", 0)), float(n.get("y", 0)), float(n.get("x2", 0)), float(n.get("y2", 0)), n.get("kind", "text")
        fw = "bold" if n.get("bold") else "normal"
        # 0.6.5 (#115): the note's own line width and style ("" keeps the kind's own: dashed boxes and lines at X)
        lw = float(n.get("width") or 0) or 1.0
        own = {"solid": "-", "dashed": "--", "dotted": ":", "dashdot": "-."}.get(n.get("style") or "")
        if kind == "arrow":
            made.append(ax.annotate(n.get("text", ""), xy=(x2, y2), xytext=(x, y), xycoords=tr, textcoords=tr, color=col, fontsize=fs, fontweight=fw, ha="center", va="center", zorder=zo,
                                    arrowprops={"arrowstyle": "-|>", "color": col, "lw": lw, "linestyle": own or "-", "shrinkA": 4 if n.get("text") else 0, "shrinkB": 1}))
        elif kind == "line":
            made += ax.plot([x, x2], [y, y2], color=col, linewidth=lw, linestyle=own or "-", zorder=zo, transform=tr, clip_on=not brk)
            if n.get("text"):
                made.append(ax.text((x + x2) / 2, (y + y2) / 2, n["text"], transform=tr, color=col, fontsize=fs, fontweight=fw, ha="center", va="bottom", zorder=zo))
        elif kind == "vline":  # 0.3.12: a vertical line across the plot at X (a typed date), its label at the top
            # 0.6.4 (#116): on an X break, the part the value is in, measured against the break itself (a value in the gap:
            # the nearer part), so the line is never put on a part whose range it is outside
            if brk and brk[0] == "x":
                e0, e1 = sorted(brk[1].get_xlim())[1], sorted(brk[2].get_xlim())[0]
                hosts = [brk[2] if x >= e1 or (x > e0 and x - e0 > e1 - x) else brk[1]]
            else:
                hosts = [ax] if not brk else [brk[1], brk[2]]
            for h_ in hosts:
                made.append(h_.axvline(x, color=col, linewidth=lw, linestyle=own or "--", zorder=zo))
            if n.get("text"):
                top_ = hosts[-1] if not brk or brk[0] == "x" else brk[2]
                made.append(top_.text(x, 1.0, " " + n["text"], transform=top_.get_xaxis_transform(), color=col, fontsize=fs, fontweight=fw, ha="left", va="top", zorder=zo))
        elif kind == "box":
            made.append(ax.add_patch(Rectangle((min(x, x2), min(y, y2)), abs(x2 - x), abs(y2 - y), transform=tr, clip_on=not brk, fill=False, edgecolor=col, linewidth=lw, linestyle=own or "--", zorder=zo)))
            if n.get("text"):
                made.append(ax.text(min(x, x2), max(y, y2), " " + n["text"], transform=tr, color=col, fontsize=fs, fontweight=fw, ha="left", va="bottom", zorder=zo))
        elif n.get("text"):
            made.append(ax.text(x, y, n["text"], transform=tr, color=col, fontsize=fs, fontweight=fw, ha="center", va="center", zorder=zo))
    if brk:
        for m in made:
            m.set_in_layout(False)


def _recorded_legend(self, *args, **kwargs):
    """Axes.legend, noting what it was made from (handles, texts and settings), so the legend can be made again with
    your order, texts, title, columns, frame and place (0.4.81, #96)."""
    leg = _AXES_LEGEND(self, *args, **kwargs)
    try:
        from matplotlib.legend import _parse_legend_args
        h, l_, kw = _parse_legend_args([self], *args, **kwargs)
        leg._datum_src = (list(h), [str(x) for x in l_], dict(kw))
    except Exception:
        pass
    return leg


from matplotlib.axes import Axes as _Axes  # noqa: E402
_AXES_LEGEND = _Axes.legend
_Axes.legend = _recorded_legend


class Span(matplotlib.transforms.BboxBase):
    """0.5.19 (#105): the box around every part of a broken axis, in display units, worked out when drawn (so it
    follows the layout): a legend is placed in it (its corner, Best, Outside or Custom place), not in one part."""

    def __init__(self, parts):
        super().__init__()
        self.parts = parts
        # 0.6.4 (#117): told when a part moves (the layout places the plots after the legend is made), so a legend
        # placed in it moves too; before, it kept the parts' first place, and the window and layouts disagreed
        self.set_children(*[a.bbox for a in parts])

    def get_points(self):
        self._invalid = 0  # up to date again, so the next move of a part reaches the legend (an invalid node stops the news)
        return matplotlib.transforms.Bbox.union([a.bbox for a in self.parts]).get_points()


def span_of(a):
    """The parts of a's broken axis, or None (a plain axes)."""
    return getattr(a, "_datum_span", None)


def custom_handle(c):
    """0.4.82 (#96): the symbol of an entry you built: a line, a symbol, both, a box (filled or not, with a pattern),
    or nothing (a text row, such as a heading)."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    kind, col = c.get("kind") or "line", c.get("color") or "#222222"
    edge, filled = c.get("edge") or col, c.get("filled", True) is not False
    if kind == "box":
        return Patch(facecolor=col if filled else "none", edgecolor=edge, hatch=HATCH.get(c.get("pattern") or ""), linewidth=float(c.get("width") or 0) or 0.8)
    if kind == "text":
        return Line2D([], [], linestyle="none", marker="")
    ls = {"dashed": "--", "dotted": ":", "dashdot": "-."}.get(c.get("line") or "", "-")
    return Line2D([], [], color=col, linestyle="none" if kind == "symbol" else ls, linewidth=float(c.get("width") or 0) or 1.5,
                  marker="" if kind == "line" else (SYMBOLS.get(c.get("symbol") or "circle") or "o"), markersize=float(c.get("size") or 0) or 6,
                  markerfacecolor=(c.get("face") or col) if filled else "none", markeredgecolor=edge)  # 0.6.3 (#108): its own fill


def legend_kw(box, kw, a):
    """0.4.81–0.4.83 (#96): a legend's settings from the Legend page (the main legend or another one): the Custom place,
    title, columns and frame, over `kw` (how the graph made it)."""
    kw = dict(kw)
    kw.pop("ncol", None)
    loc = box.get("loc") or "best"
    where = matplotlib.transforms.BboxTransformTo(Span(span_of(a))) if span_of(a) else a.transAxes  # 0.5.19 (#105)
    if loc == "custom":
        kw.update(loc="upper left", bbox_to_anchor=(float(box.get("x") or 0) / 100, 1 - float(box.get("y") or 0) / 100), bbox_transform=where, borderaxespad=0)
    elif "loc" not in kw or box is not None and box.get("_more"):
        if loc == "outside":
            kw.update(loc="upper left", bbox_to_anchor=(1.02, 1), bbox_transform=where, borderaxespad=0)
        else:
            kw.update(loc=LEGEND.get(loc, "best"))
            kw.pop("bbox_to_anchor", None); kw.pop("bbox_transform", None)
            if span_of(a):
                kw.update(bbox_to_anchor=(0, 0, 1, 1), bbox_transform=where)
    if box.get("title"):
        kw["title"] = box["title"]
        kw["title_fontsize"] = kw.get("fontsize") or matplotlib.rcParams["legend.fontsize"]
    else:
        kw.pop("title", None)
    if int(box.get("cols") or 0) > 1:
        kw["ncols"] = int(box["cols"])
    else:
        kw.pop("ncols", None)
    if box.get("frame"):
        kw.update(frameon=True, fancybox=bool(box.get("round")), edgecolor=box.get("frameColor") or matplotlib.rcParams["axes.edgecolor"],
                  facecolor=box.get("fill") or "white", framealpha=float(box.get("fillAlpha") or 0) or 0.8)
    elif box.get("_more"):
        kw["frameon"] = False
    return kw


def styled_legend(leg, keep, box):
    """Text rows bold and from the left edge (no empty symbol space); the frame's line width."""
    heads = {id(t) for t, (_, _, head) in zip(leg.get_texts(), keep) if head}
    for t in leg.get_texts():
        if id(t) in heads:
            t.set_fontweight("bold")
    try:
        for col in leg._legend_handle_box.get_children():
            for row in col.get_children():
                hb, txt = row.get_children()
                if id(txt._text) in heads:
                    hb.width, row.sep = 0, 0
    except (AttributeError, ValueError):
        pass
    if box.get("frame"):
        leg.get_frame().set_linewidth(float(box.get("frameWidth") or 0) or 0.8)


# 0.4.84 (#96): text styling typed in any text: **bold**, *italic*, ^superscript^ and ~subscript~ (as in many
# writing tools); $…$ equations are left as they are. Stars and marks need text right inside them ("2 * 3" stays).
STYLE_MARKS = re.compile(r"\*\*(?=\S)([^*$]+?)(?<=\S)\*\*|\*(?=\S)([^*$]+?)(?<=\S)\*|\^(?=\S)([^^$~]+?)(?<=\S)\^|~(?=\S)([^~$^]+?)(?<=\S)~")


def _math_escape(t):
    for a, b in (("\\", r"\backslash "), ("{", r"\{"), ("}", r"\}"), ("%", r"\%"), ("#", r"\#"), ("&", r"\&"), ("_", r"\_"), (" ", r"\ ")):
        t = t.replace(a, b)
    return t


def styled_text(s):
    """The text with its marks turned into matplotlib math text, or None when it has none."""
    if not s or not any(c in s for c in "*^~"):
        return None
    out, changed = [], False
    for part in re.split(r"(\$[^$]*\$)", s):
        if len(part) > 1 and part[0] == part[-1] == "$":
            out.append(part)
            continue
        def rep(m):
            b, i, up, dn = m.groups()
            return (rf"$\mathbf{{{_math_escape(b)}}}$" if b else rf"$\mathit{{{_math_escape(i)}}}$" if i
                    else rf"$^{{\mathrm{{{_math_escape(up)}}}}}$" if up else rf"$_{{\mathrm{{{_math_escape(dn)}}}}}$")
        q = STYLE_MARKS.sub(rep, part)
        changed |= q != part
        out.append(q)
    return "".join(out).replace("$$", "") if changed else None


def style_texts(fig):
    """0.4.84 (#96): every text of the figure with style marks drawn styled, in the graph's font (math font set
    "custom", which follows it); texts without marks are untouched."""
    from matplotlib.text import Text
    for t in fig.findobj(Text):
        new = styled_text(t.get_text())
        if new is not None:
            t.set_text(new)
            t.set_math_fontfamily("custom")


def entry_keys(table, labs):
    """0.5.1 (D68): each legend entry's lasting key: "set:<uid>" for a data set (by its name as drawn; the second
    "Beta" is the second data set called Beta), so its settings follow it through renaming and moving; other entries
    (fits, groups, rows) are known by their text."""
    names = [((s.get("title") or f"Data set {chr(65 + k)}"), s.get("uid")) for k, s in enumerate((table or {}).get("sets") or [])]
    seen, out = {}, []
    for l_ in labs:
        cands = [u for n, u in names if n == l_ and u]
        i = seen.get(l_, 0)
        seen[l_] = i + 1
        out.append(f"set:{cands[i]}" if i < len(cands) else l_)
    return out


def finish_legend(fig, graph, table=None):
    """0.4.81 (#96): the legend as you set it in Format Graph › Legend: the entries in your order, hidden ones out,
    each with its own text; a title, columns, a frame (width, colour, rounded corners, background and its opacity) and
    the Custom place. 0.4.82: your own entries (`custom`). 0.4.83: entries can go to other legends (`more`, an
    entry's `group`), each with its own place, title, columns and frame. The entries as drawn are kept
    (`fig._legend_entries`) for the window's list, and every legend with its axes (`fig._datum_legends`, for dragging).
    Without any of these settings the legend stays exactly as the graph made it. Returns the main legend (None: it has
    no entries left), or False when nothing was changed."""
    lg = graph.get("legend") or {}
    made = False  # untouched
    first = next((x for x in fig.axes if x.get_legend() is not None and getattr(x.get_legend(), "_datum_src", None)), None)
    for a in fig.axes:
        leg = a.get_legend()
        src = getattr(leg, "_datum_src", None)
        if leg is None or src is None:
            continue
        hs, labs, kw = src
        shown_labs = [x for x in labs if not x.startswith("_")]
        if not hasattr(fig, "_legend_entries"):
            fig._legend_entries = entry_keys(table, shown_labs)  # 0.5.1: lasting keys, and the texts as drawn
            fig._legend_labels = shown_labs
        ents = [e for e in lg.get("entries") or [] if isinstance(e, dict)]
        own = [c for c in lg.get("custom") or [] if isinstance(c, dict) and c.get("id")] if a is first else []  # yours join one legend: the first
        more = [m for m in lg.get("more") or [] if isinstance(m, dict)] if a is first else []
        hs, labs = list(hs) + [custom_handle(c) for c in own], list(labs) + [f"custom:{c['id']}" for c in own]
        heads = {f"custom:{c['id']}" for c in own if c.get("kind") == "text"}
        texts = {f"custom:{c['id']}": c.get("text") or " " for c in own}
        if not (ents or own or more or lg.get("title") or int(lg.get("cols") or 0) > 1 or lg.get("frame") or lg.get("loc") == "custom"):
            fig._datum_legends = getattr(fig, "_datum_legends", []) + [(leg, a, 0)]
            continue
        by = {e.get("key"): e for e in ents}
        outside_layout = not leg.get_in_layout()  # 0.6.29 (#133): a broken axis's legend over both parts stays out of the layout
        drawn = [(h, l_) for h, l_ in zip(hs, labs) if not l_.startswith("_")]
        keys = entry_keys(table, [l_ for _, l_ in drawn])
        # 0.5.1 (D68): a setting is found by the entry's lasting key, else (files from 0.4.81–0.4.84) by its text
        keyed = [(h, l_, k_ if k_ in by or l_ not in by else l_) for (h, l_), k_ in zip(drawn, keys)]
        rank = {e.get("key"): i for i, e in enumerate(ents)}
        keyed.sort(key=lambda hl: rank.get(hl[2], len(rank)))  # yours in your order; new ones follow as drawn
        groups = {}
        for h, l_, k_ in keyed:
            e = by.get(k_) or {}
            if e.get("show", True):
                g_ = int(e.get("group") or 0)
                groups.setdefault(g_ if 0 < g_ <= len(more) else 0, []).append((h, e.get("text") or texts.get(l_, l_), l_ in heads))
        leg.remove()
        made = None
        for g_, box in [(0, lg)] + [(i + 1, {**m, "_more": True}) for i, m in enumerate(more)]:
            keep = groups.get(g_) or []
            if not keep:
                continue
            k_ = legend_kw(box, kw, a)
            if g_ == 0:
                L = _AXES_LEGEND(a, [h for h, *_ in keep], [t for _, t, _ in keep], **k_)
                L._datum_src, made = src, L
            else:
                from matplotlib.legend import Legend
                L = Legend(a, [h for h, *_ in keep], [t for _, t, _ in keep], **k_)
                a.add_artist(L)
            styled_legend(L, keep, box)
            # 0.5.19 (#105): over the whole broken plot, out of the layout; 0.6.29 (#133): column and grouped graphs' too
            # (their legend lost it when a title or frame rebuilt it, so the layout squeezed both parts to make room)
            if (span_of(a) or (outside_layout and g_ == 0)) and (box.get("loc") or "best") != "outside":
                L.set_in_layout(False)
            fig._datum_legends = getattr(fig, "_datum_legends", []) + [(L, a, g_)]
    return made


def figure(table, graph, overlays=(), fig=None):
    """Builds the matplotlib figure (call inside `rc_context(rc_for(graph))`), or draws into `fig` (a
    panel of a page layout); returns (fig, ax, legend, points)."""
    graph = styled(graph)
    fig, ax, leg, points = build(table, graph, overlays, fig)
    apply_crange(fig, graph)  # 0.5.22 (#113)
    new = finish_legend(fig, graph, table)
    leg = leg if new is False else new
    style_texts(fig)  # 0.4.84: before titles are measured and wrapped
    reverse_axes(fig, ax, graph)  # 0.4.76: before the titles are laid out, so a reversed broken axis moves its parts first
    texts(ax, graph)
    minor_grid(fig, ax, graph)
    frame_sides(fig, graph)
    place_blocks(ax)
    finish_centred(fig)
    if graph.get("notes"):
        lims = ax.get_xlim(), ax.get_ylim()
        draw_notes(ax, graph, float(graph.get("fontSize") or 10))
        ax.set_xlim(*lims[0]); ax.set_ylim(*lims[1])  # notes never move the axes
        style_texts(fig)
    translate_texts(fig, graph, table)
    from matplotlib.figure import SubFigure
    if not isinstance(fig, SubFigure):  # a whole picture (a page's panels take their places from it)
        fit_inside(fig)
    return fig, ax, leg, points


def legend_covers_data(ax, leg, r):
    """A legend put in the "best" place that still sits on data points or lines (0.6.19, #133)."""
    b = leg.get_window_extent(r)
    pts = [ln.get_transform().transform(ln.get_xydata()) for ln in ax.lines if ln.get_visible() and len(ln.get_xydata())]
    pts += [c.get_offset_transform().transform(c.get_offsets()) for c in ax.collections if c.get_visible() and len(c.get_offsets())]
    for P in pts:
        P = np.asarray(P, float)
        if P.ndim == 2 and np.any((P[:, 0] >= b.x0) & (P[:, 0] <= b.x1) & (P[:, 1] >= b.y0) & (P[:, 1] <= b.y1)):
            return True
    return False


def fit_inside(fig, pad=1.5):
    """0.6.19 (#133): everything drawn stays inside the picture. Constrained layout fits flat axes, but not legends
    placed outside the plot, polar or 3D axes; so after it, the axes shrink until every text box fits. A legend in the
    "best" place that would still cover data goes outside, and a legend wider than the picture gets a smaller font."""
    from matplotlib.transforms import Bbox
    try:
        fig.draw_without_rendering()
        r = fig.canvas.get_renderer()
        W, H = fig.bbox.width, fig.bbox.height
        for ax in fig.axes:
            leg = ax.get_legend()
            if leg is not None and leg.get_visible() and getattr(leg, "_loc", None) == 0 and legend_covers_data(ax, leg, r):
                leg.set_loc("upper left")
                leg.set_bbox_to_anchor((1.02, 1.0), transform=ax.transAxes)
        moved = False
        for _ in range(6):
            fig.draw_without_rendering()
            for ax in fig.axes:  # a legend wider than the picture, or crossing its edge and wider than its plot: a smaller font
                leg = ax.get_legend()
                too_wide = lambda b: b.width > W - 2 * pad or ((b.x0 < pad or b.x1 > W - pad) and b.width > ax.get_window_extent(r).width)
                f0 = leg.get_texts()[0].get_fontsize() if leg is not None and leg.get_texts() else 0
                while leg is not None and leg.get_visible() and too_wide(leg.get_window_extent(r)) and leg.get_texts() and leg.get_texts()[0].get_fontsize() > max(4, 0.6 * f0):
                    f = leg.get_texts()[0].get_fontsize() * 0.85
                    for tx in leg.get_texts():
                        tx.set_fontsize(f)
                    if leg.get_title().get_text():
                        leg.get_title().set_fontsize(f)
                    fig.draw_without_rendering()
            bb = fig.get_tightbbox(r).transformed(fig.dpi_scale_trans)
            over = [max(0.0, pad - bb.x0), max(0.0, pad - bb.y0), max(0.0, bb.x1 - (W - pad)), max(0.0, bb.y1 - (H - pad))]
            if max(over) < 0.5:
                return
            boxes = [a.get_position() for a in fig.axes]
            u = Bbox.union(boxes)
            nu = Bbox.from_extents(u.x0 + over[0] / W, u.y0 + over[1] / H, u.x1 - over[2] / W, u.y1 - over[3] / H)
            squeezed = u.width < 0.35 and any(a.get_legend() is not None for a in fig.axes)  # a legend beside the plot leaves it no room
            if nu.width < 0.25 * u.width or nu.height < 0.25 * u.height or squeezed:
                if not moved and legend_below(fig, r, W, pad):  # 0.6.29 (#133): then under the plot, and laid out again
                    moved = True
                    continue
                return
            fig.set_layout_engine("none")
            sx, sy = nu.width / u.width, nu.height / u.height
            for a, p in zip(fig.axes, boxes):
                a.set_position([nu.x0 + (p.x0 - u.x0) * sx, nu.y0 + (p.y0 - u.y0) * sy, p.width * sx, p.height * sy])
    except Exception:  # a picture that cannot be measured is drawn as it was
        logging.getLogger(__name__).debug("fit_inside", exc_info=True)


def legend_below(fig, r, W, pad):
    """0.6.29 (#133): a legend beside the plot that leaves it no room (a small graph, a broken axis with its own title)
    becomes the picture's legend in a strip under the plot, in as many columns as fit its width; constrained layout
    (the graph's own, still on here) makes room for it. Returns whether one moved."""
    from matplotlib.layout_engine import ConstrainedLayoutEngine
    if not isinstance(fig.get_layout_engine(), ConstrainedLayoutEngine):
        return False
    side = [(a, a.get_legend()) for a in fig.axes if a.get_legend() is not None and a.get_legend().get_visible()
            and a.get_legend().get_window_extent(r).x0 >= a.get_window_extent(r).x1 - 2]
    if not side:
        return False
    a, L = side[0]
    hs, labs = L.legend_handles, [t.get_text() for t in L.get_texts()]
    fs, title = L.get_texts()[0].get_fontsize() if L.get_texts() else 8, L.get_title().get_text()
    L.remove()
    for n in range(len(labs), 0, -1):  # the most columns that fit
        new = fig.legend(hs, labs, loc="outside lower center", ncol=n, frameon=False, fontsize=fs, title=title or None, columnspacing=1.0, handletextpad=0.4)
        fig.draw_without_rendering()
        if new.get_window_extent(r).width <= W - 2 * pad or n == 1:
            break
        new.remove()
    return True


def translate_texts(fig, graph, table):
    """0.6.0 (J18): with Options › Language › "Text in graphs", the text Datum Plot writes in a graph (axis titles,
    legend and other labels it makes) is drawn in the window's language: `_tr` maps English to the translation.
    Text you typed (titles, notes, data set and table names, your own legend entries) is never changed, even when it
    matches a word the app also writes."""
    tr = graph.get("_tr")
    if not isinstance(tr, dict) or not tr:
        return
    own = set()

    def mine(v):
        if isinstance(v, str):
            own.add(v.strip())
        elif isinstance(v, dict):
            for k, x in v.items():
                if k != "_tr":
                    mine(x)
        elif isinstance(v, list):
            for x in v:
                mine(x)
    mine(graph)
    mine([table.get("xTitle"), [s.get("title") for s in table.get("sets") or []], table.get("rowTitles"), table.get("name")])
    from matplotlib.text import Text
    for t in fig.findobj(Text):
        s = t.get_text()
        k = s.strip()
        if k and k in tr and k not in own and isinstance(tr[k], str):
            t.set_text(s.replace(k, tr[k]))


def texts(ax, graph):
    """0.4.13 (#55): the title's and the axis titles' own sizes, and the angle of the X axis labels: as chosen, or
    (automatic) tilted to 30° only when names such as group names would overlap their neighbours."""
    fig = ax.figure
    title, axt = float(graph.get("titleSize") or 0), float(graph.get("axisTitleSize") or 0)
    for a in fig.axes:
        if title > 0 and a.get_title():
            a.title.set_fontsize(title)
        if axt > 0:
            a.xaxis.label.set_fontsize(axt); a.yaxis.label.set_fontsize(axt)
    # 0.4.14 (#56): a subtitle under the title, and long titles wrapped to the plot's width (axis titles to its height)
    sub = (graph.get("subtitle") or "").strip() if graph.get("showTitle", True) else ""
    if sub:
        holder = next((a for a in fig.axes if a.get_title()), None) or max(fig.axes, key=lambda a: a.get_position().y1)
        size = holder.title.get_fontsize() if holder.get_title() else float(graph.get("fontSize") or 10) * 1.15
        sz = max(5.0, size * 0.78)
        if holder.get_title():
            holder.set_title(holder.get_title(), fontweight="bold", fontsize=size, pad=6 + sz * 1.35)
        from matplotlib.transforms import offset_copy
        put = getattr(holder, "text2D", holder.text)  # 0.4.79 (#99): 3D axes' own text() wants x, y and z
        st_ = put(0.5, 1.0, sub, transform=offset_copy(holder.transAxes, fig=fig, y=4, units="points"), ha="center", va="bottom", fontsize=sz, color="#3B4859")
        st_.datum_subtitle = True
    try:
        r = fig.get_figure(root=True).canvas.get_renderer() if hasattr(fig, "get_figure") else fig.canvas.get_renderer()
    except Exception:
        return
    fb = fig.bbox
    heads = []  # (title or subtitle, its text, its axes): centred over the plot, so they may need a second look
    from matplotlib.transforms import Bbox
    centred = getattr(fig, "_centred", [])

    def span(a, which):
        """0.4.79 (#94): a broken axis' titles (and the graph's over an X break) are centred on both parts: as wide."""
        return next((Bbox.union([x.bbox, o.bbox]) for x, o, w in centred if a in (x, o) and w in which), a.bbox)  # reversed: either part

    def sub_pad():
        """0.4.79 (#97): the title sits above the subtitle, however many lines that has."""
        if sub and holder.get_title():
            st = next((x for x in holder.texts if getattr(x, "datum_subtitle", False)), None)
            n = st.get_text().count("\n") + 1 if st is not None else 1
            holder._set_title_offset_trans(6 + sz * 1.35 * n)
    sub_pad()
    mids = {}  # where each title will be centred (on both parts of a broken X axis)
    for a in fig.axes:
        ab = span(a, ("title", "x"))
        mid = (ab.x0 + ab.x1) / 2
        room = 2 * min(mid - fb.x0, fb.x1 - mid) * 0.92  # a title is centred over the plot: as wide as fits both ways, with a margin
        for t, width in [(a.title, room), (a.xaxis.label, span(a, ("x",)).width), (a.yaxis.label, span(a, ("y",)).height)] + [(x, room) for x in a.texts if sub and x.get_text() == sub]:
            if t is a.title or t in a.texts:
                heads.append((t, t.get_text(), room)); mids[id(t)] = a
            wrap_to(t, width, r)
    sub_pad()
    # The final layout moves the plot (to make room for the axis titles), so a long title can still stick out: lay out
    # once, and wrap narrower by what sticks out (only graphs with a long title pay for this). 0.4.37 (#75): also a
    # title that fitted on one line at first (it was never looked at again, and ran off the edge on narrow graphs).
    def near(t, room):
        return any(text_width(r, line, t.get_fontproperties()) > 0.6 * room for line in t.get_text().split("\n") if line)
    for _ in range(3):
        if not any("\n" in t.get_text() or near(t, room) for t, _, room in heads):
            break
        root = fig.get_figure(root=True) if hasattr(fig, "get_figure") else fig
        root.canvas.draw()
        def over(t):
            e = t.get_window_extent(r)
            b = span(mids[id(t)], ("title",)) if id(t) in mids else e
            d = (b.x0 + b.x1) / 2 - (e.x0 + e.x1) / 2  # 0.4.79 (#94): as it will be drawn (on both parts of an X break)
            return max(0.0, fb.x0 + 3 - (e.x0 + d), (e.x1 + d) - (fb.x1 - 3))
        out = [(t, text, room, over(t)) for t, text, room in heads if t.get_text()]
        if not any(o > 0 for *_, o in out):
            break
        heads = []
        for t, text, room, o in out:
            room = room - 2 * o - 8 if o > 0 else room
            t.set_text(text); wrap_to(t, room, r)
            heads.append((t, text, room))
        sub_pad()
    labels = [t for t in ax.get_xticklabels() if t.get_text()]
    angle = graph.get("xAngle") or ""
    if angle == "":
        def number(s):
            try:
                float(s.replace("\u2212", "-").replace(",", ""))
                return True
            except ValueError:
                return False
        if len(labels) < 2 or all(number(t.get_text()) for t in labels) or any(t.get_rotation() for t in labels):
            return
        try:
            r = fig.get_figure(root=True).canvas.get_renderer() if hasattr(fig, "get_figure") else fig.canvas.get_renderer()
            boxes = sorted((t.get_window_extent(r) for t in labels), key=lambda b: b.x0)
        except Exception:
            return
        if not any(a.x1 + 2 > b.x0 for a, b in zip(boxes, boxes[1:])):
            return
        angle = "30"
    deg = int(angle)
    for t in labels:
        t.set_rotation(deg)
        t.set_ha("center" if deg in (0, 90) else "right")
        t.set_rotation_mode("anchor" if deg not in (0, 90) else "default")


def legend_for(lg, n):
    """0.4.37 (#74): a legend when there are two data sets or more, or for one when "Show with one data set" is on."""
    return lg.get("show", True) and (n > 1 or (n == 1 and bool(lg.get("single"))))


def text_width(r, s, fp):
    """A line's width as drawn: 0.4.79 (#94) equations ($…$) measured as typeset, not as their commands."""
    math = s.count("$") >= 2 and s.count("$") % 2 == 0
    try:
        return r.get_text_width_height_descent(s, fp, ismath=math)[0]
    except Exception:
        return r.get_text_width_height_descent(s, fp, ismath=False)[0]


def wrap_to(t, room, r):
    """Wrap a title onto more lines when it is wider than `room` (display pixels), measuring each line; words stay
    whole, and so do equations (0.4.79, #94: an equation's spaces are not places to break)."""
    s = t.get_text()
    if not s or "\n" in s or room <= 0:
        return
    fp = t.get_fontproperties()
    wide = lambda line: text_width(r, line, fp)
    if wide(s) <= room:
        return
    words = []
    for w in s.split():
        if words and words[-1].count("$") % 2:  # inside an equation: keep with it
            words[-1] += " " + w
        else:
            words.append(w)
    lines, cur = [], ""
    for w in words:
        if cur and wide(cur + " " + w) > room:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    t.set_text("\n".join(lines))


BIG = 5000  # points in a data set from which drawing is thinned (D17)


def thin(xs, ys, n=2000):
    """At most 2n points that draw the same line on screen: the lowest and highest of each of n stretches, in order."""
    x, y = np.asarray(xs, float), np.asarray(ys, float)
    if len(x) <= 2 * n:
        return x, y
    keep = []
    for part in np.array_split(np.arange(len(x)), n):
        seg = y[part]
        if np.isfinite(seg).any():
            keep += sorted({part[int(np.nanargmin(seg))], part[int(np.nanargmax(seg))]})
    keep = np.array(sorted(set([0, len(x) - 1] + keep)))
    return x[keep], y[keep]


def break_shares(a, short_first):
    """0.3.20 (#34): the axis shares of the two panels of a broken axis. `breakRatio` is the share of the main part
    (below the gap on Y, before it on X), 0.1–0.9; by default 2.2 : 1 as before."""
    r = a.get("breakRatio")
    r = min(0.9, max(0.1, float(r))) if isinstance(r, (int, float)) else 2.2 / 3.2
    return [1 - r, r] if short_first else [r, 1 - r]


def break_ticks(other, a, axis):
    """Major ticks of the panel beyond the gap (`breakStep`; the main panel follows the axis' own step)."""
    st = a.get("breakStep")
    lo, hi = other.get_ylim() if axis == "yaxis" else other.get_xlim()
    if isinstance(st, (int, float)) and st > 0 and abs(hi - lo) / st <= 200:  # never thousands of ticks
        getattr(other, axis).set_major_locator(MultipleLocator(st))


class Both(BboxBase):
    """The box around two panels of a broken axis, following them when the layout moves them."""
    def __init__(self, a, b):
        super().__init__()
        self.a, self.b = a, b
        self.set_children(a.bbox, b.bbox)

    def get_points(self):
        self._invalid = 0  # fresh now: later moves of the panels pass the change on to what follows this box
        return Bbox.union([self.a.bbox, self.b.bbox]).get_points()


def centre_title(ax, other, which):
    """0.4.72 (#82): the axis title of a broken axis centred on both panels and the gap, not on one panel; 0.4.76 (#88)
    with `which` "title", the graph's title and subtitle too. Only noted here: `finish_centred` does it when the
    graph is done."""
    fig = ax.figure
    fig._centred = getattr(fig, "_centred", []) + [(ax, other, which)]


def finish_centred(fig):
    """0.4.76 (#85, #88): the layout keeps an invisible, narrow stand-in of each centred title where matplotlib puts it
    (as tall as the title, so the room is right), and the title itself is drawn centred on both panels, outside the
    layout. In 0.4.72 the title itself was moved: the layout still counted it with the first panel and gave that
    panel the room, squeezing the other one."""
    from matplotlib.transforms import BboxTransformTo, blended_transform_factory
    for ax, other, which in getattr(fig, "_centred", []):
        span = BboxTransformTo(Both(ax, other))
        labs = [ax.title] if which == "title" else [(ax.xaxis if which == "x" else ax.yaxis).label]
        for lab in labs:
            text = lab.get_text()
            if not text:
                continue
            t = ax.annotate(text, (0.5, 0.5), xycoords=(lab, span) if which == "y" else (span, lab), ha="center", va="center", fontproperties=lab.get_fontproperties(),
                            color=lab.get_color(), rotation=lab.get_rotation(), annotation_clip=False)
            t.set_in_layout(False)
            t.datum_centred = True
            lab.set_text("\n".join("Ig" for _ in text.split("\n")))
            lab.set_alpha(0)
        if which == "title":
            for s in [x for x in ax.texts if getattr(x, "datum_subtitle", False)]:
                s.set_transform(blended_transform_factory(span, s.get_transform())); s.set_x(0.5)
                s.set_in_layout(False)


def break_marks(far, ax, which, gs):
    """The two slanted marks of an axis break, in the axis line's width and colour (0.4.76, #87); the two panels are
    noted (`far` beyond the gap, `ax` before it) so a reversed axis can swap them (#86)."""
    w, col = matplotlib.rcParams["axes.linewidth"], matplotlib.rcParams["axes.edgecolor"]
    d = dict(marker=[(-1, -0.6), (1, 0.6)] if which == "y" else [(-0.6, -1), (0.6, 1)], markersize=6 + w, linestyle="none", color=col, mec=col, mew=w, clip_on=False)
    for a_, xy in ((far, (0, 0)), (ax, (0, 1) if which == "y" else (1, 0))):
        ln, = a_.plot([xy[0]], [xy[1]], transform=a_.transAxes, **d)
        ln.datum_breakmark = True
    ax.figure._broken = (ax, far, which, gs)


def both_panels_legend(fig, top, ax, leg, graph):
    """0.4.2 (#41): the legend of a graph with a Y axis break, placed against both panels together (Top left is the top
    left of the whole graph), not against the lower panel alone."""
    from matplotlib.transforms import IdentityTransform

    h, labels = leg.legend_handles, [t.get_text() for t in leg.get_texts()]
    leg.remove()
    lg = graph.get("legend") or {}
    if lg.get("loc") == "outside":
        return top.legend(h, labels, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0)
    leg = top.legend(h, labels, loc=LEGEND.get(lg.get("loc", "best"), "best"), bbox_to_anchor=Both(top, ax), bbox_transform=IdentityTransform(), frameon=False)
    leg.set_in_layout(False)  # inside the graph: it must not push the panels apart
    return leg


def with_break(fig, ax, graph, frame, size, draw):
    """`draw(ax)` with a break in the Y axis when one is set: the graph drawn twice, a short panel above
    the gap and a tall one below (column, grouped and nested graphs; XY graphs have their own)."""
    ya = graph.get("y") or {}
    bf, bt = ya.get("breakFrom"), ya.get("breakTo")
    if bf is None or bt is None or bt <= bf or ya.get("scale") == "log" or graph.get("column") in ("heatmap", "percent"):
        return draw(ax)
    fig.clear()
    gs = fig.add_gridspec(2, 1, height_ratios=break_shares(ya, True), hspace=0.04)
    top = fig.add_subplot(gs[0])
    ax = fig.add_subplot(gs[1], sharex=top)
    for a_ in (top, ax):
        a_.patch.set_alpha(0)
        for side in ("top", "right"):
            a_.spines[side].set_visible(frame)
    draw(top)
    fig, ax, leg, points = draw(ax)
    if top.get_legend():
        top.get_legend().remove()
    if leg is not None:
        leg = both_panels_legend(fig, top, ax, leg, graph)
    ax.set_title("")
    lo = ax.get_ylim()[0]
    ax.set_ylim(lo, bf)
    top.set_ylim(bt, max(top.get_ylim()[1], bt + (bf - lo) * 0.2))
    break_ticks(top, ya, "yaxis")
    top.set_xlabel(""); top.set_ylabel("")
    centre_title(ax, top, "y")
    top.spines["bottom"].set_visible(False); ax.spines["top"].set_visible(False)
    # 0.4.58 (tester): no ticks on the hidden sides inside the gap; the frame keeps its outer top and right ticks
    top.tick_params(axis="x", which="both", bottom=False, labelbottom=False, top=frame and matplotlib.rcParams["xtick.top"])
    ax.tick_params(axis="x", which="both", top=False)
    break_marks(top, ax, "y", gs)
    ax._datum_break = top._datum_break = ("y", ax, top)  # 0.6.4: notes on column graphs cross the parts too (as #106)
    return fig, ax, leg, points


UNDER = {"n": "n", "mean": "Mean", "sd": "SD", "sem": "SEM", "median": "Median", "ci": "95 % CI"}


def under_table(ax, data, rows, size, decimals=None):
    """0.5.9 (B53): a small table under a column graph, a column under each group: n, mean, SD, SEM, median or the
    95 % CI of the mean (`rows`, comma-separated), its row names at the left. 0.6.30 (#138): with `decimals`; on a
    horizontal graph (a Turn) the table stands beside the bars instead, a row beside each group, its names on top."""
    from scipy import stats as sst
    from matplotlib.transforms import blended_transform_factory
    side = isinstance(ax, Turn)
    real = ax._ax if side else ax
    tr = blended_transform_factory(real.transAxes, real.transData) if side else blended_transform_factory(ax.transData, ax.transAxes)
    fs = size * 0.8
    d = int(decimals) if isinstance(decimals, (int, float)) and 0 <= decimals <= 6 else None
    fmt = lambda x: (f"{x:.{d}f}" if d is not None else f"{x:.3g}").replace("-", "−") if math.isfinite(x) else ""
    for j, row in enumerate(r for r in str(rows).split(",") if r in UNDER):
        if side:  # a column per statistic to the right of the plot
            dx = size * 1.2 + j * fs * 5.2
            real.annotate(UNDER[row], (1, len(data) - 0.5), xycoords=tr, xytext=(dx, 2), textcoords="offset points", ha="center", va="bottom", fontsize=fs, color="#333333", annotation_clip=False)
        else:
            dy = -(size * 2.4 + j * fs * 1.45)
            ax.annotate(UNDER[row], (-0.6, 0), xycoords=tr, xytext=(-4, dy), textcoords="offset points", ha="right", va="top", fontsize=fs, color="#333333", annotation_clip=False)
        for i, (k, v, n, m, sd) in enumerate(data):
            sem = sd / math.sqrt(n) if n > 1 else float("nan")
            h = float(sst.t.ppf(0.975, n - 1)) * sem if n > 1 else float("nan")
            text = {"n": str(n), "mean": fmt(m), "sd": fmt(sd), "sem": fmt(sem), "median": fmt(float(np.median(v))) if v is not None and len(v) else "",
                    "ci": f"{fmt(m - h)} to {fmt(m + h)}" if math.isfinite(h) else ""}[row]
            if side:
                real.annotate(text, (1, i), xycoords=tr, xytext=(dx, 0), textcoords="offset points", ha="center", va="center", fontsize=fs, color="#333333", annotation_clip=False)
            else:
                ax.annotate(text, (i, 0), xycoords=tr, xytext=(0, dy), textcoords="offset points", ha="center", va="top", fontsize=fs, color="#333333", annotation_clip=False)


def lsz(look, default):
    """0.6.32 (#139, #140): a label size of its own (`labelSize`, pt), else the default."""
    v = look.get("labelSize")
    return float(v) if isinstance(v, (int, float)) and 2 <= v <= 60 else default


def bar_label(ax, x, top, m, n, graph, size):
    """0.4.41 (D39): a bar's value written just past its end (above it; beside it when horizontal): the mean, n, or both.
    0.6.30 (#138), from `plot`: `labelPlace` "" past the end, "inside" (the bar's middle) or "base"; `decimals`;
    `labelSize` (pt)."""
    how = graph.get("barLabels") or ""
    if how not in ("mean", "n", "meann") or not math.isfinite(m):
        return
    look = graph.get("plot") or {}
    d = look.get("decimals")
    v = f"{m:.{int(d)}f}" if isinstance(d, (int, float)) and 0 <= d <= 6 else f"{m:.3g}"
    text = v.replace("-", "−") if how == "mean" else f"n = {n}" if how == "n" else f"{v} (n = {n})".replace("-", "−")
    fs = float(look["labelSize"]) if isinstance(look.get("labelSize"), (int, float)) and look["labelSize"] > 0 else size * 0.8
    place = look.get("labelPlace") or ""
    if place == "inside":
        ax.annotate(text, (x, m / 2), xytext=(0, 0), textcoords="offset points", ha="center", va="center", fontsize=fs, color="#FFFFFF", zorder=5)
    elif place == "base":
        ax.annotate(text, (x, 0), xytext=(0, 2.5 if m >= 0 else -2.5), textcoords="offset points", ha="center", va="bottom" if m >= 0 else "top", fontsize=fs, color="#FFFFFF", zorder=5)
    else:
        ax.annotate(text, (x, top), xytext=(0, 2.5), textcoords="offset points", ha="center", va="bottom", fontsize=fs, color="#333333", zorder=5)


class Turn:
    """0.4.41 (D38): a plot turned sideways for horizontal bars. Column and grouped graphs draw as usual (groups along
    X, values up Y) and this stand-in swaps X and Y in each call, so bars, dots, boxes, violins, error bars and
    brackets all come out horizontal; everything else goes to the real axes."""

    SWAP = {"ha": {"center": "center", "left": "center", "right": "center"}, "va": {"bottom": "left", "top": "right", "center": "center", "baseline": "left"}}

    def __init__(self, ax):
        self._ax = ax

    def __getattr__(self, n):
        return getattr(self._ax, n)

    # drawing
    def bar(self, x, height, width=0.8, bottom=None, **kw):
        return self._ax.barh(x, height, height=width, left=bottom, **kw)

    def errorbar(self, x, y, yerr=None, xerr=None, **kw):
        return self._ax.errorbar(y, x, xerr=yerr, yerr=xerr, **kw)

    def plot(self, *a, **kw):
        if len(a) >= 2 and not isinstance(a[1], str):
            a = (a[1], a[0], *a[2:])
        return self._ax.plot(*a, **kw)

    def vlines(self, x, ymin, ymax, **kw):
        return self._ax.hlines(x, ymin, ymax, **kw)

    def hlines(self, y, xmin, xmax, **kw):
        return self._ax.vlines(y, xmin, xmax, **kw)

    def axhline(self, y=0, **kw):
        return self._ax.axvline(y, **kw)

    def axvline(self, x=0, **kw):
        return self._ax.axhline(x, **kw)

    def fill_between(self, x, y1, y2=0, **kw):
        return self._ax.fill_betweenx(x, y1, y2, **kw)

    def violinplot(self, data, positions=None, **kw):
        return self._ax.violinplot(data, positions, orientation="horizontal", **kw)

    def bxp(self, stats, positions=None, **kw):
        return self._ax.bxp(stats, positions, orientation="horizontal", **kw)

    def annotate(self, s, xy, xytext=None, **kw):
        ha, va = kw.pop("ha", "center"), kw.pop("va", "bottom")
        kw["va"] = "center" if ha == "center" else "bottom" if ha == "left" else "top"
        kw["ha"] = {"bottom": "left", "top": "right", "center": "center", "baseline": "left"}.get(va, "left")
        return self._ax.annotate(s, (xy[1], xy[0]), xytext=(xytext[1], xytext[0]) if xytext else None, **kw)

    def text(self, x, y, s, **kw):
        if "transform" not in kw:
            x, y = y, x
            ha, va = kw.pop("ha", "left"), kw.pop("va", "baseline")
            kw["va"] = "center" if ha == "center" else "bottom" if ha == "left" else "top"
            kw["ha"] = {"bottom": "left", "top": "right", "center": "center", "baseline": "left"}.get(va, "left")
        return self._ax.text(x, y, s, **kw)

    # axes
    def set_xticks(self, *a, **kw):
        return self._ax.set_yticks(*a, **kw)

    def set_yticks(self, *a, **kw):
        return self._ax.set_xticks(*a, **kw)

    def set_xlim(self, *a, **kw):
        return self._ax.set_ylim(*a, **{{"left": "bottom", "right": "top"}.get(k, k): v for k, v in kw.items()})

    def set_ylim(self, *a, **kw):
        return self._ax.set_xlim(*a, **{{"bottom": "left", "top": "right"}.get(k, k): v for k, v in kw.items()})

    def get_xlim(self):
        return self._ax.get_ylim()

    def get_ylim(self):
        return self._ax.get_xlim()

    def set_xlabel(self, *a, **kw):
        return self._ax.set_ylabel(*a, **kw)

    def set_ylabel(self, *a, **kw):
        return self._ax.set_xlabel(*a, **kw)

    def set_xscale(self, *a, **kw):
        return self._ax.set_yscale(*a, **kw)

    def set_yscale(self, *a, **kw):
        return self._ax.set_xscale(*a, **kw)

    def invert_xaxis(self):
        return self._ax.invert_yaxis()

    def invert_yaxis(self):
        return self._ax.invert_xaxis()

    def tick_params(self, axis="both", **kw):
        return self._ax.tick_params(axis={"x": "y", "y": "x"}.get(axis, axis), **kw)

    def grid(self, *a, axis="both", **kw):
        return self._ax.grid(*a, axis={"x": "y", "y": "x"}.get(axis, axis), **kw)

    @property
    def xaxis(self):
        return self._ax.yaxis

    @property
    def yaxis(self):
        return self._ax.xaxis

    @property
    def bbox(self):
        b = self._ax.bbox
        return type("B", (), {"width": b.height, "height": b.width})()


TURNABLE = {"column": ("scatter", "bars", "box", "violin", "mean", "paired", ""), "grouped": ("bars", "scatter", "box", "violin", "stacked", "percent", ""), "contingency": ("bars", "scatter", "box", "violin", "stacked", "percent", "")}


def turned(graph, table):
    """Should this graph be drawn sideways? (Horizontal ticked, a column or grouped graph that can turn, no axis break.)"""
    y = graph.get("y") or {}
    return bool(graph.get("horizontal")) and (graph.get("column") or "") in TURNABLE.get(table.get("kind"), ()) and not (y.get("breakFrom") is not None and y.get("breakTo") is not None)


def turn_back(fig, ax, points):
    """After drawing sideways: the first group at the top, and the positions the window hovers over swapped too."""
    ax.invert_yaxis()
    fig.datum_turned = True
    for p in points:
        if p:
            x, y = p[1], (p[6] if len(p) > 6 else p[2])
            p[1] = y
            if len(p) > 6:
                p[6] = x
            else:
                p += [None] * (6 - len(p)) + [x]
    for d in getattr(fig, "datum_dots", []):
        d[1], d[2] = d[2], d[1]


# 0.6.21 (#137): the roles of a graph of many variables, in order: Variables at the top of Format Graph › Plot picks
# which variable takes each (`roles`: a data set's lasting number, 0 the next one in the graph's order); a colour role
# may also take the row titles (groups) or nothing.
ROLES = {"bubble": ["x", "y", "size", "colour"], "scatter3d": ["x", "y", "z", "colour"], "line3d": ["x", "y", "z", "colour"],
         "trisurf": ["x", "y"], "ternary": ["top", "left", "right", "colour"], "vector": ["x", "y", "u", "v"], "windrose": ["direction", "speed"],
         "marginal": ["x", "y"], "density2d": ["x", "y"], "param3d": ["u", "v", "x", "y", "z"]}
ROWS, NONE = -1, -2  # a colour role given to the row titles, or to nothing
OWN_DRAWN = ("ternary", "bubble", "scatter3d", "vector", "trisurf", "line3d", "clustermap", "corrplot", "parallel", "windrose", "matrix",
             "marginal", "density2d", "venn", "taylor", "param3d")  # graphs of many variables drawn their own way (not X against Y)


def role_view(table, graph):
    """0.6.21 (#136, #137): a table of many variables as this graph uses it: the variables its roles name, in role
    order, then the others in the graph's order (`order`), hidden ones (a data set's `show` false) left out. Each data
    set keeps its colour and symbol. Returns (table, graph, sets: new → old data set, cols: new → old grid column);
    the maps are None when nothing moves."""
    sets, st = table.get("sets") or [], graph.get("sets") or []
    roles = [r if isinstance(r, int) else 0 for r in (graph.get("roles") or [])][:len(ROLES.get(graph.get("column"), []))]
    hidden = {k for k in range(len(sets)) if k < len(st) and isinstance(st[k], dict) and st[k].get("show") is False}
    uid = {s.get("uid"): k for k, s in enumerate(sets) if s.get("uid")}
    named = {uid[r] for r in roles if r in uid}
    rest = iter([k for k in ordered(graph, list(range(len(sets)))) if k not in named and k not in hidden])
    keep, colour = [], None
    slots = ROLES.get(graph.get("column"), [])
    for i, r in enumerate(roles):
        if r in (ROWS, NONE):
            colour = "rows" if r == ROWS else "none"
        else:
            if slots[i] == "colour" and r in uid:  # 0.6.34 (#142): a variable chosen for the colour (ternary needs it said)
                colour = "var"
            k = uid[r] if r in uid else next(rest, None)
            if k is not None and k not in keep:
                keep.append(k)
    keep += list(rest)
    if keep == list(range(len(sets))) and colour is None:
        return table, graph, None, None
    spans = stats.set_columns(table)
    cols, colmap = [table["cols"][0]], [0]
    for k in keep:
        c0, w = spans[k]
        cols += table["cols"][c0:c0 + w]
        colmap += list(range(c0, c0 + w))
    back = {old: new for new, old in enumerate(colmap)}
    t2 = dict(table, sets=[sets[k] for k in keep], cols=cols, excluded=[[r, back[c]] for r, c in table.get("excluded", []) if c in back])
    cl, sg = palette(graph, len(sets)), styled(graph)
    cl = cl[-1:] + cl[:-1]  # on X and Y (`xy_view`) the first Y variable takes the first colour
    xy = graph.get("column") not in OWN_DRAWN

    def look(k):  # on X and Y each data set keeps its colour and symbol wherever it now stands; elsewhere only one you chose
        s, o = st[k] if k < len(st) and isinstance(st[k], dict) else {}, style_of(sg, k, cl)
        return dict(s, show=True, _own=bool(s.get("color")), **({"color": o["color"], "fill": o["fill"], "edge": o["edge"], "symbol": o["symbol"]} if xy else {}))
    g2 = dict(graph, sets=[look(k) for k in keep], order=[], roles=[], _colourBy=colour)
    return t2, g2, keep, colmap


def build(table, graph, overlays=(), fig=None):
    if table.get("kind") == "multi":  # 0.6.21 (#136, #137): the variables as this graph uses them
        table, graph, setmap, colmap = role_view(table, graph)
        out = _build(table, graph, overlays, fig)
        if setmap:
            out[0]._view = (setmap, colmap)
        return out
    return _build(table, graph, overlays, fig)


def _build(table, graph, overlays=(), fig=None):
    size = float(graph.get("fontSize") or 10)
    frame = graph.get("style") == "frame"
    if fig is None:
        fig = Figure(figsize=(max(20, graph.get("width") or 80) * MM, max(20, graph.get("height") or 60) * MM), dpi=72, layout="constrained")
        FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    if not frame:
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    if table.get("kind") == "sheet":  # a worksheet: its X column on X, Y columns (with their error columns) as data sets
        from .sheet import sheet_view
        table, sets = sheet_view(table), list(graph.get("sets") or [])
        sets += [{}] * (len(table["sets"]) - len(sets))
        ys = [k for k in range(len(sets)) if k not in table["hidden"]]
        cols = palette(graph, max(len(ys), 1))
        graph = dict(graph, sets=[dict(s, show=False) if k in table["hidden"] else dict(s, color=s.get("color") or cols[ys.index(k) % len(cols)], symbol=s.get("symbol") or SYMBOL_ORDER[ys.index(k) % 8]) for k, s in enumerate(sets)])
    kind = graph.get("column")
    if table.get("kind") == "multi" and kind in ("ternary", "bubble", "scatter3d", "vector", "trisurf", "line3d"):  # D19, D20, D46: the variables themselves
        from . import special
        cols = palette(graph, len(table["sets"]))
        draw = {"ternary": special.ternary_figure, "bubble": special.bubble_figure, "scatter3d": special.scatter3d_figure, "vector": special.vector_figure, "trisurf": special.trisurf_figure, "line3d": special.line3d_figure}[kind]
        return draw(fig, ax, table, graph, cols, size)
    if table.get("kind") == "multi" and kind in ("clustermap", "corrplot", "parallel", "windrose"):  # 0.5.16 (D51)
        from . import multiplot
        return {"clustermap": multiplot.clustermap_figure, "corrplot": multiplot.corrplot_figure, "parallel": multiplot.parallel_figure, "windrose": multiplot.windrose_figure}[kind](fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if table.get("kind") == "multi" and kind in ("matrix", "marginal", "density2d"):  # 0.5.15 (D50)
        from . import distrib
        return {"matrix": distrib.matrix_figure_vars, "marginal": distrib.marginal_figure, "density2d": distrib.density2d_figure}[kind](fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if table.get("kind") == "column" and kind in ("raincloud", "ridgeline", "kde"):  # 0.5.15 (D50)
        from . import distrib
        return {"raincloud": distrib.raincloud_figure, "ridgeline": distrib.ridgeline_figure, "kde": distrib.kde_figure}[kind](fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if kind in ("venn", "taylor") and table.get("kind") in ("column", "multi"):  # 0.5.17 (D69)
        from . import diagrams
        return (diagrams.venn_figure if kind == "venn" else diagrams.taylor_figure)(fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if kind in ("ribbon3d", "wall3d") and table.get("kind") in ("xy", "sheet"):
        from . import diagrams
        tb = table
        if table.get("kind") == "sheet":
            from .sheet import sheet_view
            tb = sheet_view(table)
        return diagrams.ribbons_figure(fig, ax, tb, graph, palette(graph, len(tb["sets"])), size, walls=kind == "wall3d")
    if kind == "param3d" and table.get("kind") == "multi":
        from . import diagrams
        return diagrams.param3d_figure(fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if table.get("kind") in ("grouped", "contingency") and kind == "bars3d":  # D47
        from . import special
        return special.bars3d_figure(fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    if table.get("kind") in ("grouped", "contingency") and kind == "radar":
        from . import special
        return special.radar_figure(fig, ax, table, graph, palette(graph, len(table["sets"])), size)
    hidden_x = table.get("kind") == "multi"
    if hidden_x:  # many variables: the first one on X, the others on Y
        from .regress import xy_view
        table, sets = xy_view(table), list(graph.get("sets") or [])
        graph = dict(graph, sets=[dict(sets[0] if sets else {}, show=False), *sets[1:]])
    colors = palette(graph, len(table["sets"]))
    if hidden_x:
        colors = colors[-1:] + colors[:-1]  # the first Y variable takes the first colour
    if turned(graph, table):  # 0.4.41 (D38): horizontal bars
        draw = column_figure if table.get("kind") == "column" else grouped_figure
        fig, _, leg, points = draw(fig, Turn(ax), table, graph, overlays, colors, size)
        turn_back(fig, ax, points)
        return fig, ax, leg, points
    if table.get("kind") == "column" and kind == "estimation":  # 0.4.43 (D43)
        return estimation_figure(fig, ax, table, graph, colors, size)
    if table.get("kind") == "column":
        return with_break(fig, ax, graph, frame, size, lambda a: column_figure(fig, a, table, graph, overlays, colors, size))
    if table.get("kind") == "matrix":
        return matrix_figure(fig, ax, table, graph, overlays, size)
    if table.get("kind") == "parts":
        return parts_figure(fig, ax, table, graph, size)
    if table.get("kind") == "nested":
        return with_break(fig, ax, graph, frame, size, lambda a: nested_figure(fig, a, table, graph, colors, size))
    if table.get("kind") == "survival":
        return survival_figure(fig, ax, table, graph, colors, size)
    if table.get("kind") in ("grouped", "contingency"):
        return with_break(fig, ax, graph, frame, size, lambda a: grouped_figure(fig, a, table, graph, overlays, colors, size))
    summary = stats.summarize(table)
    if graph.get("polar"):
        return polar_figure(fig, ax, table, graph, colors, size, summary)
    if kind == "waterfall" and not hidden_x:
        from .special import waterfall_figure
        return waterfall_figure(fig, ax, table, graph, colors, size, summary)
    err, each, conn = graph.get("error", "sd"), graph.get("points") == "each", graph.get("line", False)
    direction = graph.get("errorDir", "both")
    extra = {k: int(x.get("axis")) for k, x in enumerate(graph.get("sets") or []) if x.get("axis") in (3, 4)}  # 0.5.16 (D51): a third and a fourth Y axis
    right = {k for k, x in enumerate(graph.get("sets") or []) if x.get("right") and k not in extra}
    ya = graph.get("y") or {}
    bf, bt = ya.get("breakFrom"), ya.get("breakTo")
    broken = bf is not None and bt is not None and bt > bf and ya.get("scale") != "log" and not extra  # 0.5.20 (#100): a right Y axis keeps the break

    look = graph.get("plot") or {}  # 0.6.27 (#141): line shape, fill under the curves, symbols every nth point, error bar width
    shape = look.get("shape") if look.get("shape") in ("steps", "smooth") else ""

    def plot_sets(ax, which=None):
        """Draws the data sets (all, or only those on the left or right Y axis) into `ax`."""
        points, drawn = [], {}
        for k, (s, pts) in enumerate(zip(table["sets"], summary)):
            st = style_of(graph, k, colors)
            if not st["show"] or not pts or (which == "left" and k in right) or (which == "right" and k not in right):
                continue
            if (k in extra) != (which in ("y3", "y4")) or (which in ("y3", "y4") and extra[k] != int(which[1])):
                continue
            xs, ys = [p["x"] for p in pts], [centre_of(p, err) for p in pts]
            mk, col = SYMBOLS.get(st["symbol"], "o"), st["color"]
            drawn[k] = (xs, ys, col)
            face = (st["face"] or col) if st["filled"] else "none"  # 0.5.19 (#108): its own face colour; unfilled = see-through
            line = st["line"] if st["line"] is not None else conn
            label = (s.get("title") or f"Data set {chr(65 + k)}") + (" (right axis)" if which == "right" else "")
            big = len(pts) > BIG
            if big:  # large data (D17): the line keeps its shape on screen, dense markers become a picture inside the vector file
                tx, ty = thin(xs, ys)
                if line or not mk:
                    ax.plot(tx, ty, color=col, linewidth=st["width"], label=label if not mk else None, zorder=2)
                if mk:
                    ex = [p["x"] for p in pts for _ in p["values"]] if each else xs
                    ey = [v for p in pts for v in p["values"]] if each else ys
                    ax.plot(ex, ey, linestyle="none", marker=mk, markersize=max(1.0, st["size"] * 0.35), markerfacecolor=col, markeredgewidth=0, color=col, label=label, rasterized=True, zorder=3)
            elif each:
                ex = [p["x"] for p in pts for _ in p["values"]]
                ey = [v for p in pts for v in p["values"]]
                mark_dots(ax, k, ex, ey, [[p.get("row"), None] for p in pts for _ in p["values"]])
                ax.plot(ex, ey, linestyle="none", marker=mk or "o", markersize=st["size"], markerfacecolor=face, markeredgecolor=st["medge"] or col, color=col, label=label, zorder=3)
                if line:
                    ax.plot(*(smooth_line(xs, ys) if shape == "smooth" else (xs, ys)), color=col, linewidth=st["width"], linestyle=st["dash"], drawstyle="steps-mid" if shape == "steps" else "default", zorder=2)
            else:
                yerr = None
                if err != "none":
                    lo, hi = zip(*(error_of(p, err) for p in pts))
                    yerr = [[0 if direction == "up" else v for v in lo], [0 if direction == "down" else v for v in hi]]
                if yerr is not None and graph.get("errorBand"):  # 0.4.42 (D41): the error as a shaded band
                    ax.fill_between(xs, np.asarray(ys) - np.asarray(yerr[0]), np.asarray(ys) + np.asarray(yerr[1]), color=st["err"] or col, alpha=0.2, linewidth=0, zorder=1)
                    yerr = None
                # 0.6.27 (#141): the line's style and shape (straight, steps, smooth), a symbol every nth point, the error bars' width
                own_line = line and shape == "smooth"
                if own_line:
                    ax.plot(*smooth_line(xs, ys), color=col, linewidth=st["width"], linestyle=st["dash"], zorder=2.9)
                ew = float(look["errWidth"]) if isinstance(look.get("errWidth"), (int, float)) and look["errWidth"] > 0 else 1.0
                c = ax.errorbar(xs, ys, yerr=yerr, linestyle=st["dash"] if line and not own_line else "none", drawstyle="steps-mid" if shape == "steps" else "default", linewidth=st["width"], marker=mk or None, markersize=st["size"],
                                markerfacecolor=face, markeredgecolor=st["medge"] or col, color=col, ecolor=st["err"] or col, elinewidth=ew, capsize=graph.get("cap", 3), capthick=ew, label=label, zorder=3)
                if isinstance(look.get("every"), (int, float)) and look["every"] > 1:
                    c[0].set_markevery(int(look["every"]))
            if look.get("fillUnder") and not big:  # the area between each curve and zero
                fx, fy = smooth_line(xs, ys) if shape == "smooth" and line else (np.asarray(xs, float), np.asarray(ys, float))
                ax.fill_between(fx, 0, fy, step="mid" if shape == "steps" else None, color=col, alpha=0.15, linewidth=0, zorder=1)
            points += [[k, p["x"], centre_of(p, err), p["n"], p["sd"], p["sem"]] for p in (pts[::len(pts) // 2000 + 1] if big else pts)]  # hover: a sample of a big set
        fill_between_sets(ax, drawn, look)
        return points

    lg = graph.get("legend") or {}
    nsets = len([1 for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"] and summary[k]])
    def legend(ax, handles=None):
        if not legend_for(lg, nsets):
            return None
        h, l_ = handles or ax.get_legend_handles_labels()
        # 0.5.19 (#105): on a broken axis the legend sits in the whole plot (every part), not in one part, and stays
        # out of the layout, so it never widens the gap
        where = matplotlib.transforms.BboxTransformTo(Span(span_of(ax))) if span_of(ax) else ax.transAxes
        if lg.get("loc") == "outside":
            L = ax.legend(h, l_, loc="upper left", bbox_to_anchor=(1.02, 1), bbox_transform=where, frameon=False, borderaxespad=0)
        else:
            L = ax.legend(h, l_, loc=LEGEND.get(lg.get("loc", "best"), "best"), frameon=False, **({"bbox_to_anchor": (0, 0, 1, 1), "bbox_transform": where} if span_of(ax) else {}))
            if span_of(ax):
                L.set_in_layout(False)
        return L

    if broken:
        # An axis break: the same data in a short top panel (above the gap) and a tall bottom one (below it).
        fig.clear()
        gs = fig.add_gridspec(2, 1, height_ratios=break_shares(ya, True), hspace=0.04)
        top = fig.add_subplot(gs[0])
        ax = fig.add_subplot(gs[1], sharex=top)
        for a_ in (top, ax):
            a_.patch.set_alpha(0)
            for side in ("top", "right"):
                a_.spines[side].set_visible(frame)
        points = plot_sets(ax, "left" if right else None)
        plot_sets(top, "left" if right else None)
        axes(ax, table, graph, points)
        axes(top, table, graph, points)
        lo = ax.get_ylim()[0]
        ax.set_ylim(lo, bf)
        top.set_ylim(bt, max(top.get_ylim()[1], bt + (bf - lo) * 0.2))
        break_ticks(top, ya, "yaxis")
        top.set_xlabel(""); top.set_ylabel("")
        centre_title(ax, top, "y")
        top.spines["bottom"].set_visible(False); ax.spines["top"].set_visible(False)
        top.tick_params(axis="x", which="both", bottom=False, labelbottom=False, top=frame and matplotlib.rcParams["xtick.top"])  # 0.4.58, as in with_break
        ax.tick_params(axis="x", which="both", top=False)
        break_marks(top, ax, "y", gs)
        if graph.get("title") and graph.get("showTitle", True):
            top.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
        top._datum_span = ax._datum_span = [top, ax]
        ax._datum_break = top._datum_break = ("y", ax, top)  # 0.5.20 (#106): notes cross the parts in data units
        if right:  # 0.5.20 (#100): the right Y axis spans the whole plot (its data have their own scale, unbroken)
            ax2 = fig.add_subplot(gs[:, 0], sharex=ax)
            ax2.patch.set_alpha(0)
            ax2.yaxis.tick_right(); ax2.yaxis.set_label_position("right")
            ax2.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False, labeltop=False)
            pts2 = plot_sets(ax2, "right")
            y2 = dict(graph.get("y2") or {})
            if not y2.get("title"):
                y2["title"] = ", ".join(table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in sorted(right) if k < len(table["sets"]))
            axes(ax2, table, {**graph, "y": y2}, pts2, only_y=True, x=False)
            ax2.set_xlabel("")
            right_axis(ax, ax2, graph)
            top.spines["right"].set_visible(False); top.tick_params(axis="y", which="both", right=False)
            points += [q + [float("nan")] for q in pts2]
            h1, l1_ = top.get_legend_handles_labels()
            h2, l2_ = ax2.get_legend_handles_labels()
            leg = legend(top, (h1 + h2, l1_ + l2_))
        else:
            leg = legend(top)
        if overlays and points:
            draw_overlays(top, table, graph, overlays, size, colors, label=False)
            draw_overlays(ax, table, graph, overlays, size, colors)
        return fig, ax, leg, points
    xa = graph.get("x") or {}
    xf, xt = xa.get("breakFrom"), xa.get("breakTo")
    if xf is not None and xt is not None and xt > xf and xa.get("scale") != "log" and not extra:
        # An X axis break: a wide left panel (before the gap) and a narrow right one (after it).
        fig.clear()
        gs = fig.add_gridspec(1, 2, width_ratios=break_shares(xa, False), wspace=0.04)
        ax = fig.add_subplot(gs[0])
        rt = fig.add_subplot(gs[1], sharey=ax)
        for a_ in (ax, rt):
            a_.patch.set_alpha(0)
            for side in ("top", "right"):
                a_.spines[side].set_visible(frame)
        points = plot_sets(ax, "left" if right else None)
        plot_sets(rt, "left" if right else None)
        axes(ax, table, graph, points)
        axes(rt, table, graph, points)
        lo = ax.get_xlim()[0]
        ax.set_xlim(lo, xf)
        rt.set_xlim(xt, max(rt.get_xlim()[1], xt + (xf - lo) * 0.2))
        break_ticks(rt, xa, "xaxis")
        rt.set_xlabel(""); rt.set_ylabel("")
        centre_title(ax, rt, "x")
        rt.spines["left"].set_visible(False); ax.spines["right"].set_visible(False)
        rt.tick_params(axis="y", which="both", left=False, labelleft=False, right=frame and matplotlib.rcParams["ytick.right"])  # 0.4.58, as in with_break
        ax.tick_params(axis="y", which="both", right=False)
        break_marks(rt, ax, "x", gs)
        if graph.get("title") and graph.get("showTitle", True):
            ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
        centre_title(ax, rt, "title")  # 0.4.76 (#88): over the whole X axis
        rt._datum_span = ax._datum_span = [ax, rt]
        ax._datum_break = rt._datum_break = ("x", ax, rt)  # 0.5.20 (#106)
        if right:  # 0.5.20 (#100): each part has the right axis's data, one scale, the axis drawn on the right part
            a2, r2 = ax.twinx(), rt.twinx()
            r2.sharey(a2)
            for t_ in (a2, r2):
                t_.patch.set_alpha(0)
            pts2 = plot_sets(a2, "right")
            plot_sets(r2, "right")
            y2 = dict(graph.get("y2") or {})
            if not y2.get("title"):
                y2["title"] = ", ".join(table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in sorted(right) if k < len(table["sets"]))
            axes(r2, table, {**graph, "y": y2}, pts2, only_y=True, x=False)
            right_axis(rt, r2, graph)
            for s_ in a2.spines.values():
                s_.set_visible(False)
            a2.yaxis.set_visible(False)  # its scale shows on the right part only
            points += [q + [float("nan")] for q in pts2]
            h1, l1_ = rt.get_legend_handles_labels()
            h2, l2_ = r2.get_legend_handles_labels()
            leg = legend(rt, (h1 + h2, l1_ + l2_))
        else:
            leg = legend(rt)
        if overlays and points:
            draw_overlays(rt, table, graph, overlays, size, colors, label=False)
            draw_overlays(ax, table, graph, overlays, size, colors)
        return fig, ax, leg, points
    points = plot_sets(ax, "left" if right else None)
    axes(ax, table, graph, points)
    ax2 = None
    if right:
        # A second Y axis on the right for the data sets marked "Right Y".
        ax2 = ax.twinx()
        ax2.patch.set_alpha(0)
        pts2 = plot_sets(ax2, "right")
        y2 = dict(graph.get("y2") or {})
        if not y2.get("title"):
            y2["title"] = ", ".join(table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in sorted(right) if k < len(table["sets"]))
        axes(ax2, table, {**graph, "y": y2}, pts2, only_y=True, x=False)
        right_axis(ax, ax2, graph)
        (l0, l1), (r0, r1) = ax.get_ylim(), ax2.get_ylim()
        f = (lambda v: math.log10(v)) if ax2.get_yscale() == "log" else (lambda v: v)
        g_ = (lambda v: 10 ** v) if ax.get_yscale() == "log" else (lambda v: v)
        fl = (lambda v: math.log10(v)) if ax.get_yscale() == "log" else (lambda v: v)
        for p in pts2:
            try:  # where the point sits in left-axis units, so the window's hover finds it
                p.append(g_(fl(l0) + (f(p[2]) - f(r0)) / (f(r1) - f(r0)) * (fl(l1) - fl(l0))))
            except (ValueError, ZeroDivisionError):
                p.append(float("nan"))
        points += pts2
    more = []
    for i, n_ in enumerate(sorted(set(extra.values()))):  # 0.5.16 (D51): each further axis further out on the right, in its data sets' colour
        axn = ax.twinx()
        axn.patch.set_alpha(0)
        axn.spines["right"].set_position(("outward", size * 5.2 * (i + (1 if right else 0))))  # room for the numbers and title of the axis before
        ptn = plot_sets(axn, f"y{n_}")
        ks = sorted(k for k, a in extra.items() if a == n_ and k < len(table["sets"]))
        axes(axn, table, {**graph, "y": {**(graph.get(f"y{n_}") or {}), "title": (graph.get(f"y{n_}") or {}).get("title") or ", ".join(table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in ks)}}, ptn, only_y=True, x=False)
        c = style_of(graph, ks[0], colors)["color"] if ks else "#222222"
        axn.spines["right"].set_color(c)
        axn.tick_params(axis="y", colors=c)
        axn.yaxis.label.set_color(c)
        for s in ("top", "left", "bottom"):
            axn.spines[s].set_visible(False)
        (l0, l1), (r0, r1) = ax.get_ylim(), axn.get_ylim()
        for q in ptn:
            q.append(l0 + (q[2] - r0) / ((r1 - r0) or 1) * (l1 - l0) if ax.get_yscale() != "log" and axn.get_yscale() != "log" else float("nan"))
        points += ptn
        more.append(axn)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    h1, l1_ = ax.get_legend_handles_labels()
    h2, l2_ = ax2.get_legend_handles_labels() if ax2 else ([], [])
    for a_ in more:
        h3, l3_ = a_.get_legend_handles_labels()
        h2, l2_ = h2 + h3, l2_ + l3_
    leg = legend(ax, (h1 + h2, l1_ + l2_))
    if overlays and points:
        draw_overlays(ax, table, graph, overlays, size, colors, twin=(ax2, right) if ax2 else None)
    if not points:
        ax.text(0.5, 0.5, "Enter X and Y values in the data table", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
    return fig, ax, leg, points


def axes(ax, table, graph, points, only_y=False, x=True):
    """Axis titles, scales, ranges, ticks and grids from the graph settings (`x` False: the Y axis only)."""
    for which, a, title, units in (("x", graph.get("x") or {}, table.get("xTitle", ""), table.get("xUnits", "")), ("y", graph.get("y") or {}, table.get("yTitle", ""), table.get("yUnits", ""))):
        if which == "x" and not x:
            continue
        if only_y and which == "x":
            ax.set_xlabel((graph.get("x") or {}).get("title", ""), fontweight="bold" if graph.get("boldTitles", True) else "normal")
            continue
        setlabel, scale, lim, axis = (ax.set_xlabel, ax.set_xscale, ax.set_xlim, ax.xaxis) if which == "x" else (ax.set_ylabel, ax.set_yscale, ax.set_ylim, ax.yaxis)
        setlabel(with_factor(axis_title(a, title, units), a), fontweight="bold" if graph.get("boldTitles", True) else "normal")
        log = a.get("scale") == "log"
        if log:
            scale("log")
        rg = own_range(a, log)
        if rg and rg[0] is None and not log and which == "y" and points and min(p[2] for p in points) >= 0:
            rg = (0.0, rg[1])  # a lone maximum on a positive Y axis: from zero
        if rg:
            lim(*rg)
        elif not log and which == "y" and points and min(p[2] for p in points) >= 0:
            lim(bottom=0)  # a positive Y axis starts at zero
        if which == "x" and table.get("xFormat") in ("date", "datetime") and not log:
            date_axis(axis, a)  # 0.3.11: X holds days since 1970, matplotlib's own date numbers
        elif log:
            axis.set_major_locator(LogLocator(base=10))
            axis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)) if a.get("minor", True) else NullLocator())
        else:
            if a.get("step"):
                axis.set_major_locator(MultipleLocator(a["step"]))
            if a.get("minor", False):
                axis.set_minor_locator(minor_locator(a))
        if (a.get("format") or a.get("factor") or a.get("decimals") is not None) and not (which == "x" and table.get("xFormat") in ("date", "datetime")):
            number_format(axis, a.get("format") or "", log, a)
        if not x and a.get("reverse"):  # the right Y axis (its own axes, no brackets on it)
            ax.invert_yaxis()
        if a.get("grid"):
            ax.grid(True, axis=which, **grid_kw(graph))  # a style file's own grid unless you set it (0.4.73)
            ax.set_axisbelow(True)


def grid_kw(graph, minor=False):
    """0.4.73 (#81): gridlines' width (pt), colour and opacity: yours where set, else a style file's, else light grey 0.6 pt.
    Minor gridlines (`minorGridWidth` above 0) take the same colour, a little lighter."""
    from matplotlib.colors import to_rgba
    w = float(graph.get("minorGridWidth" if minor else "gridWidth") or 0)
    col, al = graph.get("gridColor") or "", float(graph.get("gridAlpha") or 0)
    if graph.get("mplstyle") and not (w or col or al) and not minor:
        return {}
    c = to_rgba(col or (matplotlib.rcParams["grid.color"] if graph.get("mplstyle") else "#D9DDE1"), al or None)
    if minor:
        c = (*c[:3], c[3] * 0.6)
    return {"color": c, "linewidth": w or 0.6}


def minor_grid(fig, ax, graph):
    """0.4.73 (#81): minor gridlines on each axis whose gridlines are on, when `minorGridWidth` is above 0; an axis
    without minor ticks gets them, their marks hidden."""
    if not float(graph.get("minorGridWidth") or 0):
        return
    for a_ in plot_axes(fig):
        for which, axis in (("x", a_.xaxis), ("y", a_.yaxis)):
            if not axis._major_tick_kw.get("gridOn"):
                continue
            if isinstance(axis.get_minor_locator(), NullLocator):
                if axis.get_scale() == "log":
                    axis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
                else:
                    axis.set_minor_locator(AutoMinorLocator())
                a_.tick_params(axis=which, which="minor", length=0)
            a_.grid(True, which="minor", axis=which, **grid_kw(graph, True))


def right_axis(ax, ax2, graph):
    """0.4.80 (#98): the right Y axis draws only the right side, which follows Format Graph › Frame sides › right (on by
    default: the axis needs its line); the plot's own frame keeps the other sides as set, and leaves the right to it."""
    sd = (graph.get("sides") or {}).get("right") or {}
    for side in ("top", "left", "bottom"):
        ax2.spines[side].set_visible(False)
    ax2.spines["right"].set_visible(sd.get("line") != "off")
    ax2.tick_params(axis="y", which="both", left=False, right=sd.get("ticks") != "off", **({"direction": sd["dir"]} if sd.get("dir") else {}))
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="y", which="both", right=False)
    ax._datum_twin = ax2


def plot_axes(fig):
    """The flat plot panels of a figure (two for a broken axis), without colour bars, insets or extra Y axes."""
    out = []
    for a_ in fig.axes:
        if a_.name != "rectilinear" or hasattr(a_, "_colorbar") or type(a_).__name__ == "SecondaryAxis" or a_.get_label() == "<colorbar>":
            continue
        if any(o is not a_ and o in out and o.get_position().bounds == a_.get_position().bounds for o in out):
            continue  # the right-hand Y axis shares the plot's box
        out.append(a_)
    return out


SIDES = (("top", "x"), ("bottom", "x"), ("left", "y"), ("right", "y"))


def frame_sides(fig, graph):
    """0.4.73 (#83): each side of the frame: its line on or off, its ticks on or off, and their direction (in, out or
    inout); "" leaves what the graph style (or a style file) does. On a broken axis the sides inside the gap stay
    hidden. One axis has one tick direction for its two sides, so a top or right side that differs from the bottom or
    left gets its ticks from a secondary axis of its own."""
    sides = graph.get("sides") or {}
    if not any((sides.get(s) or {}).get(k) for s, _ in SIDES for k in ("line", "ticks", "dir")):
        return
    axes_ = plot_axes(fig)
    for a_ in axes_:
        b = a_.get_position()
        inner = {"top": any(o is not a_ and o.get_position().y0 >= b.y1 - 1e-6 for o in axes_), "bottom": any(o is not a_ and o.get_position().y1 <= b.y0 + 1e-6 for o in axes_),
                 "right": any(o is not a_ and o.get_position().x0 >= b.x1 - 1e-6 for o in axes_), "left": any(o is not a_ and o.get_position().x1 <= b.x0 + 1e-6 for o in axes_)}
        if getattr(a_, "_datum_twin", None) is not None:
            inner["right"] = True  # 0.4.80 (#98): the right Y axis has that side
        for side, which in SIDES:
            s = sides.get(side) or {}
            if inner[side]:
                continue
            if s.get("line") in ("on", "off"):
                a_.spines[side].set_visible(s["line"] == "on")
            if s.get("ticks") in ("on", "off"):
                a_.tick_params(axis=which, which="both", **{side: s["ticks"] == "on"})
        for near, far, which in (("bottom", "top", "x"), ("left", "right", "y")):
            d_near = (sides.get(near) or {}).get("dir") or ""
            if d_near and not inner[near]:
                a_.tick_params(axis=which, which="both", direction=d_near)
            d_far = (sides.get(far) or {}).get("dir") or ""
            axis = a_.xaxis if which == "x" else a_.yaxis
            on_far = axis._major_tick_kw.get("tick2On", False)
            current = axis._major_tick_kw.get("tickdir") or matplotlib.rcParams[f"{which}tick.direction"]
            if d_far and not inner[far] and on_far and (d_far != current or d_far != "in"):
                a_.tick_params(axis=which, which="both", **{far: False})
                sec = a_.secondary_xaxis(far) if which == "x" else a_.secondary_yaxis(far)
                sa = sec.xaxis if which == "x" else sec.yaxis
                sa.set_major_locator(axis.get_major_locator()); sa.set_minor_locator(axis.get_minor_locator())
                sec.tick_params(axis=which, which="both", direction=d_far, **{f"label{far}": False})
                sec.tick_params(axis=which, which="minor", length=axis._minor_tick_kw.get("size", matplotlib.rcParams[f"{which}tick.minor.size"]))
                sec.spines[far].set_visible(False)
                if d_far != "in":  # ticks sticking out with no numbers: a blank label that far out keeps the layout from cutting them
                    from matplotlib.ticker import FuncFormatter
                    sa.set_major_formatter(FuncFormatter(lambda *_: " "))
                    size = axis._major_tick_kw.get("size", matplotlib.rcParams[f"{which}tick.major.size"])
                    sec.tick_params(axis=which, which="major", labelsize=1, pad=size, **{f"label{far}": True})


def minor_locator(a):
    """0.4.59 (tester): minor ticks every `minorStep` (in axis units), or `minorCount` of them between two major
    ticks; neither: automatic (4 or 5 intervals). A step so small it would draw over 500 ticks per major falls back."""
    step, n = float(a.get("minorStep") or 0), int(a.get("minorCount") or 0)
    if step > 0:
        return Minor(step)
    return AutoMinorLocator(min(n, 20) + 1 if n > 0 else None)


class Minor(MultipleLocator):
    """Minor ticks every `step`, but never more than 500 between two major ticks (then none)."""
    def __init__(self, step):
        super().__init__(step)
        self.step = step

    def __call__(self):
        major = self.axis.get_majorticklocs()
        if len(major) > 1 and abs(major[1] - major[0]) / self.step > 500:
            return []
        return super().__call__()


def axis_factor(a):
    """0.6.10 (#124): what an axis's tick labels are divided by, and its name for the title: (factor, name)."""
    f = str(a.get("factor") or "").strip().lower()
    if f in ("pi", "π"):
        return math.pi, "π"
    try:
        v = float(f)
    except ValueError:
        return 1.0, ""
    if not math.isfinite(v) or v <= 0 or v == 1:
        return 1.0, ""
    e = math.log10(v)
    return v, (f"$10^{{{int(round(e))}}}$" if abs(e - round(e)) < 1e-9 else f"{v:g}")


def with_factor(title, a):
    """An axis title with what its labels are divided by (0.6.10, #124): "Time (s) (×10³)", "Phase (rad) / π", or "×10³"
    alone; nothing when it is switched off, on log axes and on formats that ignore the factor."""
    _, name = axis_factor(a)
    if not name or not a.get("factorInTitle", True) or a.get("scale") == "log" or a.get("format") in ("pi", "frac", "pct"):
        return title
    if not title:
        return f"×{name}"
    return f"{title} / π" if name == "π" else f"{title} (×{name})"


def pi_label(v, _=None):
    """A multiple of π as a fraction: 0, π/4, π/2, 3π/4, π, 3π/2, 2π, −π …"""
    from fractions import Fraction
    q = Fraction(round(v / math.pi * 12), 12)
    if q == 0:
        return "0"
    n, d, s = abs(q.numerator), q.denominator, "−" if q < 0 else ""
    return f"{s}{'' if n == 1 else n}π" + ("" if d == 1 else f"/{d}")


class _PiLocator(matplotlib.ticker.Locator):
    """Ticks at multiples of π/4, π/2, π, 2π … (whichever gives at most 8 steps)."""
    def __call__(self):
        lo, hi = sorted(self.axis.get_view_interval())
        return self.tick_values(lo, hi)

    def tick_values(self, lo, hi):
        u = math.pi / 4
        while (hi - lo) / u > 8:
            u *= 2
        return np.arange(math.ceil(lo / u - 1e-9), math.floor(hi / u + 1e-9) + 1) * u


class _Scaled(matplotlib.ticker.Locator):
    """Ticks at round numbers of the divided values (0.6.10: 0, π, 2π … for a factor π; 0, 1000, 2000 … for 1000)."""
    def __init__(self, f, step=None):
        self.f, self.step = f, step

    def __call__(self):
        lo, hi = sorted(self.axis.get_view_interval())
        return self.tick_values(lo, hi)

    def tick_values(self, lo, hi):
        from matplotlib.ticker import MaxNLocator
        if self.step:
            s = self.step
            return np.arange(math.ceil(lo / self.f / s - 1e-9), math.floor(hi / self.f / s + 1e-9) + 1) * s * self.f
        return MaxNLocator(nbins="auto", steps=[1, 2, 2.5, 5, 10]).tick_values(lo / self.f, hi / self.f) * self.f


def number_format(axis, how, log=False, a=None):
    """0.4.40: an axis's numbers: "" automatic, "plain" (no ×10ⁿ, no offset), "sci" (1.5×10⁻³), "frac" (a fraction as a
    percentage: 0.25 → 25%), "pct" (a % sign added: 25 → 25%) or "thou" (thousands separated: 12,500); 0.6.10 (#124):
    "pi" (multiples of π, as fractions) and "eng" (engineering prefixes: 10k, 2m), labels divided by a factor
    (`a["factor"]`, ticks on round numbers of the divided values) and a number of decimals (`a["decimals"]`)."""
    from matplotlib.ticker import EngFormatter, FuncFormatter, PercentFormatter, ScalarFormatter
    a = a or {}
    d = a.get("decimals")
    d = int(d) if isinstance(d, (int, float)) and 0 <= d <= 12 else None
    f = 1.0 if log or how in ("pi", "frac", "pct") else axis_factor(a)[0]
    minus = lambda s: s.replace("-", "−")
    if how == "pi" and not log:
        axis.set_major_locator(_PiLocator())
        axis.set_major_formatter(FuncFormatter(pi_label))
        return
    if f != 1.0:
        axis.set_major_locator(_Scaled(f, a.get("step")))
    if how == "plain" and d is None and f == 1.0:
        sf = ScalarFormatter(useOffset=False)
        sf.set_scientific(False)
        axis.set_major_formatter(sf)
    elif how == "sci":
        def sci(v, _):
            v = v / f
            if v == 0 or not math.isfinite(v):
                return "0"
            e = int(math.floor(math.log10(abs(v))))
            m = v / 10 ** e
            ms = f"{m:.{d}f}" if d is not None else f"{m:.3g}"
            # typeset (the fonts of the graph may lack superscript minus signs)
            return f"$\\mathregular{{10^{{{e}}}}}$" if ms == "1" else f"$\\mathregular{{-10^{{{e}}}}}$" if ms == "-1" else f"$\\mathregular{{{ms}\\times10^{{{e}}}}}$"
        axis.set_major_formatter(FuncFormatter(sci))
    elif how == "frac" and not log:
        axis.set_major_formatter(PercentFormatter(xmax=1, decimals=d))
    elif how == "pct" and not log:
        axis.set_major_formatter(PercentFormatter(xmax=100, decimals=d))
    elif how == "thou":
        def thou(v, _):
            v = v / f
            if d is not None:
                return minus(f"{v:,.{d}f}")
            return minus(f"{v:,.10g}" if abs(v) >= 1000 else f"{round(v, 10):.10g}")
        axis.set_major_formatter(FuncFormatter(thou))
    elif how == "eng":
        e = EngFormatter(places=d, sep="")
        axis.set_major_formatter(FuncFormatter(lambda v, p: minus(e(v / f, p))))
    elif d is not None or f != 1.0:  # automatic or plain, with decimals or a factor
        axis.set_major_formatter(FuncFormatter(lambda v, _: minus(f"{v / f:.{d}f}" if d is not None else f"{round(v / f, 10):.10g}")))


def reverse_axes(fig, ax, graph):
    """0.4.40: an axis running from high to low; done last, so brackets, breaks and limits are laid out as usual first."""
    sideways = getattr(fig, "datum_turned", False)
    broken = getattr(fig, "_broken", None)
    for which, flip in (("x", ax.invert_yaxis if sideways else ax.invert_xaxis), ("y", ax.invert_xaxis if sideways else ax.invert_yaxis)):
        if (graph.get(which) or {}).get("reverse"):
            if broken and broken[2] == which:
                reverse_broken(*broken)
            else:
                flip()


def reverse_broken(near, far, which, gs):
    """0.4.76 (#86): a broken axis reversed as a whole: both parts flipped and swapped (each keeps its size), so the
    values run from high to low across the gap; the inner sides, the ticks and numbers, the axis title, the graph
    title and the break marks follow the parts to their new places."""
    for a in (near, far):
        (a.invert_xaxis if which == "x" else a.invert_yaxis)()
    s_near, s_far = near.get_subplotspec(), far.get_subplotspec()
    if which == "x":
        gs.set_width_ratios(gs.get_width_ratios()[::-1])
    else:
        gs.set_height_ratios(gs.get_height_ratios()[::-1])
    near.set_subplotspec(gs[s_far.num1]); far.set_subplotspec(gs[s_near.num1])
    a_, b_ = ("left", "right") if which == "x" else ("bottom", "top")  # the sides along the broken axis' ends
    other = "y" if which == "x" else "x"
    # the frame's sides belong to the whole graph: the part that moves to an end takes that end's line, the inner ones stay hidden
    vis = {(a, k): a.spines[k].get_visible() for a in (near, far) for k in (a_, b_)}
    for a, o in ((near, far), (far, near)):
        for k in (a_, b_):
            a.spines[k].set_visible(vis[(o, k)])
    for a in (near, far):
        for ln in a.lines:
            if getattr(ln, "datum_breakmark", False):
                x, y = ln.get_xdata()[0], ln.get_ydata()[0]
                ln.set_data([1 - x if which == "x" else x], [1 - y if which == "y" else y])
    # the numbers and title of the other axis go with whichever part is now on its side (left for Y, bottom for X)
    kn, kf = dict((near.yaxis if which == "x" else near.xaxis)._major_tick_kw), dict((far.yaxis if which == "x" else far.xaxis)._major_tick_kw)
    on = lambda kw, k, d: kw.get(k, d)
    first, second = ("left", "right") if other == "y" else ("bottom", "top")
    for a, kw in ((near, kf), (far, kn)):
        a.tick_params(axis=other, which="both", **{first: on(kw, "tick1On", True), f"label{first}": on(kw, "label1On", True), second: on(kw, "tick2On", False)})
    lab_n, lab_f = (near.yaxis.label, far.yaxis.label) if other == "y" else (near.xaxis.label, far.xaxis.label)
    tn, tf = lab_n.get_text(), lab_f.get_text()
    if tn and not tf:
        (far.set_ylabel if other == "y" else far.set_xlabel)(tn, fontproperties=lab_n.get_fontproperties(), color=lab_n.get_color())
        (near.set_ylabel if other == "y" else near.set_xlabel)("")
    if which == "y" and far.get_title() and not near.get_title():  # the graph's title goes to the part now on top
        near.set_title(far.get_title(), fontproperties=far.title.get_fontproperties()); far.set_title("")


DATE_TICKS = {"daymonth": "%d %b", "monthyear": "%b %Y", "iso": "%Y-%m-%d"}


def date_axis(axis, a):
    """Date ticks: automatic (concise: the year once, then months or days), day and month, month and year, ISO, or
    ISO week numbers ("W45")."""
    import matplotlib.dates as md
    from matplotlib.ticker import FuncFormatter
    step = a.get("dateStep") or ""
    unit, n = step[:1], int(step[1:]) if step[1:].isdigit() and int(step[1:]) > 0 else 1
    # 0.3.12: a fixed major step (every day, week from Monday, month or year), with minor ticks one unit finer.
    fixed = {"d": (lambda: md.DayLocator(interval=n), lambda: md.HourLocator(byhour=[6, 12, 18])),
             "w": (lambda: md.WeekdayLocator(byweekday=md.MO, interval=n), lambda: md.DayLocator()),
             "m": (lambda: md.MonthLocator(interval=n), lambda: md.WeekdayLocator(byweekday=md.MO)),
             "y": (lambda: md.YearLocator(n), lambda: md.MonthLocator())}.get(unit)
    loc = fixed[0]() if fixed else md.AutoDateLocator(minticks=3, maxticks=8)
    axis.set_major_locator(loc)
    how = a.get("dates") or "auto"
    if how == "week":
        axis.set_major_formatter(FuncFormatter(lambda v, _: f"W{md.num2date(v).isocalendar()[1]:02d}"))
    elif how in DATE_TICKS:
        axis.set_major_formatter(md.DateFormatter(DATE_TICKS[how]))
    else:
        f = md.ConciseDateFormatter(loc, show_offset=True)
        f.offset_formats = ["", "%Y", "%Y", "%Y", "%d %b %Y", "%d %b %Y %H:%M"]  # the year once, not "2026-Dec"
        axis.set_major_formatter(f)
    if a.get("minor", False):
        axis.set_minor_locator(fixed[1]() if fixed else md.AutoDateLocator(minticks=8, maxticks=40))


def swarm(v, h, step, lim):
    """Sideways offsets that keep dots closer than `h` (one dot, in Y units) apart: a simple bee swarm. A crowded
    group wider than ±`lim` is squeezed evenly to fit (0.3.14: it used to pile the extra dots in a column at the edge)."""
    v = np.asarray(v, float)
    if len(v) > 800:
        # 0.4.30 (hardening): thousands of dots cannot be laid out side by side anyway (20 000 took three minutes);
        # spread them evenly and repeatably across the width instead, as other programs do with many points.
        return (np.random.default_rng(len(v)).random(len(v)) * 2 - 1) * lim
    off, placed, lo = np.zeros(len(v)), [], 0
    for i in np.argsort(v, kind="stable"):
        while lo < len(placed) and placed[lo][0] <= v[i] - h:  # 0.4.30: only the dots within one dot's height (sorted)
            lo += 1
        near = {round(o / step) for (y, o) in placed[lo:]}
        x = next(j for k in range(len(v) + 1) for j in ((k, -k) if k else (0,)) if j not in near)  # nearest free place, right first
        off[i] = x * step
        placed.append((v[i], off[i]))
    # 0.4.13 (#54): centre each run of dots close enough in height to touch: right-first placing left an even number
    # of equal values half a dot to the right. Dots of different runs never touch, so moving a run is safe.
    order = np.argsort(v, kind="stable")
    start = 0
    for j in range(1, len(order) + 1):
        if j == len(order) or v[order[j]] - v[order[j - 1]] >= h:
            run = order[start:j]
            off[run] -= (off[run].max() + off[run].min()) / 2
            start = j
    wide = np.abs(off).max() if len(off) else 0.0
    return off * (lim / wide) if wide > lim else off


def column_figure(fig, ax, table, graph, overlays, colors, size):
    """A column graph: one column per data set as dots, bars, box plots, violins or before–after lines."""
    from .groups import column, summary
    from scipy import stats as sst
    bar_w = min(0.62 * width_of(graph), 0.98)  # 0.4.40: Format Graph › Bar width (62 % of each group's space by default)
    kind, err = graph.get("column") or "scatter", graph.get("error", "sd")
    each = graph.get("points", "each") == "each"
    shown = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])
    data = [(k, *summary(table, k)) for k in shown]
    data = [d for d in data if d[2] > 0]
    allv = np.concatenate([d[1] if d[1] is not None else np.array([d[3]]) for d in data]) if data else np.zeros(0)
    yr = (float(allv.max()) - min(0.0, float(allv.min()))) if len(allv) else 1.0
    plot_h, plot_w = max(20, graph.get("height") or 60) * 2.835 * 0.7, max(20, graph.get("width") or 80) * 2.835 * 0.8
    if isinstance(ax, Turn):  # 0.4.41: sideways, the values run across
        plot_h, plot_w = plot_w, plot_h
    points, pos, tops = [], {}, {}
    look = graph.get("plot") or {}  # 0.6.24 (#138): point spread, violins' inner mark, notches, the mean, joining lines
    if kind == "paired":
        cols = [column(table, k) for k, *_ in data]
        how = look.get("lines") or ""  # "" grey, "direction" (up, down, flat in their colours) or a colour
        lw = float(look["lineWidth"]) if isinstance(look.get("lineWidth"), (int, float)) and look["lineWidth"] > 0 else 0.8
        for r in range(table["rows"]):
            pts = [(i, c[r]) for i, c in enumerate(cols) if c[r] is not None]
            if len(pts) > 1:
                rise = pts[-1][1] - pts[0][1]
                c = ("#009E73" if rise > 0 else "#D55E00" if rise < 0 else "#9AA5B1") if how == "direction" else how or "#9AA5B1"
                ax.plot(*zip(*pts), color=c, linewidth=lw, alpha=look.get("alpha"), zorder=1)
    first = style_of(graph, data[0][0], colors) if data else None
    split = kind == "violin" and bool(look.get("split")) and len(data) > 1
    scale = look.get("violinScale") or ""
    max_n = max((d[2] for d in data), default=1) or 1
    peaks = {}
    if kind == "violin" and scale == "area":  # each violin's highest density, matplotlib's own kernel (Scott's)
        for k, v, *_ in data:
            if v is not None and len(v) > 2 and np.ptp(v) > 0:
                kd = sst.gaussian_kde(v)
                peaks[k] = float(kd(np.linspace(v.min(), v.max(), 200)).max())
        scale = scale if peaks else ""
    for i, (k, v, n, m, sd) in enumerate(data):
        st = style_of(graph, k, colors)
        if look.get("sameSymbol") and first:  # 0.6.30 (#138): every group in the first one's symbol
            st = dict(st, symbol=first["symbol"])
        col, mk = st["color"], SYMBOLS.get(st["symbol"], "o") or "o"
        sem = sd / math.sqrt(n) if n > 1 else 0.0
        e = {"sd": sd, "sem": sem, "ci": float(sst.t.ppf(0.975, n - 1)) * sem if n > 1 else 0.0, "none": 0.0}.get(err, sd if err not in MEDIAN else 0.0)
        e = 0.0 if not math.isfinite(e) else e
        lo = hi = e
        if v is not None and len(v) > 1 and (err == "range" or err in MEDIAN):
            m, lo, hi = spread(v, err)
        yerr = [[0 if graph.get("errorDir") == "up" else lo], [0 if graph.get("errorDir") == "down" else hi]]
        top = max(m + yerr[1][0], float(v.max()) if v is not None else m)
        # 0.6.30 (#138): split violins: two groups share a violin (the first its left half, the second its right one)
        side = (-1 if i % 2 == 0 else 1) if split else 0
        cx = i // 2 if split else i
        xi = cx + 0.12 * side
        if kind == "bars":
            for bar in ax.bar(i, m, width=bar_w, color=rgba(st["fill"], 0.35 if st["alpha"] is None else st["alpha"]) if st["filled"] else "none", edgecolor="none", linewidth=0, zorder=1):
                hatched(bar, st)
            ax.bar(i, m, width=bar_w, color="none", edgecolor=rgba(st["edge"], st["ealpha"]), linewidth=1.2, zorder=1.1)
            bar_label(ax, i, top, m, n, graph, size)
        elif kind == "box" and v is not None and len(v) > 1:
            # 0.6.30 (#138): the box's width, the outliers' symbol, size and colour, the median line, the whisker caps
            bw = min(0.9, max(0.1, float(look["boxWidth"]))) if isinstance(look.get("boxWidth"), (int, float)) else 0.5
            fl = {"marker": SYMBOLS.get(look.get("outlierSymbol") or "", "o") or "o", "markersize": float(look.get("outlierSize") or 6),
                  "markeredgecolor": look.get("outlierColor") or col, "markerfacecolor": "none"}
            b = draw_box(ax, v, i, bw, graph, not each, zorder=1, shownotches=bool(look.get("notch")),
                           capwidths=bw * min(1.0, max(0.0, float(look["capWidth"]))) if isinstance(look.get("capWidth"), (int, float)) else bw / 2,
                           boxprops={"facecolor": rgba(st["fill"], 0.3 if st["alpha"] is None else st["alpha"]), "edgecolor": rgba(st["edge"], st["ealpha"])},
                           medianprops={"color": look.get("medianColor") or rgba(st["edge"], st["ealpha"]), "linewidth": float(look.get("medianWidth") or 1.6)},
                           whiskerprops={"color": rgba(st["edge"], st["ealpha"])}, capprops={"color": rgba(st["edge"], st["ealpha"])}, flierprops=fl)
            for box in b["boxes"]:
                hatched(box, st)
            if look.get("meanMark"):  # the mean as a symbol inside the box
                ax.plot(i, float(np.mean(v)), "D", color="white", markeredgecolor=rgba(st["edge"], st["ealpha"]), markersize=5, zorder=5)
        elif kind == "violin" and v is not None and len(v) > 2 and np.ptp(v) > 0:
            # 0.6.31 (#138): every violin as wide (""), as large in area (width by its density's peak), or as wide as its n
            vw = 0.75 * (peaks[k] / max(peaks.values()) if scale == "area" else n / max_n if scale == "count" else 1.0)
            vp = ax.violinplot(v, [cx], widths=vw, showextrema=False)
            for body in vp["bodies"]:
                body.set_facecolor(rgba(st["fill"], 0.3 if st["alpha"] is None else st["alpha"])); body.set_edgecolor(rgba(st["edge"], st["ealpha"])); hatched(body, st)
                if split:  # keep this group's half
                    pv_ = body.get_paths()[0].vertices
                    pv_[:, 0] = np.minimum(pv_[:, 0], cx) if side < 0 else np.maximum(pv_[:, 0], cx)
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            inner, ec = look.get("inner") or "", rgba(st["edge"], st["ealpha"])
            if inner == "":  # a thick quartile bar with the median as a white dot
                ax.vlines(xi, q1, q3, color=ec, linewidth=3, zorder=2)
                ax.plot(xi, med, "o", color="white", markeredgecolor=ec, markersize=4, zorder=3)
            elif inner in ("quartiles", "median"):  # lines across the violin, as wide as it is there
                body = vp["bodies"][0].get_paths()[0].vertices
                for q, ls in ([(q1, "--"), (med, "-"), (q3, "--")] if inner == "quartiles" else [(med, "-")]):
                    near = body[np.abs(body[:, 1] - q) <= (np.ptp(body[:, 1]) / 100 or 1e-12)]
                    half = float(np.max(np.abs(near[:, 0] - cx))) if len(near) else 0.2
                    ends = [cx - half, cx] if side < 0 else [cx, cx + half] if side > 0 else [cx - half, cx + half]
                    ax.plot(ends, [q, q], color=ec, linewidth=1.2 if ls == "-" else 0.9, linestyle=ls, zorder=3)
        # 0.6.24 (#138): "No symbol" means no points (it used to fall back to circles)
        dots = v is not None and st["symbol"] != "none" and (kind in ("scatter", "paired") or (each and kind in ("bars", "box", "violin")))
        if dots:
            ms = st["size"] * (1.0 if kind == "scatter" else 0.75 if kind in ("bars", "paired") else 0.55)
            sw = look.get("spreadWidth")  # the points' half-width, in group widths, and how they spread
            lim = min(0.45, max(0.02, float(sw))) if isinstance(sw, (int, float)) else 0.38 if kind == "scatter" else 0.22
            lay = look.get("spread") or ""
            if split:  # on its own half
                lim = min(lim, 0.1)
            if kind == "paired" or lay == "line":
                xs = xi + np.zeros(len(v))
            elif lay == "jitter":  # random but repeatable: the same graph draws the same points
                xs = xi + (np.random.default_rng(1000 + k).random(len(v)) * 2 - 1) * lim
            else:
                xs = xi + swarm(v, ms / plot_h * (yr or 1.0), ms / plot_w * max(len(data), 1), lim)
            from .analysis import values
            mark_dots(ax, k, xs, v, [cell for _, cell in values(table, k)])
            ax.plot(xs, v, linestyle="none", marker=mk, markersize=ms, markerfacecolor=rgba(st["face"] or col, 0.9 if st["malpha"] is None else st["malpha"]) if st["mfilled"] else "none",
                    markeredgecolor=rgba(st["medge"] or (st["base"] if kind in ("scatter", "paired", "bars") else "white"), 0.9 if st["mealpha"] is None else st["mealpha"]),
                    markeredgewidth=0.6 if kind in ("box", "violin") else 1.0, zorder=3)
        if (kind in ("scatter", "bars", "mean") or (kind == "paired" and err != "none")) and not (kind == "paired" and look.get("noMeans")):  # 0.6.31 (#138): before–after without them
            if kind in ("scatter", "paired"):  # 0.6.30 (#138): the line's own width, half-length and colour
                ml = float(look["meanLength"]) if isinstance(look.get("meanLength"), (int, float)) and 0 < look["meanLength"] <= 0.5 else 0.26
                mw = float(look["meanWidth"]) if isinstance(look.get("meanWidth"), (int, float)) and look["meanWidth"] > 0 else 1.6
                ax.hlines(m, xi - ml, xi + ml, color=look.get("meanColor") or ("#222222" if kind == "scatter" else col), linewidth=mw, zorder=4)
            if err != "none":
                ax.errorbar(xi, m, yerr=yerr, fmt="none" if kind != "mean" else mk, markersize=st["size"], color="#222222" if kind == "scatter" else col, ecolor=st["err"] or ("#222222" if kind == "scatter" else st["base"]),
                            elinewidth=1.0, capsize=graph.get("cap", 3) * (1.6 if kind != "mean" else 1), capthick=1.0, zorder=4)
            elif kind == "mean":
                ax.plot(xi, m, mk, color=col, markersize=st["size"], zorder=4)
        pos[k] = xi
        tops[xi] = top
        points.append([k, float(xi), m, n, sd, sem])
    names = [table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k, *_ in data]
    if split:  # a pair per violin: "A | B"
        names = [" | ".join(names[j:j + 2]) for j in range(0, len(names), 2)]
    ax.set_xticks(range(len(names)), names)
    ax.set_xlim(-0.6, len(names) - 0.4)
    ax.tick_params(axis="x", length=0)
    axes(ax, table, graph, [[0, 0, float(allv.min()) if len(allv) else 0]], only_y=True)
    if graph.get("underTable") and data:  # 0.6.30 (#138): beside the bars when horizontal
        under_table(ax, data, graph["underTable"], size, look.get("decimals"))
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    if overlays and points:
        draw_overlays(ax, table, graph, overlays, size, colors, pos, tops)
    if not points:
        ax.text(0.5, 0.5, "Enter values in the data table", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
    return fig, ax, group_legend(ax, table, graph, [k for k, *_ in data], colors, kind) if points else None, points


def group_legend(ax, table, graph, ks, colors, kind):
    """0.3.20 (#36): a column graph's legend: each group's colour (a filled box for bars, boxes and violins, its
    symbol otherwise). Off until switched on (`legend.groups`), so graphs made before stay as they were."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    lg = graph.get("legend") or {}
    if not (lg.get("groups") and lg.get("show", True) and ks):
        return None
    handles = []
    for k in ks:
        st = style_of(graph, k, colors)
        if kind in ("bars", "box", "violin"):
            a = st["alpha"] if st["alpha"] is not None else 0.35 if kind == "bars" else 0.3
            handles.append(hatched(Patch(facecolor=rgba(st["fill"], a) if st["filled"] else "none", edgecolor=rgba(st["edge"], st["ealpha"]), linewidth=1.2), st))
        else:
            handles.append(Line2D([], [], linestyle="none", marker=SYMBOLS.get(st["symbol"], "o") or "o", markersize=st["size"], color=st["color"],
                                  markerfacecolor=rgba(st["face"] or st["color"], st["malpha"]) if st["mfilled"] else "none", markeredgecolor=rgba(st["medge"] or st["base"], st["mealpha"])))
    labels = [table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in ks]
    if lg.get("loc") == "outside":
        return ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0)
    return ax.legend(handles, labels, loc=LEGEND.get(lg.get("loc", "best"), "best"), frameon=False)


def pie_wholes(ax, kind, shown, vals, rows, labels, cols, title, graph, size):
    """0.6.26 (#140): pies and donuts, one per whole, from Format Graph › Data Sets (`plot`): each slice's own colour
    (`sliceColors`, by row) and pulled out (`pull`, rows); `start` (degrees clockwise from the top), `anticlockwise`;
    the donut's `hole` (share of the radius, 0.58); slice borders (`edge`, `edgeWidth`); labels (`label` "" percent,
    "name", "value", "namepct", "valuepct", "none"; `labelPlace` "" inside, "outside" with leader lines; `decimals`;
    `minPct`, the smallest slice labelled, 4 %; `textColor`); `other`: slices below that % in every whole as one
    "Other"; `centerText` in a donut's hole ({total} for the whole's total). Returns the legend's handles and labels."""
    look = graph.get("plot") or {}
    own = look.get("sliceColors") or []
    cols = [own[r] if r < len(own) and own[r] else cols[i % len(cols)] for i, (r, _) in enumerate(rows)]
    pull = set(look.get("pull") or [])
    out = [0.12 if r in pull else 0.0 for r, _ in rows]
    other = float(look["other"]) if isinstance(look.get("other"), (int, float)) and look["other"] > 0 else None
    if other is not None:  # the rows small in every whole become one slice
        share = lambda k, i: 100 * max(vals[k][i], 0) / (sum(x for x in vals[k] if x > 0) or 1)
        small = [i for i in range(len(labels)) if all(share(k, i) < other for k in shown)]
        if len(small) > 1:
            keep = [i for i in range(len(labels)) if i not in small]
            vals = {k: [vals[k][i] for i in keep] + [sum(max(vals[k][i], 0) for i in small)] for k in shown}
            labels, cols, out = [labels[i] for i in keep] + ["Other"], [cols[i] for i in keep] + ["#B8C0CA"], [out[i] for i in keep] + [0.0]
    hole = min(0.9, max(0.1, float(look["hole"]))) if isinstance(look.get("hole"), (int, float)) else 0.58
    edge = look.get("edge") or ""
    ew = float(look["edgeWidth"]) if isinstance(look.get("edgeWidth"), (int, float)) else 1.0
    wp = {"edgecolor": "none" if edge == "none" else (edge or "white"), "linewidth": 0 if edge == "none" else ew, **({"width": 1 - hole} if kind == "donut" else {})}
    start = 90 - float(look["start"]) if isinstance(look.get("start"), (int, float)) else 90
    how, place = look.get("label") or "", look.get("labelPlace") or ""
    dec = look.get("decimals")
    dp = int(dec) if isinstance(dec, (int, float)) and 0 <= dec <= 6 else 0
    floor = float(look["minPct"]) if isinstance(look.get("minPct"), (int, float)) else 4.0
    outside = place == "outside"
    rings = kind == "donut" and bool(look.get("rings")) and len(shown) > 1  # 0.6.32 (#140): the wholes as rings, the first outside
    ring = (1 - hole) / len(shown) if rings else 0
    handles = None
    for i, k in enumerate(shown):
        v = [max(x, 0) for x in vals[k]]
        tot = sum(v) or 1.0
        cx = 0 if rings else i * (3.2 if outside else 2.6)
        rad = 1 - i * ring if rings else 1
        wedges, *_ = ax.pie(v, colors=cols, center=(cx, 0), radius=rad, startangle=start, counterclock=bool(look.get("anticlockwise")), wedgeprops=dict(wp, width=ring) if rings else wp,
                            explode=out if not rings else None, labeldistance=None)
        handles = handles or wedges
        for w_, x, lab in zip(wedges, v, labels):
            pct = 100 * x / tot
            if how == "none" or pct < floor or x <= 0:
                continue
            ps, vs = f"{pct:.{dp}f}%", (f"{x:.{dp}f}" if isinstance(dec, (int, float)) else f"{x:.3g}")
            text = {"name": lab, "value": vs, "namepct": f"{lab}\n{ps}", "valuepct": f"{vs}\n{ps}"}.get(how, ps)
            a = math.radians((w_.theta1 + w_.theta2) / 2)
            (ox, oy), r_ = w_.center, w_.r
            if outside:  # a leader line from the edge to the label
                ex, ey = ox + r_ * math.cos(a), oy + r_ * math.sin(a)
                lx, ly = ox + (r_ + 0.18) * math.cos(a), oy + (r_ + 0.18) * math.sin(a)
                ax.plot([ex, lx], [ey, ly], color="#8A96A3", linewidth=0.6)
                ax.text(lx + 0.03 * math.copysign(1, math.cos(a)), ly, text, ha="left" if math.cos(a) >= 0 else "right", va="center", fontsize=lsz(look, size * 0.8), color=look.get("textColor") or "#222222")
            else:
                rr = r_ - ring / 2 if rings else (1 - (1 - hole) / 2) * r_ if kind == "donut" else 0.62 * r_
                ax.text(ox + rr * math.cos(a), oy + rr * math.sin(a), text, ha="center", va="center", fontsize=lsz(look, size * 0.8), color=look.get("textColor") or "white")
        if kind == "donut" and look.get("centerText") and (not rings or i == 0):
            ax.text(cx, 0, look["centerText"].replace("{total}", f"{sum(v):.4g}"), ha="center", va="center", fontsize=size, fontweight="bold")
        if rings:  # each ring's name at its top, left of the start
            ax.text(0, rad - ring / 2, title(k), ha="center", va="center", fontsize=size * 0.7, fontweight="bold", zorder=5,
                    bbox={"boxstyle": "square", "pad": 1.5, "facecolor": "white", "edgecolor": "none", "alpha": 0.85})
        elif len(shown) > 1:
            ax.text(cx, -1.18 - (0.25 if outside else 0), title(k), ha="center", va="top", fontsize=size, fontweight="bold")
    ax.set_aspect("equal"); ax.axis("off")
    room = 0.55 if outside else 0.25 if rings else 0.15
    ax.set_xlim(-1 - room, (0 if rings else len(shown) - 1) * (3.2 if outside else 2.6) + 1 + room)
    ax.set_ylim(-1.45 - (0.3 if outside else 0) if len(shown) > 1 and not rings else -1 - room + 0.05, 1 + room - 0.05)
    return handles, labels


def parts_figure(fig, ax, table, graph, size):
    """Parts of a whole: a pie or donut per data set (rows are the parts), or bars stacked to 100 %."""
    from .groups import cells
    rows, cv = cells(table)
    kind = graph.get("column") if graph.get("column") in ("pie", "donut", "percent") else "pie"
    every = palette(graph, len(rows))
    rows = shown_rows(rows, graph)  # 0.6.18 (#134): hidden parts left out, the graph's order; each part keeps its colour
    own = (graph.get("plot") or {}).get("sliceColors") or []  # 0.6.26 (#140): a part's own colour, by row
    cols = [own[r] if r < len(own) and own[r] else every[r % len(every)] for r, _ in rows] or every
    shown = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k)["show"]])
    labels = [lab for _, lab in rows]
    vals = {k: [sum(cv.get((k, r), [0])) for r, _ in rows] for k in shown}
    shown = [k for k in shown if sum(v for v in vals[k] if v > 0) > 0]
    title = lambda k: table["sets"][k].get("title") or f"Data set {chr(65 + k)}"
    handles = None
    if not shown:
        ax.text(0.5, 0.5, "Enter the parts (rows) of each whole (data set)", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
        ax.axis("off")
        return fig, ax, None, []
    if kind == "percent":
        bottom = np.zeros(len(shown))
        handles = []
        for i, lab in enumerate(labels):
            h = [100 * max(vals[k][i], 0) / sum(v for v in vals[k] if v > 0) for k in shown]
            # 0.6.18 (#134): sideways when Horizontal is ticked
            side = bool(graph.get("horizontal"))
            bw = min(0.95, 0.62 * width_of(graph))  # 0.6.32 (#140): Format Graph › Bar width; the smallest labelled and their size
            handles.append((ax.barh if side else ax.bar)(range(len(shown)), h, **({"left": bottom, "height": bw} if side else {"bottom": bottom, "width": bw}), color=cols[i % len(cols)], edgecolor="white", linewidth=0.6, label=lab))
            pl = graph.get("plot") or {}
            for j, v in enumerate(h):
                if v >= (float(pl["labelMin"]) if isinstance(pl.get("labelMin"), (int, float)) else 6.0):
                    ax.text(*((bottom[j] + v / 2, j) if side else (j, bottom[j] + v / 2)), f"{v:.0f}%", ha="center", va="center", fontsize=lsz(pl, size * 0.8), color="white")
            bottom += h
        side, bold = bool(graph.get("horizontal")), "bold" if graph.get("boldTitles", True) else "normal"
        (ax.set_yticks if side else ax.set_xticks)(range(len(shown)), [title(k) for k in shown]); ax.tick_params(axis="y" if side else "x", length=0)
        (ax.set_xlim if side else ax.set_ylim)(0, 100); (ax.set_ylim if side else ax.set_xlim)(-0.6, len(shown) - 0.4)
        (ax.set_xlabel if side else ax.set_ylabel)((graph.get("y") or {}).get("title") or "% of total", fontweight=bold)
        if (graph.get("x") or {}).get("title"):
            (ax.set_ylabel if side else ax.set_xlabel)(graph["x"]["title"], fontweight=bold)
        if (graph.get("y") or {}).get("grid"):  # gridlines along the percentages
            ax.grid(True, axis="x" if side else "y", **grid_kw(graph))
            ax.set_axisbelow(True)
        handles = [h[0] for h in handles]
    else:
        handles, labels = pie_wholes(ax, kind, shown, vals, rows, labels, cols, title, graph, size)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    leg = None
    if (graph.get("legend") or {}).get("show", True):
        leg = ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0)
    return fig, ax, leg, []


def nested_figure(fig, ax, table, graph, colors, size):
    """A nested graph: each group's subgroups side by side as small columns of dots with their means, the group mean ± error across the subgroup means."""
    from scipy import stats as sst
    from .nested import subgroups
    err = graph.get("error", "sd")
    points, labels = [], []
    shown = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])
    for i, k in enumerate(shown):
        st, subs = style_of(graph, k, colors), subgroups(table, k)
        labels.append(table["sets"][k].get("title") or f"Data set {chr(65 + k)}")
        m = len(subs)
        for j, v in enumerate(subs):
            x = i + (j - (m - 1) / 2) * min(0.8 / max(m, 1), 0.22)
            ax.plot(np.full(len(v), x), v, linestyle="none", marker=SYMBOLS.get(st["symbol"], "o") or "o", markersize=st["size"] * 0.7, markerfacecolor=rgba(st["face"] or st["color"], 0.85 if st["malpha"] is None else st["malpha"]) if st["mfilled"] else "none",
                    markeredgecolor=rgba(st["medge"] or st["base"], 0.85 if st["mealpha"] is None else st["mealpha"]), zorder=3)
            ax.hlines(v.mean(), x - 0.06, x + 0.06, color="#222222", linewidth=1.0, zorder=4)
            points.append([k, float(x), float(v.mean()), len(v), float(v.std(ddof=1)) if len(v) > 1 else 0.0, float(v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else 0.0])
        if m:
            mm = np.array([v.mean() for v in subs])
            gm, lo, hi = spread(mm, err) if m > 1 else (float(mm.mean()), 0.0, 0.0)
            ax.hlines(gm, i - 0.4, i + 0.4, color=st["color"], linewidth=1.8, zorder=2)
            if err == "range" and m > 1:
                ax.vlines(i + 0.42, mm.min(), mm.max(), color=st["err"] or st["base"], linewidth=1.0)
            elif err != "none" and (lo or hi):
                ax.errorbar(i + 0.42, gm, yerr=[[lo], [hi]], fmt="none", ecolor=st["err"] or st["base"], elinewidth=1.0, capsize=graph.get("cap", 3), zorder=2)
    ax.set_xticks(range(len(shown)), labels); ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.6, len(shown) - 0.4)
    axes(ax, table, graph, points, x=False)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    if not points:
        ax.text(0.5, 0.5, "Enter each group's subgroups in its sub-columns, replicates down the rows", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
    return fig, ax, None, points


def polar_figure(fig, ax, table, graph, colors, size, summary):
    """A polar graph (D11) of an XY table: X is the angle in degrees, Y the radius."""
    ax.remove()
    ax = fig.add_subplot(projection="polar")
    ax.patch.set_alpha(0)
    for k, (s, pts) in enumerate(zip(table["sets"], summary)):
        st = style_of(graph, k, colors)
        if not st["show"] or not pts:
            continue
        th, r = np.radians([p["x"] for p in pts]), [p["mean"] for p in pts]
        line = st["line"] if st["line"] is not None else graph.get("line", False)
        ax.plot(th, r, linestyle=st["dash"] if line else "none", linewidth=st["width"], marker=SYMBOLS.get(st["symbol"], "o") or None, markersize=st["size"] * 0.8,
                color=st["color"], markerfacecolor=(st["face"] or st["color"]) if st["filled"] else "none", label=s.get("title") or f"Data set {chr(65 + k)}", zorder=3)
    ya, xa = graph.get("y") or {}, graph.get("x") or {}
    if own_range(ya):
        ax.set_ylim(*own_range(ya))
    # 0.6.18 (#134): the angle's range (a sector) and step in degrees, the radius's step, and both axis titles
    rx = own_range(xa)
    if rx:
        lo, hi = rx[0] if rx[0] is not None else 0.0, rx[1] if rx[1] is not None else 360.0
        if 0 < hi - lo <= 360:
            ax.set_thetamin(lo)
            ax.set_thetamax(hi)
    for a, axis, deg in ((xa, ax.xaxis, True), (ya, ax.yaxis, False)):
        st_ = a.get("step")
        if isinstance(st_, (int, float)) and st_ > 0:
            from matplotlib.ticker import MultipleLocator
            if deg and 360 / st_ <= 72:
                axis.set_major_locator(MultipleLocator(np.radians(st_)))
            elif not deg:
                lo, hi = ax.get_ylim()
                if (hi - lo) / st_ <= 100:
                    axis.set_major_locator(MultipleLocator(st_))
    look = graph.get("plot") or {}  # 0.6.27 (#141): where 0° is and which way angles run, radians, the radius labels' angle
    if isinstance(look.get("start"), (int, float)) or look.get("clockwise"):
        ax.set_theta_zero_location("N", offset=-float(look.get("start") or 0))  # 0° at `start` degrees clockwise from the top
        ax.set_theta_direction(-1 if look.get("clockwise") else 1)
    if look.get("angleUnits") == "radians":
        from matplotlib.ticker import FuncFormatter
        ax.xaxis.set_major_formatter(FuncFormatter(pi_label))
    if isinstance(look.get("labelAngle"), (int, float)):
        ax.set_rlabel_position(float(look["labelAngle"]))
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    if xa.get("title"):
        ax.set_xlabel(xa["title"], fontweight=bold, labelpad=size * 0.6)
    if ya.get("title"):  # 0.6.33 (#141): at the radius labels (""), along the left side, below the plot, or "none"
        where = look.get("radiusTitle") or ""
        if where == "left":
            ax.text(-0.22, 0.5, ya["title"], transform=ax.transAxes, rotation=90, ha="center", va="center", fontsize=size, fontweight=bold)
        elif where == "below":
            ax.text(0.5, -0.1 - (0.08 if xa.get("title") else 0), ya["title"], transform=ax.transAxes, ha="center", va="top", fontsize=size, fontweight=bold)
        elif where != "none":
            ax.text(np.radians(ax.get_rlabel_position()), ax.get_ylim()[1] * 1.12, ya["title"], ha="center", va="bottom", fontsize=size, fontweight=bold)
    ax.grid(True, **(grid_kw(graph) or {"color": "#D9DDE1", "linewidth": 0.6}))
    ax.tick_params(labelsize=size * 0.85)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    lg = graph.get("legend") or {}
    leg = ax.legend(loc="upper left", bbox_to_anchor=(1.05, 1), frameon=False, borderaxespad=0) if legend_for(lg, len(ax.get_lines())) else None
    return fig, ax, leg, []


def matrix_grid(table, order=False):
    """A matrix table as (x, y, Z): X down the rows (the X column), Y across (the data sets' titles, or 1, 2, 3…), Z[y, x];
    with `order`, also each row of Z's data set."""
    rows = [r for r in range(table["rows"]) if stats.value(table, r, 0) is not None]
    x = np.array([stats.value(table, r, 0) for r in rows], float)
    def num(s, k):
        try:
            return float(str(s.get("title", "")).replace(",", "."))
        except ValueError:
            return float(k + 1)
    y = np.array([num(s, k) for k, s in enumerate(table["sets"])], float)
    cols = stats.set_columns(table)
    ex = {tuple(e) for e in table.get("excluded", [])}
    Z = np.array([[np.nan if (v := stats.value(table, r, cols[k][0], ex)) is None else v for r in rows] for k in range(len(table["sets"]))], float).reshape(len(y), len(x))
    ix, iy = np.argsort(x), np.argsort(y)
    return (x[ix], y[iy], Z[np.ix_(iy, ix)]) + ((iy,) if order else ())


def contour_levels(text, count, Z):
    """0.6.28 (#142): a contour map's levels as typed: a list ("0, 5, 10, 20") or first:step:last ("0:2:20"); else the
    number of levels (matplotlib picks round values)."""
    s = str(text or "").replace(";", ",").strip()
    try:
        if s.count(":") == 2:
            a, st, b = (float(v) for v in s.split(":"))
            if st > 0 and b > a and (b - a) / st <= 500:
                return list(np.arange(a, b + st / 2, st))
        elif s:
            vals = sorted({float(v) for v in s.split(",") if v.strip()})
            if len(vals) >= 2:
                return vals
    except ValueError:
        pass
    return count


def smoothed(X, Y, Z, factor):
    """0.6.35 (#142): a contour map's grid made `factor` (2–8) times finer through a bicubic spline of Z, so the lines
    run smooth; a grid with gaps, too few points or uneven order is left as it is."""
    f = int(factor) if isinstance(factor, (int, float)) and factor >= 2 else 0
    x, y = X[0], Y[:, 0]
    if not f or not np.isfinite(Z).all() or len(x) < 4 or len(y) < 4 or not (np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0)):
        return X, Y, Z
    from scipy.interpolate import RectBivariateSpline
    xf, yf = np.linspace(x[0], x[-1], (len(x) - 1) * min(f, 8) + 1), np.linspace(y[0], y[-1], (len(y) - 1) * min(f, 8) + 1)
    Zf = RectBivariateSpline(y, x, Z, kx=3, ky=3)(yf, xf)
    Xf, Yf = np.meshgrid(xf, yf)
    return Xf, Yf, Zf


def matrix_figure(fig, ax, table, graph, overlays, size):
    """A matrix (A10, D11): a filled contour map (with lines), a heat map, or a 3D surface or wireframe, with a colour bar for Z."""
    kind = graph.get("column") if graph.get("column") in ("contour", "heatmap", "surface", "wireframe", "bars3d", "waterfall3d") else "contour"
    x, y, Z = matrix_grid(table)
    look = graph.get("plot") or {}
    cmap = colormap(graph)
    one = look.get("color") or ""  # 0.6.12 (D76, #123): one colour instead of the colour map (no colour bar then)
    if one:
        from matplotlib.colors import ListedColormap
        cmap = ListedColormap([one])
    bar = (lambda *a, **k: None) if one else colorbar
    ztitle = axis_title({}, table.get("yTitle") or "Z", table.get("yUnits") or "")
    bold = "bold" if graph.get("boldTitles", True) else "normal"
    xa, ya = graph.get("x") or {}, graph.get("y") or {}
    if len(x) < 2 or len(y) < 2 or not np.isfinite(Z).any():
        ax.text(0.5, 0.5, "Enter X down the first column, Y values as the column titles, and Z in the cells", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB", wrap=True)
        return fig, ax, None, []
    X, Y = np.meshgrid(x, y)
    fits = []
    if overlays:
        from . import analysis
        for ov in overlays:
            try:
                fits += [analysis.run(ov["kind"], table, ov.get("sets", []), ov.get("options", {})).get("surface")]
            except Exception:
                pass
    fits = [f for f in fits if f]
    if kind == "bars3d":  # D47: a bar per cell, coloured by its Z
        from . import three
        from matplotlib import colors as mc
        ax = three.axes3d(fig, ax)
        H = Z.T  # rows along X, the Y values across
        norm = mc.Normalize(float(np.nanmin(Z)), float(np.nanmax(Z)))
        three.bars(ax, H, cmap(norm(np.nan_to_num(H))), [f"{v:g}" for v in x], [f"{v:g}" for v in y], size, look)
        from matplotlib import cm
        bar(fig, cm.ScalarMappable(norm=norm, cmap=cmap), ax, graph, ztitle, {"fontweight": bold}, shrink=0.6, pad=0.12)
        three.view(ax, graph)
    elif kind == "waterfall3d":  # D49: one curve per Y value (a spectrum per time), set back in depth
        from . import three
        ax = three.axes3d(fig, ax)
        iy = matrix_grid(table, True)[3]  # 0.6.21 (#136): each curve's data set: hidden ones left out, a colour of its own kept
        st, cl = graph.get("sets") or [], palette(graph, len(table["sets"]))
        own = [None if one or not (k < len(st) and (st[k] or {}).get("color")) else st[k]["color"] for k in iy]
        shown = np.array([style_of(graph, k, cl)["show"] for k in iy], bool)
        if not shown.any():
            raise ValueError("Every curve is hidden: show one on Format Graph › Plot.")
        fills = [style_of(graph, k, cl)["alpha"] for k, s in zip(iy, shown) if s]  # 0.6.30 (#136): each curve's own fill opacity
        m = three.waterfall(ax, x, y[shown], Z[shown], cmap, look, [c for c, s in zip(own, shown) if s], fills)
        bar(fig, m, ax, graph, axis_title(ya, "Y", ""), {"fontweight": bold}, shrink=0.6, pad=0.12)
        three.view(ax, graph)
        ax.set_zlabel((graph.get("z") or {}).get("title") or ztitle, fontweight=bold, labelpad=2)  # 0.6.18 (#134): its own Z title
    elif kind in ("surface", "wireframe"):
        from . import three
        ax = three.axes3d(fig, ax)
        Zm = np.ma.masked_invalid(Z)
        if graph.get("shadows"):  # D46: under the surface, so drawn first
            three.shadows(ax, X, Y, Z, cmap)
        if kind == "surface":  # D46: lit unless the graph asks for flat colours
            # 0.6.35 (#142): contour lines on the surface; 0.6.38 (#154): drawn into it, so the parts behind it are hidden
            lv = None
            if look.get("surfaceContours") and np.isfinite(Z).sum() >= 4:  # 0.6.42 (DP-032): gaps no longer turn every line off
                lv = contour_levels(look.get("levelsList"), int(graph.get("levels") or 12), Z)
                if not isinstance(lv, list):  # a number of levels: matplotlib's round values, as on a contour map
                    from matplotlib.ticker import MaxNLocator
                    lv = [v for v in MaxNLocator(lv + 1).tick_values(float(np.nanmin(Z)), float(np.nanmax(Z))) if np.nanmin(Z) < v < np.nanmax(Z)]
            m = three.surface(ax, X, Y, Z, cmap, bool(graph.get("flat")), look, lv)
            if graph.get("contourBelow"):  # 0.5.17 (D69): its contour map on the floor
                from .diagrams import contour_below
                contour_below(ax, X, Y, np.ma.filled(np.ma.masked_invalid(Z), np.nan), cmap, int(graph.get("levels") or 12))
            bar(fig, m, ax, graph, ztitle, {"fontweight": bold}, shrink=0.6, pad=0.12)
        else:  # 0.6.12 (D76): its colour, line width, opacity and density from the Plot page
            ax.plot_wireframe(X, Y, Zm, color=one or (graph.get("sets") or [{}])[0].get("color") or "#0072B2", linewidth=float(look.get("lineWidth") or 0.8),
                              alpha=look.get("alpha"), **three.strides(look))
        for f in fits:
            ax.plot_wireframe(*np.meshgrid(f["x"], f["y"]), np.array(f["z"]), color="#D55E00", linewidth=0.6, alpha=0.8)
        three.view(ax, graph)
        if kind == "wireframe":  # the surface's colour bar carries the Z title
            ax.set_zlabel((graph.get("z") or {}).get("title") or ztitle, fontweight=bold, labelpad=2)
    else:
        from .three import edges
        if kind == "heatmap":  # 0.6.12 (D76): cell borders, opacity and each cell's value
            # 0.6.35 (#142): a log colour scale (`colorLog`, positive values), the colours centred on `centerValue`,
            # square cells (`aspect` "square"), the values' `decimals` and `labelSize`
            from matplotlib import colors as mc
            lo_, hi_ = float(np.nanmin(Z)), float(np.nanmax(Z))
            norm = None
            if look.get("colorLog") and lo_ > 0:
                norm = mc.LogNorm(lo_, hi_)
            elif isinstance(look.get("centerValue"), (int, float)) and lo_ < look["centerValue"] < hi_:
                norm = mc.TwoSlopeNorm(float(look["centerValue"]), lo_, hi_)
            lw, ec = edges(look, 0.0, "face")
            m = ax.pcolormesh(X, Y, np.ma.masked_invalid(Z), cmap=cmap, norm=norm, shading="nearest", edgecolors=ec if lw else "face", linewidth=lw, alpha=look.get("alpha"))
            if look.get("aspect") == "square":
                ax.set_aspect(abs((x[-1] - x[0]) / max(len(x) - 1, 1)) / (abs((y[-1] - y[0]) / max(len(y) - 1, 1)) or 1.0))
            if look.get("values"):
                from matplotlib.colors import to_rgb
                dec = look.get("decimals")
                fmt = (lambda v: f"{v:.{int(dec)}f}") if isinstance(dec, (int, float)) and 0 <= dec <= 6 else (lambda v: f"{v:.3g}")
                for (i, j), v in np.ndenumerate(Z):
                    if np.isfinite(v):
                        r, g_, b_ = to_rgb(m.to_rgba(v))
                        ax.text(x[j], y[i], fmt(v).replace("-", "−"), ha="center", va="center", fontsize=lsz(look, size * 0.6), color="#000000" if 0.299 * r + 0.587 * g_ + 0.114 * b_ > 0.55 else "#FFFFFF")
        else:  # 0.6.12 (D76): filled, lines only, or both; the lines' colour and width; their values written on them
            X, Y, Z = smoothed(X, Y, Z, look.get("smooth"))  # 0.6.35 (#142): a finer grid through a smooth surface
            lv = contour_levels(look.get("levelsList"), int(graph.get("levels") or 12), Z)
            mode = look.get("contour") or ""
            lw = float(look.get("lineWidth") or (0.8 if mode == "lines" else 0.4))
            if mode == "lines":
                m = ax.contour(X, Y, Z, levels=lv, cmap=None if one else cmap, colors=one or None, linewidths=lw, alpha=look.get("alpha"))
                cs = m
            else:
                m = ax.contourf(X, Y, Z, levels=lv, cmap=cmap, alpha=look.get("alpha"))
                e = look.get("edge") or ""
                cs = None if mode == "filled" or e == "none" else ax.contour(X, Y, Z, levels=m.levels, colors=e or "#FFFFFF", linewidths=lw, alpha=1.0 if e else 0.6)
            if look.get("negDash") and cs is not None:  # 0.6.28 (#142): levels below zero dashed
                cs.set_linestyles(["--" if v < 0 else "-" for v in cs.levels])
            if look.get("labels") and cs is not None:  # 0.6.35 (#142): their size and every nth line labelled (`labelEvery`)
                dec = look.get("decimals")
                ev = int(look["labelEvery"]) if isinstance(look.get("labelEvery"), (int, float)) and look["labelEvery"] >= 1 else 1
                ax.clabel(cs, cs.levels[::ev], fontsize=lsz(look, size * 0.6), fmt=f"%.{int(dec)}f" if isinstance(dec, (int, float)) and 0 <= dec <= 6 else "%.3g")
        for f in fits:
            cs = ax.contour(*np.meshgrid(f["x"], f["y"]), np.array(f["z"]), levels=8, colors="#222222", linewidths=0.8, linestyles="--")
            ax.clabel(cs, fontsize=size * 0.6, fmt="%.3g")
        bar(fig, m, ax, graph, ztitle, {"fontweight": bold})
        for side in ("top", "right"):
            ax.spines[side].set_visible(True)
    in3d = kind in ("surface", "wireframe", "bars3d", "waterfall3d")  # 3D titles a little smaller and closer, so they fit
    lab = {"fontweight": bold, **({"fontsize": size * 0.85, "labelpad": -1} if in3d else {})}
    ax.set_xlabel(axis_title(xa, table.get("xTitle") or "X", table.get("xUnits") or ""), **lab)
    ax.set_ylabel(axis_title(ya, "Y", ""), **lab)
    if in3d:  # 0.6.35 (#142): the box's `zoom` (fills more of the canvas), Z exaggerated (`zScale` ×) and the walls' colour
        ax.tick_params(labelsize=size * 0.8, pad=0)
        zf = min(5.0, max(0.1, float(look["zScale"]))) if isinstance(look.get("zScale"), (int, float)) and look["zScale"] > 0 else 1.0
        zm = min(1.6, max(0.4, float(look["zoom"]))) if isinstance(look.get("zoom"), (int, float)) else 0.76
        ax.set_box_aspect((4, 4, 3 * zf), zoom=zm)
        if look.get("wallColor"):
            for a_ in (ax.xaxis, ax.yaxis, ax.zaxis):
                a_.pane.set_facecolor(look["wallColor"]); a_.pane.set_alpha(None)
    for a, lim in ((xa, ax.set_xlim), (ya, ax.set_ylim)) if kind != "bars3d" else ():
        if own_range(a):
            lim(*own_range(a))
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    return fig, ax, None, []


def survival_figure(fig, ax, table, graph, colors, size):
    """Kaplan-Meier curves (D9): a staircase per group from 100 %, a tick at each censored subject, 95 % CI shaded when the error is "ci"."""
    from .survival import km, steps, subjects
    points, risk = [], []
    # 0.6.33 (#141): censor marks' `censorSymbol` ("" a tick, or any symbol, "none") and `censorSize` (×); Y as a
    # proportion (`yScale` "fraction") or percent; the CI band's opacity (`alpha`); dotted lines to each median (`medianLines`)
    look = graph.get("plot") or {}
    u = 1.0 if look.get("yScale") == "fraction" else 100.0
    cs = look.get("censorSymbol") or ""
    csz = float(look["censorSize"]) if isinstance(look.get("censorSize"), (int, float)) and look["censorSize"] > 0 else 1.0
    band = float(look["alpha"]) if isinstance(look.get("alpha"), (int, float)) and 0 <= look["alpha"] <= 1 else 0.15
    for k in range(len(table["sets"])):
        st = style_of(graph, k, colors)
        t, e = subjects(table, k)
        if not st["show"] or not len(t):
            continue
        risk.append((table["sets"][k].get("title") or f"Data set {chr(65 + k)}", st["color"], np.asarray(t, float)))
        rows = km(t, e)
        xs, ys = steps(rows)
        ys = [y * u / 100 for y in ys]
        label = table["sets"][k].get("title") or f"Data set {chr(65 + k)}"
        ax.plot(xs, ys, drawstyle="steps-post", color=st["color"], linewidth=st["width"] * 1.2, linestyle=st["dash"], label=label, zorder=3)
        if graph.get("error") == "ci":
            lo, hi = [u] + [u * r[6] for r in rows], [u] + [u * (r[7] if math.isfinite(r[7]) else r[6]) for r in rows]
            ax.fill_between(xs, lo, hi, step="post", color=st["color"], alpha=band, linewidth=0, zorder=2)
        cx = [r[0] for r in rows if r[3]]
        if cs != "none":
            ax.plot(cx, [u * r[4] for r in rows if r[3]], linestyle="none", marker={"plus": "+", "cross": "x"}.get(cs) or (SYMBOLS.get(cs, "|") or "|") if cs else "|", markersize=st["size"] * 0.9 * csz, markeredgewidth=1.0,
                    color=st["color"], markerfacecolor="none" if cs else st["color"], zorder=4)
        if look.get("medianLines"):  # the first time the curve reaches 50 % or below
            med = next((r[0] for r in rows if r[4] <= 0.5), None)
            if med is not None:
                ax.plot([0, med, med], [u / 2, u / 2, 0], color=st["color"], linestyle=":", linewidth=0.9, zorder=2.5)
        points += [[k, r[0], u * r[4], r[1], 0.0, 0.0] for r in rows]
    graph = {**graph, "y": {"auto": False, "min": 0, "max": 1.05 * u, **{a: b for a, b in (graph.get("y") or {}).items() if a in ("step", "grid", "minor", "title")}}} if (graph.get("y") or {}).get("auto", True) else graph
    axes(ax, table, graph, points)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    lg = graph.get("legend") or {}
    leg = ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0) if lg.get("loc") == "outside" and len(points) and lg.get("show", True) else \
        ax.legend(loc=LEGEND.get(lg.get("loc", "best"), "best"), frameon=False) if legend_for(lg, len({p[0] for p in points})) else None
    if not points:
        ax.text(0.5, 0.5, "Enter each subject's time in X and 1 (event) or 0 (censored) in its group", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
    elif graph.get("atRisk"):
        at_risk(ax, risk, size)
    return fig, ax, leg, points


def at_risk(ax, groups, size):
    """0.4.43 (D42): the number at risk under the X axis: for each group (in its colour), how many subjects are still
    followed (time ≥ t) at each tick of the X axis."""
    lo, hi = ax.get_xlim()
    ticks = [x for x in ax.xaxis.get_majorticklocs() if lo - 1e-9 <= x <= hi + 1e-9]
    fs = size * 0.8
    top = size * 3.4 + (size * 1.3 if ax.get_xlabel() else 0)  # below the tick numbers and the axis title, in points
    ax.annotate("Number at risk", (0, 0), xycoords="axes fraction", xytext=(0, -top), textcoords="offset points", ha="left", va="top", fontsize=fs, fontweight="bold", color="#333333")
    for i, (name, col, t) in enumerate(groups):
        y = -(top + fs * 1.5 * (i + 1))
        ax.annotate(name[:18], (0, 0), xycoords="axes fraction", xytext=(-6, y), textcoords="offset points", ha="right", va="top", fontsize=fs, color=col)
        for x in ticks:
            ax.annotate(str(int(np.sum(t >= x - 1e-12))), (x, 0), xycoords=("data", "axes fraction"), xytext=(0, y), textcoords="offset points", ha="center", va="top", fontsize=fs, color=col)


def estimation_figure(fig, ax, table, graph, colors, size):
    """0.4.43 (D43): an estimation plot of two groups: each value of both on the left, and on the right, on its own axis
    whose zero is the first group's mean, the mean difference (B − A) with its 95 % CI (Welch's t)."""
    from scipy import stats as sst
    from .analysis import values
    shown = [k for k in ordered(graph, list(range(len(table["sets"])))) if style_of(graph, k, colors)["show"]]
    cells = {k: values(table, k) for k in shown}
    data = [(k, np.array([v for v, _ in cells[k]], float)) for k in shown]
    data = [(k, v) for k, v in data if len(v)][:2]
    if len(data) < 2:
        ax.text(0.5, 0.5, "An estimation plot compares two groups: enter values in two data sets", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB", wrap=True)
        return fig, ax, None, []
    points, names = [], []
    look = graph.get("plot") or {}  # 0.6.23 (#135): the effect, its CI level, the gap before it, the right axis
    gap = float(look["gap"]) if isinstance(look.get("gap"), (int, float)) and 0.6 <= look["gap"] <= 4 else 1.6
    xe = 1 + gap  # where the effect stands
    span = max(float(np.ptp(np.concatenate([v for _, v in data]))), 1e-12) * 1.15
    plot_h, plot_w = max(20, graph.get("height") or 60) * 2.835 * 0.7, max(20, graph.get("width") or 80) * 2.835 * 0.65  # points
    for i, (k, v) in enumerate(data):
        st = style_of(graph, k, colors)
        dot = st["size"] * 1.05  # a dot's size in points, as on column graphs: its height in Y units, its width in X units
        xs = i + swarm(v, dot / plot_h * span, dot / plot_w * 3.7, 0.33)
        mark_dots(ax, k, xs, v, [list(c) for _, c in cells[k]])
        ax.plot(xs, v, linestyle="none", marker=SYMBOLS.get(st["symbol"], "o") or "o", markersize=st["size"], color=st["color"], markerfacecolor=rgba(st["face"] or st["color"], st["malpha"]) if st["mfilled"] else "none", zorder=3)
        m = float(v.mean())
        eff = look.get("effect") or ""  # the line marks what the effect compares, and reaches it when they share units
        ax.hlines(float(np.median(v)) if eff == "median" else m, i - 0.32, i + 0.32 if eff in ("cohen", "hedges") else xe + 0.05, color=st["color"], linewidth=0.8, linestyle=":", zorder=1)
        points.append([k, float(i), m, len(v), float(v.std(ddof=1)) if len(v) > 1 else 0.0, 0.0])
        names.append(table["sets"][k].get("title") or f"Data set {chr(65 + k)}")
    (ka, a), (kb, b) = data
    level = float(look["level"]) if isinstance(look.get("level"), (int, float)) and 0.5 <= look["level"] < 1 else 0.95
    d, lo_, hi_, what, zero = estimation_effect(a, b, look.get("effect") or "", level)
    ax.set_xticks([0, 1], names)
    ax.set_xlim(-0.6, xe + 0.5)
    ax.tick_params(axis="x", length=0)
    axes(ax, table, graph, [[0, 0, float(min(a.min(), b.min()))]], only_y=True)
    lo, hi = ax.get_ylim()
    ax2 = ax.twinx()
    if zero is not None:  # a difference in the data's units: zero at the first group's mean (or median)
        ax2.set_ylim(lo - zero, hi - zero)
    else:  # a standardised effect has its own scale: zero and the whole interval in view
        top, bot = max(0.0, hi_ if math.isfinite(hi_) else d), min(0.0, lo_ if math.isfinite(lo_) else d)
        pad = 0.15 * ((top - bot) or 1.0)
        ax2.set_ylim(bot - pad, top + pad)
    y2 = graph.get("y2") or {}
    rg = own_range(y2)
    if rg:
        ax2.set_ylim(rg[0] if rg[0] is not None else ax2.get_ylim()[0], rg[1] if rg[1] is not None else ax2.get_ylim()[1])
    for side in ("top", "left"):
        ax2.spines[side].set_visible(False)
    err = [[d - lo_], [hi_ - d]] if math.isfinite(lo_) and math.isfinite(hi_) else None
    ax2.errorbar([xe], [d], yerr=err, fmt="o", color="#222222", markersize=size * 0.55, capsize=graph.get("cap", 3), elinewidth=1.2, zorder=4)
    ax2.axhline(0, color="#8D9AAB", linewidth=0.6, zorder=0)
    pc = f"{100 * level:g}%"
    ax2.set_ylabel(y2.get("title") or (f"{what[0]} ({names[1]} − {names[0]})"[:60] + f"\n({what[1]}, {pc} CI)"), fontsize=size * 0.9)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    points.append([-1, xe, d + zero if zero is not None else float("nan"), 0, 0.0, 0.0])
    return fig, ax, None, points


def estimation_effect(a, b, how, level):
    """0.6.23 (#135): an estimation plot's effect of B against A with its CI at `level`: (effect, low, high, (name,
    method), the right axis's zero in data units or None for a standardised effect). "" the mean difference (Welch's
    t); "median" the median difference (percentile bootstrap, 4000 resamples, seed 1); "cohen" Cohen's d and "hedges"
    Hedges' g (pooled SD; the normal approximation of Hedges & Olkin 1985 for the CI)."""
    from scipy import stats as sst
    na, nb, q = len(a), len(b), 0.5 + level / 2
    nan = float("nan")
    if how == "median":
        d = float(np.median(b) - np.median(a))
        rng = np.random.default_rng(1)
        boot = np.median(b[rng.integers(0, nb, (4000, nb))], 1) - np.median(a[rng.integers(0, na, (4000, na))], 1)
        lo, hi = (float(x) for x in np.quantile(boot, [1 - q, q]))
        return d, lo, hi, ("Median difference", "bootstrap"), float(np.median(a))
    if how in ("cohen", "hedges"):
        if na < 2 or nb < 2:
            return nan, nan, nan, ("Cohen's d" if how == "cohen" else "Hedges' g", "pooled SD"), None
        sp = math.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
        d = float((b.mean() - a.mean()) / sp) if sp > 0 else nan
        se = math.sqrt((na + nb) / (na * nb) + d * d / (2 * (na + nb))) if math.isfinite(d) else nan
        j = 1 - 3 / (4 * (na + nb) - 9) if how == "hedges" else 1.0
        z = float(sst.norm.ppf(q))
        return d * j, (d - z * se) * j, (d + z * se) * j, ("Cohen's d" if how == "cohen" else "Hedges' g", "pooled SD"), None
    d = float(b.mean() - a.mean())
    if na > 1 and nb > 1:
        va, vb = a.var(ddof=1) / na, b.var(ddof=1) / nb
        df = (va + vb) ** 2 / (va ** 2 / (na - 1) + vb ** 2 / (nb - 1)) if va + vb > 0 else 1.0
        h = float(sst.t.ppf(q, df)) * math.sqrt(va + vb)
    else:
        h = nan
    return d, d - h, d + h, ("Difference", "mean, Welch"), float(a.mean())




def own_range(a, log=False):
    """0.6.18 (#134): an axis's own range: (min, max) with None for a side left automatic, or None when it has none (Automatic
    ticked, nothing typed, or a range that is empty or below zero on a log axis). A lone minimum or maximum counts."""
    if a.get("auto", True):
        return None
    ok = lambda v: v if isinstance(v, (int, float)) and math.isfinite(v) and (not log or v > 0) else None
    lo, hi = ok(a.get("min")), ok(a.get("max"))
    if (lo is None and hi is None) or (lo is not None and hi is not None and hi <= lo):
        return None
    return lo, hi


def shown_rows(rows, graph):
    """0.4.16 (#60), 0.6.18 (#134): the rows a graph shows, in its own order: [(row, title)] without the hidden ones
    (`rowHide`), sorted by `rowOrder` (rows it does not name keep their place after those it does)."""
    hide, order = set(graph.get("rowHide") or []), list(graph.get("rowOrder") or [])
    return sorted([x for x in rows if x[0] not in hide], key=lambda x: (order.index(x[0]) if x[0] in order else len(order) + x[0]))


def grouped_figure(fig, ax, table, graph, overlays, colors, size):
    """A grouped table: one group of bars (or dots, stacked bars, lines) per row, one colour per data
    set; or a heat map of the means (rows × data sets)."""
    from .groups import cells
    from scipy import stats as sst
    kind, err = graph.get("column") or "bars", graph.get("error", "sd")
    if kind not in ("bars", "stacked", "percent", "scatter", "lines", "heatmap", "box", "violin"):
        kind = "bars"
    each = graph.get("points", "mean") == "each"
    rows, cv = cells(table)
    rows = shown_rows(rows, graph)  # 0.4.16 (#60): this graph's own order of the rows, and rows it hides
    shown = ordered(graph, [k for k in range(len(table["sets"])) if style_of(graph, k, colors)["show"]])
    if kind == "percent":  # stacked to 100 % of each row: of the data sets shown (0.6.18, #131), rows hidden left out
        tot = {r: sum(sum(cv.get((k, r), [])) for k in shown) for r, _ in rows}
        cv = {(k, r): [100 * sum(v) / tot[r]] for (k, r), v in cv.items() if tot.get(r)}
        kind, err, pct = "stacked", "none", True
    else:
        pct = False
    names = [table["sets"][k].get("title") or f"Data set {chr(65 + k)}" for k in shown]
    labels = [lab for _, lab in rows]
    points, pos, tops, leg = [], {}, {}, None
    if not rows or not shown:
        ax.text(0.5, 0.5, "Enter values in the data table", transform=ax.transAxes, ha="center", va="center", color="#8D9AAB")
        return fig, ax, None, points
    look = graph.get("plot") or {}  # 0.6.25 (#139): the Data Sets page's options for grouped graphs
    if kind == "heatmap":
        M = np.array([[np.mean(cv[(k, r)]) if cv.get((k, r)) else np.nan for k in shown] for r, _ in rows])
        across, down = names, labels
        if look.get("swap"):  # rows across, data sets down
            M, across, down = M.T, labels, names
        cmap = colormap(graph)
        im = ax.imshow(M, cmap=cmap, aspect="equal" if look.get("aspect") == "square" else "auto")
        dark = lambda v: (lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])(cmap(im.norm(v))) < 0.5  # 0.4.60: by the cell's own colour
        dec = look.get("decimals")
        fmt = (lambda v: f"{v:.{int(dec)}f}") if isinstance(dec, (int, float)) and 0 <= dec <= 6 else (lambda v: f"{v:.3g}")
        tc = look.get("textColor") or ""  # "" by the cell, "none", or a colour
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if math.isfinite(M[i, j]) and tc != "none":
                    ax.text(j, i, fmt(M[i, j]).replace("-", "−"), ha="center", va="center", fontsize=lsz(look, size * 0.8), color=tc or ("white" if dark(M[i, j]) else "black"))  # 0.6.32: its own size
        if look.get("edge") and look["edge"] != "none":  # borders between the cells
            ew = float(look["edgeWidth"]) if isinstance(look.get("edgeWidth"), (int, float)) else 1.0
            for i in range(M.shape[0] + 1):
                ax.axhline(i - 0.5, color=look["edge"], linewidth=ew)
            for j in range(M.shape[1] + 1):
                ax.axvline(j - 0.5, color=look["edge"], linewidth=ew)
        ax.set_xticks(range(len(across)), across); ax.set_yticks(range(len(down)), down)
        for sd in ax.spines.values():
            sd.set_visible(False)
        bold = "bold" if graph.get("boldTitles", True) else "normal"
        xt, yt = (graph.get("x") or {}).get("title"), (graph.get("y") or {}).get("title")  # 0.6.25 (#139): the axes' own titles
        if xt:
            ax.set_xlabel(xt, fontweight=bold)
        if yt:
            ax.set_ylabel(yt, fontweight=bold)
        colorbar(fig, im, ax, graph, axis_title({}, table.get("yTitle", ""), table.get("yUnits", "")), {"fontweight": bold}, shrink=0.85)
        if graph.get("title") and graph.get("showTitle", True):
            ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
        return fig, ax, None, points
    if kind == "stacked" and look.get("reverseStack"):  # 0.6.25 (#139): the last data set at the bottom
        shown, names = shown[::-1], names[::-1]
    n = len(shown)
    cluster = 1 - gap_of(graph)  # 0.4.40: the gap between groups (20 % of each row's space unless set)
    w = cluster / n if kind != "stacked" else 0.62 * width_of(graph)
    X = Slots(graph.get("arrange") == "sets" and kind in ("bars", "scatter", "box", "violin"), len(rows), n, w, cluster)
    w = X.w
    off = min(0.3, max(0.0, float(look["lineOffset"]))) if isinstance(look.get("lineOffset"), (int, float)) else 0.0
    by_row = look.get("colorBy") == "row" and X.by_set and kind == "bars"  # 0.6.32 (#139): by data set, each row in its own colour
    rowcols = palette(graph, max(r for r, _ in rows) + 1) if by_row else None
    base = np.zeros(len(rows))
    allv = [0.0]
    spots = {}  # 0.4.42 (D40): data set → table column (a subject) → [(x, value)] across the rows
    if kind in ("box", "violin"):
        return grouped_shapes(fig, ax, table, graph, overlays, colors, size, kind, rows, cv, shown, names, labels, w, each, X)
    for j, k in enumerate(shown):
        st = style_of(graph, k, colors)
        col, mk = st["color"], SYMBOLS.get(st["symbol"], "o") or "o"
        xs, ms_, es, bs, rs = [], [], [], [], []
        for i, (r, _) in enumerate(rows):
            v = np.asarray(cv.get((k, r), []), float)
            if not len(v):
                continue
            sd = float(v.std(ddof=1)) if len(v) > 1 else 0.0
            sem = sd / math.sqrt(len(v)) if len(v) > 1 else 0.0
            m, lo, hi = spread(v, err) if err != "none" else (float(v.mean()), 0.0, 0.0)
            # 0.6.32 (#139): lines a little apart (`offset`, a share of a row's space) so their error bars don't overlap (`lineOffset`)
            x = i + (j - (n - 1) / 2) * off if kind == "lines" else i if kind == "stacked" else X(i, j)
            b0 = base[i] if kind == "stacked" else 0.0
            xs.append(x); ms_.append(m + b0); es.append((lo, hi)); bs.append(b0); rs.append(r)
            pos[(k, r)] = x
            tops[x] = max(tops.get(x, -np.inf), m + b0 + hi, float(v.max()) + b0 if kind != "stacked" else m + b0)
            points.append([k, float(x), m, len(v), sd, sem])
            allv += list(v)
            if kind == "stacked":
                base[i] += m
            if kind == "bars":
                bar_label(ax, x, m + (hi if err != "none" and graph.get("errorDir", "both") != "down" else 0) if not each else max(m + hi, float(v.max())), m, len(v), graph, size)
            if graph.get("joinReps") and kind in ("bars", "scatter"):
                spots.setdefault(k, {})
                cc = cell_cols(table, k, r)
                for q, c in enumerate(cc if len(cc) == len(v) else []):  # where each subject's value is drawn (as the dots below)
                    spots[k].setdefault(c, []).append((x + ((q - (len(v) - 1) / 2) * min(w / max(len(v), 1), 0.05) if each else 0.0), float(v[q])))
            if each and kind in ("bars", "scatter"):
                dx = x + (np.arange(len(v)) - (len(v) - 1) / 2) * min(w / max(len(v), 1), 0.05)
                mark_dots(ax, k, dx, v, [[r, c] for c in cell_cols(table, k, r)])
                ax.plot(dx, v, linestyle="none", marker=mk, markersize=st["size"] * 0.6,
                        markerfacecolor="white", markeredgecolor=rgba(st["medge"] or st["base"], st["mealpha"]), zorder=3)
        if not xs:
            continue
        lab = names[j]
        d = graph.get("errorDir", "both")
        yerr = [[0 if d == "up" else e[0] for e in es], [0 if d == "down" else e[1] for e in es]] if err != "none" else None
        if kind == "bars":
            inner = min(0.8, max(0.0, float(look["gap"]))) if isinstance(look.get("gap"), (int, float)) else None  # 0.6.25: the gap between a group's bars
            fills = [rgba(rowcols[r % len(rowcols)], 0.85 if st["alpha"] is None else st["alpha"]) for r in rs] if by_row else rgba(st["fill"], 0.85 if st["alpha"] is None else st["alpha"]) if st["filled"] else "none"
            for bar in ax.bar(xs, ms_, width=w * (1 - inner if inner is not None else min(0.92 * width_of(graph), 1.0)), color=fills, edgecolor=[rowcols[r % len(rowcols)] for r in rs] if by_row else rgba(st["edge"], st["ealpha"]), linewidth=1.0, label=None if by_row else lab, zorder=1):
                hatched(bar, st)
            if by_row and j == 0:  # the legend names the rows, not the data sets
                for r, rl in rows:
                    ax.bar([0], [0], width=0, color=rowcols[r % len(rowcols)], label=rl)
            if yerr:
                ax.errorbar(xs, ms_, yerr=yerr, fmt="none", ecolor=st["err"] or "#222222", elinewidth=1.0, capsize=graph.get("cap", 3), zorder=2)
        elif kind == "stacked":  # 0.6.18 (#134): each data set's fill, strength, border and pattern, as grouped bars
            for bar in ax.bar(xs, [m - b for m, b in zip(ms_, bs)], bottom=bs, width=w, color=rgba(st["fill"], 1.0 if st["alpha"] is None else st["alpha"]) if st["filled"] else "none",
                              edgecolor=rgba(st["edge"], st["ealpha"]) if st["edge"] != st["fill"] else "white", linewidth=0.6, label=lab, zorder=1):
                hatched(bar, st)
            if graph.get("barLabels") in ("mean", "both", "n"):  # 0.6.18 (#134): each segment's value (or %) inside it, where it fits
                span = max([sum(float(np.mean(cv[(q, r)])) for q in shown if cv.get((q, r))) for r, _ in rows] + [1e-12])  # the tallest stack
                for x_, m_, b_ in zip(xs, ms_, bs):
                    h_ = m_ - b_
                    # 0.6.32 (#139): the smallest segment labelled (`labelMin`, % of the tallest stack, 6) and the labels' size
                    if h_ >= (float(look["labelMin"]) if isinstance(look.get("labelMin"), (int, float)) else 6.0) / 100 * (100.0 if pct else span):
                        ax.text(x_, b_ + h_ / 2, f"{h_:.0f}%" if pct else f"{h_:.3g}", ha="center", va="center", fontsize=lsz(look, size * 0.75), color="white", zorder=4)
        else:
            if kind == "lines" and graph.get("errorBand") and yerr:  # 0.6.25 (#139): the error as a shaded band (it was ignored here)
                ax.fill_between(xs, [m - e for m, e in zip(ms_, yerr[0])], [m + e for m, e in zip(ms_, yerr[1])], color=st["color"], alpha=0.18, linewidth=0, zorder=1)
                yerr = None
            ax.errorbar(xs, ms_, yerr=yerr, marker=mk, markersize=st["size"], linestyle=st["dash"] if kind == "lines" else "none", color=col,  # 0.6.32: its line style markerfacecolor=rgba(st["face"] or col, st["malpha"]) if st["mfilled"] else "none",
                        markeredgecolor=rgba(st["medge"] or st["base"], st["mealpha"]), ecolor=st["err"] or st["base"], elinewidth=1.0, capsize=graph.get("cap", 3), linewidth=st["width"], label=lab, zorder=3)
    for k, subjects in spots.items():  # 0.4.42 (D40): one thin line per subject, through its values row after row
        st = style_of(graph, k, colors)
        for c, pts in subjects.items():
            if len(pts) > 1:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color=st["color"], alpha=0.45, linewidth=0.8, zorder=2.5)
    if kind == "stacked" and look.get("totals") and not pct:  # 0.6.25 (#139): each stack's total above it
        for i in range(len(rows)):
            if base[i]:
                ax.annotate(f"{base[i]:.3g}".replace("-", "−"), (i, base[i]), xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=size * 0.75, zorder=4)
        allv.append(float(base.max()) * 1.08)
    group_axis(ax, labels, names, n, X)
    axes(ax, table, graph, [[0, 0, float(min(allv))]] + ([[0, 0, float(max(allv))]] if kind == "stacked" and look.get("totals") else []), only_y=True)
    if pct:
        ax.set_ylabel((graph.get("y") or {}).get("title") or "% of row", fontweight="bold" if graph.get("boldTitles", True) else "normal")
        ax.set_ylim(0, 100)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    lg = graph.get("legend") or {}
    if legend_for(lg, len(rows) if by_row else n):
        leg = ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0) if lg.get("loc") == "outside" or (pct and lg.get("loc", "best") == "best") else ax.legend(loc=LEGEND.get(lg.get("loc", "best"), "best"), frameon=False)
    if overlays and points and kind not in ("stacked", "lines"):
        draw_overlays(ax, table, graph, overlays, size, colors, pos, tops)
    return fig, ax, leg, points


def group_axis(ax, labels, names, n, X):
    """The X axis of a grouped graph: one name per row (by row: under each cluster), or (0.4.39, #72, by data set) the row
    names under every box and each data set's name centred under its block, on a second line placed by `place_blocks`."""
    R = len(labels)
    if X.by_set:
        ax.set_xticks([X(i, j) for j in range(n) for i in range(R)], labels * n)
        ax.set_xlim(-0.6, n * (R + 1) - 1.4)
        side = isinstance(ax, Turn)
        sec = ax._ax.secondary_yaxis("left") if side else ax.secondary_xaxis("bottom")
        (sec.set_yticks if side else sec.set_xticks)([X(0, j) + (R - 1) / 2 for j in range(n)], names)
        sec.tick_params(length=0)
        sec.spines["left" if side else "bottom"].set_visible(False)
        for t in (sec.get_yticklabels() if side else sec.get_xticklabels()):
            t.set_fontweight("bold")
        (ax._ax if side else ax)._blocks = sec
    else:
        ax.set_xticks(range(R), labels)
        ax.set_xlim(-0.6, R - 0.4)
    ax.tick_params(axis="x", length=0)


def place_blocks(ax):
    """0.4.39 (#72): the data sets' names go just below the row names, however tall those are (tilted or not)."""
    sec = getattr(ax, "_blocks", None)
    if sec is None:
        return
    fig = ax.figure
    try:
        r = fig.get_figure(root=True).canvas.get_renderer() if hasattr(fig, "get_figure") else fig.canvas.get_renderer()
        side = getattr(fig.get_figure(root=True) if hasattr(fig, "get_figure") else fig, "datum_turned", False)
        size = lambda ts: max(((t.get_window_extent(r).width if side else t.get_window_extent(r).height) for t in ts if t.get_text()), default=0.0) * 72 / fig.dpi
        h = size(ax.get_yticklabels() if side else ax.get_xticklabels())
        hb = size(sec.get_yticklabels() if side else sec.get_xticklabels())
    except Exception:
        return
    sec.tick_params(pad=3.5 + h + 2)
    # 0.4.63 (#77): the axis title goes below the data sets' names, not on their line
    real = getattr(ax, "_ax", ax)
    lab = real.yaxis if side else real.xaxis
    lab.labelpad = lab.labelpad + 2 + hb


class Slots:
    """Where each (row i, data set j) goes on a grouped graph: by row, a cluster per row with the data sets side by side
    (as before); by data set (0.4.39, #72), a block per data set with its rows side by side and a box's width between
    blocks. `w` is the width of one box or bar."""

    def __init__(self, by_set, rows, n, w, cluster=0.8):
        self.by_set, self.R, self.n, self.cluster = by_set, rows, n, cluster
        self.w = 0.8 if by_set else w

    def __call__(self, i, j):
        return j * (self.R + 1) + i if self.by_set else i - self.cluster / 2 + self.w * (j + 0.5)


def width_of(graph):
    """0.4.40: the bars' width as a share of normal (Format Graph › Bar width, 20–200 %; empty: 100 %)."""
    v = graph.get("barWidth")
    return min(max(float(v), 20.0), 200.0) / 100 if v not in (None, "", 0) else 1.0


def gap_of(graph):
    """0.4.40: the gap between the groups of a grouped graph, as a share of each group's space (0–80 %; empty: 20 %)."""
    v = graph.get("groupGap")
    return min(max(float(v), 0.0), 80.0) / 100 if v not in (None, "") else 0.2


def grouped_shapes(fig, ax, table, graph, overlays, colors, size, kind, rows, cv, shown, names, labels, w, each, X=None):
    """0.4.16 (#60): a grouped table as box-and-whisker plots or violins: one per data set in each row's group, in the
    data set's fill and border colours, each value on top when shown; a legend of the data sets."""
    from matplotlib.patches import Patch
    X = X or Slots(False, len(rows), len(shown), w)
    points, pos, tops, allv, handles = [], {}, {}, [0.0], []
    for j, k in enumerate(shown):
        st = style_of(graph, k, colors)
        mk = SYMBOLS.get(st["symbol"], "o") or "o"
        a = 0.3 if st["alpha"] is None else st["alpha"]
        face, edge = rgba(st["fill"], a), rgba(st["edge"], st["ealpha"])
        for i, (r, _) in enumerate(rows):
            v = np.asarray(cv.get((k, r), []), float)
            if not len(v):
                continue
            x = X(i, j)
            pos[(k, r)], tops[x] = x, float(v.max())
            sd = float(v.std(ddof=1)) if len(v) > 1 else 0.0
            points.append([k, float(x), float(np.median(v) if kind == "box" else v.mean()), len(v), sd, sd / math.sqrt(len(v)) if len(v) > 1 else 0.0])
            allv += list(v)
            if kind == "box" or len(v) < 3 or np.ptp(v) == 0:
                bx = draw_box(ax, v, x, w * 0.7, graph, not each, zorder=1,
                           boxprops={"facecolor": face, "edgecolor": edge}, medianprops={"color": edge, "linewidth": 1.6},
                           whiskerprops={"color": edge}, capprops={"color": edge}, flierprops={"markeredgecolor": st["color"], "markersize": 3})
                for box in bx["boxes"]:
                    hatched(box, st)
            else:
                vp = ax.violinplot(v, [x], widths=w * 0.9, showextrema=False)
                for body in vp["bodies"]:
                    body.set_facecolor(face); body.set_edgecolor(edge); hatched(body, st)
                q1, med, q3 = np.percentile(v, [25, 50, 75])
                ax.vlines(x, q1, q3, color=edge, linewidth=3, zorder=2)
                ax.plot(x, med, "o", color="white", markeredgecolor=edge, markersize=3.5, zorder=3)
            if each:
                xs = x + swarm(v, (max(allv) - min(allv) or 1) * 0.02, w * 0.08, w * 0.3)
                mark_dots(ax, k, xs, v, [[r, c] for c in cell_cols(table, k, r)])
                ax.plot(xs, v, linestyle="none", marker=mk, markersize=st["size"] * 0.5, markerfacecolor=rgba(st["face"] or st["color"], 0.9 if st["malpha"] is None else st["malpha"]) if st["mfilled"] else "none",
                        markeredgecolor=rgba(st["medge"] or st["base"], 0.9 if st["mealpha"] is None else st["mealpha"]), markeredgewidth=0.6, zorder=3)
        handles.append(hatched(Patch(facecolor=face, edgecolor=edge, linewidth=1.2, label=names[j]), st))
    group_axis(ax, labels, names, len(shown), X)
    axes(ax, table, graph, [[0, 0, float(min(allv))]], only_y=True)
    if graph.get("title") and graph.get("showTitle", True):
        ax.set_title(graph["title"], fontweight="bold", fontsize=size * 1.15)
    lg, leg = graph.get("legend") or {}, None
    if legend_for(lg, len(shown)):
        leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, borderaxespad=0) if lg.get("loc") == "outside" \
            else ax.legend(handles=handles, loc=LEGEND.get(lg.get("loc", "best"), "best"), frameon=False)
    if overlays and points:
        draw_overlays(ax, table, graph, overlays, size, colors, pos, tops)
    return fig, ax, leg, points


def geometry(fig, ax, leg):
    """Plot area, legend and limits in points from the top-left of the figure."""
    w, h = fig.get_size_inches() * 72
    fig.canvas.draw()
    r = fig.canvas.get_renderer()

    def box(b):
        return [b.x0, h - b.y1, b.x1, h - b.y0]
    lim = lambda a: {"plot": box(a.get_window_extent(r)), "xlim": list(a.get_xlim()), "ylim": list(a.get_ylim()), "xlog": a.get_xscale() == "log", "ylog": a.get_yscale() == "log"}
    out = {"w": w, "h": h, "all": box(ax.get_tightbbox(r)), "legend": box(leg.get_window_extent(r)) if leg else None, **lim(ax)}
    # 0.4.83 (#96): every legend's box, the plot box its Custom place is measured in, and which legend it is
    ls = getattr(fig, "_datum_legends", None) or ([(leg, leg.axes, 0)] if leg else [])
    out["legends"] = [{"box": box(L.get_window_extent(r)), "ref": box(Span(span_of(A)) if span_of(A) else A.get_window_extent(r)), "group": g_} for L, A, g_ in ls if L.figure is not None]
    if getattr(fig, "_broken", None):  # 0.4.80 (#93): each part of a broken axis, so the cursor reads both
        from matplotlib.transforms import Bbox
        ps = plot_axes(fig)
        out["parts"] = [lim(a) for a in ps]
        out["span"] = box(Bbox.union([a.get_window_extent(r) for a in ps]))
    return out


def render(table, graph, overlays=()):
    """SVG text and geometry for the window."""
    with matplotlib.rc_context(rc_for(graph)):
        fig, ax, leg, points = figure(table, graph, overlays)
        g = geometry(fig, ax, leg)
        buf = io.StringIO()
        fig.savefig(buf, format="svg", metadata={"Date": None, "Creator": "Datum Plot"})
    n = len(table.get("sets") or [])
    zg = {}
    if table.get("kind") == "matrix" and (graph.get("column") or "contour") in ("contour", "heatmap"):  # 0.5.22 (#104): Z at the cursor
        gx, gy, Z = matrix_grid(table)
        if 0 < len(gx) * len(gy) <= 250000:
            zg = {"zgrid": {"x": [float(v) for v in gx], "y": [float(v) for v in gy], "z": [[float(v) if math.isfinite(v) else None for v in row] for row in np.asarray(Z, float)],
                            "nearest": graph.get("column") == "heatmap"}}
    is3d = any(getattr(a, "name", "") == "3d" for a in fig.axes)
    cols = palette(graph, n)  # each data set's colour as drawn, for Format Graph
    # 0.4.19 (#65): each drawn value with its cell, for hovering one point (at most 20 000, enough for any graph read by eye)
    dts = [d for d in getattr(fig, "datum_dots", []) if math.isfinite(d[1]) and math.isfinite(d[2])][:20000]
    view = getattr(fig, "_view", None)
    if view:  # 0.6.21: back to the table's own data sets and columns, for hovering
        sm, cm = view
        def back(m, i):
            return m[i] if isinstance(i, int) and 0 <= i < len(m) else i
        dts = [[back(sm, d[0]), *d[1:4], *(back(cm, c) for c in d[4:5])] for d in dts]
        points = [[back(sm, p[0]), *p[1:]] if p else p for p in points]
    return {"svg": buf.getvalue(), "points": [p if all(math.isfinite(v) for v in p[1:3]) else None for p in points], "colors": [style_of(styled(graph), k, cols)["color"] for k in range(n)], "dots": dts,
            "handles": getattr(fig, "datum_handles", []), "entries": getattr(fig, "_legend_entries", []), "entryLabels": getattr(fig, "_legend_labels", []), "is3d": is3d, **zg, **g}


LETTERS = {"A": lambda i: chr(65 + i), "a": lambda i: chr(97 + i), "(a)": lambda i: f"({chr(97 + i)})", "none": lambda i: ""}


_PASS1 = {}  # 0.6.6 (#121): each panel's first pass (its axes' places), by graph, data and panel size


def floor_text(fig, least):
    """0.6.37 (#150): on a layout, no text of a 3D graph (its numbers, axis titles, colour bar, legend, notes) smaller
    than `least` pt, the layout's font size: 3D graphs draw their text at 70–90 % of the font size so it fits the box,
    which left them smaller than the flat graphs beside them. Flat graphs keep theirs (their text is the font size)."""
    from matplotlib.text import Text
    if not least or not any(getattr(a, "name", "") == "3d" for a in fig.axes):
        return
    for a in fig.axes:
        for which in ("x", "y", "z") if getattr(a, "name", "") == "3d" else ("x", "y"):
            axis = getattr(a, f"{which}axis", None)
            ticks = axis.get_major_ticks() if axis is not None else []  # made if not drawn yet (a 3D Z axis's are not)
            size = ticks[0].label1.get_fontsize() if ticks else None
            if size is not None and size < least:
                a.tick_params(axis=which, labelsize=least)
                if getattr(a, "name", "") == "3d":  # bigger numbers in the same box: fewer of them (unless a step was set),
                    from matplotlib.ticker import AutoLocator, MaxNLocator  # and the axis title further out
                    if type(axis.get_major_locator()) is AutoLocator:
                        axis.set_major_locator(MaxNLocator(nbins=3))
                    axis.labelpad = max(axis.labelpad, least * 0.45)
    for tx in fig.findobj(Text):
        if tx.get_text() and tx.get_fontsize() < least:
            tx.set_fontsize(least)


def page(layout, panels, fmt="svg", path=None, dpi=300, cmyk=False):
    """A page layout (F1, F2): graphs, text and panel letters at their places in millimetres.
    `panels` maps a graph id (as text) to {table, graph, overlays}. Each graph is drawn twice: once on
    its own at its panel size (constrained layout finds where its axes go), then into its place on the
    page with those positions, so the page stays vector (SVG, PDF, EPS) with text as text."""
    from matplotlib.gridspec import GridSpec
    W, H = max(20.0, float(layout.get("width") or 180)), max(20.0, float(layout.get("height") or 120))
    base = {"font": layout.get("font") or "Arial", "fontSize": layout.get("fontSize") or 8}
    fig = Figure(figsize=(W * MM, H * MM), dpi=72)
    FigureCanvasAgg(fig)
    fig.patch.set_facecolor("white")
    style, n = LETTERS.get(layout.get("letters", "A"), LETTERS["A"]), 0
    cursors = []  # 0.5.16 (D51): what a linked cursor reads on each XY panel
    placed = []  # 0.5.21 (#101): the graph panels, to keep their titles inside them
    items = sorted(layout.get("items") or [], key=lambda it: bool(it.get("inset")))  # insets on top
    def strip(f, it):
        """A stacked panel above another keeps its X axis but drops its title and numbers (D12)."""
        if it.get("hideX"):
            for a in f.axes:
                a.set_xlabel("")
                a.tick_params(axis="x", which="both", labelbottom=False)
    # Pass 1: each graph alone at its panel size; constrained layout says where its axes go.
    done = []
    for it in items:
        x, y, w, h = (float(it.get(k) or 0) for k in ("x", "y", "w", "h"))
        p = panels.get(str(it.get("graph"))) if it.get("kind") != "text" else None
        if it.get("kind") == "text" or not p or w < 10 or h < 10:
            done.append((it, None, None))
            continue
        g = {**p["graph"], "width": w, "height": h}
        if layout.get("oneFont"):  # 0.6.6 (#118): the layout's font for every graph on it (else each graph keeps its own)
            g["font"] = base["font"]
        if layout.get("oneSize") and float(layout.get("fontSize") or 0) > 0:  # 0.6.17 (#118): the layout's size for every graph
            g["fontSize"] = float(layout["fontSize"])
        else:
            g["fontSize"] = max(float(g.get("fontSize") or 10), float(layout.get("fontSize") or 0))  # posters and slides: text that reads from afar
        if it.get("inset"):  # smaller text in an inset
            g["fontSize"] = max(5.0, float(g.get("fontSize") or 10) * 0.75)
        # 0.6.37 (#150): a 3D graph's least text size on the page (an inset's own, smaller one there)
        least = float(layout.get("fontSize") or 0)
        g["_least"] = (g["fontSize"] if it.get("inset") else least) if least > 0 else 0
        # 0.6.18 (#144): the graph's own text sizes (title, axis titles, numbers, legend) keep their proportion to its font size
        ratio = float(g["fontSize"]) / (float(p["graph"].get("fontSize") or 10) or 10)
        if abs(ratio - 1) > 1e-9:
            for key in ("titleSize", "axisTitleSize", "tickSize", "legendSize", "sigSize"):
                if float(g.get(key) or 0) > 0:
                    g[key] = float(g[key]) * ratio
        # 0.6.6 (#121): the first pass depends only on the graph, its data and the panel's size (not on where the panel is),
        # so it is kept: moving a panel or editing another one no longer draws every graph twice again
        key = json.dumps([p["table"], g, p.get("overlays", []), {k: v for k, v in it.items() if k not in ("x", "y")}], sort_keys=True, default=str)
        pos = _PASS1.get(key)
        if pos is None:
            with matplotlib.rc_context(rc_for(g)):
                one, *_ = figure(p["table"], g, p.get("overlays", []))
                strip(one, it)
                floor_text(one, g.get("_least"))
                one.canvas.draw()
            pos = [list(a.get_position().bounds) for a in one.axes]
            _PASS1[key] = pos
            while len(_PASS1) > 64:
                _PASS1.pop(next(iter(_PASS1)))
        done.append((it, g, [list(b) for b in pos]))
    # Align the plot frames of panels in the same column (left and right) and row (bottom and top).
    if layout.get("align", True):
        frames = [(it, pos) for it, g, pos in done if pos and not it.get("inset")]
        def margins(it, pos):
            x0 = min(b[0] for b in pos); x1 = max(b[0] + b[2] for b in pos); y0 = min(b[1] for b in pos); y1 = max(b[1] + b[3] for b in pos)
            return x0 * it["w"], (1 - x1) * it["w"], y0 * it["h"], (1 - y1) * it["h"], (x0, x1, y0, y1)
        m = {id(it): margins(it, pos) for it, pos in frames}
        target = {}
        for key, idx in ((lambda it: (round(it["x"]), round(it["w"])), (0, 1)), (lambda it: (round(it["y"]), round(it["h"])), (2, 3))):
            groups = {}
            for it, _ in frames:
                groups.setdefault(key(it), []).append(it)
            for grp in groups.values():
                for i in idx:
                    v = max(m[id(it)][i] for it in grp)
                    for it in grp:
                        target.setdefault(id(it), list(m[id(it)][:4]))[i] = v
        for it, pos in frames:
            l, r, b_, t = target[id(it)]
            x0, x1, y0, y1 = m[id(it)][4]
            nx0, nx1, ny0, ny1 = l / it["w"], 1 - r / it["w"], b_ / it["h"], 1 - t / it["h"]
            sx, sy = (nx1 - nx0) / max(x1 - x0, 1e-9), (ny1 - ny0) / max(y1 - y0, 1e-9)
            for bb in pos:
                bb[:] = [nx0 + (bb[0] - x0) * sx, ny0 + (bb[1] - y0) * sy, bb[2] * sx, bb[3] * sy]
    # Pass 2: every item into its place on the page.
    for it, g, pos in done:
        x, y, w, h = (float(it.get(k) or 0) for k in ("x", "y", "w", "h"))
        if it.get("kind") == "text":
            with matplotlib.rc_context(rc_for(base)):
                # 0.5.23 (#109): its own font, and turned by `angle` degrees (anticlockwise) about the middle of its box
                kw = {"fontsize": float(it.get("size") or base["fontSize"]), "fontweight": "bold" if it.get("bold") else "normal", **({"fontfamily": it["font"]} if it.get("font") else {})}
                ang = float(it.get("angle") or 0) % 360
                if ang:
                    tx = fig.text((x + w / 2) / W, 1 - (y + h / 2) / H, it.get("text", ""), ha="center", va="center", rotation=ang, rotation_mode="anchor", **kw)
                else:
                    tx = fig.text(x / W, 1 - y / H, it.get("text", ""), ha="left", va="top", wrap=True, **kw)
                if styled_text(tx.get_text()) is not None:  # 0.4.84 (#96): **bold**, *italic*, ^sup^, ~sub~ in a page's text too
                    tx.set_text(styled_text(tx.get_text())); tx.set_math_fontfamily("custom")
            continue
        if pos is None:
            continue
        p = panels[str(it.get("graph"))]
        with matplotlib.rc_context(rc_for(g)):
            sf = fig.add_subfigure(GridSpec(1, 1, figure=fig)[0])
            sf.bbox_relative.set_points(np.array([[x / W, 1 - (y + h) / H], [(x + w) / W, 1 - y / H]]))  # its place on the page
            figure(p["table"], g, p.get("overlays", []), fig=sf)
            floor_text(sf, g.get("_least"))
            if fmt in ("svg", "pdf", "eps") and path:  # exports only: the window's page stays as drawn
                rasterize(sf, g)
            if it.get("inset") and not it.get("noCard"):  # a white card over the graph below (0.4.81, #96: or none)
                sf.patch.set_alpha(1); sf.patch.set_facecolor("white"); sf.patch.set_edgecolor("#3A4655"); sf.patch.set_linewidth(0.6)
            else:
                sf.patch.set_alpha(0)
            strip(sf, it)
            for a, b in zip(sf.axes, pos):
                a.set_position(b)
            # 0.6.4 (#120): every flat XY graph (its style is usually "scatter", Points and lines); before, only a graph
            # with no style at all, so the cursor showed nothing on most layouts
            if p["table"].get("kind") in ("xy", "sheet") and pos and not g.get("polar") and g.get("column") not in ("waterfall", "ribbon3d", "wall3d"):
                b = pos[0]
                ax0 = sf.axes[0]
                sets = []
                cols = palette(g, len(p["table"]["sets"]))
                tb = p["table"]
                if tb.get("kind") == "sheet":
                    from .sheet import sheet_view
                    tb = sheet_view(tb)
                for k, pts in enumerate(stats.summarize(tb)):
                    st = style_of(g, k, cols)
                    if st["show"] and pts and not (g.get("sets") or [{}] * (k + 1))[k:k + 1] == [{"show": False}]:
                        q = sorted((pp["x"], centre_of(pp, g.get("error", "sd"))) for pp in pts if pp["x"] is not None)
                        sets.append({"name": tb["sets"][k].get("title") or f"Data set {chr(65 + k)}", "color": st["color"], "x": [a_ for a_, _ in q], "y": [b_ for _, b_ in q]})
                box = lambda b: [(x + b[0] * w) / W, (y + (1 - b[1] - b[3]) * h) / H, (x + (b[0] + b[2]) * w) / W, (y + (1 - b[1]) * h) / H]
                at = {id(a): q for a, q in zip(sf.axes, pos)}
                brk = getattr(ax0, "_datum_break", None)
                # 0.6.9 (#120): on a broken axis the cursor crosses every part: one reading per part of an X break,
                # one line through both parts of a Y break
                if brk and brk[0] == "x" and id(brk[1]) in at and id(brk[2]) in at:
                    parts = [(box(at[id(a)]), a) for a in brk[1:]]
                elif brk and brk[0] == "y" and id(brk[1]) in at and id(brk[2]) in at:
                    u, v = box(at[id(brk[1])]), box(at[id(brk[2])])
                    parts = [([min(u[0], v[0]), min(u[1], v[1]), max(u[2], v[2]), max(u[3], v[3])], ax0)]
                else:
                    parts = [(box(b), ax0)]
                for bx, a in parts:
                    cursors.append({"box": bx, "xlim": list(map(float, a.get_xlim())), "log": a.get_xscale() == "log", "sets": sets})
            placed.append(sf)
            lab = "" if it.get("inset") else style(n)
            if lab:
                # 0.6.6 (#118): panel letters in the layout's font (before, the graph's, as they are drawn with it)
                sf.text(0.0, 1.0, lab, ha="left", va="top", fontsize=float(layout.get("letterSize") or 10), fontweight="bold", fontfamily=rc_for(base)["font.family"])
            n += 0 if it.get("inset") else 1
    keep_titles_in(fig, placed)
    with matplotlib.rc_context(rc_for(base)):
        buf = io.BytesIO() if fmt != "svg" or path else io.StringIO()
        save_fmt = "png" if fmt == "tiff" and cmyk else fmt
        fig.savefig(buf, format=save_fmt, dpi=dpi, metadata={"Creator": "Datum Plot"} if save_fmt in ("png", "svg", "pdf") else None,
                    **({"pil_kwargs": {"compression": "tiff_lzw"}} if save_fmt == "tiff" else {}))
    if fmt == "svg" and not path:
        return {"svg": buf.getvalue(), "w": W / 25.4 * 72, "h": H / 25.4 * 72, "cursors": cursors}
    data = buf.getvalue()
    if fmt == "tiff" and cmyk:
        data = cmyk_tiff(data, dpi)
    if path:
        write_bytes(path, data)
        return {"path": path, "bytes": len(data)}
    return {"data": base64.b64encode(data).decode()}


def keep_titles_in(fig, panels):
    """0.5.21 (#101): a panel whose title or subtitle sticks out of its top (a long wrapped title over a small graph,
    3D ones above all) has its plot made shorter by that much, so the titles stay inside the panel."""
    tall = [sf for sf in panels if any(a.get_title() or any(getattr(t, "datum_subtitle", False) for t in a.texts) for a in sf.axes)]
    if not tall:
        return
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    for sf in tall:
        tops = [a.title.get_window_extent(r).y1 for a in sf.axes if a.get_title()] + [t.get_window_extent(r).y1 for a in sf.axes for t in a.texts if getattr(t, "datum_subtitle", False)]
        over = max(tops) + 2 - sf.bbox.y1 if tops else 0
        if over <= 0 or sf.bbox.height <= 0:
            continue
        boxes = [a.get_position().bounds for a in sf.axes]
        hi = max(b[1] + b[3] for b in boxes)
        s = max(0.3, (hi - over / sf.bbox.height) / hi)  # every plot of the panel squeezed down toward its bottom
        for a, (x0, y0, w, h) in zip(sf.axes, boxes):
            a.set_position([x0, y0 * s, w, h * s])


def cmyk_tiff(png, dpi):
    """A CMYK TIFF (LZW) from a PNG, as many journals ask for print (G3)."""
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB").convert("CMYK")
    out = io.BytesIO()
    im.save(out, format="TIFF", compression="tiff_lzw", dpi=(dpi, dpi))
    return out.getvalue()


def export(table, graph, fmt, path=None, dpi=300, transparent=False, overlays=(), cmyk=False):
    """Writes the graph as png, svg, pdf, eps or tiff; without a path returns base64 (for the clipboard)."""
    with matplotlib.rc_context(rc_for(graph)):
        fig, *_ = figure(table, graph, overlays)
        if fmt in ("svg", "pdf", "eps"):
            rasterize(fig, graph)
        if not transparent:
            fig.patch.set_alpha(1)
            fig.patch.set_facecolor("white")
        meta = {"Creator": "Datum Plot"} if fmt in ("png", "svg", "pdf") else None
        buf = io.BytesIO()
        fig.savefig(buf, format="png" if fmt == "tiff" and cmyk else fmt, dpi=dpi, transparent=transparent and not cmyk, metadata=meta, **({"pil_kwargs": {"compression": "tiff_lzw"}} if fmt == "tiff" and not cmyk else {}))
    data = buf.getvalue()
    if fmt == "tiff" and cmyk:
        data = cmyk_tiff(data, dpi)
    if path:
        write_bytes(path, data)
        return {"path": path, "bytes": len(data)}
    return {"data": base64.b64encode(data).decode()}
