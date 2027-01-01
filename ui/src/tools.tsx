// Data tools (sort, find, exclude rows by a rule), the test chooser and statistics guide, graph
// styles, colour schemes and Copy Look, and exporting every graph or the whole project as a workbook.
import { For, Show, createSignal, createMemo } from "solid-js";
import { Graph, GraphSettings, Table, letter, num, spans, invoke, SetLook, LOOK_SET_KEYS, gridColumns, LOOK_KEYS } from "./api";
import { act, call, curTable, graph, opts, setOpts, setOut, toast, openDialog, closeDialog, P, setGoto, openMenu, open } from "./store";
import { Out } from "./api";
import { setG } from "./format";
import { matchSets, Match } from "./match";
import { analysisDialog } from "./results";
import { Dialog, Pick, Check } from "./ui";
import { tl, tx, t as t_ } from "./i18n";

const needT = () => { const t = curTable(); if (!t) toast("Open a data table first."); return t; };
const needG = () => { const g = graph(); if (!g) toast("Open a graph first."); return g; };
/** The grid columns of a table, as [column, name]. */
const columns = gridColumns;

// ---------- sort, find, exclude rows (A17) ----------
export const sortDialog = () => {
  const t = needT();
  if (!t) return;
  openDialog(() => {
    const [col, setCol] = createSignal(columns(t)[0][0]), [desc, setDesc] = createSignal(false);
    return (
      <Dialog title="Sort" okText="Sort" ok={() => act({ Sort: { table: t.id, col: +col(), desc: desc() } })}>
        <div class="form">
          <label>Sort the rows by</label><Pick value={col()} set={setCol} options={columns(t)} />
          <label>Order</label><Pick value={desc() ? "1" : ""} set={v => setDesc(!!v)} options={[["", "Smallest first"], ["1", "Largest first"]]} />
        </div>
        <p class="muted">Whole rows move together, with their row titles, excluded values and formatting. Empty cells go last. Undo (Ctrl+Z) puts them back.</p>
      </Dialog>
    );
  });
};

export const findDialog = () => {
  const t = needT();
  if (!t) return;
  openDialog(() => {
    const [q, setQ] = createSignal("");
    const hits = createMemo(() => {
      const s = q().trim().toLowerCase();
      if (!s) return [];
      const out: [number, number, string][] = [];
      t.cols.forEach((c, j) => c.forEach((v, r) => { const x = num(v); if (x && x.toLowerCase().includes(s) && out.length < 200) out.push([r, j, x]); }));
      t.rowTitles.forEach((x, r) => { if (x && x.toLowerCase().includes(s)) out.push([r, -1, x]); });
      return out;
    });
    const name = (j: number) => (j < 0 ? "Row title" : columns(t).find(c => c[0] === String(j))?.[1] ?? `Column ${j}`);
    return (
      <Dialog title="Find" cancel="Close">
        <input class="find" placeholder="A value or part of one, e.g. 0.35" value={q()} onInput={e => setQ(e.currentTarget.value)} ref={el => setTimeout(() => el.focus())} />
        <div class="findlist"><For each={hits()} fallback={<p class="muted">{q() ? "Not found." : "Type to search the table."}</p>}>{([r, j, x]) =>
          <button onClick={() => { setGoto([r, j]); closeDialog(); }}><b>Row {r + 1}</b><span>{name(j)}</span><span class="r">{x}</span></button>}</For></div>
      </Dialog>
    );
  });
};

export const excludeRows = () => {
  const t = needT();
  if (!t) return;
  openDialog(() => {
    const [col, setCol] = createSignal(columns(t)[0][0]), [rule, setRule] = createSignal("lt"), [a, setA] = createSignal(""), [b, setB] = createSignal("");
    const rows = () => {
      const c = t.cols[+col()] ?? [], x = +a(), y = +b();
      if (a() === "" || isNaN(x)) return [];
      return c.map((v, r) => [v, r] as [number | null, number]).filter(([v]) => v !== null && (rule() === "lt" ? v! < x : rule() === "gt" ? v! > x : rule() === "eq" ? v === x : rule() === "out" ? v! < x || v! > y : v! >= x && v! <= y)).map(([, r]) => r);
    };
    const ok = () => {
      const rs = rows();
      if (!rs.length) { toast("No rows match."); return false; }
      const cells = rs.flatMap(r => t.cols.map((_, j) => [r, j] as [number, number]).filter(([, j]) => j > 0 && t.cols[j][r] !== null));
      return act({ Exclude: { table: t.id, cells, on: true } }).then(done => { if (done) toast(`${rs.length} row${rs.length > 1 ? "s" : ""} excluded. Select them and press Ctrl+E to include them again.`, true); return done; });
    };
    return (
      <Dialog title="Exclude Rows" okText="Exclude" ok={ok}>
        <div class="form">
          <label>Where</label><Pick value={col()} set={setCol} options={columns(t)} />
          <label>is</label><span class="inline"><Pick value={rule()} set={setRule} options={[["lt", "less than"], ["gt", "greater than"], ["eq", "equal to"], ["in", "between"], ["out", "outside"]]} />
            <input type="number" style={{ width: "100px" }} value={a()} onInput={e => setA(e.currentTarget.value)} /><Show when={rule() === "in" || rule() === "out"}><span class="muted">and</span><input type="number" style={{ width: "100px" }} value={b()} onInput={e => setB(e.currentTarget.value)} /></Show></span>
        </div>
        <p class="muted">{rows().length} row{rows().length === 1 ? "" : "s"} match. Their values stay in the table (blue italics) but graphs and analyses leave them out.</p>
      </Dialog>
    );
  });
};

// ---------- test chooser (C4) ----------
type Q = { q: string; a: [string, string][] };
const QUESTIONS: Record<string, Q> = {
  goal: { q: "What do you want to know?", a: [["compare", "Whether groups differ (control vs treated, alloy A vs B…)"], ["relate", "Whether two measurements move together"], ["fit", "A line or curve through X–Y data"], ["describe", "How the values are spread"], ["materials", "Material properties (modulus, strength, activation energy)"], ["plan", "How many samples I need"]] },
  groups: { q: "How many groups?", a: [["2", "Two"], ["3", "Three or more"]] },
  paired: { q: "Are the groups matched?", a: [["no", "No: different items in each group"], ["yes", "Yes: the same items measured each time (before/after, row by row)"]] },
  normal: { q: "Are the values roughly normally distributed?", a: [["yes", "Yes, or n ≥ 15 per group (the usual case)"], ["no", "No: skewed, ranked or with outliers"]] },
  fit: { q: "What shape?", a: [["line", "A straight line"], ["curve", "A curve (exponential, sigmoid, peak…)"], ["std", "A standard curve to read unknowns from"]] },
  describe: { q: "What do you need?", a: [["stats", "Mean, SD, CI, median…"], ["normal", "Whether they are normally distributed"], ["hist", "A histogram"], ["out", "Values that do not belong"]] },
  materials: { q: "Which test?", a: [["tensile", "A tensile test (stress–strain)"], ["weibull", "Strengths of brittle specimens (Weibull)"], ["arrhenius", "Rates at several temperatures (Arrhenius)"]] },
};
const pick = (a: Record<string, string>): [string, Record<string, any>, string] | null => {
  const g = a.goal;
  if (g === "compare") {
    if (!a.groups || !a.paired || !a.normal) return null;
    const two = a.groups === "2", pair = a.paired === "yes", norm = a.normal === "yes";
    if (two) return norm ? ["ttest", { test: pair ? "paired" : "unpaired", welch: true }, pair ? "Paired t-test" : "Unpaired t-test with Welch's correction"] : ["nonparam", { test: pair ? "wilcoxon" : "mw" }, pair ? "Wilcoxon matched-pairs test" : "Mann-Whitney test"];
    return norm ? ["anova", { anova: pair ? "rm" : "ordinary", posthoc: "tukey" }, pair ? "Repeated measures one-way ANOVA" : "One-way ANOVA with Tukey's multiple comparisons"] : ["nonparam", { test: pair ? "friedman" : "kw" }, pair ? "Friedman test" : "Kruskal-Wallis test with Dunn's multiple comparisons"];
  }
  if (g === "relate") return ["correlation", {}, "Correlation (Pearson, Spearman and Kendall)"];
  if (g === "plan") return ["power", {}, "Power and sample size"];
  if (g === "fit") return !a.fit ? null : a.fit === "line" ? ["linear", {}, "Linear regression"] : a.fit === "curve" ? ["fit", {}, "Nonlinear curve fit"] : ["linear", { unknowns: "" }, "Linear regression with unknowns read off the line"];
  if (g === "describe") return !a.describe ? null : ({ stats: ["describe", {}, "Descriptive statistics"], normal: ["normality", {}, "Normality tests"], hist: ["frequency", {}, "Frequency distribution"], out: ["outliers", {}, "Outliers (Grubbs)"] } as Record<string, [string, Record<string, any>, string]>)[a.describe];
  if (g === "materials") return !a.materials ? null : ({ tensile: ["tensile", {}, "Tensile test analysis"], weibull: ["weibull", {}, "Weibull analysis"], arrhenius: ["arrhenius", {}, "Arrhenius analysis"] } as Record<string, [string, Record<string, any>, string]>)[a.materials];
  return null;
};
export const testChooser = () => openDialog(() => {
  const [a, setA] = createSignal<Record<string, string>>({});
  const order = () => { const g = a().goal; return ["goal", ...(g === "compare" ? ["groups", "paired", "normal"] : g === "fit" ? ["fit"] : g === "describe" ? ["describe"] : g === "materials" ? ["materials"] : [])]; };
  const res = () => pick(a());
  const go = () => { const r = res(); if (!r) return false; closeDialog(); setTimeout(() => analysisDialog(r[0], curTable(), undefined, r[1])); };
  return (
    <Dialog title="Test Chooser" wide okText="Open this analysis" ok={go}>
      <div class="chooser"><For each={order()}>{k => <div class="cq"><b>{QUESTIONS[k].q}</b><div class="stackr">{QUESTIONS[k].a.map(([v, l]) =>
        <label class="chk"><input type="radio" name={k} checked={a()[k] === v} onChange={() => setA(k === "goal" ? { goal: v } : { ...a(), [k]: v })} />{l}</label>)}</div></div>}</For></div>
      <div class="cans"><Show when={res()} fallback={<p class="muted">Answer the questions to see the analysis.</p>}>{r => <p>Use <b>{r()[2]}</b>. {r()[0] === "nonparam" || r()[0] === "ttest" || r()[0] === "anova" ? "Put each group in a column of a column table (New Table › Column)." : ""}</p>}</Show>
        <p class="muted small">Help › Statistics Guide explains each test and what its answer means.</p></div>
    </Dialog>
  );
});

// ---------- statistics guide (J3) ----------
const GUIDE: [string, string[]][] = [
  ["Which test when", ["Two groups of different items: unpaired t-test (with Welch's correction); if the values are skewed or ranked, Mann-Whitney.", "The same items measured twice: paired t-test, or Wilcoxon.", "Three or more groups: one-way ANOVA, then Tukey's test to see which pairs differ (Dunnett's to compare each with a control); Kruskal-Wallis with Dunn's test if not normal.", "Two measurements that move together: correlation. One that depends on the other: regression.", "Help › Test Chooser asks a few questions and opens the right analysis."]],
  ["P values", ["P is the chance of a difference at least this large if there were really no difference. It is not the chance that the result is wrong, nor a measure of how big or important the effect is.", "P < 0.05 is a convention, not a law. Report the exact P and the effect with its confidence interval.", "With many comparisons, some P values fall below 0.05 by chance: use multiplicity-adjusted P values (Tukey, Holm-Šidák) after ANOVA."]],
  ["Confidence intervals", ["A 95% CI is the range of values for the true effect that are compatible with the data. Narrow means precise.", "If the CI of a difference excludes zero, P < 0.05 for that difference. The CI tells you more: how big the effect could be."]],
  ["SD or SEM?", ["SD shows how much the values vary; use it to describe the data.", "SEM (SD/√n) shows how precisely the mean is known and shrinks with more samples; use a 95% CI instead to show precision.", "Always say which one your error bars show."]],
  ["Regression and fits", ["R² says how much of the variation the line explains; it does not say the model is right. Look at the residuals: they should scatter randomly (the runs test checks this).", "Fit only the range where the model holds, such as the elastic part of a stress–strain curve.", "Compare models with the F test or AICc (Curve Fit › Compare with), not by R² alone."]],
  ["Materials testing", ["Report the modulus, yield and UTS as mean ± SD of specimens, with the number of specimens.", "Weibull modulus m describes scatter in strength: higher m means more reliable. Standards ask for about 30 specimens.", "Activation energies come from ln(k) against 1/T with T in kelvin; check the Arrhenius plot is straight."]],
  ["Common mistakes", ["Treating repeated readings of one specimen as independent replicates (pseudo-replication).", "Running many t-tests instead of one ANOVA with multiple comparisons.", "Deleting outliers without a reason: exclude them (they stay in the table), and say so.", "Concluding 'no difference' from P > 0.05 with few samples: check the power (Analyze › Power)."]],
];
export const statsGuide = () => openDialog(() => (
  <Dialog title="Statistics Guide" wide>
    <div class="guide"><For each={GUIDE}>{([h, ps]) => <><h4>{h}</h4><ul><For each={ps}>{p => <li>{p}</li>}</For></ul></>}</For></div>
  </Dialog>
));

// ---------- graph styles (D13), colour schemes (D16), copy look (D14) ----------
type Look = Partial<GraphSettings> & { xa?: Partial<GraphSettings["x"]>; ya?: Partial<GraphSettings["y"]> };
export const STYLES: [string, Look][] = [
  ["Open axes", { font: "Arial", fontSize: 10, style: "prism", boldTitles: true, palette: "okabe", cap: 3, xa: { minor: false, grid: false }, ya: { minor: false, grid: false } }],
  ["Framed box", { font: "Arial", fontSize: 10, style: "frame", boldTitles: false, palette: "bright", cap: 3, xa: { minor: true }, ya: { minor: true } }],
  ["Nature (89 mm)", { font: "Arial", fontSize: 7, width: 89, height: 66, style: "prism", boldTitles: false, palette: "okabe", cap: 2 }],
  ["Science (57 mm)", { font: "Helvetica", fontSize: 7, width: 57, height: 45, style: "prism", boldTitles: false, palette: "okabe", cap: 2 }],
  ["ACS (82.5 mm)", { font: "Arial", fontSize: 8, width: 82.5, height: 62, style: "frame", boldTitles: false, palette: "okabe", cap: 2 }],
  ["IEEE (88.9 mm)", { font: "Times New Roman", fontSize: 8, width: 88.9, height: 66, style: "frame", boldTitles: false, palette: "grey", cap: 2 }],
  ["Presentation", { font: "Arial", fontSize: 18, width: 240, height: 135, style: "prism", boldTitles: true, palette: "tableau", cap: 6 }],
  ["Greyscale", { palette: "grey" }],
];
export const applyStyle = (g: Graph, l: Look) => setG(g, s => {
  // 0.4.74 (#84): your own settings stay unless the graph lets the style win (then they are the style's again)
  const own = new Set(s.styleWins ? [] : s.mine ?? []);
  const { xa: xa0, ya: ya0, ...rest0 } = l;
  const rest = Object.fromEntries(Object.entries(rest0).filter(([k]) => !own.has(k)));
  const xa = Object.fromEntries(Object.entries(xa0 ?? {}).filter(([k]) => !own.has(`x.${k}`))), ya = Object.fromEntries(Object.entries(ya0 ?? {}).filter(([k]) => !own.has(`y.${k}`)));
  // 0.4.9 (#46): a style's look for all data sets replaces what each data set had for those settings
  const keys = Object.entries(l.setLook ?? {}).filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k]) => k);
  const sets = keys.length ? s.sets.map(v => ({ ...v, ...Object.fromEntries(keys.map(k => [k, k === "errColor" ? "" : null])) })) : s.sets;
  // 0.4.61: a style file belongs to the style that brought it; any other style takes it away
  return { ...s, ...rest, mplstyle: l.mplstyle ?? "", mplstyleName: l.mplstyleName ?? "", sets, setLook: { ...(s.setLook ?? {}), ...(l.setLook ?? {}) }, x: { ...s.x, ...xa }, y: { ...s.y, ...ya },
    mine: s.styleWins ? [] : s.mine ?? [] };
}, true);
/** 0.4.9 (#46): the data sets' look worth keeping in a style: the graph's own look for all data sets, and any value
 *  every data set shares (error-bar colour, strengths, symbols filled). */
const lookOf = (s: GraphSettings): SetLook => {
  const out: Record<string, unknown> = { ...(s.setLook ?? {}) };
  const shown = s.sets.filter(v => v?.show !== false);
  for (const k of LOOK_SET_KEYS) {
    const vals = shown.map(v => (v as unknown as Record<string, unknown>)[k]);
    if (vals.length && vals.every(v => v !== undefined && v !== null && v !== "" && v === vals[0])) out[k] = vals[0];
  }
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v !== undefined && v !== null && v !== "")) as SetLook;
};
export const saveStyle = () => {
  const g = needG();
  if (!g) return;
  const name = prompt("Name of the style", "My style")?.trim();
  if (!name) return;
  const s = g.settings, look: Look = { ...Object.fromEntries(LOOK_KEYS.map(k => [k, s[k]])), setLook: lookOf(s), xa: { minor: s.x.minor, grid: s.x.grid }, ya: { minor: s.y.minor, grid: s.y.grid } };
  // 0.4.9: saving again under the name chosen for new graphs updates what new graphs get
  const o = { ...opts(), styles: { ...(opts().styles ?? {}), [name]: look }, ...(opts().newStyle === name ? { newLook: look as Record<string, unknown> } : {}) };
  setOpts(o);
  invoke("set_options", { opts: o }).then(() => toast(`Style “${name}” saved. It is in Graph › Styles.`, true)).catch(e => toast(String(e)));
};
/** 0.4.61 (tester): a .mplstyle file becomes a saved style (Graph › Styles) and is given to the open graph; it wins
 *  over the graph's own settings (the engine reads it as matplotlib does and leaves out what would break drawing). */
export const importStyle = () => {
  const inp = document.createElement("input");
  inp.type = "file"; inp.accept = ".mplstyle,.txt,.rc";
  inp.onchange = async () => {
    const f = inp.files?.[0];
    if (!f) return;
    if (f.size > 65536) return toast("This style file is larger than 64 KB.");
    const text = await f.text(), name = prompt("Name of the style", f.name.replace(/\.[^.]*$/, ""))?.trim();
    if (!name) return;
    const look: Look = { mplstyle: text, mplstyleName: name };
    const o = { ...opts(), styles: { ...(opts().styles ?? {}), [name]: look } };
    setOpts(o);
    await invoke("set_options", { opts: o }).catch(e => toast(String(e)));
    const g = graph();
    if (g) applyStyle(g, look);
    toast(`Style “${name}” imported${g ? " and given to this graph" : ""}. It is in Graph › Styles.`, true);
  };
  inp.click();
};
export const styleMenu = () => {
  const g = graph();
  const saved = Object.entries(opts().styles ?? {}) as [string, Look][];
  return [...STYLES, ...saved].map(([l, v]) => ({ label: l, run: () => g ? applyStyle(g, v) : toast("Open a graph first.") }) as const)
    .concat([{ label: "Save This Graph's Style…", run: saveStyle } as any, { label: "Import .mplstyle File…", run: importStyle } as any, ...(saved.length ? [{ label: "Delete Saved Styles", run: () => { const o = { ...opts(), styles: {}, ...(opts().newStyle && !STYLES.some(x => x[0] === opts().newStyle) ? { newStyle: "", newLook: {} } : {}) }; setOpts(o); invoke("set_options", { opts: o }); } } as any] : [])]);
};

/** Colour schemes: key, name, colours, and whether colour-blind readers can tell the colours apart (checked with
 * the simulation below and CIEDE2000: the closest pair stays clearly apart for all three kinds of colour-blindness). */
export const PALETTES: [string, string, string[], boolean][] = [
  ["okabe", "Okabe-Ito", ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"], true],
  ["bright", "Bright (Tol)", ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"], true],
  ["muted", "Muted (Tol)", ["#332288", "#88CCEE", "#44AA99", "#117733", "#999933", "#DDCC77", "#CC6677", "#882255"], true],
  ["tableau", "Classic", ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#FF9DA7"], false],
  ["dark", "Dark (ColorBrewer)", ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02", "#A6761D", "#666666"], false],
  ["pastel", "Paired pastel", ["#A6CEE3", "#B2DF8A", "#FB9A99", "#FDBF6F", "#CAB2D6", "#FFFF99", "#1F78B4", "#33A02C"], false],
  ["viridis", "Viridis (ordered)", ["#440154", "#414487", "#2A788E", "#22A884", "#7AD151", "#FDE725"], false],
  ["cividis", "Cividis (ordered)", ["#00224E", "#35456C", "#666970", "#948E77", "#C8B866", "#FEE838"], true],
  ["magma", "Magma (ordered)", ["#000004", "#3B0F70", "#8C2981", "#DE4968", "#FE9F6D", "#FCFDBF"], false],
  ["grey", "Greyscale", ["#000000", "#333333", "#555555", "#777777", "#999999"], false],
];
/** 0.4.60 (tester): the colour maps (heat maps, contours, surfaces, colour bars), as the engine's `graph.CMAPS`. */
export const COLOUR_MAPS: [string, string][] = [["viridis", "Viridis"], ["cividis", "Cividis (colour-blind safe)"], ["magma", "Magma"], ["plasma", "Plasma"], ["inferno", "Inferno"], ["turbo", "Turbo (rainbow)"],
  ["grey", "Greys"], ["coolwarm", "Cool–warm (diverging)"], ["rdbu", "Red–blue (diverging)"], ["spectral", "Spectral (diverging)"], ["ylgnbu", "Yellow–green–blue"], ["terrain", "Terrain"]];
/** Ordered schemes are spread over the data sets by the engine. */
export const ORDERED = COLOUR_MAPS.map(m => m[0]);
/** A scheme's name for lists, with its colour-blind-safe label. */
export const paletteName = (p: (typeof PALETTES)[number]) => p[3] ? `${p[1]} · colour-blind safe` : p[1];
/** Simulated colour-vision deficiency (Machado 2009, full severity, applied in linear RGB). */
const CVD: Record<string, number[]> = {
  deutan: [0.367, 0.861, -0.228, 0.280, 0.673, 0.047, -0.012, 0.043, 0.969], protan: [0.152, 1.053, -0.205, 0.115, 0.786, 0.099, -0.004, -0.048, 1.052], tritan: [1.256, -0.077, -0.179, -0.078, 0.931, 0.148, 0.005, 0.691, 0.304],
};
const simulate = (hex: string, m: number[]) => {
  const lin = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4), gam = (v: number) => Math.round(255 * Math.min(1, Math.max(0, v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055)));
  const [r, g, b] = [1, 3, 5].map(i => lin(parseInt(hex.slice(i, i + 2), 16) / 255));
  return `rgb(${gam(m[0] * r + m[1] * g + m[2] * b)},${gam(m[3] * r + m[4] * g + m[5] * b)},${gam(m[6] * r + m[7] * g + m[8] * b)})`;
};
export const paletteDialog = () => {
  const g = needG();
  if (!g) return;
  openDialog(() => {
    const cur = () => P().graphs.find(x => x.id === g.id)?.settings.palette || "okabe";
    const [own, setOwn] = createSignal(cur().includes("#") ? cur() : "#0E8C7F, #F2B233, #C0392B, #3A4655");
    const cols = (p: string) => PALETTES.find(x => x[0] === p)?.[2] ?? p.split(",").map(c => c.trim()).filter(c => /^#[0-9a-fA-F]{6}$/.test(c));
    const Sw = (p: { c: string[]; m?: number[] }) => <span class="swatches">{p.c.map(c => <i style={{ background: p.m ? simulate(c, p.m) : c }} />)}</span>;
    return (
      <Dialog title="Colour Schemes" side cancel="Close" help="palette">
        <table class="tbl paltbl"><thead><tr><th>Scheme</th><th>Colours</th><th title="How people with red-blindness (protanopia) see the colours">Red-blind</th><th title="How people with green-blindness (deuteranopia) see the colours">Green-blind</th><th title="How people with blue-blindness (tritanopia) see the colours">Blue-blind</th></tr></thead><tbody>
          <For each={PALETTES}>{([k, l, c, safe]) => <tr classList={{ on: cur() === k }} onClick={() => setG(g, s => ({ ...s, palette: k, sets: s.sets.map(x => ({ ...x, color: "" })) }))}><td>{l}{safe && <span class="cbsafe" title="Colour-blind readers can tell these colours apart">colour-blind safe</span>}</td><td><Sw c={c} /></td><td><Sw c={c} m={CVD.protan} /></td><td><Sw c={c} m={CVD.deutan} /></td><td><Sw c={c} m={CVD.tritan} /></td></tr>}</For>
          <tr classList={{ on: cur().includes("#") }}><td><input class="mono" value={own()} onInput={e => setOwn(e.currentTarget.value)} /></td><td><Sw c={cols(own())} /></td><td><Sw c={cols(own())} m={CVD.protan} /></td><td><Sw c={cols(own())} m={CVD.deutan} /></td><td><Sw c={cols(own())} m={CVD.tritan} /></td></tr>
        </tbody></table>
        <p><button class="btn sm" disabled={!cols(own()).length} onClick={() => setG(g, s => ({ ...s, palette: cols(own()).join(", "), sets: s.sets.map(x => ({ ...x, color: "" })) }))}>Use my colours</button> <span class="muted">Type your own colours (#hex, separated by commas) in the last row.</span></p>
        <p class="muted">Click a scheme to use it on “{g.name}”; colours set by hand for single data sets are reset. The three columns on the right show how people with colour-blindness see the colours: pick a scheme whose colours stay apart.</p>
      </Dialog>
    );
  });
};

export const copyLook = () => {
  const g = needG();
  if (!g) return;
  const others = P().graphs.filter(x => x.id !== g.id);
  if (!others.length) return toast("There is no other graph to copy the look to.");
  openDialog(() => {
    const [to, setTo] = createSignal<number[]>(others.map(x => x.id));
    return (
      <Dialog title={`Copy Look of “${g.name}”`} okText="Apply" ok={() => act({ CopyLook: { from: g.id, to: to() } }).then(ok => { if (ok) toast(`Look copied to ${to().length} graph${to().length > 1 ? "s" : ""}.`, true); return ok; })}>
        <div class="stackr"><For each={others}>{x => <Check label={x.name} value={to().includes(x.id)} set={v => setTo(v ? [...to(), x.id] : to().filter(i => i !== x.id))} />}</For></div>
        <p class="muted">Copies fonts, sizes, axis style, colours, symbols and error bars. Each graph keeps its own title, axis titles and ranges and fitted curves.</p>
      </Dialog>
    );
  });
};

// ---------- export every graph (G4), workbook (G6) ----------
export const exportAll = () => {
  if (!P().graphs.length) return toast("This project has no graphs.");
  openDialog(() => {
    const [fmt, setFmt] = createSignal("png"), [dpi, setDpi] = createSignal(String(opts().dpi));
    return (
      <Dialog title="Export All Graphs" okText="Choose a folder…" ok={async () => { const r = await call<string | null>("export_all", { fmt: fmt(), dpi: +dpi() }); if (r) toast(r, true); }}>
        <div class="form">
          <label>Format</label><Pick value={fmt()} set={setFmt} options={[["png", "PNG picture"], ["tiff", "TIFF picture (journals)"], ["svg", "SVG vector"], ["pdf", "PDF vector"], ["eps", "EPS vector"]]} />
          <Show when={fmt() === "png" || fmt() === "tiff"}><label>Resolution</label><Pick value={dpi()} set={setDpi} options={[["150", "150 dpi"], ["300", "300 dpi"], ["600", "600 dpi"], ["1200", "1200 dpi"]]} /></Show>
        </div>
        <p class="muted">Each of the {P().graphs.length} graphs is saved under its own name, at its own size.</p>
      </Dialog>
    );
  });
};
export const exportWorkbook = async () => { const p = await call<string | null>("export_workbook"); if (p) toast(`Saved ${p}`, true); };
/** Tools › Slides (one graph per slide) or Document (graphs, results and methods) (G5). */
export const exportReport = async (kind: "slides" | "word") => { toast(kind === "slides" ? "Making the slides…" : "Writing the document…", true); const p = await call<string | null>("export_report", { kind }); if (p) toast(`Saved ${p}`, true); };

/** Graph › Significance: brackets come from a t-test (two groups) or a one-way ANOVA. */
export const significance = (e?: MouseEvent) => {
  const t = curTable();
  if (!t) return toast("Open a column graph first.");
  if (t.kind === "grouped") return analysisDialog("twoway", t, undefined, {});
  if (t.kind === "nested") return analysisDialog("nested", t, undefined, {});
  if (t.kind === "parts") return toast("Pie charts have no significance brackets; Analyze › Fractions gives each part with its 95% CI.");
  if (t.kind === "contingency") return toast("Contingency tables test counts: Analyze › Contingency.");
  if (t.kind !== "column") return toast("Significance brackets go on column and grouped graphs. Make a column table (New Table › Column) for groups.");
  // Only the groups that hold values (a new column table starts with three); pick the test.
  const full = t.sets.map((_, k) => k).filter(k => { const [c0, w] = spans(t)[k]; return t.cols.slice(c0, c0 + w).some(c => c.some(v => v !== null)); });
  const sets = full.length === t.sets.length ? [] : full;
  const items: [string, string, Record<string, any>][] = [["t-test (two groups)", "ttest", {}], ["One-way ANOVA (three or more groups)", "anova", { posthoc: "tukey" }],
    [`Nonparametric (${full.length > 2 ? "Kruskal-Wallis" : "Mann-Whitney"})`, "nonparam", { test: full.length > 2 ? "kw" : "mw" }]];
  if (full.length < 2) return toast("Enter values in at least two groups first.");
  const order = full.length === 2 ? items : [items[1], items[0], items[2]];
  openMenu(e ?? { x: 400, y: 160 }, order.map(([l, kind, pre]) => ({ label: l, run: () => analysisDialog(kind, t, undefined, pre, kind === "ttest" ? full.slice(0, 2) : sets) })));
};


/** What a template does to each target table: each analysis found (by name) or skipped (why). */
export type Plan = { table: Table; rows: { analysis: string; m: Match }[] };
export const planFor = (src: Table, targets: Table[]): Plan[] => {
  const as = P().analyses.filter(a => a.table === src.id);
  return targets.map(t => ({ table: t, rows: as.map(a => ({ analysis: a.name.split(" · ")[0], m: matchSets(src, t, a.sets) })) }));
};
/** Tools › Analysis Template (H3): the analyses (and the graph's look) of one table, repeated on others; 0.5.3 (A31):
 * each analysis's data sets are found by name in each table, and one that cannot be found is skipped, with the reason. */
const repeat = (src: Table, targets: Table[], look: boolean) => {
  const p = P(), as = p.analyses.filter(a => a.table === src.id), g0 = p.graphs.find(g => g.table === src.id);
  const ops: object[] = targets.flatMap(t => as.flatMap(a => { const m = matchSets(src, t, a.sets); return m.ok ? [{ AddAnalysis: { analysis: { ...a, id: 0, table: t.id, sets: m.sets, name: `${a.name.split(" · ")[0]} · ${t.name}` }, overlay: !!g0?.settings.overlays.includes(a.id) } }] : []; }));
  const to = p.graphs.filter(g => targets.some(t => t.id === g.table)).map(g => g.id);
  if (look && g0 && to.length) ops.push({ CopyLook: { from: g0.id, to } });
  return ops.length ? act({ Batch: ops }) : Promise.resolve(false);
};
/** 0.5.3: the plan as a table: one row per table and analysis, found or skipped and why. */
const PlanTable = (p: { plans: Plan[] }) => <table class="tbl planned"><thead><tr><th>Table</th><th>Analysis</th><th>Data sets</th></tr></thead><tbody>
  <For each={p.plans.flatMap(pl => pl.rows.map(r => ({ t: pl.table.name, ...r })))}>{r => <tr classList={{ bad: !r.m.ok }}><td>{r.t}</td><td>{r.analysis}</td><td>{r.m.ok ? "✓ " : "✗ skipped: "}{r.m.note}</td></tr>}</For>
</tbody></table>;
export const templateDialog = () => {
  const p = P(), srcs = p.tables.filter(t => p.analyses.some(a => a.table === t.id));
  if (!srcs.length) return toast("First analyse one table: its analyses become the template for the others.");
  openDialog(() => {
    const [src, setSrc] = createSignal(curTable() && srcs.some(t => t.id === curTable()!.id) ? curTable()!.id : srcs[0].id);
    const [to, setTo] = createSignal<number[]>([]), [look, setLook] = createSignal(true);
    const others = () => P().tables.filter(t => t.id !== src());
    const s = () => P().tables.find(t => t.id === src())!;
    return (
      <Dialog title="Analysis Template" help="automate" okText="Apply" ok={() => !to().length ? (toast("Tick the tables to analyse."), false) : repeat(s(), others().filter(t => to().includes(t.id)), look()).then(ok => { if (ok) toast(`Analyses repeated on ${to().length} table${to().length > 1 ? "s" : ""}: see Results.`, true); return ok; })}>
        <div class="form">
          <label>Template</label><Pick value={String(src())} set={v => { setSrc(+v); setTo([]); }} options={srcs.map(t => [String(t.id), `${t.name} (${P().analyses.filter(a => a.table === t.id).length} analyses)`] as [string, string])} />
          <label>Apply to</label><span class="stackr"><For each={others()}>{t => <Check label={`${t.name}${t.kind !== s().kind ? ` (a ${t.kind} table)` : ""}`} value={to().includes(t.id)} set={v => setTo(v ? [...to(), t.id] : to().filter(x => x !== t.id))} />}</For></span>
          <label>Graphs</label><Check label="Give their graphs the template graph's look" value={look()} set={setLook} />
        </div>
        <p class="muted">Each ticked table gets the same analyses with the same options ({P().analyses.filter(a => a.table === src()).map(a => a.name.split(" · ")[0]).join(", ")}), linked to its own data. Data sets are found by name (case, spaces and units in brackets do not matter), so their order may differ; an analysis whose data sets a table lacks is skipped.</p>
        <Show when={to().length}><PlanTable plans={planFor(s(), others().filter(t => to().includes(t.id)))} /></Show>
      </Dialog>
    );
  });
};

/** Tools › Batch Process (H4): many files become tables with the template's analyses, then a summary. */
export const batchProcess = () => {
  const p = P(), srcs = p.tables.filter(t => p.analyses.some(a => a.table === t.id));
  if (!srcs.length) return toast("First analyse one table the way you want every file analysed: it becomes the template.");
  openDialog(() => {
    const [src, setSrc] = createSignal(curTable() && srcs.some(t => t.id === curTable()!.id) ? curTable()!.id : srcs[0].id), [all, setAll] = createSignal(false);
    const go = async () => {
      const before = new Set(P().tables.map(t => t.id)), s = P().tables.find(t => t.id === src())!;
      // 0.5.3 (A31): X is found by the template's X title, data sets by name; every sheet can be a run
      const o = await call<any>("import_files", { separate: true, xName: s.kind === "xy" ? s.xTitle ?? "" : "", sheets: all() ? "all" : "first" });
      if (!o) return false;
      setOut(o);
      const fresh = P().tables.filter(t => !before.has(t.id)), plans = planFor(s, fresh);
      if (!fresh.length) return false;
      await repeat(s, fresh, true);
      const made = P().analyses.filter(a => fresh.some(t => t.id === a.table));
      const rows: [string, string, string, string][] = [];
      for (const pl of plans) for (const r of pl.rows) {
        const a = made.find(x => x.table === pl.table.id && x.name.split(" · ")[0] === r.analysis);
        const res = a ? await call<{ answer: string; checks?: [boolean | null, string][] }>("result", { id: a.id }) : null;
        rows.push([pl.table.name, r.analysis, !r.m.ok ? "skipped" : res?.checks?.some(c => c[0] === false) ? "done, with warnings" : "done", !r.m.ok ? r.m.note : res?.answer ?? "—"]);
      }
      const notes: string[] = o.notes ?? [];
      openDialog(() => (
        <Dialog title={`Batch · ${fresh.length} runs`} help="automate" wide cancel="Close" extra={<button class="btn" onClick={() => call("copy_text", { text: rows.map(r => r.join("\t")).join("\n") }).then(() => toast("Copied.", true))}>Copy</button>}>
          <table class="tbl batchres"><thead><tr><th>Run</th><th>Analysis</th><th>Status</th><th>Answer or reason</th></tr></thead><tbody><For each={rows}>{r => <tr classList={{ bad: r[2] === "skipped" }}><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td></tr>}</For></tbody></table>
          <Show when={notes.length}><p class="muted">Files:</p><ul class="importnotes"><For each={notes}>{n => <li>{n}</li>}</For></ul></Show>
        </Dialog>
      ));
      return true;
    };
    return (
      <Dialog title="Batch Process" help="automate" okText="Choose Files…" ok={go}>
        <div class="form"><label>Analyse like</label><Pick value={String(src())} set={v => setSrc(+v)} options={srcs.map(t => [String(t.id), `${t.name} (${P().analyses.filter(a => a.table === t.id).map(a => a.name.split(" · ")[0]).join(", ")})`] as [string, string])} /></div>
        <div class="form"><label>Workbooks</label><Check label="Every sheet with numbers is a run (otherwise the first)" value={all()} set={setAll} /></div>
        <p class="muted">Choose the files next: each becomes a table, gets these analyses and a graph with the same look, and every run's status and answer are listed at the end. X is the column with the template's X title wherever it is (else the first), and each analysis's data sets are found by name, so files may order their columns differently; a run that lacks a data set is skipped, with the reason.</p>
      </Dialog>
    );
  });
};

/** Tools › Notebook (H5): the project as a Jupyter notebook. */
/** 0.5.2 (G10): a study bundle: the project, its data, versions and settings, results and figures in one .zip. */
export const exportStudy = async () => { const p = await call<string | null>("export_study"); if (p) toast(`Saved the study ${p}. Anyone can check it with File › Replay Study (or DatumPlot --replay).`, true); };
/** 0.5.2 (G10): runs a study's analyses again on its own data and lists what agrees. */
export const replayStudy = async () => {
  const r = await call<{ agrees: boolean; summary: string; checks: [boolean | null, string][]; made?: string; app?: string } | null>("replay_study");
  if (!r) return;
  openDialog(() => <Dialog title={r.agrees ? "The study replays" : "The study does not fully replay"} okText="OK" ok={() => true} wide>
    <p class="muted">Made {r.made?.replace("T", " ").replace("+00:00", " UTC")} with Datum Plot {r.app}. Every analysis was run again on the study's own data and each value compared with the one saved (values agree within 1 part in 10 000).</p>
    <ul class="replay"><For each={r.checks}>{c => <li classList={{ ok: c[0] === true, bad: c[0] === false, note: c[0] === null }}><span>{c[0] === true ? "✓" : c[0] === false ? "✗" : "·"}</span> {c[1]}</li>}</For></ul>
    <p><b>{r.summary}</b></p>
  </Dialog>);
};
/** 0.7.0 (J4): Help › Verification: the NIST Statistical Reference Datasets run through the engine's own analyses,
 *  each value scored by the digits that agree with the certified one. */
const LEVEL: Record<string, string> = { Lower: tl("Lower difficulty"), Average: tl("Average difficulty"), Higher: tl("Higher difficulty") };
type VCase = { group: string; name: string; level: string; what: string; error: string; pass: boolean; flagged: boolean; digits: number; note: string; status: string; values: { label: string; certified: string; got: number | null; digits: number; need: number; pass: boolean }[] };
export const verification = async () => {
  toast("Running the reference cases (about 20 seconds)…");
  const r = await call<{ cases: VCase[]; summary: string; text: string; passed: number; total: number } | null>("verify");
  if (!r) return;
  const groups = [...new Set(r.cases.map(c => c.group))];
  openDialog(() => <Dialog title="Verification" okText="OK" ok={() => true} wide>
    <p class="muted">The NIST Statistical Reference Datasets (public reference problems with certified answers) run through Datum Plot's own analyses, as you would run them. Each value is scored by the digits that agree with the certified value; a case passes when every value reaches the digits required.</p>
    <p><b>{tx(r.summary)}</b></p>
    <div class="verify">
      <For each={groups}>{gname => <>
        <h4>{tx(gname)}</h4>
        <For each={r.cases.filter(c => c.group === gname)}>{c => <details>
          <summary classList={{ ok: c.pass, bad: !c.pass && !c.flagged, note: c.flagged }}><span>{c.pass ? "✓" : c.flagged ? "!" : "✗"}</span> {tx(c.name)} <small class="muted">{LEVEL[c.level] ? `${t_(LEVEL[c.level])} · ` : ""}{t_("{0} digits", c.digits)}</small></summary>
          <p class="muted">{tx(c.what)}</p>
          <Show when={c.note}><p class="muted">{tx(c.note)}</p></Show>
          <Show when={c.flagged}><p class="muted">{t_("The fit said: {0}", tx(c.status))}</p></Show>
          <Show when={c.error}><p class="err">{c.error}</p></Show>
          <table class="tbl"><thead><tr><th></th><th>Certified</th><th>Datum Plot</th><th title="Significant digits that agree with the certified value">Digits</th><th>Need</th></tr></thead><tbody>
            <For each={c.values}>{v => <tr classList={{ bad: !v.pass }}><td>{tx(v.label)}</td><td>{v.certified}</td><td>{v.got === null ? "—" : String(v.got)}</td><td>{v.digits}</td><td>{v.need}</td></tr>}</For>
          </tbody></table>
        </details>}</For>
      </>}</For>
    </div>
    <p class="row"><button class="btn" onClick={() => call("copy_text", { text: r.text }).then(() => toast("Copied the report."))}>Copy report</button><button class="btn" onClick={async () => { const p = await call<string | null>("save_file", { name: "Datum Plot verification.txt", data: r.text }); if (p) toast(`Saved ${p}`, true); }}>Save report…</button></p>
  </Dialog>);
};
export const exportNotebook = async () => { const p = await call<string | null>("export_notebook"); if (p) toast(`Saved ${p}`, true); };

// ---------- Analyze › New Design (B35) ----------
/** A two-level factorial design as a new table: the factors coded −1/+1 and an empty Response column to fill in. */
export const newDesign = () => openDialog(() => {
  const [k, setK] = createSignal(3), [half, setHalf] = createSignal(false), [reps, setReps] = createSignal(1), [centers, setCenters] = createSignal(0);
  const runs = () => (2 ** (half() && k() >= 3 ? k() - 1 : k())) * reps() + centers();
  return (
    <Dialog title="New Factorial Design" help="quality" okText="Create" ok={async () => {
      const o = await call<Out>("new_design", { factors: k(), half: half(), reps: reps(), centers: centers() });
      if (!o) return false;
      setOut(o); open("data", o.project.tables[o.project.tables.length - 1].id);
      toast("Do the runs in the order of their row titles (Run 1, Run 2…), type each result in Response, then Analyze › Factorial Analysis.", true);
    }}>
      <div class="form">
        <label>Factors</label><input type="number" min="2" max="7" style={{ width: "70px" }} value={k()} onChange={e => setK(Math.min(7, Math.max(2, +e.currentTarget.value || 2)))} />
        <label>Design</label><Pick value={half() ? "half" : "full"} set={v => setHalf(v === "half")} options={[["full", "Full factorial (every combination)"], ["half", "Half fraction (half the runs; the last factor = the product of the others)"]]} />
        <label>Replicates</label><input type="number" min="1" max="10" style={{ width: "70px" }} value={reps()} onChange={e => setReps(Math.min(10, Math.max(1, +e.currentTarget.value || 1)))} />
        <label>Centre points</label><input type="number" min="0" max="20" style={{ width: "70px" }} value={centers()} onChange={e => setCenters(Math.min(20, Math.max(0, +e.currentTarget.value || 0)))} />
      </div>
      <p class="muted">{runs()} runs. Factors are coded −1 (low) and +1 (high), centre points 0; rename the columns to your factors, or replace the codes by real levels. The row titles give a random order to do the runs in.</p>
    </Dialog>
  );
});

// ---------- Data › Digitize Graph (E8, 0.4.1) ----------
type Pt = [number, number];
const MARKS = [["x0", "X mark 1"], ["x1", "X mark 2"], ["y0", "Y mark 1"], ["y1", "Y mark 2"]] as const;
const val = (s?: string) => (s ?? "").trim() === "" ? NaN : Number(s!.trim().replace(",", "."));
const DOT = ["#0E8C7F", "#C0392B", "#E67E22", "#7D3C98", "#1E8449", "#3A4655"];
/** Points clicked on a picture of a graph become an XY table. The window keeps pixels only; the core works out the
 *  values from two marks per axis (linear or log, a slightly tilted scan reads right). */
export const digitize = async () => {
  const pic = await call<{ name: string; data: string } | null>("pick_picture");
  if (!pic) return;
  openDialog(() => {
    const [size, setSize] = createSignal<Pt>([0, 0]), [mode, setMode] = createSignal<string>("x0");
    const [marks, setMarks] = createSignal<Record<string, Pt | undefined>>({}), [vals, setVals] = createSignal<Record<string, string>>({});
    const [log, setLog] = createSignal({ x: false, y: false }), [name, setName] = createSignal(pic.name || "Digitized");
    const [sets, setSets] = createSignal<{ title: string; points: Pt[] }[]>([{ title: "Data set A", points: [] }]), [cur, setCur] = createSignal(0);
    const next = (k: string) => (MARKS.find(m => !marks()[m[0]] && m[0] !== k)?.[0] ?? "pts");
    const click = (e: MouseEvent) => {
      const r = (e.currentTarget as SVGElement).getBoundingClientRect(), [w, h] = size();
      const p: Pt = [Math.round((e.clientX - r.left) / r.width * w * 10) / 10, Math.round((e.clientY - r.top) / r.height * h * 10) / 10];
      const m = mode();
      if (m === "pts") return setSets(s => s.map((d, i) => i === cur() ? { ...d, points: [...d.points, p] } : d));
      setMarks({ ...marks(), [m]: p });
      setMode(next(m));
    };
    const undo = (e?: MouseEvent) => { e?.preventDefault(); setSets(s => s.map((d, i) => i === cur() ? { ...d, points: d.points.slice(0, -1) } : d)); };
    const ok = () => {
      const miss = MARKS.find(m => !marks()[m[0]] || !isFinite(val(vals()[m[0]])));
      if (miss) { toast(`Click ${miss[1]} on the picture and type its value.`); setMode(miss[0]); return false; }
      const mk = (k: string) => ({ px: marks()[k]![0], py: marks()[k]![1], value: val(vals()[k]) });
      return act({ Digitize: { name: name(), calib: { x: [mk("x0"), mk("x1")], y: [mk("y0"), mk("y1")], xlog: log().x, ylog: log().y }, sets: sets(), graph: null } }).then(done => {
        if (done) { const t = P().tables[P().tables.length - 1]; open("data", t.id); toast(`${t.rows} points read into "${t.name}".`, true); }
        return done;
      });
    };
    const r = () => Math.max(2, size()[0] / 160);
    return (
      <Dialog title="Digitize Graph" help="digitize" wide okText="Make Table" ok={ok}>
        <div class="digi">
          <div class="digipic"><div style={{ position: "relative" }}>
            <img src={pic.data} onLoad={e => setSize([e.currentTarget.naturalWidth, e.currentTarget.naturalHeight])} />
            <Show when={size()[0]}><svg viewBox={`0 0 ${size()[0]} ${size()[1]}`} onClick={click} onContextMenu={undo} style={{ cursor: "crosshair" }}>
              <For each={MARKS.filter(m => marks()[m[0]])}>{m => <g stroke={m[0][0] === "x" ? "#C0392B" : "#2E6FD8"} stroke-width={r() / 2}><line x1={marks()[m[0]]![0] - r() * 3} x2={marks()[m[0]]![0] + r() * 3} y1={marks()[m[0]]![1]} y2={marks()[m[0]]![1]} /><line y1={marks()[m[0]]![1] - r() * 3} y2={marks()[m[0]]![1] + r() * 3} x1={marks()[m[0]]![0]} x2={marks()[m[0]]![0]} /></g>}</For>
              <For each={sets()}>{(d, k) => <For each={d.points}>{q => <circle cx={q[0]} cy={q[1]} r={r()} fill={DOT[k() % DOT.length]} stroke="#fff" stroke-width={r() / 3} />}</For>}</For>
            </svg></Show>
          </div></div>
          <div class="form digiside">
            <For each={MARKS}>{([k, l]) => <><label><button class="btn sm" classList={{ pri: mode() === k }} onClick={() => setMode(k)}>{marks()[k] ? "✓ " : ""}{l}</button></label>
              <input class="digival" placeholder="value" value={vals()[k] ?? ""} onInput={e => setVals({ ...vals(), [k]: e.currentTarget.value })} /></>}</For>
            <label>Log axes</label><span class="inline"><Check label="X" value={log().x} set={v => setLog({ ...log(), x: v })} /><Check label="Y" value={log().y} set={v => setLog({ ...log(), y: v })} /></span>
            <label><button class="btn sm" classList={{ pri: mode() === "pts" }} onClick={() => setMode("pts")}>Points</button></label>
            <span class="stackr"><For each={sets()}>{(d, k) => <span class="inline"><input type="radio" checked={cur() === k()} onChange={() => { setCur(k()); setMode("pts"); }} /><span style={{ color: DOT[k() % DOT.length] }}>●</span>
              <input value={d.title} onChange={e => { const v = e.currentTarget.value; setSets(s => s.map((x, i) => i === k() ? { ...x, title: v } : x)); }} /><span class="muted">{d.points.length}</span></span>}</For>
              <span class="inline"><button class="btn sm" onClick={() => { setSets([...sets(), { title: `Data set ${letter(sets().length)}`, points: [] }]); setCur(sets().length - 1); setMode("pts"); }}>＋ Data set</button><button class="btn sm" onClick={() => undo()}>Remove last point</button></span></span>
            <label>Table</label><input value={name()} onInput={e => setName(e.currentTarget.value)} />
          </div>
        </div>
        <p class="muted">{mode() === "pts" ? "Click each point of the chosen data set; right-click removes the last one." : `Click ${MARKS.find(m => m[0] === mode())![1]}: a tick on the ${mode()[0].toUpperCase()} axis whose value you know, then type that value.`} The values are worked out from the two marks of each axis, so pick marks far apart.</p>
      </Dialog>
    );
  });
};

/** 0.6.11 (A33, #122): Data › Change Table Type: a new table of another type holding the same values (the original stays).
 *  The kinds each type can become, as `crate::convert::targets` lists them. */
const CONVERT: Record<string, [string, string][]> = {
  xy: [["column", "Column: X and each data set as columns"], ["multi", "Many variables: X and each data set as variables (3D scatter, scatter matrix…)"]],
  column: [["multi", "Many variables: each data set a variable (3D scatter, scatter matrix, correlation…)"], ["xy", "XY: the first column becomes X"], ["grouped", "Grouped: one row per data set, its values side by side"]],
  multi: [["xy", "XY: the first variable becomes X"], ["column", "Column: each variable a data set"]],
  matrix: [["multi", "Many variables: one row per cell, X, Y and Z (3D scatter, surface from points…)"]],
  grouped: [["column", "Column: one data set per group and data set"]],
};
export const convertDialog = (t0?: Table) => {
  const t = t0 ?? curTable();
  if (!t) return toast("Open a data table first.");
  const to = CONVERT[t.kind] ?? [];
  if (!to.length) return toast("This kind of table has no other type that holds the same values.");
  openDialog(() => {
    const [kind, setKind] = createSignal(to[0][0]), [mean, setMean] = createSignal(false);
    const reps = () => t.sets.some(s => (s.entry ?? "rep") === "rep" && (s.reps ?? 1) > 1);
    const go = async () => {
      const ok = await act({ ConvertTable: { table: t.id, kind: kind(), mean: mean() && kind() !== "grouped", graph: null } });
      if (ok) { const ts = P().tables; open("data", ts[ts.length - 1].id); toast(`Made “${ts[ts.length - 1].name}”; “${t.name}” is kept as it was.`, true); }
      return ok;
    };
    return (
      <Dialog title={`Change Table Type · ${t.name}`} help="transform" okText="Make the Table" ok={go}>
        <div class="form">
          <label>New type</label><Pick value={kind()} set={setKind} options={to} />
          <Show when={reps() && kind() !== "grouped"}><label>Replicates</label><Check label="One column of each data set's mean (otherwise each replicate its own column)" value={mean()} set={setMean} /></Show>
        </div>
        <p class="muted">A new table with the same values, and a graph of it, is added; “{t.name}”, its graphs and its results stay as they are.</p>
      </Dialog>
    );
  });
};

/** 0.6.12 (D76, #123): a matrix's X values (down the rows) and Y values (its columns' titles) from a first and a last
 *  value in equal steps; they replace the table's own values (not a zoom). */
export const matrixValuesDialog = (t: Table) => openDialog(() => {
  const xs = t.cols[0]?.filter((v): v is number => v != null) ?? [], ys = t.sets.map(s => +s.title).filter(v => isFinite(v));
  const [x0, setX0] = createSignal(xs.length ? String(xs[0]) : ""), [x1, setX1] = createSignal(xs.length ? String(xs[xs.length - 1]) : "");
  const [y0, setY0] = createSignal(ys.length ? String(ys[0]) : ""), [y1, setY1] = createSignal(ys.length ? String(ys[ys.length - 1]) : "");
  const pair = (a: string, b: string) => { const p = a.trim() === "" ? NaN : +a, q = b.trim() === "" ? NaN : +b; return isFinite(p) && isFinite(q) ? [p, q] : null; };
  const go = () => act({ MatrixValues: { table: t.id, x: pair(x0(), x1()), y: pair(y0(), y1()) } });
  return (
    <Dialog title={`X and Y Values · ${t.name}`} help="transform" okText="Set the Values" ok={go}>
      <div class="form mxvals">
        <label>X (down the rows)</label><span class="inline"><span class="muted">from</span><input type="number" step="any" style={{ width: "100px" }} value={x0()} onInput={e => setX0(e.currentTarget.value)} /><span class="muted">to</span><input type="number" step="any" style={{ width: "100px" }} value={x1()} onInput={e => setX1(e.currentTarget.value)} /><span class="muted">{t.rows} values</span></span>
        <label>Y (the columns)</label><span class="inline"><span class="muted">from</span><input type="number" step="any" style={{ width: "100px" }} value={y0()} onInput={e => setY0(e.currentTarget.value)} /><span class="muted">to</span><input type="number" step="any" style={{ width: "100px" }} value={y1()} onInput={e => setY1(e.currentTarget.value)} /><span class="muted">{t.sets.length} values</span></span>
      </div>
      <p class="muted">Equal steps from the first to the last value replace the table's X column and its columns' titles; the Z values stay. Empty a pair to keep that axis as it is. Undo takes it back.</p>
    </Dialog>
  );
});
