// Results: the options dialog of each analysis, and the results sheet (tabs of tables, small
// plots, and the Explain panel with the answer, checks, methods text and Python code).
import { label, meaning, tx, svgText } from "./i18n";
import { For, Show, createSignal, createEffect, on, createResource } from "solid-js";
import { Analysis, Result, Table, invoke, letter, isEmpty, gridColumns } from "./api";
import { act, call, out, P, open, openDialog, closeDialog, toast, item, opts, setOpts } from "./store";
import { Comparisons, Plan, Layout } from "./compare";
import { Dialog, Pick, Check, Tabs, Icon } from "./ui";
import { Empty } from "./nav";
import { Help } from "./help";
import CATALOGUE from "../../crates/core/src/analyses.json";

/** 0.4.45: the analyses that exist, by kind, from the engine's catalogue (crates/core/src/analyses.json, which the AI Link
 *  reads too): name, catalogue id, what it draws (curves, or brackets on column graphs), its default options. */
type Cat = { name: string; id: string; draws: boolean | "brackets"; options: Record<string, any> };
const CAT = CATALOGUE as unknown as Record<string, Cat>;
export const KINDS: Record<string, [string, string, boolean | "brackets"]> = Object.fromEntries(Object.entries(CAT).map(([k, c]) => [k, [c.name, c.id, c.draws]]));
/** Does this analysis draw on the graphs of table `t`? */
export const draws = (kind: string, t?: Table) => { const d = KINDS[kind]?.[2]; return d === "brackets" ? (kind === "twoway" ? t?.kind === "grouped" : t?.kind === "column") : !!d && ["xy", "multi", "sheet", "matrix"].includes(t?.kind ?? ""); };
/** Catalogue id → analysis kind (and preset options), for the Analyze gallery and ribbon. */
export const BY_ID: Record<string, [string, Record<string, any>]> = {
  B1: ["describe", {}], B2: ["normality", {}], B3: ["outliers", {}], A16: ["outliers", {}], B9: ["linear", {}], B13: ["linear", { unknowns: "" }],
  B10: ["fit", {}], B57: ["odefit", {}], B57s: ["segmented", {}], B57c: ["convfit", {}], B57r: ["rankfit", {}], B11: ["fit", {}], B12: ["fit", { shared: "" }], B28: ["arrhenius", {}], B4: ["ttest", {}], B8: ["ttest", {}], B5: ["nonparam", {}], B6: ["anova", {}], B15: ["twoway", {}], B33: ["multit", {}], D18: ["multit", {}], B35c: ["control", {}], K6: ["process", {}], B35d: ["doe", {}], B34a: ["threeway", {}], B34b: ["ancova", {}], B34c: ["agreement", {}], B34d: ["bootstrap", {}], B34s: ["smooth", { method: "spline" }], B17: ["contingency", {}], A6: ["parts", {}], B18: ["blandaltman", {}], B18r: ["roc", {}], B7: ["anova", { posthoc: "tukey" }],
  B16: ["correlation", {}], B21: ["multireg", {}], B56: ["timeseries", {}], B53: ["nway", {}], B22: ["pca", {}], B19: ["survival", {}], B20: ["nested", {}], B24: ["peaks", {}], B25: ["signal", {}], B36: ["signal", { op: "cwt" }], B37: ["ttest", { bayes: true }], B38: ["ic50", {}], K5: ["calibration", {}], K7: ["lightcurve", {}], B31: ["thermal", {}], B26: ["surface", {}], B30: ["sn", {}], B22c: ["cluster", {}], B23: ["power", {}], A15: ["transform", {}], A18: ["check", {}], D4: ["frequency", {}], B14: ["auc", {}], B14s: ["smooth", {}], B27: ["tensile", {}], B29: ["weibull", {}], B46: ["implicit", {}], A28: ["reshape", {}], A29: ["reshape", { op: "pivot" }], A30: ["matrixtools", {}], B50: ["distfit", {}], B51: ["manova", {}], B51d: ["lda", {}], B51f: ["factor", {}], B51s: ["multireg", { stepwise: "both" }], B48: ["peaks", { fit: "gauss", find: "deriv", fitBase: "line" }],
  B59: ["mlclass", {}],  // 0.6.1 (B59): machine learning, classification
  B60: ["mlreg", {}], B60r: ["rda", {}], B60p: ["predict", {}],  // 0.6.2
};

const DEFAULTS: Record<string, Record<string, any>> = Object.fromEntries(Object.entries(CAT).map(([k, c]) => [k, c.options]));
const FUNCS: [string, string][] = [["none", "No change"], ["log10", "log10"], ["ln", "ln (natural log)"], ["recip", "1 / value"], ["sqrt", "Square root"], ["square", "Square"], ["exp10", "10 ^ value"], ["exp", "e ^ value"],
  ["mul", "Multiply by k"], ["add", "Add k"], ["c2k", "°C → kelvin"], ["k2c", "kelvin → °C"], ["pct", "Fraction → %"], ["frac", "% → fraction"]];
type Model = [string, string, string, string, string, number[]];  // id, name, equation, what, category, picture (0.4.57)
const [models] = createResource(() => invoke<{ models: Model[] }>("models").then(r => r.models).catch(() => [] as Model[]));
/** 0.4.57 (B45): the library by category, then your own saved functions, then a new equation. */
const ModelPick = (p: { value: string; set: (v: string) => void; mine?: boolean; none?: string }) => {
  const cats = () => [...new Set((models() ?? []).map(m => m[4]))];
  return <select value={p.value} onChange={e => p.set(e.currentTarget.value)}>
    <Show when={p.none !== undefined}><option value="" selected={p.value === ""}>{p.none}</option></Show>
    <For each={cats()}>{c => <optgroup label={c}><For each={(models() ?? []).filter(m => m[4] === c)}>{m => <option value={m[0]} selected={m[0] === p.value}>{m[1]}</option>}</For></optgroup>}</For>
    <Show when={p.mine && (opts().fitFuncs ?? []).length}><optgroup label="My functions"><For each={opts().fitFuncs ?? []}>{(f, i) => <option value={`my:${i()}`}>{f.name}</option>}</For></optgroup></Show>
    <option value="custom" selected={p.value === "custom"}>Your own equation…</option>
  </select>;
};
/** The model's curve as a small picture. */
const Shape = (p: { y?: number[] }) => <Show when={p.y?.length}><svg class="mshape" viewBox="0 0 64 32"><polyline points={p.y!.map((v, i) => `${(i * 64 / (p.y!.length - 1)).toFixed(1)},${(30 - v * 28).toFixed(1)}`).join(" ")} /></svg></Show>;
/** 0.4.57: saves the equation typed as one of My functions (File › Options keeps them). */
const saveFunc = (eq: string) => {
  const name = prompt("Save this equation as one of My functions. Name:", "");
  if (!name?.trim() || !eq?.trim()) return;
  const o = { ...opts(), fitFuncs: [...(opts().fitFuncs ?? []).filter(f => f.name !== name.trim()), { name: name.trim(), equation: eq.trim() }] };
  setOpts(o); invoke("set_options", { opts: o }).catch(() => {}); toast(`Saved as “${name.trim()}” under My functions.`, true);
};

/** "A=1, k=0.5" ↔ {A: 1, k: 0.5}. */
const pairs = (s: string) => Object.fromEntries(s.split(/[,;]/).map(x => x.split("=").map(y => y.trim())).filter(x => x.length === 2 && x[0] && x[1] !== "").map(([k, v]) => [k, +v]));
const unpair = (o: Record<string, number> = {}) => Object.entries(o).map(([k, v]) => `${k}=${v}`).join(", ");
const optNum = (v: string) => (v.trim() === "" || isNaN(+v) ? null : +v);

/** Analyze: choose the data sets and options, then add (or change) the analysis. */
export const analysisDialog = (kind: string, t: Table | undefined, existing?: Analysis, preset: Record<string, any> = {}, sets0: number[] = [], again = false): void => {
  if (!t) return toast("Open a data table or its graph first.");
  // 0.4.2 (#39): the table already has this analysis: open it (or show it on this graph) rather than make a copy by accident.
  const same = existing || again ? [] : out()!.project.analyses.filter(a => a.table === t.id && a.kind === kind);
  if (same.length) {
    const from = item(), g = from.s === "graphs" ? out()!.project.graphs.find(x => x.id === from.id && x.table === t.id) : undefined;
    openDialog(() => (
      <Dialog title={KINDS[kind]?.[0] ?? "Analysis"} cancel="Cancel" extra={<button class="btn" onClick={() => { closeDialog(); analysisDialog(kind, t, undefined, preset, sets0, true); }}>Make Another</button>}>
        <p>{t.name} already has {same.length === 1 ? "this analysis" : `${same.length} of these analyses`}. Open it to see or change its options, or make another one.</p>
        <div class="stackr"><For each={same}>{a => <span class="inline"><button class="btn sm pri" onClick={() => { closeDialog(); open("results", a.id); }}>Open {a.name}</button>
          <Show when={g && draws(kind, t)}><Check label={`Shown on ${g!.name}`} value={!!out()!.project.graphs.find(x => x.id === g!.id)?.settings.overlays.includes(a.id)} set={v => act({ Overlay: { graph: g!.id, analysis: a.id, on: v } })} /></Show></span>}</For></div>
      </Dialog>
    ));
    return;
  }
  openDialog(() => {
    const [o, setO] = createSignal<Record<string, any>>({ ...DEFAULTS[kind], ...preset, ...(existing?.options ?? {}) });
    // Empty data sets start unticked: only columns with values take part.
    const filled = t.sets.map((_, k) => k).filter(k => !isEmpty(t, k));
    // 0.4.5 (#50): a two-group t-test starts with the first two data sets ticked, not all of them.
    const twoOnly = () => kind === "ttest" && (o().test ?? "unpaired") !== "one";
    const first = twoOnly() && filled.length > 2 ? filled.slice(0, 2) : filled;
    const [sets, setSets] = createSignal<number[]>(existing?.sets ?? (sets0.length || !first.length || first.length === t.sets.length ? sets0 : first));
    const [name, setName] = createSignal(existing?.name ?? `${KINDS[kind][0]} · ${t.name}`);
    const put = (k: string, v: unknown) => setO({ ...o(), [k]: v });
    const tabbed = kind === "anova" || kind === "twoway", [tab, setTab] = createSignal("model");
    const on = (k: number) => !sets().length || sets().includes(k);
    const toggle = (k: number) => {
      const all = t.sets.map((_, i) => i), cur = sets().length ? sets() : all, next = on(k) ? cur.filter(x => x !== k) : [...cur, k].sort();
      if (twoOnly() && !on(k) && cur.length >= 2) return toast("A t-test compares two data sets: untick one first (One-way ANOVA compares three or more).");
      setSets(next.length === all.length ? [] : next);
    };
    // 0.3.15 (#33): started from a graph, it is drawn on that graph only; from the table, on all of its graphs.
    const from = item(), here = () => (from.s === "graphs" && out()!.project.graphs.some(g => g.id === from.id && g.table === t.id) ? from.id : null);
    const ok = async () => {
      if (twoOnly() && (sets().length ? sets() : t.sets.map((_, i) => i)).length > 2) { toast("A t-test compares two data sets: tick only two (One-way ANOVA compares three or more)."); return false; }
      const a = { id: existing?.id ?? 0, table: t.id, name: name(), kind, sets: sets(), options: o() };
      const done = existing ? await act({ SetAnalysis: { analysis: a } }) : await act({ AddAnalysis: { analysis: a, overlay: draws(kind, t), graph: here() } });
      if (done && !existing) { const as = out()!.project.analyses; open("results", as[as.length - 1].id); }
      return done;
    };
    const Range = (p: { l?: string }) => <><label>{p.l ?? "Fit X from"}</label><span class="inline"><input type="number" style={{ width: "100px" }} placeholder="start" value={o().xmin ?? ""} onChange={e => put("xmin", optNum(e.currentTarget.value))} /><span class="muted">to</span>
      <input type="number" style={{ width: "100px" }} placeholder="end" value={o().xmax ?? ""} onChange={e => put("xmax", optNum(e.currentTarget.value))} /><span class="muted">empty = all the data</span></span></>;
    const Points = () => <><label>Points</label><Pick value={o().points} set={v => put("points", v)} options={[["each", "Every replicate (recommended)"], ["mean", "Only the mean at each X"]]} /></>;
    const Show_ = () => <><label>On the graph</label><span class="inline"><Pick value={o().bands ?? "ci"} set={v => put("bands", v)} options={[["ci", "95% confidence band"], ["pi", "95% prediction band"], ["both", "Both bands"], ["none", "Line only"]]} />
      <Check label="Equation and R²" value={o().label !== false} set={v => put("label", v)} /></span></>;
    const Unknowns = () => <><label>Unknowns (Y values)</label><input placeholder="e.g. 0.35, 0.82 — read X off the fit" value={o().unknowns ?? ""} onChange={e => put("unknowns", e.currentTarget.value)} /></>;
    const model = () => models()?.find(m => m[0] === o().model);
    const N = (p: { k: string; w?: number; ph?: string }) => <input type="number" style={{ width: `${p.w ?? 90}px` }} placeholder={p.ph} value={o()[p.k] ?? ""} onChange={e => put(p.k, optNum(e.currentTarget.value) ?? "")} />;
    /** 0.4.4 (B37): a Bayes factor beside the P value, and the width of its default prior. */
    const Bayes = (q: { width?: boolean }) => <><label>Bayes factor</label><span class="inline"><Check label="Show BF₁₀ beside the P value" value={!!o().bayes} set={v => put("bayes", v)} />
      <Show when={q.width && o().bayes}><span class="muted">prior</span><Pick value={o().prior ?? "medium"} set={v => put("prior", v)} options={[["medium", "Medium (default)"], ["wide", "Wide"], ["ultrawide", "Ultrawide"]]} /></Show></span></>;
    const Alpha = () => <><label>Significance level α</label><Pick value={String(o().alpha)} set={v => put("alpha", +v)} options={[["0.01", "0.01"], ["0.05", "0.05"], ["0.1", "0.10"]]} /></>;
    const Brackets = () => <Show when={t.kind === "column" || t.kind === "grouped"}><label>On the graph</label><span class="inline"><Pick value={o().brackets} set={v => put("brackets", v)} options={[["sig", "Brackets for significant pairs"], ["all", "Brackets for every pair"], ["letters", "Compact letters (a, b, ab)"], ["none", "No brackets"]]} />
      <Pick value={o().ptext} set={v => put("ptext", v)} options={[["stars", "Stars (*, **, ***)"], ["stars4", "Stars (*, **, ***, ****: P ≤ 0.0001)"], ["p", "P values"]]} /></span></Show>;
    return (
      <Dialog title={existing ? `Change · ${existing.name}` : KINDS[kind][0]} wide help="options" okText={existing ? "OK" : "Analyze"} ok={ok}>
        <div class="form">
          <label>Name</label><input value={name()} onInput={e => setName(e.currentTarget.value)} />
          <label>Data sets</label><span class="inline"><For each={t.sets}>{(s, k) => <span classList={{ dimset: isEmpty(t, k()) }}><Check label={`${letter(k())}: ${s.title || `Data set ${letter(k())}`}${isEmpty(t, k()) ? " (empty)" : ""}`} value={on(k())} set={() => toggle(k())} /></span>}</For></span>
          {/* 0.4.21 (J10, #61): the long windows (one- and two-way ANOVA) in tabs */}
          <Show when={tabbed}><div class="ftabs"><For each={[["model", "Model"], ["compare", "Comparisons"], ["graph", "Graph"]]}>{([k, l]) => <button classList={{ on: tab() === k }} onClick={() => setTab(k)}>{l}</button>}</For></div></Show>
          <Show when={["normality", "outliers", "ttest", "nonparam", "anova", "twoway", "contingency", "power", "multireg", "survival", "nested"].includes(kind) && tab() === "model"}><Alpha /></Show>
          <Show when={kind === "ttest"}>
            <label>Test</label><Pick value={o().test} set={v => put("test", v)} options={[["unpaired", "Unpaired (two independent groups)"], ["paired", "Paired (the same items twice, row by row)"], ["ratio", "Ratio paired (ratios, not differences)"], ["one", "One sample against a value"]]} />
            <Show when={o().test === "unpaired"}><label /><Check label="Welch's correction (do not assume equal SDs; recommended)" value={!!o().welch} set={v => put("welch", v)} /></Show>
            <Show when={o().test === "one"}><label>Hypothetical value</label><N k="mu" /></Show>
            <Bayes width />
            <Brackets />
          </Show>
          <Show when={kind === "twoway"}>
            <Show when={tab() === "model"}>
            <label>Factor names</label><span class="inline"><input placeholder="Rows, e.g. Alloy" value={o().rowname} onChange={e => put("rowname", e.currentTarget.value)} /><input placeholder="Data sets, e.g. Treatment" value={o().colname} onChange={e => put("colname", e.currentTarget.value)} /></span>
            <label>Repeated measures</label><Pick value={o().rm ?? "none"} set={v => put("rm", v)} options={[["none", "No: every value is a different subject"], ["rows", "Each sub-column is one subject, measured in every row"], ["sets", "Each row's sub-column is one subject, measured in every data set"], ["both", "Each sub-column is one subject, measured in every row and data set"]]} />
            {/* 0.4.22 (#61): which values are one subject */}
            <Show when={(o().rm ?? "none") !== "none"}><label /><Layout t={t} mode={o().rm} sets={sets} /></Show>
            <Show when={(o().rm ?? "none") === "none"}><label>Model</label><Check label="Include the interaction (needs two or more values per cell)" value={o().interaction !== false} set={v => put("interaction", v)} /></Show>
            <Show when={(o().rm ?? "none") !== "none"}><label>Sphericity</label><Check label="Geisser-Greenhouse correction (missing values: a mixed-effects model is used instead)" value={o().gg !== false} set={v => put("gg", v)} /></Show>
            </Show>
            {/* 0.4.20 (B40, #61): the Comparisons page; 0.4.21 (J10): in its own tab */}
            <Show when={tab() === "compare"}><Comparisons t={t} two o={o} put={put} sets={sets} /></Show>
            <Show when={tab() === "graph"}><Brackets /><label>Residuals</label><Check label="Residual plots on the results sheet (residuals, spread, normal QQ)" value={!!o().resplots} set={v => put("resplots", v)} /></Show>
          </Show>
          <Show when={kind === "control"}>
            <label>Chart</label><Pick value={o().chart} set={v => put("chart", v)} options={[["imr", "Individuals and moving range (one value per row)"], ["xbar", "X̄ and R (each row a subgroup in the sub-columns)"], ["xbar_s", "X̄ and S (larger subgroups)"], ["p", "p chart (defective, then inspected, per row)"]]} />
            <label>Specification</label><span class="inline"><span class="muted">lower</span><input style={{ width: "80px" }} value={o().lsl ?? ""} onChange={e => put("lsl", e.currentTarget.value.trim())} /><span class="muted">upper</span><input style={{ width: "80px" }} value={o().usl ?? ""} onChange={e => put("usl", e.currentTarget.value.trim())} /><span class="muted">(optional: Cp and Cpk)</span></span>
          </Show>
          {/* 0.5.8 (K7): a light curve's period */}
          <Show when={kind === "lightcurve"}>
            <label>Brightness</label><Pick value={o().unit ?? "mag"} set={v => put("unit", v)} options={[["mag", "Magnitude (smaller = brighter)"], ["flux", "Flux"]]} />
            <label>Periods searched</label><span class="inline"><span class="muted">from</span><input style={{ width: "80px" }} value={o().pmin ?? ""} onChange={e => put("pmin", e.currentTarget.value.trim())} /><span class="muted">to</span><input style={{ width: "80px" }} value={o().pmax ?? ""} onChange={e => put("pmax", e.currentTarget.value.trim())} /><span class="muted">(empty: automatic; in the time unit)</span></span>
            <label /><span class="muted">X the times; a Mean/SD/N data set gives each point's uncertainty as its SD, used as weights.</span>
          </Show>
          {/* 0.5.7 (K6): assess a process */}
          <Show when={kind === "process"}>
            <label>Specification</label><span class="inline"><span class="muted">lower</span><input style={{ width: "80px" }} value={o().lsl ?? ""} onChange={e => put("lsl", e.currentTarget.value.trim())} /><span class="muted">upper</span><input style={{ width: "80px" }} value={o().usl ?? ""} onChange={e => put("usl", e.currentTarget.value.trim())} /><span class="muted">target</span><input style={{ width: "80px" }} value={o().target ?? ""} onChange={e => put("target", e.currentTarget.value.trim())} /></span>
            <label /><span class="muted">At least one limit; the target (optional) gives Cpm. One value per row in time order, or a subgroup across each row's sub-columns.</span>
          </Show>
          <Show when={kind === "doe"}>
            <label /><span class="muted">Every column but the last is a factor at two levels (−1/+1 or two values, with centre points allowed); the last column is the response. Analyze › New Design makes such a table.</span>
          </Show>
          <Show when={kind === "threeway"}>
            <label>Factor names</label><span class="inline"><input placeholder="Rows, e.g. Sex" value={o().rowname} onChange={e => put("rowname", e.currentTarget.value)} /><input placeholder="Before the /, e.g. Age" value={o().bname} onChange={e => put("bname", e.currentTarget.value)} /><input placeholder="After the /, e.g. Treatment" value={o().cname} onChange={e => put("cname", e.currentTarget.value)} /></span>
            <label /><span class="muted">Name each data set by its two levels with a slash, for example “Young / Drug”, “Young / Placebo”, “Old / Drug”, “Old / Placebo”.</span>
          </Show>
          <Show when={kind === "agreement"}>
            <label>Weights</label><Pick value={o().weights} set={v => put("weights", v)} options={[["none", "None (categories without order)"], ["linear", "Linear (ordered categories)"], ["quadratic", "Quadratic (ordered categories)"]]} />
            <label /><span class="muted">Rows: the first rating; data sets: the second rating, with the same categories in the same order.</span>
          </Show>
          <Show when={kind === "bootstrap"}>
            <label>Of the</label><Pick value={o().stat} set={v => put("stat", v)} options={[["mean", "Mean"], ["median", "Median"], ["sd", "Standard deviation"]]} />
            <label>Resamples</label><input type="number" min="999" max="99999" step="1000" style={{ width: "90px" }} value={o().n} onChange={e => put("n", +e.currentTarget.value)} />
          </Show>
          <Show when={kind === "multit"}>
            <label>Test for each row</label><Pick value={o().test} set={v => put("test", v)} options={[["welch", "Unpaired t-test with Welch's correction"], ["student", "Unpaired t-test (equal SDs)"], ["paired", "Paired t-test (sub-column j matches sub-column j)"], ["mw", "Mann-Whitney test"]]} />
            <label>Correct for many rows</label><Pick value={o().method} set={v => put("method", v)} options={[["fdr_bh", "False discovery rate (Benjamini-Hochberg)"], ["fdr_tsbky", "False discovery rate (two-stage, Benjamini-Krieger-Yekutieli)"], ["holm-sidak", "Holm-Šidák (family-wise)"], ["bonferroni", "Bonferroni (family-wise)"], ["none", "No correction"]]} />
            <label>Discovery when below</label><input type="number" min="0.001" max="0.5" step="0.01" style={{ width: "80px" }} value={o().q} onChange={e => put("q", +e.currentTarget.value)} />
            <label>Volcano X axis</label><Pick value={o().x} set={v => put("x", v)} options={[["log2", "log₂ fold change"], ["diff", "Difference of the means"]]} />
            <label>Label</label><span class="inline"><input type="number" min="0" max="100" style={{ width: "60px" }} value={o().label} onChange={e => put("label", +e.currentTarget.value)} /> discoveries with the smallest P values</span>
          </Show>
          <Show when={kind === "blandaltman"}><label>Plot <Help k="badiff" /></label><Pick value={o().diff} set={v => put("diff", v)} options={[["diff", "Differences (B − A)"], ["pct", "Differences as % of the mean"], ["logratio", "Ratios (B / A), from logs (recommended)"], ["ratio", "Ratios (B / A), plain mean"]]} />
            <label /><p class="muted">The first two data sets are the two methods; each row is one item measured by both.</p></Show>
          <Show when={kind === "roc"}><label>Positive when</label><Pick value={o().direction} set={v => put("direction", v)} options={[["higher", "The value is high"], ["lower", "The value is low"]]} />
            {/* 0.4.31: the AUC's confidence interval, two published methods, explained under ? */}
            <label>CI of the AUC <Help k="aucci" /></label><Pick value={o().aucci ?? "delong"} set={v => put("aucci", v)} options={[["delong", "DeLong (recommended)"], ["hanley", "Hanley & McNeil"]]} />
            <label /><p class="muted">The first data set holds the controls (negatives), the second the cases (positives).</p></Show>
          {/* 0.7.2 (PLAN-0.7.1, NIST MCMC): the exact posterior of the mean and SD */}
          <Show when={kind === "describe"}><label>Bayesian</label><span class="inline"><Check label="Also a Bayesian estimate of the mean and SD (credible intervals, noninformative prior)" value={!!o().bayes} set={v => put("bayes", v)} /></span></Show>
          {/* 0.7.7 (NIST e-Handbook 7.2.6.3): normal tolerance intervals */}
          <Show when={kind === "describe"}><label>Tolerance</label><span class="inline"><Check label="Tolerance interval for" value={!!o().tol} set={v => put("tol", v)} />
            <input type="number" step="0.01" min="0.5" max="0.999" style={{ width: "70px" }} title="The proportion of the population the interval covers" value={o().tolp ?? 0.95} onChange={e => { const v = +e.currentTarget.value; if (v > 0 && v < 1) put("tolp", v); }} /><span class="muted">of the population, confidence</span>
            <input type="number" step="0.01" min="0.5" max="0.999" style={{ width: "70px" }} title="The confidence that the interval covers that proportion" value={o().tolconf ?? 0.95} onChange={e => { const v = +e.currentTarget.value; if (v > 0 && v < 1) put("tolconf", v); }} /></span></Show>
          <Show when={kind === "multireg"}>
            <label>Outcome (Y)</label><Pick value={String(o().y ?? 0)} set={v => put("y", +v)} options={t.sets.map((s, k) => [String(k), `${letter(k)}: ${s.title || `Data set ${letter(k)}`}`] as [string, string])} />
            <label>Model</label><Pick value={o().model} set={v => put("model", v)} options={[["linear", "Linear: the outcome is a measurement"], ["logistic", "Logistic: the outcome is 0 or 1 (fail or pass, no or yes)"], ["poisson", "Poisson: the outcome is a count"], ["nonlinear", "Nonlinear: your equation in the predictors"]]} />
            <label /><span class="muted">The other ticked data sets are the predictors. Rows with a missing value are left out.</span>
            {/* 0.7.1 (PLAN-0.7.1, NIST Nelson): your equation in several X variables */}
            <Show when={o().model === "nonlinear"}>
              <label>Equation</label><input class="mono" placeholder="e.g. log(Y) = b1 - b2*X1*exp(-b3*X2)" value={o().equation ?? ""} onChange={e => put("equation", e.currentTarget.value)} />
              <label /><span class="muted">Y is the outcome (or a function of it, such as log(Y)); X1, X2 … are the other ticked data sets in the table's order (the result lists which is which). Other names are the parameters to fit.</span>
              <label>Starting values</label><input placeholder="optional, e.g. b1=2, b2=0.0001" value={unpair(o().init)} onChange={e => put("init", pairs(e.currentTarget.value))} />
            </Show>
            {/* 0.4.75 (B51) */}
            <Show when={o().model !== "nonlinear"}><label>Choose predictors</label><Pick value={o().stepwise ?? ""} set={v => put("stepwise", v)} options={[["", "No: use every ticked one"], ["both", "Stepwise by AIC, both ways (as R's step)"], ["backward", "Backward: start with all, drop by AIC"], ["forward", "Forward: start with none, add by AIC"]]} /></Show>
          </Show>
          {/* 0.5.13 (B57): fitting depth */}
          <Show when={kind === "odefit" || kind === "convfit"}>
            <label>Equation</label><input class="mono" value={o().equation ?? ""} onChange={e => put("equation", e.currentTarget.value)} />
            <label /><span class="muted">{kind === "odefit" ? "The rate of change of Y, in X, Y and parameters: dY/dX = r*Y*(1 - Y/K). Y starts at Y0 (fitted unless fixed) at X0." : "A model in X, before the instrument blurs it; step(v) is 0 below 0 and 1 above: Y = A*exp(-(X - X0)/Tau)*step(X - X0)."}</span>
            <label>Starting values</label><input placeholder="e.g. k=0.3, Y0=10" value={typeof o().init === "string" ? o().init : ""} onChange={e => put("init", e.currentTarget.value)} />
            <label>Fixed</label><input placeholder="optional, e.g. Y0=0" value={typeof o().fixed === "string" ? o().fixed : ""} onChange={e => put("fixed", e.currentTarget.value)} />
            <Show when={kind === "odefit"}><label>Start X0</label><input style={{ width: "90px" }} placeholder="the first X" value={o().x0 ?? ""} onChange={e => put("x0", e.currentTarget.value.trim())} /></Show>
            <Show when={kind === "convfit"}><label>Instrument response</label><Pick value={String(o().irf ?? "gauss")} set={v => put("irf", v)} options={[["gauss", "A Gaussian of fitted width (Sigma)"], ...t.sets.map((s, k) => [String(k), `Measured: ${letter(k)}: ${s.title || `Data set ${letter(k)}`}`] as [string, string])]} /></Show>
          </Show>
          <Show when={kind === "segmented"}>
            <label>Breakpoints</label><Pick value={String(o().breaks ?? 1)} set={v => put("breaks", +v)} options={[["1", "One"], ["2", "Two"], ["3", "Three"]]} />
            <label /><span class="muted">A continuous broken line; the breakpoints are fitted with the slopes, and the bend is tested against one straight line.</span>
          </Show>
          <Show when={kind === "rankfit"}>
            <label>Models</label><Pick value={o().category ?? ""} set={v => put("category", v)} options={[["", "Every model in the library"], ...[...new Set((models() ?? []).map(m => m[4]))].map(c => [c, c] as [string, string])]} />
            <label /><span class="muted">Each model is fitted to each data set and ranked by AICc (lower is better), with Akaike weights; the best is drawn.</span>
          </Show>
          {/* 0.5.12 (B56): time series */}
          <Show when={kind === "timeseries"}>
            <label>Show</label><Pick value={o().view ?? "acf"} set={v => put("view", v)} options={[["acf", "Autocorrelation (ACF, PACF and the Ljung-Box test)"], ["arima", "ARIMA model and forecast"], ["decompose", "Seasonal decomposition (trend, season, remainder)"]]} />
            <Show when={(o().view ?? "acf") === "acf"}><label>Lags</label><input style={{ width: "80px" }} placeholder="automatic" value={o().lags ?? ""} onChange={e => put("lags", e.currentTarget.value.trim())} /></Show>
            <Show when={o().view === "arima"}>
              <label>Order (p, d, q)</label><span class="inline"><input style={{ width: "90px" }} placeholder="by AICc" value={o().order ?? ""} onChange={e => put("order", e.currentTarget.value.trim())} /><span class="muted">e.g. 1,0,0; empty: the best of p, q 0–2 and d 0–1 by AICc</span></span>
              <label>Drift</label><Check label="A constant in the differenced series (drift), when the model has one difference" value={!!o().drift} set={v => put("drift", v)} />
              <label>Seasonal (P, D, Q)</label><span class="inline"><input style={{ width: "90px" }} placeholder="none" value={o().sorder ?? ""} onChange={e => put("sorder", e.currentTarget.value.trim())} /><span class="muted">every</span><input style={{ width: "60px" }} value={o().season ?? ""} onChange={e => put("season", e.currentTarget.value.trim())} /><span class="muted">steps</span></span>
              <label>Forecast</label><span class="inline"><input type="number" min="1" max="500" style={{ width: "80px" }} value={o().ahead ?? 10} onChange={e => put("ahead", Math.max(1, Math.min(500, +e.currentTarget.value || 10)))} /><span class="muted">steps ahead, drawn with its 95 % interval</span></span>
            </Show>
            <Show when={o().view === "decompose"}>
              <label>Season length</label><span class="inline"><input style={{ width: "70px" }} value={o().season ?? ""} onChange={e => put("season", e.currentTarget.value.trim())} /><span class="muted">steps (12 for months in a year, 7 for days in a week)</span></span>
              <label>Method</label><Pick value={o().method ?? "stl"} set={v => put("method", v)} options={[["stl", "STL (robust; recommended)"], ["add", "Moving averages, additive"], ["mult", "Moving averages, multiplicative (the season grows with the level)"]]} />
            </Show>
            <label /><span class="muted">X holds the times, evenly spaced, one value per time (replicates are averaged).</span>
          </Show>
          {/* 0.5.9 (B53): N-way ANOVA */}
          <Show when={kind === "nway"}>
            <label>Outcome (Y)</label><Pick value={String(o().y ?? 0)} set={v => put("y", +v)} options={t.sets.map((s, k) => [String(k), `${letter(k)}: ${s.title || `Data set ${letter(k)}`}`] as [string, string])} />
            <label>Interactions up to</label><Pick value={String(o().order ?? "")} set={v => put("order", v)} options={[["", "Every interaction"], ["1", "None: main effects only"], ["2", "Two factors at a time"], ["3", "Three factors at a time"]]} />
            <label>Sums of squares</label><Pick value={String(o().ss ?? "3")} set={v => put("ss", v)} options={[["3", "Type III (each effect after all the others)"], ["2", "Type II (main effects after each other, not after their interactions)"]]} />
            <label /><span class="muted">The other ticked variables are the factors: each different value is a level (type the levels as numbers, 1, 2, 3…). Rows with a missing value are left out.</span>
          </Show>
          {/* 0.5.6 (K5): calibration and unknowns */}
          <Show when={kind === "calibration"}>
            <label>Line</label><Pick value={o().model ?? "linear"} set={v => put("model", v)} options={[["linear", "Straight line"], ["origin", "Straight line through zero"], ["quadratic", "Quadratic"]]} />
            <label>Weighting</label><Pick value={o().weight ?? "none"} set={v => put("weight", v)} options={[["none", "None (equal scatter at every concentration)"], ["1/x", "1/x"], ["1/x2", "1/x² (scatter grows with the concentration)"], ["power", "1/x^k (choose k)"]]} />
            {o().weight === "power" && <><label>Power k</label><input type="number" step="0.1" style={{ width: "80px" }} title="The weight of each point is 1/X^k (0.7.5)" value={o().wpower ?? 1} onChange={e => { const v = +e.currentTarget.value; if (Number.isFinite(v) && v > 0) put("wpower", v); }} /></>}
            <label /><span class="muted">Tick the standards first, then the unknowns (one sample per row, its row title the sample's name, X left empty).</span>
          </Show>
          {/* 0.4.75 (B51): MANOVA, discriminant and factor analysis */}
          <Show when={kind === "manova" || kind === "lda"}>
            <label>Groups from</label><Pick value={String(o().group ?? "rows")} set={v => put("group", v)} options={[["rows", "The row titles"], ...t.sets.map((s, k) => [String(k + 1), `${letter(k)}: ${s.title || `Data set ${letter(k)}`} (numbers the groups)`] as [string, string])]} />
            <label /><span class="muted">The other ticked data sets are the variables; rows with a missing value are left out.</span>
          </Show>
          {/* 0.6.1 (B59): machine learning, classification */}
          <Show when={kind === "mlclass"}>
            <label>Answer</label><Pick value={String(o().y ?? "rows")} set={v => put("y", v === "rows" ? v : +v)} options={[["rows", "The row titles (each names the row's group)"], ...t.sets.map((s, k) => [String(k), `${letter(k)}: ${s.title || `Data set ${letter(k)}`} (numbers the groups)`] as [string, string])]} />
            <label /><span class="muted">The other ticked data sets are the predictors. Rows with a missing value are left out.</span>
            <label>Method</label><Pick value={o().method ?? "svm"} set={v => put("method", v)} options={[["svm", "Support vector machine"], ["forest", "Random forest"], ["knn", "k-nearest neighbours"]]} />
            <Show when={(o().method ?? "svm") === "svm"}><label>Kernel</label><span class="inline"><Pick value={o().kernel ?? "rbf"} set={v => put("kernel", v)} options={[["rbf", "RBF (curved boundaries)"], ["linear", "Linear (straight boundaries)"]]} /><span class="muted">cost C</span><N k="cost" w={70} ph="1" /></span></Show>
            <Show when={o().method === "forest"}><label>Trees</label><N k="trees" w={80} ph="200" /></Show>
            <Show when={o().method === "knn"}><label>Neighbours k</label><N k="k" w={70} ph="5" /></Show>
            <label>Cross-validation</label><Pick value={String(o().folds ?? 5)} set={v => put("folds", v === "loo" ? v : +v)} options={[["5", "5 folds, stratified (recommended)"], ["10", "10 folds, stratified"], ["3", "3 folds, stratified"], ["loo", "Leave-one-out (small tables)"]]} />
            <label>Seed</label><span class="inline"><N k="seed" w={70} ph="1" /><span class="muted">the same seed gives the same numbers</span></span>
            <label /><span class="muted">The support vector machine and k-nearest neighbours scale the predictors (mean 0, SD 1) in each training set.</span>
          </Show>
          <Show when={kind === "factor"}>
            <label>Factors</label><N k="factors" w={60} ph="2" />
            <label>Rotation</label><Pick value={o().rotation ?? "varimax"} set={v => put("rotation", v)} options={[["varimax", "Varimax (each variable mostly on one factor)"], ["none", "None"]]} />
          </Show>
          {/* 0.6.2 (B60): machine learning regression, redundancy analysis, Predict New Rows */}
          <Show when={kind === "mlreg"}>
            <label>Answer</label><Pick value={String(o().y ?? 0)} set={v => put("y", +v)} options={t.sets.map((s, k) => [String(k), `${letter(k)}: ${s.title || `Data set ${letter(k)}`}`] as [string, string])} />
            <label>Method <Help k="mlreg" /></label><Pick value={o().method ?? "rf"} set={v => put("method", v)} options={[["rf", "Random forest (many decision trees, averaged)"], ["mlp", "Neural network (a small multilayer network; scaled predictors)"]]} />
            <Show when={(o().method ?? "rf") === "rf"}><label>Trees</label><N k="trees" w={80} ph="200" /></Show>
            <Show when={o().method === "mlp"}><label>Hidden layers</label><span class="inline"><input style={{ width: "90px" }} value={o().hidden ?? "20"} onChange={e => put("hidden", e.currentTarget.value.trim())} /><span class="muted">units in each, e.g. 20 or 20, 10</span></span></Show>
            <label>Cross-validation</label><Pick value={String(o().folds ?? 5)} set={v => put("folds", v === "loo" ? v : +v)} options={[["5", "5 folds (recommended)"], ["10", "10 folds"], ["loo", "Leave one out (small tables)"]]} />
            <label>Seed</label><span class="inline"><N k="seed" w={80} ph="1" /><span class="muted">fixes every random step: the same data give the same numbers</span></span>
            <label /><span class="muted">The other ticked data sets are the predictors. Rows with a missing value are left out.</span>
          </Show>
          <Show when={kind === "rda"}>
            <label>Explanatory</label><span class="inline"><For each={t.sets}>{(s, k) => <Check label={`${letter(k())}: ${s.title || `Data set ${letter(k())}`}`} value={(o().x ?? []).includes(k())} set={v => put("x", v ? [...(o().x ?? []), k()].sort((a: number, b: number) => a - b) : (o().x ?? []).filter((i: number) => i !== k()))} />}</For></span>
            <label>Responses</label><Check label="Scale each response to SD 1 (recommended when their units differ)" value={!!o().scale} set={v => put("scale", v)} />
            <label>Permutations</label><span class="inline"><N k="perms" w={80} ph="999" /><span class="muted">seed</span><N k="seed" w={70} ph="1" /></span>
            <label /><span class="muted">The other ticked data sets are the responses, explained by the ones ticked here. Rows with a missing value are left out.</span>
          </Show>
          <Show when={kind === "predict"}>{(() => {
            // a model is an analysis that can predict: regression (0.6.2) or classification (0.6.1, catalogue id B59)
            const models = () => (out()?.project.analyses ?? []).filter(a => a.kind === "mlreg" || a.kind === "mlclass" || CAT[a.kind]?.id === "B59");
            const choose = (id: string) => { const a = models().find(x => x.id === +id); setO({ ...o(), model: a ? a.id : "", kind: a?.kind ?? "", of: a?.options ?? {}, sets: a?.sets ?? [], other: a ? a.table : "", modelName: a?.name ?? "" }); };
            return <>
              <label>Model</label><Pick value={String(o().model ?? "")} set={choose} options={[["", models().length ? "Choose a model…" : "No model yet: make a Regression first"], ...models().map(a => [String(a.id), a.name] as [string, string])]} />
              <label /><span class="muted">This table holds the new rows: its columns named as the model's predictors. The model is fitted again to every row of its own table.</span>
            </>; })()}</Show>
          <Show when={kind === "pca" || kind === "cluster"}>
            <Show when={kind === "cluster"}>
              <label>Method</label><Pick value={o().method} set={v => put("method", v)} options={[["ward", "Hierarchical, Ward's linkage (recommended)"], ["average", "Hierarchical, average linkage"], ["complete", "Hierarchical, complete linkage"], ["kmeans", "k-means"]]} />
              <label>Clusters</label><N k="k" w={70} />
            </Show>
            <label>Scale</label><Check label="Scale each variable to SD 1 (recommended when the units differ)" value={o().scale !== false} set={v => put("scale", v)} />
            {/* 0.5.11 (B55) */}
            <Show when={kind === "pca"}><label>How many</label><Check label="Parallel analysis: keep the components that beat random data (Horn)" value={o().parallel !== false} set={v => put("parallel", v)} /></Show>
            <label /><span class="muted">The ticked data sets are the variables; each row is one sample. Rows with a missing value are left out.</span>
          </Show>
          <Show when={kind === "peaks"}>
            <Range l="Only X from" />
            <label>Baseline</label><span class="inline"><Pick value={o().baseline} set={v => put("baseline", v)} options={[["line", "Straight line from the first to the last point"], ["poly", "Polynomial under the data (curved backgrounds)"], ["als", "Asymmetric least squares (smooth, under the peaks)"], ["ball", "Rolling ball (a ball rolled along under the curve)"], ["anchors", "Through anchor points (found for you; drag them on the graph)"], ["min", "The lowest value"], ["none", "None (zero)"]]} />
              <Show when={o().baseline === "poly"}><span class="muted">order</span><N k="order" w={60} /></Show>
              {/* 0.4.64 (B47) */}
              <Show when={o().baseline === "als"}><span class="muted">smoothness</span><N k="lam" w={90} ph="100000" /><span class="muted">asymmetry</span><N k="p" w={70} ph="0.01" /></Show>
              <Show when={o().baseline === "ball"}><span class="muted">radius</span><N k="radius" w={60} ph="10" /><span class="muted">% of the graph</span></Show></span>
            <Show when={o().baseline === "anchors"}>
              <label>Anchors</label><span class="inline"><Pick value={o().interp ?? "smooth"} set={v => put("interp", v)} options={[["smooth", "A smooth curve through them"], ["line", "Straight lines between them"]]} />
                <Show when={!Object.keys(o().anchors ?? {}).length} fallback={<button class="btn sm" onClick={() => put("anchors", {})}>Find Them Again</button>}><span class="muted">how many</span><N k="anchorCount" w={60} ph="8" /></Show></span>
              <label /><p class="muted">The lowest point of each stretch of X, where there are no peaks. On the graph, drag a square to move it; right-click to add or delete one.</p>
            </Show>
            <label>Peaks</label><span class="inline"><Pick value={o().direction} set={v => put("direction", v)} options={[["up", "Maxima (peaks up)"], ["down", "Minima (dips, endotherms down)"]]} />
              <span class="muted">at least</span><N k="prominence" w={60} /><span class="muted">% of the range high</span></span>
            {/* 0.4.65 (B48) */}
            <label>Find them</label><span class="inline"><Pick value={o().find ?? "prominence"} set={v => put("find", v)} options={[["prominence", "As maxima above their surroundings"], ["deriv", "By the second derivative (shoulders and overlapping peaks too)"]]} />
              <span class="muted">or at</span><input placeholder="centres, e.g. 110, 140" style={{ width: "150px" }} value={o().centres ?? ""} onChange={e => put("centres", e.currentTarget.value)} /></span>
            <label>Fit</label><Pick value={o().fit} set={v => put("fit", v)} options={[["none", "No fit: heights, widths and areas from the data"], ["gauss", "Fit Gaussian peaks"], ["lorentz", "Fit Lorentzian peaks"], ["voigt", "Fit Voigt peaks"], ["pvoigt", "Fit pseudo-Voigt peaks"], ["emg", "Fit exponentially modified Gaussians (tailing)"], ["pearson7", "Fit Pearson VII peaks"], ["lognormal", "Fit log-normal peaks"], ["skewgauss", "Fit skewed Gaussians"]]} />
            <Show when={o().fit && o().fit !== "none"}>
              <label>Each peak's shape</label><span class="inline"><input placeholder="optional, e.g. gauss, lorentz, emg" style={{ flex: "1" }} value={o().shapes ?? ""} onChange={e => put("shapes", e.currentTarget.value)} /><Check label="Same width for all" value={!!o().sameWidth} set={v => put("sameWidth", v)} /></span>
              <label>Baseline in the fit</label><Pick value={o().fitBase ?? ""} set={v => put("fitBase", v)} options={[["", "Subtracted first (the baseline above)"], ["line", "A straight line, fitted with the peaks"], ["exp", "An exponential, fitted with the peaks"]]} />
              <label>Fixed parameters</label><input placeholder="optional, e.g. p2_center=61 (p1, p2… are the peaks; center, sigma, amplitude = area)" value={unpair(o().fixed)} onChange={e => put("fixed", pairs(e.currentTarget.value))} />
              <label>Limits</label><span class="inline"><span class="muted">at least</span><input placeholder="e.g. p1_sigma=0.5" style={{ width: "150px" }} value={unpair(o().lower)} onChange={e => put("lower", pairs(e.currentTarget.value))} /><span class="muted">at most</span><input placeholder="e.g. p1_amplitude=90" style={{ width: "150px" }} value={unpair(o().upper)} onChange={e => put("upper", pairs(e.currentTarget.value))} /></span>
            </Show>
          </Show>
          <Show when={kind === "thermal"}>
            <label>Curve</label><Pick value={o().mode} set={v => put("mode", v)} options={[["dsc", "DSC: heat flow against temperature"], ["tga", "TGA: mass against temperature"]]} />
            <Show when={o().mode !== "tga"}>
              <label>Peaks</label><Pick value={o().direction} set={v => put("direction", v)} options={[["down", "Endotherms down (the usual heat-flow sign)"], ["up", "Endotherms up"]]} />
              <label>Baseline</label><Pick value={o().baseline} set={v => put("baseline", v)} options={[["line", "Straight line from the first to the last point"], ["poly", "Polynomial under the curve"]]} />
              <label>Heating rate</label><span class="inline"><N k="rate" w={70} /><span class="muted">K/min, for the enthalpy (Y's unit in the table decides J/g or J)</span></span>
              {/* 0.6.40 (DP-003): for heat flow in W or mW (not per gram) */}
              <label>Sample mass</label><span class="inline"><N k="mass" w={70} /><span class="muted">mg, for J/g when Y is in W or mW</span></span>
            </Show>
            <label>Range</label><Range />
          </Show>
          <Show when={kind === "surface"}>
            <label>Model</label><Pick value={o().model} set={v => put("model", v)} options={[["plane", "Plane: z = b0 + b1·x + b2·y"], ["quad", "Quadratic surface (with its maximum, minimum or saddle)"], ["cubic", "Cubic surface"], ["gauss", "2D Gaussian peak (centre, height, widths)"]]} />
            <label /><span class="muted">{t.kind === "matrix" ? "Fits every Z of the matrix; the fit is drawn as dashed contours or a wireframe." : "Uses the first three ticked data sets as X, Y and Z, one point per row."}</span>
          </Show>
          <Show when={kind === "sn"}>
            {/* 0.4.34: which way the S–N line is fitted, explained under ? */}
            <label>Fit <Help k="snfit" /></label><Pick value={o().fit ?? "e739"} set={v => put("fit", v)} options={[["e739", "log N on log S, ASTM E739 (recommended)"], ["basquin", "log S on log N"]]} />
            <label>Run-outs</label><span class="inline"><span class="muted">cycles at or above</span><N k="runout" w={110} ph="none" /><span class="muted">did not fail: shown, not fitted</span></span>
            <label>Fatigue strength at</label><input value={o().at ?? ""} placeholder="e.g. 1e6, 1e7" onChange={e => put("at", e.currentTarget.value)} />
            <label /><Check label="Fit against reversals 2N (S = σ'f · (2N)^b) instead of cycles N" value={!!o().reversals} set={v => put("reversals", v)} />
          </Show>
          <Show when={kind === "signal"}>
            {/* 0.4.66 (E12): a region kept from the graph */}
            <Show when={o().xmin != null || o().xmax != null}><Range l="Only X from" /></Show>
            <label>Operation</label><Pick value={o().op} set={v => put("op", v)} options={[["fft", "Fourier spectrum (which frequencies the signal holds)"], ["cwt", "Wavelet scalogram (how the frequencies change over time)"], ["stft", "Spectrogram (short-time Fourier: frequencies over time)"], ["lowpass", "Low-pass filter (keep slow changes)"], ["highpass", "High-pass filter (keep fast changes)"], ["bandpass", "Band-pass filter (keep a range)"], ["resample", "Resample onto evenly spaced X"],
              ["envelope", "Envelope (Hilbert transform)"], ["xcorr", "Correlation (each against the first; one: autocorrelation)"], ["psd", "Power spectral density (Welch)"], ["snr", "Signal-to-noise ratio"], ["risefall", "Rise and fall time"],
              ["convolve", "Convolve (broaden by a response)"], ["deconvolve", "Deconvolve (remove a response)"], ["decimate", "Decimate (keep one point in q)"]]} />
            {/* 0.4.67 (B49) */}
            <Show when={o().op === "convolve" || o().op === "deconvolve"}>
              <label>Response</label><span class="inline"><Pick value={o().kernel ?? "gauss"} set={v => put("kernel", v)} options={[["gauss", "A Gaussian of width (FWHM, X units)"], ["set", "The last data set chosen"]]} />
                <Show when={o().kernel !== "set"}><N k="width" w={80} ph="10 points" /></Show>
                <Show when={o().op === "deconvolve"}><span class="muted">noise</span><N k="noise" w={70} ph="0.01" /></Show></span>
            </Show>
            <Show when={o().op === "psd"}><label>Segments</label><span class="inline"><N k="window" w={80} ph="256" /><span class="muted">points each: longer separates frequencies, shorter is smoother</span></span></Show>
            <Show when={o().op === "risefall"}><label>Between</label><span class="inline"><N k="lowpct" w={60} ph="10" /><span class="muted">% and</span><N k="highpct" w={60} ph="90" /><span class="muted">% of the way from the low to the high level</span></span></Show>
            <Show when={o().op === "decimate"}><label>Keep one in</label><N k="q" w={60} ph="2" /></Show>
            <Show when={o().op === "highpass" || o().op === "bandpass"}><label>Low cut-off</label><span class="inline"><N k="low" /><span class="muted">cycles per X unit</span></span></Show>
            <Show when={o().op === "lowpass" || o().op === "bandpass"}><label>High cut-off</label><span class="inline"><N k="high" /><span class="muted">cycles per X unit</span></span></Show>
            {/* 0.4.0 (B36): time–frequency pictures */}
            <Show when={o().op === "cwt" || o().op === "stft"}><label>Frequencies</label><span class="inline"><span class="muted">from</span><N k="low" ph="auto" /><span class="muted">to</span><N k="high" ph="auto" /><span class="muted">cycles per X unit (auto: two cycles over the record up to half the sampling rate)</span></span></Show>
            <Show when={o().op === "stft"}><label>Window</label><span class="inline"><N k="window" ph="auto" /><span class="muted">points: shorter follows fast changes, longer separates frequencies</span></span></Show>
            <Show when={o().op === "resample"}><label>Points</label><span class="inline"><N k="n" ph="as many" /><span class="muted">evenly spaced from the first to the last X</span></span></Show>
          </Show>
          <Show when={kind === "contingency"}>
            <label>2 × 2 tables</label><span class="stackr"><Check label="Yates' continuity correction on the chi-square test" value={!!o().yates} set={v => put("yates", v)} />
              <Check label="Diagnostic test: rows are test results (positive first), data sets the true state (yes first)" value={!!o().diagnostic} set={v => put("diagnostic", v)} /></span>
          </Show>
          <Show when={kind === "nonparam"}>
            <label>Test</label><Pick value={o().test} set={v => put("test", v)} options={[["mw", "Mann-Whitney (two independent groups)"], ["wilcoxon", "Wilcoxon matched pairs (paired)"], ["ks", "Kolmogorov-Smirnov (two distributions)"], ["kw", "Kruskal-Wallis with Dunn's test (three or more groups)"], ["friedman", "Friedman (repeated measures)"]]} />
            {/* 0.4.35: exact P values where they can be had, or the approximation; explained under ? */}
            <Show when={["mw", "wilcoxon", "ks"].includes(o().test ?? "mw")}><label>P value <Help k="exactp" /></label><Pick value={o().exactp ?? "exact"} set={v => put("exactp", v)} options={[["exact", "Exact (recommended)"], ["approx", "Approximation"]]} /></Show>
            <Brackets />
          </Show>
          <Show when={kind === "anova"}>
            <Show when={tab() === "model"}>
            <label>ANOVA <Help k="anovatype" /></label><Pick value={o().anova} set={v => put("anova", v)} options={[["ordinary", "Ordinary (equal SDs)"], ["welch", "Welch (unequal SDs)"], ["bf", "Brown-Forsythe (unequal SDs)"], ["bfm", "Brown-Forsythe with Mehrotra's correction (more cautious)"], ["rm", "Repeated measures (rows are subjects)"]]} />
            <Show when={o().anova === "rm"}><label /><Layout t={t} mode="oneway" sets={sets} /></Show>
            </Show>
            <Show when={tab() === "compare"}><Comparisons t={t} two={false} o={o} put={put} sets={sets} /></Show>
            <Show when={tab() === "model"}>
            <label /><Check label="Test for a linear trend across the groups (in their order)" value={!!o().trend} set={v => put("trend", v)} />
            <Bayes width />
            </Show>
            <Show when={tab() === "graph"}><Brackets /><label>Residuals</label><Check label="Residual plots on the results sheet (residuals, spread, normal QQ)" value={!!o().resplots} set={v => put("resplots", v)} /></Show>
          </Show>
          <Show when={kind === "correlation"}><Bayes />
            {/* 0.4.33: Spearman's P, two published ways, explained under ? */}
            <label>Rank correlations' P <Help k="spearmanp" /></label><Pick value={o().spearmanp ?? "exact"} set={v => put("spearmanp", v)} options={[["exact", "Exact (recommended)"], ["t", "t approximation"]]} /></Show>
          <Show when={kind === "correlation" && t.kind !== "column"}><label>Correlate</label><Pick value={o().between ? "1" : ""} set={v => put("between", !!v)} options={[["", "X with each data set's Y"], ["1", "The data sets with each other (row by row)"]]} /></Show>
          {/* 0.4.71 (B50): partial correlation */}
          <Show when={kind === "correlation" && (t.kind === "column" || t.kind === "multi" || !!o().between)}>{(() => {
            const held = () => String(o().control ?? "").split(",").map(s => s.trim()).filter(Boolean);
            const flip = (k: string, on: boolean) => put("control", (on ? [...held(), k] : held().filter(x => x !== k)).sort((a, b) => +a - +b).join(", "));
            return <><label>Hold constant</label><span class="inline"><For each={t.sets}>{(s, i) => <Check label={s.title || `Data set ${letter(i())}`} value={held().includes(String(i() + 1))} set={v => flip(String(i() + 1), v)} />}</For>
              <span class="muted">(partial correlation of the others)</span></span></>;
          })()}</Show>
          <Show when={kind === "distfit"}>{(() => {
            const ALL: [string, string][] = [["normal", "Normal"], ["lognormal", "Log-normal"], ["weibull", "Weibull"], ["gamma", "Gamma"], ["exponential", "Exponential"], ["logistic", "Logistic"], ["gumbel", "Gumbel"], ["birnbaum", "Birnbaum-Saunders (fatigue life)"], ["weibull3", "Weibull, 3-parameter"]];
            const on = () => (o().dists ?? ALL.slice(0, 7).map(a => a[0])) as string[]; // 0.7.7: the last two on request, as the engine
            return <><label>Distributions</label><span class="inline"><For each={ALL}>{([d, l]) => <Check label={l} value={on().includes(d)} set={v => put("dists", v ? [...on(), d] : on().filter(x => x !== d))} />}</For></span>
              <label>P values</label><span class="inline"><N k="mc" w={70} ph="199" /><span class="muted">bootstrap samples (0: none; more is finer but slower)</span></span></>;
          })()}</Show>
          <Show when={kind === "power"}>
            <label>Test</label><Pick value={o().test} set={v => put("test", v)} options={[["t2", "Unpaired t-test"], ["paired", "Paired t-test"], ["anova", "One-way ANOVA"], ["prop", "Two proportions (Cohen's h)"]]} />
            <label>Effect size</label><span class="inline"><N k="effect" ph="from the data" /><span class="muted">Cohen's d (f for ANOVA); empty = from the chosen data sets</span></span>
            <label>Power wanted</label><Pick value={String(o().power)} set={v => put("power", +v)} options={[["0.8", "80%"], ["0.85", "85%"], ["0.9", "90%"], ["0.95", "95%"]]} />
            <label>Or: power with n</label><span class="inline"><N k="n" ph="per group" /><span class="muted">empty = find the n you need</span></span>
          </Show>
          {/* 0.4.70 (A30): matrix tools */}
          <Show when={kind === "matrixtools"}>{(() => {
            const isM = t?.kind === "matrix", op = () => o().op || (isM ? "transpose" : "grid"), cols = gridColumns(t!);
            const M = (p2: { k: string; l: string }) => <><span class="muted">{p2.l}</span><N k={p2.k} w={80} ph="all" /></>;
            return <>
              <label>Tool</label><Pick value={op()} set={v => put("op", v)} options={isM ? [["transpose", "Transpose: swap X and Y"], ["flip", "Mirror"], ["rotate", "Rotate about the centre"], ["expand", "Expand: a finer grid, interpolated"],
                ["shrink", "Shrink: means of blocks"], ["crop", "Crop to a range of X and Y"], ["profile", "Profile: Z along a line (a new XY table)"]] : [["grid", "Grid scattered X, Y, Z points into a matrix"]]} />
              <Show when={op() === "grid"}>
                <label>X, Y and Z</label><span class="inline"><Pick value={String(o().x ?? "")} set={v => put("x", v)} options={[["", "X…"], ...cols]} /><Pick value={String(o().y ?? "")} set={v => put("y", v)} options={[["", "Y…"], ...cols]} /><Pick value={String(o().z ?? "")} set={v => put("z", v)} options={[["", "Z…"], ...cols]} /></span>
                <label>Between points</label><Pick value={o().method ?? "linear"} set={v => put("method", v)} options={[["linear", "Linear (flat triangles)"], ["cubic", "Cubic (smooth)"], ["nearest", "The nearest point"], ["rbf", "Radial basis (thin-plate spline; fills the whole grid)"]]} />
                <label>Grid</label><span class="inline"><N k="nx" w={60} ph="30" /><span class="muted">×</span><N k="ny" w={60} ph="30" /><span class="muted">cells</span>
                  <Show when={o().method === "rbf"}><span class="muted">smoothing</span><N k="smooth" w={60} ph="0" /></Show></span>
              </Show>
              <Show when={op() === "flip"}><label>Mirror</label><Pick value={o().axis ?? "x"} set={v => put("axis", v)} options={[["x", "Left to right (in X)"], ["y", "Top to bottom (in Y)"]]} /></Show>
              <Show when={op() === "rotate"}><label>Rotate</label><Pick value={String(o().angle ?? 90)} set={v => put("angle", +v)} options={[["90", "90° counterclockwise"], ["180", "180°"], ["270", "90° clockwise"]]} /></Show>
              <Show when={op() === "expand" || op() === "shrink"}><label>By</label><span class="inline"><N k="factor" w={60} ph="2" /><span class="muted">{op() === "expand" ? "times finer" : "× block averaged into one cell"}</span>
                <Show when={op() === "expand"}><Pick value={o().method ?? "linear"} set={v => put("method", v)} options={[["linear", "Linear"], ["cubic", "Cubic"]]} /></Show></span></Show>
              <Show when={op() === "crop"}><label>X</label><span class="inline"><M k="xmin" l="from" /><M k="xmax" l="to" /></span><label>Y</label><span class="inline"><M k="ymin" l="from" /><M k="ymax" l="to" /></span></Show>
              <Show when={op() === "profile"}><label>From</label><span class="inline"><M k="x0" l="X" /><M k="y0" l="Y" /></span><label>To</label><span class="inline"><M k="x1" l="X" /><M k="y1" l="Y" /></span>
                <label>Points</label><N k="n" w={70} ph="100" /><label /><p class="muted">Empty: from the first corner of the grid to the opposite one.</p></Show>
            </>;
          })()}</Show>
          {/* 0.4.68 (A28): reshaping tables */}
          <Show when={kind === "reshape"}>{(() => {
            const vars = (t?.sets ?? []).map((s, i) => [String(i + 1), s.title || `Variable ${i + 1}`] as [string, string]), long = t?.kind === "multi" || t?.kind === "sheet";
            return <>
              <label>Reshape</label><Pick value={o().op} set={v => put("op", v)} options={[["stack", "Stack: one row per value (wide → long)"], ...(long ? [["unstack", "Unstack: one data set per group (long → wide)"] as [string, string]] : []),
                ["split", long ? "Split: one table per group" : "Split: one table per data set"], ["reduce", "Reduce rows: every nth, or the mean of each n"], ["dedupe", "Remove duplicate rows"], ["fill", "Fill gaps: straight lines between neighbours"],
                ["rowstats", "Row statistics: N, mean, SD… of each row"], ["colstats", "Column statistics: one row per data set"], ["pivot", "Pivot table: rows × columns of a value"], ["join", "Join another table by a key column"], ["filter", "Filter rows by conditions"]]} />
              <Show when={long && (o().op === "unstack" || o().op === "split")}><label>Groups from</label><Pick value={String(o().group ?? "rows")} set={v => put("group", v)} options={[["rows", "The row titles"], ...vars]} /></Show>
              <Show when={o().op === "unstack"}>
                <label>Values in</label><Pick value={String(o().value || vars.length)} set={v => put("value", v)} options={vars} />
                <label>X from</label><Pick value={String(o().x ?? "")} set={v => put("x", v)} options={[["", "None: a column table, groups side by side"], ...vars]} />
              </Show>
              <Show when={o().op === "reduce"}><label>Rows</label><span class="inline"><Pick value={o().how ?? "every"} set={v => put("how", v)} options={[["every", "Keep one row in"], ["mean", "Average each block of"]]} /><N k="n" w={60} ph="2" /></span></Show>
              <Show when={o().op === "dedupe"}><label>Same when</label><Pick value={String(o().key ?? "")} set={v => put("key", v)} options={[["", "Every cell of the row is the same"], ...vars.map(([v, l]) => [v, `${l} is the same`] as [string, string])]} /></Show>
              <Show when={o().op === "fill"}><label /><Check label="Fill the ends too (with the nearest value)" value={!!o().ends} set={v => put("ends", v)} /></Show>
              {/* 0.4.69 (A29) */}
              <Show when={o().op === "pivot"}>{(() => { const keyed: [string, string][] = [["rows", "The row titles"], ...gridColumns(t!)]; return <>
                <label>Rows from</label><Pick value={String(o().rows ?? "rows")} set={v => put("rows", v)} options={keyed} />
                <label>Columns from</label><Pick value={String(o().cols ?? "")} set={v => put("cols", v)} options={[["", "Choose…"], ...keyed]} />
                <label>Cells</label><span class="inline"><Pick value={o().agg ?? "mean"} set={v => put("agg", v)} options={[["mean", "Mean"], ["sum", "Sum"], ["count", "Count"], ["median", "Median"], ["min", "Lowest"], ["max", "Highest"], ["sd", "SD"]]} /><span class="muted">of</span>
                  <Pick value={String(o().value ?? "")} set={v => put("value", v)} options={[["", "Choose…"], ...gridColumns(t!)]} /></span></>; })()}</Show>
              <Show when={o().op === "join"}>{(() => { const others = () => (out()?.project.tables ?? []).filter(x => x.id !== t?.id), u = () => others().find(x => x.id === +o().other); return <>
                <label>Join</label><Pick value={String(o().other ?? "")} set={v => put("other", v === "" ? "" : +v)} options={[["", "Choose a table…"], ...others().map(x => [String(x.id), x.name] as [string, string])]} />
                <label>Match</label><span class="inline"><Pick value={String(o().key ?? "rows")} set={v => put("key", v)} options={[["rows", "Row titles"], ...gridColumns(t!)]} /><span class="muted">with</span>
                  <Pick value={String(o().otherKey ?? "rows")} set={v => put("otherKey", v)} options={[["rows", "Row titles"], ...(u() ? gridColumns(u()!) : [])]} /></span>
                <label>Rows</label><Pick value={o().how ?? "inner"} set={v => put("how", v)} options={[["inner", "Only rows found in both"], ["left", "Every row of this table (empty where unmatched)"]]} /></>; })()}</Show>
              <Show when={o().op === "filter"}>{(() => {
                const RULES: [string, string][] = [["lt", "less than"], ["le", "at most"], ["gt", "greater than"], ["ge", "at least"], ["eq", "equal to"], ["ne", "not equal to"], ["in", "between"], ["out", "outside"]];
                const w = (i: number) => (o().where ?? [])[i] ?? ["", "gt", "", ""], setW = (i: number, j: number, v: string) => { const all = [w(0), w(1)].map(c => [...c]); all[i][j] = v; put("where", all); };
                const Row = (p2: { i: number }) => <span class="inline"><Pick value={String(w(p2.i)[0])} set={v => setW(p2.i, 0, v)} options={[["", p2.i ? "No second condition" : "Choose a column…"], ...gridColumns(t!)]} />
                  <Pick value={w(p2.i)[1]} set={v => setW(p2.i, 1, v)} options={RULES} /><input type="number" style={{ width: "90px" }} value={w(p2.i)[2]} onChange={e => setW(p2.i, 2, e.currentTarget.value)} />
                  <Show when={w(p2.i)[1] === "in" || w(p2.i)[1] === "out"}><span class="muted">and</span><input type="number" style={{ width: "90px" }} value={w(p2.i)[3]} onChange={e => setW(p2.i, 3, e.currentTarget.value)} /></Show></span>;
                return <><label>Keep rows where</label><Row i={0} /><label>and</label><Row i={1} /></>;
              })()}</Show>
            </>;
          })()}</Show>
          <Show when={kind === "transform"}>
            <label>X values</label><span class="inline"><Pick value={o().x} set={v => put("x", v)} options={FUNCS} /><Show when={o().x === "mul" || o().x === "add"}><span class="muted">k</span><N k="kx" w={80} /></Show></span>
            <label>Y values</label><span class="inline"><Pick value={o().y} set={v => put("y", v)} options={FUNCS} /><Show when={o().y === "mul" || o().y === "add"}><span class="muted">k</span><N k="ky" w={80} /></Show></span>
            <label>Baseline</label><span class="inline"><Pick value={o().baseline} set={v => put("baseline", v)} options={[["none", "Keep"], ["first", "Subtract the first value"], ["min", "Subtract the smallest value"], ["value", "Subtract a value"]]} /><Show when={o().baseline === "value"}><N k="base" w={80} /></Show></span>
            <label>Normalise</label><Pick value={o().normalize} set={v => put("normalize", v)} options={[["none", "No"], ["range", "0 % = smallest, 100 % = largest"], ["max", "100 % = largest"], ["first", "100 % = first value"]]} />
            <label>Replicates</label><Check label="Replace them by mean, SD and N" value={!!o().means} set={v => put("means", v)} />
          </Show>
          <Show when={kind === "frequency"}>
            <label>Bins</label><span class="inline"><Pick value={String(o().bins)} set={v => put("bins", v)} options={[["auto", "Automatic"], ...["5", "8", "10", "15", "20", "30"].map(x => [x, `${x} bins`] as [string, string])]} /><span class="muted">or width</span><N k="width" w={80} /></span>
            <label>Show</label><span class="inline"><Pick value={o().y} set={v => put("y", v)} options={[["count", "Counts"], ["percent", "Percentages"], ["fraction", "Fractions"]]} /><Check label="Cumulative" value={!!o().cumulative} set={v => put("cumulative", v)} /></span>
          </Show>
          <Show when={kind === "auc"}>
            <label>Baseline</label><span class="inline"><Pick value={o().baseline} set={v => put("baseline", v)} options={[["zero", "Y = 0"], ["line", "Straight line from the first to the last point"], ["first", "The first Y value"], ["min", "The smallest Y value"], ["value", "Y = a value"]]} /><Show when={o().baseline === "value"}><N k="base" w={80} /></Show></span>
            <Range />
          </Show>
          <Show when={kind === "smooth"}>
            <label>Smoothing</label><span class="inline"><Pick value={o().method} set={v => put("method", v)} options={[["sg", "Savitzky-Golay"], ["lowess", "LOWESS"], ["ma", "Moving average (adjacent points)"], ["median", "Moving median (spikes out, steps kept)"], ["percentile", "Moving percentile"], ["spline", "Smoothing spline"], ["none", "None"]]} />
              <Show when={["sg", "ma", "median", "percentile"].includes(o().method)}><span class="muted">window</span><N k="window" w={60} /></Show><Show when={o().method === "percentile"}><span class="muted">percentile</span><N k="pct" w={60} ph="50" /></Show><Show when={o().method === "sg"}><span class="muted">order</span><N k="order" w={50} /></Show><Show when={o().method === "lowess"}><span class="muted">fraction</span><N k="frac" w={60} /></Show><Show when={o().method === "spline"}><span class="muted">λ (empty = automatic)</span><input style={{ width: "80px" }} value={o().lam ?? ""} onChange={e => put("lam", e.currentTarget.value.trim())} /></Show></span>
            <label>Result</label><Pick value={o().mode} set={v => put("mode", v)} options={[["smooth", "The smoothed curve"], ["deriv1", "First derivative (slope)"], ["deriv2", "Second derivative"], ["integral", "Cumulative integral (area so far)"]]} />
            <Range />
          </Show>
          <Show when={kind === "tensile"}>
            <label>Strain is</label><Pick value={o().strain} set={v => put("strain", v)} options={[["abs", "Absolute (mm/mm)"], ["pct", "In percent"]]} />
            <label>Yield offset (%)</label><N k="offset" w={80} />
            <label>Modulus from strain</label><span class="inline"><input type="number" style={{ width: "100px" }} placeholder="auto" value={o().xmin ?? ""} onChange={e => put("xmin", optNum(e.currentTarget.value))} /><span class="muted">to</span>
              <input type="number" style={{ width: "100px" }} placeholder="auto" value={o().xmax ?? ""} onChange={e => put("xmax", optNum(e.currentTarget.value))} /><span class="muted">empty = 10–40 % of the UTS</span></span>
            <label /><p class="muted">X is strain; each replicate column of a data set is one specimen's stress.</p>
          </Show>
          <Show when={kind === "weibull"}><label>Method</label><Pick value={o().method} set={v => put("method", v)} options={[["mle", "Maximum likelihood (recommended, ISO 20501 / ASTM C1239)"], ["lr", "Linear regression of the Weibull plot"]]} /></Show>
          <Show when={kind === "linear"}>
            <label>Model</label><span class="inline"><Pick value={o().model} set={v => put("model", v)} options={[["line", "Straight line (least squares)"], ["origin", "Straight line through the origin"], ["poly", "Polynomial"], ["deming", "Deming (errors in X and Y)"]]} />
              <Show when={o().model === "poly"}><span class="muted">order</span><Pick value={String(o().order)} set={v => put("order", +v)} options={["2", "3", "4", "5", "6"]} /></Show></span>
            <Range /><Points />
            <label>Weighting</label><Pick value={o().weight} set={v => put("weight", v)} options={[["none", "None (ordinary least squares)"], ["1/y2", "1/Y² (relative errors)"], ["xpower", "1/X^k (the scatter grows as a power of X)"]]} />
            {o().weight === "xpower" && <><label>Power k</label><input type="number" step="0.1" style={{ width: "80px" }} title="The weight of each point is 1/X^k (0.7.5)" value={o().wpower ?? 1} onChange={e => { const v = +e.currentTarget.value; if (Number.isFinite(v) && v > 0) put("wpower", v); }} /></>}
            <label>Compare</label><Check label="Test whether the lines of the data sets differ (slopes, then intercepts)" value={!!o().compare} set={v => put("compare", v)} />
            <Show_ /><Unknowns />
          </Show>
          {/* 0.4.11 (B38): IC50 / EC50 */}
          <Show when={kind === "ic50"}>
            <label>Curve</label><Pick value={o().direction} set={v => put("direction", v)} options={[["auto", "From the data (falling: IC50, rising: EC50)"], ["inhibit", "Inhibition: the response falls (IC50)"], ["stimulate", "Stimulation: the response rises (EC50)"]]} />
            <label>Model</label><Pick value={o().model} set={v => put("model", v)} options={[["4", "4 parameters: Bottom, Top, IC50/EC50, Hill slope (variable slope)"], ["3", "3 parameters: the Hill slope fixed at 1 (few points)"]]} />
            <label>X</label><span class="inline"><Check label="X is log10 of the concentration" value={!!o().xlog} set={v => put("xlog", v)} />
              <span class="muted">unit</span><Pick value={o().unit} set={v => put("unit", v)} options={[["", "—"], ["M", "M"], ["mM", "mM"], ["µM", "µM"], ["nM", "nM"], ["pM", "pM"]]} /><span class="muted">(gives pIC50)</span></span>
            <label>Normalise</label><span class="inline"><Pick value={o().normalize} set={v => put("normalize", v)} options={[["none", "No: fit the responses as they are"], ["range", "0–100 % of each data set's own lowest and highest mean"], ["values", "0–100 % of control responses I type"]]} />
              <Show when={o().normalize === "values"}><span class="muted">0 % =</span><N k="zero" w={80} /><span class="muted">100 % =</span><N k="hundred" w={80} /></Show></span>
            <Show when={o().normalize !== "none"}><label /><Check label="Fix Bottom at 0 % and Top at 100 %" value={!!o().fix} set={v => put("fix", v)} /></Show>
            {/* 0.4.12 (B39) */}
            <label>Compare</label><Check label="Do the IC50s / EC50s of the data sets differ? (F test, and each one's ratio to the first)" value={!!o().compare} set={v => put("compare", v)} />
          </Show>
          <Show when={kind === "fit"}>
            <label>Model</label><ModelPick mine value={o().model} set={v => { const m = /^my:(\d+)$/.exec(v), f = m && (opts().fitFuncs ?? [])[+m[1]]; if (f) { put("model", "custom"); put("equation", `Y = ${f.equation.replace(/^\s*Y\s*=\s*/, "")}`); } else put("model", v); }} />
            <Show when={o().model === "custom"} fallback={<><label /><div class="inline"><Shape y={model()?.[5]} /><p class="muted eq">Y = {model()?.[2]}<br />{model()?.[3]}</p></div></>}>
              <label>Equation</label><span class="inline"><input class="mono" style={{ flex: "1" }} value={o().equation} onChange={e => put("equation", e.currentTarget.value)} /><button class="btn sm" title="Keep this equation under My functions, for any project" onClick={() => saveFunc(o().equation)}>Save as My Function…</button></span>
              <label /><p class="muted">Use X and any parameter names; exp, log (natural), log10, sqrt, sin, cos and ^ work. Example: Y = Ymax*(1 - exp(-k*X)).</p>
            </Show>
            <label>Starting values</label><span class="inline"><input placeholder={o().model === "custom" ? "optional: found by a search when left empty" : "optional, e.g. A=100, k=0.01"} value={unpair(o().init)} onChange={e => put("init", pairs(e.currentTarget.value))} />
              {/* 0.5.1 (B52): search many starting points (always for your own equation) */}
              <Check label="Try several starts" value={!!o().starts} set={v => put("starts", v ? 60 : 0)} /></span>
            <label>Fixed parameters</label><input placeholder="optional, e.g. C=0" value={unpair(o().fixed)} onChange={e => put("fixed", pairs(e.currentTarget.value))} />
            {/* 0.4.56 (B44) */}
            <label>Limits</label><span class="inline"><span class="muted">at least</span><input placeholder="e.g. k=0" style={{ width: "140px" }} value={unpair(o().min)} onChange={e => put("min", pairs(e.currentTarget.value))} /><span class="muted">at most</span><input placeholder="e.g. A=100" style={{ width: "140px" }} value={unpair(o().max)} onChange={e => put("max", pairs(e.currentTarget.value))} /></span>
            {/* 0.5.10 (B54): fit precision */}
            <label>Intervals</label><Pick value={o().ci ?? ""} set={v => put("ci", v)} options={[["", "Asymptotic (symmetric, from the standard errors)"], ["profile", "Profile likelihood (asymmetric, more accurate for curves)"]]} />
            <label>Outliers</label><span class="inline"><Pick value={o().outliers ?? ""} set={v => put("outliers", v)} options={[["", "Keep every point"], ["remove", "Find them with a robust fit and leave them out"]]} />
              <Show when={o().outliers === "remove"}><span class="muted">Q</span><input type="number" min="0.1" max="10" step="0.1" style={{ width: "70px" }} value={o().q ?? 1} onChange={e => put("q", +e.currentTarget.value || 1)} /><span class="muted">% (false discovery rate)</span></Show></span>
            <label>Bootstrap</label><span class="inline"><input type="number" min="0" max="5000" step="100" style={{ width: "80px" }} value={o().boot ?? 0} onChange={e => put("boot", Math.max(0, Math.min(5000, +e.currentTarget.value || 0)))} /><span class="muted">resamples of the residuals for each parameter's 95 % interval (0 = none; 1000 is usual)</span></span>
            <label>Precision</label><span class="inline"><Check label="Hougaard's skewness of each parameter" value={!!o().hougaard} set={v => put("hougaard", v)} /><Check label="Compare each parameter between the data sets" value={!!o().pcompare} set={v => put("pcompare", v)} /></span>
            <label>Global fit</label><span class="inline"><input placeholder="shared parameters, e.g. k" value={o().shared ?? ""} onChange={e => put("shared", e.currentTarget.value)} /><span class="muted">one value for every data set, and an F test of whether it differs</span></span>
            <label>Compare with</label><span class="inline"><ModelPick none="No second model" value={o().model2 ?? ""} set={v => put("model2", v)} />
              <Show when={o().model2 === "custom"}><input class="mono" placeholder="Y = …" value={o().equation2 ?? ""} onChange={e => put("equation2", e.currentTarget.value)} /></Show></span>
            <Range /><Points />
            <label>Weighting</label><Pick value={o().weight} set={v => put("weight", v)} options={[["none", "None (ordinary least squares)"], ["1/y2", "1/Y² (relative errors: the scatter grows with Y)"], ["1/y", "1/Y (Poisson: counts)"], ["sd", "1/SD² (the SD at each X; fits the means)"], ["xpower", "1/X^k (the scatter grows as a power of X)"]]} />
            {o().weight === "xpower" && <><label>Power k</label><input type="number" step="0.1" style={{ width: "80px" }} title="The weight of each point is 1/X^k (0.7.5)" value={o().wpower ?? 1} onChange={e => { const v = +e.currentTarget.value; if (Number.isFinite(v) && v > 0) put("wpower", v); }} /></>}
            {/* 0.4.62 (B46) */}
            <label>Errors in X</label><span class="inline"><Pick value={o().xerr ?? ""} set={v => put("xerr", v)} options={[["", "No: X is exact (ordinary least squares)"], ["odr", "Yes: X and Y both have errors (orthogonal distance)"]]} />
              <Show when={o().xerr === "odr"}><span class="muted">SD of X ÷ SD of Y</span><N k="xyratio" w={70} /></Show></span>
            <Show_ /><Unknowns />
          </Show>
          <Show when={kind === "implicit"}>
            <label>Curve</label><Pick value={o().model} set={v => put("model", v)} options={[["circle", "Circle: (X − x0)² + (Y − y0)² = r²"], ["ellipse", "Ellipse: centre x0, y0; half-axes a, b; angle theta"], ["custom", "Your own equation in X and Y…"]]} />
            <Show when={o().model === "custom"}>
              <label>Equation</label><input class="mono" value={o().equation} onChange={e => put("equation", e.currentTarget.value)} />
              <label /><p class="muted">Any equation in X and Y, with parameters: X^2/a^2 + Y^2/b^2 = 1, or Y^2 = a*X^3 + b*X. Each point counts by its distance from the curve.</p>
            </Show>
            <label>Starting values</label><input placeholder="optional, e.g. a=2, b=1" value={unpair(o().init)} onChange={e => put("init", pairs(e.currentTarget.value))} />
          </Show>
          <Show when={kind === "arrhenius"}>
            <label>X is temperature in</label><Pick value={o().tunit} set={v => put("tunit", v)} options={[["C", "°C"], ["K", "kelvin"]]} />
            <label>Activation energy in</label><Pick value={o().eunit} set={v => put("eunit", v)} options={["kJ/mol", "eV", "kcal/mol", "J/mol"]} />
            <Range /><Points />
            <label>On the graph</label><Check label="Show Ea on the graph" value={o().label !== false} set={v => put("label", v)} />
          </Show>
        </div>
        {/* 0.4.22 (#61): what will be done, in plain words */}
        <Show when={tabbed}><Plan t={t} two={kind === "twoway"} o={o} sets={sets} /></Show>
        <p class="muted">The result stays linked to “{t.name}”: change a value and it updates.{draws(kind, t) ? (KINDS[kind][2] === "brackets" ? " Significance brackets are drawn on the table's graphs." : " The fitted curve is drawn on the table's graphs.") : ""}{kind === "transform" || kind === "frequency" || kind === "smooth" || kind === "reshape" || kind === "matrixtools" ? " Make it a new data table from the results." : kind === "peaks" ? " The baseline-corrected data become a new data table from the results (Corrected data)." : ""}</p>
      </Dialog>
    );
  });
};

const tsv = (t: { columns: string[]; rows: string[][] }) => [t.columns, ...t.rows].map(r => r.join("\t")).join("\n");
/** 0.6.41 (DP-011): the same table with every number at full precision (a cell that is not one number as shown). */
const tsvFull = (t: { columns: string[]; rows: string[][]; values?: (number | null)[][] }) =>
  [t.columns, ...t.rows.map((r, i) => r.map((c, j) => { const v = t.values?.[i]?.[j]; return v === null || v === undefined ? c : String(v); }))].map(r => r.join("\t")).join("\n");
/** A cell's full value for its tooltip, when the text shows it rounded. */
const fullOf = (tb: { values?: (number | null)[][] }, i: number, j: number, shown: string) => { const v = tb.values?.[i]?.[j]; return v === null || v === undefined || String(v) === shown.replace("−", "-") ? undefined : String(v); };
const ICON: Record<string, string> = { true: "✓", false: "⚠", null: "ℹ" };

/** The results sheet of the open analysis. */
export const ResultsView = (p: { a: Analysis }) => {
  const [r, setR] = createSignal<Result | null>(null), [err, setErr] = createSignal(""), [tab, setTab] = createSignal("Summary");
  // 0.4.36 (full check, step 4): only the latest request is shown, as for graphs: after two quick edits a slower
  // earlier reply no longer replaces the newer result
  let n = 0;
  createEffect(on(() => [p.a.id, out()?.rev], () => { const k = ++n; invoke<Result>("result", { id: p.a.id }).then(x => { if (k !== n) return; setR(x); setErr(""); if (!x.tabs.some(t => t.name === tab())) setTab(x.tabs[0]?.name ?? "Summary"); }).catch(e => { if (k === n) setErr(String(e)); }); }));
  const t = () => P().tables.find(x => x.id === p.a.table);
  const graphs = () => P().graphs.filter(g => g.table === p.a.table);
  const copy = (text: string, what: string) => call("copy_text", { text }).then(() => toast(`${what} copied.`, true));
  const code = () => openDialog(() => <Dialog title="Python code"><p class="muted">The same calculation in Python (numpy, SciPy, statsmodels, lmfit), to check it outside Datum Plot.</p><pre class="code">{r()?.code}</pre>
    <p><button class="btn sm" onClick={() => copy(r()!.code, "Code")}>Copy</button></p></Dialog>);
  return (
    <section class="rview">
      <div class="rhead"><Icon n="results" /><b>{p.a.name}</b><Help k="results" /><span class="muted">of <a onClick={() => open("data", p.a.table)}>{t()?.name}</a></span><span class="grow" />
        <Show when={r()?.cells.length}><button class="btn sm pri" onClick={() => act({ Exclude: { table: p.a.table, cells: r()!.cells, on: true } }).then(ok => ok && toast("Outliers excluded. They stay in the table in blue.", true))}>Exclude {r()!.cells.length} outlier{r()!.cells.length > 1 ? "s" : ""}</button></Show>
        <Show when={r()?.table}><button class="btn sm pri" title="A new data table (with its graph) from these values" onClick={() => act({ NewTable: { table: r()!.table, graph: r()!.graph ?? {} } }).then(ok => { if (ok) { const ts = out()!.project.tables; open("data", ts[ts.length - 1].id); toast("New data table made from the result.", true); } })}>New table from result</button></Show>
        {/* 0.4.68 (A28): Split makes several */}
        <Show when={(r()?.tables?.length ?? 0) > 1}><button class="btn sm" title="Every table of the result, each with its graph" onClick={async () => { let n = 0; for (const tb of r()!.tables!) if (await act({ NewTable: { table: tb, graph: {} } })) n++; if (n) toast(`${n} new data tables made from the result.`, true); }}>All {r()!.tables!.length} tables</button></Show>
        <Show when={draws(p.a.kind, t())}><For each={graphs()}>{g => <Check label={`Show on ${g.name}`} value={g.settings.overlays.includes(p.a.id)} set={v => act({ Overlay: { graph: g.id, analysis: p.a.id, on: v } })} />}</For></Show>
        <button class="btn sm" onClick={() => analysisDialog(p.a.kind, t(), p.a)}>Change…</button><button class="btn sm" onClick={code}>Python code</button>
      </div>
      <Show when={r()} fallback={<div class="gwait">{err() || "Calculating…"}</div>}>{res => (
        <div class="rbody">
          <div class="rmain">
            <Tabs tabs={res().tabs.map(x => [x.name, x.name] as [string, string])} on={tab()} set={setTab} />
            <For each={res().tabs.find(x => x.name === tab())?.tables ?? []}>{tb => (
              <div class="rtable"><div class="rtt"><b>{label(tb.title)}</b><button class="btn sm" title="Copy as a table for a spreadsheet or a document" onClick={() => copy(tsv(tb), "Table")}>Copy</button>
                <Show when={tb.values}><button class="btn sm" title="Copy with every number at full precision, for calculations in a spreadsheet" onClick={() => copy(tsvFull(tb), "Table")}>Copy full precision</button></Show></div>
                <table class="tbl"><thead><tr><For each={tb.columns}>{c => <th title={meaning(c.trim()) || undefined}>{label(c)}</th>}</For></tr></thead>
                  <tbody><For each={tb.rows}>{(row, ri) => <tr><For each={row}>{(c, i) => <td classList={{ r: i() > 0, sub: i() === 0 && c.startsWith("  ") }} title={i() === 0 ? meaning(c.trim()) || undefined : fullOf(tb, ri(), i(), c)}>{label(c)}</td>}</For></tr>}</For></tbody></table></div>
            )}</For>
            <Show when={tab() === res().tabs[0]?.name && res().plots.length}><div class="rplots"><For each={res().plots}>{pl => <figure><img src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgText(pl.svg, !!opts().langGraphs))}`} /><figcaption>{label(pl.title)}</figcaption></figure>}</For></div></Show>
          </div>
          <aside class="explain">
            <h4>Answer</h4><p class="ans">{tx(res().answer)}</p>
            <Show when={res().checks.length}><h4>Checks</h4><ul class="checks"><For each={res().checks}>{([ok, text]) => <li classList={{ ok: ok === true, bad: ok === false }}><i>{ICON[String(ok)]}</i>{tx(text)}</li>}</For></ul></Show>
            <h4>Methods</h4><p class="small">{res().methods}</p><button class="btn sm" onClick={() => copy(res().methods + (res().legend ? `\n\n${res().legend}` : ""), "Methods text")}>Copy methods text</button>
            <Show when={res().legend}><h4>Figure legend</h4><p class="small">{res().legend}</p></Show>
          </aside>
        </div>
      )}</Show>
    </section>
  );
};

/** The Results section: the open analysis, or what results are when there are none yet. */
export const ResultsPage = () => {
  const a = () => P().analyses?.find(x => x.id === item().id);
  return (
    <Show when={a()} fallback={<Empty icon="results" title="Results">
      <p>Results are the answers of analyses: statistics, t-tests and ANOVA, regression and curve fits, tensile, Weibull and Arrhenius analyses, transforms and more. Each stays linked to its table and updates when the data change.</p>
      <p><button class="btn pri" onClick={() => import("./roadmap").then(m => m.analyze())}>Analyze…</button></p>
    </Empty>}>{x => <For each={[x().id]}>{() => <ResultsView a={a()!} />}</For>}</Show>
  );
};
