// 0.4.51 (D48): the interactive 3D viewer. The engine works out every vertex, colour, tick and title (the `mesh`
// command); this window only draws them with the graphics card (three.js, bundled), so depth is always right where
// surfaces cross, and lets the user turn, zoom and pan. "Use This View" saves the angle to the graph, so exports,
// layouts and the AI Link draw it the same way.
import { createSignal, onCleanup, onMount, Show, For } from "solid-js";
import { Graph, Table, invoke } from "./api";
import { openDialog, toast, out } from "./store";
import { Dialog } from "./ui";
import { setG } from "./format";

type Ax = { min: number; max: number; title: string; ticks: [number, string][] };
type Part = { kind: "tris" | "flat" | "wire" | "points" | "line"; pos: number[]; col?: number[]; idx?: number[]; color?: string; size?: number };
export type Mesh = { parts: Part[]; axes: { x: Ax; y: Ax; z: Ax }; elev: number; azim: number; colorbar?: { title: string; min: number; max: number; colors: string[] } | null; legend?: [string, string][] };

/** The 3D graph types the viewer draws, per table kind (as the engine's `viewer.KINDS`). */
const KINDS: Record<string, string[]> = { matrix: ["surface", "wireframe", "bars3d", "waterfall3d"], multi: ["scatter3d", "trisurf", "line3d"], grouped: ["bars3d"], contingency: ["bars3d"] };
export const is3d = (g?: Graph, t?: Table) => !!g && !!t && (KINDS[t.kind] ?? []).includes(g.settings.column);
/** 0.4.52 (D49): the 3D types of a table kind, with their names, for Graph Tools › 3D. */
const NAMES: Record<string, string> = { surface: "3D surface", wireframe: "3D wireframe", bars3d: "3D bars", waterfall3d: "3D waterfall", scatter3d: "3D scatter", trisurf: "3D surface from points", line3d: "3D line" };
export const types3d = (t?: Table) => (KINDS[t?.kind ?? ""] ?? []).map(k => [k, NAMES[k]] as [string, string]);

const HALF = [1, 1, 0.75];  // half the box along X, Y and Z (as the printed graph's proportions)
const DIST = 7;
const rad = (d: number) => (d * Math.PI) / 180, deg = (r: number) => (r * 180) / Math.PI;

/** Opens the viewer for a 3D graph. */
export const view3d = (g: Graph) => openDialog(() => <Viewer g={g} />);

const Viewer = (p: { g: Graph }) => {
  let host!: HTMLDivElement;
  const [m, setM] = createSignal<Mesh | null>(null), [err, setErr] = createSignal("");
  let api: { use: () => [number, number]; reset: () => void; copy: () => void; dispose: () => void } | null = null;
  onMount(async () => {
    try {
      const mesh = await invoke<Mesh>("mesh", { id: p.g.id });
      setM(mesh);
      api = await scene(host, mesh);
    } catch (e) { setErr(String(e)); }
  });
  onCleanup(() => api?.dispose());
  const use = () => {
    if (!api) return;
    const [elev, azim] = api.use();
    const g = out()?.project.graphs.find(x => x.id === p.g.id);
    if (g) setG(g, s => ({ ...s, elev, azim }));
    toast(`The graph now uses this view: tilt ${elev}°, turn ${azim}°. Exports and layouts draw it this way.`, true);
  };
  return (
    <Dialog title={`3D View: ${p.g.name}`} help="view3d" wide extra={<span class="inline"><button class="btn" onClick={() => api?.reset()}>Reset</button><button class="btn" onClick={() => api?.copy()}>Copy View</button><button class="btn pri" onClick={use}>Use This View</button></span>} cancel="Close">
      <p class="muted small">Drag to turn, scroll to zoom, right-drag (or Shift+drag) to move. The printed graph and exports keep their own look; Use This View gives them this angle.</p>
      <div class="v3wrap">
        <div class="v3d" ref={host}><Show when={err()}><p class="muted">{err()}</p></Show></div>
        <Show when={m()?.colorbar}>{cb => <div class="v3bar"><b>{cb().title}</b><span>{fmt(cb().max)}</span><div style={{ background: `linear-gradient(to top, ${cb().colors.join(", ")})` }} /><span>{fmt(cb().min)}</span></div>}</Show>
        <Show when={m()?.legend?.length}><div class="v3leg"><For each={m()!.legend}>{([n, c]) => <span><i style={{ background: c }} />{n}</span>}</For></div></Show>
      </div>
    </Dialog>
  );
};
const fmt = (v: number) => String(+v.toPrecision(4));

/** Builds the three.js scene in `host`; returns what the buttons need. */
async function scene(host: HTMLElement, m: Mesh) {
  const T = await import("three");
  const { OrbitControls } = await import("three/examples/jsm/controls/OrbitControls.js");
  await new Promise(requestAnimationFrame);  // the dialog laid out first, so the canvas takes its real size
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  host.appendChild(renderer.domElement);
  const sc = new T.Scene();
  const cam = new T.PerspectiveCamera(30, 4 / 3, 0.1, 100);
  const fit = () => { const W = Math.max(320, host.clientWidth), H = Math.max(240, host.clientHeight); renderer.setSize(W, H, false); cam.aspect = W / H; cam.updateProjectionMatrix(); };
  fit();
  cam.up.set(0, 0, 1);
  const ink = getComputedStyle(host).color || "#3a4654";
  // data units → the box [-HALF, HALF]
  const ax = [m.axes.x, m.axes.y, m.axes.z];
  const n = (v: number, k: number) => ((v - ax[k].min) / (ax[k].max - ax[k].min || 1) * 2 - 1) * HALF[k];
  const norm = (pos: number[]) => Float32Array.from(pos, (v, i) => n(v, i % 3));
  const lin = (col: number[]) => { const c = new T.Color(), o = new Float32Array(col.length); for (let i = 0; i < col.length; i += 3) { c.setRGB(col[i], col[i + 1], col[i + 2], T.SRGBColorSpace); o[i] = c.r; o[i + 1] = c.g; o[i + 2] = c.b; } return o; };
  const dot = (() => { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d")!; x.fillStyle = "#fff"; x.beginPath(); x.arc(32, 32, 28, 0, 7); x.fill(); return new T.CanvasTexture(c); })();
  for (const p of m.parts) {
    const geo = new T.BufferGeometry();
    geo.setAttribute("position", new T.BufferAttribute(norm(p.pos), 3));
    if (p.col) geo.setAttribute("color", new T.BufferAttribute(lin(p.col), 3));
    if (p.kind === "tris" || p.kind === "flat") {
      if (p.idx) geo.setIndex(p.idx);
      geo.computeVertexNormals();
      sc.add(new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true, side: T.DoubleSide, flatShading: p.kind === "flat" })));
    } else if (p.kind === "wire") sc.add(new T.LineSegments(geo, new T.LineBasicMaterial({ color: new T.Color(p.color ?? "#0072B2") })));
    else if (p.kind === "line") sc.add(new T.Line(geo, new T.LineBasicMaterial({ vertexColors: true })));
    else sc.add(new T.Points(geo, new T.PointsMaterial({ size: (p.size ?? 5) * 1.6, sizeAttenuation: false, vertexColors: true, map: dot, alphaTest: 0.5, transparent: true })));
  }
  // the box: its edges, a floor grid at the ticks, the numbers and the titles
  const [X, Y, Z] = HALF, lines: number[] = [];
  const seg = (a: number[], b: number[]) => lines.push(...a, ...b);
  for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) seg([sx * X, sy * Y, -Z], [sx * X, sy * Y, Z]);
  for (const z of [-Z, Z]) { seg([-X, -Y, z], [X, -Y, z]); seg([X, -Y, z], [X, Y, z]); seg([X, Y, z], [-X, Y, z]); seg([-X, Y, z], [-X, -Y, z]); }
  for (const [v] of m.axes.x.ticks) { const x = n(v, 0); seg([x, -Y, -Z], [x, Y, -Z]); }
  for (const [v] of m.axes.y.ticks) { const y = n(v, 1); seg([-X, y, -Z], [X, y, -Z]); }
  const box = new T.BufferGeometry(); box.setAttribute("position", new T.Float32BufferAttribute(lines, 3));
  sc.add(new T.LineSegments(box, new T.LineBasicMaterial({ color: 0x9aa5b1, transparent: true, opacity: 0.45 })));
  const label = (text: string, at: number[], h = 0.095, bold = false) => {
    const c = document.createElement("canvas"), x = c.getContext("2d")!, fs = 44, font = `${bold ? "600 " : ""}${fs}px "IBM Plex Sans", Arial, sans-serif`;
    x.font = font; c.width = Math.ceil(x.measureText(text).width) + 8; c.height = fs + 12;
    x.font = font; x.fillStyle = ink; x.textBaseline = "middle"; x.fillText(text, 4, c.height / 2);
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace;
    const s = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
    s.scale.set((h * c.width) / c.height, h, 1); s.position.set(at[0], at[1], at[2]); sc.add(s);
  };
  for (const [v, t] of m.axes.x.ticks) label(t, [n(v, 0), -Y - 0.16, -Z]);
  for (const [v, t] of m.axes.y.ticks) label(t, [X + 0.16, n(v, 1), -Z]);
  for (const [v, t] of m.axes.z.ticks) label(t, [-X - 0.12, Y + 0.12, n(v, 2)]);
  if (m.axes.x.title) label(m.axes.x.title, [0, -Y - 0.42, -Z], 0.11, true);
  if (m.axes.y.title) label(m.axes.y.title, [X + 0.45, 0, -Z], 0.11, true);
  if (m.axes.z.title) label(m.axes.z.title, [-X - 0.3, Y + 0.3, Z + 0.18], 0.11, true);
  sc.add(new T.AmbientLight(0xffffff, 1.1));
  const sun = new T.DirectionalLight(0xffffff, 1.9); sun.position.set(-0.45, -0.55, 0.7); sc.add(sun);
  const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.minDistance = 1.5; ctl.maxDistance = 16;
  const draw = () => renderer.render(sc, cam);
  const place = (elev: number, azim: number) => {
    cam.position.set(DIST * Math.cos(rad(elev)) * Math.cos(rad(azim)), DIST * Math.cos(rad(elev)) * Math.sin(rad(azim)), DIST * Math.sin(rad(elev)));
    ctl.target.set(0, 0, 0); ctl.update(); draw();
  };
  ctl.addEventListener("change", draw);
  const ro = new ResizeObserver(() => { fit(); draw(); }); ro.observe(host);
  place(m.elev, m.azim);
  return {
    use: (): [number, number] => {
      const d = cam.position.clone().sub(ctl.target);
      return [Math.round(deg(Math.asin(d.z / d.length())) * 10) / 10, Math.round(deg(Math.atan2(d.y, d.x)) * 10) / 10];
    },
    reset: () => place(m.elev, m.azim),
    copy: () => {
      draw();
      renderer.domElement.toBlob(async b => {
        try { if (!b) throw new Error("no picture"); await navigator.clipboard.write([new ClipboardItem({ "image/png": b })]); toast("The view was copied as a picture.", true); }
        catch (e) { toast(`Could not copy the view: ${e}`); }
      }, "image/png");
    },
    dispose: () => { ro.disconnect(); ctl.dispose(); renderer.dispose(); renderer.forceContextLoss(); },
  };
}
