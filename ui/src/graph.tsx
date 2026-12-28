// The graph view: the Python engine draws the graph (matplotlib SVG) and says where the plot area,
// axes and legend are, so the window can show values under the mouse and open the right page of
// Format Graph on a double-click.
import { graphRev } from "./i18n";
import { createMemo, Show, For, createSignal, createEffect, createResource, on, onCleanup } from "solid-js";
import { Graph, GraphSettings, Table, Render, Note, num, invoke, spans, dateText } from "./api";
import { act, call, engine, openMenu, out, toast, open, openDialog, opts } from "./store";
import { formatGraph, setG } from "./format";
import { Dialog, Pick, Check, Icon, wheelZoom } from "./ui";
import { Help } from "./help";

/** 0.5.22 (#104): Z under the mouse on a matrix's heat map (the cell's value) or contour map (between the four grid
 *  points around it); null outside the grid or without one. */
const zAt = (R: Render, x: number, y: number): number | null => {
  const g = R.zgrid;
  if (!g || g.x.length < 2 || g.y.length < 2) return null;
  const at = (v: number[], q: number) => { const up = v[v.length - 1] >= v[0], i = v.findIndex((w, k) => k > 0 && (up ? w >= q : w <= q)); return i < 0 ? -1 : i; };
  const lo = (v: number[]) => Math.min(v[0], v[v.length - 1]), hi = (v: number[]) => Math.max(v[0], v[v.length - 1]);
  if (x < lo(g.x) || x > hi(g.x) || y < lo(g.y) || y > hi(g.y)) return null;
  const i = at(g.x, x), j = at(g.y, y);
  if (i < 0 || j < 0) return null;
  const fx = (x - g.x[i - 1]) / ((g.x[i] - g.x[i - 1]) || 1), fy = (y - g.y[j - 1]) / ((g.y[j] - g.y[j - 1]) || 1);
  const z = (jj: number, ii: number) => g.z[jj]?.[ii] ?? null;
  if (g.nearest) return z(fy < 0.5 ? j - 1 : j, fx < 0.5 ? i - 1 : i);
  const c = [z(j - 1, i - 1), z(j - 1, i), z(j, i - 1), z(j, i)];
  if (c.some(v => v === null)) return null;
  const [a, b, cc, d] = c as number[];
  return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + cc * (1 - fx) * fy + d * fx * fy;
};

export const [zoomG, setZoomG] = createSignal(1.5);
/** Format › Annotate: the kind of note the next click (text) or drag (arrow, line, box) adds. */
export const [tool, setTool] = createSignal<string | null>(null);
export const annotate = (kind: string) => { setTool(kind); toast(kind === "text" ? "Click on the graph where the text goes (Esc cancels)." : `Drag on the graph to draw the ${kind} (Esc cancels).`, true); };
/** The last render of each graph, by id (also used by File › Print). */
const renders = new Map<number, Render>();
const [renderTick, setRenderTick] = createSignal(0);
/** Reactive: Format Graph follows the colours of each new render. */
export const lastRender = (id: number) => (renderTick(), renders.get(id));
const svgUrl = (r: Render) => `data:image/svg+xml;charset=utf-8,${encodeURIComponent(r.svg)}`;
export const GraphImg = (p: { r: Render; scale: number }) => <img class="gimg" src={svgUrl(p.r)} width={p.r.w * p.scale} height={p.r.h * p.scale} alt="" draggable={false} />;

/** Renders a graph whenever the project changes (the shell caches unchanged graphs). */
/** 0.6.15 (D77): the name of a data set a graph borrows from another table ("Run 2 · Strain"), by its place after the table's own. */
const borrowed = (gs: GraphSettings, tb: Table | undefined, s: number) => {
  const e = (gs.extra ?? [])[s - (tb?.sets.length ?? 0)], o = e && out()?.project.tables.find(x => x.id === e.table);
  const set = o?.sets.find(x => x.uid === e!.uid);
  return o && set ? `${set.title || o.name} · ${o.name}` : "";
};
export const useRender = (id: () => number | undefined) => {
  const [r, setR] = createSignal<Render | null>(null), [err, setErr] = createSignal("");
  let n = 0;
  // 0.6.6 (#121): drawn again only when what the engine draws it from changes (the graph, its table, its analyses), not
  // on every change of the project: moving a panel on a layout no longer redraws every graph and thumbnail, which also
  // kept the engine busy before the page itself
  const sig = createMemo(() => { const P = out()?.project, gr = P?.graphs.find(x => x.id === id()); if (!P || !gr) return "";
    return JSON.stringify([gr, P.tables.find(t => t.id === gr.table), gr.settings.overlays.map(o => P.analyses.find(a => a.id === o) ?? o), (gr.settings.extra ?? []).map(e => P.tables.find(t => t.id === e.table) ?? e.table)]); });  // 0.6.15 (D77): and the tables it borrows from
  createEffect(on([id, sig, graphRev], ([g]) => {
    if (!g) return;
    const k = ++n;
    invoke<Render>("render", { id: g }).then(x => { if (k === n) { renders.set(g, x); setRenderTick(t => t + 1); setR(x); setErr(""); } }).catch(e => { if (k === n) setErr(String(e)); });
  }));
  return [r, err] as const;
};

export const GraphView = (p: { g: Graph }) => {
  const [r, err] = useRender(() => p.g.id);
  const [tip, setTip] = createSignal<{ x: number; y: number; text: string[] } | null>(null);
  const [cross, setCross] = createSignal<[number, number] | null>(null);
  const k = () => zoomG() * 96 / 72;
  /** Points (from the image's top-left) ↔ data values, for linear and log axes. */
  /** 0.4.80 (#93): on a broken axis, the part under the mouse (or holding the value); otherwise the plot. */
  const within = (v: number, [a, b]: [number, number]) => v >= Math.min(a, b) && v <= Math.max(a, b);
  const partAt = (px: number, py: number) => r()!.parts?.find(q => inside(px, py, q.plot)) ?? r()!;
  const partOf = (x: number, y: number) => r()!.parts?.find(q => within(x, q.xlim) && within(y, q.ylim)) ?? r()!;
  const toData = (px: number, py: number) => {
    const R = partAt(px, py), [x0, y0, x1, y1] = R.plot, f = (t: number, [a, b]: [number, number], log: boolean) => log ? 10 ** (Math.log10(a) + t * (Math.log10(b) - Math.log10(a))) : a + t * (b - a);
    return [f((px - x0) / (x1 - x0), R.xlim, R.xlog), f((y1 - py) / (y1 - y0), R.ylim, R.ylog)];
  };
  const toPt = (x: number, y: number) => {
    const R = partOf(x, y), [x0, y0, x1, y1] = R.plot, t = (v: number, [a, b]: [number, number], log: boolean) => log ? (Math.log10(v) - Math.log10(a)) / (Math.log10(b) - Math.log10(a)) : (v - a) / (b - a);
    return [x0 + t(x, R.xlim, R.xlog) * (x1 - x0), y1 - t(y, R.ylim, R.ylog) * (y1 - y0)];
  };
  const at = (e: MouseEvent) => { const b = (e.currentTarget as HTMLElement).getBoundingClientRect(); return [(e.clientX - b.left) / k(), (e.clientY - b.top) / k()]; };
  const inside = (px: number, py: number, b: number[] | null, pad = 0) => !!b && px >= b[0] - pad && px <= b[2] + pad && py >= b[1] - pad && py <= b[3] + pad;
  const move = (e: MouseEvent) => {
    if (!r()) return;
    const [px, py] = at(e), R = r()!;
    setOverLegend(!!legendAt(px, py));
    // 0.6.16 (#128): a resize arrow over the region's edges
    const bh = !tool() && bandHere();
    setOverEdge(!!bh && py >= R.plot[1] && py <= R.plot[3] && [bh.x0, bh.x1].some(v => Math.abs(toPt(v, R.ylim[0])[0] - px) < 5 / k()));
    const tb = out()!.project.tables.find(x => x.id === p.g.table), gs = p.g.settings;
    // No crosshair where the picture has no flat X–Y plane to read (polar, 3D).
    const xt = (v: number) => tb?.xFormat ? dateText(v, tb.xDisplay, tb.xFormat === "datetime", opts().dateOrder === "mdy") : num(v);  // 0.3.11: dates show as dates
    if (!inside(px, py, R.span ?? R.plot) || (R.parts && !R.parts.some(q => inside(px, py, q.plot))) || gs.polar || (tb?.kind === "matrix" && ["surface", "wireframe", "bars3d", "waterfall3d"].includes(gs.column))) { setCross(null); setTip(null); return; }
    setCross([px, py]);
    const near = R.points.filter(Boolean).map(q => { const [qx, qy] = toPt(q![1], q![6] ?? q![2]); return { q: q!, d: Math.hypot(qx - px, qy - py) }; }).sort((a, b) => a.d - b.d)[0];
    // 0.4.19 (#65): a single value under the mouse (closer than the mean) says which value it is and where it sits.
    const dot = (R.dots ?? []).map(q => { const [qx, qy] = toPt(q[1], q[2]); return { q, d: Math.hypot(qx - px, qy - py) }; }).sort((a, b) => a.d - b.d)[0];
    if (dot && dot.d * k() < 8 && !(near && near.d < dot.d && near.d * k() < 12)) {
      const [s, x, y, r, c] = dot.q, name = tb?.sets[s]?.title || `Data set ${String.fromCharCode(65 + s)}`;
      const row = r === null ? "" : tb?.kind === "grouped" || tb?.kind === "contingency" ? (tb.rowTitles?.[r] || `Row ${r + 1}`) : `row ${r + 1}`;
      const rep = c !== null && tb && (tb.kind === "grouped" || tb.kind === "xy") && spans(tb)[s]?.[1] > 1 ? `replicate ${c - spans(tb)[s][0] + 1}` : "";
      const where = [tb?.kind === "xy" || tb?.kind === "multi" ? `X ${xt(x)}` : "", row, rep].filter(Boolean).join(" · ");
      setTip({ x: e.clientX, y: e.clientY, text: [name, `value ${num(+y.toPrecision(6))}`, where ? `${where[0].toUpperCase()}${where.slice(1)} in ${tb?.name ?? "the table"}` : ""].filter(Boolean) });
    } else if (near && near.d * k() < 12) {
      const [s, x, y, n, sd, sem] = near.q;
      setTip({ x: e.clientX, y: e.clientY, text: [tb?.sets[s]?.title || borrowed(gs, tb, s) || `Data set ${s + 1}`, tb?.kind === "survival" ? `X ${xt(x)} · ${num(+y.toPrecision(4))}% survival` : tb?.kind === "column" || tb?.kind === "nested" ? `mean ${num(+y.toPrecision(6))}` : `X ${xt(x)} · mean ${num(+y.toPrecision(6))}`, tb?.kind === "survival" ? `${n} at risk` : n > 1 ? `n ${n} · SD ${num(+sd.toPrecision(4))} · SEM ${num(+sem.toPrecision(4))}` : `n ${n}`] });
    } else if (R.is3d) setTip(null);  // 0.5.22 (#104): on 3D axes the flat X, Y under the mouse meant nothing
    else { const [x, y] = toData(px, py), z = zAt(R, x, y); if (z !== null) return setTip({ x: e.clientX, y: e.clientY, text: [`X ${num(+x.toPrecision(4))}   Y ${num(+y.toPrecision(4))}`, `Z ${num(+z.toPrecision(5))}`] }); setTip({ x: e.clientX, y: e.clientY, text: [tb?.kind === "column" || tb?.kind === "nested" ? `Y ${num(+y.toPrecision(4))}` : `X ${tb?.xFormat ? xt(x) : num(+x.toPrecision(4))}   Y ${num(+y.toPrecision(4))}`] }); }
  };
  // ---------- working on the graph: notes, points, zoom and pan ----------
  const [sel, setSel] = createSignal<number | null>(null), [shift, setShift] = createSignal<[number, number] | null>(null);
  const [drag, setDrag] = createSignal<[number, number, number, number] | null>(null);
  const notes = () => out()?.project.graphs.find(x => x.id === p.g.id)?.settings.notes ?? [];
  const table = () => out()?.project.tables.find(x => x.id === p.g.table);
  /** The note under the mouse (any of its ends or corners), within 8 screen pixels. */
  const noteAt = (px: number, py: number) => {
    let best: number | null = null, bd = 8 / k();
    notes().forEach((n, i) => {
      const pts = [toPt(n.x, n.y), ...(n.kind === "text" ? [] : [toPt(n.x2, n.y2)]), ...(n.kind === "box" ? [toPt(n.x, n.y2), toPt(n.x2, n.y)] : n.kind === "line" ? [toPt((n.x + n.x2) / 2, (n.y + n.y2) / 2)] : [])];
      const d = Math.min(...pts.map(([a, b]) => Math.hypot(a - px, b - py)));
      if (d < bd) { bd = d; best = i; }
    });
    return best;
  };
  /** The data point under the mouse, within 12 screen pixels. */
  const pointAt = (px: number, py: number) => {
    const near = r()?.points.filter(Boolean).map(q => { const [qx, qy] = toPt(q![1], q![6] ?? q![2]); return { q: q!, d: Math.hypot(qx - px, qy - py) }; }).sort((a, b) => a.d - b.d)[0];
    return near && near.d * k() < 12 ? near.q : null;
  };
  /** Moves a note by (dx, dy) points on the graph, in data units (works on log axes too). */
  const moved = (n: Note, dx: number, dy: number): Note => {
    const mv = (x: number, y: number) => { const [a, b] = toPt(x, y); return toData(a + dx, b + dy); };
    const [x, y] = mv(n.x, n.y), [x2, y2] = n.kind === "text" ? [n.x2, n.y2] : mv(n.x2, n.y2);
    return { ...n, x, y, x2, y2 };
  };
  const bandHere = () => band()?.g === p.g.id ? band() : null;
  // ---------- 0.4.64 (B47): a peak baseline's anchor points: drag, add and delete them ----------
  const [held, setHeld] = createSignal<[number, number] | null>(null);  // the anchor being dragged: index in handles, and where to
  const handles = () => r()?.handles ?? [];
  const handleAt = (px: number, py: number) => {
    let best: number | null = null, bd = 8 / k();
    handles().forEach((h, i) => { const [a, b] = toPt(h[2], h[3]), d = Math.hypot(a - px, b - py); if (d < bd) { bd = d; best = i; } });
    return best;
  };
  /** Saves one data set's anchors on its analysis (the baseline then goes through them; [] finds them again). */
  const setAnchors = (aid: number, set: number, pts: number[][]) => {
    const a = out()?.project.analyses?.find(x => x.id === aid);
    if (!a) return;
    const all = { ...(a.options.anchors ?? {}) };
    if (pts.length) all[String(set)] = [...pts].sort((u, v) => u[0] - v[0]); else delete all[String(set)];
    act({ SetAnalysis: { analysis: { ...a, options: { ...a.options, anchors: all } } } });
  };
  const anchorsOf = (aid: number, set: number) => handles().filter(h => h[0] === aid && h[1] === set).map(h => [h[2], h[3]]);
  const editNote = (i: number) => { const t = prompt("Text", notes()[i]?.text ?? ""); if (t !== null) setG(p.g, s => { s.notes[i] = { ...s.notes[i], text: t }; return s; }); };
  const delNote = (i: number) => { setSel(null); setG(p.g, s => { s.notes.splice(i, 1); return s; }); };
  /** Leaves a point (all its replicates at that X) out of the graph and analyses: the Exclude op. */
  const excludePoint = (q: (number | undefined)[]) => {
    const t = table();
    if (!t || (t.kind !== "xy" && t.kind !== "multi")) return;
    const [c0, w] = spans(t)[q[0]!], r0 = t.kind === "multi" ? t.cols[1].findIndex((v, r) => v === q[1] && t.cols[c0]?.[r] === q[2]) : t.cols[0].findIndex(v => v === q[1]);
    const cells = Array.from({ length: w }, (_, j) => [r0, c0 + j]).filter(([r, c]) => t.cols[c]?.[r] !== null && t.cols[c]?.[r] !== undefined);
    if (r0 >= 0 && cells.length) act({ Exclude: { table: t.id, cells, on: true } }).then(ok => ok && toast("Excluded: it stays in the table in blue italics (Ctrl+E there includes it again).", true));
  };
  /** Double-click: a note edits its text; otherwise the page of Format Graph for what is under the mouse. */
  const dbl = (e: MouseEvent) => {
    if (!r() || tool()) return;
    const [px, py] = at(e), R = r()!, y0 = R.plot[1];
    const i = noteAt(px, py);
    if (i !== null) return editNote(i);
    if (inside(px, py, R.legend, 4)) return formatGraph(p.g, "sets");
    formatGraph(p.g, axisAt(px, py) ?? (py < y0 ? "graph" : "sets"));
  };
  /** The axis under the mouse (0.3.12: right-click › Format Axes opens that axis, not always X). */
  const axisAt = (px: number, py: number) => {
    if (!r()) return null;
    const [x0, , x1, y1] = r()!.plot;
    if (py > y1 && px >= x0 - 10) return "x";
    if (px < x0 && py <= y1 + 10) return "y";
    if (px > x1 && py <= y1 + 10 && p.g.settings.sets.some(x => x?.right)) return "y2";
    return null;
  };
  const menu = (e: MouseEvent) => {
    const [px, py] = at(e), i = r() ? noteAt(px, py) : null, q = r() && i === null ? pointAt(px, py) : null, t = table();
    const name = q ? t?.sets[q[0]]?.title || `Data set ${q[0] + 1}` : "";
    const hi = r() ? handleAt(px, py) : null, h = hi !== null ? handles()[hi] : handles()[0], [dx, dy] = r() ? toData(px, py) : [0, 0];
    openMenu(e, [
      ...(hi !== null ? [{ label: "Delete Anchor", icon: "del", run: () => { const pts = anchorsOf(h[0], h[1]).filter((_, j) => j !== handles().filter(x => x[0] === h[0] && x[1] === h[1]).indexOf(handles()[hi])); if (pts.length < 2) return toast("A baseline needs at least two anchors."); setAnchors(h[0], h[1], pts); } }] : []),
      ...(h && inside(px, py, r()!.plot) ? [{ label: "Add Baseline Anchor Here", icon: "new", run: () => setAnchors(h[0], h[1], [...anchorsOf(h[0], h[1]), [dx, dy]]) },
        { label: "Find Baseline Anchors Again", icon: "fit", run: () => setAnchors(h[0], h[1], []) }, "-" as const] : []),
      ...(i !== null ? [{ label: "Edit Note Text…", icon: "rename", run: () => editNote(i) }, { label: "Delete Note", icon: "del", keys: "Del", run: () => delNote(i) }, "-" as const] : []),
      ...(q ? [...(t?.kind === "xy" || t?.kind === "multi" ? [{ label: `Exclude ${name} at X = ${num(q[1])}`, icon: "exclude", run: () => excludePoint(q) }] : []), { label: `Format ${name}…`, icon: "symbol", run: () => formatGraph(p.g, "sets") }, "-" as const] : []),
      { label: "Format Graph…", icon: "style", run: () => formatGraph(p.g, "sets") }, { label: "Format Axes…", icon: "axis", run: () => formatGraph(p.g, axisAt(px, py) ?? "x") },
      { label: "Axis Break (Gap)…", icon: "axis", run: () => formatGraph(p.g, "y") }, { label: "Region Tools…", icon: "sigma", run: () => zoomTool("region") }, { label: "Zoom to a Box", icon: "zin", run: () => zoomTool("zoom") }, { label: "Zoom Out", icon: "zout", run: () => zoomOut(p.g) }, { label: "Reset Axes", icon: "fit", run: () => resetAxes(p.g) }, "-",
      { label: "Copy Picture", icon: "copy", keys: "Ctrl+C", run: () => copyGraph(p.g.id) }, { label: "Copy Embedded", icon: "copy", run: () => copyEmbedded(p.g.id) }, { label: "Export…", icon: "export", run: () => exportGraph(p.g) }, "-",
      { label: "Go to Data Table", icon: "sheet", run: () => open("data", p.g.table) },
    ]);
  };
  // 0.6.16 (#128): Esc stops Region Tools, Zoom to a Box or Pan wherever the keyboard is (chosen from the right-click
  // menu, the graph did not have it), before it closes a window
  const escTool = (e: KeyboardEvent) => { if (e.key === "Escape" && (tool() || drag())) { e.stopPropagation(); setTool(null); setDrag(null); } };
  document.addEventListener("keydown", escTool, true);
  onCleanup(() => document.removeEventListener("keydown", escTool, true));
  const keys = (e: KeyboardEvent) => {
    if (e.key === "Escape") { if (bandHere() || sel() !== null) e.stopPropagation(); if (!tool() && bandHere()) setBand(null); setTool(null); setDrag(null); setSel(null); }  // 0.6.16: what it clears, not a window too
    if ((e.key === "Delete" || e.key === "Backspace") && sel() !== null) { e.preventDefault(); delNote(sel()!); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c") { e.preventDefault(); copyGraph(p.g.id); }
  };
  /** 0.4.83 (#96): the legend under the mouse (its box), and one being dragged ([which, dx, dy]). */
  const legendAt = (px: number, py: number) => (tool() ? undefined : (r()?.legends ?? []).find(q => inside(px, py, q.box)));
  const [legShift, setLegShift] = createSignal<[number, number, number] | null>(null), [overLegend, setOverLegend] = createSignal(false);
  const [overEdge, setOverEdge] = createSignal(false);
  /** Mouse down: annotate (click or drag), zoom to a box, pan, or select and drag a note. */
  const down = (e: MouseEvent) => {
    if (e.button !== 0 || !r()) return;
    const kind = tool(), [px, py] = at(e), b = (e.currentTarget as HTMLElement).getBoundingClientRect();
    const pt = (m: MouseEvent): [number, number] => [(m.clientX - b.left) / k(), (m.clientY - b.top) / k()];
    const follow = (mv: (q: [number, number]) => void, up: (q: [number, number]) => void) => {
      const m = (x: MouseEvent) => mv(pt(x)), u = (x: MouseEvent) => { removeEventListener("mousemove", m); removeEventListener("mouseup", u); up(pt(x)); };
      addEventListener("mousemove", m); addEventListener("mouseup", u);
    };
    e.preventDefault();
    if (!kind) {
      const b = bandHere();
      if (b) {  // 0.4.66: drag an edge to resize the band, or inside it to move it
        const [ax] = toPt(b.x0, r()!.ylim[0]), [bx] = toPt(b.x1, r()!.ylim[0]), [, y0, , y1] = r()!.plot, near = 5 / k();
        const what = py < y0 || py > y1 ? null : Math.abs(px - ax) < near ? "l" : Math.abs(px - bx) < near ? "r" : px > ax && px < bx && handleAt(px, py) === null && noteAt(px, py) === null ? "m" : null;
        if (what) {
          const go = (qx: number, last: boolean) => {
            const d = qx - px, X = (v: number) => toData(v, y1)[0];
            const [l, rr] = what === "l" ? [X(ax + d), b.x1] : what === "r" ? [b.x0, X(bx + d)] : [X(ax + d), X(bx + d)];
            (last ? setBand : moveBand)({ ...b, x0: Math.min(l, rr), x1: Math.max(l, rr) });  // 0.6.16 (#128): worked out once, on release
          };
          return follow(([qx]) => go(qx, false), ([qx]) => go(qx, true));
        }
      }
      const hi = handleAt(px, py);
      if (hi !== null) return follow(([qx, qy]) => setHeld([qx, qy]), ([qx, qy]) => {
        setHeld(null);
        if (Math.hypot(qx - px, qy - py) < 2) return;
        const h = handles()[hi], same = handles().filter(x => x[0] === h[0] && x[1] === h[1]), j = same.indexOf(h);
        setAnchors(h[0], h[1], same.map((x, n) => n === j ? toData(qx, qy) : [x[2], x[3]]));
      });
      const i = noteAt(px, py);
      setSel(i);
      if (i === null) {  // 0.4.83 (#96): drag a legend to place it (its Custom place, in % of the plot)
        const L = legendAt(px, py);
        if (!L) return;
        return follow(([qx, qy]) => setLegShift([L.group, qx - px, qy - py]), ([qx, qy]) => {
          setLegShift(null);
          const dx = qx - px, dy = qy - py, [r0, r1, r2, r3] = L.ref, cl = (v: number) => Math.min(150, Math.max(-50, Math.round(v * 10) / 10));
          if (Math.hypot(dx, dy) < 2) return;
          const x = cl(((L.box[0] + dx - r0) / (r2 - r0)) * 100), y = cl(((L.box[1] + dy - r1) / (r3 - r1)) * 100);
          setG(p.g, s => { const b = L.group ? s.legend.more?.[L.group - 1] : s.legend; if (b) { b.loc = "custom"; b.x = x; b.y = y; } return s; });
        });
      }
      return follow(([qx, qy]) => setShift([qx - px, qy - py]), ([qx, qy]) => {
        setShift(null);
        if (Math.hypot(qx - px, qy - py) > 2) setG(p.g, s => { s.notes[i] = moved(s.notes[i], qx - px, qy - py); return s; });
      });
    }
    if (kind === "pan") return follow(([qx, qy]) => setShift([qx - px, qy - py]), ([qx, qy]) => { setShift(null); panBy(px - qx, py - qy); });
    const place = (qx: number, qy: number) => {
      setTool(null); setDrag(null);
      if (kind !== "text" && Math.hypot(qx - px, qy - py) < 3) return toast("Drag to draw it.");
      const [x, y] = toData(px, py), [x2, y2] = toData(qx, qy);
      if (kind === "region") return setBand({ g: p.g.id, table: p.g.table, x0: Math.min(x, x2), x1: Math.max(x, x2), mode: band()?.mode ?? "stats", model: band()?.model ?? "line" });
      if (kind === "zoom") return setG(p.g, s => ({ ...s, ...(["xy", "multi", "survival", "sheet"].includes(table()?.kind ?? "") ? { x: { ...s.x, auto: false, min: Math.min(x, x2), max: Math.max(x, x2) } } : {}), y: { ...s.y, auto: false, min: Math.min(y, y2), max: Math.max(y, y2) } }));
      const text = kind === "text" ? prompt("Text", "") : kind === "line" ? "" : prompt(kind === "arrow" ? "Text at the start of the arrow (optional)" : "Label (optional)", "");
      if (text === null || (kind === "text" && !text.trim())) return;
      setG(p.g, s => ({ ...s, notes: [...(s.notes ?? []), { kind, x, y, x2, y2, text, color: "", size: 0, bold: false }] }));
    };
    if (kind === "text") return place(px, py);
    follow(q => setDrag([px, py, ...q]), q => place(...q));
  };
  /** Pan: shifts both axis ranges by (dx, dy) points. */
  const panBy = (dx: number, dy: number) => {
    const R = r()!, [x0, y0, x1, y1] = R.plot, [ax, ay] = toData(x0 + dx, y1 + dy), [bx, by] = toData(x1 + dx, y0 + dy);
    setG(p.g, s => ({ ...s, ...(["xy", "multi", "survival"].includes(table()?.kind ?? "") ? { x: { ...s.x, auto: false, min: ax, max: bx } } : {}), y: { ...s.y, auto: false, min: ay, max: by } }));
  };
  onCleanup(() => { setTip(null); if (tool() === "pan" || tool() === "zoom") setTool(null); });
  return (
    <section class="gview" tabindex="0" onKeyDown={keys}>
      {/* 0.3.14: which graph this is, at a glance (a user could not tell in a project of many graphs). */}
      <div class="thead"><Icon n="graph" /><b class="tname" title="Double-click to rename" onDblClick={() => import("./cmds").then(m => m.C.rename())}>{p.g.name}</b><Help k="graphview" /><span class="muted">of {out()?.project.tables.find(t => t.id === p.g.table)?.name}</span></div>
      <div class="gpage" onWheel={e => { if (e.ctrlKey) { e.preventDefault(); const f = wheelZoom(e); setZoomG(z => Math.min(6, Math.max(0.75, z * f))); } }}>
        <Show when={r()} fallback={<div class="gwait">{err() || (engine()?.error ?? engine()?.status ?? "Drawing the graph…")}</div>}>{R => (
          <div class="gpaper" classList={{ annot: !!tool() && tool() !== "pan", pan: tool() === "pan", onlegend: overLegend(), onedge: overEdge() }} style={{ width: `${R().w * k()}px`, height: `${R().h * k()}px` }} onMouseDown={down} onMouseMove={move} onMouseLeave={() => { setTip(null); setCross(null); }} onDblClick={dbl} onContextMenu={menu}>
            <GraphImg r={R()} scale={k()} />
            <Show when={drag()}>{d => { const [a, b2, c, e] = d().map(v => v * k()); return <svg class="gdrag" width={R().w * k()} height={R().h * k()}>{tool() === "box" || tool() === "zoom" || tool() === "region"
              ? <rect x={Math.min(a, c)} y={Math.min(b2, e)} width={Math.abs(c - a)} height={Math.abs(e - b2)} /> : <line x1={a} y1={b2} x2={c} y2={e} />}</svg>; }}</Show>
            <Show when={sel() !== null && notes()[sel()!]}>{n => { const [x, y] = toPt(n().x, n().y), [dx, dy] = shift() ?? [0, 0]; return <svg class="gdrag" width={R().w * k()} height={R().h * k()}>
              <rect class="nsel" x={(x + dx) * k() - 7} y={(y + dy) * k() - 7} width="14" height="14" /></svg>; }}</Show>
            <Show when={bandHere()}>{b => {
              // 0.6.16 (#128): worked out as the region changes (before, once: resizing left the rectangle where it was)
              const K = () => k(), ax = () => toPt(b().x0, R().ylim[0])[0], bx = () => toPt(b().x1, R().ylim[0])[0], l = () => Math.max(Math.min(ax(), bx()), R().plot[0]);
              const line = (xs: number[], ys: number[]) => xs.map((x, i) => toPt(x, ys[i])).filter(([a, c]) => isFinite(a) && isFinite(c)).map(([a, c]) => `${a * K()},${c * K()}`).join(" ");
              return <svg class="gband" width={R().w * K()} height={R().h * K()}><rect x={l() * K()} y={R().plot[1] * K()} width={Math.max(Math.min(Math.max(ax(), bx()), R().plot[2]) - l(), 0) * K()} height={(R().plot[3] - R().plot[1]) * K()} />
                <For each={bandOut()?.curves ?? []}>{c => <polyline points={line(c[1], c[2])} style={{ stroke: R().colors?.[c[0]] ?? "#0E8C7F" }} />}</For>
                <For each={bandOut()?.marks ?? []}>{m => { const [a, c] = toPt(m[1], m[2]); return <text x={a * K()} y={c * K() - 6}>{m[3]}</text>; }}</For></svg>; }}</Show>
            <Show when={held()}>{d => <svg class="gdrag" width={R().w * k()} height={R().h * k()}><rect class="nsel" x={d()[0] * k() - 5} y={d()[1] * k() - 5} width="10" height="10" /></svg>}</Show>
            <Show when={legShift()}>{d => { const L = (R().legends ?? []).find(q => q.group === d()[0]); return <Show when={L}>{l => <svg class="gdrag" width={R().w * k()} height={R().h * k()}><rect x={(l().box[0] + d()[1]) * k()} y={(l().box[1] + d()[2]) * k()} width={(l().box[2] - l().box[0]) * k()} height={(l().box[3] - l().box[1]) * k()} /></svg>}</Show>; }}</Show>
            <Show when={tool() === "pan" && shift()}>{d => <svg class="gdrag" width={R().w * k()} height={R().h * k()}><rect x={(R().plot[0] + d()[0]) * k()} y={(R().plot[1] + d()[1]) * k()} width={(R().plot[2] - R().plot[0]) * k()} height={(R().plot[3] - R().plot[1]) * k()} /></svg>}</Show>
            <Show when={cross()}>{c => { const S = () => R().span ?? R().plot; return <><i class="xh" style={{ left: `${c()[0] * k()}px`, top: `${S()[1] * k()}px`, height: `${(S()[3] - S()[1]) * k()}px` }} /><i class="yh" style={{ top: `${c()[1] * k()}px`, left: `${S()[0] * k()}px`, width: `${(S()[2] - S()[0]) * k()}px` }} /></>; }}</Show>
          </div>
        )}</Show>
        <Show when={err() && r()}><div class="gerr">{err()}</div></Show>
      </div>
      <Show when={bandHere()}>{b => <BandPanel b={b()} />}</Show>
      <div class="gfoot muted"><span>{p.g.settings.width} × {p.g.settings.height} mm · {p.g.settings.font} {p.g.settings.fontSize} pt</span><span class="grow" />
        <span>{tool() === "pan" ? "Drag to pan · Esc to stop" : bandHere() ? "Drag the region to move it, its edges to resize it · Keep makes it an analysis · Esc closes it" : handles().length ? "Drag a baseline anchor (square) to move it · right-click to add or delete one" : "Drag a note to move it · double-click to format or edit · right-click for more"}</span></div>
      <Show when={tip()}>{t => <div class="gtip" style={{ left: `${t().x + 14}px`, top: `${t().y + 12}px` }}><For each={t().text}>{(l, i) => i() ? <span>{l}</span> : <b>{l}</b>}</For></div>}</Show>
    </section>
  );
};

/** Zoom to a box (one drag) or pan (drag until Esc). */
export const zoomTool = (kind: "zoom" | "pan" | "region") => { setTool(kind); toast(kind === "zoom" ? "Drag a box around the part to zoom into (Esc cancels)." : kind === "region" ? "Drag over part of the curves: the region stays on the graph, with its statistics, area, a quick fit, peaks or spectrum (Esc cancels)." : "Drag the graph to pan; Esc stops.", true); };

/** 0.4.66 (E12): the region tool: a band over part of the X axis that stays on the graph, moves and resizes, and
 * works out for its panel (while it moves) the statistics, area, a quick fit, peaks or the spectrum of each curve. */
type Band = { g: number; table: number; x0: number; x1: number; mode: string; model: string };
type BandOut = { columns: string[]; rows: string[][]; curves: [number, number[], number[]][]; marks: [number, number, number, string][] };
const [band, setBandSig] = createSignal<Band | null>(null), [bandOut, setBandOut] = createSignal<BandOut | null>(null);
let busy = false, next: Band | null = null;
const work = async (b: Band) => {
  if (busy) { next = b; return; }
  busy = true;
  const r = await call<BandOut>("region", { table: b.table, x0: b.x0, x1: b.x1, mode: b.mode, model: b.model });
  busy = false;
  if (r && band()?.g === b.g) setBandOut(r);
  if (next) { const n = next; next = null; work(n); }
};
const setBand = (b: Band | null) => { setBandSig(b); if (b) work(b); else setBandOut(null); };
/** The region while its edge or body is dragged: drawn where it is, worked out when let go. */
const moveBand = (b: Band) => setBandSig(b);
const MODES: [string, string][] = [["stats", "Statistics"], ["integrate", "Integrate"], ["fit", "Quick Fit"], ["peaks", "Quick Peaks"], ["fft", "FFT"]];
/** Keep: the analysis each tab becomes, limited to the band's X range. */
const keepBand = (b: Band) => {
  const t = out()?.project.tables.find(x => x.id === b.table);
  const [kind, o]: [string, Record<string, any>] = { stats: ["linear", {}], integrate: ["auc", {}], peaks: ["peaks", {}], fft: ["signal", { op: "fft" }] }[b.mode] as [string, Record<string, any>]
    ?? (b.model === "line" ? ["linear", {}] : ["fit", { model: b.model }]);
  import("./results").then(m => m.analysisDialog(kind, t, undefined, { ...o, xmin: b.x0, xmax: b.x1 }));
};
const [models] = createResource(() => invoke<{ models: [string, string, string, string, string][] }>("models").then(r => r.models).catch(() => []));
const BandPanel = (p: { b: Band }) => {
  const o = () => bandOut();
  const text = () => o() ? [o()!.columns.join("\t"), ...o()!.rows.map(l => l.join("\t"))].join("\n") : "";
  return <div class="gpanel">
    <div class="gptabs">
      <For each={MODES}>{([m, l]) => <button classList={{ on: p.b.mode === m }} onClick={() => setBand({ ...p.b, mode: m })}>{l}</button>}</For>
      <Show when={p.b.mode === "fit"}><select value={p.b.model} onChange={e => setBand({ ...p.b, model: e.currentTarget.value })}>
        <option value="line">Straight line</option><For each={models() ?? []}>{m => <option value={m[0]} selected={m[0] === p.b.model}>{m[1]}</option>}</For></select></Show>
      <span class="muted">X from {num(+p.b.x0.toPrecision(5))} to {num(+p.b.x1.toPrecision(5))}</span><span class="grow" />
      <button class="btn sm" disabled={!o()?.rows.length} onClick={() => call("copy_text", { text: text() }).then(() => toast("Copied: paste it into a spreadsheet or a document.", true))}>Copy</button>
      <button class="btn sm pri" title="Make this a linked analysis of the table, limited to this X range" onClick={() => keepBand(p.b)}>Keep…</button>
      <button class="btn sm" onClick={() => setBand(null)}>Close</button><Help k="region" />
    </div>
    <div class="gptable"><Show when={o()?.rows.length} fallback={<p class="muted">{o() ? "No points of the curves lie in this range." : "Working it out…"}</p>}>
      <table class="tbl"><thead><tr><For each={o()!.columns}>{c => <th>{c}</th>}</For></tr></thead><tbody><For each={o()!.rows}>{l => <tr><For each={l}>{v => <td>{v}</td>}</For></tr>}</For></tbody></table></Show></div>
  </div>;
};
/** Doubles both axis ranges around their middle (geometric on log axes). */
export const zoomOut = (g: Graph) => {
  const R = lastRender(g.id);
  if (!R) return;
  const wide = ([a, b]: [number, number], log: boolean) => log ? [a / Math.sqrt(b / a), b * Math.sqrt(b / a)] : [a - (b - a) / 2, b + (b - a) / 2];
  const xy = ["xy", "multi", "survival", "sheet"].includes(out()?.project.tables.find(t => t.id === g.table)?.kind ?? ""), [xa, xb] = wide(R.xlim, R.xlog), [ya, yb] = wide(R.ylim, R.ylog);
  setG(g, s => ({ ...s, ...(xy ? { x: { ...s.x, auto: false, min: xa, max: xb } } : {}), y: { ...s.y, auto: false, min: ya, max: yb } }));
};
export const resetAxes = (g: Graph) => setG(g, s => ({ ...s, x: { ...s.x, auto: true }, y: { ...s.y, auto: true } }));

/** Copies the graph to the Windows clipboard as a picture (through Rust; WebView2 blocks the
 *  browser clipboard), for documents and slides. */
/** 0.3.18: Copy Embedded. Pasted into a document, slides or a workbook (Windows), the graph opens again in Datum Plot
 *  when double-clicked there; elsewhere it pastes as a picture. */
export const copyEmbedded = async (id: number) => {
  try { await invoke("copy_embedded", { id }); toast("Graph copied for embedding. Paste it into a document, slides or a workbook; double-click it there to edit it in Datum Plot.", true); }
  catch (e) { toast(`Could not copy the graph: ${e}`); }
};
export const copyGraph = async (id: number) => {
  try { await invoke("copy_graph", { id, dpi: Math.min(600, opts().dpi) }); toast("Graph copied as a picture. Paste it into a document, slides or an email.", true); }
  catch (e) { toast(`Could not copy the picture: ${e}`); }
};

const FORMATS: [string, string][] = [["png", "PNG picture"], ["tiff", "TIFF picture (journals)"], ["svg", "SVG vector (editable text)"], ["pdf", "PDF vector"], ["eps", "EPS vector"]];
/** Export: format, resolution and background, then a Save dialog. */
export const exportGraph = (g: Graph, fmt0 = "png") => openDialog(() => {
  const [fmt, setFmt] = createSignal(fmt0), [dpi, setDpi] = createSignal(String(opts().dpi)), [tr, setTr] = createSignal(false), [cmyk, setCmyk] = createSignal(false);
  const raster = () => fmt() === "png" || fmt() === "tiff";
  return (
    <Dialog title={`Export · ${g.name}`} help="export" okText="Export…" ok={async () => { const p = await call<string | null>("export_graph", { id: g.id, fmt: fmt(), dpi: +dpi(), transparent: tr(), cmyk: cmyk() }); if (p) toast(`Saved ${p}`, true); }}>
      <div class="form">
        <label>Format</label><Pick value={fmt()} set={setFmt} options={FORMATS} />
        <Show when={raster()}><label>Resolution</label><Pick value={dpi()} set={setDpi} options={[["150", "150 dpi (screen)"], ["300", "300 dpi (print, most journals)"], ["600", "600 dpi (line art)"], ["1200", "1200 dpi"]]} /></Show>
        <label>Background</label><Check label="Transparent" value={tr()} set={setTr} />
        <Show when={fmt() === "tiff"}><label>Colour</label><Check label="CMYK for print (journals; LZW compressed)" value={cmyk()} set={setCmyk} /></Show>
      </div>
      <p class="muted">The size is the graph's size ({g.settings.width} × {g.settings.height} mm). Vector files keep text as text, so it stays editable in drawing programs.</p>
    </Dialog>
  );
});

export const newGraph = (table: number) => act({ AddGraph: { table, settings: null } }).then(ok => { if (ok) { const gs = out()!.project.graphs; open("graphs", gs[gs.length - 1].id); } });
