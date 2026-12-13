"""Engine smoke test: every template project through the real worker, as the app sends it. Every graph is drawn
and exported in every format, every analysis worked out, every layout drawn, and each project exported to
.xlsx/.ods, .pptx/.odp, .docx/.odt and a notebook. Any failed request fails the test.
  cargo run -q -p datum-core --example dump all > all.json && python py/tests/smoke.py all.json"""
import json
import os
import subprocess
import sys
import tempfile
import time

KINDS = ["scatter", "line", "bars", "box", "violin", "mean", "paired", "stacked", "percent", "pie", "donut", "contour", "heatmap", "surface", "wireframe", "arrow", "range", "waterfall", "ternary", "bubble", "radar", "scatter3d", "trisurf", "vector"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_notebook(path):
    """Runs a notebook's code cells in order (plots closed, output kept out); "" or what failed."""
    import contextlib
    import io
    import warnings
    import matplotlib
    matplotlib.use("Agg")
    with open(path, encoding="utf-8") as f:
        nb = json.load(f)
    ns = {}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            try:
                with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    exec(c["source"].replace("plt.show()", "plt.close('all')"), ns)
            except Exception as e:  # noqa: BLE001
                return f"{type(e).__name__}: {e}"[:200]
    return ""


def main(fixture):
    projects = json.load(open(fixture, encoding="utf-8"))
    w = subprocess.Popen([sys.executable, "-W", "ignore", os.path.join(ROOT, "worker.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    assert json.loads(w.stdout.readline()).get("ready")
    failed, count, slow = [], 0, []

    def ask(what, q, explained=False):
        nonlocal count
        count += 1
        t = time.time()
        w.stdin.write(json.dumps(q) + "\n")
        w.stdin.flush()
        r = json.loads(w.stdout.readline())
        if time.time() - t > 20:
            slow.append(f"{what} ({time.time() - t:.0f} s)")
        if not r.get("ok") and not (explained and str(r.get("error", "")).startswith("ValueError")):
            failed.append(f"{what}: {r.get('error')}")
        return r

    with tempfile.TemporaryDirectory() as d:
        for i, p in enumerate(projects):
            tables = {t["id"]: t for t in p["tables"]}
            overlays = lambda s: [{"id": a["id"], "kind": a["kind"], "sets": a["sets"], "options": a["options"]} for a in p["analyses"] if a["id"] in s.get("overlays", [])]
            name = p["tables"][0]["name"] if p["tables"] else f"project {i}"
            for a in p["analyses"]:
                ask(f"{name} › {a['kind']}", {"cmd": "analyze", "kind": a["kind"], "table": tables[a["table"]], "sets": a["sets"], "options": a["options"]})
                if a["kind"] == "twoway":  # repeated measures designs (B32)
                    for rm in ("rows", "sets", "both"):
                        ask(f"{name} › twoway rm={rm}", {"cmd": "analyze", "kind": "twoway", "table": tables[a["table"]], "sets": a["sets"], "options": {**a["options"], "rm": rm}})
            for g in p["graphs"]:
                q = {"table": tables[g["table"]], "graph": g["settings"], "overlays": overlays(g["settings"])}
                ask(f"{name} › graph {g['name']}", {"cmd": "render", **q})
                for fmt in ("png", "tiff", "svg", "pdf", "eps"):
                    ask(f"{name} › {fmt}", {"cmd": "export", **q, "fmt": fmt, "dpi": 150, "path": os.path.join(d, f"g{i}.{fmt}")})
            for l in p["layouts"]:
                panels = {str(g["id"]): {"table": tables[g["table"]], "graph": g["settings"], "overlays": overlays(g["settings"])} for g in p["graphs"]}
                ask(f"{name} › layout", {"cmd": "page", "layout": l, "panels": panels, "fmt": "svg"})
            for t in p["tables"]:
                ask(f"{name} › summary", {"cmd": "summary", "table": t})
                if t["kind"] == "grouped":  # multiple t-tests (B33)
                    ask(f"{name} › multit", {"cmd": "analyze", "kind": "multit", "table": t, "sets": [], "options": {}})
                for kind, opt in (("ancova", {}), ("agreement", {}), ("bootstrap", {"n": 999}), ("threeway", {}), ("smooth", {"method": "spline"}), ("control", {"chart": "imr"}), ("control", {"chart": "xbar"}), ("doe", {})):  # B34: works or says why
                    ask(f"{name} › {kind}", {"cmd": "analyze", "kind": kind, "table": t, "sets": [], "options": opt}, explained=True)
                g = next((g["settings"] for g in p["graphs"] if g["table"] == t["id"]), {})
                for kind in KINDS:  # every graph type on every kind of table: wrong ones fall back, never fail
                    ask(f"{name} › {kind} graph", {"cmd": "render", "table": t, "graph": {**g, "column": kind}, "overlays": []}, explained=True)  # or say why not
            ask(f"{name} › .xlsx", {"cmd": "workbook", "project": p, "analyses": p["analyses"], "path": os.path.join(d, f"p{i}.xlsx")})
            if ask(f"{name} › .ipynb", {"cmd": "notebook", "project": p, "path": os.path.join(d, f"p{i}.ipynb")}).get("ok"):
                ran = run_notebook(os.path.join(d, f"p{i}.ipynb"))  # 0.5.0: every exported notebook must run as it stands
                if ran:
                    failed.append(f"{name} › .ipynb runs: {ran}")
            ask(f"{name} › console", {"cmd": "console", "project": p, "code": "len(tables)"})
            # 0.5.2 (G10): every sample project as a study, replayed: everything must agree
            sp = os.path.join(d, f"s{i}.zip")
            if ask(f"{name} › study", {"cmd": "study", "project": p, "path": sp, "app": "smoke"}).get("ok"):
                rr = ask(f"{name} › replay", {"cmd": "study", "replay": True, "path": sp})
                if rr.get("ok") and not rr.get("agrees"):
                    failed.append(f"{name} › replay: " + "; ".join(c[1] for c in rr.get("checks", []) if c[0] is False)[:300])
        ask("slides", {"cmd": "report", "kind": "slides", "project": projects[0], "path": os.path.join(d, "r.pptx")})
        ask("report", {"cmd": "report", "kind": "word", "project": projects[0], "path": os.path.join(d, "r.docx")})
        ask("slides .odp", {"cmd": "report", "kind": "slides", "project": projects[0], "path": os.path.join(d, "r.odp")})
        ask("document .odt", {"cmd": "report", "kind": "word", "project": projects[0], "path": os.path.join(d, "r.odt")})
        ask("workbook .ods", {"cmd": "workbook", "project": projects[0], "analyses": projects[0]["analyses"], "path": os.path.join(d, "p0.ods")})
        ask("read back", {"cmd": "read", "path": os.path.join(d, "p0.xlsx")})
        left = [f for f in os.listdir(d) if f.endswith(".tmp")]
    w.stdin.close()
    w.wait(30)
    print(f"{len(projects)} projects, {count} requests, {len(failed)} failed")
    for f in failed + [f"slow: {s}" for s in slow] + [f"temporary file left: {f}" for f in left]:
        print("  " + f)
    sys.exit(1 if failed or left else 0)


if __name__ == "__main__":
    main(sys.argv[1])
