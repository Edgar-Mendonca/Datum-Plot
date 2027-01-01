"""Datum Plot's Python worker: the app starts it once and sends one JSON request per line on
stdin; each answer is one JSON line on stdout ({"ok": true, ...} or {"ok": false, "error": ...})."""
import json
import logging
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
logging.getLogger("matplotlib").setLevel(logging.ERROR)


def clean(v):
    """The reply with every NaN or infinity made None (JSON has no such numbers)."""
    if isinstance(v, float):
        return v if v == v and v not in (float("inf"), float("-inf")) else None
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    return v


def main():
    out = sys.stdout
    sys.stdout = sys.stderr  # stray prints from libraries must not break the protocol
    import matplotlib
    import numpy
    import scipy
    from datum import graph, stats

    def handle(q):
        cmd = q.get("cmd")
        if cmd == "ping":
            return {"python": sys.version.split()[0], "numpy": numpy.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__}
        if cmd == "render":
            return graph.render(q["table"], q["graph"], q.get("overlays", []))
        if cmd == "mesh":  # D48: the 3D viewer's shapes
            from datum import viewer
            return viewer.mesh(q["table"], q["graph"], q.get("overlays", []))
        if cmd == "export":
            return graph.export(q["table"], q["graph"], q.get("fmt", "png"), q.get("path"), q.get("dpi", 300), q.get("transparent", False), q.get("overlays", []), q.get("cmyk", False))
        if cmd == "page":
            return graph.page(q["layout"], q["panels"], q.get("fmt", "svg"), q.get("path"), q.get("dpi", 300), q.get("cmyk", False))
        if cmd == "analyze":
            from datum import analysis
            return analysis.run(q["kind"], q["table"], q.get("sets", []), q.get("options", {}), q.get("other"))
        if cmd == "models":
            from datum import analysis
            return {"models": analysis.model_list()}
        if cmd == "read":
            from datum import io as dio
            return dio.read_file(q["path"])
        if cmd == "read_vars":  # 0.6.7 (A32): chosen variables of an HDF5 or NetCDF file
            from datum import hdf
            return hdf.load(q["path"], q.get("vars") or [], q.get("x") or "")
        if cmd == "workbook":
            from datum import io as dio
            return dio.write_workbook(q["path"], q["project"], q.get("analyses", []))
        if cmd == "console":
            from datum import console
            return console.reset() if q.get("reset") else console.run(q["project"], q.get("code", ""))
        if cmd == "notebook":
            from datum import console
            return console.notebook(q["project"], q["path"])
        if cmd == "workflow":  # 0.5.4 on: Modules › guided tasks
            from datum import workflows
            return workflows.run(q["kind"], q.get("paths") or [], q.get("opts") or {})
        if cmd == "study":  # 0.5.2 (G10): a study bundle, or its replay
            from datum import study
            if q.get("replay"):
                r = study.replay(q["path"])
                r["text"] = study.report_text(r, q["path"])
                r["agrees"] = r.pop("ok")  # the answer's own "ok" says whether the engine worked
                return r
            return study.export(q["project"], q["path"], q.get("app", ""))
        if cmd == "report":
            from datum import report
            return (report.slides if q.get("kind") == "slides" else report.word)(q["project"], q["path"])
        if cmd == "read_many":
            from datum import imports
            notes = []
            return {"tables": imports.read_many(q["paths"], q.get("separate", False), notes, q.get("x_name") or "", q.get("sheets") or "first"), "notes": notes}  # 0.5.0: each file's outcome
        if cmd == "region":
            from datum import region
            return region.gadget(q["table"], q["x0"], q["x1"], q.get("y0"), q.get("y1"), q.get("mode") or "stats", q.get("model") or "line")
        if cmd == "formula":
            from datum import sheet
            return sheet.recalc(q["table"], q.get("k"), q.get("text"))
        if cmd == "verify":  # 0.7.0 (J4): Help › Verification against the NIST reference datasets
            from datum import verify
            r = verify.run()
            r["text"] = verify.report_text(r, q.get("app", ""))
            return r
        if cmd == "summary":
            return {"sets": stats.summarize(q["table"])}
        raise ValueError(f"Unknown request {cmd!r}")

    # Warm up (imports, font list, first figure) before saying ready.
    graph.render({"rows": 0, "sets": [], "cols": [[]]}, {})
    out.write(json.dumps({"ok": True, "ready": True}) + "\n")
    out.flush()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            q = json.loads(line)
            r = {"ok": True, **handle(q)}
        except Exception as e:  # report every failure to the app instead of dying
            r = {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc(limit=4)}
        try:
            line = json.dumps(r, allow_nan=False, default=str)
        except ValueError:  # a NaN or infinity slipped into a result: send it as empty rather than die
            line = json.dumps(clean(r), allow_nan=False, default=str)
        out.write(line + "\n")
        out.flush()


if __name__ == "__main__":
    main()
