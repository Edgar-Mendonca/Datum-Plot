// Commands shared by the ribbon, menus, shortcuts and Tell Me.
import { act, call, loadOut, out, setOut, setBackstage, toast, item, table, graph, analysis, layout, curTable, open, P, openDialog } from "./store";
import { Out } from "./api";
import { FEATURES, ready } from "./features";
import { soon } from "./roadmap";
import { addSet, setDialog, removeSets, formulaDialog } from "./datatable";
import { copyGraph, copyEmbedded, exportGraph, newGraph, setZoomG } from "./graph";
import { formatGraph } from "./format";
import * as D from "./dialogs";
import { analyze, importFile, newTable, graphTypes, runAnalysis } from "./roadmap";
/** 0.4.48 (K1): an analysis command, tagged with its key so command search hides it when its module is off. */
const ra = (id: string) => Object.assign(() => runAnalysis(id), { key: id });
import * as T from "./tools";

const need = <T,>(v: T | undefined, what: string) => { if (!v) toast(`Open ${what} first.`); return v; };
export const C = {
  save: async (asNew = false) => { if (out()?.embedded && !asNew) return C.updateDocument(); const o = await call<Out | null>("save", { asNew }); if (o) { setOut(o); toast(`Saved ${o.path}`, true); } },
  open: () => loadOut("open", { path: null }),
  undo: async () => setOut(await call<Out>("history", { redo: false })),
  redo: async () => setOut(await call<Out>("history", { redo: true })),
  print: () => setBackstage("print"),
  newTable: async (kind?: string) => { const o = await call<Out>("new_table", { kind: kind ?? null }); if (o) { setOut(o); setBackstage(null); const t = o.project.tables[o.project.tables.length - 1]; open("data", t.id); } },
  newGraph: () => { const t = need(curTable(), "a data table"); if (t) newGraph(t.id); },
  addSet: () => { const t = need(curTable(), "a data table"); if (t) addSet(t); },
  removeSets: () => { const t = need(curTable(), "a data table"); if (t) removeSets(t); },
  formatSet: (k = 0) => { const t = need(curTable(), "a data table"); if (t) setDialog(t, k); },
  rows: (count: number) => { const t = need(table(), "a data table"); if (t) act({ Rows: { table: t.id, at: count > 0 ? t.rows : Math.max(0, t.rows + count), count } }); },
  format: (page = "sets") => { const g = need(graph(), "a graph"); if (g) formatGraph(g, page); },
  exportG: (fmt = "png") => { const g = need(graph(), "a graph"); if (g) exportGraph(g, fmt); },
  copyG: () => { const g = need(graph(), "a graph"); if (g) copyGraph(g.id); },
  /** 0.3.18: a graph a document, slides or a workbook can open again in Datum Plot (double-click it there). */
  copyEmbedded: () => { const g = need(graph(), "a graph"); if (g) copyEmbedded(g.id); },
  updateDocument: async () => { if ((await call("ole_update")) !== undefined) toast(`Updated in ${out()?.embedded ?? "the document"}.`, true); },
  zoom: (f: number) => setZoomG(z => Math.min(6, Math.max(0.75, f ? z * f : 1.5))),  // 0.4.79 (#95): 50–400 % as the slider (100 % = 1.5)
  rename: () => {
    const it = item(), cur = it.s === "data" ? table() : it.s === "results" ? analysis() : it.s === "layouts" ? layout() : graph();
    if (!cur) return;
    const n = prompt("Name", cur.name);
    if (n?.trim()) act({ Rename: { id: cur.id, name: n.trim() } });
  },
  /** 0.3.15 (#32): a table is copied with its graphs and results, or alone (`only`). */
  duplicate: (only?: unknown) => { const cur = table() ?? graph() ?? analysis() ?? layout(); if (cur) act({ Duplicate: { id: cur.id, only: only === true } }); },  // a ribbon click passes its event: not "only"
  del: () => {
    const cur = table() ?? graph() ?? analysis() ?? layout();
    if (!cur) return;
    const t = table(), gs = t ? P().graphs.filter(g => g.table === t.id).length : 0;
    if (confirm(t ? `Delete the data table “${t.name}”${gs ? ` and its ${gs} ${gs === 1 ? "graph" : "graphs"}` : ""} and its results?` : `Delete “${cur.name}”?`)) act({ Delete: { id: cur.id } });
  },
  analyze: () => analyze(),
};

/** Tell Me: [label, run, keys]. */
export const ALL_CMDS: [string, () => void, string?][] = [
  ["Save", () => C.save(), "Ctrl+S"], ["Save As", () => C.save(true), "Ctrl+Shift+S"], ["Open", C.open, "Ctrl+O"], ["New project (File › Home)", () => setBackstage("home"), "Ctrl+N"],
  ["Open the guide (PDF: English, 中文, Français)", () => D.guide()], ["Print or save as PDF", C.print, "Ctrl+P"], ["Undo", C.undo, "Ctrl+Z"], ["Redo", C.redo, "Ctrl+Y"],
  ["New XY data table", () => C.newTable()], ["New graph of this table", C.newGraph], ["Add data set", C.addSet], ["Format data set", () => C.formatSet()], ["Add 10 rows", () => C.rows(10)],
  ["Format graph", () => C.format("sets")], ["Format X axis", () => C.format("x")], ["Format Y axis", () => C.format("y")], ["Graph size and font", () => C.format("graph")],
  ["Export graph as PNG", () => C.exportG("png")], ["Export graph as TIFF", () => C.exportG("tiff")], ["Export graph as SVG", () => C.exportG("svg")], ["Export graph as PDF", () => C.exportG("pdf")], ["Copy graph as picture", C.copyG], ["3D view: turn and zoom a 3D graph", () => { const g = graph(); if (g) import("./viewer").then(v => v.view3d(g)); }],
  ["Info sheet", () => open("info")], ["Show data table", () => open("data")], ["Show graph", () => open("graphs")],
  ["Rename", C.rename], ["Duplicate", C.duplicate], ["Change table type (column, XY, many variables, grouped, matrix)", () => T.convertDialog()], ["Delete table or graph", C.del],
  ["Options", () => setBackstage("options")], ["Check for updates", () => setBackstage("about")], ["Keyboard shortcuts", D.shortcuts, "F1"], ["Getting started", D.gettingStarted], ["Glossary", D.glossary],
  ["Import CSV, TXT or a workbook (.xlsx)", importFile], ["Linear regression", ra("B9")], ["IC50 / EC50 (dose-response curve)", ra("B38")], ["Curve fit (nonlinear regression)", ra("B10")], ["Descriptive statistics", ra("B1")],
  ["Normality tests", ra("B2")], ["Outliers (Grubbs)", ra("B3")], ["Arrhenius / activation energy", ra("B28")], ["Interpolate unknowns from a standard curve", ra("B13")], ["New data table (choose a kind)", newTable], ["Graph type", graphTypes], ["Analyze data", analyze], ["Roadmap: what comes when", () => setBackstage("roadmap")],
  ["New column table (groups)", () => C.newTable("column")], ["New grouped table (two factors)", () => C.newTable("grouped")], ["Two-way ANOVA", ra("B15")], ["New contingency table (counts)", () => C.newTable("contingency")], ["New table of many variables", () => C.newTable("multi")], ["Multiple, logistic or Poisson regression", ra("B21")], ["Principal component analysis (PCA)", ra("B22")], ["Cluster analysis (hierarchical, k-means)", ra("B22c")], ["New survival table", () => C.newTable("survival")], ["New nested table (subgroups)", () => C.newTable("nested")], ["Nested t-test or one-way ANOVA", ra("B20")], ["Peak analysis (find and fit peaks)", ra("B24")], ["Multi-peak fit (overlapping peaks, each its own shape)", ra("B48")], ["New worksheet (free columns)", () => C.newTable("sheet")], ["New matrix (Z on an X–Y grid)", () => C.newTable("matrix")], ["Surface fit (Z = f(X, Y))", ra("B26")], ["Python console", () => import("./console").then(m => m.openConsole())], ["Analysis template (repeat analyses on other tables)", () => import("./tools").then(m => m.templateDialog())], ["Batch process files", () => import("./tools").then(m => m.batchProcess())], ["Digitize a graph from its picture", () => import("./tools").then(m => m.digitize())], ["Export a Jupyter notebook (.ipynb)", () => import("./tools").then(m => m.exportNotebook())], ["Import several files (one run per file)", () => import("./roadmap").then(m => m.importFiles())], ["Statistics of a region (drag on the graph)", () => import("./graph").then(m => m.zoomTool("region"))], ["Slides of every graph (.pptx or .odp)", () => import("./tools").then(m => m.exportReport("slides"))], ["Document with graphs and results (.docx or .odt)", () => import("./tools").then(m => m.exportReport("word"))], ["Poster (A0)", () => import("./layout").then(m => m.templateLayout("poster"))], ["Slide layout (16:9)", () => import("./layout").then(m => m.templateLayout("slide"))], ["Column formula", () => { const t = need(curTable(), "a data table"); if (t) formulaDialog(t); }], ["Signal processing (Fourier spectrum, filters, resampling)", ra("B25")], ["Thermal analysis (DSC, TGA)", ra("B31")], ["S–N fatigue curve (Basquin)", ra("B30")], ["Survival analysis (Kaplan-Meier, log-rank)", ra("B19")], ["New parts-of-whole table (pie chart)", () => C.newTable("parts")], ["Fractions of total", ra("A6")], ["Add text to the graph", () => import("./graph").then(m => m.annotate("text"))], ["Add an arrow to the graph", () => import("./graph").then(m => m.annotate("arrow"))], ["Edit notes on the graph", () => C.format("notes")], ["Zoom to a box", () => import("./graph").then(m => m.zoomTool("zoom"))], ["Pan the graph", () => import("./graph").then(m => m.zoomTool("pan"))], ["Reset axes", () => { const g = graph(); if (g) import("./graph").then(m => m.resetAxes(g)); }], ["Axis break", () => C.format("y")], ["Second Y axis (right)", () => C.format("sets")], ["Bland-Altman (agreement of two methods)", ra("B18")], ["ROC curve", ra("B18r")], ["Chi-square and Fisher's exact test", ra("B17")], ["t-test", ra("B4")], ["One-way ANOVA", ra("B6")], ["Multiple comparisons (Tukey, Dunnett)", ra("B7")],
  ["Nonparametric tests (Mann-Whitney, Kruskal-Wallis)", ra("B5")], ["Effect sizes", ra("B8")], ["Correlation", ra("B16")], ["Power and sample size", ra("B23")],
  ["Transform (log, normalise, baseline)", ra("A15")], ["Reshape (stack, unstack, split, reduce rows, remove duplicates, fill gaps)", ra("A28")], ["Pivot table, join tables, row or column statistics, filter rows", ra("A29")], ["Matrix tools (grid scattered points, transpose, rotate, crop, profile)", ra("A30")], ["Distribution fit (normal, log-normal, Weibull, gamma…; Q–Q plot)", ra("B50")], ["MANOVA (groups compared on several variables)", ra("B51")], ["Discriminant analysis (separate and classify groups)", ra("B51d")], ["Factor analysis", ra("B51f")], ["Stepwise regression (choose predictors by AIC)", ra("B51s")], ["Check data", ra("A18")], ["Frequency distribution (histogram)", ra("D4")], ["Area under the curve", ra("B14")],
  ["Smooth, derivative or integral", ra("B14s")], ["Global fit and model comparison", ra("B12")], ["Implicit curve fit (circle, ellipse, f(X, Y) = 0)", ra("B46")], ["Tensile test analysis", ra("B27")], ["Weibull analysis", ra("B29")],
  ["New page layout", () => import("./layout").then(m => m.newLayout())], ["Remove data sets", () => C.removeSets()], ["Sort rows", T.sortDialog], ["Find", T.findDialog, "Ctrl+F"], ["Exclude rows by a rule", T.excludeRows], ["Test chooser", T.testChooser], ["Statistics guide", T.statsGuide], ["Verification against NIST reference data", T.verification], ["Significance brackets", T.significance],
  ["Graph styles (Nature, IEEE, presentation…)", () => import("./store").then(m => m.openMenu({ x: 300, y: 120 }, T.styleMenu()))], ["Copy look to other graphs", T.copyLook], ["Colour schemes", T.paletteDialog],
  ["Export all graphs", T.exportAll], ["Export a workbook (.xlsx or .ods)", T.exportWorkbook],
  ...FEATURES.filter(f => !ready(f[0])).map(f => [`${f[1]} (${f[2]})`, () => soon(f[0])] as [string, () => void]),
];
export { out, openDialog };
