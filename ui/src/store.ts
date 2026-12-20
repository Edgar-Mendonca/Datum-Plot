// Window state: the open project, the item shown (Info, a table or a graph), menus, dialogs, toasts.
import { createSignal, batch, JSX } from "solid-js";
import { invoke, Out, Options, Table, Graph, Analysis, Layout } from "./api";
import { setLang, setTermsOn, graphText } from "./i18n";

export const [out, setOutRaw] = createSignal<Out | null>(null);
export const [tick, setTick] = createSignal(0);
export const setOut = (o: Out | null | undefined) => { if (o) batch(() => { setOutRaw(o); setTick(t => t + 1); fixItem(); }); };
export const P = () => out()!.project;

/** auto, light or dark; auto follows Windows. */
export const [theme, setThemeRaw] = createSignal("auto");
const darkMq = typeof matchMedia === "function" ? matchMedia("(prefers-color-scheme: dark)") : null;
export const applyTheme = () => { document.documentElement.dataset.theme = theme() === "auto" ? (darkMq?.matches ? "dark" : "light") : theme(); };
darkMq?.addEventListener("change", () => theme() === "auto" && applyTheme());
export const setTheme = (t: string) => { setThemeRaw(t); applyTheme(); setOpts({ ...opts(), theme: t }); invoke("set_options", { opts: opts() }).catch(() => {}); };
export const [opts, setOpts] = createSignal<Options>({
  theme: "auto", autosave: 5, beta: false, openLast: false, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, style: "prism",
  dpi: 300, paper: "A4", landscape: false, company: "", logo: "", styles: {},
});
/** 0.6.0 (J18): the window's language and whether statistical terms are translated too, shown at once. */
/** 0.6.3 (#114): the screen pipette is picking: Esc and a right-click belong to it, not to the window's dialogs and menus. */
export const [screenPick, setScreenPick] = createSignal(false);
export const applyLang = async (o: Options) => {
  setTermsOn(!!o.langTerms); await setLang(o.lang || "en");
  await graphText(!!o.langGraphs, map => invoke("set_graph_text", { map }));
};
/** Changes the language choices (Options, View › Language, the first-start question) and remembers them. */
export const setLanguage = (c: Pick<Options, "lang" | "langTerms" | "langGraphs" | "langAsked">) => {
  const o = { ...opts(), ...c };
  setOpts(o); applyLang(o);
  invoke("set_options", { opts: o }).catch(() => {});
};

// ---------- what is shown: the navigator's sections and items ----------
export type Section = "info" | "data" | "results" | "graphs" | "layouts";
/** The open item: a section, and for Data and Graphs the id of the table or graph. */
export const [item, setItem] = createSignal<{ s: Section; id: number }>({ s: "data", id: 0 });
export const [backstage, setBackstage] = createSignal<string | null>("home");
export const [tab, setTab] = createSignal("data");
export const [navOpen, setNavOpen] = createSignal(true);
/** A cell for the open data table to select (row, grid column; -1 = row title): Find. */
export const [goto, setGoto] = createSignal<[number, number] | null>(null);
/** Small pictures of the graphs in the navigator (View › Thumbnails), remembered on this computer. */
const saved = (k: string, d: string) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
export const [thumbs, setThumbsRaw] = createSignal(saved("thumbs", "1") === "1");
export const setThumbs = (v: boolean) => { setThumbsRaw(v); try { localStorage.setItem("thumbs", v ? "1" : "0"); } catch { /* private window */ } };
export const table = (): Table | undefined => item().s === "data" ? out()?.project.tables.find(t => t.id === item().id) : undefined;
export const graph = (): Graph | undefined => item().s === "graphs" ? out()?.project.graphs.find(g => g.id === item().id) : undefined;
export const analysis = (): Analysis | undefined => item().s === "results" ? out()?.project.analyses?.find(a => a.id === item().id) : undefined;
export const layout = (): Layout | undefined => item().s === "layouts" ? out()?.project.layouts?.find(l => l.id === item().id) : undefined;
/** The table behind what is shown: the table itself, or the graph's or the result's data. */
export const curTable = (): Table | undefined => table() ?? out()?.project.tables.find(t => t.id === (graph()?.table ?? analysis()?.table));
export const open = (s: Section, id = 0) => {
  if (!id && s === "data") id = out()?.project.tables[0]?.id ?? 0;
  if (!id && s === "graphs") id = out()?.project.graphs.find(g => g.table === curTable()?.id)?.id ?? out()?.project.graphs[0]?.id ?? 0;
  if (!id && s === "layouts") id = out()?.project.layouts?.[0]?.id ?? 0;
  if (!id && s === "results") id = out()?.project.analyses?.find(a => a.table === curTable()?.id)?.id ?? out()?.project.analyses?.[0]?.id ?? 0;
  setItem({ s, id });
  setTab(s === "graphs" ? "graph" : s === "data" ? "data" : s === "results" ? "analyze" : s === "layouts" ? "layout" : tab());
};
/** After a change, keep the open item valid (it may have been deleted or undone). */
const fixItem = () => {
  const p = out()?.project, it = item();
  if (!p) return;
  if (it.s === "data" && !p.tables.some(t => t.id === it.id)) setItem({ s: "data", id: p.tables[0]?.id ?? 0 });
  if (it.s === "graphs" && !p.graphs.some(g => g.id === it.id)) setItem(p.graphs[0] ? { s: "graphs", id: p.graphs[0].id } : { s: "data", id: p.tables[0]?.id ?? 0 });
  if (it.s === "layouts" && it.id && !p.layouts?.some(l => l.id === it.id)) setItem({ s: "layouts", id: p.layouts?.[0]?.id ?? 0 });
  if (it.s === "results" && it.id && !p.analyses?.some(a => a.id === it.id)) setItem({ s: "results", id: p.analyses?.[0]?.id ?? 0 });
};

// ---------- editing ----------
export const act = async (op: object, quiet = false): Promise<boolean> => {
  try { setOut(await invoke<Out>("apply", { op })); }
  catch (e) { if (!quiet) toast(String(e)); return false; }
  // Column formulas follow their data: the recalculation joins this change (one undo step).
  const [kind, body] = Object.entries(op)[0] ?? [];
  const t = typeof (body as any)?.table === "number" ? out()?.project.tables.find(x => x.id === (body as any).table) : undefined;
  if (t && kind !== "Formula" && t.sets.some(s => s.formula)) {
    try { setOut(await invoke<Out>("formula", { table: t.id, k: null, text: null, merge: true })); } catch (e) { toast(`Formula: ${e}`); }
  }
  return true;
};
export const call = async <T = any>(cmd: string, args?: object): Promise<T | undefined> => {
  try { return await invoke<T>(cmd, args); } catch (e) { toast(String(e)); return undefined; }
};
/** Loads a project (new, opened, recovered) and shows its first graph. */
export const loadOut = async (cmd: string, args?: object): Promise<Out | null> => {
  // 0.4.58 (tester): a new, opened or example project replaces this one: ask to save its changes first
  if ((cmd === "new_project" || cmd === "open") && out()?.dirty && !out()?.embedded) {
    const D = await import("./dialogs");
    return new Promise(res => D.confirmClose(() => replace(cmd, args).then(res)));
  }
  return replace(cmd, args);
};
const replace = async (cmd: string, args?: object): Promise<Out | null> => {
  const o = (await call<Out | null>(cmd, args)) ?? null;
  if (o) { setOut(o); setBackstage(null); const g = o.project.graphs[0]; if (g) open("graphs", g.id); else open("data"); }
  // 0.4.48 (K1): a project that uses a module that is switched off says so (it works as usual)
  if (o && cmd === "open") import("./modules").then(m => m.checkProjectModules(o.project.analyses.map(a => a.kind)));
  return o;
};

/** The Python engine: its versions once it answers, or why it could not start. */
export const [engine, setEngine] = createSignal<{ versions: Record<string, string> | null; error: string | null; status?: string } | null>(null);

// ---------- messages, menus, dialogs ----------
export const [msg, setMsg] = createSignal<{ text: string; ok: boolean } | null>(null);
let timer = 0;
export const toast = (text: string, ok = false) => { setMsg({ text, ok }); clearTimeout(timer); timer = window.setTimeout(() => setMsg(null), ok ? 3000 : 7000); };
export type Item = { label: string; run?: () => void; keys?: string; off?: boolean; on?: boolean; sub?: Item[]; icon?: string } | "-";
export const [menu, setMenu] = createSignal<{ x: number; y: number; items: Item[] } | null>(null);
export const openMenu = (e: MouseEvent | { x: number; y: number }, items: Item[]) => {
  if (screenPick()) return;  // 0.6.3 (#114): a right-click while the pipette picks gives up, it opens no menu
  if ("preventDefault" in e) e.preventDefault();
  const r = (e as MouseEvent).currentTarget instanceof HTMLElement && (e as MouseEvent).type === "click" ? ((e as MouseEvent).currentTarget as HTMLElement).getBoundingClientRect() : null;
  setMenu({ x: r ? r.left : (e as MouseEvent).clientX ?? (e as any).x, y: r ? r.bottom + 2 : (e as MouseEvent).clientY ?? (e as any).y, items });
};
export const [dialogs, setDialogs] = createSignal<(() => JSX.Element)[]>([]);
/** 0.6.16 (#126): the windows from the bottom to the top: a click anywhere on a window brings it to the top, and Esc
 *  (wherever the keyboard is) closes the top one, one at a time. */
export const [stack, setStack] = createSignal<(() => JSX.Element)[]>([]);
export const topDialog = () => stack().filter(x => dialogs().includes(x)).pop() ?? dialogs()[dialogs().length - 1];
export const raiseDialog = (d: () => JSX.Element) => setStack(v => (v[v.length - 1] === d ? v : [...v.filter(x => x !== d), d]));
export const openDialog = (d: () => JSX.Element) => { setDialogs(v => [...v, d]); setStack(v => [...v, d]); };
/** Close one window (the one whose × was clicked), or the top one. 0.3.12: × used to close the youngest window. */
export const closeDialog = (d?: () => JSX.Element) => { const c = d ?? topDialog(); setDialogs(v => v.filter(x => x !== c)); setStack(v => v.filter(x => x !== c)); };
