"""Reshaping tables (A28, 0.4.68): stack (wide → long) and unstack (long → wide), split by a group, reduce rows,
remove duplicate rows and fill gaps by interpolation. Each gives a new data table (or, split, several). Excluded
cells count as empty."""
import math

from .analysis import g, name_of, result
from .stats import set_columns, value


STATS = ["N", "Mean", "SD", "SEM", "Median", "Q1", "Q3", "Min", "Max", "Sum"]
AGG = {"mean": "mean", "sum": "sum", "count": "count", "median": "median", "min": "lowest", "max": "highest", "sd": "SD"}


def grid_of(t, c):
    """The grid column of a `columns` entry: 0 for X, else the data set's first column plus the replicate."""
    return 0 if c[1] is None else set_columns(t)[c[1]][0] + c[2]


def columns(t):
    """Every grid column of a table as (title, data set, replicate, values), the X column first when there is one."""
    ex = {tuple(e) for e in t.get("excluded", [])}
    n = int(t.get("rows") or 0)
    out = []
    if t.get("kind", "xy") == "xy":
        out.append((t.get("xTitle") or "X", None, 0, [value(t, r, 0, ex) for r in range(n)]))
    for k, (c0, w) in enumerate(set_columns(t)):
        for j in range(w):
            out.append((name_of(t, k) + (f" · {j + 1}" if w > 1 else ""), k, j, [value(t, r, c0 + j, ex) for r in range(n)]))
    return out


def table_of(t, name, kind, sets, cols, titles=None, x=None):
    """A new table: `sets` [(title, reps)], `cols` one list per grid column after X (or the placeholder column)."""
    n = max([len(c) for c in cols] + [len(x or []), len(titles or []), 1])
    pad = lambda c: [None if v is None or (isinstance(v, float) and not math.isfinite(v)) else float(v) for v in c] + [None] * (n - len(c))
    return {"name": name[:80], "kind": kind, "xTitle": t.get("xTitle", "X") if kind == "xy" else "", "xUnits": t.get("xUnits", "") if kind == "xy" else "",
            "yTitle": t.get("yTitle", "Y"), "yUnits": t.get("yUnits", ""), "rows": n, "rowTitles": list(titles or [])[:n],
            "sets": [{"title": s[:60], "entry": "rep", "reps": r} for s, r in sets], "cols": [pad(x or [])] + [pad(c) for c in cols]}


def same_kind(t, name, rows, titles=None):
    """A copy of `t` keeping only `rows` (indices, or lists of indices to average), every grid column."""
    n = max(len(c) for c in t["cols"]) if t["cols"] else 0
    ex = {tuple(e) for e in t.get("excluded", [])}
    def at(c, sel):
        if isinstance(sel, list):
            v = [value(t, r, c, ex) for r in sel]
            v = [a for a in v if a is not None]
            return sum(v) / len(v) if v else None
        return value(t, sel, c, ex)
    cols = [[at(c, s) for s in rows] for c in range(len(t["cols"]))]
    rt = t.get("rowTitles") or []
    out = {k: v for k, v in t.items() if k not in ("id", "cols", "rows", "rowTitles", "excluded", "style", "hidden", "fromMulti")}
    first = lambda s: s[0] if isinstance(s, list) else s
    return {**out, "name": name[:80], "rows": max(len(rows), 1), "cols": [c + [None] * (len(rows) - len(c)) for c in cols] if n else cols,
            "rowTitles": titles if titles is not None else [rt[first(s)] if first(s) < len(rt) else "" for s in rows], "excluded": []}


def group_codes(t, by):
    """The group of each row: the row titles (`by` "rows") or the values of variable number `by` (from 1)."""
    if by in (None, "", "rows"):
        rt = t.get("rowTitles") or []
        return [rt[r] if r < len(rt) and rt[r] else None for r in range(t["rows"])]
    k = int(by) - 1
    if not 0 <= k < len(t["sets"]):
        raise ValueError(f"There is no variable number {by}.")
    c0 = set_columns(t)[k][0]
    ex = {tuple(e) for e in t.get("excluded", [])}
    return [value(t, r, c0, ex) for r in range(t["rows"])]


def label(v):
    return v if isinstance(v, str) else g(v)


def reshape(table, ks, o):
    t, op = table, o.get("op", "stack")
    tname = t.get("name", "Data")
    kind, n = t.get("kind", "xy"), int(t.get("rows") or 0)
    tables, ans, checks = [], "", []
    if op == "stack":
        cols = [c for c in columns(t) if c[1] is not None and (not ks or c[1] in ks)]
        xcol = columns(t)[0][3] if kind == "xy" else None
        rt = t.get("rowTitles") or []
        X, G, R, V, titles = [], [], [], [], []
        for title, k, j, vals in cols:
            for r, v in enumerate(vals):
                if v is None:
                    continue
                X.append(xcol[r] if xcol else None); G.append(k + 1); R.append(r + 1); V.append(v)
                titles.append(name_of(t, k) + (f" · {rt[r]}" if kind == "grouped" and r < len(rt) and rt[r] else ""))
        if not V:
            raise ValueError("There are no values to stack.")
        sets = ([(t.get("xTitle") or "X", 1)] if xcol else []) + [("Group", 1), ("Row", 1), (t.get("yTitle") or "Value", 1)]
        data = ([X] if xcol else []) + [G, R, V]
        tables.append(table_of(t, f"{tname} stacked", "multi", sets, data, titles))
        ans = f"{len(V)} values from {len({k for _, k, _, _ in cols})} data sets, one per row; Group numbers the data sets (their names are the row titles), Row is the row they came from."
    elif op == "unstack":
        if kind not in ("multi", "sheet"):
            raise ValueError("Unstack works on a table of many variables or a worksheet: choose the variable with the values, and the one (or the row titles) that names the groups.")
        groups = group_codes(t, o.get("group") or "rows")
        vk = int(o.get("value") or len(t["sets"])) - 1
        if not 0 <= vk < len(t["sets"]):
            raise ValueError("Choose the variable that holds the values.")
        ex = {tuple(e) for e in t.get("excluded", [])}
        vals = [value(t, r, set_columns(t)[vk][0], ex) for r in range(n)]
        xs = None
        if o.get("x") not in (None, ""):
            xk = int(o["x"]) - 1
            xs = [value(t, r, set_columns(t)[xk][0], ex) for r in range(n)]
        order = []
        for gv in groups:
            if gv is not None and gv not in order:
                order.append(gv)
        if not order:
            raise ValueError("No row has a group: give the rows titles, or choose the variable that numbers the groups.")
        rt = t.get("rowTitles") or []
        names = {}
        for r, gv in enumerate(groups):  # numbered groups take a row title when all their rows share one
            if gv is not None and not isinstance(gv, str):
                names.setdefault(gv, set()).add(rt[r] if r < len(rt) else "")
        nm = lambda gv: gv if isinstance(gv, str) else (next(iter(names[gv])) if len(names.get(gv, ())) == 1 and next(iter(names[gv])) else f"Group {label(gv)}")
        if xs is not None:
            ux = sorted({x for x in xs if x is not None})
            cells = {(x, gv): [] for x in ux for gv in order}
            for r in range(n):
                if xs[r] is not None and groups[r] is not None and vals[r] is not None:
                    cells[(xs[r], groups[r])].append(vals[r])
            reps = {gv: max(1, max(len(cells[(x, gv)]) for x in ux)) for gv in order}  # each group as many replicates as it needs
            cols = [[(cells[(x, gv)] + [None] * reps[gv])[j] for x in ux] for gv in order for j in range(reps[gv])]
            tb = table_of(t, f"{tname} unstacked", "xy", [(nm(gv), reps[gv]) for gv in order], cols, x=ux)
            tb["xTitle"] = name_of(t, int(o["x"]) - 1)
            tb["yTitle"] = name_of(t, vk)
            tables.append(tb)
            ans = f"{len(order)} data sets by {name_of(t, int(o['x']) - 1)}" + (f", up to {max(reps.values())} replicates at each X" if max(reps.values()) > 1 else "") + "."
        else:
            cols = [[vals[r] for r in range(n) if groups[r] == gv and vals[r] is not None] for gv in order]
            tb = table_of(t, f"{tname} unstacked", "column", [(nm(gv), 1) for gv in order], cols)
            tb["yTitle"] = name_of(t, vk)
            tables.append(tb)
            ans = f"{len(order)} groups side by side, {max(len(c) for c in cols)} rows at most."
    elif op == "split":
        if kind in ("multi", "sheet"):
            groups = group_codes(t, o.get("group") or "rows")
            order = []
            for gv in groups:
                if gv is not None and gv not in order:
                    order.append(gv)
            if not order:
                raise ValueError("No row has a group: give the rows titles, or choose the variable that numbers the groups.")
            for gv in order[:50]:
                tables.append(same_kind(t, f"{tname} · {label(gv)}", [r for r in range(n) if groups[r] == gv]))
            ans = f"{len(tables)} tables, one per group."
        else:
            cs = set_columns(t)
            for k in (ks or range(len(t["sets"])))[:50]:
                c0, w = cs[k]
                tb = same_kind(t, f"{tname} · {name_of(t, k)}", list(range(n)))
                tb["sets"] = [dict(t["sets"][k])]
                tb["cols"] = [tb["cols"][0]] + tb["cols"][c0:c0 + w]
                tables.append(tb)
            ans = f"{len(tables)} tables, one per data set."
    elif op == "reduce":
        step = max(2, int(o.get("n") or 2))
        if o.get("how") == "mean":
            blocks = [list(range(a, min(a + step, n))) for a in range(0, n, step)]
            tables.append(same_kind(t, f"{tname} averaged by {step}", blocks))
            ans = f"{n} rows → {len(blocks)}: each the mean of {step} rows."
        else:
            keep = list(range(0, n, step))
            tables.append(same_kind(t, f"{tname} every {step}", keep))
            ans = f"{n} rows → {len(keep)}: one row in {step} kept."
    elif op == "dedupe":
        ex = {tuple(e) for e in t.get("excluded", [])}
        rt = t.get("rowTitles") or []
        if o.get("key") not in (None, ""):
            kc = set_columns(t)[int(o["key"]) - 1][0]
            sig = lambda r: (value(t, r, kc, ex),)
        else:
            sig = lambda r: tuple(value(t, r, c, ex) for c in range(len(t["cols"]))) + ((rt[r] if r < len(rt) else ""),)
        seen, keep = set(), []
        for r in range(n):
            s = sig(r)
            if all(v is None or v == "" for v in s):
                continue
            if s not in seen:
                seen.add(s); keep.append(r)
        tables.append(same_kind(t, f"{tname} without duplicates", keep))
        ans = f"{n - len(keep)} duplicate or empty rows removed; {len(keep)} left."
    elif op == "fill":
        tb = same_kind(t, f"{tname} gaps filled", list(range(n)))
        xcol = tb["cols"][0] if kind == "xy" else [float(r) for r in range(n)]
        filled = 0
        for c in range(1, len(tb["cols"])):  # every column after X (or the placeholder)
            col = tb["cols"][c]
            known = [r for r in range(n) if col[r] is not None and xcol[r] is not None]
            for r in range(n):
                if col[r] is not None or xcol[r] is None:
                    continue
                lo = [q for q in known if q < r]
                hi = [q for q in known if q > r]
                if lo and hi:
                    a, b = lo[-1], hi[0]
                    x0, x1 = xcol[a], xcol[b]
                    col[r] = col[a] + (col[b] - col[a]) * ((xcol[r] - x0) / (x1 - x0) if x1 != x0 else 0.5)
                    filled += 1
                elif o.get("ends") and (lo or hi):
                    col[r] = col[(lo or hi)[-1 if lo else 0]]
                    filled += 1
        tables.append(tb)
        ans = f"{filled} empty cells filled by straight lines between their neighbours" + (" (by X)" if kind == "xy" else " (by row)") + (", the ends by the nearest value" if o.get("ends") else "; empty cells at the ends stay empty") + "."
    elif op in ("rowstats", "colstats"):  # 0.4.69 (A29)
        cs = set_columns(t)
        use = list(ks) or list(range(len(t["sets"])))
        ex = {tuple(e) for e in t.get("excluded", [])}
        def stats_of(v):
            v = sorted(v)
            m = len(v)
            if not m:
                return [0] + [None] * (len(STATS) - 1)
            mean = sum(v) / m
            sd = math.sqrt(sum((a - mean) ** 2 for a in v) / (m - 1)) if m > 1 else None
            q = lambda p_: v[0] if m == 1 else v[int(math.floor(p_ * (m - 1)))] + (v[min(m - 1, int(math.floor(p_ * (m - 1))) + 1)] - v[int(math.floor(p_ * (m - 1)))]) * (p_ * (m - 1) % 1)
            return [m, mean, sd, sd / math.sqrt(m) if sd is not None else None, q(0.5), q(0.25), q(0.75), v[0], v[-1], sum(v)]
        if op == "rowstats":
            per = [stats_of([x for k in use for j in range(cs[k][1]) for x in [value(t, r, cs[k][0] + j, ex)] if x is not None]) for r in range(n)]
            cols = [[row[i] for row in per] for i in range(len(STATS))]
            if kind == "xy":
                tb = table_of(t, f"{tname} row statistics", "xy", [(s_, 1) for s_ in STATS], cols, x=[value(t, r, 0, ex) for r in range(n)])
            else:
                tb = table_of(t, f"{tname} row statistics", "multi", [(s_, 1) for s_ in STATS], cols, titles=t.get("rowTitles") or [])
            tables.append(tb)
            ans = f"For each of {n} rows, the statistics of {len(use)} data set{'s' * (len(use) > 1)}' values."
        else:
            per = [stats_of([x for j in range(cs[k][1]) for r in range(n) for x in [value(t, r, cs[k][0] + j, ex)] if x is not None]) for k in use]
            tables.append(table_of(t, f"{tname} column statistics", "multi", [(s_, 1) for s_ in STATS], [[row[i] for row in per] for i in range(len(STATS))], titles=[name_of(t, k) for k in use]))
            ans = f"One row per data set ({len(use)}), its statistics across."
    elif op == "pivot":
        ex = {tuple(e) for e in t.get("excluded", [])}
        key = lambda c: group_codes(t, "rows") if c in (None, "", "rows") else [value(t, r, int(c), ex) for r in range(n)]
        rk, ck = key(o.get("rows")), key(o.get("cols"))
        if o.get("value") in (None, ""):
            raise ValueError("Choose the column that holds the values.")
        vals = [value(t, r, int(o["value"]), ex) for r in range(n)]
        agg = o.get("agg") or "mean"
        rows_, cols_ = [], []
        for a, b in zip(rk, ck):
            if a is not None and a not in rows_:
                rows_.append(a)
            if b is not None and b not in cols_:
                cols_.append(b)
        if not rows_ or not cols_:
            raise ValueError("No row has both a row group and a column group.")
        if not isinstance(rows_[0], str):
            rows_.sort()
        if not isinstance(cols_[0], str):
            cols_.sort()
        cell = {}
        for a, b, v in zip(rk, ck, vals):
            if a is not None and b is not None and (v is not None or agg == "count"):
                cell.setdefault((a, b), []).append(v)
        def aggregate(v):
            v = [x for x in (v or []) if x is not None] if agg != "count" else (v or [])
            if agg == "count":
                return float(len(v))
            if not v:
                return None
            return {"sum": sum(v), "min": min(v), "max": max(v), "median": sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2,
                    "sd": math.sqrt(sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else None}.get(agg, sum(v) / len(v))
        cols = [[aggregate(cell.get((a, b))) for a in rows_] for b in cols_]
        tables.append(table_of(t, f"{tname} pivot", "grouped", [(label(b), 1) for b in cols_], cols, titles=[label(a) for a in rows_]))
        ans = f"A pivot table of {len(rows_)} rows × {len(cols_)} columns, each cell the {AGG[agg]} of its values."
    elif op == "join":
        u = o.get("_other")
        if not u:
            raise ValueError("Choose the table to join, and the key column in each.")
        ex, ux = {tuple(e) for e in t.get("excluded", [])}, {tuple(e) for e in u.get("excluded", [])}
        def keys(tt, c, exx):
            if c in (None, "", "rows"):
                rt = tt.get("rowTitles") or []
                return [rt[r].strip() if r < len(rt) and rt[r] and rt[r].strip() else None for r in range(int(tt.get("rows") or 0))]
            return [None if v is None else round(v, 9) for v in (value(tt, r, int(c), exx) for r in range(int(tt.get("rows") or 0)))]
        mine, theirs = keys(t, o.get("key"), ex), keys(u, o.get("otherKey"), ux)
        where = {}
        for r, k_ in enumerate(theirs):
            if k_ is not None:
                where.setdefault(k_, r)
        dups = len([k_ for k_ in theirs if k_ is not None]) - len(where)
        left = o.get("how") == "left"
        keep = [r for r in range(n) if mine[r] is not None and (left or mine[r] in where)]
        a_cols = columns(t)
        oc = o.get("otherKey")
        b_cols = [c for c in columns(u) if not (oc not in (None, "", "rows") and grid_of(u, c) == int(oc))]
        cols = [[c[3][r] for r in keep] for c in a_cols] + [[c[3][where[mine[r]]] if mine[r] in where else None for r in keep] for c in b_cols]
        sets = [(c[0], 1) for c in a_cols] + [(f"{c[0]} ({u.get('name', 'other')})" if any(c[0] == d[0] for d in a_cols) else c[0], 1) for c in b_cols]
        rt = t.get("rowTitles") or []
        tables.append(table_of(t, f"{tname} + {u.get('name', 'other')}", "multi", sets, cols, titles=[rt[r] if r < len(rt) else "" for r in keep]))
        matched = sum(1 for r in keep if mine[r] in where)
        ans = f"{matched} of {n} rows matched a row of {u.get('name', 'the other table')}" + (f"; {len(keep) - matched} kept without a match" if left else "") + "."
        if dups:
            checks.append((None, f"{dups} key value{'s' * (dups > 1)} appear more than once in {u.get('name', 'the other table')}: the first row with each is used."))
    elif op == "filter":
        ex = {tuple(e) for e in t.get("excluded", [])}
        conds = [c for c in (o.get("where") or []) if c and c[0] not in (None, "") and c[2] not in (None, "")]
        if not conds:
            raise ValueError("Give at least one condition: a column, a comparison and a value.")
        def ok(r):
            for c, rule, a, b in [(list(c) + [None] * 4)[:4] for c in conds]:
                v = value(t, r, int(c), ex)
                if v is None:
                    return False
                a = float(a)
                b = float(b) if b not in (None, "") else a
                if not {"lt": v < a, "le": v <= a, "gt": v > a, "ge": v >= a, "eq": v == a, "ne": v != a, "in": a <= v <= b, "out": v < a or v > b}.get(rule, False):
                    return False
            return True
        keep = [r for r in range(n) if ok(r)]
        tables.append(same_kind(t, f"{tname} filtered", keep))
        ans = f"{len(keep)} of {n} rows meet the condition{'s' * (len(conds) > 1)}."
    else:
        raise ValueError(f"Unknown reshape {op!r}.")
    if any((tuple(e) for e in t.get("excluded", []))):
        checks.append((None, "Excluded values count as empty: they are left out of the new table."))
    title = {"stack": "Stack", "unstack": "Unstack", "split": "Split", "reduce": "Reduce rows", "dedupe": "Remove duplicates", "fill": "Fill gaps",
             "rowstats": "Row statistics", "colstats": "Column statistics", "pivot": "Pivot table", "join": "Join tables", "filter": "Filter rows"}[op]
    return result(title, ans + " Make it a new data table from the result.", [{"name": "Summary", "tables": [peek(tb) for tb in tables[:4]]}], checks,
                  methods=f"The table was reshaped ({title.lower()}) in Datum Plot.", table=tables[0], **({"tables": tables} if len(tables) > 1 else {}),
                  code="import pandas as pd\nlong = df.melt(var_name='Group', value_name='Value')  # stack\nwide = long.pivot(columns='Group', values='Value')  # unstack")


def peek(tb, rows=30):
    """The first rows of a new table, with its row titles and every grid column."""
    heads = (["Row title"] if tb.get("rowTitles") and any(tb["rowTitles"]) else []) + ([tb.get("xTitle") or "X"] if tb["kind"] in ("xy", "matrix") else []) \
        + [s["title"] + (f" · {j + 1}" if s["reps"] > 1 else "") for s in tb["sets"] for j in range(s["reps"])]
    first = 0 if tb["kind"] in ("xy", "matrix") else 1
    out = []
    for r in range(min(rows, tb["rows"])):
        row = ([tb["rowTitles"][r] if r < len(tb["rowTitles"]) else ""] if heads and heads[0] == "Row title" else [])
        row += [g(c[r]) if r < len(c) and c[r] is not None else "" for c in tb["cols"][first:]]
        out.append(row)
    return {"title": tb["name"] + (f" (first {rows} of {tb['rows']} rows)" if tb["rows"] > rows else ""), "columns": heads, "rows": out}
