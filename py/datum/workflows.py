"""Module workflows (0.5.4 on): guided tasks that map their inputs by role and unit, check them, run the app's own
analyses and say what happened to every input. Each returns tables (and what to add to them) for the window."""
import math
import os
import re

import numpy as np

from .imports import name_key, numeric_table
from .io import read_file
from .tools import tensile_one

# ---------- Engineering & Materials › Compare Tensile Tests (K3) ----------
ROLES = {"strain": ("strain", "ε", "eps", "epsilon"), "stress": ("stress", "σ", "sigma"),
         "load": ("load", "force"), "extension": ("extension", "elongation", "displacement", "deformation", "stroke", "crosshead")}
STRESS = {"mpa": 1.0, "n/mm2": 1.0, "n/mm²": 1.0, "gpa": 1000.0, "kpa": 1e-3, "pa": 1e-6, "psi": 0.00689475729, "ksi": 6.89475729}
LOAD = {"n": 1.0, "kn": 1000.0, "mn": 1e6, "lbf": 4.44822162}
LENGTH = {"mm": 1.0, "m": 1000.0, "cm": 10.0, "µm": 1e-3, "um": 1e-3, "in": 25.4}


def unit_of(h):
    m = re.search(r"[([{]([^)\]}]*)[)\]}]", str(h or ""))
    return m.group(1).strip().lower() if m else ""


def roles(head):
    """{role: [column]} from the headings: a role's words in the name (units in brackets do not count)."""
    out = {r: [] for r in ROLES}
    for j, h in enumerate(head or []):
        k = name_key(h)
        for r, words in ROLES.items():
            if any(w in k.split() or k.startswith(w) for w in words):
                out[r].append(j)
    return out


def lot_of(name, how):
    """The lot a specimen belongs to: its file name without a trailing number ("Lot A_3" → "Lot A"), or one lot."""
    if how == "one":
        return "Specimens"
    base = re.sub(r"[\s_\-.]*(?:specimen|spec|sample|s|#)?[\s_\-.]*\d+$", "", name, flags=re.I).strip(" _-.")
    return base or "Specimens"


def specimen(path, o):
    """One specimen file: (stress MPa, strain %, note) or an error saying why it cannot be used."""
    sh = next((s for s in read_file(path)["sheets"] if s["rows"]), None)
    if not sh:
        raise ValueError("no data")
    head, cols = numeric_table(sh["rows"])
    if not cols:
        raise ValueError("no numbers")
    if not head:
        raise ValueError("no column headings, so the columns cannot be told apart (name them, e.g. Strain (%) and Stress (MPa))")
    rs, notes = roles(head), []
    pick = lambda r: rs[r][0] if len(rs[r]) == 1 else None
    for r in ROLES:
        if len(rs[r]) > 1:
            raise ValueError(f"two columns could be the {r}: {', '.join('“' + head[j] + '”' for j in rs[r])}")
    want = o.get("input") or "auto"
    ss = pick("strain") is not None and pick("stress") is not None
    le = pick("load") is not None and pick("extension") is not None
    if want == "ss" or (want == "auto" and ss):
        if not ss:
            raise ValueError("no strain and stress columns")
        e, s = np.asarray(cols[pick("strain")], float), np.asarray(cols[pick("stress")], float)
        su, eu = unit_of(head[pick("stress")]), unit_of(head[pick("strain")])
        if su and su not in STRESS:
            raise ValueError(f"stress in an unknown unit “{su}”")
        s = s * STRESS.get(su, 1.0)
        if su and su != "mpa":
            notes.append(f"stress converted from {su} to MPa")
        pct = eu == "%" or (not eu and np.nanmax(np.abs(e)) > 1.5)
        if not eu:
            notes.append(f"strain without a unit: read as {'%' if pct else 'mm/mm'}")
        e = e if pct else e * 100
        how = "stress–strain"
    elif want == "le" or (want == "auto" and le):
        if not le:
            raise ValueError("no load and extension columns (or strain and stress)")
        geo = (o.get("geometry") or {}).get(os.path.basename(path)) or {}
        area, gauge = float(geo.get("area") or o.get("area") or 0), float(geo.get("gauge") or o.get("gauge") or 0)
        if area <= 0 or gauge <= 0:
            raise ValueError("load and extension need the cross-section area and gauge length")
        f, x = np.asarray(cols[pick("load")], float), np.asarray(cols[pick("extension")], float)
        lu, xu = unit_of(head[pick("load")]) or "n", unit_of(head[pick("extension")]) or "mm"
        if lu not in LOAD or xu not in LENGTH:
            raise ValueError(f"load or extension in an unknown unit ({lu}, {xu})")
        s, e = f * LOAD[lu] / area, 100 * x * LENGTH[xu] / gauge
        how = f"load–extension (area {area:g} mm², gauge {gauge:g} mm)"
        notes.append(f"stress = load / {area:g} mm², strain = extension / {gauge:g} mm")
    else:
        found = [r for r in ROLES if rs[r]]
        raise ValueError("no strain and stress, or load and extension, columns" + (f" (found {', '.join(found)})" if found else ""))
    ok = np.isfinite(e) & np.isfinite(s)
    e, s = e[ok], s[ok]
    if len(e) < 8:
        raise ValueError(f"only {len(e)} points")
    order = np.argsort(e, kind="stable") if np.any(np.diff(e) < 0) and o.get("sort", True) else np.arange(len(e))
    return e[order], s[order], how, notes


def tensile_study(paths, o):
    """Compare Tensile Tests: every specimen file read by role and unit, its values (modulus, offset yield, UTS,
    elongation) from its own points, a status for each, and per lot one XY table of the curves on a common strain grid
    (for the graph and the lot's own tensile analysis) and, with two lots or more, column tables of E, yield and UTS."""
    off = float(o.get("offset", 0.2) or 0.2)
    specs, status = [], []
    for p in paths:
        name = os.path.splitext(os.path.basename(p))[0]
        lot = lot_of(name, o.get("lots") or "name")
        try:
            e, s, how, notes = specimen(p, o)
            r = tensile_one(e / 100, s, {"offset": off, "strain": "abs", "xmin": o.get("xmin"), "xmax": o.get("xmax")})
            if r is None:
                raise ValueError("too few points in the elastic range for a modulus")
            j = int(np.argmax(s))
            elastic = int(np.sum((np.arange(len(s)) <= j) & (s >= 0.1 * s[j]) & (s <= 0.4 * s[j]))) if o.get("xmin") is None and o.get("xmax") is None else r["n"]
            if elastic < 5:  # the modulus would rest on a handful of points (or on a range that is not elastic)
                notes.append(f"only {elastic} points in the elastic range (10–40 % of the UTS): the modulus is not reliable (record more densely, or set the fit range)")
            if r["ys"] is None:
                notes.append(f"the curve never crosses the {off:g} % offset line: no yield strength (brittle, or it ends early)")
            specs.append({"name": name, "lot": lot, "e": e, "s": s, "r": r})
            status.append([name, lot, "used with a note" if r["ys"] is None or elastic < 5 else "used", "; ".join([how] + notes)])
        except (ValueError, OSError) as ex:
            status.append([name, lot, "skipped", str(ex)])
    if not specs:
        raise ValueError("None of the files could be used: " + "; ".join(f"{s[0]}: {s[3]}" for s in status))
    lots = list(dict.fromkeys(s["lot"] for s in specs))
    tables, plan = [], []
    for lot in lots:
        mine = [s for s in specs if s["lot"] == lot]
        top = max(float(s["e"].max()) for s in mine)
        grid = np.round(np.linspace(0, top, 400), 6)
        cols = [grid.tolist()]
        for s in mine:
            y = np.interp(grid, s["e"], s["s"], left=np.nan, right=np.nan)
            cols.append([None if not math.isfinite(v) else float(f"{v:.6g}") for v in y])
        tables.append({"name": f"{lot} curves", "kind": "xy", "xTitle": "Strain", "xUnits": "%", "yTitle": "Stress", "yUnits": "MPa", "rows": len(grid),
                       "rowTitles": [], "excluded": [], "sets": [{"title": lot, "entry": "rep", "reps": len(mine)}], "cols": cols})
        plan.append({"analysis": "tensile", "title": "Tensile test", "options": {"strain": "pct", "offset": off}})
    props = [("Young's modulus", "GPa", lambda r: r["E"] / 1000), (f"Yield strength Rp{off:g}", "MPa", lambda r: r["ys"]), ("Ultimate tensile strength", "MPa", lambda r: r["uts"])]
    if len(lots) > 1:
        for title, unit, f in props:
            vals = [[f(s["r"]) for s in specs if s["lot"] == lot] for lot in lots]
            n = max(len(v) for v in vals)
            tables.append({"name": f"{title} by lot", "kind": "column", "xTitle": "", "yTitle": f"{title} ({unit})", "rows": n, "rowTitles": [], "excluded": [],
                           "sets": [{"title": lot, "entry": "rep", "reps": 1} for lot in lots],
                           "cols": [[None] * n] + [[None if i >= len(v) or v[i] is None else float(f"{v[i]:.6g}") for i in range(n)] for v in vals]})
            plan.append({"analysis": "anova" if len(lots) > 2 else "ttest", "title": "One-way ANOVA" if len(lots) > 2 else "t-test", "options": {"posthoc": "tukey"} if len(lots) > 2 else {}})
    per = [[s["name"], s["lot"], *[(f"{f(s['r']):.4g}" if f(s["r"]) is not None else "not reached") for _, _, f in props], f"{float(s['e'][-1]):.4g}"] for s in specs]
    used = sum(1 for x in status if x[2] != "skipped")
    return {"tables": tables, "plan": plan, "status": status, "rows": per, "columns": ["Specimen", "Lot", *[f"{t} ({u})" for t, u, _ in props], "Elongation at break (%)"],
            "summary": f"{used} of {len(status)} specimens used, in {len(lots)} lot{'s' if len(lots) > 1 else ''}" + (f"; {len(status) - used} skipped (see why below)" if used < len(status) else "") + "."}


KINDS = {"tensile": tensile_study}


def run(kind, paths, o):
    if kind not in KINDS:
        raise ValueError(f"No guided task called {kind}.")
    return KINDS[kind](paths, o or {})
