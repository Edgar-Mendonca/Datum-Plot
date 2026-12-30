"""Study bundles (G10, 0.5.2): a project with everything needed to check it, in one .zip: the project itself, each
table's data (.csv), a manifest (the app's and libraries' versions, every analysis's settings, a checksum of each
table), every result as shown (.json and one .csv) and every graph (.svg). Replay opens a bundle, checks the data
against the checksums, runs every analysis again and compares each value with the one saved."""
import datetime
import hashlib
import io
import json
import math
import os
import platform
import re
import zipfile

from . import analysis, console, graph
from .files import atomic

FORMAT = 1  # the bundle's own version


def versions():
    import lmfit
    import matplotlib
    import numpy
    import pandas
    import scipy
    import statsmodels
    return {"python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__,
            "statsmodels": statsmodels.__version__, "lmfit": lmfit.__version__, "pandas": pandas.__version__}


def digest(t):
    """A checksum of a table's values and data sets (what an analysis reads), the same on every computer."""
    body = json.dumps({"kind": t.get("kind"), "rows": t.get("rows"), "cols": t.get("cols"), "sets": [{k: s.get(k) for k in ("title", "entry", "reps")} for s in t.get("sets", [])],
                       "excluded": sorted(map(list, t.get("excluded", []))), "rowTitles": t.get("rowTitles", [])}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def safe(name, used):
    base = re.sub(r"[^\w\- ]+", "_", str(name)).strip()[:60] or "item"
    n, k = base, 2
    while n.lower() in used:
        n, k = f"{base} ({k})", k + 1
    used.add(n.lower())
    return n


def run_all(project):
    """Every analysis's result as shown: {id: {"name", "kind", "answer", "tables": [{"tab", "title", "columns", "rows", "values"}], "error"}}."""
    out = {}
    tables = {t["id"]: t for t in project.get("tables", [])}
    for a in project.get("analyses", []):
        t = tables.get(a["table"])
        if t is None:
            continue
        try:
            r = analysis.run(a["kind"], t, a.get("sets", []), a.get("options", {}), analysis.other_of(project, a))
            # 0.6.41 (DP-011): with each table's full-precision numbers, which replay compares
            tabs = [{"tab": tab.get("name", ""), "title": tb.get("title", ""), "columns": [str(c) for c in tb.get("columns", [])], "rows": [[str(c) for c in row] for row in tb.get("rows", [])],
                     **({"values": tb["values"]} if tb.get("values") else {})}
                    for tab in r.get("tabs", []) for tb in tab.get("tables", [])]
            out[str(a["id"])] = {"name": a.get("name") or a["kind"], "kind": a["kind"], "answer": r.get("answer", ""), "tables": tabs, "error": None}
        except Exception as e:  # noqa: BLE001
            out[str(a["id"])] = {"name": a.get("name") or a["kind"], "kind": a["kind"], "answer": "", "tables": [], "error": f"{type(e).__name__}: {e}"}
    return out


def export(project, path, app="", figures=True):
    """Writes the study bundle; returns what is in it."""
    files = {}
    used, rused, fused = set(), set(), set()  # names are unique within each folder
    project_json = json.dumps(project, indent=2, ensure_ascii=False)
    files["project.dplot"] = project_json.encode("utf-8")
    tables = []
    for t in project.get("tables", []):
        name = safe(t.get("name") or f"table {t['id']}", used)
        import pandas as pd
        df = console.frame(t)
        csv = df.to_csv(index=not isinstance(df.index, pd.RangeIndex)).encode("utf-8")
        files[f"data/{name}.csv"] = csv
        tables.append({"id": t["id"], "name": t.get("name", ""), "file": f"data/{name}.csv", "sha256": digest(t), "rows": t.get("rows", 0), "dataSets": len(t.get("sets", []))})
    results = run_all(project)
    rows, resfile = [["Analysis", "Result table", "Row", "Column", "Value"]], {}
    for aid, r in results.items():
        name = safe(r["name"], rused)
        resfile[aid] = f"results/{name}.json"
        files[f"results/{name}.json"] = json.dumps({"id": int(aid), **r}, indent=1, ensure_ascii=False).encode("utf-8")
        for tb in r["tables"]:
            for row in tb["rows"]:
                for c, v in zip(tb["columns"][1:], row[1:]):
                    rows.append([r["name"], tb["title"] or tb["tab"], row[0] if row else "", c, v])
    import csv as csv_
    buf = io.StringIO()
    csv_.writer(buf).writerows(rows)
    files["results.csv"] = buf.getvalue().encode("utf-8")
    figs = []
    if figures:
        tabs = {t["id"]: t for t in project.get("tables", [])}
        for g in project.get("graphs", []):
            t = tabs.get(g["table"])
            if t is None:
                continue
            ov = [{"id": a["id"], "kind": a["kind"], "sets": a.get("sets", []), "options": a.get("options", {})} for a in project.get("analyses", []) if a["id"] in g["settings"].get("overlays", [])]
            try:
                svg = graph.render(t, g["settings"], ov)["svg"]
            except Exception:  # noqa: BLE001
                continue
            name = safe(g.get("name") or f"graph {g['id']}", fused)
            files[f"figures/{name}.svg"] = svg.encode("utf-8")
            figs.append({"id": g["id"], "name": g.get("name", ""), "file": f"figures/{name}.svg"})
    manifest = {"format": FORMAT, "made": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "app": {"name": "Datum Plot", "version": app},
                "libraries": versions(), "project": project.get("name", ""), "tables": tables,
                "analyses": [{"id": a["id"], "name": a.get("name", ""), "kind": a["kind"], "table": a["table"], "dataSets": a.get("sets", []), "options": a.get("options", {}),
                              "result": resfile.get(str(a["id"]), "")} for a in project.get("analyses", [])],
                "figures": figs, "sha256": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}}
    files["manifest.json"] = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
    files["README.txt"] = README.format(app=app or "?", made=manifest["made"]).encode("utf-8")
    with atomic(path) as tmp:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for k, v in files.items():
                z.writestr(k, v)
    return {"path": path, "tables": len(tables), "analyses": len(results), "figures": len(figs)}


README = """A Datum Plot study (made with Datum Plot {app}, {made} UTC)

project.dplot   the project: open it in Datum Plot (File > Open) to see and edit everything
data/           each data table as .csv
results/        each analysis's results as shown (.json); results.csv has them all in one table
figures/        each graph as .svg
manifest.json   the versions used, every analysis's settings and data sets, and a checksum of every table and file

To check the study: Datum Plot > File > Replay Study, or from a command line:
    DatumPlot.exe --replay this-file.zip
Replay runs every analysis again on the saved data and compares each value with the one saved here.
"""


NUM = re.compile(r"[-+−]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+−]?\d+)?")


def same(a, b):
    """Two shown values agree: equal text, or the same numbers within 1 part in 10 000 (values are shown to five
    digits, and the last one can differ between computers' maths libraries)."""
    if a == b:
        return True
    na, nb = NUM.findall(a), NUM.findall(b)
    if not na or len(na) != len(nb) or NUM.sub("#", a) != NUM.sub("#", b):
        return False
    for x, y in zip(na, nb):
        x, y = float(x.replace("−", "-")), float(y.replace("−", "-"))
        if not math.isclose(x, y, rel_tol=1e-4, abs_tol=1e-12):
            return False
    return True


def replay(path):
    """Checks a study: {"ok", "checks": [[ok, text]], "summary"}; ok is None for notes (versions that differ)."""
    checks = []
    with zipfile.ZipFile(path) as z:
        listed = z.namelist()
        names = set(listed)
        if "manifest.json" not in names or "project.dplot" not in names:
            raise ValueError("That file is not a Datum Plot study (no manifest.json or project.dplot inside).")
        man = json.loads(z.read("manifest.json"))
        if not isinstance(man, dict) or not isinstance(man.get("sha256"), dict) or not man["sha256"] or not isinstance(man.get("analyses", []), list):
            raise ValueError("That study's manifest.json is incomplete: it does not list the study's files and their checksums.")
        project = json.loads(z.read("project.dplot"))
        # 0.6.40 (DP-001): every file the manifest lists must be there and unchanged, and nothing may be added; a file
        # missing or added used to pass unnoticed
        if len(listed) != len(names):
            checks.append([False, "the study holds the same file twice"])
        for f, h in man["sha256"].items():
            if f not in names:
                checks.append([False, f"{f} is missing from the study"])
            elif hashlib.sha256(z.read(f)).hexdigest() != h:
                checks.append([False, f"{f} was changed after the study was made"])
        for f in sorted(names - set(man["sha256"]) - {"manifest.json", "README.txt"}):
            if not f.endswith("/"):
                checks.append([False, f"{f} was added after the study was made"])
        saved = {}
        for f in names:
            if f.startswith("results/") and f.endswith(".json"):
                r = json.loads(z.read(f))
                saved[str(r.get("id"))] = r
        for a in man.get("analyses", []):  # each analysis the manifest names must have its saved result
            if a.get("result") and str(a.get("id")) not in saved:
                checks.append([False, f"{a.get('name') or a.get('id')}: its saved result is missing"])
    now = versions()
    for k, v in man.get("libraries", {}).items():
        if now.get(k) != v:
            checks.append([None, f"{k} {v} when made, {now.get(k, 'missing')} now"])
    tables = {t["id"]: t for t in project.get("tables", [])}
    for t in man.get("tables", []):
        cur = tables.get(t["id"])
        if cur is None:
            checks.append([False, f"table “{t['name']}” is missing"])
        elif digest(cur) != t["sha256"]:
            checks.append([False, f"table “{t['name']}”: its data differ from when the study was made"])
        else:
            checks.append([True, f"table “{t['name']}”: the data are the same ({t['rows']} rows)"])
    again = run_all(project)
    for aid, old in saved.items():
        new = again.get(aid)
        name = old.get("name", aid)
        if new is None:
            checks.append([False, f"{name}: the analysis is missing"]); continue
        if old.get("error") or new.get("error"):
            ok = (old.get("error") or "") == (new.get("error") or "")
            checks.append([ok, f"{name}: " + ("fails as before" if ok else f"was “{old.get('error') or 'fine'}”, now “{new.get('error') or 'fine'}”")]); continue
        diffs, n = [], 0
        for to, tn in zip(old["tables"], new["tables"]):
            # 0.6.41 (DP-011): where both keep full-precision numbers, those are compared (to 1 part in a million),
            # not the text shown to five digits; studies made before 0.6.41 compare the text as before
            fo, fn = to.get("values") or [], tn.get("values") or []
            for i, (ro, rn) in enumerate(zip(to["rows"], tn["rows"])):
                for c, (vo, vn) in enumerate(zip(ro, rn)):
                    n += 1
                    xo = fo[i][c] if i < len(fo) and c < len(fo[i]) else None
                    xn = fn[i][c] if i < len(fn) and c < len(fn[i]) else None
                    if isinstance(xo, (int, float)) and isinstance(xn, (int, float)):  # the numbers, and the text as well
                        if not math.isclose(xo, xn, rel_tol=1e-6, abs_tol=1e-300) or not same(vo, vn):
                            col = to["columns"][c] if c < len(to["columns"]) else ""
                            diffs.append(f"{ro[0] if ro else ''} {col}: {vo if not same(vo, vn) else repr(xo)} → {vn if not same(vo, vn) else repr(xn)}".strip())
                        continue
                    if not same(vo, vn):
                        col = to["columns"][c] if c < len(to["columns"]) else ""
                        diffs.append(f"{ro[0] if ro else ''} {col}: {vo} → {vn}".strip())
        shape = len(old["tables"]) == len(new["tables"]) and all(len(a["rows"]) == len(b["rows"]) for a, b in zip(old["tables"], new["tables"]))
        if diffs or not shape:
            checks.append([False, f"{name}: {len(diffs)} of {n} values differ" + (" and the result tables changed shape" if not shape else "") + (": " + "; ".join(diffs[:5]) if diffs else "")])
        else:
            checks.append([True, f"{name}: all {n} values agree"])
    bad = [c for c in checks if c[0] is False]
    good = [c for c in checks if c[0] is True]
    if not bad and not good:  # 0.6.40 (DP-001): nothing compared is not a pass
        checks.append([False, "the study has nothing to check (no tables or results)"])
        bad = checks[-1:]
    summary = (f"The study replays: {len(good)} checks agree." if not bad else f"{len(bad)} of {len(bad) + len(good)} checks do not agree.")
    return {"ok": not bad, "checks": checks, "summary": summary, "made": man.get("made"), "app": man.get("app", {}).get("version", "")}


def report_text(r, path):
    marks = {True: "✓", False: "✗", None: "·"}
    return "\n".join([f"Datum Plot study replay: {os.path.basename(path)}", f"Made {r.get('made')} with Datum Plot {r.get('app')}", ""] +
                     [f"{marks[c[0]]} {c[1]}" for c in r["checks"]] + ["", r["summary"]]) + "\n"
