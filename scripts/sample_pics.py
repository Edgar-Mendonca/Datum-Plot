"""The pictures of the samples on Home (0.4.53, I9): each sample's first graph drawn by the engine, once, at build time.
Run after changing a sample:
  cargo run -q -p datum-core --example dump samples > samples.json && python scripts/sample_pics.py samples.json
Writes ui/public/samples/<id>.png (400 × 240 px, 256 colours)."""
import io, json, os, sys
import matplotlib
matplotlib.use("Agg")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
from datum import graph  # noqa: E402
from PIL import Image  # noqa: E402

W, H = 400, 240
out = os.path.join(ROOT, "ui", "public", "samples")
os.makedirs(out, exist_ok=True)
for s in json.load(open(sys.argv[1], encoding="utf-8")):
    p = s["project"]
    g = p["graphs"][0]
    t = next(x for x in p["tables"] if x["id"] == g["table"])
    ov = [{"id": a["id"], "kind": a["kind"], "sets": a["sets"], "options": a["options"]} for a in p["analyses"] if a["id"] in g["settings"].get("overlays", [])]
    rc = graph.rc_for(g["settings"])
    if rc["font.family"] == "sans-serif":  # a font list, so a sign the first font lacks (⁻) comes from the next
        from matplotlib import font_manager as fm
        have = {f.name for f in fm.fontManager.ttflist}
        rc["font.family"] = [f for f in rc["font.sans-serif"] if f in have]
    with matplotlib.rc_context(rc):
        fig = graph.figure(t, g["settings"], ov)[0]
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    im = Image.open(buf).convert("RGB")
    im.thumbnail((W, H), Image.LANCZOS)
    pic = Image.new("RGB", (W, H), "white")
    pic.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    pic.quantize(256).save(os.path.join(out, s["id"] + ".png"), optimize=True)
    print(s["id"])
