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


# ---------- Life Sciences › Compare Dose–Response Curves (K4) ----------
MOLAR = {"m": 1e9, "mm": 1e6, "µm": 1e3, "um": 1e3, "μm": 1e3, "nm": 1.0, "pm": 1e-3}  # to nM
MASS = {"g/l": 1e6, "mg/l": 1e3, "mg/ml": 1e6, "µg/ml": 1e3, "ug/ml": 1e3, "μg/ml": 1e3, "µg/l": 1.0, "ug/l": 1.0, "ng/ml": 1.0}  # to ng/mL (= µg/L)
DOSE = ("dose", "conc", "concentration", "concn")
HUNDRED = ("vehicle", "dmso", "untreated", "negative", "no drug", "solvent")
ZERO = ("blank", "background", "positive", "full inhibition", "max inhibition", "kill")


def compound_of(head):
    """A response column's compound: its heading without a replicate number ("Drug A rep 2", "Drug A_2" → "Drug A")."""
    return re.sub(r"[\s_\-]*(?:rep(?:licate)?|r|#)?[\s_\-]*\d+$", "", str(head or "").strip(), flags=re.I).strip(" _-") or str(head or "").strip()


def dose_unit(h):
    u = unit_of(h).replace(" ", "")
    if u in MOLAR:
        return "molar", MOLAR[u], u
    if u in MASS:
        return "mass", MASS[u], u
    return ("", 1.0, u) if not u else (None, 1.0, u)


def dose_study(paths, o):
    """Compare Dose–Response Curves: every file read by its headings (a dose column; response columns grouped into
    compounds by name, replicates numbered; or the file is one compound); doses brought to one unit (nM, or ng/mL for
    masses); optionally each file normalised to its own controls; one XY table of all compounds with an IC50/EC50 fit
    of each and, with two or more, the comparison of their IC50s; the X axis logarithmic."""
    norm = o.get("normalize") or "none"
    groups, status, kind_seen = {}, [], set()
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0]
        try:
            sh = next((s for s in read_file(p)["sheets"] if s["rows"]), None)
            if not sh:
                raise ValueError("no data")
            head, cols = numeric_table(sh["rows"])
            if not cols or not head:
                raise ValueError("no column headings (name the dose column, e.g. Dose (nM), and the responses)")
            dj = [j for j, h in enumerate(head) if any(w == name_key(h) or name_key(h).startswith(w) for w in DOSE)]
            if len(dj) != 1:
                raise ValueError("no dose column (a heading such as Dose or Concentration)" if not dj else "two columns could be the dose")
            dj = dj[0]
            kind, f, u = dose_unit(head[dj])
            if kind is None:
                raise ValueError(f"the dose unit “{u}” is not known (nM, µM, M; ng/mL, µg/mL, mg/L…)")
            if kind:
                kind_seen.add(kind)
            if len(kind_seen) > 1:
                raise ValueError("molar and mass concentrations cannot share one axis; use one kind of unit")
            dose = np.asarray(cols[dj], float) * f
            shown = (re.search(r"[([{]([^)\]}]*)[)\]}]", head[dj]) or [None, u])[1].strip()  # as written
            notes = [f"dose in {shown}, shown in {'nM' if kind == 'molar' else 'ng/mL'}"] if kind and f != 1.0 else ([] if kind else ["the dose column has no unit"])
            resp = [(j, h) for j, h in enumerate(head) if j != dj]
            lower = lambda h: name_key(h)
            hund = [j for j, h in resp if any(w in lower(h) for w in HUNDRED)]
            zero = [j for j, h in resp if any(w in lower(h) for w in ZERO)]
            data = [(j, h) for j, h in resp if j not in hund and j not in zero]
            if not data:
                raise ValueError("no response columns besides the controls")
            z0 = h0 = None
            if norm == "controls":
                vals = lambda js: [v for j in js for v in cols[j] if v is not None and math.isfinite(v)]
                top = vals(hund) or [v for j, _ in data for d, v in zip(dose, cols[j]) if d == 0 and v is not None]
                if not top:
                    raise ValueError("normalising needs a 100 % control: a vehicle (or DMSO) column, or rows at dose 0")
                h0 = float(np.mean(top))
                z0 = float(np.mean(vals(zero))) if zero else 0.0
                notes.append(f"normalised: 0 % = {'blank mean ' + format(z0, '.4g') if zero else 'a response of 0'}, 100 % = {'vehicle' if hund else 'dose 0'} mean {h0:.4g}")
            zeros = int(np.sum(dose <= 0))
            if zeros:
                notes.append(f"{zeros} row{'s' if zeros > 1 else ''} at dose 0 left out of the curve (no place on a log axis)")
            names = list(dict.fromkeys(compound_of(h) for _, h in data))
            single = len(names) == 1
            generic = ("response", "signal", "y", "activity", "inhibition", "viability", "")
            for nm in names:
                js = [j for j, h in data if compound_of(h) == nm]
                key = base if single and name_key(nm) in generic else nm  # a file of one unnamed compound is named after the file
                reps = []
                for j in js:
                    y = np.asarray([np.nan if v is None else v for v in cols[j]], float)
                    if norm == "controls":
                        y = (y - z0) / (h0 - z0) * 100.0
                    reps.append(y)
                g = groups.setdefault(key, {"dose": [], "reps": []})
                ok = dose > 0
                g["dose"].append(dose[ok])
                g["reps"].append([r[ok] for r in reps])
            status.append([base, ", ".join(dict.fromkeys(names)), "used", "; ".join(notes) or "read as it is"])
        except (ValueError, OSError) as ex:
            status.append([base, "", "skipped", str(ex)])
    if not groups:
        raise ValueError("None of the files could be used: " + "; ".join(f"{s[0]}: {s[3]}" for s in status))
    doses = sorted({float(f"{d:.10g}") for g in groups.values() for ds in g["dose"] for d in ds})
    at = {d: i for i, d in enumerate(doses)}
    names = list(groups)
    width = {nm: max(len(r) for r in groups[nm]["reps"]) for nm in names}
    cols = [doses]
    for nm in names:
        for k in range(width[nm]):
            col = [None] * len(doses)
            for ds, reps in zip(groups[nm]["dose"], groups[nm]["reps"]):
                if k < len(reps):
                    for d, v in zip(ds, reps[k]):
                        if math.isfinite(v):
                            col[at[float(f"{d:.10g}")]] = float(f"{v:.6g}")
            cols.append(col)
    unit = "nM" if kind_seen == {"molar"} else "ng/mL" if kind_seen == {"mass"} else ""
    table = {"name": "Dose–response", "kind": "xy", "xTitle": "Dose", "xUnits": unit, "yTitle": "Response" + (" (%)" if norm == "controls" else ""), "yUnits": "%" if norm == "controls" else "",
             "rows": len(doses), "rowTitles": [], "excluded": [], "sets": [{"title": nm, "entry": "rep", "reps": width[nm]} for nm in names], "cols": cols}
    opts = {"model": o.get("model") or "4", "unit": unit, "compare": len(names) > 1, "normalize": "range" if norm == "range" else "none"}
    if norm == "controls" and o.get("fix"):
        opts.update(normalize="values", zero=0, hundred=100, fix=True)
    rows = [[nm, str(width[nm]), str(sum(1 for ds in groups[nm]["dose"] for _ in ds))] for nm in names]
    used = sum(1 for s in status if s[2] == "used")
    return {"tables": [table], "plan": [{"analysis": "ic50", "title": "IC50 / EC50", "options": opts, "graph": {"x": {"scale": "log"}}}], "status": status, "rows": rows,
            "columns": ["Compound", "Replicates", "Doses"], "summary": f"{used} of {len(status)} files used: {len(names)} compound{'s' if len(names) > 1 else ''}" + (", their IC50s compared" if len(names) > 1 else "") + "."}



# ---------- Analytical Chemistry › Calibration and Unknowns (K5) ----------
SAMPLE = ("sample", "name", "id", "vial", "label")
CONC = ("conc", "concentration", "standard", "std", "known", "amount", "spiked")
RESPONSE = ("response", "signal", "area", "absorbance", "abs", "intensity", "height", "counts", "peak", "fluorescence", "reading", "od")


def number_or_none(c):
    from .imports import number
    return number(c)


def calib_study(paths, o):
    """Calibration and Unknowns: each file's rows are standards (a known concentration; a row named Blank counts as 0)
    or unknown samples (no concentration); the sample, concentration and response columns are found by their headings
    (several response columns are replicates). One XY table: the standards (X their concentration) and the unknowns
    (one per row, X empty, the row titled by the sample), and the calibration of the standards with the unknowns read
    off it."""
    std, unk, status, unit = [], [], [], ""
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0]
        try:
            sh = next((s for s in read_file(p)["sheets"] if s["rows"]), None)
            if not sh:
                raise ValueError("no data")
            rows = [r for r in sh["rows"] if any(str(c).strip() for c in r)]
            head, body = rows[0], rows[1:]
            find = lambda words: [j for j, h in enumerate(head) if any(name_key(h) == w or name_key(h).startswith(w + " ") or name_key(h).startswith(w) for w in words)]
            cj, rj, sj = find(CONC), [j for j in find(RESPONSE)], find(SAMPLE)
            rj = [j for j in rj if j not in cj and j not in sj]
            if len(cj) != 1:
                raise ValueError("no concentration column (Concentration, Conc or Standard)" if not cj else "two columns could be the concentration")
            if not rj:
                raise ValueError("no response column (Response, Signal, Area, Absorbance…)")
            cj, sj = cj[0], (sj[0] if sj else None)
            unit = unit or (re.search(r"[([{]([^)\]}]*)[)\]}]", str(head[cj])) or [None, ""])[1].strip()  # as written
            n_std = n_unk = 0
            for i, r in enumerate(body):
                cell = lambda j: r[j] if j < len(r) else ""
                name = str(cell(sj)).strip() if sj is not None else ""
                ys = [number_or_none(cell(j)) for j in rj]
                if all(v is None for v in ys):
                    continue
                c = number_or_none(cell(cj))
                if c is None and "blank" in name.lower():
                    c = 0.0
                if c is None:
                    unk.append((name or f"{base} row {i + 2}", ys)); n_unk += 1
                else:
                    std.append((c, ys)); n_std += 1
            status.append([base, "", "used", f"{n_std} standard{'s' if n_std != 1 else ''} and {n_unk} unknown{'s' if n_unk != 1 else ''}; {len(rj)} response column{'s' if len(rj) > 1 else ''} ({', '.join(head[j] for j in rj)})"])
        except (ValueError, OSError, IndexError) as ex:
            status.append([base, "", "skipped", str(ex)])
    if len({c for c, _ in std}) < 3:
        raise ValueError("The calibration needs standards at three concentrations or more. " + "; ".join(f"{s[0]}: {s[3]}" for s in status))
    w = max(len(ys) for _, ys in std + unk)
    n = len(std) + len(unk)
    cols = [[c for c, _ in std] + [None] * len(unk)]
    for k in range(w):
        cols.append([ys[k] if k < len(ys) else None for _, ys in std] + [None] * len(unk))
    for k in range(w):
        cols.append([None] * len(std) + [ys[k] if k < len(ys) else None for _, ys in unk])
    table = {"name": "Calibration", "kind": "xy", "xTitle": "Concentration", "xUnits": unit, "yTitle": "Response", "rows": n, "excluded": [],
             "rowTitles": [""] * len(std) + [nm for nm, _ in unk], "sets": [{"title": "Standards", "entry": "rep", "reps": w}, {"title": "Unknowns", "entry": "rep", "reps": w}], "cols": cols}
    plan = [{"analysis": "calibration", "title": "Calibration", "sets": [0, 1] if unk else [0], "options": {"model": o.get("model") or "linear", "weight": o.get("weight") or "none"}}]
    return {"tables": [table], "plan": plan, "status": status, "rows": [[nm, str(sum(v is not None for v in ys))] for nm, ys in unk], "columns": ["Unknown sample", "Replicates"],
            "summary": f"{len(std)} standards at {len({c for c, _ in std})} concentrations and {len(unk)} unknown samples; their concentrations are in the Calibration result."}


# ---------- Quality › Assess a Process (K6) ----------
VALUE = ("value", "measurement", "measured", "result", "reading", "diameter", "thickness", "weight", "length", "width", "height")
GROUP = ("subgroup", "batch", "lot", "group", "shift")
SKIP = ("time", "date", "sample", "id", "operator", "part", "comment", "note")


def process_study(paths, o):
    """Assess a Process: the files in time order (as listed), each with a measurement column (found by its heading, or
    the first numeric column that is not a time, a date or an ID) and, when there is one, a subgroup column whose
    consecutive equal values form subgroups. One table with the subgroups as rows (one value per row without
    subgroups), and the process assessment against the specification limits."""
    groups, status, title = [], [], ""
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0]
        try:
            sh = next((s for s in read_file(p)["sheets"] if s["rows"]), None)
            if not sh:
                raise ValueError("no data")
            rows = [r for r in sh["rows"] if any(str(c).strip() for c in r)]
            head, body = rows[0], rows[1:]
            key = [name_key(h) for h in head]
            cell = lambda r, j: r[j] if j < len(r) else ""
            numeric = [j for j in range(len(head)) if sum(number_or_none(cell(r, j)) is not None for r in body) >= max(1, len(body) // 2)]
            vj = [j for j in numeric if any(k.startswith(w) for w in VALUE for k in [key[j]])]
            gj = [j for j in range(len(head)) if any(key[j].startswith(w) for w in GROUP)]
            vj = vj or [j for j in numeric if j not in gj and not any(key[j].startswith(w) for w in SKIP)]
            if not vj:
                raise ValueError("no measurement column (Value, Measurement, Result…)")
            vj, gj = vj[0], (gj[0] if gj else None)
            title = title or str(head[vj]).strip()
            n0, last = len(groups), object()
            for r in body:
                v = number_or_none(cell(r, vj))
                if v is None or not math.isfinite(v):
                    continue
                g_ = (base, str(cell(r, gj)).strip()) if gj is not None else object()
                if gj is not None and g_ == last:
                    groups[-1].append(v)
                else:
                    groups.append([v])
                last = g_
            got = groups[n0:]
            if not got:
                raise ValueError("no numbers in the measurement column")
            sizes = sorted({len(x) for x in got})
            how = f"{len(got)} subgroups of {sizes[0] if len(sizes) == 1 else f'{sizes[0]}–{sizes[-1]}'} by {head[gj]}" if gj is not None else f"{len(got)} individual values"
            status.append([base, "", "used", f"{sum(map(len, got))} values of {head[vj]}: {how}"])
        except (ValueError, OSError, IndexError) as ex:
            status.append([base, "", "skipped", str(ex)])
    if sum(map(len, groups)) < 10:
        raise ValueError("Assessing a process needs at least ten measurements. " + "; ".join(f"{s[0]}: {s[3]}" for s in status))
    w = max(map(len, groups))
    table = {"name": "Process", "kind": "grouped", "rows": len(groups), "excluded": [], "rowTitles": [str(i + 1) for i in range(len(groups))],
             "sets": [{"title": title or "Value", "entry": "rep", "reps": w}],
             "cols": [[None] * len(groups)] + [[x[k] if k < len(x) else None for x in groups] for k in range(w)]}
    opts = {k: o[k] for k in ("lsl", "usl", "target") if str(o.get(k, "")).strip() not in ("", "None")}
    plan = [{"analysis": "process", "title": "Process assessment", "options": opts}]
    return {"tables": [table], "plan": plan, "status": status, "rows": [], "columns": [],
            "summary": f"{sum(map(len, groups))} measurements in {len(groups)} {'subgroups' if w > 1 else 'time-ordered values'}; the capability and control chart are in the Process assessment result."}


# ---------- Astronomy › Analyze a Light Curve (K7) ----------
TIME = ("time", "bjd", "hjd", "jd", "mjd", "btjd", "date", "t ")
BRIGHT = ("mag", "flux", "rate", "counts", "brightness", "v ", "b ", "r ", "i ", "g ")
ERR = ("err", "error", "sigma", "unc", "e ", "e_", "dmag", "dflux", "σ")
FLAG = ("flag", "quality", "qual")


def light_study(paths, o):
    """Analyze a Light Curve: one file per object, with a time column (Time, BJD, HJD, JD, MJD…), a brightness column
    (a magnitude or a flux), its uncertainty (err, error, sigma…) and a quality flag when there is one (a row whose flag
    is not 0 is left out and counted). One XY table per object (the uncertainty as its SD), its light-curve analysis,
    and a reversed brightness axis for magnitudes."""
    tables, plan, status, rows = [], [], [], []
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0]
        try:
            sh = next((s for s in read_file(p)["sheets"] if s["rows"]), None)
            if not sh:
                raise ValueError("no data")
            body = [r for r in sh["rows"] if any(str(c).strip() for c in r)]
            head, body = body[0], body[1:]
            key = [name_key(h) + " " for h in head]
            pick = lambda words, skip=(): [j for j in range(len(head)) if j not in skip and any(key[j].startswith(w) for w in words)]
            tj = pick(TIME)
            ej = [j for j in range(len(head)) if j not in tj and (any(key[j].startswith(w) for w in ERR) or " err" in key[j] or "error" in key[j])]
            fj = pick(FLAG, ej)
            bj = pick(BRIGHT, tj + ej + fj) or [j for j in range(len(head)) if j not in tj + ej + fj and sum(number_or_none(r[j] if j < len(r) else "") is not None for r in body) > len(body) // 2]
            if not tj:
                raise ValueError("no time column (Time, BJD, HJD, JD, MJD…)")
            if not bj:
                raise ValueError("no brightness column (a magnitude or a flux)")
            tj, bj = tj[0], bj[0]
            ej = next((j for j in ej if j not in (tj, bj)), None)
            fj = fj[0] if fj else None
            unit = o.get("unit") or ("flux" if any(w in key[bj] for w in ("flux", "rate", "count")) else "mag")
            cell = lambda r, j: r[j] if j < len(r) else ""
            pts, flagged, bad = [], 0, 0
            for r in body:
                if fj is not None and (number_or_none(cell(r, fj)) or 0) != 0:
                    flagged += 1
                    continue
                tv, yv = number_or_none(cell(r, tj)), number_or_none(cell(r, bj))
                ev = number_or_none(cell(r, ej)) if ej is not None else None
                if tv is None or yv is None or not (math.isfinite(tv) and math.isfinite(yv)):
                    bad += 1
                    continue
                pts.append((tv, yv, ev if ev is not None and math.isfinite(ev) and ev > 0 else None))
            if len(pts) < 10:
                raise ValueError(f"only {len(pts)} usable rows (at least 10 needed)")
            pts.sort()
            errs = ej is not None and all(e is not None for _, _, e in pts)
            ys = {"title": str(head[bj]).strip() or base, "entry": "msn" if errs else "rep", "reps": 3 if errs else 1}
            cols = [[a for a, _, _ in pts], [b for _, b, _ in pts]] + ([[e for _, _, e in pts], [None] * len(pts)] if errs else [])
            tables.append({"name": base, "kind": "xy", "xTitle": str(head[tj]).strip(), "yTitle": str(head[bj]).strip(), "rows": len(pts), "excluded": [], "rowTitles": [], "sets": [ys], "cols": cols})
            opts = {"unit": unit, **{k: o[k] for k in ("pmin", "pmax") if str(o.get(k, "")).strip() not in ("", "None")}}
            plan.append({"analysis": "lightcurve", "title": "Light curve", "options": opts, **({"graph": {"y": {"reverse": True}}} if unit == "mag" else {})})
            note = [f"{len(pts)} points of {head[bj]} ({'magnitude' if unit == 'mag' else 'flux'})", f"uncertainties from {head[ej]}" if errs else "no uncertainties (equal weights)" if ej is None else f"{head[ej]} incomplete: equal weights"]
            if flagged:
                note.append(f"{flagged} flagged row{'s' if flagged != 1 else ''} left out ({head[fj]} ≠ 0)")
            if bad:
                note.append(f"{bad} row{'s' if bad != 1 else ''} without a number left out")
            status.append([base, "", "used with a note" if flagged or bad else "used", "; ".join(note)])
            rows.append([base, str(len(pts)), g_(pts[-1][0] - pts[0][0])])
        except (ValueError, OSError, IndexError) as ex:
            status.append([base, "", "skipped", str(ex)])
    if not tables:
        raise ValueError("No file had a usable light curve. " + "; ".join(f"{s[0]}: {s[3]}" for s in status))
    return {"tables": tables, "plan": plan, "status": status, "rows": rows, "columns": ["Object", "Points", "Baseline"],
            "summary": f"{len(tables)} light curve{'s' if len(tables) != 1 else ''}; each table's period is in its Light curve result."}


def g_(v):
    return f"{v:.6g}"


# ---------- Analyze › Simulate Data (B55, 0.5.11) ----------
def pairs_of(s):
    out = {}
    for part in re.split(r"[;,]", str(s or "")):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = float(v.strip())
    return out


def simulate_study(paths, o):
    """Simulate Data: an XY table from an equation with chosen parameters and noise (Gaussian, constant SD or a % of Y),
    fitted with the same equation; or a column table of groups from their means, SD and n, compared by a t-test or
    ANOVA. With `runs` > 0, a Monte Carlo study: the analysis repeated on that many simulated data sets, summarised
    (each parameter's mean, SD, bias and how often its 95 % CI holds the truth; how often P < 0.05)."""
    from . import analysis
    rng = np.random.default_rng(int(o["seed"]) if str(o.get("seed", "")).strip() not in ("", "None") else None)
    kind, runs = o.get("kind", "xy"), min(int(o.get("runs") or 0), 2000)
    if kind == "groups":
        means = [float(v) for v in re.split(r"[;, ]+", str(o.get("means", ""))) if v.strip()]
        sd, n = float(o.get("sd") or 1), int(o.get("n") or 10)
        if len(means) < 2 or sd <= 0 or n < 2:
            raise ValueError("Give two or more group means, an SD above 0 and n of at least 2.")
        names = [f"Group {chr(65 + i)}" for i in range(len(means))]
        make = lambda: {"name": "Simulated groups", "kind": "column", "rows": n, "rowTitles": [], "excluded": [], "sets": [{"title": nm, "entry": "rep", "reps": 1} for nm in names],
                        "cols": [[None] * n] + [list(m + sd * rng.standard_normal(n)) for m in means]}
        an, opts = ("ttest", {"welch": True}) if len(means) == 2 else ("anova", {"posthoc": "tukey"})
        truth = {}
        what = f"{len(means)} groups of {n} (means {', '.join(g_(m) for m in means)}; SD {g_(sd)})"
    else:
        eq = str(o.get("equation", "")).split("=", 1)[-1].strip()
        truth = pairs_of(o.get("params"))
        if not eq or not truth:
            raise ValueError("Type the equation (Y = …) and its parameters' values (e.g. A=100, k=0.3).")
        x0, x1, npt, reps = float(o.get("xmin", 0)), float(o.get("xmax", 10)), int(o.get("points") or 10), int(o.get("reps") or 1)
        if npt < 3 or x1 <= x0 or not 1 <= reps <= 20:
            raise ValueError("Use at least 3 X values over a range (X to above X from), and 1 to 20 replicates.")
        noise, how = float(o.get("noise") or 0), o.get("noiseKind", "sd")
        xs = np.geomspace(x0, x1, npt) if o.get("xlog") and x0 > 0 else np.linspace(x0, x1, npt)
        m = analysis.make_model(eq)[0]
        miss = [p_ for p_ in m.param_names if p_ not in truth]
        if miss:
            raise ValueError(f"Give a value for {', '.join(miss)}.")
        y0 = np.asarray(m.eval(x=xs, **{p_: truth[p_] for p_ in m.param_names}), float) * np.ones_like(xs)
        if not np.all(np.isfinite(y0)):
            raise ValueError("The equation gives values that are not finite over this X range.")
        def make():
            ys = [y0 + (noise * np.abs(y0) / 100 if how == "pct" else noise) * rng.standard_normal(npt) for _ in range(reps)]
            return {"name": "Simulated data", "kind": "xy", "rows": npt, "rowTitles": [], "excluded": [], "xTitle": "X", "yTitle": "Y",
                    "sets": [{"title": "Simulated", "entry": "rep", "reps": reps}], "cols": [list(xs)] + [list(y) for y in ys]}
        an, opts = "fit", {"model": "custom", "equation": "Y = " + eq, "init": truth}
        what = f"Y = {eq} with {', '.join(f'{k} = {g_(v)}' for k, v in truth.items())}, {npt} X values from {g_(x0)} to {g_(x1)}" + (f" × {reps} replicates" if reps > 1 else "") + \
               (f", noise SD {g_(noise)}" if how != "pct" else f", noise {g_(noise)} % of Y")
    tables = [make()]
    plan = [{"analysis": an, "title": {"fit": "Curve fit", "ttest": "t-test", "anova": "One-way ANOVA"}[an], "options": opts}]
    status = [["Simulation", "", "used", what]]
    rows, columns, summary = [], [], f"Simulated {what}."
    if runs:
        est, cover, sig, failed = {}, {}, 0, 0
        for _ in range(runs):
            try:
                if an == "fit":
                    r = analysis.run(an, make(), [], opts)
                else:  # the same tests as the analyses (Welch's t-test; ordinary one-way ANOVA), quicker without their pictures
                    from scipy import stats as st
                    v = [np.array(c, float) for c in make()["cols"][1:]]
                    r = float(st.ttest_ind(v[0], v[1], equal_var=False).pvalue if len(v) == 2 else st.f_oneway(*v).pvalue)
            except Exception:
                failed += 1
                continue
            if an == "fit":
                for row in r["tabs"][0]["tables"][0]["rows"]:
                    if row[0] in truth and " to " in str(row[3]):
                        v = float(row[1])
                        lo, hi = (float(z) for z in row[3].split(" to "))
                        est.setdefault(row[0], []).append(v)
                        cover[row[0]] = cover.get(row[0], 0) + (lo <= truth[row[0]] <= hi)
            else:
                sig += r < 0.05
        done = runs - failed
        if an == "fit":
            columns = ["Parameter", "True value", "Mean of the estimates", "SD of the estimates", "Bias", "95% CI holds the truth"]
            rows = [[k, g_(truth[k]), g_(float(np.mean(v))), g_(float(np.std(v, ddof=1))), g_(float(np.mean(v)) - truth[k]), f"{100 * cover[k] / len(v):.1f}%"] for k, v in est.items() if len(v) > 1]
            summary += f" Monte Carlo: {done} of {runs} simulated data sets fitted."
            tables.append({"name": "Monte Carlo estimates", "kind": "column", "rows": max(len(v) for v in est.values()) if est else 0, "rowTitles": [], "excluded": [],
                           "sets": [{"title": k, "entry": "rep", "reps": 1} for k in est], "cols": [[None] * max((len(v) for v in est.values()), default=0)] + [list(v) for v in est.values()]})
            plan.append({"analysis": "describe", "title": "Estimates", "options": {}})
        else:
            columns = ["Test", "Data sets", "P < 0.05 (power)"]
            rows = [[plan[0]["title"], str(done), f"{100 * sig / max(done, 1):.1f}%"]]
            summary += f" Monte Carlo: the {plan[0]['title']} found P < 0.05 in {100 * sig / max(done, 1):.1f}% of {done} simulated data sets (the power)."
        status.append(["Monte Carlo", "", "used" if not failed else "used with a note", f"{runs} simulated data sets" + (f"; {failed} could not be analysed" if failed else "")])
    return {"tables": tables, "plan": plan, "status": status, "rows": rows, "columns": columns, "summary": summary}



# ---------- Analyze › Parametric Surface (D69, 0.5.17) ----------
def parametric_study(paths, o):
    """X(U, V), Y(U, V), Z(U, V) over a grid of U and V: a table of U, V, X, Y and Z in grid order, drawn as the
    surface (Graph Style › Parametric surface)."""
    from .fitplus import compile_rhs
    fs = []
    for k in ("x", "y", "z"):
        f, names = compile_rhs(o.get(k, ""), ("U", "V"))
        if names:
            raise ValueError(f"{k.upper()}(U, V) may use only U, V, numbers and functions (found {', '.join(names)}).")
        fs.append(f)
    def val(s, d):  # a number or an expression such as 2*pi
        f, names = compile_rhs(str(s if str(s).strip() else d), ())
        if names:
            raise ValueError(f"The ranges of U and V are numbers (pi allowed); found {', '.join(names)}.")
        return float(f({}))
    n = max(4, min(int(o.get("n") or 40), 200))
    u = np.linspace(val(o.get("u0", "0"), "0"), val(o.get("u1", "2*pi"), "2*pi"), n)
    v = np.linspace(val(o.get("v0", "0"), "0"), val(o.get("v1", "2*pi"), "2*pi"), n)
    U, V = np.meshgrid(u, v, indexing="ij")
    with np.errstate(all="ignore"):
        P = [np.asarray(f({"U": U, "V": V}), float) * np.ones_like(U) for f in fs]
    if not all(np.isfinite(p).all() for p in P):
        raise ValueError("Some points of the surface are not finite numbers over these U and V ranges.")
    cols = [U.ravel(), V.ravel(), *[p.ravel() for p in P]]
    table = {"name": "Parametric surface", "kind": "multi", "rows": n * n, "rowTitles": [], "excluded": [],
             "sets": [{"title": t_, "entry": "rep", "reps": 1} for t_ in ("U", "V", "X", "Y", "Z")], "cols": [[None] * (n * n)] + [[float(a) for a in c] for c in cols]}
    return {"tables": [table], "plan": [{"analysis": "", "graph": {"set": {"column": "param3d"}}}], "status": [["Surface", "", "used", f"X = {o.get('x')}, Y = {o.get('y')}, Z = {o.get('z')}; {n} × {n} points"]],
            "rows": [], "columns": [], "summary": f"A parametric surface of {n} × {n} points."}

KINDS = {"tensile": tensile_study, "dose": dose_study, "calib": calib_study, "process": process_study, "light": light_study, "simulate": simulate_study, "parametric": parametric_study}


def run(kind, paths, o):
    if kind not in KINDS:
        raise ValueError(f"No guided task called {kind}.")
    return KINDS[kind](paths, o or {})
