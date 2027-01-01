// Title bar, quick access toolbar, Tell Me and the ribbon (Data, Analyze, Graph, Format, View, Help).
import * as W from "./workflows";
import { aiOn, aiLink } from "./ai";
import { For, Show, JSX, createSignal, createMemo, onMount, createEffect, createRoot } from "solid-js";
import { call, loadOut, toast, out, tab, setTab, setBackstage, openMenu, Item, closeDialog, openDialog, theme, setTheme, item, graph, table, navOpen, setNavOpen, open as openView, curTable, thumbs, setThumbs, opts, setOpts, setOut , setLanguage } from "./store";
import { C, ALL_CMDS } from "./cmds";
import { shown, moduleOn, sampleModules, pickModules, MODULES } from "./modules";
import { is3d, view3d, types3d } from "./viewer";
import * as D from "./dialogs";
import { Icon, LangPick } from "./ui";
import { t, tx, tl } from "./i18n";
import * as F from "./fmt";
import { setG, ERRORS, SIZES, MATRIX, FONTS as GFONTS } from "./format";
import { GraphSettings, Out, invoke } from "./api";
import { formulaDialog } from "./datatable";
import { openConsole, myAnalyses } from "./console";
import { newTable, analyze, graphTypes, importFile, importFiles, runAnalysis, fits, needs } from "./roadmap";
import * as T from "./tools";
import * as L from "./layout";
import { Layout } from "./api";
import { annotate, zoomTool, zoomOut, resetAxes } from "./graph";
import { Help, helpCard, HELP } from "./help";

const GH = "https://github.com/Edgar-Mendonca/Datum-Plot";
export const FONTS = ["Arial", "Calibri", "Segoe UI", "Tahoma", "Verdana", "Times New Roman", "Cambria", "Georgia", "Consolas", "IBM Plex Sans"];
const COLORS: [string, string][] = [["Red", "#C0392B"], ["Orange", "#E67E22"], ["Amber", "#B7950B"], ["Green", "#1E8449"], ["Blue", "#0E8C7F"], ["Dark Blue", "#0C1A2B"], ["Purple", "#7D3C98"], ["Grey", "#7F8C8D"]];
const FILLS: [string, string][] = [["Yellow", "#FFF2CC"], ["Green", "#E2F0D9"], ["Blue", "#DDEBF7"], ["Red", "#FADBD8"], ["Orange", "#FCE4D6"], ["Purple", "#E8DAEF"], ["Grey", "#EDEDED"]];
const pickColor = (k: "c" | "f") => { const i = document.createElement("input"); i.type = "color"; i.value = F.current()[k] || (k === "c" ? "#000000" : "#ffffff"); i.onchange = () => F.setProp(k, i.value); i.click(); };
const colorMenu = (k: "c" | "f"): Item[] => [{ label: k === "c" ? "Automatic" : "No Fill", run: () => F.setProp(k, undefined) }, ...(k === "c" ? COLORS : FILLS).map(([l, v]) => ({ label: l, run: () => F.setProp(k, v), on: F.current()[k] === v })), "-", { label: "More Colors…", run: () => pickColor(k) }];
/** Font and Alignment controls; they act on the selected cells of the data table. */
const Font = () => {
  const s = () => F.current(), [last, setLast] = createSignal<[string, string]>(["#C0392B", "#FFF2CC"]);
  const T = (p: { k: "b" | "i" | "u" | "s"; l: string; t: string; st: JSX.CSSProperties }) => <button class="rb fb" classList={{ on: !!s()[p.k] }} title={p.t} onClick={() => F.toggle(p.k)}><span style={p.st}>{p.l}</span></button>;
  const A = (p: { a: string; i: string; t: string }) => <button class="rb fb" classList={{ on: (s().a || "") === p.a }} title={p.t} onClick={() => F.setProp("a", p.a || undefined)}><Icon n={p.i} /></button>;
  return <>
    <G l="Font" h="font"><div class="fontg">
      <div><select class="ffam" title="Font" value={s().n || ""} onChange={e => F.setProp("n", e.currentTarget.value || undefined)}><option value="">Default font</option><For each={FONTS}>{f => <option value={f} style={{ "font-family": `'${f}'` }}>{f}</option>}</For></select>
        <select class="fsize" title="Font size" value={String(s().z || 12)} onChange={e => F.setProp("z", +e.currentTarget.value === 12 ? undefined : +e.currentTarget.value)}><For each={[8, 9, 10, 11, 12, 13, 14]}>{z => <option value={z}>{z}</option>}</For></select>
        <button class="rb fb" title="Increase font size" onClick={() => F.setProp("z", Math.min(14, (s().z || 12) + 1))}><span>A<sup>+</sup></span></button><button class="rb fb" title="Decrease font size" onClick={() => F.setProp("z", Math.max(8, (s().z || 12) - 1))}><span>A<sup>−</sup></span></button></div>
      <div><T k="b" l="B" t="Bold (Ctrl+B)" st={{ "font-weight": 700 }} /><T k="i" l="I" t="Italic (Ctrl+I)" st={{ "font-style": "italic" }} /><T k="u" l="U" t="Underline (Ctrl+U)" st={{ "text-decoration": "underline" }} /><T k="s" l="S" t="Strikethrough" st={{ "text-decoration": "line-through" }} />
        <span class="fcol"><button class="rb fb" title="Font color" onClick={() => F.setProp("c", last()[0])}><span class="ca">A<i style={{ background: last()[0] }} /></span></button><button class="rb split" onClick={e => openMenu(e, colorMenu("c").map(x => x === "-" || !x.run ? x : { ...x, run: () => { x.run!(); const v = F.current().c; if (v) setLast([v, last()[1]]); } }))}>▾</button></span>
        <span class="fcol"><button class="rb fb" title="Fill color" onClick={() => F.setProp("f", last()[1])}><span class="ca"><Icon n="bucket" /><i style={{ background: last()[1] }} /></span></button><button class="rb split" onClick={e => openMenu(e, colorMenu("f").map(x => x === "-" || !x.run ? x : { ...x, run: () => { x.run!(); const v = F.current().f; if (v) setLast([last()[0], v]); } }))}>▾</button></span></div>
    </div></G>
    <G l="Alignment" h="alignment"><div class="fontg"><div><A a="" i="al" t="Align left" /><A a="c" i="ac" t="Center" /><A a="r" i="ar" t="Align right" /></div><div><button class="rb fb" title="Clear Formatting" onClick={F.clearFmt}><Icon n="clear" /></button></div></div></G>
  </>;
};

/** 0.4.38 (#73): an Analyze-tab analysis: greyed out when it does not fit the open table, with a note saying what it
 *  is meant for (in its tooltip, and shown when clicked); it still opens, as some work on other tables too. */
const an = (id: string, name: string) => ({
  run: () => { if (!fits(id, curTable()?.kind)) toast(needs(id, name), true); runAnalysis(id); },
  get dim() { return !fits(id, curTable()?.kind); },  // getters: the ribbon follows the table that is open
  get note() { return fits(id, curTable()?.kind) ? undefined : needs(id, name); },
  get hide() { return !shown(id); },  // 0.4.48 (K1): its module is switched off
});
const B = (p: { i: string; l: string; run?: (e: MouseEvent) => void; big?: boolean; on?: boolean; off?: boolean; dim?: boolean; note?: string; dd?: (e: MouseEvent) => void; title?: string; soon?: boolean; hide?: boolean }) => <Show when={!p.hide}>{p.big && p.run && p.dd ? (
  // Split button: the picture runs the command, the label opens the menu.
  <div class="rbw big splitbig" classList={{ on: p.on }}>
    <button class="rb top" title={tx(p.title ?? p.l)} onClick={e => p.run!(e)}><Icon n={p.i} /></button>
    <button class="rb bot" title={t("{0} options", tx(p.l))} onClick={e => p.dd!(e)}><span>{tx(p.l)}</span><b class="car">▾</b></button>
  </div>
) : (
  <div class="rbw" classList={{ big: p.big }}>
    <button class="rb" classList={{ big: p.big, on: p.on, soonb: p.soon, dim: p.dim }} disabled={p.off} title={tx(p.title ?? p.l) + (p.note ? `\n${tx(p.note)}` : "")} onClick={e => (p.run ?? p.dd)?.(e)}><Icon n={p.i} />{p.big ? <span>{tx(p.l)}{p.dd && !p.run ? " ▾" : ""}</span> : <span>{tx(p.l)}</span>}{!p.big && p.dd && !p.run && <b class="car">▾</b>}</button>
    {p.run && p.dd && <button class="rb split" onClick={e => p.dd!(e)}>▾</button>}
  </div>
)}</Show>;
/** A ribbon group. 0.3.17 (#9): on a narrow window it folds into one labelled button that opens its commands,
 *  with their names, below it (the panel is placed with fixed coordinates so the ribbon does not clip it). */
const [unfolded, setUnfolded] = createSignal<HTMLElement | null>(null);
const G = (p: { l: string; h?: string; p?: number; children: JSX.Element }) => {
  let el!: HTMLDivElement;
  const toggle = (e: MouseEvent) => {
    e.stopPropagation();
    if (unfolded() === el) return setUnfolded(null);
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect(), items = el.querySelector<HTMLElement>(".items")!;
    // Below the whole group, so its name and ? stay visible above the commands.
    items.style.left = `${Math.max(4, Math.min(r.left, innerWidth - 420))}px`; items.style.top = `${el.getBoundingClientRect().bottom + 1}px`;
    setUnfolded(el);
  };
  return <div class="grp" ref={el} data-p={p.p ?? 9} classList={{ open: unfolded() === el }} onClick={e => { if (unfolded() === el && (e.target as HTMLElement).closest(".items button")) setTimeout(() => setUnfolded(null)); }}>
    <button class="gfold" title={t("{0}: click for its commands", tx(p.l))} onClick={toggle}><svg class="ic"><use href="#i-list" /></svg><span>{tx(p.l)} ▾</span></button>
    <div class="items">{p.children}</div><div class="cap">{tx(p.l)}{p.h && <Help k={p.h} />}</div></div>;
};
addEventListener("mousedown", e => { const u = unfolded(); if (u && !u.contains(e.target as Node)) setUnfolded(null); });
addEventListener("resize", () => setUnfolded(null));
const S = (p: { children: JSX.Element }) => <div class="stack">{p.children}</div>;

/** Tell Me / command search (Ctrl+K, Alt+Q). */
export const palette = () => openDialog(() => {
  const [q, setQ] = createSignal(""), [k, setK] = createSignal(0);
  const list = createMemo(() => { const s = q().toLowerCase(); return ALL_CMDS.filter(c => c[0].toLowerCase().includes(s) && shown((c[1] as { key?: string }).key ?? "")).slice(0, 14); });
  const go = (i: number) => { const c = list()[i]; if (c) { closeDialog(); setTimeout(() => c[1]()); } };
  let input!: HTMLInputElement;
  onMount(() => input.focus());
  return (
    <div class="ov top" onMouseDown={e => e.target === e.currentTarget && closeDialog()}>
      <div class="pal">
        <input ref={input} placeholder="Tell me what you want to do" value={q()} onInput={e => { setQ(e.currentTarget.value); setK(0); }}
          onKeyDown={e => { if (e.key === "ArrowDown") { e.preventDefault(); setK(Math.min(list().length - 1, k() + 1)); } else if (e.key === "ArrowUp") { e.preventDefault(); setK(Math.max(0, k() - 1)); } else if (e.key === "Enter") { e.preventDefault(); go(k()); } else if (e.key === "Escape") closeDialog(); }} />
        <div class="pl"><For each={list()}>{(c, i) => <button classList={{ on: i() === k() }} onMouseEnter={() => setK(i())} onClick={() => go(i())}><span>{c[0]}</span>{c[2] && <kbd>{c[2]}</kbd>}</button>}</For></div>
      </div>
    </div>
  );
});

/** The undo (or redo) list: picking a change takes it back with every change after it. */
const steps = (e: MouseEvent, redo: boolean) => openMenu(e, ((redo ? out()?.redo_steps : out()?.undo_steps) ?? []).map((n, i) => ({ label: `${i + 1}. ${n}`, run: async () => setOut(await call<Out>("history", { redo, steps: i + 1 })) })));
export const TitleBar = (p: { update: string | null }) => (
  <header class="top">
    <div class="bar">
      <div class="qat">
        <img src="logo.svg" alt="" class="logo" />
        <button title="Save (Ctrl+S)" onClick={() => C.save()}><Icon n="save" /></button>
        <button title="Save As (Ctrl+Shift+S)" onClick={() => C.save(true)}><Icon n="saveas" /></button>
        {/* 0.4.54 (I10): Undo and Redo with the list of the changes they take back, as in Datum Plan */}
        <button title={`Undo${out()?.undo_steps?.[0] ? `: ${out()!.undo_steps![0]}` : ""} (Ctrl+Z)`} disabled={!out()?.undo} onClick={C.undo}><Icon n="undo" /></button>
        <button class="qdd" title="Undo several changes" disabled={!out()?.undo} onClick={e => steps(e, false)}>▾</button>
        <button title={`Redo${out()?.redo_steps?.[0] ? `: ${out()!.redo_steps![0]}` : ""} (Ctrl+Y)`} disabled={!out()?.redo} onClick={C.redo}><Icon n="redo" /></button>
        <button class="qdd" title="Redo several changes" disabled={!out()?.redo} onClick={e => steps(e, true)}>▾</button>
        <button title="Print (Ctrl+P)" onClick={C.print}><Icon n="print" /></button>
      </div>
      <div class="title">{out() ? `${out()!.project.name}${out()!.dirty ? " •" : ""} — Datum Plot` : "Datum Plot"}</div>
      <button class="search" onClick={palette} title="Tell me what you want to do (Alt+Q)"><Icon n="search" /><span>Tell me what you want to do</span><kbd>Ctrl+K</kbd></button>
      <Show when={p.update}><button class="upd" onClick={() => setBackstage("about")}>Update {p.update} available</button></Show>
      <button class="theme" title="Theme: Auto follows Windows" onClick={() => setTheme(theme() === "auto" ? "light" : theme() === "light" ? "dark" : "auto")}>Theme · {tx(theme() === "auto" ? "Auto" : theme() === "light" ? "Light" : "Dark")}</button>
    </div>
    <nav class="tabs">
      <button class="file" onClick={() => setBackstage("home")}>File</button>
      <For each={[["data", "Data"], ["analyze", "Analyze"], ["mods", "Modules"], ["graph", "Graph"], ["layout", "Layout"], ["tools", "Tools"], ["view", "View"], ["help", "Help"]]}>{([k, l]) => <button classList={{ on: tab() === k }} onClick={() => setTab(k)}>{tx(l)}</button>}</For>
      <Show when={item().s === "graphs"}><div class="ctxgrp"><small>Graph Tools</small><span><button classList={{ on: tab() === "format" }} onClick={() => setTab("format")}>Format</button><Show when={is3d(graph(), curTable())}><button classList={{ on: tab() === "g3d" }} onClick={() => setTab("g3d")}>3D</button></Show></span></div></Show>
      <Show when={item().s === "layouts" && L.openLayout()}><div class="ctxgrp"><small>Layout Tools</small><span><button classList={{ on: tab() === "larr" }} onClick={() => setTab("larr")}>Arrange</button></span></div></Show>
    </nav>
  </header>
);

/** Fits the ribbon to the window: tighter spacing first, then (0.3.17, #9) whole groups fold from the right into one
 *  labelled button each, instead of leaving icons without names. The folded button takes the group's first icon. */
const fitRibbon = (el: HTMLElement) => {
  const fit = () => {
    const gs = [...el.querySelectorAll<HTMLElement>(":scope > .grp")];
    el.dataset.fit = "0"; gs.forEach(g => delete g.dataset.fit);
    // 0.5.23 (#103): three lines pushed the group's name out of the ribbon; such a name widens its button to two lines.
    // Measured with every group unfolded, so each fit starts from the same sizes and ends with them (no endless refits).
    el.querySelectorAll<HTMLElement>(".rb.big > span").forEach(s => {
      const b = s.parentElement!, lh = parseFloat(getComputedStyle(s).lineHeight) || 13;
      b.style.maxWidth = "";
      for (let w = 94; s.offsetHeight > lh * 2 + 2 && w <= 190; w += 8) b.style.maxWidth = `${w}px`;
    });
    const over = () => el.scrollWidth > el.clientWidth + 1;
    if (!over()) return;
    el.dataset.fit = "1";
    // 0.4.54: the least used groups fold first (data-p, low first), the rightmost first among equals; never the first
    const order = gs.slice(1).map((g, i) => [g, +(g.dataset.p ?? 9), i] as const).sort((a, b) => a[1] - b[1] || b[2] - a[2]).map(x => x[0]);
    for (const g of order) {
      if (!over()) break;
      const icon = g.querySelector(".items use")?.getAttribute("href");
      if (icon) g.querySelector(".gfold use")?.setAttribute("href", icon);
      g.dataset.fit = "fold";
    }
  };
  // Re-fit when the window resizes, the tab changes, or a group's own content grows later (the font list loads after
  // the Data tab appears). One fit per 16 ms (a timer, not a frame: frames can pause); a fit ends with the same sizes, so it does not wake itself again.
  let queued = false;
  const later = () => { if (!queued) { queued = true; setTimeout(() => { queued = false; fit(); el.querySelectorAll<HTMLElement>(":scope > .grp").forEach(g => ro.observe(g)); }, 16); } };
  const ro = new ResizeObserver(later);
  ro.observe(el);
  new MutationObserver(later).observe(el, { childList: true, subtree: false });
};
const gs = (): GraphSettings | undefined => graph()?.settings;
/** 0.4.54: a key press on the data grid (Ctrl+D fills down, Ctrl+E excludes). */
const grid = (k: string) => document.querySelector(".dgrid")?.dispatchEvent(new KeyboardEvent("keydown", { key: k, ctrlKey: true, bubbles: true }));
/** 0.4.54 (I10): Data › Number: the decimals data tables show (File › Options › Decimals; −1 = as typed). */
const dec = () => opts().decimals ?? -1;
/** 0.4.55 (K2): a module's example projects (as on Home), opened as a new project. */
const examples = async (e: MouseEvent, m: string) => { const at = { x: (e.currentTarget as HTMLElement).getBoundingClientRect().left, y: (e.currentTarget as HTMLElement).getBoundingClientRect().bottom + 2 };
  const ts = await call<{ id: string; name: string }[]>("templates"); openMenu(at, (ts ?? []).filter(x => sampleModules(x.id).includes(m)).map(x => ({ label: x.name, run: () => loadOut("new_project", { template: x.id }) }))); };
const setDec = (d: number) => { setOpts({ ...opts(), decimals: d }); invoke("set_options", { opts: opts() }).catch(() => {}); toast(d < 0 ? "Data tables show values as typed." : `Data tables show ${d} decimal place${d === 1 ? "" : "s"}.`, true); };
const decTitle = () => `Decimal places shown in data tables (now: ${dec() < 0 ? "as typed" : dec()}); values are stored exactly`;
/** 0.4.52 (D49): Graph Tools › 3D: the views (name, tilt, turn), the colour maps, and which 3D graphs are lit or shadowed. */
const VIEWS: [string, number, number][] = [["Corner", 28, -60], ["Front", 0, -90], ["Side", 0, 0], ["Top", 90, -90]];
const turn = (a: number) => ((a + 540) % 360) - 180;
const lit = () => ["surface", "trisurf"].includes(gs()?.column ?? "");
/** Leaves Graph Tools › 3D when the graph shown is not a 3D graph. */
createRoot(() => createEffect(() => { if (tab() === "g3d" && !is3d(graph(), curTable())) setTab("graph"); if (tab() === "larr" && !L.openLayout()) setTab("layout"); }));
const shadowed = () => ["surface", "wireframe", "trisurf"].includes(gs()?.column ?? "");
const setGS = (f: (s: GraphSettings) => void) => { const g = graph(); if (!g) return toast("Open a graph first."); setG(g, s => { f(s); return s; }); };
/** 0.3.14: choosing error bars keeps Each Replicate on column and grouped graphs, which draw both; XY graphs show
 *  either the replicates or the means with their bars, so there the choice switches back to means. */
const errorMenu = (): Item[] => { const xy = ["xy", "multi", "sheet"].includes(curTable()?.kind ?? "xy");
  return ERRORS.map(([k, l]) => ({ label: l, on: gs()?.error === k && (!xy || gs()?.points !== "each"), run: () => setGS(s => { s.error = k; if (xy) s.points = "mean"; }) })); };
const sizeMenu = (): Item[] => SIZES.map(([l, w, h]) => ({ label: l, on: gs()?.width === w && gs()?.height === h, run: () => setGS(s => { s.width = w; s.height = h; }) }));
const COLUMNS: [string, string][] = [["scatter", "Scatter dot plot (mean ± error)"], ["bars", "Bars (mean ± error)"], ["box", "Box and whiskers"], ["violin", "Violin"], ["mean", "Mean ± error only"], ["paired", "Before–after (rows joined)"], ["raincloud", "Raincloud (half violin, box and points)"], ["ridgeline", "Ridgeline (each group's density, stacked)"], ["kde", "Kernel densities, overlaid"], ["venn", "Venn diagram (two or three sets of items)"], ["taylor", "Taylor diagram (the first data set is the reference)"]];
const GROUPED: [string, string][] = [["bars", "Grouped bars"], ["box", "Grouped box and whiskers"], ["violin", "Grouped violins"], ["stacked", "Stacked bars"], ["percent", "Stacked to 100%"], ["scatter", "Grouped dots (mean ± error)"], ["lines", "Lines (interaction plot)"], ["heatmap", "Heat map of the means"], ["radar", "Radar (the rows are the spokes)"], ["bars3d", "3D bars (rows × data sets)"]];
const PARTS: [string, string][] = [["pie", "Pie"], ["donut", "Donut"], ["percent", "Bars stacked to 100%"]];
/** D19: XY tables can be a waterfall; tables of many variables a scatter, a ternary or a bubble graph. */
const XYTYPES: [string, string][] = [["scatter", "Points and lines"], ["waterfall", "Waterfall (each curve lifted above the last)"], ["ribbon3d", "3D ribbons (each data set at its own depth)"], ["wall3d", "3D walls (each data set filled down, at its own depth)"]];
const MULTITYPES: [string, string][] = [["scatter", "Scatter (the first variable on X)"], ["param3d", "Parametric surface (U, V, X, Y, Z)"], ["taylor", "Taylor diagram (the first variable is the reference)"], ["clustermap", "Clustered heat map with dendrograms"], ["corrplot", "Correlation plot (circles and r)"], ["parallel", "Parallel coordinates (each row a line)"], ["windrose", "Wind rose (direction in degrees, then speed)"], ["matrix", "Scatter matrix (every pair of variables)"], ["marginal", "Scatter with marginal distributions (first two)"], ["density2d", "2D density (first two variables)"], ["ternary", "Ternary (the first three variables as shares)"], ["bubble", "Bubble (X, Y, size and colour)"], ["scatter3d", "3D scatter (X, Y, Z and colour)"], ["trisurf", "3D surface from points (X, Y, Z…)"], ["line3d", "3D line (X, Y, Z and colour)"], ["vector", "Vector field (X, Y and arrow components)"]];
const pickMenu = (list: [string, string][]): Item[] => list.map(([k, l]) => ({ label: l, on: (gs()?.column || "scatter") === k || (k === "scatter" && !list.some(x => x[0] === gs()?.column)), run: () => setGS(s => { s.column = k; }) }));
const columnMenu = (): Item[] => ["xy", "sheet"].includes(curTable()?.kind ?? "") ? pickMenu(XYTYPES) : curTable()?.kind === "multi" ? pickMenu(MULTITYPES) : curTable()?.kind === "matrix" ? MATRIX.map(([k, l]) => ({ label: l, on: (gs()?.column || "contour") === k, run: () => setGS(s => { s.column = k; }) })) : curTable()?.kind === "parts" ? PARTS.map(([k, l]) => ({ label: l, on: (gs()?.column || "pie") === k, run: () => setGS(s => { s.column = k; }) })) : curTable()?.kind === "grouped" || curTable()?.kind === "contingency" ? [...GROUPED.map(([k, l]) => ({ label: l, on: (gs()?.column || "bars") === k, run: () => setGS(s => { s.column = k; }) })), "-",
  { label: "Show Each Value", on: gs()?.points === "each", run: () => setGS(s => { s.points = s.points === "each" ? "mean" : "each"; }) }] : [...COLUMNS.map(([k, l]) => ({ label: l, on: (gs()?.column || "scatter") === k, run: () => setGS(s => { s.column = k; }) })), "-",
  { label: "Show Each Value", on: gs()?.points === "each", run: () => setGS(s => { s.points = s.points === "each" ? "mean" : "each"; }) }];
const ZOOM = (): Item[] => [{ label: "Region Tools", icon: "sigma", run: () => zoomTool("region") }, { label: "Zoom to a Box", icon: "zin", run: () => zoomTool("zoom") }, { label: "Pan (drag)", run: () => zoomTool("pan") }, { label: "Zoom Out", icon: "zout", run: () => { const g = graph(); if (g) zoomOut(g); } },
  { label: "Reset Axes", icon: "fit", run: () => { const g = graph(); if (g) resetAxes(g); } }];
const ANNOT = (): Item[] => [...[["text", "Text"], ["arrow", "Arrow"], ["line", "Line"], ["box", "Box"]].map(([k, l]) => ({ label: l, run: () => annotate(k) })), "-", { label: "Edit Notes…", run: () => C.format("notes") }];
/** Runs `f` on the open layout (or says how to get one). */
const lay = (f: (l: Layout) => void) => { const it = item(), l = it.s === "layouts" ? out()?.project.layouts?.find(x => x.id === it.id) : undefined; if (l) f(l); else toast(out()?.project.layouts?.length ? "Open a layout first (Layouts in the navigator)." : "Make a layout first: New Layout."); };
const exportMenu = (): Item[] => [["Export…", "png"], ["PNG picture", "png"], ["TIFF picture", "tiff"], ["SVG vector", "svg"], ["PDF vector", "pdf"], ["EPS vector", "eps"]].map(([l, f], i) => ({ label: l, icon: i ? undefined : "export", run: () => C.exportG(f) }));
export const Ribbon = () => (
  <section class="ribbon" ref={fitRibbon}>
    <Show when={tab() === "data"}>
      <G l="Clipboard" h="clipboard"><B big i="paste" l="Paste" run={() => document.execCommand("paste")} dd={e => openMenu(e, [{ label: "Paste", icon: "paste", run: () => document.execCommand("paste"), keys: "Ctrl+V" }, { label: "Paste Special…", icon: "paste", run: () => D.pasteSpecial(), keys: "Ctrl+Alt+V" }, "-", { label: "Paste Values", run: () => F.target()?.paste?.("values", false) }, { label: "Paste Formatting", icon: "paint", run: () => F.target()?.paste?.("formats", false) }, { label: "Paste Transposed", run: () => F.target()?.paste?.("all", true), keys: "Ctrl+T" }])} />
        <S><B i="cut" l="Cut" run={() => document.execCommand("cut")} /><B i="copy" l="Copy" run={() => document.execCommand("copy")} /><B i="paint" l="Format Painter" run={F.paint} on={F.painter() !== null} /></S></G>
      <Font />
      {/* 0.4.54 (I10): every tool shown as a button, in compact stacks, so the tab fits a 1440-pixel window */}
      <G l="Create" h="insert" p={6}><B big i="sheet" l="New Table" title="Choose a kind of data table" run={newTable} /><B big i="graph" l="New Graph" title="A graph of the open table" run={C.newGraph} /><S><B i="import" l="Import" title="A CSV, TXT, .xlsx, .pzfx, .h5 or .nc file; plate-reader sheets become plates" run={importFile} /><B i="folder" l="Several Files" title="Several runs at once: one data set per file" run={importFiles} /><B i="image" l="Digitize Graph" title="Read the points of a graph from its picture into a table" run={T.digitize} /></S></G>
      <G l="Data Sets" h="values" p={4}><S><B i="addset" l="Add Data Set" run={C.addSet} /><B i="del" l="Remove Data Set" title="Delete data sets (columns) and their values" run={C.removeSets} /><B i="opts" l="Format Data Set" title="Its title, how values are entered and how many replicates" run={() => C.formatSet()} /></S>
        <S><B i="addrow" l="Add 10 Rows" run={() => C.rows(10)} /><B i="delrow" l="Remove Last Row" run={() => C.rows(-1)} /><B i="filldown" l="Fill Down" title="Ctrl+D" run={() => grid("d")} /></S></G>
      <G l="Editing" h="transform" p={5}><S><B i="find" l="Find" title="Ctrl+F" run={T.findDialog} /><B i="sort" l="Sort" run={T.sortDialog} /><B i="exclude" l="Exclude" title="Exclude / Include: leave the selected values out of graphs and analyses, or take them back (Ctrl+E)" run={() => grid("e")} /></S>
        <S><B i="filter" l="Exclude Rows" title="Exclude rows by a rule" run={T.excludeRows} /><B i="check" l="Check Data" {...an("A18", "Check Data")} /><B i="exclude" l="Find Outliers" {...an("A16", "Find Outliers")} /></S>
        <S><B i="fx" l="Column Formula" title="Fill a data set from the others: log10(A), (B - mean(B)) / sd(B)…" run={() => { const t = curTable(); if (t) formulaDialog(t); else toast("Open a data table first."); }} /><B i="fx" l="Transform" title="A new table of log, 1/X, normalised… values" {...an("A15", "Transform")} /><B i="table" l="Reshape" title="Stack or unstack, split, pivot tables, join tables, row and column statistics, filter rows, reduce rows, remove duplicates, fill gaps" {...an("A28", "Reshape")}
          dd={e => openMenu(e, [{ label: "Reshape…", icon: "table", run: () => an("A28", "Reshape").run() }, { label: "Matrix Tools…", icon: "grid", run: () => an("A30", "Matrix Tools").run() }, { label: "Change Table Type…", icon: "sheet", run: () => T.convertDialog() }])} /></S></G>
      <G l="Number" h="number" p={1}><div class="fontg"><div><button class="rb fb" title={`More decimal places. ${decTitle()}`} onClick={() => setDec(dec() < 0 ? 3 : Math.min(10, dec() + 1))}><span>.0<sup>+</sup></span></button><button class="rb fb" title={`Fewer decimal places. ${decTitle()}`} onClick={() => setDec(dec() < 0 ? 2 : Math.max(0, dec() - 1))}><span>.0<sup>−</sup></span></button></div>
        <div><button class="rb fb" classList={{ on: dec() < 0 }} title="Show values as they were typed" onClick={() => setDec(-1)}><span class="small">As typed</span></button></div></div></G>
      <G l="Item" h="item" p={1}><S><B i="rename" l="Rename" run={C.rename} /><B i="copy" l="Duplicate" run={C.duplicate} /><B i="del" l="Delete" run={C.del} /></S></G>
    </Show>
    <Show when={tab() === "analyze"}>
      <G l="Analyze" h="analyze"><B big i="sigma" l="Analyze…" title="Choose an analysis" run={() => analyze()} /><B big i="search" l="Test Chooser" title="A few questions open the right analysis" run={T.testChooser} /></G>
      <G l="Statistics" h="statistics"><S><B i="sigma" l="Descriptive" {...an("B1", "Statistics")} /><B i="check" l="Normality" {...an("B2", "Normality")} /><B i="exclude" l="Outliers" {...an("B3", "Outliers")} /></S>
        <S><B i="table" l="Frequency" title="Histogram and cumulative distribution" {...an("D4", "Frequency")} /><B i="dash" l="Fractions" title="Parts as a percentage of the whole" {...an("A6", "Fractions")} /><B i="xy" l="Correlation" {...an("B16", "Correlation")} /></S><S><B i="sigma" l="Power" title="Power and sample size" {...an("B23", "Power")} /><B i="curve" l="Distribution Fit" title="Which distribution fits: normal, log-normal, Weibull, gamma…, with AIC, goodness-of-fit tests and a Q–Q plot" {...an("B50", "Distribution Fit")} /></S><S><B i="repeat" l="Simulate" title="Simulate data from a model with noise, and a Monte Carlo study of its analysis (0.5.11)" run={W.simulateTask} /><B i="cube" l="Parametric Surface" title="A 3D surface from X(U, V), Y(U, V) and Z(U, V) (0.5.17)" run={W.parametricTask} /><B i="curve" l="Time Series" title="Autocorrelation, ARIMA forecasts, seasonal decomposition (0.5.12)" {...an("B56", "Time Series")} /></S></G>
      <G l="Compare Groups" h="compare"><B big i="err" l="t-test" {...an("B4", "Compare Groups")} /><B big i="table" l="One-way ANOVA" {...an("B6", "One-way ANOVA")} />
        <S><B i="err" l="Nonparametric" {...an("B5", "Nonparametric")} /><B i="list" l="Multiple Comparisons" {...an("B7", "Multiple Comparisons")} /><B i="sigma" l="Effect Sizes" {...an("B8", "Effect Sizes")} /></S><S><B i="group" l="Nested" title="Nested t-test or one-way ANOVA: subgroups (batches, animals) within groups" {...an("B20", "Nested")} /><B i="list" l="Multiple t-tests" title="One t-test per row (genes, proteins), with false discovery rate and a volcano plot" {...an("B33", "Multiple t-tests")} /></S></G>
      <G l="Regression" h="regression"><B big i="line" l="Linear Regression" {...an("B9", "Regression")} /><B big i="curve" l="Curve Fit" {...an("B10", "Curve Fit")} />
        <S><B i="xy" l="Interpolate" {...an("B13", "Interpolate")} /><B i="curve" l="Global Fit" title="Shared parameters; compare models" {...an("B12", "Global Fit")} /><B i="cols" l="Multiple" title="Multiple, logistic or Poisson regression: several predictors at once" {...an("B21", "Multiple")} /></S><S><B i="sigma" l="Fit and Rank" title="Every library model fitted and ranked by AICc (0.5.13)" {...an("B57r", "Fit and Rank")} /><B i="line" l="Segmented" title="A broken line with fitted breakpoints (0.5.13)" {...an("B57s", "Segmented")} /><B i="curve" l="ODE Fit" title="Fit a differential equation dY/dX = f(X, Y) (0.5.13)" {...an("B57", "ODE Fit")} /></S><S><B i="curve" l="Convolution Fit" title="A model blurred by the instrument response (0.5.13)" {...an("B57c", "Convolution Fit")} /><B i="curve" l="Implicit Fit" title="Circles, ellipses and any curve f(X, Y) = 0" {...an("B46", "Implicit Fit")} /><B i="cols" l="Discriminant" title="Which combination of variables separates the groups; classify rows" {...an("B51d", "Discriminant")} /></S></G>
      <G l="More"><S><B i="table" l="Two-way ANOVA" title="Two factors: a grouped table" {...an("B15", "More")} /><B i="grid" l="Contingency" title="Chi-square and Fisher's exact test on counts" {...an("B17", "Contingency")} /><B i="table" l="MANOVA" title="Do groups differ on several variables together? (a table of many variables)" {...an("B51", "MANOVA")} /></S><S><B i="group" l="PCA" title="Principal component analysis: the main patterns in many variables" {...an("B22", "PCA")} /><B i="group" l="Clusters" title="Group similar rows: hierarchical or k-means clustering" {...an("B22c", "Clusters")} /><B i="group" l="Factor Analysis" title="Hidden factors behind many variables (maximum likelihood, varimax)" {...an("B51f", "Factor Analysis")} /></S></G>
      <G l="Modules" h="modules" p={1}><B big i="cube" l="Modules Tab" title="The tools of each field (Life Sciences, Engineering, Quality) are on the Modules tab" run={() => setTab("mods")} /></G>
    </Show>
    {/* 0.4.55 (K2): one Modules tab, a group per module that is on, and the module picker */}
    <Show when={tab() === "mods"}>
      <Show when={moduleOn("life")}><G l="Life Sciences" h="lifesci"><B big i="curve" l="IC50 / EC50" title="Dose-response: IC50 or EC50 with its 95% CI, Hill slope, pIC50" {...an("B38", "IC50 / EC50")} /><B big i="repeat" l="Compare Dose–Response" title="A guided task: dose-response files read by their headings and units, each compound fitted and their IC50s compared (0.5.5)" run={W.doseTask} /><B big i="line" l="Survival" title="Kaplan-Meier curves, median survival, log-rank test and hazard ratios" {...an("B19", "Survival")} />
        <S><B i="err" l="Bland-Altman" title="Agreement of two methods" {...an("B18", "Bland-Altman")} /><B i="curve" l="ROC Curve" title="How well a test separates two groups" {...an("B18r", "ROC Curve")} /><B i="grid" l="Agreement" title="Two ratings of the same items: Cohen's kappa and McNemar's test" {...an("B34c", "Agreement")} /></S>
        <S><B i="graph" l="Area" title="Area under the curve and peaks" {...an("B14", "Area")} /><B i="open" l="Examples" title="Open an example project of this field" dd={e => examples(e, "life")} /></S></G></Show>
      <Show when={moduleOn("eng")}><G l="Engineering & Materials" h="materials"><B big i="line" l="Tensile Test" title="Modulus, yield, UTS, elongation and toughness" {...an("B27", "Materials")} /><B big i="repeat" l="Compare Tensile Tests" title="A guided task: one file per specimen, read by its headings and units, compared between lots (0.5.4)" run={W.tensileTask} />
        <S><B i="sigma" l="Weibull" title="Weibull modulus and characteristic strength" {...an("B29", "Weibull")} /><B i="log" l="Arrhenius" title="Activation energy from rates at several temperatures" {...an("B28", "Arrhenius")} /><B i="line" l="S–N Curves" title="Fatigue: Basquin fit of stress against cycles to failure, with run-outs" {...an("B30", "S–N Curves")} /></S>
        <S><B i="curve" l="DSC / TGA" title="Thermal analysis: DSC onsets, peaks and enthalpies; TGA steps and mass loss" {...an("B31", "DSC / TGA")} /><B i="curve" l="Peaks" title="Find peaks above a baseline: positions, widths, areas; baselines; fit peaks of eight shapes" {...an("B24", "Peaks")} /><B i="graph" l="Signal" title="Fourier spectrum, filters, envelope, correlation, power spectral density, signal-to-noise, rise and fall time, convolution" {...an("B25", "Signal")} /></S>
        <S><B i="curve" l="Smooth" title="Smooth, differentiate or integrate" {...an("B14s", "Smooth")} /><B i="grid" l="Surface Fit" title="Fit Z = f(X, Y): plane, quadratic, cubic or a 2D Gaussian peak" {...an("B26", "Surface Fit")} />{moduleOn("life") ? <B i="open" l="Examples" title="Open an example project of this field" dd={e => examples(e, "eng")} /> : <B i="graph" l="Area" title="Area under the curve and peaks" {...an("B14", "Area")} />}</S>
        <S><B i="curve" l="Multi-peak Fit" title="Fit several peaks at once, each its own shape, with the sum and each peak drawn" {...an("B48", "Multi-peak Fit")} /><Show when={!moduleOn("life")}><B i="open" l="Examples" title="Open an example project of this field" dd={e => examples(e, "eng")} /></Show></S></G></Show>
      <Show when={moduleOn("quality")}><G l="Quality" h="quality"><B big i="line" l="Control Chart" title="Individuals, X̄–R, X̄–S or p chart with capability" {...an("B35c", "Quality")} /><S><B i="table" l="New Design" title="A two-level factorial design as a new table" run={T.newDesign} /><B i="sigma" l="Factorial Analysis" title="Effects, Pareto chart and main effects of a factorial design" {...an("B35d", "Factorial Analysis")} /></S><S><B i="sigma" l="Process Assessment" title="Control chart, capability (Cp, Cpk, Pp, Ppk, Cpm), parts per million and normality on one page" {...an("K6", "Process Assessment")} /><B i="repeat" l="Assess a Process" title="A guided task: measurements in time order from files, assessed against the specification (0.5.7)" run={W.processTask} /></S></G></Show>
      <Show when={moduleOn("chem")}><G l="Analytical Chemistry" h="chem"><B big i="line" l="Calibration" title="A calibration line from standards, LOD and LOQ, and unknowns' concentrations" {...an("K5", "Calibration")} /><B big i="repeat" l="Calibration and Unknowns" title="A guided task: standards and unknown samples from files, read by their headings (0.5.6)" run={W.calibTask} /></G></Show>
      <Show when={moduleOn("astro")}><G l="Astronomy" h="astro"><B big i="curve" l="Light Curve" title="The period of a light curve: periodogram, false-alarm probability and the folded curve" {...an("K7", "Light Curve")} /><B big i="repeat" l="Analyze a Light Curve" title="A guided task: light curves from files (time, magnitude or flux, error, quality flag) (0.5.8)" run={W.lightTask} /></G></Show>
      {/* 0.6.1–0.6.2 (B59, B60, PLAN-0.5.24): the Machine Learning module: classification, then regression */}
      <Show when={moduleOn("ml")}><>
        {/* 0.6.1 (B59) */}
        <G l="Classification" h="mlclass"><B big i="group" l="Classification" title="Learn each row's group from the other variables: support vector machine, random forest or k-nearest neighbours, cross-validated" {...an("B59", "Classification")} /></G>
        {/* 0.6.2 (B60): the Regression group */}
        <G l="Regression" h="mlreg"><B big i="curve" l="Regression" title="Random-forest or neural-network regression with cross-validated R², beside least squares" {...an("B60", "Regression")} /><S><B i="group" l="Redundancy Analysis" title="How much of several responses explanatory variables explain: RDA with permutation tests and a triplot" {...an("B60r", "Redundancy Analysis")} /><B i="table" l="Predict New Rows" title="Apply a model to a table of new rows with the same predictors" {...an("B60p", "Predict New Rows")} /></S></G>
      </></Show>
      <G l="Modules" h="modules"><B big i="cube" l="Modules" title="Choose the fields you work in" run={() => pickModules()} /><Show when={MODULES.every(m => !moduleOn(m[0]))}><p class="muted small rnote">All modules are off: click Modules to switch some on.</p></Show></G>
    </Show>
    <Show when={tab() === "graph"}>
      {/* 0.4.8 (#45): Format Graph here too; the look's own buttons (legend, frame, axis break, size) are on the Format tab */}
      <G l="Graph" h="graphtab"><B big i="graph" l="New Graph" run={C.newGraph} /><B big i="xy" l="Graph Type" run={graphTypes} /><B big i="style" l="Format Graph" title="Every setting of the graph: data sets, axes, text, legend, size" run={() => C.format("sets")} /><B big i="cube" l="3D View" title="Turn, zoom and move a 3D graph with the mouse; Use This View gives the graph that angle" off={!is3d(graph(), curTable())} run={() => { const g = graph(); if (g) view3d(g); }} /><B big i="sheet" l="Data Table" run={() => openView("data", graph()?.table ?? table()?.id ?? 0)} /></G>
      <G l="Data" h="gdata"><B big i="err" l="Error Bars" dd={e => openMenu(e, errorMenu())} /><S><B i="symbol" l="Each Replicate" on={gs()?.points === "each"} run={() => setGS(s => { s.points = s.points === "each" ? "mean" : "each"; })} /><B i="line" l="Connect Points" on={!!gs()?.line} run={() => setGS(s => { s.line = !s.line; })} /></S></G>
      <G l="Axes" h="axes"><S><B i="log" l="Log X Axis" on={gs()?.x.scale === "log"} run={() => setGS(s => { s.x.scale = s.x.scale === "log" ? "lin" : "log"; })} /><B i="log" l="Log Y Axis" on={gs()?.y.scale === "log"} run={() => setGS(s => { s.y.scale = s.y.scale === "log" ? "lin" : "log"; })} /></S>
        <B big i="axis" l="Format Axes" run={() => C.format("x")} /></G>
      <Show when={curTable() && curTable()!.kind !== "survival" && curTable()!.kind !== "nested"}><G l={["xy", "sheet", "multi"].includes(curTable()!.kind) ? "Graph Style" : "Columns"} h={["xy", "sheet", "multi"].includes(curTable()!.kind) ? "graphstyle" : "columns"}><B big i="err" l={["xy", "sheet", "multi"].includes(curTable()!.kind) ? "Graph Style" : "Column Graph"} title="Scatter, waterfall, ternary, bubble, bars, box, violin, radar, contour… for this kind of table" dd={e => openMenu(e, columnMenu())} /></G></Show>
      <G l="Add" h="add"><S><B i="curve" l="Fit a Curve" title="Linear regression or a curve fit, drawn on this graph" run={() => analyze("B9")} /><B i="err" l="Significance" title="Stars over the groups, from a t-test or ANOVA" run={e => T.significance(e)} /><B i="note" l="Annotation" title="Text, arrows, lines and boxes on the graph" dd={e => openMenu(e, ANNOT())} /></S></G>
      <G l="Style" h="style"><B big i="style" l="Styles" dd={e => openMenu(e, T.styleMenu())} /><S><B i="paint" l="Copy Look" title="Give other graphs this graph's look" run={T.copyLook} /><B i="bucket" l="Colour Schemes" run={T.paletteDialog} /></S></G>
      <G l="Share" h="share"><Show when={out()?.embedded}><B big i="save" l="Update Document" title="Put this graph back into the document it came from" run={C.updateDocument} /></Show><B big i="export" l="Export" run={() => C.exportG()} dd={e => openMenu(e, exportMenu())} /><S><B i="copy" l="Copy Picture" title="Copy the graph as a picture" run={C.copyG} /><B i="copy" l="Copy Embedded" title="Copy the graph so a document, slides or a workbook can open it again in Datum Plot: paste it, then double-click it there to edit (Windows)" run={C.copyEmbedded} /><B i="print" l="Print" run={C.print} /></S></G>
    </Show>
    <Show when={tab() === "format"}>
      <G l="Format" h="format"><B big i="style" l="Format Graph" run={() => C.format("sets")} /><S><B i="symbol" l="Data Sets" run={() => C.format("sets")} /><B i="axis" l="X Axis" run={() => C.format("x")} /><B i="axis" l="Y Axis" run={() => C.format("y")} /></S><S><B i="list" l="Legend Options" title="The legend: its entries, order, texts, title, columns and frame (Format Graph › Legend)" run={() => C.format("legend")} /></S></G>
      <G l="Text" h="text"><div class="fontg"><div><select class="ffam" title="Graph font" value={gs()?.font ?? "Arial"} onChange={e => { const v = e.currentTarget.value; setGS(s => { s.font = v; }); }}><For each={GFONTS}>{f => <option value={f} style={{ "font-family": `'${f}'` }}>{f}</option>}</For></select>
        <select class="fsize" title="Font size (pt)" value={String(gs()?.fontSize ?? 10)} onChange={e => { const v = +e.currentTarget.value; setGS(s => { s.fontSize = v; }); }}><For each={[6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20, 24]}>{z => <option value={z}>{z}</option>}</For></select></div>
        <div><button class="rb fb" classList={{ on: !!gs()?.boldTitles }} title="Bold axis titles" onClick={() => setGS(s => { s.boldTitles = !s.boldTitles; })}><span style={{ "font-weight": 700 }}>B</span></button>
          <button class="rb fb" title="Increase font size" onClick={() => setGS(s => { s.fontSize = Math.min(36, s.fontSize + 1); })}><span>A<sup>+</sup></span></button><button class="rb fb" title="Decrease font size" onClick={() => setGS(s => { s.fontSize = Math.max(5, s.fontSize - 1); })}><span>A<sup>−</sup></span></button></div></div></G>
      <G l="Annotate" h="annotate"><S><B i="note" l="Text" run={() => annotate("text")} /><B i="line" l="Arrow" run={() => annotate("arrow")} /><B i="frame" l="Box" run={() => annotate("box")} /></S><S><B i="dash" l="Line" run={() => annotate("line")} /><B i="list" l="Edit Notes" run={() => C.format("notes")} /></S></G>
      <G l="Axes" h="axes"><S><B i="axis" l="Axis Break" title="Leave out a stretch of the Y axis (Format Graph › Y Axis)" run={() => C.format("y")} /><B i="axis" l="Second Y Axis" title="Tick “Right Y” for a data set (Format Graph › Data Sets)" run={() => { C.format("sets"); toast("Tick “Right Y” for the data sets that belong on a second axis.", true); }} /><B i="zin" l="Zoom and Pan" dd={e => openMenu(e, ZOOM())} /></S></G>
      <G l="Layout" h="glayout"><B big i="size" l="Size" dd={e => openMenu(e, sizeMenu())} /><S><B i="legend" l="Legend" on={curTable()?.kind === "column" ? !!gs()?.legend.groups : !!gs()?.legend.show} run={() => setGS(s => { if (curTable()?.kind === "column") { s.legend.groups = !s.legend.groups; s.legend.show = true; return; } s.legend.show = !s.legend.show; })} /><B i="frame" l="Framed Axes" on={gs()?.style === "frame"} run={() => setGS(s => { s.style = s.style === "frame" ? "prism" : "frame"; })} /><B i="opts" l="Graph Options" run={() => C.format("graph")} /></S></G>
    </Show>
    {/* 0.4.52 (D49): Graph Tools › 3D, while the graph is a 3D graph */}
    <Show when={tab() === "g3d" && is3d(graph(), curTable())}>
      <G l="3D View" h="view3d"><B big i="cube" l="3D View" title="Turn, zoom and move the graph with the mouse; Use This View gives the graph that angle" run={() => { const g = graph(); if (g) view3d(g); }} /><B big i="graph" l="3D Type" title="Surface, wireframe, bars, waterfall, scatter, line… for this kind of table" dd={e => openMenu(e, types3d(curTable()).map(([k, l]) => ({ label: l, on: gs()?.column === k, run: () => setGS(s => { s.column = k; }) })))} /></G>
      <G l="View" h="g3dview"><S><For each={VIEWS.slice(0, 2)}>{([l, el, az]) => <B i="cube" l={l} on={gs()?.elev === el && gs()?.azim === az} run={() => setGS(s => { s.elev = el; s.azim = az; })} />}</For></S><S><For each={VIEWS.slice(2)}>{([l, el, az]) => <B i="cube" l={l} on={gs()?.elev === el && gs()?.azim === az} run={() => setGS(s => { s.elev = el; s.azim = az; })} />}</For></S>
        <S><B i="undo" l="Turn Left" title="15° to the left" run={() => setGS(s => { s.azim = turn((s.azim ?? -60) - 15); })} /><B i="redo" l="Turn Right" title="15° to the right" run={() => setGS(s => { s.azim = turn((s.azim ?? -60) + 15); })} /></S><S><B i="up" l="Tilt Up" title="See it more from above" run={() => setGS(s => { s.elev = Math.min(90, (s.elev ?? 28) + 10); })} /><B i="down" l="Tilt Down" title="See it more from the side" run={() => setGS(s => { s.elev = Math.max(-90, (s.elev ?? 28) - 10); })} /></S></G>
      <G l="Look" h="g3dlook"><S><B i="style" l="Light Shading" title="Shade the surface by its angle to a light, so its shape reads at a glance" off={!lit()} on={lit() && !gs()?.flat} run={() => setGS(s => { s.flat = !s.flat; })} /><B i="grid" l="Shadows" title="Filled contours on the floor and the profiles on the back walls" off={!shadowed()} on={shadowed() && !!gs()?.shadows} run={() => setGS(s => { s.shadows = !s.shadows; })} /></S>
        <B big i="bucket" l="Colour Map" off={["grouped", "contingency"].includes(curTable()?.kind ?? "")} dd={e => openMenu(e, [...T.COLOUR_MAPS.map(([k, l]) => ({ label: l, on: (gs()?.palette || "viridis") === k, run: () => setGS(s => { s.palette = k; }) })), "-" as const, { label: "Reverse", on: !!gs()?.cmapReverse, run: () => setGS(s => { s.cmapReverse = !s.cmapReverse; }) }])} /></G>
      <G l="Format" h="format"><B big i="opts" l="Format Graph" title="Every setting of the graph: data sets, axes, text, legend, size" run={() => C.format("graph")} /></G>
    </Show>
    {/* 0.4.54 (I10): Layout Tools › Arrange, while a layout is open */}
    <Show when={tab() === "larr" && L.openLayout()}>
      <G l="Insert" h="layouts"><S><B i="graph" l="Add Graph" dd={e => lay(l => openMenu(e, L.graphMenu(l)))} /><B i="note" l="Add Text" title="A caption or a label" run={() => lay(l => L.addText(l))} /></S></G>
      <G l="Arrange" h="larrange"><B big i="cols" l="Grid" title="All graphs in a grid of 1–4 columns; stack them; line up their axes" dd={e => lay(l => openMenu(e, L.arrangeMenu(l)))} />
        <S><B i="up" l="Bring to Front" run={() => L.placeSel("front")} /><B i="down" l="Send to Back" run={() => L.placeSel("back")} /><B i="del" l="Delete Item" title="The selected graph or text (Del)" run={L.deleteSel} /></S></G>
      <G l="Align to Page" h="larrange"><S><B i="al" l="Left" run={() => L.placeSel("left")} /><B i="ac" l="Center" run={() => L.placeSel("center")} /><B i="ar" l="Right" run={() => L.placeSel("right")} /></S>
        <S><B i="up" l="Top" run={() => L.placeSel("top")} /><B i="fit" l="Middle" run={() => L.placeSel("middle")} /><B i="down" l="Bottom" run={() => L.placeSel("bottom")} /></S></G>
      <G l="Page" h="layouts"><S><B i="size" l="Journal Figure" dd={e => lay(l => openMenu(e, L.sizeMenu(l)))} /><B i="list" l="Panel Letters" dd={e => lay(l => openMenu(e, L.letterMenu(l)))} /></S></G>
      <G l="Export" h="exportall"><B big i="export" l="Export Layout" title="PDF, TIFF, PNG, SVG or EPS at the page's real size" run={() => lay(l => L.exportLayout(l))} /><B i="copy" l="Copy Page" title="Copy the page as a picture" run={() => lay(l => L.copyPage(l.id))} /></G>
    </Show>
    <Show when={tab() === "layout"}>
      <G l="Layout" h="layouts"><B big i="layout" l="New Layout" title="Arrange graphs on a page" run={() => L.newLayout()} />
        <S><B i="list" l="Panel Letters" dd={e => lay(l => openMenu(e, L.letterMenu(l)))} /><B i="cols" l="Arrange" dd={e => lay(l => openMenu(e, L.arrangeMenu(l)))} /><B i="size" l="Journal Figure" dd={e => lay(l => openMenu(e, L.sizeMenu(l)))} /></S>
        <S><B i="graph" l="Add Graph" dd={e => lay(l => openMenu(e, L.graphMenu(l)))} /></S></G>
      <G l="Templates"><B big i="layout" l="Poster" title="An A0 poster with a title and your graphs" run={() => L.templateLayout("poster")} /><B big i="layout" l="Slide" title="A 16:9 slide with a title and your graphs" run={() => L.templateLayout("slide")} /></G>
      <G l="Export" h="exportall"><B big i="export" l="Export Layout" title="PDF, TIFF, PNG, SVG or EPS at the page's real size" run={() => lay(l => L.exportLayout(l))} /><B big i="image" l="TIFF for Journals" title="CMYK, LZW, 600 dpi" run={() => lay(l => L.exportLayout(l, true))} /></G>
    </Show>
    <Show when={tab() === "tools"}>
      <G l="Python" h="console"><B big i="fx" l="Python Console" title="Run your own Python on the tables (press ? for how to use it)" run={openConsole} /><S><B i="fx" l="My Analyses" title="Run code you saved from the console" dd={myAnalyses} /><B i="report" l="Notebook" title="The project as a Jupyter notebook (.ipynb)" run={T.exportNotebook} /></S></G>
      <G l="AI" h="ailink"><B big i="ai" l="AI Link" on={aiOn()} run={() => aiLink()} title={aiOn() ? "AI Link is on: your AI assistant can work on the project you have open. Click to set up or turn off." : "Let an AI assistant on this computer (Claude Desktop, Claude Code) read and change the project you have open"} /></G>
      <G l="Automate" h="automate"><B big i="repeat" l="Analysis Template" title="Repeat one table's analyses on other tables" run={T.templateDialog} /><B big i="folder" l="Batch Process" title="Many files analysed the same way, with a summary" run={T.batchProcess} /></G>
      {/* 0.5.2 (G10): a study anyone can check */}
      <G l="Study" h="study"><B big i="export" l="Export Study" title="The project, its data, versions, settings, results and figures in one .zip that anyone can replay" run={T.exportStudy} /><B big i="check" l="Replay Study" title="Run a study's analyses again on its own data and check every value" run={T.replayStudy} /></G>
      <G l="Export" h="exportall"><B big i="export" l="Export All Graphs" run={T.exportAll} /><B big i="table" l="Workbook" title="Data tables and results as a workbook (.xlsx or .ods)" run={T.exportWorkbook} /><S><B i="report" l="Slides" title="Every graph on its own slide, and the results (.pptx or .odp)" run={() => T.exportReport("slides")} /><B i="report" l="Document" title="A document with the graphs, the results and the methods text (.docx or .odt)" run={() => T.exportReport("word")} /></S></G>
      <G l="Engine" h="engine"><B big i="update" l="Restart Engine" title="Restart the Python engine" run={() => call("restart_engine").then(() => toast("The Python engine restarted.", true))} /></G>
    </Show>
    <Show when={tab() === "view"}>
      <G l="Show" h="show"><B big i="infosheet" l="Info" run={() => openView("info")} /><B big i="sheet" l="Data" run={() => openView("data")} /><B big i="graph" l="Graphs" run={() => openView("graphs")} /><S><B i="list" l="Navigator" on={navOpen()} run={() => setNavOpen(!navOpen())} /><B i="image" l="Thumbnails" title="Small pictures of the graphs in the navigator" on={thumbs()} run={() => setThumbs(!thumbs())} /></S></G>
      <G l="Zoom" h="zoom"><S><B i="zin" l="Zoom In" run={() => C.zoom(1.15)} /><B i="zout" l="Zoom Out" run={() => C.zoom(1 / 1.15)} /><B i="fit" l="Normal Size" run={() => C.zoom(0)} /></S></G>
      <G l="Modules" h="modules"><B big i="cube" l="Modules" title="Choose the fields you work in; their tools are on the Modules tab" run={() => pickModules()} /></G>
      <G l="Language" h="language"><S><LangPick value={opts().lang || "en"} title="The language of the menus, dialogs, messages and results (also in File › Options)" set={v => setLanguage({ lang: v })} />
        <label class="chk" title="Statistical terms (P value, SD, CI, ANOVA…) in this language too"><input type="checkbox" checked={!!opts().langTerms} onChange={e => setLanguage({ langTerms: e.currentTarget.checked })} />Terms too</label></S></G>
      <G l="Theme" h="theme"><S><For each={[["auto", tl("Auto (Windows)")], ["light", "Light"], ["dark", "Dark"]]}>{([k, l]) => <B i="style" l={l} on={theme() === k} run={() => setTheme(k)} />}</For></S></G>
    </Show>
    <Show when={tab() === "help"}>
      <G l="Learn"><B big i="pdf" l="Guide" title="The Datum Plot Guide (PDF), in English, 中文 or Français" run={() => D.guide()} /><B big i="report" l="Getting Started" run={() => D.gettingStarted()} /><B big i="list" l="Roadmap" title="Everything Datum Plot will do, and when" run={() => setBackstage("roadmap")} /><B big i="info" l="Glossary" title="SD, SEM, CI, replicate and other terms" run={() => D.glossary()} /><B big i="help" l="What Is This Tool?" title="Every tool explained: click a ? beside a tool, or pick one here" dd={e => openMenu(e, Object.entries(HELP).map(([k, h]) => ({ label: h.t, run: () => helpCard(k) })))} /><B big i="report" l="Statistics Guide" title="Which test when, P values, confidence intervals, common mistakes" run={T.statsGuide} /><B big i="search" l="Test Chooser" run={T.testChooser} /><B big i="keys" l="Shortcuts" run={() => D.shortcuts()} /><B big i="search" l="Tell Me" run={palette} /></G>
      <G l="Trust"><B big i="check" l="Verification" title="Run the NIST reference datasets through the analyses and compare every value with its certified answer" run={T.verification} /></G>
      <G l="Datum Plot on GitHub"><B big i="github" l="GitHub" title="The project and its code" run={() => call("open_url", { url: GH })} /><B big i="tag" l="Releases" title="Every version and its change log" run={() => call("open_url", { url: `${GH}/releases` })} /><B big i="bug" l="Report an Issue" run={() => call("open_url", { url: `${GH}/issues/new` })} /></G>
      <G l="Updates"><B big i="upd" l="Check for Updates" run={() => setBackstage("about")} /><B big i="graph" l="Check Embedded Graphs" title="Starts Datum Plot for a document the way a document does, and says what happened (Windows)" run={D.checkEmbedded} /></G>
    </Show>
  </section>
);
