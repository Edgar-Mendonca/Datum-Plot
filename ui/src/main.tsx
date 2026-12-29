// Datum Plot window: layout, sidebar and navigator, status bar, keyboard shortcuts, startup and recovery.
import { render } from "solid-js/web";
import { For, Show, Switch, Match, onMount, createSignal } from "solid-js";
import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
import "@fontsource/ibm-plex-sans/latin-700.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./styles.css";
import { invoke, listen, Out, Options } from "./api";
import { out, setOut, backstage, setBackstage, setOpts, opts, dialogs, call, openDialog, toast, loadOut, setThemeRaw, applyTheme, item, table, graph, engine, setEngine, P, open as openView, applyLang, menu, screenPick, closeDialog, topDialog } from "./store";
import { C } from "./cmds";
import { TitleBar, Ribbon, palette } from "./ribbon";
import { DataTable } from "./datatable";
import { GraphView, zoomG, setZoomG } from "./graph";
import { Side, Navigator, InfoPage, EmptyProject } from "./nav";
import { LayoutsPage, zoomLayout } from "./layout";
import { ResultsPage } from "./results";
import { Backstage, update, checkUpdate, askLanguage } from "./backstage";
import { Menu, Toast, Dialog, DialogOf } from "./ui";
import * as D from "./dialogs";
import { initAi, aiOn, aiLink } from "./ai";
import { t } from "./i18n";

/** 0.6.39 (#152): the memory Datum Plot uses (the app, its window's browser processes and the Python engines), every
 *  5 seconds, in MB; the engines' share and the most this run in its tooltip. */
const [mem, setMem] = createSignal<{ total: number; engine: number; peak: number } | null>(null);
const readMem = () => invoke<{ total: number; engine: number; peak: number } | null>("memory").then(setMem).catch(() => setMem(null));
readMem(); setInterval(readMem, 5000);
const MB = (b: number) => Math.round(b / 1048576);
const Status = () => (
  <footer class="status">
    <span classList={{ late: !!engine()?.error }}>{engine()?.error ? "Graph engine not available" : engine()?.versions ? "Ready" : engine()?.status ?? "Starting the graph engine…"}</span>
    <span class="muted">{out() ? `${P().tables.length} ${P().tables.length === 1 ? "table" : "tables"} · ${P().graphs.length} ${P().graphs.length === 1 ? "graph" : "graphs"}` : ""}</span>
    <Show when={table()}>{t => <span class="muted">{t().name}: {t().rows} rows × {t().sets.length} data {t().sets.length === 1 ? "set" : "sets"}</span>}</Show>
    <Show when={graph()}>{g => <span class="muted">{g().name}: {g().settings.width} × {g().settings.height} mm</span>}</Show>
    <span class="grow" />
    <Show when={mem()?.total}>{m => <span class="muted mem" title={t("Datum Plot now uses {0} MB, the Python engines {1} MB of it. The most this run: {2} MB.", String(MB(mem()!.total)), String(MB(mem()!.engine)), String(MB(mem()!.peak)))}>{t("Memory {0} MB", String(MB(m())))}</span>}</Show>
    <Show when={aiOn()}><button class="aion" title="AI Link is on: your AI assistant can work on the project you have open" onClick={() => aiLink()}>✦ AI Link on</button></Show>
    <Show when={item().s === "graphs"}>
      <button onClick={() => C.zoom(1 / 1.15)}>−</button><input class="zoom" type="range" min="50" max="400" value={Math.round(zoomG() * 100 / 1.5)} onInput={e => setZoomG(+e.currentTarget.value * 1.5 / 100)} /><button onClick={() => C.zoom(1.15)}>+</button>
      <span class="muted">{Math.round(zoomG() * 100 / 1.5)}%</span>
    </Show>
  </footer>
);

const App = () => {
  onMount(async () => {
    try {
      const o = await invoke<Options>("options"); setOpts(o); setThemeRaw(o.theme || "auto"); applyTheme(); await applyLang(o);
      // 0.3.18 → 0.3.19: a document that starts Datum Plot hands over its graph at once, often before this window has
      // loaded. Listen first, then read the state: whichever comes first, the window opens on the graph, not on Home.
      const embedded = (o: Out) => { setOut(o); setBackstage(null); const g = o.project.graphs[0]; openView(g ? "graphs" : "data", g?.id ?? 0); };
      listen("ole-open", embedded);
      listen("ole-error", (m: string) => toast(m));
      const st = await invoke<Out>("state");
      if (st.embedded) embedded(st); else setOut(st);
      listen("engine", e => setEngine(e));
      invoke("engine").then(e => setEngine(e)).catch(() => {});
      const start = await invoke<string | null>("startup_file");
      if (start) await loadOut("open", { path: start });
      const rec = await invoke<{ name: string; saved: string } | null>("recovery");
      if (rec) openDialog(() => (
        <Dialog title="Recover unsaved work?" okText="Recover" cancel="Discard" ok={async () => { const r = await call<Out>("recover", { keep: true }); if (r) { setOut(r); setBackstage(null); } }}>
          <p>Datum Plot closed before “{rec.name}” was saved. A copy from {rec.saved} was kept.</p>
        </Dialog>
      ));
      checkUpdate(true);
      initAi();
      // 0.3.11: the first time, the day order of dates follows the system's language (month first in the US and a few others).
      if (!opts().dateOrder) {
        const mdy = /^(en-US|en-PH|en-CA|es-US|fil)/i.test(navigator.language || "");
        const o = { ...opts(), dateOrder: mdy ? "mdy" : "dmy" };
        setOpts(o); invoke("set_options", { opts: o }).catch(() => {});
      }
      // 0.4.48 (K1): once, on the first start (and once after updating): which modules to show.
      if (!opts().modulesAsked) setTimeout(() => import("./modules").then(m => m.askModules()), 800);
      // 0.6.0 (J18): once, when Windows is in Chinese, Japanese, French or Spanish: use that language?
      else askLanguage(opts());
      // Once, on the first start: point new users to the guide.
      try { if (!localStorage.getItem("guide-hint")) { localStorage.setItem("guide-hint", "1"); setTimeout(() => toast("New to Datum Plot? Help › Guide has a step-by-step guide (PDF) in English, 中文 and Français."), 1500); } } catch { /* no storage: no hint */ }
      setInterval(() => { if (opts().autosave > 0) invoke("autosave").catch(() => {}); }, Math.max(1, opts().autosave) * 60000);
      listen("close-requested", () => (out()?.embedded ? D.confirmEmbeddedClose() : D.confirmClose(() => invoke("quit"))));
      // 0.3.18: a document asked this Datum Plot to show its embedded graph.
    } catch (e) { toast(String(e)); }
  });
  const keys = (e: KeyboardEvent) => {
    const t = e.target, ctrl = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
    const typing = (t instanceof HTMLInputElement && !["checkbox", "color", "radio", "range", "button"].includes(t.type)) || t instanceof HTMLTextAreaElement || (t instanceof HTMLElement && t.isContentEditable);
    // 0.6.16 (#126): Esc closes the top window even when the keyboard is outside it (a window handles its own Esc first)
    if (e.key === "Escape" && dialogs().length && !menu() && !screenPick() && !document.querySelector(".swpop, .cpop") && !(t instanceof HTMLElement && t.closest(".ov, .swpop, .cpop"))) { e.preventDefault(); closeDialog(topDialog()); return; }
    // 0.3.20 (#35): docked panels (Format Graph, Colour Schemes) leave the shortcuts on; a window in the middle does not.
    if (dialogs().length && (document.querySelector(".ov:not(.dock)") || !(ctrl && ["z", "y", "s"].includes(k)))) return;
    if ((ctrl && k === "k") || (e.altKey && k === "q")) { e.preventDefault(); palette(); }
    else if (ctrl && k === "s") { e.preventDefault(); C.save(e.shiftKey); }
    else if (ctrl && k === "o") { e.preventDefault(); C.open(); }
    else if (ctrl && k === "n") { e.preventDefault(); setBackstage("home"); }
    else if (ctrl && k === "p") { e.preventDefault(); C.print(); }
    else if (ctrl && k === "z" && !typing) { e.preventDefault(); C.undo(); }
    else if (ctrl && k === "y" && !typing) { e.preventDefault(); C.redo(); }
    // 0.4.58 (tester): zoom the open layout page, or the graph
    else if (ctrl && ["=", "+", "-", "_", "0"].includes(e.key) && !typing) { e.preventDefault(); const f = e.key === "0" ? 0 : ["=", "+"].includes(e.key) ? 1.15 : 1 / 1.15; if (item().s === "layouts") zoomLayout(f); else C.zoom(f); }
    else if (e.key === "F1") { e.preventDefault(); D.shortcuts(); }
    else if (e.key === "Escape" && backstage() && out()) setBackstage(null);
  };
  return (
    <div class="app" ref={() => document.addEventListener("keydown", keys)}>
      <TitleBar update={update()?.available ? update()!.latest : null} />
      <Ribbon />
      <Show when={out()?.embedded}>{c => <div class="embedbar"><b>Editing a graph embedded in {c()}.</b><span>Changes reach the document when you update it or close this window.</span><span class="grow" /><button class="btn sm pri" onClick={C.updateDocument}>Update {c()}</button></div>}</Show>
      <main class="work">
        <Side />
        <Show when={out()}><Navigator /></Show>
        <div class="content">
          <Show when={out()}>
            <Switch>
              <Match when={item().s === "info"}><InfoPage /></Match>
              <Match when={item().s === "results"}><ResultsPage /></Match>
              <Match when={item().s === "layouts"}><LayoutsPage /></Match>
              <Match when={item().s === "graphs" && graph()}><For each={[graph()!.id]}>{() => <GraphView g={graph()!} />}</For></Match>
              <Match when={table()}><For each={[table()!.id]}>{() => <DataTable t={table()!} />}</For></Match>
              <Match when={item().s === "data" || item().s === "graphs"}><EmptyProject /></Match>
            </Switch>
          </Show>
        </div>
      </main>
      <Status />
      <Show when={backstage()}><Backstage /></Show>
      <For each={dialogs()}>{d => <DialogOf.Provider value={d}>{d()}</DialogOf.Provider>}</For>
      <Menu /><Toast />
    </div>
  );
};

// 0.5.20 (#106): a number box without its own step takes any decimal (the browser's default step of 1 marked 2.5 as
// not valid, with a warning on hover): axis ranges, note coordinates and every other number box.
const anyStep = (root: ParentNode) => root.querySelectorAll?.('input[type="number"]:not([step])').forEach(e => e.setAttribute("step", "any"));
new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n instanceof HTMLElement) { if (n.matches('input[type="number"]:not([step])')) n.setAttribute("step", "any"); anyStep(n); } }))).observe(document.body, { childList: true, subtree: true });

// 0.6.37 (#149): a pinch or Ctrl+wheel outside a graph or layout page does nothing (the window itself never zooms;
// the graph and layout pages take it as their own zoom)
addEventListener("wheel", e => { if (e.ctrlKey) e.preventDefault(); }, { passive: false });
render(() => <App />, document.getElementById("app")!);
