// File (backstage): Home with samples and recent projects, export, print, options, updates.
import { For, Show, createSignal, createResource, onMount, onCleanup, JSX } from "solid-js";
import { PAPERS, PrintPage } from "./print";
import { Options, Out } from "./api";
import { backstage, setBackstage, call, loadOut, out, setOut, opts, setOpts, toast, setThemeRaw, applyTheme, graph, engine, setLanguage, openDialog } from "./store";
import { C } from "./cmds";
import * as D from "./dialogs";
import { Icon, Text, Pick, Check, LangPick, Dialog } from "./ui";
import { LANGS, systemLang, loadLang, inLang, t } from "./i18n";
import { listen, invoke } from "./api";
import { ERRORS, FONTS, SIZES } from "./format";
import { STYLES, exportStudy, replayStudy } from "./tools";
import { RoadmapPage, importFile, newTable } from "./roadmap";
import { MODULES, sampleShown, sampleModules, moduleOn } from "./modules";

type Tpl = { id: string; group: string; name: string; desc: string; dots: [number, number][] };
type Info = { current: string; latest: string | null; beta: boolean; available: boolean; notes: string; published: string; url: string | null; sums: string | null; size: number; page: string };
export const [update, setUpdate] = createSignal<Info | null>(null);
export const [checking, setChecking] = createSignal(false), [checkedAt, setCheckedAt] = createSignal("");
export const checkUpdate = async (quiet: boolean) => {
  setChecking(true);
  try { setUpdate(await invoke<Info>("check_update")); setCheckedAt(new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })); if (!quiet) toast(update()?.available ? `Version ${update()!.latest} is available.` : "You have the latest version.", true); }
  catch (e) { if (!quiet) toast(`Could not check for updates: ${e}`); }
  finally { setChecking(false); }
};
const GH = "https://github.com/Edgar-Mendonca/Datum-Plot";
/** Links to the project on GitHub: code, releases (change log) and issues (report a problem). */
export const GitHubLinks = () => (
  <div class="ghlinks">
    <For each={[["", "GitHub", "The project and its code"], ["/releases", "Releases", "Every version and its change log"], ["/issues/new", "Report an issue", "Tell us about a bug or an idea"]]}>{([path, l, t]) =>
      <button class="btn" title={t} onClick={() => call("open_url", { url: GH + path })}><svg class="ic"><use href={path === "/issues/new" ? "#i-bug" : path ? "#i-tag" : "#i-github"} /></svg>{l}</button>}</For>
  </div>
);

/** Release notes: headings, bullets and bold, enough for the changelog. */
const md = (s: string) => s.split("\n").map(l => {
  const e = l.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]!).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`(.+?)`/g, "<code>$1</code>");
  return l.startsWith("## ") ? `<h3>${e.slice(3)}</h3>` : l.startsWith("- ") ? `<li>${e.slice(2)}</li>` : e.trim() ? `<p>${e}</p>` : "";
}).join("");

/** A sample's data as a small picture. */
const Mini = (p: { t: Tpl }) => (
  <svg viewBox="0 0 100 60">
    <path d="M8 4v50h88" fill="none" stroke="currentColor" stroke-width="1.2" />
    <polyline points={p.t.dots.map(([x, y]) => `${12 + x * 80},${50 - y * 42}`).join(" ")} fill="none" stroke="#0072B2" stroke-width="1.2" />
    <For each={p.t.dots}>{([x, y]) => <circle cx={12 + x * 80} cy={50 - y * 42} r="2.2" fill="#0072B2" />}</For>
  </svg>
);

/** A small drawing of the table a blank start makes (0.4.53, I9): its columns, the X column shaded, and a graph. */
const TablePic = (p: { cols: number; x?: boolean; sub?: number; heat?: boolean; graph?: boolean; empty?: boolean }) => {
  const w = p.graph ? 52 : 84, x0 = p.graph ? 6 : 8, cw = w / p.cols;
  return (
    <svg viewBox="0 0 100 60">
      <Show when={!p.empty} fallback={<rect x="30" y="6" width="40" height="48" fill="none" stroke="currentColor" stroke-dasharray="3 2" />}>
        <rect x={x0} y="6" width={w} height="8" fill="currentColor" opacity=".25" />
        <For each={Array.from({ length: p.cols * 5 }, (_, k) => k)}>{k => {
          const c = k % p.cols, r = Math.floor(k / p.cols);
          return <rect x={x0 + c * cw} y={14 + r * 8} width={cw} height="8" fill={p.heat ? `hsl(${200 - 25 * ((c + r) % 6)} 55% ${70 - 5 * ((c * r) % 5)}%)` : p.x && c === 0 ? "currentColor" : "none"} fill-opacity={p.heat ? 1 : 0.12} stroke="currentColor" stroke-width=".4" />;
        }}</For>
        <Show when={p.sub}><For each={Array.from({ length: Math.floor(p.cols / p.sub!) }, (_, k) => k)}>{k => <rect x={x0 + cw + k * cw * p.sub!} y="6" width={cw * p.sub!} height="48" fill="none" stroke="currentColor" stroke-width="1" />}</For></Show>
        <Show when={p.graph}><path d="M64 10v42h32" fill="none" stroke="currentColor" stroke-width="1" /><polyline points="68,46 74,38 80,30 86,22 92,18" fill="none" stroke="#0072B2" stroke-width="1.4" /></Show>
      </Show>
    </svg>
  );
};

/** 0.4.53 (I9): Home sorted as in the other Datum apps: New (the blank starts, each with a picture of its table),
 *  Examples (every sample with a picture of its graph, drawn by the engine when the app was built, and chips by
 *  field; samples of modules that are off are left out) and Recent. The guide and the roadmap are in the side bar. */
const Home = () => {
  const [tpls] = createResource(() => call<Tpl[]>("templates"));
  const [recent] = createResource(() => call<{ path: string; name: string; modified: string }[]>("recent"));
  const [field, setField] = createSignal("all");
  const neu = (template: string | null) => loadOut("new_project", { template });
  const shownTpls = () => (tpls() ?? []).filter(t => sampleShown(t.id));
  const fieldOf = (t: Tpl) => t.group === "3D graphs" ? ["3d", ...sampleModules(t.id)] : sampleModules(t.id).length ? sampleModules(t.id) : ["core"];
  const fields = () => [["all", "All"], ["core", "Core"], ...MODULES.filter(([k]) => moduleOn(k)).map(([k, l]) => [k, l.split(" /")[0].split(" &")[0]]), ["3d", "3D"]].filter(([k]) => k === "all" || shownTpls().some(t => fieldOf(t).includes(k)));
  const picked = () => shownTpls().filter(t => field() === "all" || fieldOf(t).includes(field()));
  const groups = () => [...new Set(picked().map(t => t.group))];
  const Tile = (p: { pic: JSX.Element; name: string; desc: string; run: () => void }) => <button class="tile" onClick={p.run}><div class="pic">{p.pic}</div><b>{p.name}</b><span>{p.desc}</span></button>;
  return (
    <div class="home">
      <div>
        <h1>Good {new Date().getHours() < 12 ? "morning" : new Date().getHours() < 18 ? "afternoon" : "evening"}</h1>
        <h2>New</h2>
        <div class="tiles">
          <Tile pic={<TablePic cols={4} empty />} name="Empty project" desc="Nothing in it yet: add tables, import data or open an example when you are ready." run={() => neu("empty")} />
          <Tile pic={<TablePic cols={4} x />} name="XY table" desc="An X column and data sets with replicates: enter data and analyse it; add a graph later." run={() => neu("table")} />
          <Tile pic={<TablePic cols={3} x graph />} name="XY table and graph" desc="The same table with its graph." run={() => neu(null)} />
          <Tile pic={<TablePic cols={4} />} name="Column table" desc="Groups side by side, one value per row: t-tests, ANOVA, descriptive statistics." run={() => neu("column")} />
          <Tile pic={<TablePic cols={7} x sub={3} />} name="Grouped table" desc="Rows × data sets with replicates side by side: two-way ANOVA and grouped bars." run={() => neu("grouped")} />
          <Tile pic={<TablePic cols={6} heat />} name="Matrix (3D) table" desc="Z on an X–Y grid, with its 3D surface: contour maps, heat maps and 3D graphs." run={() => neu("matrix")} />
          <Tile pic={<svg class="ic"><use href="#i-import" /></svg>} name="Import data" desc="A CSV, TXT or .xlsx file into a new XY table." run={async () => { if (!out()) await loadOut("new_project", { template: null }); importFile(); }} />
        </div>
        <h2 class="exh">Examples <span class="muted small">{shownTpls().length} ready-made projects with data, analyses and graphs</span></h2>
        <div class="chips"><For each={fields()}>{([k, l]) => <button classList={{ on: field() === k }} onClick={() => setField(k)}>{l}</button>}</For></div>
        <div class="examples">
          <For each={groups()}>{g => <>
            <h3>{g}</h3>
            <div class="tiles"><For each={picked().filter(t => t.group === g)}>{t => <Tile pic={<SamplePic t={t} />} name={t.name} desc={t.desc} run={() => neu(t.id)} />}</For></div>
          </>}</For>
        </div>
        <h2>Recent</h2>
        <table class="recent"><tbody>
          <For each={recent() ?? []} fallback={<tr><td class="muted">Projects you open or save appear here.</td></tr>}>{r => <tr class="f" onClick={() => loadOut("open", { path: r.path })}><td><b>{r.name}</b><div class="p">{r.path}</div></td><td class="p">{r.modified}</td></tr>}</For>
        </tbody></table>
      </div>
      <UpdateCard />
    </div>
  );
};
/** A sample's graph as the engine draws it (ui/public/samples, made by scripts/sample_pics.py); its data as a line if the picture is missing. */
const SamplePic = (p: { t: Tpl }) => {
  const [bad, setBad] = createSignal(false);
  return <Show when={!bad()} fallback={<Mini t={p.t} />}><img class="spic" src={`samples/${p.t.id}.png`} alt="" loading="lazy" onError={() => setBad(true)} /></Show>;
};

const UpdateCard = () => {
  const [pct, setPct] = createSignal<number | null>(null);
  const [ver] = createResource(() => call<string>("version"));
  onMount(() => { listen("update-progress", (p: number) => setPct(p)); if (!update()) checkUpdate(true); });
  const run = async () => { const u = update(); if (!u?.url) return; setPct(0); await call("install_update", { url: u.url, sums: u.sums }); setPct(null); };
  // 0.6.38 (#153): the installer closes the app, so unsaved changes are offered for saving first, as when closing
  const install = () => (out()?.dirty && !out()?.embedded ? D.confirmClose(() => { run(); }) : run());
  return (
    <div class="card">
      <div class="brand"><img src="logo.svg" alt="" /><div><b>Datum Plot</b><span class="muted">Version {ver()}{opts().beta ? " · beta channel" : ""}</span></div></div>
      <Show when={update()} fallback={<><span class="pill">{checking() ? "Checking for updates…" : "Not checked yet"}</span><button class="btn wide" disabled={checking()} onClick={() => checkUpdate(false)}>{checking() ? <><i class="spin" /> Checking…</> : "Check for updates"}</button><GitHubLinks /></>}>{u => <>
        <Show when={u().available} fallback={<span class="pill ok">You have the latest version</span>}><span class="pill warn">Version {u().latest}{u().beta ? " (beta)" : ""} is ready</span></Show>
        <Show when={u().available && u().url}><button class="btn pri wide" disabled={pct() !== null} onClick={install}>{pct() === null ? `Update now (${Math.round(u().size / 1048576)} MB)` : `Downloading… ${pct()}%`}</button></Show>
        <Show when={pct() !== null}><div class="prog"><i style={{ width: `${pct()}%` }} /></div></Show>
        <button class="btn wide" disabled={checking()} onClick={() => checkUpdate(false)}>{checking() ? <><i class="spin" /> Checking…</> : "Check again"}</button>
        <Show when={checkedAt() && !checking()}><span class="muted small">Checked at {checkedAt()}</span></Show>
        <GitHubLinks />
        <EngineLine />
        <div class="notes"><h4>What's new{u().latest ? ` in ${u().latest}` : ""}</h4><div innerHTML={md(u().notes || "Release notes will appear here.")} /></div>
      </>}</Show>
    </div>
  );
};
const EngineLine = () => <p class="muted small engine">{engine()?.versions ? `Engine: ${Object.entries(engine()!.versions!).filter(([k]) => k !== "ok").map(([k, v]) => `${k} ${v}`).join(" · ")}` : engine()?.error ? `Engine: ${engine()!.error}` : "Engine: starting…"}</p>;

const Export = () => (
  <div><h1>Export</h1>
    <Show when={graph()} fallback={<p class="muted">Open a graph first (sidebar › Graphs), then come back here to export it.</p>}>{g => <>
      <p class="muted">Exporting <b>{g().name}</b> at its size, {g().settings.width} × {g().settings.height} mm.</p>
      <div class="tiles">
        <For each={[["png", "PNG picture", "For slides, documents and the web. 300 dpi by default."], ["tiff", "TIFF picture", "What many journals ask for, at 300–1200 dpi."], ["svg", "SVG vector", "Sharp at any size; text stays editable in drawing programs."],
          ["pdf", "PDF vector", "For LaTeX, print shops and archiving."], ["eps", "EPS vector", "For older publishing tools."]]}>{([k, n, d]) =>
          <button class="tile" onClick={() => C.exportG(k)}><div class="pic"><svg class="ic"><use href="#i-image" /></svg><small>.{k}</small></div><b>{n}</b><span>{d}</span></button>}</For>
        <button class="tile" onClick={() => { setBackstage(null); C.copyG(); }}><div class="pic"><svg class="ic"><use href="#i-copy" /></svg></div><b>Copy picture</b><span>Paste the graph straight into a document, slides or an email.</span></button>
        <button class="tile" onClick={() => setBackstage("print")}><div class="pic"><svg class="ic"><use href="#i-print" /></svg></div><b>Print or save as PDF</b><span>A page with the graph, headers and footers.</span></button>
      </div>
    </>}</Show>
    {/* 0.5.2 (G10): the whole project as a study anyone can check */}
    <h2>Study</h2>
    <div class="tiles">
      <button class="tile" onClick={() => { setBackstage(null); exportStudy(); }}><div class="pic"><svg class="ic"><use href="#i-export" /></svg><small>.zip</small></div><b>Export Study</b><span>The project, its data, versions, settings, results and figures in one file that anyone can replay.</span></button>
      <button class="tile" onClick={() => { setBackstage(null); replayStudy(); }}><div class="pic"><svg class="ic"><use href="#i-check" /></svg><small>.zip</small></div><b>Replay Study</b><span>Run a study's analyses again on its own data and check every value.</span></button>
    </div>
  </div>
);

/** One option: name and a one-line explanation on the left, the control on the right. */
/** 0.6.0 (J18): once, on the first start, when Windows uses a language the window has: use it? English stays unless
 *  the user says yes; the question is not asked again either way. */
export const askLanguage = async (o: Options) => {
  const l = systemLang();
  if (o.langAsked || !l || (o.lang && o.lang !== "en")) return;
  await loadLang(l);
  const name = LANGS.find(x => x[0] === l)![1];
  let chose = false;
  openDialog(() => {
    onCleanup(() => { if (!chose) setLanguage({ langAsked: true }); });
    return <Dialog title={`Language · ${inLang(l, () => t("Language"))}`} okText={`Use ${name}`} cancel="Keep English" ok={() => { chose = true; setLanguage({ lang: l, langAsked: true }); }}>
      <div class="asklang"><p>{`Use ${name} for the menus, dialogs, messages and results?`}</p><p lang={l}>{inLang(l, () => t("Use {0} for the menus, dialogs, messages and results?", name))}</p>
        <p class="muted">You can change it at any time in File › Options › Language, or on the View tab.</p></div>
    </Dialog>;
  });
};
const Opt = (p: { l: string; hint?: string; children: JSX.Element }) => <div class="opt"><div><b>{p.l}</b>{p.hint && <small>{p.hint}</small>}</div><div class="ctl">{p.children}</div></div>;
const Sec = (p: { t: string; about: string; children: JSX.Element }) => <section class="osec"><h3>{p.t}</h3><p class="muted">{p.about}</p>{p.children}</section>;

const OptionsPage = () => {
  const [o, setO] = createSignal<Options>({ ...opts() });
  const save = async () => { const r = await call<Out>("set_options", { opts: o() }); if (r) { setOpts(o()); setOut(r); toast("Options saved.", true); } };
  const put = <K extends keyof Options>(k: K, v: Options[K]) => setO({ ...o(), [k]: v });
  return (
    <div class="options"><h1>Options</h1>
      <p class="muted">Settings for Datum Plot on this computer. Defaults for new tables and graphs apply when they are created; change an open graph with Format Graph.</p>
      <Sec t="Language" about="The language of the menus, dialogs, messages, results and help. English is the default.">
        <Opt l="Language" hint="Changes the window at once; your data, titles and projects stay as they are."><LangPick value={o().lang || "en"} set={v => { put("lang", v); setLanguage({ lang: v }); }} /></Opt>
        <Opt l="Statistical terms" hint="P value, SD, SEM, CI, R², ANOVA, t test and the like stay in English unless this is ticked; a tip gives the meaning."><Check label="Translate statistical terms too" value={!!o().langTerms} set={v => { put("langTerms", v); setLanguage({ langTerms: v }); }} /></Opt>
        <Opt l="Text in graphs" hint="Axis titles, legends and labels that Datum Plot writes in graphs stay in English (as most papers are) unless this is ticked. Text you type is never changed."><Check label="Draw the graphs' own text in this language" value={!!o().langGraphs} set={v => { put("langGraphs", v); setLanguage({ langGraphs: v }); }} /></Opt>
      </Sec>
      <Sec t="General" about="How the window looks and numbers are shown.">
        <Opt l="Theme" hint="Auto follows the Windows light or dark setting."><Pick value={o().theme || "auto"} set={v => { put("theme", v); setThemeRaw(v); applyTheme(); }} options={[["auto", "Auto (follow Windows)"], ["light", "Light"], ["dark", "Dark"]]} /></Opt>
        <Opt l="Dates" hint="How typed and pasted dates such as 05/11/2026 are read."><Pick value={o().dateOrder || "dmy"} set={v => put("dateOrder", v)} options={[["dmy", "Day first (05/11/2026 = 5 November)"], ["mdy", "Month first (11/05/2026 = 5 November)"]]} /></Opt>
        <Opt l="Decimals in data tables" hint="Values are stored exactly; this is only how they are shown."><Pick value={String(o().decimals)} set={v => put("decimals", +v)} options={[["-1", "As typed"], ["0", "0"], ["1", "1"], ["2", "2"], ["3", "3"], ["4", "4"], ["6", "6"]]} /></Opt>
      </Sec>
      <Sec t="Start-up and saving" about="What happens when Datum Plot starts, and how your work is protected.">
        <Opt l="When Datum Plot starts" hint="Open the File page, or reopen the project you used last."><Pick value={o().openLast ? "last" : "home"} set={v => put("openLast", v === "last")} options={[["home", "Show the File page"], ["last", "Reopen the last project"]]} /></Opt>
        <Opt l="Recovery copy every" hint="A copy is kept while you work, so a crash or power cut loses little. 0 turns it off."><span class="inline"><input type="number" min="0" style={{ width: "70px" }} value={o().autosave} onChange={e => put("autosave", +e.currentTarget.value)} /> minutes</span></Opt>
      </Sec>
      <Sec t="New data tables" about="How a new XY table is set up.">
        <Opt l="Enter values as" hint="Replicates, or a mean with its SD or SEM and N."><Pick value={o().entry} set={v => put("entry", v)} options={[["rep", "Replicate values"], ["msn", "Mean, SD and N"], ["mesn", "Mean, SEM and N"]]} /></Opt>
        <Opt l="Replicates per data set" hint="Sub-columns Y1, Y2, … for each data set."><input type="number" min="1" max="50" value={o().reps} onChange={e => put("reps", Math.max(1, Math.min(50, +e.currentTarget.value)))} /></Opt>
      </Sec>
      <Sec t="New graphs" about="The look of every new graph.">
        <Opt l="Error bars" hint="What the bars through each mean show."><Pick value={o().error} set={v => put("error", v)} options={ERRORS} /></Opt>
        <Opt l="Size" hint="Width and height in millimetres; 85 mm is a journal's single column."><span class="inline"><input type="number" min="10" max="1000" style={{ width: "80px" }} value={o().width} onChange={e => put("width", +e.currentTarget.value)} /> × <input type="number" min="10" max="1000" style={{ width: "80px" }} value={o().height} onChange={e => put("height", +e.currentTarget.value)} /> mm
          <Pick value="" set={v => { const z = SIZES.find(q => q[0] === v); if (z) setO({ ...o(), width: z[1], height: z[2] }); }} options={[["", "Journal sizes…"], ...SIZES.map(z => [z[0], z[0]] as [string, string])]} /></span></Opt>
        <Opt l="Font" hint="One font and size for the whole graph."><span class="inline"><Pick value={o().font} set={v => put("font", v)} options={FONTS} /><input type="number" min="5" max="36" step="0.5" style={{ width: "64px" }} value={o().fontSize} onChange={e => put("fontSize", +e.currentTarget.value)} /> pt</span></Opt>
        <Opt l="Font for new layouts" hint="Panel letters and texts on layouts, and their graphs when a layout's Same font for all graphs is ticked. Each layout can change it (its Font ▾ menu)."><span class="inline"><Pick value={o().layoutFont || "Arial"} set={v => put("layoutFont", v)} options={FONTS} />
          {/* 0.6.17 (#118) */}<input type="number" min="5" max="48" step="0.5" style={{ width: "64px" }} title="The font size a new layout starts with (posters and slides keep their own)" value={o().layoutFontSize || 8} onChange={e => put("layoutFontSize", Math.min(48, Math.max(5, +e.currentTarget.value || 8)))} /> pt</span></Opt>
        <Opt l="Axes" hint="Open axes, or a framed box."><Pick value={o().style} set={v => put("style", v)} options={[["prism", "Open, ticks out"], ["frame", "Framed box, ticks in"]]} /></Opt>
        {/* 0.4.9 (#46): one of the Graph › Styles (built-in or your own) that every new graph starts with */}
        <Opt l="Style for new graphs" hint="Every new graph starts with this style: its fonts, size and colours, and your own styles' look for the data sets (error-bar colour, strengths). Save one from a graph with Graph › Styles › Save This Graph's Style."><Pick value={o().newStyle ?? ""} set={v => {
          const look = v ? (STYLES.find(x => x[0] === v)?.[1] ?? (o().styles ?? {})[v]) : undefined;
          setO({ ...o(), newStyle: look ? v : "", newLook: (look ?? {}) as Record<string, unknown> });
        }} options={[["", "None (the settings above)"], ...STYLES.map(x => [x[0], x[0]] as [string, string]), ...Object.keys(o().styles ?? {}).map(n => [n, `${n} (yours)`] as [string, string])]} /></Opt>
        <Opt l="Picture resolution" hint="For PNG and TIFF export and copied pictures."><Pick value={String(o().dpi)} set={v => put("dpi", +v)} options={[["150", "150 dpi"], ["300", "300 dpi"], ["600", "600 dpi"], ["1200", "1200 dpi"]]} /></Opt>
      </Sec>
      <Sec t="Printing and branding" about="Your organisation and logo can go in page headers (File › Print).">
        <Opt l="Paper" hint="Default paper for printouts."><span class="inline"><Pick value={o().paper || "A4"} set={v => put("paper", v)} options={PAPERS.map(p => p[0])} /><Pick value={o().landscape ? "1" : "0"} set={v => put("landscape", v === "1")} options={[["0", "Portrait"], ["1", "Landscape"]]} /></span></Opt>
        <Opt l="Organisation" hint="Shown in headers and footers with &[Company]."><Text value={o().company} set={v => put("company", v)} /></Opt>
        <Opt l="Logo" hint="PNG or JPG for page headers (&[Logo])."><span class="inline">{o().logo && <img src={o().logo} class="logoprev" />}<button class="btn sm" onClick={async () => { const l = await call<string | null>("pick_logo"); if (l) put("logo", l); }}>Choose picture…</button>{o().logo && <button class="btn sm" onClick={() => put("logo", "")}>Remove</button>}</span></Opt>
      </Sec>
      {/* 0.4.48 (K1) */}
      <Sec t="Modules" about="The tools of each field. Switching a module off only hides its commands and samples; projects that use it still open and work.">
        <Opt l="Core" hint="Tables, statistics, comparing groups, regression and curve fits, graphs, layouts, exports and the AI Link. Always on."><Check label="Always on" value={true} set={() => {}} /></Opt>
        <For each={MODULES}>{([id, name, what]) => <Opt l={name} hint={what}><Check label="On" value={!(o().modulesOff ?? []).includes(id)} set={v => setO({ ...o(), modulesAsked: true, modulesOff: v ? (o().modulesOff ?? []).filter(x => x !== id) : [...(o().modulesOff ?? []), id] })} /></Opt>}</For>
      </Sec>
      <Sec t="Updates" about="Datum Plot checks GitHub for new versions when it starts. Updates install from File › Updates.">
        <Opt l="Beta versions" hint="Get new features early. They may have bugs."><Check label="Get beta versions" value={o().beta} set={v => put("beta", v)} /></Opt>
      </Sec>
      <p class="osave"><button class="btn pri" onClick={save}>Save options</button><span class="muted">Datum Plot keeps everything on this computer. It connects only to GitHub: to check for updates and to download the guide.</span></p>
    </div>
  );
};

export const Backstage = () => (
  <div class="bs">
    <aside>
      <button class="back" onClick={() => out() && setBackstage(null)} title="Back">←</button>
      <For each={[["home", "home", "Home"], ["new", "new", "New"], ["open", "open", "Open"], ["import", "import", "Import"], ["save", "save", "Save"], ["saveas", "save", "Save As"], ["export", "export", "Export"], ["print", "print", "Print"]]}>{([k, i, l]) =>
        <button classList={{ on: backstage() === k }} onClick={() => {
          if (k === "open") C.open(); else if (k === "import") importFile(); else if (k === "new") newTable(); else if (k === "save") C.save(); else if (k === "saveas") C.save(true);
          else setBackstage(k);
        }}><Icon n={i} size={22} />{l}</button>}</For>
      {/* 0.4.53 (I9): the guide and the roadmap here, as in the other Datum apps */}
      <button onClick={() => D.guide()}><Icon n="help" size={22} />User guide</button>
      <button classList={{ on: backstage() === "roadmap" }} onClick={() => setBackstage("roadmap")}><Icon n="list" size={22} />Roadmap</button>
      <span class="grow" />
      <button classList={{ on: backstage() === "options" }} onClick={() => setBackstage("options")}><Icon n="opts" size={22} />Options</button>
      <button classList={{ on: backstage() === "about" }} onClick={() => setBackstage("about")}><Icon n="upd" size={22} />Updates</button>
    </aside>
    <section class="bsmain">
      <Show when={backstage() === "home"}><Home /></Show>
      <Show when={backstage() === "export"}><Export /></Show>
      <Show when={backstage() === "options"}><OptionsPage /></Show>
      <Show when={backstage() === "roadmap"}><RoadmapPage /></Show>
      <Show when={backstage() === "print"}><PrintPage /></Show>
      <Show when={backstage() === "about"}><div class="about"><h1>Updates</h1><UpdateCard /><p><button class="btn" onClick={() => D.shortcuts()}>Keyboard shortcuts</button></p></div></Show>
    </section>
  </div>
);
