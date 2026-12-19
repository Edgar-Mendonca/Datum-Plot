// The whole app laid out: galleries for new tables, analyses and graph types, a card for every
// feature that is not built yet, the Roadmap page, and File › Import.
import { tx } from "./i18n";
import { For, Show, createSignal, createMemo, createEffect } from "solid-js";
import { FEATURES, AREAS, RELEASES, feature, ready, VERSION_NOW } from "./features";
import { openDialog, closeDialog, call, act, out, setOut, open, toast, setBackstage, curTable } from "./store";
import { analysisDialog, BY_ID } from "./results";
import { Dialog, Pick, Check, Icon } from "./ui";
import { C } from "./cmds";
import { shown, moduleNames } from "./modules";
import { num } from "./api";
import { dateKind } from "./cells";

const rel = (r: string) => `${r.length === 3 ? `${r}.0` : r}`;
export const Chip = (p: { id: string }) => { const f = feature(p.id)!; return ready(p.id) ? <span class="chip ok">Ready</span> : <span class="chip soon" title={RELEASES[f[2]]}>In {rel(f[2])}</span>; };

/** What a feature that is not built yet will do, and when it comes. */
export const soon = (id: string) => openDialog(() => {
  const f = feature(id);
  if (!f) return <Dialog title="Coming later"><p>This feature is planned.</p></Dialog>;
  return (
    <Dialog title={f[1]} extra={<button class="btn" onClick={() => { closeDialog(); setBackstage("roadmap"); }}>Whole roadmap</button>}>
      <div class="soonbox"><span class="fid">{f[0]}</span><Chip id={f[0]} /></div>
      <p>{f[3]}</p>
      <p class="muted">{ready(id) ? "Available now." : `Arrives in Datum Plot ${rel(f[2])}: ${RELEASES[f[2]]}.`}{f[4] ? ` Built on ${f[4]}.` : ""}</p>
    </Dialog>
  );
});

/** Help › Roadmap: every feature, what it does and when it comes. */
export const RoadmapPage = () => {
  const [q, setQ] = createSignal(""), [r, setR] = createSignal("all");
  const list = createMemo(() => FEATURES.filter(f => (r() === "all" || (r() === "ready" ? ready(f[0]) : f[2] === r())) && (f[0] + f[1] + f[3] + f[4]).toLowerCase().includes(q().toLowerCase())));
  const done = FEATURES.filter(f => ready(f[0])).length;
  return (
    <div class="roadmap"><h1>Roadmap</h1>
      <p class="muted">Everything Datum Plot will do, in the order it is being built. {done} of {FEATURES.length} features are ready in {VERSION_NOW}. Planned commands already have their place in the ribbon; clicking one tells you when it arrives.</p>
      <div class="rmbar"><input class="find" placeholder="Search features (e.g. regression, peaks, import)" value={q()} onInput={e => setQ(e.currentTarget.value)} />
        <Pick value={r()} set={setR} options={[["all", "All releases"], ["ready", "Ready now"], ...Object.entries(RELEASES).filter(([k]) => k !== "0.1").map(([k, v]) => [k, `${rel(k)} · ${v}`] as [string, string])]} /></div>
      <div class="rmrel"><For each={Object.entries(RELEASES)}>{([k, v]) => <div classList={{ now: k === VERSION_NOW || k === "0.1" }}><b>{rel(k)}</b><span>{v}</span><small>{FEATURES.filter(f => f[2] === k).length} features</small></div>}</For></div>
      <For each={Object.entries(AREAS)}>{([a, name]) => { const fs = () => list().filter(f => f[0].replace(/\d+/, "") === a); return <Show when={fs().length}>
        <h2>{a} · {name}</h2>
        <table class="tbl rmtbl"><tbody><For each={fs()}>{f => <tr><td class="fid">{f[0]}</td><td><b>{f[1]}</b><div class="muted">{f[3]}</div></td><td class="lib">{f[4]}</td><td><Chip id={f[0]} /></td></tr>}</For></tbody></table>
      </Show>; }}</For>
    </div>
  );
};

/** A gallery: categories on the left, choices in the middle, details on the right. */
type Choice = { id: string; name: string; icon: string; desc: string; group: string; key?: string };
const Gallery = (p: { title: string; help?: string; items: Choice[]; ok: string; run: (c: Choice) => void | Promise<unknown>; first?: string }) => {
  const groups = [...new Set(p.items.map(i => i.group))];
  const [g, setG] = createSignal(p.items.find(i => i.id === p.first)?.group ?? groups[0]), [sel, setSel] = createSignal(p.items.find(i => i.id === p.first) ?? p.items[0]);
  const ok = () => { const f = feature(sel().id); if (f && !ready(f[0])) { soon(f[0]); return false; } p.run(sel()); };
  return (
    <Dialog title={p.title} help={p.help} wide okText={ready(sel().id) ? p.ok : `In ${rel(feature(sel().id)?.[2] ?? "")}`} ok={ok}>
      <div class="gal">
        <nav><For each={groups}>{x => <button classList={{ on: g() === x }} onClick={() => { setG(x); setSel(p.items.find(i => i.group === x)!); }}>{x}</button>}</For></nav>
        <div class="galitems"><For each={p.items.filter(i => i.group === g())}>{c => <button class="galitem" classList={{ on: sel() === c, soon: !ready(c.id) }} onClick={() => setSel(c)} onDblClick={() => { if (ok() !== false) closeDialog(); }}>
          <Icon n={c.icon} size={26} /><b>{c.name}</b><Chip id={c.id} /></button>}</For></div>
        <aside><h3>{sel().name}</h3><p>{sel().desc}</p><p class="muted">{feature(sel().id)?.[3]}</p><Show when={feature(sel().id)?.[4]}><p class="muted small">Python: {feature(sel().id)![4]}</p></Show></aside>
      </div>
    </Dialog>
  );
};

const TABLES: Choice[] = [
  { id: "A1", name: "XY", icon: "xy", group: "Data tables", desc: "X values (time, dose, strain, temperature…) and one or more Y data sets with replicates. Graphs as points and lines; regression and curve fitting." },
  { id: "A2", name: "Column", icon: "sheet", group: "Data tables", desc: "Each column is a group (Control, Treated…). Compare groups with t-tests and ANOVA; dot plots, bars, box plots." },
  { id: "A3", name: "Grouped", icon: "table", group: "Data tables", desc: "Two factors: rows and data sets. Two-way ANOVA and grouped bars." },
  { id: "A4", name: "Contingency", icon: "grid", group: "Data tables", desc: "Counts of outcomes per group. Chi-square and Fisher's exact test." },
  { id: "A5", name: "Survival", icon: "line", group: "Data tables", desc: "One row per subject: the time in X, and 1 (event, failure) or 0 (censored: still going at the end) in its group's column. Kaplan-Meier curves and the log-rank test." },
  { id: "A6", name: "Parts of whole", icon: "dash", group: "Data tables", desc: "Fractions of a total, such as phase or composition fractions." },
  { id: "A7", name: "Many variables", icon: "cols", group: "Data tables", desc: "One row per sample with many measured properties. Multiple regression and a correlation matrix; graphs put the first variable on X." },
  { id: "A8", name: "Nested", icon: "group", group: "Data tables", desc: "Each group's sub-columns are its subgroups (batches, animals), with replicates down the rows. Nested t-test and one-way ANOVA." },
  { id: "A9", name: "Worksheet", icon: "sheet", group: "Worksheets and 3D", desc: "Free columns, each with a role (X, Y, Y error or not plotted), a long name, units and a comment, and optional column formulas. For raw instrument data." },
  { id: "A10", name: "Matrix", icon: "grid", group: "Worksheets and 3D", desc: "Z values on an X–Y grid: X down the first column, Y values as the column titles. Contour maps, heat maps and 3D surfaces; surface fits." },
];
/** File › New table: every table type; XY is ready. */
export const newTable = () => openDialog(() => <Gallery title="New Data Table" help="newtable" items={TABLES} ok="Create" run={c => C.newTable(c.id === "A2" ? "column" : c.id === "A3" ? "grouped" : c.id === "A4" ? "contingency" : c.id === "A6" ? "parts" : c.id === "A7" ? "multi" : c.id === "A5" ? "survival" : c.id === "A8" ? "nested" : c.id === "A9" ? "sheet" : c.id === "A10" ? "matrix" : undefined)} />);

const ANALYSES: Choice[] = [
  { id: "B56", name: "Time series", icon: "curve", group: "Statistics", desc: "Autocorrelation with the Ljung-Box test, an ARIMA model with its forecast and 95 % interval, or a seasonal decomposition into trend, season and remainder." },
  { id: "B1", name: "Descriptive statistics", icon: "sigma", group: "Statistics", desc: "Summarise each data set." },
  { id: "B2", name: "Normality tests", icon: "check", group: "Statistics", desc: "Is the data consistent with a normal distribution?" },
  { id: "B3", name: "Outliers", icon: "exclude", group: "Statistics", desc: "Find values that do not belong." },
  { id: "A6", name: "Fractions of total", icon: "dash", group: "Statistics", desc: "Each part as a percentage of its whole, with 95% confidence intervals for counts." },
  { id: "D4", name: "Frequency distribution", icon: "table", group: "Statistics", desc: "Histogram and cumulative distribution of the values." },
  { id: "A18", name: "Data checks", icon: "check", group: "Statistics", desc: "Look for missing X values, missing N, typing mistakes and values a log axis cannot show." },
  { id: "A15", name: "Transform", icon: "fx", group: "Statistics", desc: "A new table of transformed values: log, 1/X, °C → K, baseline subtracted, normalised." },
  { id: "A28", name: "Reshape", icon: "table", group: "Statistics", desc: "Stack (one row per value) or unstack (one data set per group), split by a group, reduce rows, remove duplicates, fill gaps." },
  { id: "B51", name: "MANOVA", icon: "table", group: "Statistics", desc: "Do the groups differ on several variables taken together? Pillai, Wilks, Hotelling-Lawley and Roy, and each variable's ANOVA." },
  { id: "B51d", name: "Discriminant analysis", icon: "cols", group: "Statistics", desc: "The combinations of variables that separate the groups, and how well they classify the rows." },
  { id: "B51f", name: "Factor analysis", icon: "group", group: "Statistics", desc: "Hidden factors behind many variables: loadings, uniquenesses and whether that many factors are enough. (Stepwise regression: Multiple › Choose predictors.)" },
  { id: "B50", name: "Distribution fit", icon: "curve", group: "Statistics", desc: "Fit normal, log-normal, Weibull, gamma, exponential, logistic and Gumbel distributions; compare them by AIC, with Kolmogorov-Smirnov and Anderson-Darling tests and a Q–Q plot. (Partial correlation: Correlation › Hold constant.)" },
  { id: "A30", name: "Matrix tools", icon: "grid", group: "Statistics", desc: "Grid scattered X, Y, Z points into a matrix (linear, cubic, nearest, radial basis); transpose, mirror, rotate, expand, shrink, crop; Z along a line." },
  { id: "A29", name: "Pivot, join and filter", icon: "table", group: "Statistics", desc: "Pivot tables, joining another table by a key column, row and column statistics, and rows filtered by conditions, each as a new table." },
  { id: "B9", name: "Linear regression", icon: "line", group: "Regression and fitting", desc: "Fit a straight line (or a polynomial) and get slope, intercept, R² with confidence intervals; compare lines." },
  { id: "B10", name: "Nonlinear curve fit", icon: "curve", group: "Regression and fitting", desc: "Fit an equation from the model library or your own." },
  { id: "B38", name: "IC50 / EC50 (dose-response)", icon: "curve", group: "Regression and fitting", desc: "Fit dose-response curves and get each compound's IC50 or EC50 with its 95% CI, the Hill slope and pIC50; X as concentration or log concentration; normalise to 0–100 %." },
  { id: "B12", name: "Global fit and model comparison", icon: "curve", group: "Regression and fitting", desc: "Share parameters between data sets; choose between two models." },
  { id: "B46", name: "Implicit curve fit", icon: "curve", group: "Regression and fitting", desc: "Fit a circle, an ellipse or any equation f(X, Y) = 0 by each point's distance from the curve. (Errors in X as well as Y: Curve Fit › Errors in X.)" },
  { id: "B13", name: "Interpolate a standard curve", icon: "xy", group: "Regression and fitting", desc: "Read unknown samples off a calibration curve." },
  { id: "B28", name: "Arrhenius / activation energy", icon: "log", group: "Regression and fitting", desc: "Rates at several temperatures give the activation energy and the pre-factor." },
  { id: "B14", name: "Area under the curve", icon: "graph", group: "Regression and fitting", desc: "Total area, positive and negative areas and peaks above a baseline (DSC enthalpy, AUC)." },
  { id: "B57", name: "Differential-equation fit", icon: "curve", group: "Regression and fitting", desc: "Fit dY/dX = f(X, Y): kinetics, growth, pharmacokinetics, solved numerically at each step of the fit." },
  { id: "B57", key: "B57s", name: "Segmented regression", icon: "line", group: "Regression and fitting", desc: "A broken line with one to three fitted breakpoints, each segment's slope, and a test of the bend." },
  { id: "B57", key: "B57c", name: "Convolution fit", icon: "curve", group: "Regression and fitting", desc: "A model blurred by the instrument: a Gaussian response of fitted width, or a measured one." },
  { id: "B57", key: "B57r", name: "Fit and rank models", icon: "sigma", group: "Regression and fitting", desc: "Every library model fitted at once and ranked by AICc, with Akaike weights." },
  { id: "B14", key: "B14s", name: "Smooth, derivative, integral", icon: "curve", group: "Regression and fitting", desc: "Savitzky-Golay, LOWESS or moving-average smoothing; first and second derivatives; cumulative integral." },
  { id: "B59", name: "Classification", icon: "group", group: "Machine learning", desc: "Learn each row's group from the other variables (support vector machine, random forest or k-nearest neighbours): cross-validated accuracy, the confusion matrix, which predictors matter and the decision regions." },
  { id: "K7", name: "Light curve", icon: "curve", group: "Astronomy", desc: "The period of a variable star or planet transit: a weighted Lomb-Scargle periodogram, the period with its error, the false-alarm probability and the folded light curve." },
  // 0.6.2 (B60)
  { id: "B60", name: "Machine learning regression", icon: "curve", group: "Machine learning", desc: "Predict a number from other columns with a random forest or a neural network: cross-validated R², RMSE and MAE beside least squares, which predictors matter, predicted vs measured." },
  { id: "B60", key: "B60r", name: "Redundancy analysis", icon: "group", group: "Machine learning", desc: "How much of several responses a set of explanatory variables explains: constrained and unconstrained variance, permutation tests of the model and each axis, a triplot." },
  { id: "B60", key: "B60p", name: "Predict new rows", icon: "table", group: "Machine learning", desc: "Apply a regression or classification model to a table of new rows with the same predictors." },
  { id: "K5", name: "Calibration", icon: "line", group: "Analytical chemistry", desc: "A calibration line (or curve) from standards, LOD and LOQ, and the unknown samples' concentrations with their 95 % intervals, flagged outside the calibrated range." },
  { id: "B27", name: "Tensile test", icon: "line", group: "Materials", desc: "Young's modulus, 0.2 % offset yield, UTS, elongation at break and toughness of each specimen, with mean ± SD." },
  { id: "B29", name: "Weibull analysis", icon: "sigma", group: "Materials", desc: "Weibull modulus and characteristic strength (maximum likelihood or regression) with the Weibull plot." },
  { id: "B4", name: "t-tests", icon: "err", group: "Compare groups", desc: "Compare two groups' means: unpaired, paired, ratio or one-sample." },
  { id: "B5", name: "Nonparametric tests", icon: "err", group: "Compare groups", desc: "Compare groups without assuming a normal distribution." },
  { id: "B6", name: "One-way ANOVA", icon: "table", group: "Compare groups", desc: "Compare three or more groups." },
  { id: "B37", name: "Bayesian tests", icon: "err", group: "Compare groups", desc: "Bayes factors beside the P values of t-tests, one-way ANOVA and correlation: how strongly the data favour a difference, or no difference." },
  { id: "B7", name: "Multiple comparisons", icon: "list", group: "Compare groups", desc: "Which groups differ after ANOVA: Tukey, Dunnett, Holm-Šidák…" },
  { id: "B8", name: "Effect sizes", icon: "sigma", group: "Compare groups", desc: "Cohen's d and Hedges' g with the t-test; η² and ω² with ANOVA." },
  { id: "B53", name: "N-way ANOVA", icon: "table", group: "Compare groups", desc: "Any number of factors, each a variable of a multiple-variable table, with their interactions, partial η² and ω², and the cell means." },
  { id: "B15", name: "Two-way ANOVA", icon: "table", group: "Compare groups", desc: "Two factors at once, such as alloy and temperature." },
  { id: "B35", key: "B35c", name: "Control chart", icon: "line", group: "Quality", desc: "Individuals, X̄–R, X̄–S or p charts with 3σ limits, rule checks and process capability (Cp, Cpk)." },
  { id: "K6", name: "Process assessment", icon: "sigma", group: "Quality", desc: "Control chart, capability histogram, normal probability plot and Cp, Cpk, Pp, Ppk, Cpm with parts per million outside the specification, and how every number was found." },
  { id: "B35", key: "B35d", name: "Factorial analysis", icon: "table", group: "Quality", desc: "Effects of two-level factors on a response, with a Pareto chart and main-effect plot. Analyze › New Design makes the table." },
  { id: "B34", key: "B34a", name: "Three-way ANOVA", icon: "table", group: "Compare groups", desc: "Three factors at once: rows, and data sets named by two levels (“Young / Drug”)." },
  { id: "B34", key: "B34b", name: "ANCOVA", icon: "line", group: "Compare groups", desc: "Compare groups while allowing for a covariate (X): adjusted means and parallel lines." },
  { id: "B34", key: "B34c", name: "Agreement (kappa, McNemar)", icon: "grid", group: "Relationships", desc: "Two ratings of the same items: Cohen's kappa (weighted for ordered categories) and McNemar's or Bowker's test." },
  { id: "B34", key: "B34d", name: "Bootstrap confidence intervals", icon: "sigma", group: "Statistics", desc: "Confidence intervals of the mean, median or SD without assuming a distribution (BCa)." },
  { id: "B34", key: "B34s", name: "Spline fit", icon: "curve", group: "Regression and fitting", desc: "A smoothing spline through the data, its smoothness chosen automatically." },
  { id: "B33", name: "Multiple t-tests", icon: "list", group: "Compare groups", desc: "One t-test per row (genes, proteins, compounds), corrected by the false discovery rate, with a volcano plot." },
  { id: "B16", name: "Correlation", icon: "xy", group: "Relationships", desc: "How strongly two variables move together." },
  { id: "B17", name: "Contingency", icon: "grid", group: "Relationships", desc: "Tests on counts." },
  { id: "B18", name: "Bland-Altman", icon: "err", group: "Relationships", desc: "Agreement of two measuring methods: bias and limits of agreement, with the Bland-Altman plot." },
  { id: "B18", key: "B18r", name: "ROC curve", icon: "curve", group: "Relationships", desc: "How well a test separates two groups: the ROC curve, AUC and the best cut-off." },
  { id: "B21", name: "Multiple and logistic regression", icon: "cols", group: "Relationships", desc: "Several predictors at once: linear for measurements, logistic for 0/1 outcomes, Poisson for counts." },
  { id: "B22", name: "PCA and clustering", icon: "group", group: "Relationships", desc: "Patterns in many variables: principal components with a biplot; groups of similar rows by hierarchical or k-means clustering." },
  { id: "B19", name: "Survival and reliability", icon: "line", group: "Survival", desc: "Kaplan-Meier survival, median survival with its 95% CI, the log-rank test and hazard ratios (Cox)." },
  { id: "B24", name: "Peak analysis", icon: "curve", group: "Signals and spectra", desc: "Baselines, peaks, widths, areas and multi-peak fits (XRD, Raman, chromatograms)." },
  { id: "B48", name: "Multi-peak fit", icon: "curve", group: "Signals and spectra", desc: "Fit overlapping peaks together, each its own shape (Gaussian, Lorentzian, Voigt, tailing…), with each peak's area and share." },
  { id: "B25", name: "Signal processing", icon: "graph", group: "Signals and spectra", desc: "Fourier spectrum, low-, high- and band-pass filters, resampling." },
  { id: "B36", name: "Wavelets and spectrograms", icon: "graph", group: "Signals and spectra", desc: "How the frequencies of a signal change over time: a Morlet wavelet scalogram or a short-time Fourier spectrogram, and the strongest frequency at each time." },
  { id: "B26", name: "Surface fitting", icon: "grid", group: "Signals and spectra", desc: "Fit Z = f(X, Y): a plane, quadratic or cubic surface, or a 2D Gaussian peak." },
  { id: "B23", name: "Power and sample size", icon: "sigma", group: "Planning", desc: "How many specimens you need." },
];
/** Analyze: every analysis; the ready ones open their options. */
/** 0.4.21 (J10, #61): the analyses that suit each kind of table, listed first as "Suggested" (the others stay available). */
const SUITS: Record<string, string[]> = {
  xy: ["B9", "B10", "B57r", "B57s", "B57", "B57c", "K5", "K7", "B56", "B38", "B12", "B46", "B13", "B28", "B14", "B14s", "B34s", "B34b", "B27", "B24", "B48", "B25", "B36", "B16", "B1"],
  column: ["B1", "B2", "B3", "B4", "B5", "B6", "B37", "B7", "B8", "B34d", "D4", "B29", "B50", "B18", "B18r", "B16", "B35c", "K6"],
  grouped: ["B15", "B34a", "B33", "K6", "B1"], contingency: ["B17", "B34c", "A6"], parts: ["A6"], survival: ["B19"], multi: ["B21", "B53", "B22", "B16", "B51", "B51d", "B51f", "B35d", "B60", "B60r", "B60p"],
  matrix: ["B26"], sheet: ["B9", "B10", "B24", "B48", "B25", "B36", "B14", "B16"], nested: ["B1"],
};
/** 0.4.38 (#73): the table types each Analyze-tab analysis works with; the others are greyed out on the ribbon, with
 *  a note saying what they need (they stay in the Analyze… window). Not listed: works with every table. */
const XY = ["xy", "sheet"], COL = ["column"];
const FITS: Record<string, string[]> = {
  A15: ["xy", "sheet", "column", "grouped"], A28: ["xy", "sheet", "column", "grouped", "multi"], A29: ["xy", "sheet", "column", "grouped", "multi"], A30: ["matrix", "multi", "sheet", "xy"], B50: ["column", "xy", "sheet", "multi", "grouped"], B51: ["multi", "sheet"], B51d: ["multi", "sheet"], B51f: ["multi", "sheet"], B51s: ["multi"], A16: ["xy", "sheet", "column", "grouped"], A6: ["parts", "contingency"],
  B1: ["xy", "sheet", "column", "grouped", "nested", "multi"], B2: ["xy", "sheet", "column", "grouped", "multi"], B3: ["xy", "sheet", "column"], D4: ["xy", "sheet", "column", "multi"],
  B4: COL, B5: COL, B6: COL, B7: COL, B8: COL, B18: COL, B18r: COL, B29: COL, B35c: COL, K6: ["column", "grouped"],
  B9: XY, B10: XY, B57: XY, B57s: XY, B57c: XY, B57r: XY, K5: XY, K7: ["xy"], B56: ["xy"], B12: XY, B46: XY, B13: XY, B14: XY, B14s: XY, B38: XY, B28: XY, B27: XY, B24: XY, B48: XY, B25: XY, B31: XY, B30: XY,
  B16: ["xy", "sheet", "column", "multi"], B15: ["grouped"], B33: ["grouped"], B17: ["contingency"], B19: ["survival"], B20: ["nested"],
  B60: ["multi"], B60r: ["multi"], B60p: ["multi"],  // 0.6.2
  B21: ["multi"], B53: ["multi"], B22: ["multi"], B22c: ["multi"], B35d: ["multi"], B26: ["matrix", "multi"],
  B59: ["multi"],  // 0.6.1
};
const TABLE_NAME: Record<string, string> = { xy: "an XY table", sheet: "a worksheet", column: "a column table", grouped: "a grouped table", contingency: "a contingency table", parts: "a parts-of-whole table", survival: "a survival table", multi: "a many-variables table", matrix: "a matrix table", nested: "a nested table" };
/** Does the analysis `id` work with tables of this kind? (No table open: everything is offered.) */
export const fits = (id: string, kind?: string) => !kind || !FITS[id] || FITS[id].includes(kind);
/** What `id` is meant for, in plain words: "Two-way ANOVA is meant for a grouped table. This table is an XY table." */
export const needs = (id: string, name: string) => {
  const k = FITS[id] ?? [];
  const list = [...new Set(k.map(x => TABLE_NAME[x] ?? x))];
  return `${name} is meant for ${list.length > 1 ? list.slice(0, -1).join(", ") + " or " + list[list.length - 1] : list[0]}. This table is ${TABLE_NAME[curTable()?.kind ?? ""] ?? "another kind"}.`;
};
/** 0.4.22 (#61): the analyses chosen last (at most five), kept in this window's storage on this computer. */
const RECENT = "datum-recent-analyses";
const recent = (): string[] => { try { const v = JSON.parse(localStorage.getItem(RECENT) || "[]"); return Array.isArray(v) ? v.filter(x => typeof x === "string").slice(0, 5) : []; } catch { return []; } };
const remember = (id: string) => { try { localStorage.setItem(RECENT, JSON.stringify([id, ...recent().filter(x => x !== id)].slice(0, 5))); } catch { /* storage off: nothing to remember */ } };
const KIND_NAME: Record<string, string> = { xy: "XY", column: "column", grouped: "grouped", contingency: "contingency", parts: "parts-of-whole", survival: "survival", multi: "many-variables", matrix: "matrix", sheet: "worksheet", nested: "nested" };

/** 0.4.21 (J10, #61): Analyze Data in one window: search, the analyses grouped (those that suit the open table first),
 *  the data sets to analyse, and what the chosen one does; Next opens its options. */
const AnalyzeData = (p: { first?: string }) => {
  const t = curTable(), keyOf = (c: Choice) => c.key ?? c.id;
  const suits = SUITS[t?.kind ?? ""] ?? [];
  const [q, setQ] = createSignal(""), [sel, setSel] = createSignal(ANALYSES.find(c => keyOf(c) === p.first || c.id === p.first) ?? ANALYSES.find(c => keyOf(c) === suits.find(id => shown(id) && ANALYSES.some(x => keyOf(x) === id))) ?? ANALYSES[0]);
  const [sets, setSets] = createSignal<number[]>(t ? t.sets.map((_, k) => k) : []);
  const match = (c: Choice) => shown(keyOf(c)) && (!q().trim() || `${c.name} ${c.desc} ${c.group}`.toLowerCase().includes(q().trim().toLowerCase()));
  const sections = createMemo(() => {
    const sug = ANALYSES.filter(c => suits.includes(keyOf(c)) && match(c)).sort((a, b) => suits.indexOf(keyOf(a)) - suits.indexOf(keyOf(b)));
    const groups = [...new Set(ANALYSES.map(c => c.group))].map(g => [g, ANALYSES.filter(c => c.group === g && match(c))] as [string, Choice[]]).filter(([, cs]) => cs.length);
    const rec = recent().map(id => ANALYSES.find(c => keyOf(c) === id)).filter((c): c is Choice => !!c && match(c));
    return [...(rec.length ? [["Recently used", rec] as [string, Choice[]]] : []), ...(sug.length ? [[t ? tx(`Suggested for this ${KIND_NAME[t.kind] ?? t.kind} table`) : tx("Suggested for this table"), sug] as [string, Choice[]]] : []), ...groups];
  });
  // a search that hides the chosen analysis chooses the first match, so Enter opens the top hit
  createEffect(() => { const flat = sections().flatMap(([, cs]) => cs); if (flat.length && !flat.includes(sel())) setSel(flat[0]); });
  const go = () => {
    const c = sel(), f = feature(c.id);
    if (f && !ready(f[0])) { soon(f[0]); return false; }
    if (t && !sets().length) { toast("Tick at least one data set."); return false; }
    const all = !t || sets().length === t.sets.length;
    remember(keyOf(c));
    setTimeout(() => runAnalysis(keyOf(c), all ? [] : sets()));
  };
  const key = (e: KeyboardEvent) => {  // arrows move through the list as it is shown
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const flat = sections().flatMap(([, cs]) => cs), i = flat.indexOf(sel());
    const n = flat[Math.max(0, Math.min(flat.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)))];
    if (n) setSel(n);
  };
  return (
    <Dialog title="Analyze Data" help="analyze" wide okText={ready(sel().id) ? "Next…" : `In ${rel(feature(sel().id)?.[2] ?? "")}`} ok={go}>
      <div class="anw">
        <div class="anlist">
          <input class="ansearch" placeholder="Search analyses (e.g. ANOVA, IC50, peaks)" value={q()} onInput={e => setQ(e.currentTarget.value)} onKeyDown={key} ref={el => setTimeout(() => el.focus())} />
          <div class="anitems">
            <For each={sections()}>{([g, cs]) => <><div class="angroup">{g}</div>
              <For each={cs}>{c => <button classList={{ anitem: true, on: sel() === c, soon: !ready(c.id) }} onClick={() => setSel(c)} onDblClick={() => { if (go() !== false) closeDialog(); }}>
                <Icon n={c.icon} size={16} /><span>{c.name}</span><Show when={!ready(c.id)}><Chip id={c.id} /></Show></button>}</For></>}</For>
            <Show when={!sections().length}><p class="muted">No analysis matches “{q()}”.</p></Show>
          </div>
        </div>
        <div class="ansets">
          <h4>Analyze which data sets?</h4>
          <Show when={t} fallback={<p class="muted">Open a data table (or its graph) first: the analysis works on it.</p>}>
            <p class="muted small">{t!.name}</p>
            <div class="ansetlist"><For each={t!.sets}>{(s, k) => <Check label={`${String.fromCharCode(65 + k())}: ${s.title || `Data set ${String.fromCharCode(65 + k())}`}`} value={sets().includes(k())} set={v => setSets(v ? [...sets(), k()].sort((a, b) => a - b) : sets().filter(x => x !== k()))} />}</For></div>
            <span class="inline"><button class="btn sm" onClick={() => setSets(t!.sets.map((_, k) => k))}>Select All</button><button class="btn sm" onClick={() => setSets([])}>Deselect All</button></span>
          </Show>
        </div>
      </div>
      <div class="anabout">
        <div class="anpic"><Icon n={sel().icon} size={40} /></div>
        <div><h3>{sel().name}</h3><p>{sel().desc}</p><Show when={feature(sel().id)?.[3] && feature(sel().id)![3] !== sel().desc}><p class="muted">{feature(sel().id)?.[3]}</p></Show>
          <p class="muted small">{t && !suits.includes(keyOf(sel())) && suits.length ? `Usually used with other kinds of table than this ${KIND_NAME[t.kind] ?? t.kind} table; it may ask for a different one. ` : ""}Next opens its options; the result stays linked to the data.</p></div>
      </div>
    </Dialog>
  );
};
export const analyze = (first?: string) => openDialog(() => <AnalyzeData first={first} />);
/** Opens the options of the analysis behind a catalogue id, for the open table (0.4.21: with the data sets chosen). */
export const runAnalysis = (id: string, sets: number[] = []) => {
  if (!shown(id)) toast(`Part of ${moduleNames(id).join(" and ")}, switched off in File › Options › Modules; it opens all the same.`);
  const [kind, preset] = BY_ID[id] ?? []; if (kind) analysisDialog(kind, curTable(), undefined, preset, sets); else soon(id); };

const GRAPHS: Choice[] = [
  { id: "D1", name: "XY: points and lines", icon: "xy", group: "XY", desc: "Means with error bars or every replicate, joined or not." },
  { id: "D5", name: "Fitted curve", icon: "curve", group: "XY", desc: "Data with a fitted line or curve and its bands." },
  { id: "D4", name: "Histogram and QQ", icon: "table", group: "Distributions", desc: "How the values are spread." },
  { id: "D2", name: "Column graphs", icon: "err", group: "Groups", desc: "Dot plots, bars, box plots, violins." },
  { id: "D6", name: "Grouped bars and heat map", icon: "grid", group: "Groups", desc: "Two factors in one graph." },
  { id: "D7", name: "Pie and donut", icon: "dash", group: "Groups", desc: "Parts of a whole." },
  { id: "D9", name: "Survival curve", icon: "line", group: "Special", desc: "Kaplan-Meier staircase." },
  { id: "D10", name: "Volcano, forest, ROC", icon: "xy", group: "Special", desc: "Special-purpose graphs." },
  { id: "D11", name: "3D, contour and polar", icon: "grid", group: "Worksheets and 3D", desc: "Contour and heat maps and 3D surfaces of a matrix; polar graphs of XY data." },
  { id: "D12", name: "Multi-panel and insets", icon: "layout", group: "Worksheets and 3D", desc: "Several plots in one figure." },
];
/** Graph › Graph Type: every kind of graph; XY is ready. */
export const graphTypes = () => openDialog(() => <Gallery title="Graph Type" help="graphtype" items={GRAPHS} ok="Use" first={curTable()?.kind === "matrix" ? "D11" : curTable()?.kind === "survival" ? "D9" : curTable()?.kind === "parts" ? "D7" : curTable()?.kind === "column" ? "D2" : curTable()?.kind === "grouped" || curTable()?.kind === "contingency" ? "D6" : "D1"} run={c => {
  const t = curTable();
  if (c.id === "D4") { setTimeout(() => runAnalysis("D4")); return; }
  if (c.id === "D7") return t?.kind === "parts" ? toast("This is a parts-of-whole graph: Graph › Column Graph picks pie, donut or bars stacked to 100%.", true) : toast("Pie and donut charts show parts-of-whole tables: File › New Table › Parts of whole.");
  if (c.id === "D6") return t?.kind === "grouped" || t?.kind === "contingency" ? toast("This is a grouped graph: Graph › Column Graph picks grouped bars, stacked bars, dots, lines or a heat map.", true) : toast("Grouped graphs show grouped tables: File › New Table › Grouped.");
  if (c.id === "D11") return t?.kind === "matrix" ? toast("This is a matrix graph: Graph › Column Graph picks a contour map, heat map, 3D surface or wireframe.", true) : t?.kind === "xy" ? toast("Format Graph › Data Sets › Polar draws this XY graph on polar axes; matrices (File › New Table › Matrix) give contours and 3D surfaces.", true) : toast("Contours and 3D surfaces show matrix tables: File › New Table › Matrix.");
  if (c.id === "D9") return t?.kind === "survival" ? toast("This is a survival graph: Format Graph › Confidence band shades the 95% CI.", true) : toast("Survival curves show survival tables: File › New Table › Survival.");
  if (c.id === "D2") return t?.kind === "column" ? toast("This is a column graph: Graph › Column Graph picks dots, bars, box plots or violins.", true) : toast("Column graphs show column tables: File › New Table › Column.");
  toast(t?.kind === "survival" ? "This survival table draws Kaplan-Meier curves." : t?.kind === "column" ? "XY graphs show XY tables: File › New Table › XY." : "This graph is already an XY graph.", true);
}} />);

/** File › Import: a CSV, TXT or .xlsx file into a new XY table. */
/** Adds ready tables (a .pzfx project, plates, several runs) and opens the first. */
const addTables = async (tables: any[], what: string) => {
  const o = await call<any>("import_tables", { tables });
  if (!o) return false;
  setOut(o);
  const ts = o.project.tables;
  open("data", ts[ts.length - tables.length].id);
  toast(`Imported: ${what}.`, true);
  return true;
};
/** File › Import Several Files: one run per file, in one table when they share X (A14). */
export const importFiles = async () => {
  const o = await call<any>("import_files");
  if (o) {
    setOut(o); const ts = o.project.tables; open("data", ts[ts.length - 1].id);
    // 0.5.0: what happened to each file (a sheet left out, a file skipped, a part of a big file not loaded)
    const notes: string[] = o.notes ?? [];
    if (notes.length) openDialog(() => <Dialog title="Imported, with notes" okText="OK" ok={() => true}><ul class="importnotes"><For each={notes}>{n => <li>{n}</li>}</For></ul></Dialog>);
    else toast("Imported the files.", true);
  }
};
type HVar = { name: string; shape: number[]; units: string; label: string; dims: string[]; coord: boolean; attrs: Record<string, string> };
type Hdf = { format: string; vars: HVar[]; attrs: Record<string, string> };
/** 0.6.7 (A32): an HDF5 or NetCDF file: tick the variables to load and choose X; units and attributes come along. */
const importVars = (file: string, h: Hdf) => openDialog(() => {
  const one = h.vars.filter(v => v.shape.length === 1);
  const x0 = one.find(v => v.coord) ?? null;
  const [x, setX] = createSignal(x0?.name ?? ""), [name, setName] = createSignal(file);
  const [on, setOn] = createSignal<string[]>(h.vars.filter(v => v.shape.length <= 2 && !v.coord && (!x0 || v.shape[0] === x0.shape[0])).slice(0, 20).map(v => v.name));
  const size = (v: HVar) => v.shape.map(n => n.toLocaleString()).join(" × ");
  const go = async () => {
    const vs = on().filter(n => n !== x());
    if (!vs.length) { toast("Tick at least one variable to load."); return false; }
    const o = await call<any>("import_vars", { vars: vs, x: x(), name: name() || file });
    if (!o) return false;
    setOut(o); const ts = o.project.tables; open("data", ts[ts.length - 1].id);
    toast(`Imported ${vs.length} variable${vs.length > 1 ? "s" : ""}.${o.note ? " " + o.note : ""}`, true);
    return true;
  };
  return (
    <Dialog title={`Import · ${file}`} help="import" wide okText="Import" ok={go}>
      <div class="form">
        <label>Table name</label><input value={name()} onInput={e => setName(e.currentTarget.value)} />
        <label>X</label><Pick value={x()} set={setX} options={[["", "Row number"] as [string, string], ...one.map(v => [v.name, `${v.name}${v.units ? ` (${v.units})` : ""}, ${size(v)}`] as [string, string])]} />
      </div>
      <p class="muted">{h.format} file · {h.vars.length} numeric variables. Tick the ones to load: each 1-D variable becomes a data set, each column of a 2-D one too. Units go into the titles, attributes into the table's notes.</p>
      <div class="impprev hvars"><table class="tbl"><tbody>
        <For each={h.vars}>{v => { const ok = v.shape.length <= 2; return (
          <tr classList={{ muted: !ok }} title={ok ? Object.entries(v.attrs).map(([k, s]) => `${k}: ${s}`).join("\n") : "Only 1- and 2-D variables can be loaded"}>
            <td><input type="checkbox" disabled={!ok || v.name === x()} checked={on().includes(v.name) && v.name !== x()} onChange={e => setOn(e.currentTarget.checked ? [...on(), v.name] : on().filter(n => n !== v.name))} aria-label={v.name} /></td>
            <td>{v.name}</td><td>{v.label !== v.name.split("/").pop() ? v.label : ""}</td><td>{v.units}</td><td class="r">{size(v)}</td><td>{v.dims.filter(Boolean).join(", ")}</td>
          </tr>); }}</For>
      </tbody></table></div>
    </Dialog>
  );
});
export const importFile = async () => {
  const r = await call<{ name: string; sheets: { name: string; rows: string[][]; note?: string }[]; tables?: any[]; plates?: any[]; hdf?: Hdf } | null>("import_file");
  if (!r) return;
  if (r.hdf) return importVars(r.name, r.hdf);
  if (r.tables?.length) return addTables(r.tables, `${r.tables.length} table${r.tables.length > 1 ? "s" : ""} from ${r.name}`);
  if (!r.sheets.some(s => s.rows.length)) return toast("That file has no data.");
  openDialog(() => {
    const [k, setK] = createSignal(Math.max(0, r.sheets.findIndex(s => s.rows.length))), rows = () => r.sheets[k()].rows;
    const words = (l: string[] = []) => l.some(c => c.trim()) && l.every(c => !c.trim() || isNaN(+c));
    /** Headings like "Sample 1, , , Sample 2, , " mean 3 replicates per data set. */
    const guess = () => { const h = rows()[0] ?? [], at = h.map((c, j) => (j > 0 && c.trim() ? j : -1)).filter(j => j > 0), gaps = at.slice(1).map((j, i) => j - at[i]); return gaps.length && gaps.every(g => g === gaps[0]) ? gaps[0] : 1; };
    const [head, setHead] = createSignal(words(rows()[0])), [x, setX] = createSignal(0), [reps, setReps] = createSignal(words(rows()[0]) ? guess() : 1), [entry, setEntry] = createSignal("rep");
    const [name, setName] = createSignal(r.sheets.length > 1 ? `${r.name} ${r.sheets[k()].name}` : r.name);
    const ncols = () => Math.max(...rows().map(l => l.length), 0);
    const order = () => [x(), ...Array.from({ length: ncols() }, (_, j) => j).filter(j => j !== x())];
    const arranged = () => rows().map(l => order().map(j => l[j] ?? ""));
    const [plate, setPlate] = createSignal(!!r.plates?.length);
    /** 0.3.12: an X column that looks like dates is offered (ticked) as dates. */
    const [dates, setDates] = createSignal<"" | "date" | "datetime">(""), [seen, setSeen] = createSignal<"" | "date" | "datetime">("");
    createEffect(() => { const j = x(), body = rows().slice(head() ? 1 : 0).map(l => l[j] ?? ""); dateKind(body).then(f => { setSeen(f); setDates(f); }); });
    const go = async () => {
      if (plate() && r.plates?.length) return addTables(r.plates, `${r.plates.length > 1 ? `${r.plates.length} plates` : "The plate"} as a grouped table (rows ${r.plates[0].rowTitles[0]}–${r.plates[0].rowTitles[r.plates[0].rows - 1]})`);
      const ok = await act({ Import: { name: name() || "Imported", entry: entry(), reps: entry() === "rep" ? reps() : 3, header: head(), rows: arranged(), graph: null, dates: dates() } });
      if (ok) { const p = out()!.project; open("data", p.tables[p.tables.length - 1].id); toast(`Imported ${rows().length - (head() ? 1 : 0)} rows.${r.sheets[k()].note ? " " + r.sheets[k()].note : ""}`, true); }
      return ok;
    };
    return (
      <Dialog title={`Import · ${r.name}`} help="import" wide okText="Import" ok={go}>
        <div class="form">
          <Show when={r.plates?.length}><label>Plate reader</label><Check label={`Import the ${r.plates![0].sets.length * r.plates![0].rows}-well plate as a grouped table (rows ${r.plates![0].rowTitles[0]}–${r.plates![0].rowTitles[r.plates![0].rows - 1]}, columns 1–${r.plates![0].sets.length}); untick to import the sheet as it is`} value={plate()} set={setPlate} /></Show>
          <Show when={r.sheets.length > 1}><label>Sheet</label><Pick value={String(k())} set={v => { setK(+v); setHead(words(rows()[0])); setX(0); setReps(words(rows()[0]) ? guess() : 1); }} options={r.sheets.map((s, i) => [String(i), `${s.name} (${s.rows.length} rows)`] as [string, string])} /></Show>
          <label>Table name</label><input value={name()} onInput={e => setName(e.currentTarget.value)} />
          <label>Headings</label><Check label="The first row holds the column titles" value={head()} set={setHead} />
          <label>X column</label><Pick value={String(x())} set={v => setX(+v)} options={Array.from({ length: ncols() }, (_, j) => [String(j), `${j + 1}: ${head() ? rows()[0][j] || "(no title)" : rows()[0][j] ?? ""}`] as [string, string])} />
          <Show when={seen()}><label>Dates</label><Check label="The X column holds dates (read them as dates, not numbers)" value={!!dates()} set={v => setDates(v ? seen() : "")} /></Show>
          <label>The other columns are</label><span class="inline"><Pick value={entry()} set={setEntry} options={[["rep", "Replicate values"], ["msn", "Mean, SD, N (3 columns per data set)"], ["mesn", "Mean, SEM, N"]]} />
            <Show when={entry() === "rep"}><input type="number" min="1" max="50" style={{ width: "60px" }} value={reps()} onChange={e => setReps(Math.max(1, Math.min(50, +e.currentTarget.value)))} /><span class="muted">per data set</span></Show></span>
        </div>
        <div class="impprev"><table class="tbl"><tbody><For each={arranged().slice(0, 14)}>{(l, i) => <tr classList={{ hd: head() && i() === 0 }}><For each={l.slice(0, 12)}>{(c, j) => <td classList={{ xcol: j() === 0, r: !isNaN(+c) && c !== "" }}>{!isNaN(+c) && c !== "" ? num(+c) : c}</td>}</For></tr>}</For></tbody></table></div>
        <p class="muted">{rows().length} rows × {ncols()} columns. The first column of the preview becomes X; text that is not a number is left empty.</p>
        <Show when={r.sheets[k()].note}><p class="importnote warn">{r.sheets[k()].note}</p></Show>
      </Dialog>
    );
  });
};
