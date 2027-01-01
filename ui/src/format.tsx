// Format Graph: data sets, axes and the whole graph. Every change applies at once (with undo),
// so the graph behind the dialog shows it.
import { tl, tx } from "./i18n";
import { For, Show, createSignal, createEffect, on, JSX } from "solid-js";
import { Graph, GraphSettings, PlotLook, Extra, Table, Axis, SetStyle, LegendEntry, CustomEntry, LegendBox, Note, letter, isEmpty, invoke, dateText, LOOK_SET_KEYS, lookChanges } from "./api";
import { act, out, openDialog, closeDialog, dialogs, toast, item, openMenu } from "./store";
import { Dialog, Tabs, Pick, Check } from "./ui";
import { Help } from "./help";
import { ColourBox, setSchemeNow } from "./colour";
import { PALETTES, ORDERED, COLOUR_MAPS, paletteName } from "./tools";
import { lastRender } from "./graph";
import { draws, KINDS } from "./results";

export const OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"];
/** 0.5.21 (#110): the graph types drawn on 3D axes, which have a Z Axis page. */
const IN3D = ["surface", "wireframe", "bars3d", "waterfall3d", "scatter3d", "trisurf", "line3d", "ribbon3d", "wall3d", "param3d"];
export const SYMBOLS: [string, string][] = [["circle", "● Circle"], ["square", "■ Square"], ["triangle", "▲ Triangle"], ["down", "▼ Down triangle"], ["diamond", "◆ Diamond"], ["pentagon", "⬟ Pentagon"], ["hexagon", "⬢ Hexagon"], ["star", "★ Star"], ["none", "No symbol"]];
/** 0.4.24 (#66): where box plots' whiskers end. */
const WHISKERS: [string, string][] = [["", "Min to max (all the data)"], ["tukey", "Tukey (1.5 × IQR; values beyond as points; best with 10 or more values per box)"], ["p10", "10th to 90th percentile"], ["p5", "5th to 95th percentile"], ["p1", "1st to 99th percentile"]];
/** 0.4.17 (#59): the fill patterns (the engine draws each as a hatch). */
export const PATTERNS: [string, string][] = [["", "None"], ["diag", "/// Diagonal"], ["rdiag", "\\\\\\ Diagonal"], ["horiz", "≡ Horizontal"], ["vert", "||| Vertical"], ["cross", "+ Cross-hatch"], ["xcross", "× Diagonal cross"], ["dots", "· Dots"], ["circles", "○ Circles"], ["stars", "★ Stars"]];
export const FONTS = ["Arial", "Helvetica", "Calibri", "Segoe UI", "Verdana", "Times New Roman", "Georgia", "Cambria"];
export const MATRIX: [string, string][] = [["contour", "Contour map"], ["heatmap", "Heat map"], ["surface", "3D surface"], ["wireframe", "3D wireframe"], ["bars3d", "3D bars"], ["waterfall3d", "3D waterfall"]];
export const ERRORS: [string, string][] = [["sd", "Mean ± SD"], ["sem", "Mean ± SEM"], ["ci", "Mean ± 95% CI"], ["range", "Mean and range"], ["median_iqr", "Median and interquartile range"], ["median_range", "Median and range"], ["median_ci", "Median ± 95% CI"], ["none", "Mean only"]];
/** Journal column widths in mm. */
export const SIZES: [string, number, number][] = [["Single column (85 mm)", 85, 64], ["1.5 columns (114 mm)", 114, 80], ["Double column (174 mm)", 174, 110], ["Square (80 mm)", 80, 80], ["Slide (240 × 135 mm)", 240, 135]];

const DEF_SET: SetStyle = { show: true, color: "", symbol: "", size: 6, filled: true, line: null, width: 1, right: false };
/** Applies a change to the graph's settings. */
export const setG = (g: Graph, f: (s: GraphSettings) => GraphSettings, byStyle = false) => {
  const now = out()!.project.graphs.find(x => x.id === g.id)?.settings ?? g.settings;
  const next = f(structuredClone(now));
  // 0.4.74 (#84): what you change yourself is remembered, so styles leave it alone (a style's own changes are not yours)
  if (!byStyle) {
    const changed = lookChanges(now, next);
    if (changed.length) next.mine = [...new Set([...(next.mine ?? []), ...changed])];
  }
  return act({ GraphSet: { graph: g.id, settings: next } });
};
/** 0.4.84 (#96): the marks every text field takes. */
export const STYLE_HINT = "Style text by typing **bold**, *italic*, ^superscript^ (m^2^) or ~subscript~ (H~2~O); $…$ for equations";
const num = (v: string) => (v.trim() === "" || isNaN(+v) ? null : +v);
/** 0.4.49 (D46): the look of 3D surfaces: light shading (on unless flat) and shadows on the floor and walls. */
const Look3D = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void; wire?: boolean; contour?: boolean }) => <>
  <label>3D look</label><span class="inline"><Show when={!p.wire}><Check label="Light shading" value={!p.s.flat} set={v => p.set(x => { x.flat = !v; })} /></Show>
    <Check label="Shadows on the floor and walls" value={!!p.s.shadows} set={v => p.set(x => { x.shadows = v; })} />
    <Show when={p.contour}><Check label="Contour map underneath (0.5.17)" value={!!p.s.contourBelow} set={v => p.set(x => { x.contourBelow = v; })} /></Show></span></>;

/** 0.6.15 (D77): data sets of other XY tables on this graph, each with its own X values. Add from Another Table lists
 *  the other XY tables' data sets. 0.6.36 (#145, #146): every column the table's own data sets have (symbol, size,
 *  colours, filled, line, its width and style, error bars, Y axis), and Automatic colours as drawn: the colour scheme
 *  continues after the table's own data sets (the dialog showed near-black and had no Automatic). */
const ExtraSets = (p: { g: Graph; s: GraphSettings; set: (f: (s: GraphSettings) => void) => void; own: number; scheme: () => string[] }) => {
  const list = () => p.s.extra ?? [];
  const name = (e: Extra) => { const o = out()!.project.tables.find(x => x.id === e.table), st = o?.sets.find(x => x.uid === e.uid); return o && st ? `${st.title || o.name} · ${o.name}` : tx("(its table or data set is gone)"); };
  const put = (i: number, v: Partial<SetStyle>) => p.set(x => { x.extra = (x.extra ?? []).map((e, j) => (j === i ? { ...e, style: { ...e.style, ...v } } : e)); });
  /** The colour it is drawn in: the graph's own answer, else the scheme after the table's data sets. */
  const auto = (i: number) => { const k = p.own + i, c = p.scheme(); return lastRender(p.g.id)?.colors?.[k] || (c.length ? c[k % c.length] : OKABE_ITO[k % 8]); };
  const drawn = (i: number) => list()[i]?.style.color || auto(i);
  const add = (ev: MouseEvent) => {
    const items = out()!.project.tables.filter(t => t.kind === "xy" && t.id !== p.g.table).flatMap(t => t.sets.filter(st => !list().some(e => e.table === t.id && e.uid === st.uid)).map(st => ({ label: `${t.name} › ${st.title || t.name}`, icon: "graph", run: () => p.set(x => { x.extra = [...(x.extra ?? []), { table: t.id, uid: st.uid ?? 0, style: { show: true, color: "", symbol: "", size: 6, filled: true, line: null, width: 1 } }]; }) })));
    if (!items.length) return toast("No other XY table has a data set to add.");
    openMenu(ev, items);
  };
  const axis = (st: SetStyle) => (st.axis === 3 ? "3" : st.axis === 4 ? "4" : st.right ? "2" : "1");
  return <div class="extrasets">
    <h4>From other tables</h4>
    <Show when={list().length} fallback={<p class="muted">Draw data sets of other XY tables here too, each with its own X values.</p>}>
      <div class="setwrap"><table class="tbl setfmt"><thead><tr><th>Data set</th><th>Show</th><th>Symbol</th><th>Size</th><th title="The symbols and the line">Colour</th><th title="The symbols' outline">Symbol border</th><th title="Filled symbols, or see-through">Filled</th><th title="The symbols' inside (automatic: the symbol's colour)">Symbol fill</th>
        <th title="Connect the points of this data set with a line">Connect</th><th title="Thickness of that line, in points">Line width</th><th title="Solid, dashed, dotted or dash-dot (0.6.27)">Line style</th><th title="The error bars' colour">Error bars</th><th title="Draw against the left Y axis, a second one on the right, or a third or fourth further out">Y axis</th><th /></tr></thead><tbody>
        <For each={list()}>{(e, i) => <tr>
          <td>{name(e)}</td>
          <td><input type="checkbox" checked={e.style.show !== false} onChange={e2 => put(i(), { show: e2.currentTarget.checked })} /></td>
          <td><Pick value={e.style.symbol || "circle"} set={v => put(i(), { symbol: v })} options={SYMBOLS} /></td>
          <td><input type="number" min="0" max="30" step="0.5" style={{ width: "58px" }} value={e.style.size} onChange={e2 => put(i(), { size: Math.max(0, +e2.currentTarget.value) })} /></td>
          <td><Swatch title="Colour (symbols and line)" value={e.style.color} auto={auto(i())} scheme={p.scheme()} set={c => put(i(), { color: c })} /></td>
          <td><Swatch title="Symbol border" value={e.style.markerEdge ?? ""} auto={drawn(i())} scheme={p.scheme()} set={c => put(i(), { markerEdge: c })} /></td>
          <td><input type="checkbox" checked={e.style.filled} onChange={e2 => put(i(), { filled: e2.currentTarget.checked })} /></td>
          <td><Swatch title="Symbol fill" value={e.style.face ?? ""} auto={drawn(i())} scheme={p.scheme()} set={c => put(i(), { face: c })} /></td>
          <td><Pick value={e.style.line === null || e.style.line === undefined ? "" : e.style.line ? "1" : "0"} set={v => put(i(), { line: v === "" ? null : v === "1" })} options={[["", "As the graph"], ["1", "Line"], ["0", "No line"]]} /></td>
          <td><input type="number" min="0.25" max="6" step="0.25" style={{ width: "58px" }} value={e.style.width} onChange={e2 => put(i(), { width: +e2.currentTarget.value })} /></td>
          <td><Pick value={e.style.dash ?? ""} set={v => put(i(), { dash: v })} options={[["", "Solid"], ["dashed", "Dashed"], ["dotted", "Dotted"], ["dashdot", "Dash-dot"]]} /></td>
          <td><Swatch title="Error bars" value={e.style.errColor ?? ""} auto={drawn(i())} scheme={p.scheme()} set={c => put(i(), { errColor: c })} /></td>
          <td><select value={axis(e.style)} onChange={e2 => { const v = e2.currentTarget.value; put(i(), { right: v === "2", axis: v === "3" ? 3 : v === "4" ? 4 : 0 }); }}>
            <option value="1">Left</option><option value="2">Right</option><option value="3">Third</option><option value="4">Fourth</option></select></td>
          <td><button class="btn sm" onClick={() => p.set(x => { x.extra = (x.extra ?? []).filter((_, j) => j !== i()); })}>Remove</button></td></tr>}</For>
      </tbody></table></div></Show>
    <p class="inline"><button class="btn sm" onClick={add}>Add from Another Table…</button></p>
  </div>;
};

/** 0.6.21 (#137): the roles of a graph of many variables, in graph.py's ROLES order; a "Colour" role may also take the
 *  row titles (bubble, 3D scatter) or nothing. */
const ROLE_SLOTS: Record<string, string[]> = { bubble: ["X", "Y", "Size", "Colour"], scatter3d: ["X", "Y", "Z", "Colour"], line3d: ["X", "Y", "Z", "Colour"], trisurf: ["X", "Y"],
  ternary: ["Top corner", "Bottom left", "Bottom right", "Colour"], vector: ["X", "Y", "U", "V"], windrose: ["Direction", "Speed"], marginal: ["X", "Y"], density2d: ["X", "Y"], param3d: ["U", "V", "X", "Y", "Z"] };
const roleName = (r: string) => ({ Size: tl("Size"), Colour: tl("Colour"), "Top corner": tl("Top corner"), "Bottom left": tl("Bottom left"), "Bottom right": tl("Bottom right"), Direction: tl("Direction"), Speed: tl("Speed") } as Record<string, string>)[r] ?? r;
const POINTS3D = ["scatter3d", "line3d", "trisurf"];
/** 0.6.14 (D79, #123): the other graphs of many variables whose data sets list did nothing. */
const OTHERS = ["ternary", "bubble", "vector", "parallel", "matrix", "marginal"];
/** 0.6.13 (D78, #123): 3D scatter, 3D lines and surfaces from points (Format Graph › Plot). */
const PointsLook = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void }) => {
  const k = () => p.s.column, L = () => p.s.plot ?? {};
  const put = (v: Partial<PlotLook>) => p.set(x => { x.plot = { ...(x.plot ?? {}), ...v }; });
  const n = (v: string, lo: number, hi: number) => { const x = num(v); return x === null ? null : Math.min(hi, Math.max(lo, x)); };
  return <>
    <label>Colour</label><span class="inline"><Pick value={L().color ? "one" : ""} set={v => put({ color: v === "one" ? (L().color || "#0072B2") : "" })} options={[["", k() === "trisurf" ? tl("The colour map (one Z), the scheme (several)") : k() === "vector" ? tl("The colour map (by length)") : k() === "parallel" ? tl("By group (the row titles)") : ["ternary", "matrix", "marginal"].includes(k()) ? tl("The scheme") : tl("The scheme, or the fourth variable's colour map")], ["one", "One colour"]]} />
      <Show when={L().color}><ColourBox title="The graph's colour" value={L().color!} noAuto set={v => put({ color: v })} /></Show></span>
    <label>Opacity</label><span class="inline"><input type="number" min="0" max="1" step="0.05" style={{ width: "70px" }} placeholder={k() === "bubble" ? "0.7" : k() === "parallel" ? "0.6" : k() === "matrix" ? "0.7" : k() === "marginal" ? "0.75" : "1"} value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /><span class="muted">0 clear, 1 solid</span></span>
    <Show when={!["trisurf", "bubble", "vector", "parallel"].includes(k())}><label>Symbols</label><span class="inline"><Pick value={L().symbol ?? ""} set={v => put({ symbol: v })} options={[["", "Circle (usual)"], ["circle", "Circle"], ["square", "Square"], ["triangle", "Triangle"], ["down", "Triangle down"], ["diamond", "Diamond"], ["hexagon", "Hexagon"], ["star", "Star"]]} />
      <span class="muted">size</span><input type="number" min="1" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().size ?? ""} onChange={e => put({ size: n(e.currentTarget.value, 1, 30) })} /></span></Show>
    <Show when={k() === "bubble"}><label>Largest bubble</label><span class="inline"><input type="number" min="4" max="100" step="1" style={{ width: "60px" }} placeholder="25" value={L().size ?? ""} onChange={e => put({ size: n(e.currentTarget.value, 4, 100) })} /><span class="muted">pt across</span></span></Show>
    <Show when={["ternary", "bubble"].includes(k())}><label>Symbol border</label><span class="inline"><Pick value={L().edge === "none" ? "none" : L().edge ? "colour" : ""} set={v => put({ edge: v === "none" ? "none" : v === "colour" ? (L().edge && L().edge !== "none" ? L().edge : "#000000") : "" })} options={[["", "As usual"], ["colour", "A colour of its own"], ["none", "None"]]} />
      <Show when={L().edge && L().edge !== "none"}><ColourBox title="Their colour" value={L().edge!} noAuto set={v => put({ edge: v })} /></Show></span></Show>
    <Show when={k() === "scatter3d"}><label>Symbol border</label><span class="inline"><Pick value={L().edge === "none" ? "none" : L().edge ? "colour" : ""} set={v => put({ edge: v === "none" ? "none" : v === "colour" ? (L().edge && L().edge !== "none" ? L().edge : "#000000") : "" })} options={[["", "White (usual)"], ["colour", "A colour of its own"], ["none", "None"]]} />
      <Show when={L().edge && L().edge !== "none"}><ColourBox title="Their colour" value={L().edge!} noAuto set={v => put({ edge: v })} /></Show></span>
      <label>Drop lines</label><span class="inline"><Check label="A line from each point down to the floor" value={!!L().drops} set={v => put({ drops: v })} />
        <Show when={L().drops}><span class="muted">or to Z =</span><input type="number" step="any" style={{ width: "80px" }} placeholder="floor" value={L().dropLevel ?? ""} onChange={e => put({ dropLevel: num(e.currentTarget.value) })} /></Show></span>
      <label>Shadows</label><Check label="Each point's shadow on the floor and the far walls" value={!!L().walls} set={v => put({ walls: v })} /></Show>
    {/* 0.6.34 (#142): ternary grid, scale, names and joining; 3D line ends and arrows; scatter margins */}
    <Show when={k() === "ternary"}>
      <label>Grid</label><span class="inline"><span class="muted">every</span><input type="number" min="2" max="50" step="1" style={{ width: "60px" }} placeholder="20" value={L().gridStep ?? ""} onChange={e => put({ gridStep: n(e.currentTarget.value, 2, 50) })} /><span class="muted">%</span>
        <Pick value={L().yScale ?? ""} set={v => put({ yScale: v })} options={[["", "Percent (0–100)"], ["fraction", "Proportion (0–1)"]]} /></span>
      <label>Points</label><span class="inline"><Check label="Named by their row titles" value={L().rowLabels === "show"} set={v => put({ rowLabels: v ? "show" : "" })} /><Check label="Joined in row order" value={!!L().join} set={v => put({ join: v })} /></span>
    </Show>
    <Show when={k() === "line3d"}>
      <label>Ends</label><span class="inline"><Check label="Start and end marked" value={!!L().ends} set={v => put({ ends: v })} /><Check label="An arrow head at the end" value={!!L().arrows} set={v => put({ arrows: v })} /></span>
    </Show>
    <Show when={k() === "marginal"}>
      <label>Margins</label><span class="inline"><span class="muted">size</span><input type="number" min="0.05" max="0.6" step="0.05" style={{ width: "60px" }} placeholder="0.22" value={L().marginSize ?? ""} onChange={e => put({ marginSize: n(e.currentTarget.value, 0.05, 0.6) })} /><span class="muted">of the plot</span>
        <Show when={(p.s.margin || "hist") === "hist"}><span class="muted">bins</span><input type="number" min="2" max="200" step="1" style={{ width: "60px" }} placeholder="auto" value={L().marginBins ?? ""} onChange={e => { const v = n(e.currentTarget.value, 2, 200); put({ marginBins: v === null ? null : Math.round(v) }); }} /></Show>
        <Pick value={L().marginColor ? "one" : ""} set={v => put({ marginColor: v === "one" ? (L().marginColor || "#888888") : "" })} options={[["", "The points' colour"], ["one", "A colour of its own"]]} />
        <Show when={L().marginColor}><ColourBox title="Their colour" value={L().marginColor!} noAuto set={v => put({ marginColor: v })} /></Show></span>
    </Show>
    <Show when={k() === "vector"}><label>Arrow width</label><span class="inline"><span class="muted">×</span><input type="number" min="0.2" max="5" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.2, 5) })} /></span></Show>
    <Show when={k() === "line3d" || k() === "parallel"}><label>Line width</label><input type="number" min="0.1" max="10" step="0.1" style={{ width: "70px" }} placeholder="auto" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.1, 10) })} /></Show>
    <Show when={k() === "trisurf"}><label>Triangle edges</label><span class="inline"><Pick value={L().edge === "none" ? "none" : L().edge ? "colour" : ""} set={v => put({ edge: v === "none" ? "none" : v === "colour" ? (L().edge && L().edge !== "none" ? L().edge : "#000000") : "" })} options={[["", "As usual"], ["colour", "A colour of its own"], ["none", "None"]]} />
      <Show when={L().edge && L().edge !== "none"}><ColourBox title="Their colour" value={L().edge!} noAuto set={v => put({ edge: v })} /></Show></span></Show>
    <Show when={k() === "line3d" || k() === "trisurf"}><label>Measured points</label><span class="inline"><Pick value={L().points ?? ""} set={v => put({ points: v })} options={[["", k() === "line3d" ? "Shown up to 60 points (usual)" : "Shown (usual)"], ["show", "Always shown"], ["hide", "Hidden"]]} />
      <Show when={k() === "trisurf"}><span class="muted">size</span><input type="number" min="0.5" max="20" step="0.5" style={{ width: "60px" }} placeholder="2.5" value={L().size ?? ""} onChange={e => put({ size: n(e.currentTarget.value, 0.5, 20) })} /></Show></span></Show>
  </>;
};

/** 0.6.22 (#135): the colour-map graphs of many variables (2D density, clustered heat map, correlation plot, wind rose). */
const MAPS = ["density2d", "clustermap", "corrplot", "windrose"];
const MapLook = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void }) => {
  const k = () => p.s.column, L = () => p.s.plot ?? {};
  const put = (v: Partial<PlotLook>) => p.set(x => { x.plot = { ...(x.plot ?? {}), ...v }; });
  const n = (v: string, lo: number, hi: number) => { const x = num(v); return x === null ? null : Math.min(hi, Math.max(lo, x)); };
  return <>
    <Show when={k() === "density2d"}>
      <label>Contours</label><span class="inline"><Pick value={L().contour ?? ""} set={v => put({ contour: v })} options={[["", "Filled, with lines"], ["filled", "Filled only"], ["lines", "Lines only"]]} />
        <Check label="Fill the lowest level too" value={!!L().fillLow} set={v => put({ fillLow: v })} /></span>
      <label>Points</label><span class="inline"><Pick value={L().points === "hide" ? "hide" : ""} set={v => put({ points: v })} options={[["", "Shown"], ["hide", "Hidden"]]} />
        <Show when={L().points !== "hide"}><ColourBox title="Their colour" value={L().color || "#222222"} noAuto set={v => put({ color: v })} />
          <span class="muted">size</span><input type="number" min="0.5" max="20" step="0.5" style={{ width: "60px" }} placeholder="2" value={L().size ?? ""} onChange={e => put({ size: n(e.currentTarget.value, 0.5, 20) })} />
          <span class="muted">opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.5" value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /></Show></span>
    </Show>
    <Show when={k() === "clustermap"}>
      <label>Scale</label><Pick value={L().scale ?? ""} set={v => put({ scale: v })} options={[["", "Each variable (z-scores)"], ["rows", "Each row (z-scores)"], ["none", "None (the values)"]]} />
      <label>Cluster</label><span class="inline"><Pick value={L().cluster ?? ""} set={v => put({ cluster: v })} options={[["", "Rows and variables"], ["rows", "Rows only"], ["cols", "Variables only"], ["none", "Neither (table order)"]]} />
        <Pick value={L().linkage ?? ""} set={v => put({ linkage: v })} options={[["", "Ward linkage"], ["average", "Average linkage"], ["complete", "Complete linkage"], ["single", "Single linkage"]]} />
        <Show when={L().linkage}><Pick value={L().distance ?? ""} set={v => put({ distance: v })} options={[["", "Euclidean distance"], ["correlation", "Correlation distance"], ["cityblock", "City-block distance"]]} /></Show></span>
      <label>Dendrograms</label><span class="inline"><input type="number" min="0" max="45" step="1" style={{ width: "60px" }} placeholder="17" title="Their share of the picture, in %; 0 hides them" value={L().dendro === null || L().dendro === undefined ? "" : Math.round(L().dendro! * 100)} onChange={e => { const v = n(e.currentTarget.value, 0, 45); put({ dendro: v === null ? null : v / 100 }); }} /><span class="muted">% of the picture (0 hides them)</span></span>
      <label>Labels</label><span class="inline"><Pick value={L().rowLabels ?? ""} set={v => put({ rowLabels: v })} options={[["", "Row titles up to 30 rows"], ["show", "Row titles always"], ["hide", "No row titles"]]} />
        <Check label="Each cell's value (up to 40 × 40)" value={!!L().values} set={v => put({ values: v })} /></span>
    </Show>
    <Show when={k() === "corrplot"}>
      <label>Correlation</label><span class="inline"><Pick value={L().method || "pearson"} set={v => put({ method: v })} options={[["pearson", "Pearson r"], ["spearman", "Spearman ρ"]]} />
        <span class="muted">decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="2" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} /></span>
      <label>Shape</label><Pick value={L().shape ?? ""} set={v => put({ shape: v })} options={[["", "Circles"], ["square", "Squares"], ["ellipse", "Ellipses (leaning with r)"], ["colour", "Colour only (whole cells)"]]} />
      <label>Triangles</label><span class="inline"><span class="muted">above</span><Pick value={L().upper || "shape"} set={v => put({ upper: v })} options={[["shape", "Shapes"], ["number", "Numbers"], ["none", "Empty"]]} />
        <span class="muted">below</span><Pick value={L().lower || "number"} set={v => put({ lower: v })} options={[["shape", "Shapes"], ["number", "Numbers"], ["none", "Empty"]]} /></span>
      <label>Not significant</label><span class="inline"><Pick value={L().signif ? String(L().signif) : ""} set={v => put({ signif: v ? +v : null })} options={[["", "Not marked"], ["0.05", "Marked when p > 0.05"], ["0.01", "Marked when p > 0.01"], ["0.001", "Marked when p > 0.001"]]} /><span class="muted">shapes crossed out, numbers in grey</span></span>
    </Show>
    <Show when={k() === "windrose"}>
      <label>Colour map</label><span class="inline"><Pick value={ORDERED.includes(p.s.palette) ? p.s.palette : "viridis"} set={v => p.set(x => { x.palette = v; })} options={COLOUR_MAPS} />
        <Check label="Reverse" value={!!p.s.cmapReverse} set={v => p.set(x => { x.cmapReverse = v; })} /></span>
      <label>Sectors</label><Pick value={String(L().sectors ?? 16)} set={v => put({ sectors: +v })} options={[["8", "8"], ["16", "16"], ["32", "32"]]} />
      <label>Speed classes</label><span class="inline"><input style={{ width: "140px" }} placeholder="equal steps" title="The classes' edges, separated by commas (2, 4, 8: below 2, 2–4, 4–8, 8 and more); empty: equal steps" value={L().bins ?? ""} onChange={e => put({ bins: e.currentTarget.value.trim() })} />
        <Show when={!L().bins}><span class="muted">steps</span><input type="number" min="1" max="12" step="1" style={{ width: "55px" }} placeholder="5" value={L().classes ?? ""} onChange={e => { const v = n(e.currentTarget.value, 1, 12); put({ classes: v === null ? null : Math.round(v) }); }} /></Show></span>
      <label>Radial scale</label><span class="inline"><Pick value={L().radial ?? ""} set={v => put({ radial: v })} options={[["", "Percent of the time"], ["count", "Count"]]} />
        <span class="muted">up to</span><input type="number" min="0" step="any" style={{ width: "70px" }} placeholder="auto" value={L().rmax ?? ""} onChange={e => put({ rmax: n(e.currentTarget.value, 0, 1e12) || null })} /></span>
      <label>Calm</label><span class="inline"><span class="muted">below</span><input type="number" min="0" step="any" style={{ width: "70px" }} placeholder="none" title="Speeds below this count as calm: left out of the sectors and written in a circle at the middle" value={L().calm ?? ""} onChange={e => put({ calm: n(e.currentTarget.value, 0, 1e12) || null })} /><span class="muted">(in a circle at the middle)</span></span>
    </Show>
  </>;
};

/** 0.6.23 (#135): the Venn diagram, estimation plot, 3D ribbons and walls (on their Data Sets page) and the parametric
 *  surface (its Plot page). */
const MoreLook = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void; column?: boolean; grouped?: boolean; parts?: boolean; xy?: boolean; multi?: boolean; matrix?: boolean; survival?: boolean; names?: string[] }) => {
  const k = () => p.s.column || (p.column || p.xy ? "scatter" : p.grouped ? "bars" : p.parts ? "pie" : p.matrix ? "contour" : ""), L = () => p.s.plot ?? {};
  const put = (v: Partial<PlotLook>) => p.set(x => { x.plot = { ...(x.plot ?? {}), ...v }; });
  const n = (v: string, lo: number, hi: number) => { const x = num(v); return x === null ? null : Math.min(hi, Math.max(lo, x)); };
  const Edges = (q: { what: string; usual: string }) => <><label>{q.what}</label><span class="inline"><Pick value={L().edge === "none" ? "none" : L().edge ? "colour" : ""} set={v => put({ edge: v === "none" ? "none" : v === "colour" ? (L().edge && L().edge !== "none" ? L().edge : "#000000") : "" })} options={[["", q.usual], ["colour", "A colour of its own"], ["none", "None"]]} />
    <Show when={L().edge && L().edge !== "none"}><ColourBox title="Their colour" value={L().edge!} noAuto set={v => put({ edge: v })} /></Show>
    <Show when={L().edge !== "none"}><span class="muted">width</span><input type="number" min="0" max="5" step="0.1" style={{ width: "60px" }} placeholder="auto" value={L().edgeWidth ?? ""} onChange={e => put({ edgeWidth: n(e.currentTarget.value, 0, 5) })} /></Show></span></>;
  const Opacity = (q: { usual: string }) => <><label>Opacity</label><span class="inline"><input type="number" min="0" max="1" step="0.05" style={{ width: "70px" }} placeholder={q.usual} value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /><span class="muted">0 clear, 1 solid</span></span></>;
  return <>
    <Show when={k() === "venn"}>
      <label>Circles</label><Pick value={L().proportional ?? ""} set={v => put({ proportional: v })} options={[["", "Areas to scale (the overlaps too)"], ["off", "Equal circles (the usual picture)"]]} />
      <Opacity usual="0.35" /><Edges what="Borders" usual="Each set's colour" />
      <label>In each region</label><Pick value={L().regions ?? ""} set={v => put({ regions: v })} options={[["", "The count"], ["percent", "The percentage of all items"], ["both", "The count and the percentage"], ["none", "Nothing"]]} />
      <label>Names</label><Pick value={L().names ?? ""} set={v => put({ names: v })} options={[["", "Outside the circles"], ["inside", "Inside the circles"], ["legend", "In a legend"], ["none", "None"]]} />
    </Show>
    <Show when={k() === "estimation"}>
      <label>Effect</label><span class="inline"><Pick value={L().effect ?? ""} set={v => put({ effect: v })} options={[["", "Mean difference (Welch)"], ["median", "Median difference (bootstrap)"], ["cohen", "Cohen's d"], ["hedges", "Hedges' g"]]} />
        <Pick value={String(L().level ?? 0.95)} set={v => put({ level: +v })} options={[["0.9", "90% CI"], ["0.95", "95% CI"], ["0.99", "99% CI"]]} /></span>
      <label>Gap before it</label><span class="inline"><input type="number" min="0.6" max="4" step="0.1" style={{ width: "60px" }} placeholder="1.6" value={L().gap ?? ""} onChange={e => put({ gap: n(e.currentTarget.value, 0.6, 4) })} /><span class="muted">group widths</span></span>
      <label>Right axis</label><span class="inline"><span class="muted">from</span><input type="number" step="any" style={{ width: "70px" }} placeholder="auto" value={p.s.y2?.auto === false ? (p.s.y2?.min ?? "") : ""} onChange={e => p.set(x => { const m = p.s.y2?.auto === false ? p.s.y2.max : null; x.y2 = { ...x.y2, min: num(e.currentTarget.value), max: m }; x.y2.auto = x.y2.min === null && x.y2.max === null; })} />
        <span class="muted">to</span><input type="number" step="any" style={{ width: "70px" }} placeholder="auto" value={p.s.y2?.auto === false ? (p.s.y2?.max ?? "") : ""} onChange={e => p.set(x => { const m = p.s.y2?.auto === false ? p.s.y2.min : null; x.y2 = { ...x.y2, max: num(e.currentTarget.value), min: m }; x.y2.auto = x.y2.min === null && x.y2.max === null; })} />
        <input style={{ width: "160px" }} placeholder="Its title (automatic)" value={p.s.y2?.title ?? ""} onChange={e => p.set(x => { x.y2 = { ...x.y2, title: e.currentTarget.value }; })} /></span>
    </Show>
    <Show when={k() === "ribbon3d" || k() === "wall3d"}>
      <Show when={k() === "ribbon3d"}><label>Ribbon width</label><span class="inline"><input type="number" min="0.05" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.6" value={L().barWidth ?? ""} onChange={e => put({ barWidth: n(e.currentTarget.value, 0.05, 1) })} /><span class="muted">of the space for each data set</span></span></Show>
      <Opacity usual={k() === "wall3d" ? "0.55" : "0.85"} /><Edges what="Edges" usual="Each data set's colour" />
      <label>Fill</label><span class="inline"><Pick value={L().fill ? "one" : ""} set={v => put({ fill: v === "one" ? (L().fill || "#D9DDE1") : "" })} options={[["", "Each data set's colour"], ["one", "One colour (the lines keep theirs)"]]} />
        <Show when={L().fill}><ColourBox title="The fill" value={L().fill!} noAuto set={v => put({ fill: v })} /></Show></span>
      <label>Names</label><Pick value={L().names === "legend" ? "legend" : ""} set={v => put({ names: v })} options={[["", "Along the depth axis"], ["legend", "In a legend"]]} />
    </Show>
    {/* 0.6.24 (#138): column tables' points, violins, boxes, before–after lines and kernel densities */}
    <Show when={p.column && (["scatter", "paired"].includes(k()) || (p.s.points === "each" && ["bars", "box", "violin"].includes(k())))}>
      <label>Point spread</label><span class="inline"><Pick value={L().spread ?? ""} set={v => put({ spread: v })} options={[["", "Bee swarm (side by side)"], ["jitter", "Jitter (random, repeatable)"], ["line", "In a line"]]} />
        <Show when={L().spread !== "line" && k() !== "paired"}><span class="muted">width ±</span><input type="number" min="0.02" max="0.45" step="0.01" style={{ width: "60px" }} placeholder="auto" value={L().spreadWidth ?? ""} onChange={e => put({ spreadWidth: n(e.currentTarget.value, 0.02, 0.45) })} /><span class="muted">of a group</span></Show></span>
    </Show>
    {/* 0.6.30 (#138): one symbol for all groups, the mean line, values on bars and the table's numbers, box details */}
    <Show when={p.column && (["scatter", "paired"].includes(k()) || (p.s.points === "each" && ["bars", "box", "violin"].includes(k())))}>
      <label>Symbols</label><Check label="The first group's symbol for every group" value={!!L().sameSymbol} set={v => put({ sameSymbol: v })} />
    </Show>
    <Show when={p.column && ["scatter", "paired"].includes(k())}>
      <label>Mean line</label><span class="inline"><span class="muted">width</span><input type="number" min="0.1" max="8" step="0.1" style={{ width: "60px" }} placeholder="1.6" value={L().meanWidth ?? ""} onChange={e => put({ meanWidth: n(e.currentTarget.value, 0.1, 8) })} />
        <span class="muted">length ±</span><input type="number" min="0.02" max="0.5" step="0.02" style={{ width: "60px" }} placeholder="0.26" value={L().meanLength ?? ""} onChange={e => put({ meanLength: n(e.currentTarget.value, 0.02, 0.5) })} /><span class="muted">of a group</span>
        <Pick value={L().meanColor ? "one" : ""} set={v => put({ meanColor: v === "one" ? (L().meanColor || "#222222") : "" })} options={[["", "Usual colour"], ["one", "A colour of its own"]]} />
        <Show when={L().meanColor}><ColourBox title="Its colour" value={L().meanColor!} noAuto set={v => put({ meanColor: v })} /></Show></span>
    </Show>
    <Show when={p.column && k() === "bars" && ["mean", "n", "meann"].includes(p.s.barLabels ?? "")}>
      <label>Values on bars</label><span class="inline"><Pick value={L().labelPlace === "inside" || L().labelPlace === "base" ? L().labelPlace! : ""} set={v => put({ labelPlace: v })} options={[["", "Past the bar's end"], ["inside", "Inside the bar, in its middle"], ["base", "Inside the bar, at its base"]]} />
        <span class="muted">size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} /><span class="muted">pt</span></span>
    </Show>
    <Show when={p.column && ((k() === "bars" && ["mean", "n", "meann"].includes(p.s.barLabels ?? "")) || !!p.s.underTable)}>
      <label>Decimals</label><span class="inline"><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="auto" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} /><span class="muted">of the values on bars and in the table under the graph</span></span>
    </Show>
    <Show when={p.column && k() === "box"}>
      <label>Box</label><span class="inline"><span class="muted">width</span><input type="number" min="0.1" max="0.9" step="0.05" style={{ width: "60px" }} placeholder="0.5" value={L().boxWidth ?? ""} onChange={e => put({ boxWidth: n(e.currentTarget.value, 0.1, 0.9) })} />
        <span class="muted">caps</span><input type="number" min="0" max="1" step="0.1" style={{ width: "60px" }} placeholder="0.5" title="The whisker caps' width, as a share of the box's (0 hides them)" value={L().capWidth ?? ""} onChange={e => put({ capWidth: n(e.currentTarget.value, 0, 1) })} /><span class="muted">of the box</span></span>
      <label>Median line</label><span class="inline"><Pick value={L().medianColor ? "one" : ""} set={v => put({ medianColor: v === "one" ? (L().medianColor || "#222222") : "" })} options={[["", "The box's border colour"], ["one", "A colour of its own"]]} />
        <Show when={L().medianColor}><ColourBox title="Its colour" value={L().medianColor!} noAuto set={v => put({ medianColor: v })} /></Show>
        <span class="muted">width</span><input type="number" min="0.1" max="8" step="0.1" style={{ width: "60px" }} placeholder="1.6" value={L().medianWidth ?? ""} onChange={e => put({ medianWidth: n(e.currentTarget.value, 0.1, 8) })} /></span>
      <label>Outliers</label><span class="inline"><Pick value={L().outlierSymbol || "circle"} set={v => put({ outlierSymbol: v })} options={SYMBOLS.filter(s => s[0] !== "none")} />
        <span class="muted">size</span><input type="number" min="1" max="20" step="0.5" style={{ width: "60px" }} placeholder="6" value={L().outlierSize ?? ""} onChange={e => put({ outlierSize: n(e.currentTarget.value, 1, 20) })} />
        <Pick value={L().outlierColor ? "one" : ""} set={v => put({ outlierColor: v === "one" ? (L().outlierColor || "#222222") : "" })} options={[["", "The group's colour"], ["one", "A colour of its own"]]} />
        <Show when={L().outlierColor}><ColourBox title="Their colour" value={L().outlierColor!} noAuto set={v => put({ outlierColor: v })} /></Show>
        <span class="muted">(shown when each value is not)</span></span>
    </Show>
    {/* 0.6.31 (#138): violins' scale and split, before–after without means, raincloud, ridgeline, a histogram behind densities */}
    <Show when={p.column && k() === "violin"}>
      <label>Violins</label><span class="inline"><Pick value={L().violinScale ?? ""} set={v => put({ violinScale: v })} options={[["", "All as wide"], ["area", "All of equal area"], ["count", "Width by n"]]} />
        <Check label="Split: pairs share a violin" value={!!L().split} set={v => put({ split: v })} /></span>
    </Show>
    <Show when={p.column && k() === "paired"}>
      <label>Means</label><Check label="Hide the mean bars" value={!!L().noMeans} set={v => put({ noMeans: v })} />
    </Show>
    <Show when={p.column && k() === "raincloud"}>
      <label>Cloud</label><Pick value={L().side ?? ""} set={v => put({ side: v })} options={[["", "Cloud on the right, points on the left"], ["left", "Cloud on the left, points on the right"]]} />
      <label>Box</label><span class="inline"><Pick value={L().boxColor ?? ""} set={v => put({ boxColor: v })} options={[["", "White"], ["group", "The group's colour"]]} />
        <span class="muted">width</span><input type="number" min="0.02" max="0.3" step="0.01" style={{ width: "60px" }} placeholder="0.08" value={L().boxWidth ?? ""} onChange={e => put({ boxWidth: n(e.currentTarget.value, 0.02, 0.3) })} />
        <span class="muted">points' spread</span><input type="number" min="0.02" max="0.4" step="0.02" style={{ width: "60px" }} placeholder="0.16" value={L().spreadWidth ?? ""} onChange={e => put({ spreadWidth: n(e.currentTarget.value, 0.02, 0.4) })} /></span>
    </Show>
    <Show when={p.column && k() === "ridgeline"}>
      <label>Curves</label><span class="inline"><Pick value={L().colorBy === "map" ? "map" : ""} set={v => put({ colorBy: v })} options={[["", "Each group's colour"], ["map", "From the colour map"]]} />
        <span class="muted">opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.6" value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} />
        <span class="muted">line</span><input type="number" min="0.1" max="6" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.1, 6) })} /></span>
      <label>Marks</label><span class="inline"><Check label="Quartile lines" value={L().inner === "quartiles"} set={v => put({ inner: v ? "quartiles" : "" })} /><Check label="Rug of the values" value={!!L().rug} set={v => put({ rug: v })} /></span>
    </Show>
    <Show when={p.column && k() === "violin"}>
      <label>Inside</label><Pick value={L().inner ?? ""} set={v => put({ inner: v })} options={[["", "A quartile bar and the median"], ["quartiles", "Quartile lines"], ["median", "The median line"], ["none", "Nothing"]]} />
    </Show>
    <Show when={p.column && k() === "box"}>
      <label>Boxes</label><span class="inline"><Check label="Notches (95% CI of the median)" value={!!L().notch} set={v => put({ notch: v })} /><Check label="The mean as a symbol" value={!!L().meanMark} set={v => put({ meanMark: v })} /></span>
    </Show>
    <Show when={p.column && k() === "paired"}>
      <label>Joining lines</label><span class="inline"><Pick value={!L().lines ? "" : L().lines === "direction" ? "direction" : "one"} set={v => put({ lines: v === "one" ? (L().lines && L().lines !== "direction" ? L().lines : "#222222") : v })} options={[["", "Grey"], ["direction", "By direction (up, down)"], ["one", "A colour of its own"]]} />
        <Show when={L().lines && L().lines !== "direction"}><ColourBox title="Their colour" value={L().lines!} noAuto set={v => put({ lines: v })} /></Show>
        <span class="muted">width</span><input type="number" min="0.1" max="6" step="0.1" style={{ width: "60px" }} placeholder="0.8" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.1, 6) })} />
        <span class="muted">opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="1" value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /></span>
    </Show>
    <Show when={p.column && k() === "kde"}>
      <label>Curves</label><span class="inline"><Pick value={L().scale ?? ""} set={v => put({ scale: v })} options={[["", "Density (area 1)"], ["count", "Count per unit of X"], ["max", "Scaled to a top of 1"]]} />
        <span class="muted">width</span><input type="number" min="0.1" max="8" step="0.1" style={{ width: "60px" }} placeholder="1.4" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.1, 8) })} />
        <Check label="Filled" value={L().fill !== "none"} set={v => put({ fill: v ? "" : "none" })} /><Check label="Rug of the values" value={L().points !== "hide"} set={v => put({ points: v ? "" : "hide" })} />
        <Check label="A histogram behind" value={!!L().hist} set={v => put({ hist: v })} /></span>
    </Show>
    {/* 0.6.25 (#139): grouped and contingency tables */}
    <Show when={p.grouped && k() === "bars"}>
      <label>Gap between bars</label><span class="inline"><input type="number" min="0" max="0.8" step="0.05" style={{ width: "60px" }} placeholder="none" title="The gap between the bars of one group, as a share of a bar's space (empty: as Bar width sets)" value={L().gap ?? ""} onChange={e => put({ gap: n(e.currentTarget.value, 0, 0.8) })} /><span class="muted">of each bar's space, inside a group</span></span>
    </Show>
    <Show when={p.grouped && (k() === "stacked" || k() === "percent")}>
      <label>Stacks</label><span class="inline"><Show when={k() === "stacked"}><Check label="Each stack's total above it" value={!!L().totals} set={v => put({ totals: v })} /></Show><Check label="The last data set at the bottom" value={!!L().reverseStack} set={v => put({ reverseStack: v })} /></span>
    </Show>
    <Show when={p.grouped && k() === "lines"}>
      <label>Error</label><Check label="As a shaded band" value={!!p.s.errorBand} set={v => p.set(x => { x.errorBand = v; })} />
      <label>Lines apart</label><span class="inline"><input type="number" min="0" max="0.3" step="0.02" style={{ width: "60px" }} placeholder="0" title="Each data set moved a little sideways, so error bars at one row don't cover each other" value={L().lineOffset ?? ""} onChange={e => put({ lineOffset: n(e.currentTarget.value, 0, 0.3) })} /><span class="muted">of a row's space between data sets</span></span>
    </Show>
    {/* 0.6.32 (#139): bars by data set coloured by row; the stacked segments' labels */}
    <Show when={p.grouped && k() === "bars" && p.s.arrange === "sets"}>
      <label>Bar colours</label><Pick value={L().colorBy === "row" ? "row" : ""} set={v => put({ colorBy: v })} options={[["", "Each data set's colour"], ["row", "Each row's colour (the same row alike in every data set)"]]} />
    </Show>
    <Show when={(p.grouped && (k() === "stacked" || k() === "percent") && ["mean", "both", "n"].includes(p.s.barLabels ?? "")) || (p.parts && k() === "percent")}>
      <label>Segment labels</label><span class="inline"><span class="muted">smallest labelled</span><input type="number" min="0" max="100" step="1" style={{ width: "60px" }} placeholder="6" title="Segments smaller than this share of the tallest stack get no label" value={L().labelMin ?? ""} onChange={e => put({ labelMin: n(e.currentTarget.value, 0, 100) })} /><span class="muted">%</span>
        <span class="muted">size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} /><span class="muted">pt</span></span>
    </Show>
    <Show when={p.grouped && k() === "heatmap"}>
      <label>Cells</label><span class="inline"><Check label="Rows across, data sets down" value={!!L().swap} set={v => put({ swap: v })} /><Check label="Square" value={L().aspect === "square"} set={v => put({ aspect: v ? "square" : "" })} /></span>
      <label>Values</label><span class="inline"><Pick value={!L().textColor ? "" : L().textColor === "none" ? "none" : "one"} set={v => put({ textColor: v === "one" ? (L().textColor && L().textColor !== "none" ? L().textColor : "#000000") : v })} options={[["", "Black or white by the cell"], ["one", "One colour"], ["none", "Hidden"]]} />
        <Show when={L().textColor && L().textColor !== "none"}><ColourBox title="Their colour" value={L().textColor!} noAuto set={v => put({ textColor: v })} /></Show>
        <Show when={L().textColor !== "none"}><span class="muted">decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="auto" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} />
          <span class="muted">size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} /><span class="muted">pt</span></Show></span>
      <Edges what="Cell borders" usual="None" />
    </Show>
    <Show when={p.grouped && k() === "radar"}>
      <label>Spokes</label><span class="inline"><span class="muted">first at</span><input type="number" min="-360" max="360" step="15" style={{ width: "65px" }} placeholder="right" title="Degrees clockwise from the top (empty: the first spoke on the right, as before)" value={L().start ?? ""} onChange={e => put({ start: n(e.currentTarget.value, -360, 360) })} /><span class="muted">° from the top</span>
        <Check label="Clockwise" value={!!L().clockwise} set={v => put({ clockwise: v })} /></span>
      <label>Grid</label><span class="inline"><Pick value={L().gridShape ?? ""} set={v => put({ gridShape: v })} options={[["", "Circles"], ["polygon", "Polygons through the spokes"]]} /><Check label="Values along a spoke" value={L().radialLabels !== "off"} set={v => put({ radialLabels: v ? "" : "off" })} /></span>
      <label>Fill</label><span class="inline"><Check label="Filled" value={L().fill !== "none"} set={v => put({ fill: v ? "" : "none" })} />
        <Show when={L().fill !== "none"}><span class="muted">opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.12" value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /></Show></span>
      <label>Symbols</label><span class="inline"><Check label="At the spokes" value={L().markers !== "none"} set={v => put({ markers: v ? "" : "none" })} />
        <Show when={L().markers !== "none"}><span class="muted">size ×</span><input type="number" min="0.2" max="5" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().markerSize ?? ""} onChange={e => put({ markerSize: n(e.currentTarget.value, 0.2, 5) })} /></Show></span>
      <label>Error band</label><Pick value={L().band ?? ""} set={v => put({ band: v })} options={[["", "None"], ["sd", "Mean ± SD of the replicates"], ["sem", "Mean ± SEM of the replicates"]]} />
    </Show>
    <Show when={p.grouped && k() === "bars3d"}>
      <label>Bar colours</label><Pick value={L().colorBy ?? ""} set={v => put({ colorBy: v })} options={[["", "Each data set's colour"], ["height", "By height (the colour map)"]]} />
      <label>Bar depth</label><span class="inline"><input type="number" min="0.05" max="1" step="0.05" style={{ width: "60px" }} placeholder="as wide" title="Along the data sets' axis, as a share of the space between them (empty: as the bars' width)" value={L().depth ?? ""} onChange={e => put({ depth: n(e.currentTarget.value, 0.05, 1) })} /><span class="muted">of the space between data sets</span></span>
    </Show>
    {/* 0.6.26 (#140): pies and donuts */}
    <Show when={p.parts && (k() === "pie" || k() === "donut")}>
      <label>Labels</label><span class="inline"><Pick value={L().label ?? ""} set={v => put({ label: v })} options={[["", "Percent"], ["name", "Name"], ["value", "Value"], ["namepct", "Name and percent"], ["valuepct", "Value and percent"], ["none", "None"]]} />
        <Show when={L().label !== "none"}><Pick value={L().labelPlace ?? ""} set={v => put({ labelPlace: v })} options={[["", "Inside the slices"], ["outside", "Outside, with lines"]]} /></Show></span>
      <Show when={L().label !== "none"}>
        <label>Label details</label><span class="inline"><span class="muted">decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="0" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} />
          <span class="muted">smallest labelled</span><input type="number" min="0" max="50" step="0.5" style={{ width: "60px" }} placeholder="4" value={L().minPct ?? ""} onChange={e => put({ minPct: n(e.currentTarget.value, 0, 50) })} /><span class="muted">%</span>
          <Pick value={L().textColor ? "one" : ""} set={v => put({ textColor: v === "one" ? (L().textColor || "#222222") : "" })} options={[["", L().labelPlace === "outside" ? "Dark text" : "White text"], ["one", "A colour of its own"]]} />
          <Show when={L().textColor}><ColourBox title="Their colour" value={L().textColor!} noAuto set={v => put({ textColor: v })} /></Show>
          <span class="muted">size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} /><span class="muted">pt</span></span>
      </Show>
      <label>Slices</label><span class="inline"><span class="muted">first at</span><input type="number" min="-360" max="360" step="15" style={{ width: "65px" }} placeholder="0" title="Degrees clockwise from the top" value={L().start ?? ""} onChange={e => put({ start: n(e.currentTarget.value, -360, 360) })} /><span class="muted">° from the top</span>
        <Check label="Anticlockwise" value={!!L().anticlockwise} set={v => put({ anticlockwise: v })} /></span>
      <label>Small slices</label><span class="inline"><span class="muted">below</span><input type="number" min="0" max="50" step="0.5" style={{ width: "60px" }} placeholder="none" title="Parts below this percentage in every whole are shown as one slice, Other" value={L().other ?? ""} onChange={e => put({ other: n(e.currentTarget.value, 0, 50) || null })} /><span class="muted">% as one slice, Other</span></span>
      <Edges what="Slice borders" usual="White" />
      <Show when={k() === "donut"}>
        <label>Hole</label><span class="inline"><input type="number" min="0.1" max="0.9" step="0.05" style={{ width: "60px" }} placeholder="0.58" value={L().hole ?? ""} onChange={e => put({ hole: n(e.currentTarget.value, 0.1, 0.9) })} /><span class="muted">of the radius</span>
          <input style={{ width: "160px" }} placeholder="Text in the hole" title="{total} is the whole's total" value={L().centerText ?? ""} onChange={e => put({ centerText: e.currentTarget.value })} /></span>
        <label>Wholes</label><Check label="As nested rings (the first outside)" value={!!L().rings} set={v => put({ rings: v })} />
      </Show>
    </Show>
    {/* 0.6.27 (#141): XY graphs: the lines, fill under them, symbols every nth point, error bars; waterfalls; polar */}
    <Show when={p.xy && k() === "scatter"}>
      <label>Lines</label><span class="inline"><Pick value={L().shape === "steps" || L().shape === "smooth" ? L().shape! : ""} set={v => put({ shape: v })} options={[["", "Straight"], ["steps", "Steps"], ["smooth", "Smooth (never past a point)"]]} />
        <Check label="Fill under each curve" value={!!L().fillUnder} set={v => put({ fillUnder: v })} /></span>
      {/* 0.6.33 (#141): the area between two data sets' curves */}
      <Show when={(p.names?.length ?? 0) > 1 && !p.s.polar}>
        <label>Fill between</label><span class="inline">
          <Pick value={String(L().between?.[0] ?? "")} set={v => put({ between: v === "" ? [] : [+v, L().between?.[1] ?? (+v === 0 ? 1 : 0)] })} options={[["", "No curves"], ...(p.names ?? []).map((x, i) => [String(i), x] as [string, string])]} />
          <Show when={(L().between?.length ?? 0) === 2}><span class="muted">and</span>
            <Pick value={String(L().between![1])} set={v => put({ between: [L().between![0], +v] })} options={(p.names ?? []).map((x, i) => [String(i), x] as [string, string]).filter(o => +o[0] !== L().between![0])} />
            <Pick value={L().betweenColor ? "one" : ""} set={v => put({ betweenColor: v === "one" ? (L().betweenColor || "#888888") : "" })} options={[["", "The first one's colour"], ["one", "A colour of its own"]]} />
            <Show when={L().betweenColor}><ColourBox title="Its colour" value={L().betweenColor!} noAuto set={v => put({ betweenColor: v })} /></Show>
            <span class="muted">opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.25" value={L().betweenAlpha ?? ""} onChange={e => put({ betweenAlpha: n(e.currentTarget.value, 0, 1) })} /></Show></span>
      </Show>
      <label>Symbols</label><span class="inline"><span class="muted">every</span><input type="number" min="1" max="1000" step="1" style={{ width: "60px" }} placeholder="1" value={L().every ?? ""} onChange={e => { const v = n(e.currentTarget.value, 1, 1000); put({ every: v === null ? null : Math.round(v) }); }} /><span class="muted">points</span>
        <span class="muted">error bar width</span><input type="number" min="0.1" max="6" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().errWidth ?? ""} onChange={e => put({ errWidth: n(e.currentTarget.value, 0.1, 6) })} /><span class="muted">pt</span></span>
    </Show>
    <Show when={p.xy && k() === "waterfall"}>
      <label>Curves</label><span class="inline"><Check label="Filled underneath" value={!!L().fillUnder} set={v => put({ fillUnder: v })} />
        <Pick value={L().colorBy === "map" ? "map" : ""} set={v => put({ colorBy: v })} options={[["", "Each data set's colour"], ["map", "From the colour map (front to back)"]]} /></span>
      <label>Names</label><Pick value={L().labelPlace === "legend" || L().labelPlace === "none" ? L().labelPlace! : ""} set={v => put({ labelPlace: v })} options={[["", "At each line's end"], ["legend", "In a legend"], ["none", "None"]]} />
      {/* 0.6.33 (#141): a slanted waterfall and a scale bar for Y */}
      <label>Shift right</label><span class="inline"><input type="number" step="any" style={{ width: "80px" }} placeholder="0" title="Each curve moved right by this many X units more than the one before" value={L().shiftX ?? ""} onChange={e => put({ shiftX: num(e.currentTarget.value) })} /><span class="muted">X units per curve</span></span>
      <label>Scale bar</label><span class="inline"><input type="number" min="0" step="any" style={{ width: "80px" }} placeholder="none" title="A bar this many Y units tall at the right, as the Y axis has no numbers" value={L().scaleBar ?? ""} onChange={e => { const v = num(e.currentTarget.value); put({ scaleBar: v !== null && v > 0 ? v : null }); }} /><span class="muted">Y units, at the right</span></span>
    </Show>
    <Show when={p.xy && !!p.s.polar}>
      <label>Angles</label><span class="inline"><span class="muted">0° at</span><input type="number" min="-360" max="360" step="15" style={{ width: "65px" }} placeholder="right" title="Degrees clockwise from the top (empty: 0° on the right, as before)" value={L().start ?? ""} onChange={e => put({ start: n(e.currentTarget.value, -360, 360) })} /><span class="muted">° from the top</span>
        <Check label="Clockwise" value={!!L().clockwise} set={v => put({ clockwise: v })} />
        <Pick value={L().angleUnits ?? ""} set={v => put({ angleUnits: v })} options={[["", "Labels in degrees"], ["radians", "Labels in radians (π/2…)"]]} /></span>
      <label>Radius title</label><Pick value={L().radiusTitle ?? ""} set={v => put({ radiusTitle: v })} options={[["", "At the radius labels"], ["left", "Along the left side"], ["below", "Below the graph"], ["none", "Hidden"]]} />
      <label>Radius labels</label><span class="inline"><span class="muted">at</span><input type="number" min="0" max="360" step="5" style={{ width: "65px" }} placeholder="auto" value={L().labelAngle ?? ""} onChange={e => put({ labelAngle: n(e.currentTarget.value, 0, 360) })} /><span class="muted">° (the angle they stand along)</span></span>
    </Show>
    {/* 0.6.33 (#141): survival curves */}
    <Show when={p.survival}>
      <label>Censored</label><span class="inline"><Pick value={L().censorSymbol ?? ""} set={v => put({ censorSymbol: v })} options={[["", "Ticks"], ["plus", "Plus signs"], ["cross", "Crosses"], ["circle", "Circles"], ["square", "Squares"], ["none", "Not marked"]]} />
        <Show when={L().censorSymbol !== "none"}><span class="muted">size ×</span><input type="number" min="0.2" max="5" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().censorSize ?? ""} onChange={e => put({ censorSize: n(e.currentTarget.value, 0.2, 5) })} /></Show></span>
      <label>Y axis</label><Pick value={L().yScale ?? ""} set={v => put({ yScale: v })} options={[["", "Percent (0–100)"], ["fraction", "Proportion (0–1)"]]} />
      <label>Curves</label><span class="inline"><Check label="Lines to each median" value={!!L().medianLines} set={v => put({ medianLines: v })} />
        <Show when={p.s.error === "ci"}><span class="muted">CI band opacity</span><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="0.15" value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} /></Show></span>
    </Show>
    {/* 0.6.28 (#142): the scatter matrix, bubbles, vector fields and contour levels */}
    <Show when={p.multi && k() === "matrix"}>
      <label>Panels</label><span class="inline"><Pick value={L().diag ?? ""} set={v => put({ diag: v })} options={[["", "Densities on the diagonal"], ["hist", "Histograms on the diagonal"], ["name", "Names on the diagonal"]]} />
        <Pick value={L().upper === "scatter" || L().upper === "none" ? L().upper! : ""} set={v => put({ upper: v })} options={[["", "r above it"], ["scatter", "Scatter plots above it"], ["none", "Nothing above it"]]} /></span>
      <label>Correlations</label><span class="inline"><Check label="r in one size" value={!!L().fixedR} set={v => put({ fixedR: v })} /><span class="muted">decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="2" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} />
        <Check label="A fitted line in each scatter" value={!!L().fit} set={v => put({ fit: v })} /></span>
    </Show>
    <Show when={p.multi && k() === "bubble"}>
      <label>Bubble sizes</label><span class="inline"><Pick value={L().sizeBy ?? ""} set={v => put({ sizeBy: v })} options={[["", "The value sets the area"], ["diameter", "The value sets the width"]]} />
        <span class="muted">smallest</span><input type="number" min="0" max="40" step="1" style={{ width: "60px" }} placeholder="2" value={L().minSize ?? ""} onChange={e => put({ minSize: n(e.currentTarget.value, 0, 40) })} /><span class="muted">pt across</span></span>
      <label>Bubble labels</label><span class="inline"><Check label="The size key" value={L().key !== "off"} set={v => put({ key: v ? "" : "off" })} /><Check label="Row titles on the bubbles" value={L().rowLabels === "show"} set={v => put({ rowLabels: v ? "show" : "" })} /></span>
    </Show>
    <Show when={p.multi && k() === "vector"}>
      <label>Arrows</label><span class="inline"><span class="muted">length ×</span><input type="number" min="0.05" max="20" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().arrowScale ?? ""} onChange={e => put({ arrowScale: n(e.currentTarget.value, 0.05, 20) })} />
        <span class="muted">head ×</span><input type="number" min="0.2" max="5" step="0.1" style={{ width: "60px" }} placeholder="1" value={L().head ?? ""} onChange={e => put({ head: n(e.currentTarget.value, 0.2, 5) })} />
        <Pick value={L().pivot || "tail"} set={v => put({ pivot: v })} options={[["tail", "From each point"], ["middle", "Centred on each point"], ["tip", "Ending at each point"]]} /></span>
      <label>Arrow lengths</label><span class="inline"><Check label="All one length (the colour gives it)" value={!!L().unit} set={v => put({ unit: v })} />
        <Show when={!L().unit}><span class="muted">reference arrow</span><input type="number" min="0" step="any" style={{ width: "70px" }} placeholder="none" value={L().refArrow ?? ""} onChange={e => put({ refArrow: n(e.currentTarget.value, 0, 1e12) || null })} /></Show></span>
    </Show>
    <Show when={p.matrix && k() === "contour"}>
      <label>Levels</label><span class="inline"><input style={{ width: "170px" }} placeholder="by the number of levels" title="The levels as a list (0, 5, 10, 20) or first:step:last (0:2:20); empty: the Contour levels count" value={L().levelsList ?? ""} onChange={e => put({ levelsList: e.currentTarget.value.trim() })} />
        <Check label="Below zero dashed" value={!!L().negDash} set={v => put({ negDash: v })} />
        <Show when={L().labels}><span class="muted">label decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="auto" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} /></Show></span>
    </Show>
    <Show when={k() === "param3d"}>
      <label>Colour</label><span class="inline"><Pick value={L().color ? "one" : ""} set={v => put({ color: v === "one" ? (L().color || "#0072B2") : "" })} options={[["", "The colour map (by Z)"], ["one", "One colour"]]} />
        <Show when={L().color}><ColourBox title="The surface's colour" value={L().color!} noAuto set={v => put({ color: v })} /></Show></span>
      <Opacity usual="1" /><Edges what="Grid lines" usual="As usual" />
      <label>Grid density</label><span class="inline"><span class="muted">every</span><input type="number" min="1" max="50" step="1" style={{ width: "60px" }} placeholder="auto" value={L().stride ?? ""} onChange={e => { const v = n(e.currentTarget.value, 1, 50); put({ stride: v === null ? null : Math.round(v) }); }} /><span class="muted">grid lines</span></span>
      <label>Shape</label><Pick value={L().aspect ?? ""} set={v => put({ aspect: v })} options={[["", "Its true shape"], ["box", "Stretched to fill the box"]]} />
    </Show>
  </>;
};

/** 0.6.12 (D76, #123): a matrix graph's own look (Format Graph › Plot), each option where the graph uses it. */
const MatrixLook = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void; t: Table }) => {
  const k = () => ["heatmap", "surface", "wireframe", "bars3d", "waterfall3d"].includes(p.s.column) ? p.s.column : "contour";
  const L = () => p.s.plot ?? {};
  const put = (v: Partial<PlotLook>) => p.set(x => { x.plot = { ...(x.plot ?? {}), ...v }; });
  const n = (v: string, lo: number, hi: number) => { const x = num(v); return x === null ? null : Math.min(hi, Math.max(lo, x)); };
  return <>
    <Show when={k() !== "contour" || L().contour === "lines"}><label>Colour</label><span class="inline"><Pick value={L().color ? "one" : ""} set={v => put({ color: v === "one" ? (L().color || "#0072B2") : "" })} options={[["", k() === "waterfall3d" ? "Each curve from the colour map" : "The colour map"], ["one", "One colour"]]} />
      <Show when={L().color}><ColourBox title="The graph's colour" value={L().color!} noAuto set={v => put({ color: v })} /></Show></span></Show>
    <label>Opacity</label><span class="inline"><input type="number" min="0" max="1" step="0.05" style={{ width: "70px" }} placeholder={k() === "waterfall3d" ? "0.18" : "1"} title={k() === "waterfall3d" ? "The fill under each curve, 0–1" : "0 = clear, 1 = solid"} value={L().alpha ?? ""} onChange={e => put({ alpha: n(e.currentTarget.value, 0, 1) })} />
      <span class="muted">{k() === "waterfall3d" ? "of the fill under each curve" : "0 clear, 1 solid"}</span></span>
    <Show when={["surface", "heatmap", "bars3d", "contour"].includes(k()) && L().contour !== "lines" && L().contour !== "filled"}><label>{k() === "surface" ? tl("Grid lines") : k() === "heatmap" ? tl("Cell borders") : k() === "bars3d" ? tl("Bar edges") : tl("Contour lines")}</label>
      <span class="inline"><Pick value={L().edge === "none" ? "none" : L().edge ? "colour" : ""} set={v => put({ edge: v === "none" ? "none" : v === "colour" ? (L().edge && L().edge !== "none" ? L().edge : "#000000") : "" })} options={[["", k() === "heatmap" ? "None (usual)" : "As usual"], ["colour", "A colour of its own"], ["none", "None"]]} />
        <Show when={L().edge && L().edge !== "none"}><ColourBox title="Their colour" value={L().edge!} noAuto set={v => put({ edge: v })} /></Show>
        <Show when={L().edge !== "none"}><span class="muted">width</span><input type="number" min="0" max="5" step="0.1" style={{ width: "60px" }} placeholder="auto" value={k() === "contour" ? (L().lineWidth ?? "") : (L().edgeWidth ?? "")} onChange={e => put(k() === "contour" ? { lineWidth: n(e.currentTarget.value, 0, 5) } : { edgeWidth: n(e.currentTarget.value, 0, 5) })} /></Show></span></Show>
    <Show when={k() === "surface" || k() === "wireframe"}><label>Grid density</label><span class="inline"><span class="muted">every</span><input type="number" min="1" max="50" step="1" style={{ width: "60px" }} placeholder="auto" title="Draw every nth row and column of the grid (empty: automatic)" value={L().stride ?? ""} onChange={e => { const v = n(e.currentTarget.value, 1, 50); put({ stride: v === null ? null : Math.round(v) }); }} /><span class="muted">grid lines</span></span></Show>
    <Show when={k() === "contour"}><label>Contours</label><span class="inline"><Pick value={L().contour ?? ""} set={v => put({ contour: v })} options={[["", "Filled, with lines"], ["filled", "Filled only"], ["lines", "Lines only"]]} />
      <Check label="Values on the lines" value={!!L().labels} set={v => put({ labels: v })} />
      <Show when={L().contour === "lines"}><span class="muted">width</span><input type="number" min="0" max="5" step="0.1" style={{ width: "60px" }} placeholder="0.8" value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0, 5) })} /></Show></span></Show>
    <Show when={k() === "heatmap"}><label>Cell values</label><span class="inline"><Check label="Write each cell's value in it" value={!!L().values} set={v => put({ values: v })} />
      <Show when={L().values}><span class="muted">decimals</span><input type="number" min="0" max="6" step="1" style={{ width: "55px" }} placeholder="auto" value={L().decimals ?? ""} onChange={e => { const v = n(e.currentTarget.value, 0, 6); put({ decimals: v === null ? null : Math.round(v) }); }} />
        <span class="muted">size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} /><span class="muted">pt</span></Show></span>
      {/* 0.6.35 (#142): square cells, a log colour scale, the colours centred on a value */}
      <label>Colour scale</label><span class="inline"><Check label="Square cells" value={L().aspect === "square"} set={v => put({ aspect: v ? "square" : "" })} /><Check label="Logarithmic (positive values)" value={!!L().colorLog} set={v => put({ colorLog: v })} />
        <Show when={!L().colorLog}><span class="muted">centred on</span><input type="number" step="any" style={{ width: "70px" }} placeholder="none" title="The colour map's middle colour at this value (a diverging map suits it)" value={L().centerValue ?? ""} onChange={e => put({ centerValue: num(e.currentTarget.value) })} /></Show></span></Show>
    <Show when={k() === "contour"}><label>Smoothing</label><span class="inline"><input type="number" min="2" max="8" step="1" style={{ width: "60px" }} placeholder="none" title="Contours drawn on a grid this many times finer, through a smooth surface (a full grid only)" value={L().smooth ?? ""} onChange={e => { const v = n(e.currentTarget.value, 2, 8); put({ smooth: v === null ? null : Math.round(v) }); }} /><span class="muted">× finer grid</span>
      <Show when={L().labels}><span class="muted">label size</span><input type="number" min="4" max="30" step="0.5" style={{ width: "60px" }} placeholder="auto" value={L().labelSize ?? ""} onChange={e => put({ labelSize: n(e.currentTarget.value, 4, 30) })} />
        <span class="muted">every</span><input type="number" min="1" max="20" step="1" style={{ width: "55px" }} placeholder="1" title="Label every nth line" value={L().labelEvery ?? ""} onChange={e => { const v = n(e.currentTarget.value, 1, 20); put({ labelEvery: v === null ? null : Math.round(v) }); }} /><span class="muted">lines</span></Show></span></Show>
    {/* 0.6.35 (#142): 3D matrix graphs: the box's size, Z exaggerated, the walls; contour lines on a surface, its light */}
    <Show when={["surface", "wireframe", "bars3d", "waterfall3d"].includes(k())}>
      <label>Box</label><span class="inline"><span class="muted">size</span><input type="number" min="0.4" max="1.6" step="0.05" style={{ width: "60px" }} placeholder="0.76" title="Larger fills more of the canvas" value={L().zoom ?? ""} onChange={e => put({ zoom: n(e.currentTarget.value, 0.4, 1.6) })} />
        <span class="muted">Z ×</span><input type="number" min="0.1" max="5" step="0.1" style={{ width: "60px" }} placeholder="1" title="The Z axis stretched (above 1) or flattened" value={L().zScale ?? ""} onChange={e => put({ zScale: n(e.currentTarget.value, 0.1, 5) })} />
        <Pick value={L().wallColor ? "one" : ""} set={v => put({ wallColor: v === "one" ? (L().wallColor || "#EEF2F5") : "" })} options={[["", "Clear walls"], ["one", "Walls in a colour"]]} />
        <Show when={L().wallColor}><ColourBox title="The walls' colour" value={L().wallColor!} noAuto set={v => put({ wallColor: v })} /></Show></span>
    </Show>
    <Show when={k() === "surface"}>
      <label>Surface</label><span class="inline"><Check label="Contour lines on it" value={!!L().surfaceContours} set={v => put({ surfaceContours: v })} />
        <span class="muted">light from</span><input type="number" min="-180" max="180" step="15" style={{ width: "60px" }} placeholder="−129" title="The light's direction around the Z axis, in degrees" value={L().lightAzim ?? ""} onChange={e => put({ lightAzim: n(e.currentTarget.value, -180, 180) })} /><span class="muted">° around,</span>
        <input type="number" min="0" max="90" step="5" style={{ width: "55px" }} placeholder="45" title="The light's height above the floor, in degrees" value={L().lightElev ?? ""} onChange={e => put({ lightElev: n(e.currentTarget.value, 0, 90) })} /><span class="muted">° up</span></span>
    </Show>
    <Show when={k() === "bars3d"}><label>Bar width</label><span class="inline"><input type="number" min="0.1" max="1" step="0.05" style={{ width: "70px" }} placeholder="0.6" value={L().barWidth ?? ""} onChange={e => put({ barWidth: n(e.currentTarget.value, 0.1, 1) })} /><span class="muted">of a cell (1 = touching)</span></span></Show>
    <Show when={k() === "wireframe" || k() === "waterfall3d"}><label>Line width</label><input type="number" min="0.1" max="6" step="0.1" style={{ width: "70px" }} placeholder={k() === "wireframe" ? "0.8" : "1.3"} value={L().lineWidth ?? ""} onChange={e => put({ lineWidth: n(e.currentTarget.value, 0.1, 6) })} /></Show>
    <label>X and Y values</label><span class="inline"><button class="btn sm" onClick={() => import("./tools").then(m => m.matrixValuesDialog(p.t))}>Set X and Y Values…</button><span class="muted">replace the matrix's own values (equal steps)</span></span>
  </>;
};

/** 0.4.60 (tester): the colour map (reversed or not) and the colour bar: place, length, thickness and title. */
const ColourBar = (p: { s: GraphSettings; set: (f: (s: GraphSettings) => void) => void }) => <>
  {/* 0.5.22 (#113): the range the colours span, and what is drawn beyond it */}
  <label>Colour bar range</label><span class="inline cbrange"><span class="muted">from</span><input type="number" step="any" style={{ width: "80px" }} placeholder="data" value={p.s.cbarMin ?? ""} onChange={e => { const v = e.currentTarget.value.trim(); p.set(x => { x.cbarMin = v === "" ? null : +v; }); }} />
    <span class="muted">to</span><input type="number" step="any" style={{ width: "80px" }} placeholder="data" value={p.s.cbarMax ?? ""} onChange={e => { const v = e.currentTarget.value.trim(); p.set(x => { x.cbarMax = v === "" ? null : +v; }); }} />
    <Pick value={p.s.cbarEnds ?? ""} set={v => p.set(x => { x.cbarEnds = v; })} options={[["", "Flat ends"], ["tri", "Triangle ends"]]} /></span>
  <label>Beyond the range</label><span class="inline cbbeyond">
    <span class="muted">above</span><Pick value={p.s.cbarOver ?? ""} set={v => p.set(x => { x.cbarOver = v; })} options={[["", "The top colour"], ["hide", "Left out"], ["colour", "A colour of its own"]]} />
    <Show when={p.s.cbarOver === "colour"}><ColourBox title="Above the range" value={p.s.cbarOverColor || "#FFFFFF"} noAuto set={v => p.set(x => { x.cbarOverColor = v; })} /></Show>
    <span class="muted">below</span><Pick value={p.s.cbarUnder ?? ""} set={v => p.set(x => { x.cbarUnder = v; })} options={[["", "The bottom colour"], ["hide", "Left out"], ["colour", "A colour of its own"]]} />
    <Show when={p.s.cbarUnder === "colour"}><ColourBox title="Below the range" value={p.s.cbarUnderColor || "#000000"} noAuto set={v => p.set(x => { x.cbarUnderColor = v; })} /></Show></span>
  <label>Colour map</label><span class="inline"><Pick value={ORDERED.includes(p.s.palette) ? p.s.palette : ["clustermap", "corrplot"].includes(p.s.column) ? "rdbu" : "viridis"} set={v => p.set(x => { x.palette = v; })} options={COLOUR_MAPS} />
    <Check label="Reverse" value={!!p.s.cmapReverse} set={v => p.set(x => { x.cmapReverse = v; })} /></span>
  <label>Colour bar</label><span class="inline cbar"><Pick value={p.s.cbarLoc ?? ""} set={v => p.set(x => { x.cbarLoc = v; })} options={[["", "Automatic place"], ["right", "Right"], ["left", "Left"], ["top", "Top"], ["bottom", "Bottom"], ["inside-ur", "Inside, upper right"], ["inside-ul", "Inside, upper left"], ["inside-lr", "Inside, lower right"], ["inside-ll", "Inside, lower left"], ["none", "None"]]} />
    {/* 0.4.77 (#80): which way it runs, where the place leaves that open */}
    <Show when={!p.s.cbarLoc || p.s.cbarLoc.startsWith("inside")}><Pick value={p.s.cbarOrient ?? ""} set={v => p.set(x => { x.cbarOrient = v; })} options={[["", "Automatic direction"], ["horizontal", "Horizontal"], ["vertical", "Vertical"]]} /></Show>
    <Show when={p.s.cbarLoc !== "none"}><span class="muted">length</span><input type="number" min="0" max="100" step="5" style={{ width: "60px" }} placeholder="auto" title="Length in % of the plot's side; empty is automatic" value={p.s.cbarLength || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarLength = isFinite(v) ? Math.min(100, Math.max(0, v)) : 0; }); }} /><span class="muted">%</span>
      <span class="muted">thickness</span><input type="number" min="0" max="50" step="0.5" style={{ width: "60px" }} placeholder="auto" title="Thickness in mm; empty is automatic" value={p.s.cbarWidth || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarWidth = isFinite(v) ? Math.min(50, Math.max(0, v)) : 0; }); }} /><span class="muted">mm</span></Show></span>
  <Show when={p.s.cbarLoc !== "none"}><label>Colour bar title</label><input value={p.s.cbarTitle ?? ""} placeholder="Automatic" onChange={e => p.set(x => { x.cbarTitle = e.currentTarget.value; })} />
    {/* 0.4.72 (#79, #80): its gap and its own ticks; the Graph page's ticks are the axes' (3D too) */}
    <label>Colour bar gap</label><span class="inline cbargap"><input type="number" min="-30" max="30" step="0.5" style={{ width: "60px" }} placeholder="0" title={(p.s.cbarLoc ?? "").startsWith("inside") ? "Distance from the plot's edge, added to 3 mm" : "Added to the usual gap; negative moves it closer"} value={p.s.cbarPad || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarPad = isFinite(v) ? Math.min(30, Math.max(-30, v)) : 0; }); }} /><span class="muted">mm (negative is closer)</span></span>
    <label>Colour bar ticks</label><span class="inline cbarticks"><span class="muted">length</span><input type="number" min="0" max="20" step="0.5" style={{ width: "55px" }} placeholder="4" value={p.s.cbarTickLength || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarTickLength = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} />
      <span class="muted">width</span><input type="number" min="0" max="20" step="0.25" style={{ width: "55px" }} placeholder="1" value={p.s.cbarTickWidth || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarTickWidth = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} /><span class="muted">pt</span>
      <Pick value={p.s.cbarTickDir ?? ""} set={v => p.set(x => { x.cbarTickDir = v; })} options={[["", "Out"], ["in", "In"], ["inout", "Across"]]} />
      <span class="muted">outline</span><input type="number" min="0" max="20" step="0.25" style={{ width: "55px" }} placeholder="1" value={p.s.cbarLineWidth || ""} onChange={e => { const v = +e.currentTarget.value; p.set(x => { x.cbarLineWidth = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} /><span class="muted">pt</span></span>
    {/* 0.6.22 (#135): the bar's numbers, as an axis's */}
    <label>Colour bar numbers</label><span class="inline cbarnum"><Pick value={p.s.cbarFormat ?? ""} set={v => p.set(x => { x.cbarFormat = v; })} options={[["", "Automatic"], ["plain", "Plain (0.001, 25000)"], ["sci", "Scientific (1×10⁻³)"], ["frac", "Fraction as percent (0.25 → 25%)"], ["pct", "Add % (25 → 25%)"], ["thou", "Thousands separated (12,500)"], ["eng", "Engineering (10k, 2.5m)"]]} />
      <span class="muted">decimals</span><input type="number" min="0" max="12" step="1" style={{ width: "55px" }} placeholder="auto" value={p.s.cbarDecimals ?? ""} onChange={e => { const v = e.currentTarget.value.trim(); p.set(x => { x.cbarDecimals = v === "" ? null : Math.min(12, Math.max(0, Math.round(+v))); }); }} /></span></Show></>;

/** 0.3.21 (#38): a colour square that opens a pop-up; 0.5.18 (D70, #114): the app's colour picker, with the scheme's
 *  colours first, the strength of fills as its opacity, and Automatic (back to the scheme). */
const Swatch = (p: { title: string; value: string; auto: string; scheme: string[]; set: (c: string) => void; alpha?: number; setAlpha?: (a: number | null) => void }) =>
  <span class="swatch"><ColourBox class="swbtn" title={p.title} value={p.value} auto={p.auto} scheme={p.scheme} set={p.set} alpha={p.alpha} setAlpha={p.setAlpha} /></span>;

/** The open Format Graph window: 0.3.12 reuses it (switching to the page asked for) instead of stacking another;
 *  0.3.14 makes it follow the graph on screen (a user edited a graph they could no longer see) and close without one. */
let open1: { id: () => number; set: (id: number) => void; d: () => JSX.Element; tab: (p: string) => void } | null = null;
export const formatGraph = (g0: Graph, page = "sets") => {
  if (open1 && dialogs().includes(open1.d)) { open1.set(g0.id); return open1.tab(page); }
  const [tab, setTab] = createSignal(page), [gid, setGid] = createSignal(g0.id);
  const d = () => fmtWindow(g0, gid, setGid, tab, setTab, () => closeDialog(d));
  open1 = { id: gid, set: setGid, d, tab: setTab };
  openDialog(d);
};
/** 0.4.82 (#96): a small picture of an entry you build (the engine draws the real one). */
const EntryPreview = (p: { c: CustomEntry }) => {
  const dash = () => ({ dashed: "6 3", dotted: "1.5 3", dashdot: "6 3 1.5 3" } as Record<string, string>)[p.c.line] ?? "";
  const col = () => p.c.color || "#222222", edge = () => p.c.edge || col(), fill = () => (p.c.filled ? col() : "none");
  const face = () => (p.c.filled ? p.c.face || col() : "none");  // 0.6.3 (#108): a symbol's own fill
  /** 0.5.19 (#107): every symbol the entry can have, drawn as the engine draws it (before, only four were). */
  const mark = () => {
    const r = Math.max(2, (p.c.size || 6) / 2), sym = p.c.symbol || "circle";
    const ring = (n: number, turn: number, rad: (i: number) => number = () => r) => Array.from({ length: n }, (_, i) => { const a = turn + (2 * Math.PI * i) / n; return `${30 + rad(i) * Math.sin(a)},${12 - rad(i) * Math.cos(a)}`; }).join(" ");
    const pts: Record<string, string> = { triangle: ring(3, 0), down: ring(3, Math.PI), diamond: ring(4, 0), pentagon: ring(5, 0), hexagon: ring(6, 0), star: ring(10, 0, i => (i % 2 ? r * 0.45 : r * 1.15)) };
    return sym === "none" ? null : sym === "square" ? <rect x={30 - r} y={12 - r} width={2 * r} height={2 * r} fill={face()} stroke={edge()} />
      : pts[sym] ? <polygon points={pts[sym]} fill={face()} stroke={edge()} /> : <circle cx="30" cy="12" r={r} fill={face()} stroke={edge()} />;
  };
  return <svg class="entrypv" width="60" height="24" viewBox="0 0 60 24">
    <Show when={p.c.kind === "box"}><rect x="14" y="5" width="32" height="14" fill={fill()} stroke={edge()} stroke-width={p.c.width || 0.8} /></Show>
    <Show when={p.c.kind === "line" || p.c.kind === "linesymbol"}><line x1="6" y1="12" x2="54" y2="12" stroke={col()} stroke-width={p.c.width || 1.5} stroke-dasharray={dash()} /></Show>
    <Show when={p.c.kind === "symbol" || p.c.kind === "linesymbol"}>{mark()}</Show>
  </svg>;
};
/** 0.4.82 (#96): Legend › Add Entry… or Edit…: build an entry (no code): kind, text, colours, line, symbol, pattern. */
export const entryDialog = (start: CustomEntry, done: (c: CustomEntry) => void) => openDialog(() => {
  const [c, setC] = createSignal<CustomEntry>({ ...start });
  const put = (p: Partial<CustomEntry>) => setC({ ...c(), ...p });
  const k = () => c().kind;
  return (
    <Dialog title={start.text ? `Legend entry · ${start.text}` : "New legend entry"} okText="OK" ok={() => { done(c()); return true; }}>
      <div class="form entryform">
        <label>Kind</label><Pick value={k()} set={v => put({ kind: v as CustomEntry["kind"] })} options={[["line", "A line"], ["symbol", "A symbol"], ["linesymbol", "A line with a symbol"], ["box", "A filled box"], ["text", "Text only (a heading)"]]} />
        <label>Text</label><input class="entrytext" value={c().text} placeholder="What the entry says" onInput={e => put({ text: e.currentTarget.value })} />
        <Show when={k() !== "text"}>
          <label>Colour</label><span class="inline"><ColourBox title="Colour" value={c().color || "#222222"} noAuto set={v => put({ color: v })} />
            <Check label="Filled" value={c().filled} set={v => put({ filled: v })} /><span class="muted">border</span><ColourBox title="Border colour" value={c().edge || c().color || "#222222"} noAuto set={v => put({ edge: v })} /></span>
        </Show>
        <Show when={k() === "line" || k() === "linesymbol"}><label>Line</label><span class="inline"><Pick value={c().line} set={v => put({ line: v })} options={[["solid", "Solid"], ["dashed", "Dashed"], ["dotted", "Dotted"], ["dashdot", "Dash-dot"]]} />
          <input type="number" min="0" max="20" step="0.25" style={{ width: "55px" }} placeholder="1.5" value={c().width || ""} onChange={e => { const v = +e.currentTarget.value; put({ width: isFinite(v) ? Math.min(20, Math.max(0, v)) : 0 }); }} /><span class="muted">pt</span></span></Show>
        <Show when={k() === "symbol" || k() === "linesymbol"}><label>Symbol</label><span class="inline"><Pick value={c().symbol} set={v => put({ symbol: v })} options={SYMBOLS.filter(x => x[0] !== "none")} />
          <input type="number" min="0" max="40" step="0.5" style={{ width: "55px" }} placeholder="6" value={c().size || ""} onChange={e => { const v = +e.currentTarget.value; put({ size: isFinite(v) ? Math.min(40, Math.max(0, v)) : 0 }); }} /><span class="muted">pt</span>
            {/* 0.6.3 (#108): the symbol's own fill, as Data Sets' Symbol fill (automatic: the colour) */}
            <Show when={c().filled}><span class="muted">fill</span><span class="symfill"><ColourBox title="Symbol fill" value={c().face || ""} auto={c().color || "#222222"} set={v => put({ face: v })} /></span></Show></span></Show>
        <Show when={k() === "box"}><label>Pattern</label><span class="inline"><Pick value={c().pattern} set={v => put({ pattern: v })} options={PATTERNS} />
          <span class="muted">border</span><input type="number" min="0" max="20" step="0.25" style={{ width: "55px" }} placeholder="0.8" value={c().width || ""} onChange={e => { const v = +e.currentTarget.value; put({ width: isFinite(v) ? Math.min(20, Math.max(0, v)) : 0 }); }} /><span class="muted">pt</span></span></Show>
        <label>Preview</label><span class="inline"><EntryPreview c={c()} /><Show when={k() === "text"}><b>{c().text || "Heading"}</b></Show><Show when={k() !== "text"}><span>{c().text}</span></Show></span>
      </div>
      <p class="muted">The entry joins the legend's list on the Legend page, where you can move it, hide it or edit it again. A text-only entry starts at the legend's left edge, in bold.</p>
    </Dialog>
  );
});

const fmtWindow = (g0: Graph, gid: () => number, setGid: (id: number) => void, tab: () => string, setTab: (p: string) => void, close: () => void) => {
  createEffect(on(item, it => { if (it.s !== "graphs" || !out()?.project.graphs.some(x => x.id === it.id)) close(); else { setGid(it.id); if (tab() === "y2" || tab() === "z") setTab("y"); } }, { defer: true }));
  let last: Graph | undefined = g0;  // a deleted graph: keep showing it until the window closes
  const g = () => (last = out()!.project.graphs.find(x => x.id === gid()) ?? last)!, s = () => g().settings;
  const t = () => out()!.project.tables.find(x => x.id === g().table);
  /** 0.6.12–0.6.13 (D76, D78, #123): graphs whose data sets list did nothing get a Plot page of their own instead. */
  const plotPage = () => t()?.kind === "matrix" || (t()?.kind === "multi" && [...POINTS3D, ...OTHERS, ...MAPS, "param3d"].includes(s().column));
  const set = (f: (s: GraphSettings) => void) => setG(g(), x => { f(x); return x; });
  /** 0.4.81 (#96): the legend's entries: yours in your order (those still drawn), then new ones as drawn. */
  const legendRows = (): LegendEntry[] => {
    // 0.5.1 (D68): entries are known by a lasting key (set:<uid> for a data set); a setting saved by 0.4.81–0.4.84
    // under the entry's text is still found (and saved under the key once you change it)
    const R = lastRender(g().id), keys = R?.entries ?? [], drawn = [...keys, ...(s().legend.custom ?? []).map(c => `custom:${c.id}`)];
    const saved = s().legend.entries ?? [], label = (k: string) => R?.entryLabels?.[keys.indexOf(k)] ?? k;
    const at = (k: string) => { const i = saved.findIndex(e => e.key === k); return i >= 0 ? i : saved.findIndex(e => e.key === label(k)); };
    return drawn.map((k, j) => ({ e: saved[at(k)], k, j })).sort((a, b) => (a.e ? at(a.k) : saved.length + a.j) - (b.e ? at(b.k) : saved.length + b.j))
      .map(({ e, k }) => ({ ...(e ?? { text: "", show: true }), key: k }));
  };
  const entryLabel = (k: string) => { const R = lastRender(g().id), i = (R?.entries ?? []).indexOf(k); return i >= 0 ? R?.entryLabels?.[i] ?? k : k; };
  const putEntries = (es: LegendEntry[]) => set(x => { x.legend.entries = [...es, ...(x.legend.entries ?? []).filter(e => !es.some(f => f.key === e.key))]; });
  const moveEntry = (i: number, d: number) => { const es = [...legendRows()]; [es[i], es[i + d]] = [es[i + d], es[i]]; putEntries(es); };
  /** 0.4.83 (#96): the other legends, and which legend shows an entry. */
  const putMore = (i: number, f: (b: LegendBox) => void) => set(x => { const m = x.legend.more ?? []; if (m[i]) f(m[i]); x.legend.more = m; });
  const addMore = () => set(x => { x.legend.more = [...(x.legend.more ?? []), { title: "", loc: (x.legend.more ?? []).length ? "lower right" : "upper right" }]; });
  const dropMore = (i: number) => set(x => { x.legend.more = (x.legend.more ?? []).filter((_, j) => j !== i); x.legend.entries = (x.legend.entries ?? []).map(e => ({ ...e, group: (e.group ?? 0) === i + 1 ? 0 : (e.group ?? 0) > i + 1 ? (e.group ?? 0) - 1 : e.group ?? 0 })); });
  const legendNames = (): [string, string][] => [["0", "Main"], ...(s().legend.more ?? []).map((m, i) => [String(i + 1), m.title || `Legend ${i + 2}`] as [string, string])];
  /** 0.4.82 (#96): your own entries. */
  const own = (key: string) => key.startsWith("custom:") ? (s().legend.custom ?? []).find(c => `custom:${c.id}` === key) : undefined;
  const putCustom = (c: CustomEntry) => set(x => { const cs = x.legend.custom ?? []; x.legend.custom = cs.some(y => y.id === c.id) ? cs.map(y => (y.id === c.id ? c : y)) : [...cs, c]; if (t()?.kind !== "column") { x.legend.show = true; x.legend.single = true; } });  // your entry shows, even beside one data set
  const dropCustom = (id: string) => set(x => { x.legend.custom = (x.legend.custom ?? []).filter(c => c.id !== id); x.legend.entries = (x.legend.entries ?? []).filter(e => e.key !== `custom:${id}`); });
  const newEntry = () => { const ids = (s().legend.custom ?? []).map(c => +c.id.slice(1)).filter(isFinite); entryDialog({ id: `c${Math.max(0, ...ids) + 1}`, kind: "line", text: "", color: "#222222", line: "solid", width: 0, symbol: "circle", size: 0, filled: true, edge: "", pattern: "" }, putCustom); };
  /** 0.4.9 (#46): rows picked (Ctrl/Shift+click a row's letter): a change to one of them applies to all of them. */
  const [picked, setPicked] = createSignal<number[]>([]);
  const pick = (e: MouseEvent, k: number) => {
    const r = rows();
    if (e.shiftKey && picked().length) { const a = r.indexOf(picked()[picked().length - 1]), b = r.indexOf(k); setPicked([...new Set([...picked(), ...r.slice(Math.min(a, b), Math.max(a, b) + 1)])]); }
    else if (e.ctrlKey || e.metaKey) setPicked(picked().includes(k) ? picked().filter(x => x !== k) : [...picked(), k]);
    else setPicked(picked().length === 1 && picked()[0] === k ? [] : [k]);
  };
  const setStyle = (k: number, patch: Partial<SetStyle>) => set(x => {
    for (const j of picked().includes(k) && picked().length > 1 ? picked() : [k]) {
      while (x.sets.length <= j) x.sets.push({ ...DEF_SET });
      x.sets[j] = { ...x.sets[j], ...patch };
    }
  });
  /** A data set's settings as drawn: its own, else the style's look for all data sets (0.4.9), else the defaults. */
  const st = (k: number) => {
    const own: Record<string, unknown> = { ...DEF_SET, ...(s().sets[k] ?? {}) }, look = (s().setLook ?? {}) as Record<string, unknown>;
    for (const key of LOOK_SET_KEYS) if ((own[key] === undefined || own[key] === null || own[key] === "") && look[key] !== undefined && look[key] !== null && look[key] !== "") own[key] = look[key];
    return own as unknown as SetStyle;
  };
  /** The colour each data set is drawn in (the engine's answer), and the scheme's colours to pick from. */
  const drawn = (k: number) => st(k).color || lastRender(g().id)?.colors?.[k] || OKABE_ITO[k % 8];
  const scheme = () => { const p = s().palette || "okabe"; return p.includes("#") ? p.split(",").map(c => c.trim()).filter(c => /^#[0-9a-fA-F]{6}$/.test(c)) : (!ORDERED.includes(p) && PALETTES.find(x => x[0] === p)?.[2]) || (lastRender(g().id)?.colors ?? OKABE_ITO); };
  createEffect(() => setSchemeNow(scheme()));  // 0.5.18 (#108): every colour picker offers this graph's scheme first
  const AxisPage = (p: { k: "x" | "y" | "y2" | "z" }) => {
    const a = () => s()[p.k] ?? { title: "", scale: "lin", auto: true, min: null, max: null, step: null, minor: false, grid: false }, put = (patch: Partial<Axis>) => set(x => { x[p.k] = { ...a(), ...patch } as Axis; });
    /** 0.3.11: a date X axis takes its limits as typed dates (read by the engine's own date rules). */
    const isDate = () => p.k === "x" && !!t()?.xFormat;
    const asDate = async (text: string, k: "min" | "max") => { const v = text.trim() ? await invoke<number | null>("date_number", { text }) : null; if (text.trim() && v === null) return toast(`“${text}” is not a date: type it as 2026-11-05 or 5 Nov 2026.`); put({ [k]: v }); };
    const auto = () => p.k === "y2" ? "the titles of the right-axis data sets" : p.k === "z" ? "as the graph names it" : `${p.k === "x" ? t()?.xTitle : t()?.yTitle}${(p.k === "x" ? t()?.xUnits : t()?.yUnits) ? ` (${p.k === "x" ? t()?.xUnits : t()?.yUnits})` : ""}`;
    const breaks = () => p.k !== "y2" && p.k !== "z" && a().scale === "lin" && !s().polar && (["xy", "sheet"].includes(t()?.kind ?? "") || (t()?.kind === "multi" && !["ternary", "bubble", "scatter3d", "vector", "trisurf", "line3d"].includes(s().column)) || (p.k === "y" && ["column", "grouped", "contingency", "nested"].includes(t()?.kind ?? "") && !["heatmap", "percent"].includes(s().column)));
    return <div class="form">
      <label>Title</label><input value={a().title} placeholder={`From the table: ${auto()}`} onChange={e => put({ title: e.currentTarget.value })} />
      {/* 0.6.18 (#134): matrix graphs, Z axes and polar graphs draw on linear axes only: no log choice that would do nothing */}
      <Show when={t()?.kind !== "matrix" && p.k !== "z" && !s().polar && !IN3D.includes(s().column)} fallback={<><label>Scale</label><span class="muted">Linear (this graph has no log scale)</span></>}>
        <label>Scale</label><Pick value={a().scale} set={v => put({ scale: v as Axis["scale"] })} options={[["lin", "Linear"], ["log", "Logarithmic (log10)"]]} /></Show>
      {/* 0.4.13 (#55): the angle of the X axis labels (group names), automatic or chosen for every graph alike */}
      <Show when={p.k === "x"}><label>Label angle</label><Pick value={s().xAngle ?? ""} set={v => set(x => { x.xAngle = v; })} options={[["", "Automatic (tilted only if the labels would overlap)"], ["0", "Horizontal"], ["30", "30°"], ["45", "45°"], ["90", "90° (vertical)"]]} /></Show>
      <label>Range</label><span class="inline"><Check label="Automatic" value={a().auto} set={v => put({ auto: v })} />
        <Show when={!a().auto && !isDate()}><span class="muted">from</span><input type="number" style={{ width: "90px" }} value={a().min ?? ""} onChange={e => put({ min: num(e.currentTarget.value) })} /><span class="muted">to</span><input type="number" style={{ width: "90px" }} value={a().max ?? ""} onChange={e => put({ max: num(e.currentTarget.value) })} /></Show>
        <Show when={!a().auto && isDate()}><span class="muted">from</span><input style={{ width: "110px" }} value={dateText(a().min, "iso")} onChange={e => asDate(e.currentTarget.value, "min")} /><span class="muted">to</span><input style={{ width: "110px" }} value={dateText(a().max, "iso")} onChange={e => asDate(e.currentTarget.value, "max")} /></Show></span>
      <Show when={isDate()}><label>Tick labels</label><Pick value={a().dates || "auto"} set={v => put({ dates: v })} options={[["auto", "Automatic (the year once, then months or days)"], ["daymonth", "Day and month (05 Nov)"], ["monthyear", "Month and year (Nov 2026)"], ["iso", "ISO (2026-11-05)"], ["week", "Week number (W45)"]]} /></Show>
      <Show when={isDate()}><label>Major ticks every</label><Pick value={a().dateStep || ""} set={v => put({ dateStep: v })} options={[["", "Automatic"], ["d1", "Day"], ["w1", "Week (Mondays)"], ["w2", "2 weeks"], ["m1", "Month"], ["m3", "3 months"], ["y1", "Year"]]} /></Show>
      <Show when={a().scale === "lin" && !isDate()}><label>Major ticks every</label><input type="number" placeholder="Automatic" value={a().step ?? ""} onChange={e => put({ step: num(e.currentTarget.value) && num(e.currentTarget.value)! > 0 ? num(e.currentTarget.value) : null })} /></Show>
      <label>Ticks and grid</label><span class="inline"><Check label="Minor ticks" value={a().minor} set={v => put({ minor: v })} /><Check label="Gridlines" value={a().grid} set={v => put({ grid: v })} /></span>
      {/* 0.4.59 (tester): how many minor ticks: a number between two major ticks, or a step */}
      <Show when={a().minor && a().scale === "lin"}><label>Minor ticks</label><span class="inline"><input type="number" min="1" max="20" step="1" style={{ width: "60px" }} placeholder="auto" title="Minor ticks between two major ticks" value={a().minorCount ?? ""} onChange={e => { const v = num(e.currentTarget.value); put({ minorCount: v !== null && v >= 1 ? Math.min(20, Math.round(v)) : null, minorStep: null }); }} /><span class="muted">between major ticks, or every</span>
        <input type="number" min="0" style={{ width: "80px" }} placeholder="auto" title="A minor tick every this many axis units" value={a().minorStep ?? ""} onChange={e => { const v = num(e.currentTarget.value); put({ minorStep: v !== null && v > 0 ? v : null, minorCount: null }); }} /><span class="muted">units</span></span></Show>
      {/* 0.4.40: how the numbers are written, and an axis from high to low */}
      <Show when={!isDate()}><label>Numbers <Help k="numfmt" /></label><span class="inline"><Pick value={a().format ?? ""} set={v => put({ format: v })} options={[["", "Automatic"], ["plain", "Plain (0.001, 25000)"], ["sci", "Scientific (1×10⁻³)"], ["frac", "Fraction as percent (0.25 → 25%)"], ["pct", "Add % (25 → 25%)"], ["thou", "Thousands separated (12,500)"], ["eng", "Engineering (10k, 2.5m)"], ["pi", "Multiples of π (π/2, π, 3π/2)"]]} />
        <Check label="Reverse (high to low)" value={!!a().reverse} set={v => put({ reverse: v })} /></span></Show>
      {/* 0.6.10 (#124): labels divided by a factor (shown in the title), and a number of decimals */}
      <Show when={!isDate()}><label>Labels</label><span class="inline tickfac">
        <Show when={a().scale === "lin" && !["pi", "frac", "pct"].includes(a().format ?? "")}><span class="muted">divided by</span>
          <input list="tickfactors" style={{ width: "80px" }} placeholder="none" title="π (type pi), 1000, 1e6 or any number: the labels show the values divided by it" value={a().factor ?? ""} onChange={e => put({ factor: e.currentTarget.value.trim() })} />
          <datalist id="tickfactors"><option value="pi" /><option value="1e3" /><option value="1e6" /><option value="1e9" /><option value="1e-3" /><option value="1e-6" /></datalist>
          <Show when={a().factor}><Check label="Show it in the axis title" value={a().factorInTitle !== false} set={v => put({ factorInTitle: v })} /></Show></Show>
        <Show when={a().format !== "pi"}><span class="muted">decimals</span><input type="number" min="0" max="12" step="1" style={{ width: "60px" }} placeholder="auto" title="Decimal places of every label (empty: automatic)" value={a().decimals ?? ""} onChange={e => { const v = num(e.currentTarget.value); put({ decimals: v === null ? null : Math.min(12, Math.max(0, Math.round(v))) }); }} /></Show></span></Show>
      <Show when={breaks()} fallback={<Show when={p.k !== "y2" && p.k !== "z"}><label>Axis break</label><span class="muted">{a().scale !== "lin" ? "Breaks need a linear axis." : "Breaks are for XY graphs (also of tables of many variables) and the Y axis of column, grouped and nested graphs."}</span></Show>}><label>Axis break</label><span class="inline"><span class="muted">leave out from</span><input type="number" style={{ width: "90px" }} value={a().breakFrom ?? ""} onChange={e => put({ breakFrom: num(e.currentTarget.value) })} />
        <span class="muted">to</span><input type="number" style={{ width: "90px" }} value={a().breakTo ?? ""} onChange={e => put({ breakTo: num(e.currentTarget.value) })} /><span class="muted">empty = no break</span></span>
        <Show when={a().breakFrom != null && a().breakTo != null}>
          <label>Break position</label><span class="inline"><span class="muted">{p.k === "x" ? "the part before the break takes" : "the part below the break takes"}</span>
            <input type="number" min="10" max="90" step="5" style={{ width: "70px" }} placeholder="69" value={a().breakRatio != null ? Math.round(a().breakRatio! * 100) : ""} onChange={e => { const v = num(e.currentTarget.value); put({ breakRatio: v === null ? null : Math.min(90, Math.max(10, v)) / 100 }); }} /><span class="muted">% of the axis</span></span>
          <label>Ticks beyond the break</label><span class="inline"><input type="number" style={{ width: "90px" }} placeholder="Automatic" value={a().breakStep ?? ""} onChange={e => { const v = num(e.currentTarget.value); put({ breakStep: v !== null && v > 0 ? v : null }); }} /><span class="muted">{p.k === "x" ? "after the break; before it, Major ticks every above" : "above the break; below it, Major ticks every above"}</span></span>
        </Show></Show>
    </div>;
  };
  /** 0.3.15 (#20, #23): lines belong to XY-like graphs; the others take fill and border colours and their own order. */
  const lined = () => ["xy", "survival", "sheet", "multi"].includes(t()?.kind ?? "xy");
  const styled = () => lined() || (["grouped", "contingency"].includes(t()?.kind ?? "") && ["lines", "radar"].includes(s().column || ""));  // 0.6.32 (#139): line width and style
  const ordered = () => ["column", "grouped", "parts", "nested", "multi"].includes(t()?.kind ?? "");  // 0.6.21 (#136): many variables too (the first one on X)
  /** 0.6.21 (#137): which variable takes each role ("0" the next one in the graph's order). */
  const putRole = (i: number, v: string) => set(x => { const r = [...(x.roles ?? [])]; while (r.length <= i) r.push(0); r[i] = +v; x.roles = r; });
  const varName = (k: number) => t()?.sets[k]?.title || `${tx("Variable")} ${letter(k)}`;
  /** 0.6.21 (#136): the Plot page's series: a 3D waterfall's curves, or the variables (order, show, colour where it is drawn). */
  const series = () => (t()?.kind === "matrix" && s().column === "waterfall3d") || (t()?.kind === "multi" && plotPage());
  const seriesColour = () => s().column === "waterfall3d" || s().column === "trisurf" || s().column === "matrix";
  const seriesRows = () => (t()?.kind === "matrix" ? (t()?.sets ?? []).map((_, k) => k) : rows());
  /** 0.3.21 (#38): graphs with bars, boxes or violins, their scheme colour per data set, and the fill's usual strength. */
  const bars = () => ["column", "grouped"].includes(t()?.kind ?? "");  // 0.6.18 (#134): a nested graph draws dots and means, not bars
  /** 0.4.24 (#66): box plots and violins draw no error bars (the box, whiskers or shape show the spread). */
  const boxy = () => ["column", "grouped", "contingency"].includes(t()?.kind ?? "") && ["box", "violin"].includes(s().column || "");
  const base = (k: number) => { const c = scheme(); return c.length ? c[k % c.length] : OKABE_ITO[k % 8]; };
  /** 0.4.2 (#43): the error bars' automatic colour: dark grey on scatter dot plots and grouped bars; 0.4.3: the scheme's
   *  on the other bar, box and violin graphs (no longer the symbols' fill), the data set's colour on XY graphs. */
  const errAuto = (k: number) => (t()?.kind === "grouped" ? (s().column || "bars") === "bars" : t()?.kind === "column" && (s().column || "scatter") === "scatter") ? "#222222" : bars() ? base(k) : drawn(k);
  /** 0.4.7 (#51): set (or clear, with "") this graph's own bracket choice for an analysis. */
  const bracket = (id: number, k: "brackets" | "ptext", v: string) => set(x => { const o = { ...(x.bracketOpts ?? {}) }, cur = { ...(o[id] ?? {}), [k]: v }; if (!cur.brackets && !cur.ptext) delete o[id]; else o[id] = cur; x.bracketOpts = o; });
  const drawable = () => (out()?.project.analyses ?? []).filter(a => a.table === g().table && draws(a.kind, t()));
  const alpha0 = () => (t()?.kind === "grouped" ? 0.85 : ["box", "violin"].includes(s().column) ? 0.3 : 0.35);
  const rows = () => { const n = t()?.sets.length ?? 0, ks = Array.from({ length: n }, (_, k) => k), o = s().order ?? [];
    return ordered() ? ks.sort((a, b) => (o.includes(a) ? o.indexOf(a) : o.length + a) - (o.includes(b) ? o.indexOf(b) : o.length + b)) : ks; };
  /** 0.4.16 (#60): a grouped table's rows that hold values, in this graph's order. */
  const rowList = () => {
    const tb = t(); if (!tb) return [] as number[];
    const has = (r: number) => tb.cols.some((c, j) => j > 0 && c[r] !== null && c[r] !== undefined);
    const rs = Array.from({ length: tb.rows }, (_, r) => r).filter(has), o = s().rowOrder ?? [];
    return rs.sort((a, b) => (o.includes(a) ? o.indexOf(a) : o.length + a) - (o.includes(b) ? o.indexOf(b) : o.length + b));
  };
  const moveRow = (r: number, d: number) => { const l = rowList(), i = l.indexOf(r), j = i + d; if (j < 0 || j >= l.length) return; [l[i], l[j]] = [l[j], l[i]]; set(x => { x.rowOrder = l; }); };
  const move = (k: number, d: number) => { const r = rows(), i = r.indexOf(k), j = i + d; if (j < 0 || j >= r.length) return; [r[i], r[j]] = [r[j], r[i]]; set(x => { x.order = r; }); };
  /** 0.3.12: a vertical line at a typed X value or date, with an optional label. */
  const lineAt = async () => {
    const date = !!t()?.xFormat, at = prompt(date ? "Date of the line (2026-11-05 or 5 Nov 2026)" : "X value of the line", "");
    if (!at?.trim()) return;
    const x = date ? await invoke<number | null>("date_number", { text: at }) : num(at);
    if (x === null || x === undefined) return toast(`“${at}” is not ${date ? "a date" : "a number"}.`);
    const text = prompt("Label (optional)", "") ?? "";
    set(s => { s.notes = [...(s.notes ?? []), { kind: "vline", x, y: 0, x2: x, y2: 0, text, color: "#222222", size: 0, bold: false }]; });
  };
  return (
    <Dialog title={`Format Graph · ${g().name}`} side help="format" cancel="Close">
      <Tabs tabs={[["sets", plotPage() ? tl("Plot") : tl("Data Sets")], ["x", "X Axis"], ["y", "Y Axis"], ...(IN3D.includes(s().column) ? [["z", "Z Axis"] as [string, string]] : []), ...(s().sets.some(x => x?.right) ? [["y2", "Right Y Axis"] as [string, string]] : []), ["graph", "Graph"], ["legend", "Legend"], ["notes", `Notes${s().notes?.length ? ` (${s().notes.length})` : ""}`]]} on={tab()} set={setTab} />
      <div class="fmtpage">
        <Show when={tab() === "sets"}>
          <div class="form">
            <Show when={t()?.kind === "survival"}><label>Confidence band</label><Check label="Shade the 95% CI of each curve" value={s().error === "ci"} set={v => set(x => { x.error = v ? "ci" : "none"; })} /></Show>
            {/* 0.4.43 (D42): how many subjects are still followed at each tick of the X axis */}
            <Show when={t()?.kind === "survival"}><label>Number at risk</label><Check label="Show the number at risk under the X axis" value={!!s().atRisk} set={v => set(x => { x.atRisk = v; })} /></Show>
            <Show when={t()?.kind === "nested"}><label>Error bars</label><Pick value={s().error} set={v => set(x => { x.error = v; })} options={ERRORS} /></Show>
            <Show when={t()?.kind === "matrix"}>
              <label>Graph</label><Pick value={["contour", "heatmap", "surface", "wireframe", "bars3d", "waterfall3d"].includes(s().column) ? s().column : "contour"} set={v => set(x => { x.column = v; })} options={MATRIX} />
              <Show when={s().column === "contour" || !["heatmap", "surface", "wireframe", "bars3d", "waterfall3d"].includes(s().column)}><label>Contour levels</label><span class="inline"><input type="number" min="0" max="60" style={{ width: "70px" }} value={s().levels || ""} placeholder="12" onChange={e => set(x => { x.levels = Math.max(0, Math.round(+e.currentTarget.value)); })} /><span class="muted">empty = 12</span></span></Show>
              <Show when={["surface", "wireframe", "bars3d", "waterfall3d"].includes(s().column)}><label>View</label><span class="inline"><span class="muted">tilt</span><input type="number" min="-90" max="90" style={{ width: "70px" }} value={s().elev ?? 28} onChange={e => set(x => { x.elev = +e.currentTarget.value; })} />
                <span class="muted">turn</span><input type="number" min="-180" max="180" style={{ width: "70px" }} value={s().azim ?? -60} onChange={e => set(x => { x.azim = +e.currentTarget.value; })} /><span class="muted">degrees</span></span></Show>
              <Show when={s().column === "surface" || s().column === "wireframe"}><Look3D s={s()} set={set} wire={s().column === "wireframe"} contour={s().column === "surface"} /></Show>
              <Show when={s().column !== "wireframe"}><ColourBar s={s()} set={set} /></Show>
              <MatrixLook s={s()} set={set} t={t()!} />
            </Show>
            <Show when={["xy", "sheet"].includes(t()?.kind ?? "")}><label>Graph</label><span class="inline"><Pick value={["waterfall", "ribbon3d", "wall3d"].includes(s().column) ? s().column : "scatter"} set={v => set(x => { x.column = v; })} options={[["scatter", "Points and lines"], ["waterfall", "Waterfall"], ["ribbon3d", "3D ribbons"], ["wall3d", "3D walls"]]} />
              <Show when={s().column === "waterfall"}><span class="muted">lift</span><input type="number" min="0" step="any" style={{ width: "80px" }} title="Distance between the curves in Y units; 0 = automatic" value={s().offset ?? 0} onChange={e => set(x => { x.offset = Math.max(0, +e.currentTarget.value || 0); })} /></Show></span></Show>
            <Show when={t()?.kind === "multi"}><label>Graph</label><span class="inline"><Pick value={["ternary", "bubble", "scatter3d", "trisurf", "line3d", "vector", "matrix", "marginal", "density2d", "clustermap", "corrplot", "parallel", "windrose", "param3d", "taylor"].includes(s().column) ? s().column : "scatter"} set={v => set(x => { x.column = v; })} options={[["scatter", "Scatter (first variable on X)"], ["param3d", "Parametric surface (U, V, X, Y, Z)"], ["taylor", "Taylor diagram (first variable the reference)"], ["clustermap", "Clustered heat map with dendrograms"], ["corrplot", "Correlation plot"], ["parallel", "Parallel coordinates"], ["windrose", "Wind rose (direction, speed)"], ["matrix", "Scatter matrix (every pair)"], ["marginal", "Scatter with marginal distributions"], ["density2d", "2D density (first two variables)"], ["ternary", "Ternary (first three variables)"], ["bubble", "Bubble (X, Y, size, colour)"], ["scatter3d", "3D scatter (X, Y, Z, colour)"], ["trisurf", "3D surface from points (X, Y, Z…)"], ["line3d", "3D line (X, Y, Z, colour)"], ["vector", "Vector field (X, Y, U, V)"]]} />
              <Show when={["scatter3d", "trisurf", "line3d"].includes(s().column)}><span class="muted">tilt</span><input type="number" min="-90" max="90" style={{ width: "60px" }} value={s().elev ?? 28} onChange={e => set(x => { x.elev = +e.currentTarget.value; })} /><span class="muted">turn</span><input type="number" min="-180" max="180" style={{ width: "60px" }} value={s().azim ?? -60} onChange={e => set(x => { x.azim = +e.currentTarget.value; })} /></Show></span></Show>
            <Show when={t()?.kind === "multi" && ROLE_SLOTS[s().column]}><label>Variables</label><span class="inline roles"><For each={ROLE_SLOTS[s().column]}>{(r, i) => <>
              <span class="muted">{roleName(r)}</span><Pick value={String(s().roles?.[i()] ?? 0)} set={v => putRole(i(), v)} options={[["0", tl("Next in order")],
                ...(r === "Colour" && ["bubble", "scatter3d", "line3d", "ternary"].includes(s().column) ? [["-1", tl("Row titles (groups)")] as [string, string]] : []), ...(r === "Colour" ? [["-2", tl("None")] as [string, string]] : []),
                ...(t()?.sets ?? []).map((d, k) => [String(d.uid ?? 0), varName(k)] as [string, string])]} /></>}</For></span></Show>
            <Show when={t()?.kind === "multi" && s().column === "trisurf"}><Look3D s={s()} set={set} /></Show>
            <Show when={t()?.kind === "multi" && [...POINTS3D, ...OTHERS].includes(s().column)}><PointsLook s={s()} set={set} /></Show>
            <Show when={t()?.kind === "multi" && MAPS.includes(s().column)}><MapLook s={s()} set={set} /></Show>
            <Show when={t()?.kind === "multi" && s().column === "param3d"}><Look3D s={s()} set={set} /><ColourBar s={s()} set={set} /></Show>
            {/* 0.6.19 (#132): a Taylor diagram's correlation ticks and its legend's statistics */}
            <Show when={s().column === "taylor"}><label>Correlation ticks</label><span class="inline taylorticks"><input style={{ width: "180px" }} placeholder="by the graph's size" title="Correlations to mark on the arc, separated by commas (empty: fewer on a small graph)" value={s().plot?.ticks ?? ""} onChange={e => set(x => { x.plot = { ...(x.plot ?? {}), ticks: e.currentTarget.value.trim() }; })} />
              <Pick value={s().plot?.stats ?? ""} set={v => set(x => { x.plot = { ...(x.plot ?? {}), stats: v }; })} options={[["", "r and RMSD in the legend when there is room"], ["on", "r and RMSD in the legend"], ["off", "Names only in the legend"]]} /></span>
              {/* 0.6.22 (#135): normalised standard deviations, the RMS arcs */}
              <label>Standard deviations</label><span class="inline taylorsd"><Check label="As shares of the reference's (normalised)" value={!!s().plot?.normalize} set={v => set(x => { x.plot = { ...(x.plot ?? {}), normalize: v }; })} />
                <Check label="RMS difference arcs" value={s().plot?.arcs !== "off"} set={v => set(x => { x.plot = { ...(x.plot ?? {}), arcs: v ? "" : "off" }; })} /><span class="muted">the largest: X Axis › maximum</span></span></Show>
            {/* 0.5.15 (D50): densities' bandwidth, the margins, the ridgeline's overlap */}
            <Show when={(t()?.kind === "column" && ["raincloud", "ridgeline", "kde"].includes(s().column)) || (t()?.kind === "multi" && ["matrix", "marginal", "density2d"].includes(s().column))}><label>Density</label><span class="inline densopts">
              <span class="muted">bandwidth ×</span><input type="number" min="0.1" max="10" step="0.1" style={{ width: "70px" }} value={s().bw ?? 1} onChange={e => set(x => { x.bw = Math.min(10, Math.max(0.1, +e.currentTarget.value || 1)); })} />
              <Show when={s().column === "marginal"}><Pick value={s().margin ?? ""} set={v => set(x => { x.margin = v; })} options={[["", "Histograms on the edges"], ["box", "Box plots on the edges"], ["kde", "Densities on the edges"]]} /></Show>
              <Show when={s().column === "ridgeline"}><span class="muted">overlap</span><input type="number" min="0" max="1" step="0.1" style={{ width: "60px" }} value={s().overlap ?? 0.6} onChange={e => set(x => { x.overlap = Math.min(1, Math.max(0, +e.currentTarget.value)); })} /></Show>
              <span class="muted">(Scott's rule × this; larger is smoother)</span></span></Show>
            <Show when={(t()?.kind === "multi" && ["bubble", "scatter3d", "trisurf", "line3d", "vector", "density2d", "clustermap", "corrplot"].includes(s().column)) || (["grouped", "contingency"].includes(t()?.kind ?? "") && (s().column === "heatmap" || (s().column === "bars3d" && s().plot?.colorBy === "height")))}><ColourBar s={s()} set={set} /></Show>
            <Show when={["xy", "sheet"].includes(t()?.kind ?? "")}><label>Axes</label><Check label="Polar: X is the angle in degrees, Y the radius" value={!!s().polar} set={v => set(x => { x.polar = v; })} /></Show>
            <Show when={!["xy", "multi", "survival", "nested", "sheet", "matrix"].includes(t()?.kind ?? "")}><label>Graph</label><span class="inline"><Pick value={s().column || (t()?.kind === "column" ? "scatter" : t()?.kind === "parts" ? "pie" : "bars")} set={v => set(x => { x.column = v; })} options={t()?.kind === "parts" ? [["pie", "Pie"], ["donut", "Donut"], ["percent", "Bars stacked to 100%"]] : t()?.kind !== "column"
                ? [["bars", "Grouped bars"], ["box", "Grouped box and whiskers"], ["violin", "Grouped violins"], ["stacked", "Stacked bars"], ["percent", "Stacked to 100%"], ["scatter", "Grouped dots"], ["lines", "Lines (interaction plot)"], ["heatmap", "Heat map"], ["radar", "Radar"], ["bars3d", "3D bars"]] : [["scatter", "Scatter dot plot"], ["bars", "Bars"], ["box", "Box and whiskers"], ["violin", "Violin"], ["mean", "Mean ± error only"], ["paired", "Before–after"], ["estimation", "Estimation plot (two groups)"], ["raincloud", "Raincloud (half violin, box, points)"], ["ridgeline", "Ridgeline (stacked densities)"], ["kde", "Kernel densities, overlaid"], ["venn", "Venn diagram (two or three sets of items)"], ["taylor", "Taylor diagram (first data set the reference)"]]} />
              <Check label="Show each value" value={s().points === "each"} set={v => set(x => { x.points = v ? "each" : "mean"; })} />
              {/* 0.4.41 (D38): sideways */}
              <Show when={t()?.kind !== "parts" && !["heatmap", "lines", "radar", "bars3d"].includes(s().column || "")}><Check label="Horizontal" value={!!s().horizontal} set={v => set(x => { x.horizontal = v; })} /></Show></span>
              {/* 0.4.50 (D47): the view of 3D bars */}
              <Show when={s().column === "bars3d"}><label>View</label><span class="inline"><span class="muted">tilt</span><input type="number" min="-90" max="90" style={{ width: "70px" }} value={s().elev ?? 28} onChange={e => set(x => { x.elev = +e.currentTarget.value; })} />
                <span class="muted">turn</span><input type="number" min="-180" max="180" style={{ width: "70px" }} value={s().azim ?? -60} onChange={e => set(x => { x.azim = +e.currentTarget.value; })} /><span class="muted">degrees</span></span></Show>
              {/* 0.4.42 (D40): each subject's values joined from row to row */}
              <Show when={["grouped", "contingency"].includes(t()?.kind ?? "") && ["", "bars", "scatter"].includes(s().column || "")}><label>Subjects</label><Check label="Join each subject across the rows (a replicate column is one subject)" value={!!s().joinReps} set={v => set(x => { x.joinReps = v; })} /></Show>
              {/* 0.4.41 (D39): values written on the bars */}
              <Show when={["bars", ""].includes(s().column || "") && t()?.kind !== "parts" && t()?.kind !== "column" || s().column === "bars"}><label>Values on bars</label><Pick value={s().barLabels ?? ""} set={v => set(x => { x.barLabels = v; })} options={[["", "None"], ["mean", "The mean"], ["n", "n"], ["meann", "The mean and n"]]} /></Show>
              {/* 0.5.9 (B53): a small table under a column graph */}
              <Show when={t()?.kind === "column" && !s().horizontal}><label>Table under the graph</label><span class="inline undertable"><For each={[["n", "n"], ["mean", "Mean"], ["sd", "SD"], ["sem", "SEM"], ["median", "Median"], ["ci", "95 % CI"]]}>{([k, l]) =>
                <Check label={l} value={(s().underTable ?? "").split(",").includes(k)} set={v => set(x => { const on = (x.underTable ?? "").split(",").filter(r => r && r !== k); x.underTable = ["n", "mean", "sd", "sem", "median", "ci"].filter(r => r === k ? v : on.includes(r)).join(","); })} />}</For></span></Show>
              {/* 0.4.24 (#66): box plots have whiskers, not error bars; violins neither */}
              <Show when={!boxy()}><label>Error bars</label><Pick value={s().error} set={v => set(x => { x.error = v; })} options={ERRORS} /></Show>
              <Show when={(s().column || "") === "box"}><label>Whiskers</label><Pick value={s().whiskers ?? ""} set={v => set(x => { x.whiskers = v; })} options={WHISKERS} /></Show>
              {/* 0.4.39 (#72): a grouped graph by row (as before) or by data set */}
              <Show when={["grouped", "contingency"].includes(t()?.kind ?? "") && ["", "bars", "box", "violin", "scatter"].includes(s().column || "")}><label>Arrange <Help k="arrange" /></label><Pick value={s().arrange ?? ""} set={v => set(x => { x.arrange = v; })} options={[["", "By row (data sets side by side)"], ["sets", "By data set (rows side by side)"]]} /></Show></Show>
            {/* 0.6.23 (#135) */}
            <Show when={["venn", "estimation", "ribbon3d", "wall3d", "param3d"].includes(s().column) || ["column", "grouped", "contingency", "parts", "xy", "sheet", "matrix", "survival"].includes(t()?.kind ?? "") || (t()?.kind === "multi" && ["matrix", "bubble", "vector"].includes(s().column))}><MoreLook s={s()} set={set} column={t()?.kind === "column"} grouped={["grouped", "contingency"].includes(t()?.kind ?? "")} parts={t()?.kind === "parts"} xy={["xy", "sheet"].includes(t()?.kind ?? "")} multi={t()?.kind === "multi"} matrix={t()?.kind === "matrix"} survival={t()?.kind === "survival"} names={(t()?.sets ?? []).map((x, i) => x.title || `Data set ${String.fromCharCode(65 + i)}`)} /></Show>
            <Show when={t()?.kind === "xy"}><label>Show</label><span class="inline"><Pick value={s().points} set={v => set(x => { x.points = v; })} options={[["mean", "Mean with error bars"], ["each", "Each replicate"]]} />
              {/* 0.4.42 (D41): the error as a shaded band around the line */}
              <Show when={s().points !== "each"}><Check label="Error as a shaded band" value={!!s().errorBand} set={v => set(x => { x.errorBand = v; })} /></Show></span></Show>
            <Show when={!plotPage()}><label>Colours</label></Show><span class="inline" style={{ display: plotPage() ? "none" : undefined }}><Pick value={s().palette.includes("#") ? "own" : s().palette || "okabe"} set={v => v !== "own" && set(x => { x.palette = v; x.sets = x.sets.map(q => ({ ...q, color: "" })); })} options={[...PALETTES.map(p => [p[0], paletteName(p)] as [string, string]), ...(s().palette.includes("#") ? [["own", "Your colours"] as [string, string]] : [])]} />
              <button class="btn sm" onClick={() => import("./tools").then(m => m.paletteDialog())}>Colour schemes…</button></span>
            <Show when={s().points === "mean" && (t()?.kind === "xy" || t()?.kind === "sheet")}>
              <label>Error bars</label><span class="inline"><Pick value={s().error} set={v => set(x => { x.error = v; })} options={ERRORS} />
                <Pick value={s().errorDir} set={v => set(x => { x.errorDir = v; })} options={[["both", "Both directions"], ["up", "Above only"], ["down", "Below only"]]} />
                <span class="muted">caps</span><input type="number" min="0" max="12" step="0.5" style={{ width: "60px" }} value={s().cap} onChange={e => set(x => { x.cap = Math.max(0, +e.currentTarget.value); })} /></span>
            </Show>
            <Show when={t()?.kind === "xy"}><label>Connect the points</label><Check label="Line through the means of every data set" value={s().line} set={v => set(x => { x.line = v; })} /></Show>
          </div>
          {/* 0.3.21 (#38): bars, boxes and violins first, then the symbols; every colour opens a pop-up with the scheme's
              colours, your own colour and Automatic; fills show and set their strength. */}
          {/* 0.6.12 (D76, #123): a matrix graph has no data sets to format: its Plot page has the graph's own look */}
          <Show when={series()}><div class="serieslist"><h4>{t()?.kind === "matrix" ? tl("Curves") : tl("Variables")}</h4>
            <table class="tbl setfmt"><thead><tr><th>{t()?.kind === "matrix" ? tl("Curve") : tl("Variable")}</th><Show when={t()?.kind === "multi"}><th title="The order the graph takes them in (with no role chosen, the first ones take the roles)">Order</th></Show><th>Show</th><Show when={seriesColour()}><th>Colour</th><th title="0 clear, 1 solid (0.6.30)">Opacity</th></Show><Show when={s().column === "trisurf"}><th title="Its own colour map and colour bar, over its own Z range (0.6.43)">Colour map</th></Show></tr></thead><tbody>
              <For each={seriesRows()}>{k => <tr>
                <td>{t()?.kind === "matrix" ? `Y = ${t()?.sets[k]?.title || k + 1}` : varName(k)}</td>
                <Show when={t()?.kind === "multi"}><td class="nowrap"><button class="btn sm" title="Earlier" disabled={rows().indexOf(k) === 0} onClick={() => move(k, -1)}>▲</button><button class="btn sm" title="Later" disabled={rows().indexOf(k) === rows().length - 1} onClick={() => move(k, 1)}>▼</button></td></Show>
                <td><input type="checkbox" checked={st(k).show} onChange={e => setStyle(k, { show: e.currentTarget.checked })} /></td>
                <Show when={seriesColour()}><td><Swatch title="Its colour (automatic: as the graph's colours)" value={st(k).color} auto={base(k)} scheme={scheme()} set={c => setStyle(k, { color: c })} /></td>
                  <td><input type="number" min="0" max="1" step="0.05" style={{ width: "60px" }} placeholder="auto" value={st(k).alpha ?? ""} onChange={e => { const v = num(e.currentTarget.value); setStyle(k, { alpha: v === null ? null : Math.min(1, Math.max(0, v)) }); }} /></td></Show>
                <Show when={s().column === "trisurf"}><td><Pick value={st(k).cmap ?? ""} set={v => setStyle(k, { cmap: v })} options={[["", "One colour"], ...COLOUR_MAPS]} /></td></Show></tr>}</For>
            </tbody></table></div></Show>
          <Show when={!plotPage()}>
          <p class="inline"><button class="btn sm" title="Every colour back to the colour scheme" onClick={() => set(x => { x.sets = x.sets.map(v => ({ ...v, color: "", face: "", fill: "", edge: "", markerEdge: "", errColor: "", patternColor: "", alpha: null, edgeAlpha: null, markerAlpha: null, markerEdgeAlpha: null })); x.setLook = { ...(x.setLook ?? {}), errColor: "", alpha: null, edgeAlpha: null, markerAlpha: null, markerEdgeAlpha: null }; })}>Reset all colours</button>
            <span class="muted">A colour marked A is automatic: it follows the colour scheme.</span></p>
          <Show when={picked().length > 1}><p class="pickhint"><b>{picked().length} data sets picked</b>: a change to one of them applies to all of them. <button class="btn sm" onClick={() => setPicked([])}>Unpick</button></p></Show>
          <div class="setwrap"><table class="tbl setfmt"><thead>
            <Show when={bars()}><tr class="grouphead"><th colSpan={ordered() ? 4 : 3} /><th colSpan={6} class="gs">Bars, boxes and violins</th><th colSpan={styled() ? 7 : 5} class="gs">Symbols</th><Show when={!boxy()}><th class="gs">Error bars</th></Show></tr></Show>
            <tr><th class="pickrow" title="Pick every data set (click again to pick none)" onClick={() => setPicked(picked().length === rows().length ? [] : [...rows()])}>All</th><th>Data set</th><Show when={ordered()}><th title="The order along the graph; the table keeps its own">Order</th></Show><th>Show</th>
            <Show when={bars()} fallback={<><th>Symbol</th><th>Size</th><th title="The symbols and the line">Colour</th><th title="The symbols' outline">Symbol border</th><th title="Filled symbols, or see-through">Filled</th><th title="The symbols' inside (automatic: the symbol's colour)">Symbol fill</th>
              <Show when={lined()}><th title="Connect the points of this data set with a line">Connect</th></Show><Show when={styled()}><th title="Thickness of that line, in points">Line width</th><th title="Solid, dashed, dotted or dash-dot (0.6.27)">Line style</th></Show><th title="The error bars' colour">Error bars</th></>}>
              <th class="gs" title="Filled bars, or outlines only">Filled</th><th>Fill</th><th>Border</th><th title="A fill pattern: stripes, cross-hatching, dots…">Pattern</th><th title="The pattern's colour (automatic: a darker shade of the border) and its strength">Pattern colour</th><th title="The thickness of the pattern's lines">Pattern lines</th><th class="gs" title="Filled symbols, or hollow">Filled</th><th>Shape</th><th>Size</th><th>Fill</th><th>Border</th><Show when={styled()}><th title="Thickness of that line, in points">Line width</th><th title="Solid, dashed, dotted or dash-dot (0.6.27)">Line style</th></Show><Show when={!boxy()}><th class="gs" title="The error bars' colour">Colour</th></Show></Show>
            <Show when={t()?.kind === "xy"}><th title="Draw against the left Y axis, a second one on the right, or a third or fourth further out">Y axis</th></Show></tr></thead><tbody>
            <For each={rows()}>{k0 => { const k = () => k0, d = () => t()!.sets[k0], at = () => rows().indexOf(k0); return <tr classList={{ dimset: !!t() && isEmpty(t()!, k()), picked: picked().includes(k()) }}>
              <td class="pickrow" title="Click to pick this data set; Ctrl+click or Shift+click to pick several, then any change applies to all of them" onClick={e => pick(e, k())}><b>{letter(k())}</b></td><td>{d()?.title || `Data set ${letter(k())}`}{t() && isEmpty(t()!, k()) ? " (empty)" : ""}</td>
              <Show when={ordered()}><td class="nowrap"><button class="btn sm" title="Earlier on the graph" disabled={at() === 0} onClick={() => move(k0, -1)}>▲</button><button class="btn sm" title="Later on the graph" disabled={at() === rows().length - 1} onClick={() => move(k0, 1)}>▼</button></td></Show>
              <td><input type="checkbox" checked={st(k()).show} onChange={e => setStyle(k(), { show: e.currentTarget.checked })} /></td>
              <Show when={bars()} fallback={<>
                <td><Pick value={st(k()).symbol || SYMBOLS[k() % 8][0]} set={v => setStyle(k(), { symbol: v })} options={SYMBOLS} /></td>
                <td><input type="number" min="1" max="20" style={{ width: "54px" }} value={st(k()).size} onChange={e => setStyle(k(), { size: +e.currentTarget.value })} /></td>
                <td><Swatch title="Colour (symbols and line)" value={st(k()).color} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { color: c })} /></td>
                <td><Swatch title="Symbol border" value={st(k()).markerEdge ?? ""} auto={drawn(k())} scheme={scheme()} set={c => setStyle(k(), { markerEdge: c })} /></td>
                <td><input type="checkbox" checked={st(k()).filled} onChange={e => setStyle(k(), { filled: e.currentTarget.checked })} /></td>
                <td><Swatch title="Symbol fill" value={st(k()).face ?? ""} auto={drawn(k())} scheme={scheme()} set={c => setStyle(k(), { face: c })} /></td>
                <Show when={lined()}>
                  <td><Pick value={st(k()).line === null ? "" : st(k()).line ? "1" : "0"} set={v => setStyle(k(), { line: v === "" ? null : v === "1" })} options={[["", "As the graph"], ["1", "Line"], ["0", "No line"]]} /></td></Show>
                <Show when={styled()}>
                  <td><input type="number" min="0.25" max="6" step="0.25" style={{ width: "58px" }} value={st(k()).width} onChange={e => setStyle(k(), { width: +e.currentTarget.value })} /></td>
                  <td><Pick value={st(k()).dash ?? ""} set={v => setStyle(k(), { dash: v })} options={[["", "Solid"], ["dashed", "Dashed"], ["dotted", "Dotted"], ["dashdot", "Dash-dot"]]} /></td></Show>
                <td><Swatch title="Error bars" value={st(k()).errColor ?? ""} auto={errAuto(k())} scheme={scheme()} set={c => setStyle(k(), { errColor: c })} /></td></>}>
                <td class="gs"><input type="checkbox" checked={st(k()).filled} onChange={e => setStyle(k(), { filled: e.currentTarget.checked })} /></td>
                <td><Swatch title="Fill" value={st(k()).fill ?? ""} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { fill: c })} alpha={st(k()).alpha ?? alpha0()} setAlpha={a => setStyle(k(), { alpha: a })} /></td>
                <td><Swatch title="Border" value={st(k()).edge ?? ""} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { edge: c })} alpha={st(k()).edgeAlpha ?? 1} setAlpha={a => setStyle(k(), { edgeAlpha: a })} /></td>
                {/* 0.4.17 (#59): fill patterns */}
                <td><Pick value={st(k()).pattern ?? ""} set={v => setStyle(k(), { pattern: v })} options={PATTERNS} /></td>
                <td><Swatch title="Pattern colour" value={st(k()).patternColor ?? ""} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { patternColor: c })} alpha={st(k()).patternAlpha ?? 1} setAlpha={a => setStyle(k(), { patternAlpha: a })} /></td>
                {/* 0.4.18 (#63): the pattern's strength (in its colour pop-up) and line thickness */}
                <td><Pick value={String(st(k()).patternWidth ?? "")} set={v => setStyle(k(), { patternWidth: v === "" ? null : +v })} options={[["0.4", "Thin"], ["", "Normal"], ["1.6", "Thick"], ["2.8", "Extra thick"]]} /></td>
                <td class="gs"><input type="checkbox" title="Filled symbols" checked={st(k()).markerFilled !== false} onChange={e => setStyle(k(), { markerFilled: e.currentTarget.checked })} /></td>
                <td><Pick value={st(k()).symbol || SYMBOLS[k() % 8][0]} set={v => setStyle(k(), { symbol: v })} options={SYMBOLS} /></td>
                <td><input type="number" min="1" max="20" style={{ width: "54px" }} value={st(k()).size} onChange={e => setStyle(k(), { size: +e.currentTarget.value })} /></td>
                <td><Swatch title="Symbol fill" value={st(k()).color} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { color: c })} alpha={st(k()).markerAlpha ?? 1} setAlpha={a => setStyle(k(), { markerAlpha: a })} /></td>
                <td><Swatch title="Symbol border" value={st(k()).markerEdge ?? ""} auto={base(k())} scheme={scheme()} set={c => setStyle(k(), { markerEdge: c })} alpha={st(k()).markerEdgeAlpha ?? 1} setAlpha={a => setStyle(k(), { markerEdgeAlpha: a })} /></td>
                <Show when={styled()}>
                  <td><input type="number" min="0.25" max="6" step="0.25" style={{ width: "58px" }} value={st(k()).width} onChange={e => setStyle(k(), { width: +e.currentTarget.value })} /></td>
                  <td><Pick value={st(k()).dash ?? ""} set={v => setStyle(k(), { dash: v })} options={[["", "Solid"], ["dashed", "Dashed"], ["dotted", "Dotted"], ["dashdot", "Dash-dot"]]} /></td></Show>
                <Show when={!boxy()}><td class="gs"><Swatch title="Error bars" value={st(k()).errColor ?? ""} auto={errAuto(k())} scheme={scheme()} set={c => setStyle(k(), { errColor: c })} /></td></Show>
              </Show>
              <Show when={t()?.kind === "xy"}><td><select value={st(k()).axis === 3 ? "3" : st(k()).axis === 4 ? "4" : st(k()).right ? "2" : "1"} onChange={e => { const v = e.currentTarget.value; setStyle(k(), { right: v === "2", axis: v === "3" ? 3 : v === "4" ? 4 : 0 }); }}>
                <option value="1">Left</option><option value="2">Right</option><option value="3">Third</option><option value="4">Fourth</option></select></td></Show>
            </tr>; }}</For>
          </tbody></table></div>
          {/* 0.4.16 (#60): grouped tables: the rows (the groups along X) shown, hidden and ordered on this graph */}
          {/* 0.6.26 (#140): a parts-of-whole table's rows are the slices: each with its own colour, and pulled out */}
          <Show when={(t()?.kind === "grouped" || t()?.kind === "contingency" || t()?.kind === "parts") && rowList().length > 1}>
            <h4>{t()?.kind === "parts" ? tl("Slices") : tl("Rows")}</h4>
            <table class="tbl setfmt rowsfmt"><thead><tr><th>{t()?.kind === "parts" ? tl("Part") : tl("Row")}</th><th>Order</th><th>Show</th><Show when={t()?.kind === "parts"}><th>Colour</th><Show when={s().column !== "percent"}><th title="Set apart from the rest of the pie">Pulled out</th></Show></Show></tr></thead><tbody>
              <For each={rowList()}>{(r, i) => <tr><td>{t()!.rowTitles?.[r] || `Row ${r + 1}`}</td>
                <td class="nowrap"><button class="btn sm" title="Earlier on the graph" disabled={i() === 0} onClick={() => moveRow(r, -1)}>▲</button><button class="btn sm" title="Later on the graph" disabled={i() === rowList().length - 1} onClick={() => moveRow(r, 1)}>▼</button></td>
                <td><input type="checkbox" checked={!(s().rowHide ?? []).includes(r)} onChange={e => { const on = e.currentTarget.checked; set(x => { const h = new Set(x.rowHide ?? []); if (on) h.delete(r); else h.add(r); x.rowHide = [...h]; }); }} /></td>
                <Show when={t()?.kind === "parts"}>
                  <td><Swatch title="Its colour (automatic: the colour scheme's)" value={s().plot?.sliceColors?.[r] ?? ""} auto={base(r)} scheme={scheme()} set={c => set(x => { const cs = [...(x.plot?.sliceColors ?? [])]; while (cs.length <= r) cs.push(""); cs[r] = c; x.plot = { ...(x.plot ?? {}), sliceColors: cs }; })} /></td>
                  <Show when={s().column !== "percent"}><td><input type="checkbox" checked={(s().plot?.pull ?? []).includes(r)} onChange={e => { const on = e.currentTarget.checked; set(x => { const pl = new Set(x.plot?.pull ?? []); if (on) pl.add(r); else pl.delete(r); x.plot = { ...(x.plot ?? {}), pull: [...pl] }; }); }} /></td></Show>
                </Show></tr>}</For>
            </tbody></table>
          </Show>
          <Show when={t()?.kind === "xy"}><ExtraSets g={g()} s={s()} set={set} own={t()?.sets.length ?? 0} scheme={scheme} /></Show>
          <p class="muted">Order changes this graph only; the table keeps its own. Automatic colours follow the colour scheme (Okabe-Ito by default, readable with colour-blindness); other empty settings follow the data set's position.</p>
          </Show>
        </Show>
        <Show when={tab() === "x"}><AxisPage k="x" /></Show>
        <Show when={tab() === "y"}><AxisPage k="y" /></Show>
        <Show when={tab() === "y2"}><AxisPage k="y2" /></Show>
        <Show when={tab() === "z"}><AxisPage k="z" /></Show>
        <Show when={tab() === "notes"}>
          <p class="inline"><For each={[["text", "Text"], ["arrow", "Arrow"], ["line", "Line"], ["box", "Box"]]}>{([k, l]) => <button class="btn sm" onClick={() => import("./graph").then(m => m.annotate(k))}>＋ {l}</button>}</For>
            <button class="btn sm" title="A dashed vertical line across the graph at an X value (on a date axis: a date)" onClick={lineAt}>＋ Line at {t()?.xFormat ? "a date" : "an X value"}…</button></p>
          <Show when={s().notes?.length} fallback={<p class="muted">No notes yet. Add one with the buttons above (then click or drag on the graph), or Format › Annotate.</p>}>
            <table class="tbl setfmt"><thead><tr><th>Kind</th><th>Text</th><th>X</th><th>Y</th><th>To X</th><th>To Y</th><th>Colour</th><th>Line</th><th>Size</th><th>Bold</th><th title="Drawn under the data (else over it)">Below data</th><th title="Later notes are drawn over earlier ones">Order</th><th /></tr></thead><tbody>
              <For each={s().notes}>{(n, i) => { const put = (patch: Partial<Note>) => set(x => { x.notes[i()] = { ...x.notes[i()], ...patch }; }); const N = (q: { k: "x" | "y" | "x2" | "y2" }) =>
                <input type="number" style={{ width: "70px" }} value={+n[q.k].toPrecision(5)} onChange={e => { const v = num(e.currentTarget.value); if (v !== null) put(n.kind === "vline" && q.k === "x" ? { x: v, x2: v } : { [q.k]: v }); }} />;  // 0.6.4: a line at X keeps both ends
                const vl = n.kind === "vline", D = () => <input style={{ width: "96px" }} value={dateText(n.x, "iso")} onChange={async e => { const v = await invoke<number | null>("date_number", { text: e.currentTarget.value }); if (v !== null) put({ x: v, x2: v }); }} />;
                return <tr><td>{vl ? "line at X" : n.kind}</td><td><input value={n.text} onChange={e => put({ text: e.currentTarget.value })} /></td><td>{vl && t()?.xFormat ? <D /> : <N k="x" />}</td><td>{!vl && <N k="y" />}</td>
                  <td>{n.kind !== "text" && !vl && <N k="x2" />}</td><td>{n.kind !== "text" && !vl && <N k="y2" />}</td><td><ColourBox title="Note colour" value={n.color || "#222222"} noAuto set={v => put({ color: v })} /></td>
                  {/* 0.6.5 (#115): the line's style and width (lines, arrows, boxes, lines at X) */}
                  <td><Show when={n.kind !== "text"}><span class="inline notelines"><Pick value={n.style ?? ""} set={v => put({ style: v })} options={[["", n.kind === "box" || vl ? tl("Dashed (usual)") : tl("Solid (usual)")], ["solid", "Solid"], ["dashed", "Dashed"], ["dotted", "Dotted"], ["dashdot", "Dash-dot"]]} />
                    <input type="number" min="0" max="20" step="0.25" style={{ width: "52px" }} placeholder="1" title="Line width in points (empty: 1)" value={n.width || ""} onChange={e => { const v = +e.currentTarget.value; put({ width: isFinite(v) ? Math.min(20, Math.max(0, v)) : 0 }); }} /></span></Show></td>
                  <td><input type="number" min="0" max="48" style={{ width: "54px" }} value={n.size} title="0 = the graph's size" onChange={e => put({ size: +e.currentTarget.value })} /></td>
                  <td><input type="checkbox" checked={n.bold} onChange={e => put({ bold: e.currentTarget.checked })} /></td>
                  {/* 0.6.17 (#129): under or over the data, and the order among notes (later ones on top) */}
                  <td><input type="checkbox" checked={!!n.under} title="Drawn under the data" onChange={e => put({ under: e.currentTarget.checked })} /></td>
                  <td class="nowrap"><button class="btn sm" title="Further back (drawn earlier)" disabled={i() === 0} onClick={() => set(x => { const [m] = x.notes.splice(i(), 1); x.notes.splice(i() - 1, 0, m); })}>▲</button><button class="btn sm" title="Further forward (drawn later)" disabled={i() === (s().notes?.length ?? 1) - 1} onClick={() => set(x => { const [m] = x.notes.splice(i(), 1); x.notes.splice(i() + 1, 0, m); })}>▼</button></td>
                  <td><button class="btn sm" onClick={() => set(x => { x.notes.splice(i(), 1); })}>Delete</button></td></tr>; }}</For>
            </tbody></table>
          </Show>
          <p class="muted">Positions are in the units of the axes, so notes stay on their data when the graph is resized or exported.</p>
        </Show>
        {/* 0.4.81 (#96): the legend: show and place, title, columns, frame, and each entry (shown, its own text, order) */}
        <Show when={tab() === "legend"}>
          <div class="form legendpage">
            <label>Legend</label><span class="inline"><Check label="Show" value={t()?.kind === "column" ? !!s().legend.groups : s().legend.show} set={v => set(x => { if (t()?.kind === "column") { x.legend.groups = v; if (v) x.legend.show = true; } else x.legend.show = v; })} />
              <Pick value={s().legend.loc} set={v => set(x => { x.legend.loc = v; })} options={[["best", "Best place"], ["upper left", "Top left"], ["upper right", "Top right"], ["lower left", "Bottom left"], ["lower right", "Bottom right"], ["outside", "Outside, right"], ["custom", "Custom place"]]} />
              {/* 0.4.37 (#74): a legend for a single data set too, when asked (off by default, so graphs stay as they were) */}
              <Show when={t()?.kind !== "column"}><Check label="Show with one data set" value={!!s().legend.single} set={v => set(x => { x.legend.single = v; if (v) x.legend.show = true; })} /></Show></span>
            {/* 0.6.18 (#144): the legend's text size here too (the same setting as Graph › Text sizes); on a layout it keeps its proportion */}
            <label>Text size</label><span class="inline legsize"><input type="number" min="0" max="96" step="0.5" style={{ width: "64px" }} placeholder={String(s().fontSize)} title="The legend's text in points; empty follows the graph's font size" value={s().legendSize || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.legendSize = e.currentTarget.value.trim() === "" || !isFinite(v) ? 0 : Math.min(96, Math.max(0, v)); }); }} />
              <span class="muted">pt (empty: the graph's {s().fontSize} pt; on a layout it grows or shrinks with the graph's text)</span></span>
            <Show when={s().legend.loc === "custom"}><label>Custom place</label><span class="inline legxy"><span class="muted">from the left</span><input type="number" min="-50" max="150" step="1" style={{ width: "60px" }} value={s().legend.x ?? 0} onChange={e => { const v = +e.currentTarget.value; set(x => { x.legend.x = isFinite(v) ? Math.min(150, Math.max(-50, v)) : 0; }); }} /><span class="muted">% · from the top</span>
              <input type="number" min="-50" max="150" step="1" style={{ width: "60px" }} value={s().legend.y ?? 0} onChange={e => { const v = +e.currentTarget.value; set(x => { x.legend.y = isFinite(v) ? Math.min(150, Math.max(-50, v)) : 0; }); }} /><span class="muted">% of the plot (its top-left corner)</span></span></Show>
            <label>Title</label><input class="legtitle" title={STYLE_HINT} value={s().legend.title ?? ""} placeholder="No title" onChange={e => set(x => { x.legend.title = e.currentTarget.value; })} />
            <label>Columns</label><input class="legcols" type="number" min="1" max="6" style={{ width: "60px" }} value={s().legend.cols || 1} onChange={e => { const v = Math.round(+e.currentTarget.value); set(x => { x.legend.cols = isFinite(v) ? Math.min(6, Math.max(1, v)) : 1; }); }} />
            <label>Frame</label><span class="inline legframe"><Check label="Frame" value={!!s().legend.frame} set={v => set(x => { x.legend.frame = v; })} />
              <Show when={s().legend.frame}><span class="muted">line</span><input type="number" min="0" max="20" step="0.25" style={{ width: "55px" }} placeholder="0.8" value={s().legend.frameWidth || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.legend.frameWidth = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} /><span class="muted">pt</span>
                <ColourBox title="Frame line colour" value={s().legend.frameColor || "#222222"} noAuto set={v => set(x => { x.legend.frameColor = v; })} />
                <Check label="Rounded" value={!!s().legend.round} set={v => set(x => { x.legend.round = v; })} />
                <span class="muted">background</span><ColourBox title="Background colour" value={s().legend.fill || "#ffffff"} noAuto set={v => set(x => { x.legend.fill = v; })} />
                <input type="number" min="0" max="100" step="5" style={{ width: "55px" }} placeholder="80" title="Opacity of the background" value={s().legend.fillAlpha ? Math.round(s().legend.fillAlpha! * 100) : ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.legend.fillAlpha = isFinite(v) && v > 0 ? Math.min(1, v / 100) : 0; }); }} /><span class="muted">% opaque</span></Show></span>
          </div>
          <p><button class="btn sm addentry" onClick={newEntry}>Add Entry…</button> <span class="muted">a line, a symbol, a box or a heading of your own</span></p>
          <Show when={legendRows().length} fallback={<p class="muted">The entries appear here once the graph shows a legend (tick Show above; some graphs need two data sets or more).</p>}>
            <table class="setfmt legentries"><thead><tr><th>Show</th><th>Entry as drawn</th><th>Its text</th><Show when={(s().legend.more ?? []).length}><th>Legend</th></Show><th>Order</th></tr></thead><tbody>
              <For each={legendRows()}>{(e, i) => <tr>
                <td><input type="checkbox" checked={e.show} onChange={ev => putEntries(legendRows().map((x, j) => (j === i() ? { ...x, show: ev.currentTarget.checked } : x)))} /></td>
                <td class="muted"><Show when={own(e.key)} fallback={entryLabel(e.key)}>{c => <span class="inline"><EntryPreview c={c()} /><button class="btn sm" onClick={() => entryDialog(c(), putCustom)}>Edit…</button><button class="btn sm" title="Remove this entry" onClick={() => dropCustom(c().id)}>×</button></span>}</Show></td>
                <td><Show when={own(e.key)} fallback={<input value={e.text} placeholder={entryLabel(e.key)} onChange={ev => putEntries(legendRows().map((x, j) => (j === i() ? { ...x, text: ev.currentTarget.value } : x)))} />}>{c => <input value={c().text} placeholder="Its text" onChange={ev => putCustom({ ...c(), text: ev.currentTarget.value })} />}</Show></td>
                <Show when={(s().legend.more ?? []).length}><td><Pick value={String(e.group ?? 0)} set={v => putEntries(legendRows().map((x, j) => (j === i() ? { ...x, group: +v } : x)))} options={legendNames()} /></td></Show>
                <td><button class="btn sm" title="Earlier in the legend" disabled={i() === 0} onClick={() => moveEntry(i(), -1)}>↑</button><button class="btn sm" title="Later in the legend" disabled={i() === legendRows().length - 1} onClick={() => moveEntry(i(), 1)}>↓</button></td>
              </tr>}</For>
            </tbody></table>
            <p class="muted">Its text replaces the entry's name in the legend only (empty: the name as drawn). New data sets join at the end. Drag a legend on the graph to place it.</p>
          </Show>
          {/* 0.4.83 (#96): more legends, each with its title, place, columns and frame */}
          <div class="form morelegends"><For each={s().legend.more ?? []}>{(m, i) => <>
            <label>{m.title || `Legend ${i() + 2}`}</label><span class="inline">
              <input class="moretitle" style={{ width: "140px" }} value={m.title} placeholder="Title" onChange={e => putMore(i(), b => { b.title = e.currentTarget.value; })} />
              <Pick value={m.loc} set={v => putMore(i(), b => { b.loc = v; })} options={[["best", "Best place"], ["upper left", "Top left"], ["upper right", "Top right"], ["lower left", "Bottom left"], ["lower right", "Bottom right"], ["outside", "Outside, right"], ["custom", "Custom place"]]} />
              <Show when={m.loc === "custom"}><input type="number" min="-50" max="150" style={{ width: "55px" }} title="From the left, % of the plot" value={m.x ?? 0} onChange={e => { const v = +e.currentTarget.value; putMore(i(), b => { b.x = isFinite(v) ? Math.min(150, Math.max(-50, v)) : 0; }); }} /><input type="number" min="-50" max="150" style={{ width: "55px" }} title="From the top, % of the plot" value={m.y ?? 0} onChange={e => { const v = +e.currentTarget.value; putMore(i(), b => { b.y = isFinite(v) ? Math.min(150, Math.max(-50, v)) : 0; }); }} /><span class="muted">%</span></Show>
              <span class="muted">columns</span><input type="number" min="1" max="6" style={{ width: "50px" }} value={m.cols || 1} onChange={e => { const v = Math.round(+e.currentTarget.value); putMore(i(), b => { b.cols = isFinite(v) ? Math.min(6, Math.max(1, v)) : 1; }); }} />
              <Check label="Frame" value={!!m.frame} set={v => putMore(i(), b => { b.frame = v; })} /><Show when={m.frame}><Check label="Rounded" value={!!m.round} set={v => putMore(i(), b => { b.round = v; })} /></Show>
              <button class="btn sm" title="Remove this legend (its entries go back to the main one)" onClick={() => dropMore(i())}>×</button></span>
          </>}</For></div>
          <p><button class="btn sm addlegend" disabled={(s().legend.more ?? []).length >= 5} onClick={addMore}>Add Another Legend</button> <span class="muted">then choose in the list which legend shows each entry</span></p>
        </Show>
        <Show when={tab() === "graph"}>
          <div class="form">
            {/* 0.4.14 (#56): the graph's name as its title (it follows a rename), and a subtitle; long titles wrap */}
            <label>Title</label><span class="inline"><input title={STYLE_HINT} value={s().titleFromName ? g().name : s().title} disabled={!!s().titleFromName} placeholder="No title" onChange={e => set(x => { x.title = e.currentTarget.value; })} /><Check label="Show" value={s().showTitle} set={v => set(x => { x.showTitle = v; })} />
              <Check label="Use the graph's name" value={!!s().titleFromName} set={v => set(x => { x.titleFromName = v; if (!v && !x.title) x.title = g().name; })} /></span>
            <label>Subtitle</label><input title={STYLE_HINT} value={s().subtitle ?? ""} placeholder="Optional, smaller, under the title" onChange={e => set(x => { x.subtitle = e.currentTarget.value; })} />
            <label>Size (mm)</label><span class="inline"><input type="number" min="10" max="1000" style={{ width: "80px" }} value={s().width} onChange={e => set(x => { x.width = +e.currentTarget.value; })} /><span class="muted">×</span>
              <input type="number" min="10" max="1000" style={{ width: "80px" }} value={s().height} onChange={e => set(x => { x.height = +e.currentTarget.value; })} />
              <Pick value="" set={v => { const z = SIZES.find(q => q[0] === v); if (z) set(x => { x.width = z[1]; x.height = z[2]; }); }} options={[["", "Journal sizes…"], ...SIZES.map(z => [z[0], z[0]] as [string, string])]} /></span>
            {/* 0.4.40: bar width and, on grouped graphs, the gap between groups (empty: as before) */}
            <Show when={bars()}><label>Bars</label><span class="inline"><span class="muted">width</span><input type="number" min="20" max="200" step="10" style={{ width: "70px" }} value={s().barWidth ?? ""} placeholder="100" onChange={e => set(x => { x.barWidth = num(e.currentTarget.value); })} /><span class="muted">% of normal</span>
              <Show when={["grouped", "contingency"].includes(t()?.kind ?? "")}><span class="muted">gap between groups</span><input type="number" min="0" max="80" step="5" style={{ width: "70px" }} value={s().groupGap ?? ""} placeholder="20" onChange={e => set(x => { x.groupGap = num(e.currentTarget.value); })} /><span class="muted">%</span></Show></span></Show>
            <label>Font</label><span class="inline"><Pick value={s().font} set={v => set(x => { x.font = v; })} options={FONTS} /><input type="number" min="5" max="36" step="0.5" style={{ width: "64px" }} value={s().fontSize} onChange={e => set(x => { x.fontSize = +e.currentTarget.value; })} /><span class="muted">pt</span>
              <Check label="Bold axis titles" value={s().boldTitles} set={v => set(x => { x.boldTitles = v; })} /></span>
            {/* 0.4.13 (#55): sizes of their own; empty = from the font size */}
            <label>Text sizes (pt)</label><span class="inline textsizes">
              <For each={[["titleSize", "title"], ["axisTitleSize", "axis titles"], ["tickSize", "numbers and group names"], ["legendSize", "legend"], ["sigSize", "stars and P values"]] as ["titleSize" | "axisTitleSize" | "tickSize" | "legendSize" | "sigSize", string][]}>{([k, l]) => <>
                <span class="muted">{l}</span><input type="number" min="0" max="96" step="0.5" style={{ width: "58px" }} placeholder="auto" title={`Size of the ${l} in points; empty follows the font size`} value={s()[k] || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x[k] = e.currentTarget.value.trim() === "" || !isFinite(v) ? 0 : Math.min(96, Math.max(0, v)); }); }} /></>}</For></span>
            <label>Axes</label><Pick value={s().style} set={v => set(x => { x.style = v; })} options={[["prism", "Open (left and bottom, ticks out)"], ["frame", "Framed box (ticks in)"]]} />
            {/* 0.4.59 (tester): the axis lines and the ticks; empty = automatic */}
            <label>Lines and ticks (pt)</label><span class="inline textsizes">
              <For each={[["axisWidth", "axis lines", "1"], ["tickLength", "tick length", "4"], ["tickWidth", "tick width", "1"], ["minorLength", "minor length", "2"], ["minorWidth", "minor width", "0.6"]] as ["axisWidth" | "tickLength" | "tickWidth" | "minorLength" | "minorWidth", string, string][]}>{([k, l, d]) => <>
                <span class="muted">{l}</span><input type="number" min="0" max="20" step="0.1" style={{ width: "58px" }} placeholder={d} title={`The ${l} in points; empty is automatic (${d})`} value={s()[k] || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x[k] = e.currentTarget.value.trim() === "" || !isFinite(v) ? 0 : Math.min(20, Math.max(0, v)); }); }} /></>}</For></span>
            {/* 0.4.73 (#81): gridlines (each axis turns them on in its own page) */}
            <label>Gridlines</label><span class="inline gridset">
              <span class="muted">width</span><input type="number" min="0" max="20" step="0.1" style={{ width: "58px" }} placeholder="0.6" value={s().gridWidth || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.gridWidth = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} />
              <span class="muted">colour</span><ColourBox title="Gridline colour" value={s().gridColor || ""} auto="#d9dde1" set={v => set(x => { x.gridColor = v; })} />
              <span class="muted">opacity</span><input type="number" min="0" max="100" step="5" style={{ width: "58px" }} placeholder="100" value={s().gridAlpha ? Math.round(s().gridAlpha! * 100) : ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.gridAlpha = isFinite(v) && v > 0 ? Math.min(100, v) / 100 : 0; }); }} /><span class="muted">%</span>
              <span class="muted">minor</span><input type="number" min="0" max="20" step="0.1" style={{ width: "58px" }} placeholder="off" title="Minor gridlines: a width above 0 turns them on, on every axis whose gridlines are on" value={s().minorGridWidth || ""} onChange={e => { const v = +e.currentTarget.value; set(x => { x.minorGridWidth = isFinite(v) ? Math.min(20, Math.max(0, v)) : 0; }); }} /></span>
            {/* 0.4.73 (#83): each side of the frame */}
            <label>Frame sides</label><div class="sides">
              <For each={[["top", "Top"], ["right", "Right"], ["bottom", "Bottom"], ["left", "Left"]] as ["top" | "right" | "bottom" | "left", string][]}>{([k, l]) => {
                const sd = () => s().sides?.[k] ?? {}, put = (f: "line" | "ticks" | "dir", v: string) => set(x => { x.sides = { ...(x.sides ?? {}), [k]: { ...(x.sides?.[k] ?? {}), [f]: v } }; });
                return <span class="inline"><b class="sidek">{l}</b>
                  <Pick value={sd().line ?? ""} set={v => put("line", v)} options={[["", "Line as the style"], ["on", "Line"], ["off", "No line"]]} />
                  <Pick value={sd().ticks ?? ""} set={v => put("ticks", v)} options={[["", "Ticks as the style"], ["on", "Ticks"], ["off", "No ticks"]]} />
                  <Pick value={sd().dir ?? ""} set={v => put("dir", v)} options={[["", "Direction as the style"], ["in", "In"], ["out", "Out"], ["inout", "Across"]]} /></span>;
              }}</For></div>
            {/* 0.4.61 (tester): heavy layers as pixels in vector files; a style file that wins */}
            <label>Vector files</label><Check label="Heat maps, surfaces and dense layers as pixels (at the export DPI): smaller files, sharp axes and text" value={!!s().rasterize} set={v => set(x => { x.rasterize = v; })} />
            <Show when={s().mplstyle}><label>Style file</label><span class="inline"><b>{s().mplstyleName || "Imported style"}</b><span class="muted">{s().styleWins ? "wins over the settings here" : "fills what you have not set yourself"}</span>
              <button class="btn sm" onClick={() => set(x => { x.mplstyle = ""; x.mplstyleName = ""; })}>Remove</button></span></Show>
            {/* 0.4.74 (#84): your own settings win over styles, unless the style should win */}
            <label>Styles</label><span class="inline stylerule"><Check label="The style wins over my settings" value={!!s().styleWins} set={v => set(x => { x.styleWins = v; })} />
              <Show when={!s().styleWins && (s().mine ?? []).length}><span class="muted" title={(s().mine ?? []).join(", ")}>{(s().mine ?? []).length} setting{(s().mine ?? []).length > 1 ? "s" : ""} of yours kept</span>
                <button class="btn sm" title="Let styles set them again" onClick={() => set(x => { x.mine = []; })}>Forget My Changes</button></Show></span>
            {/* 0.4.2 (#39): which of the table's analyses this graph shows (fitted curves, brackets and stars) */}
            <Show when={drawable().length}><label>Analyses</label><span class="stackr"><For each={drawable()}>{a => <span class="inline">
              <Check label={`Show ${a.name.split(" · ")[0]}`} value={s().overlays.includes(a.id)} set={v => act({ Overlay: { graph: g().id, analysis: a.id, on: v } })} />
              {/* 0.4.7 (#51): this graph's own brackets for the analysis; "As the analysis" follows its options */}
              <Show when={KINDS[a.kind]?.[2] === "brackets" && s().overlays.includes(a.id)}>
                <Pick value={s().bracketOpts?.[a.id]?.brackets ?? ""} set={v => bracket(a.id, "brackets", v)} options={[["", `As the analysis (${({ all: "every pair", none: "no brackets" } as Record<string, string>)[a.options?.brackets] ?? "significant pairs"})`], ["sig", "Significant pairs"], ["all", "Every pair"], ["letters", "Compact letters (a, b, ab)"], ["none", "No brackets"]]} />
                <Pick value={s().bracketOpts?.[a.id]?.ptext ?? ""} set={v => bracket(a.id, "ptext", v)} options={[["", `As the analysis (${a.options?.ptext === "p" ? "P values" : a.options?.ptext === "stars4" ? "stars to ****" : "stars"})`], ["stars", "Stars (to ***)"], ["stars4", "Stars (to ****)"], ["p", "P values"]]} />
              </Show></span>}</For>
              <span class="muted">Ticked analyses are drawn on this graph only; the others keep their own choice. Brackets can differ from graph to graph.</span></span></Show>
          </div>
        </Show>
      </div>
    </Dialog>
  );
};
