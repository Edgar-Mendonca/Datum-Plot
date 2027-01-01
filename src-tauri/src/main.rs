//! Datum Plot desktop shell: owns the open project, files, options and recovery, talks to the
//! window, and passes graphs to the Python engine.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod ai;
mod embed;
mod mem;
mod py;
mod runtime;
mod update;

use datum_core::{assist::{self, graph_for}, doc::{write_atomic, Doc, Op}, templates, DataSet, Entry, GraphSettings, Project, Table};
use py::{Calc, Engine, Py};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{path::{Path, PathBuf}, sync::{Mutex, PoisonError}};
use tauri::{AppHandle, Emitter, Manager, State, WindowEvent};
use tauri_plugin_clipboard_manager::ClipboardExt;
use tauri_plugin_dialog::DialogExt;

#[derive(Clone, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
struct Options {
    /// auto, light or dark.
    theme: String,
    /// Minutes between recovery saves; 0 turns them off.
    autosave: u32,
    /// Offer beta (pre-release) versions in Check for updates.
    beta: bool,
    /// Reopen the last project at start.
    open_last: bool,
    /// Decimal places shown in data tables (-1 = as typed).
    decimals: i32,
    /// New tables: replicates per data set and how values are entered.
    reps: usize,
    entry: String,
    /// New graphs: error bars, size (mm), font, style.
    error: String,
    width: f64,
    height: f64,
    font: String,
    font_size: f64,
    style: String,
    /// Picture export resolution.
    dpi: u32,
    /// Printing and branding.
    paper: String,
    landscape: bool,
    company: String,
    logo: String,
    /// Graph styles the user saved (name → settings), for Graph › Styles.
    styles: Value,
    /// My Analyses (H2): console code the user saved (name → code). Kept with the app, never in projects,
    /// so opening someone else's project never runs code.
    snippets: Value,
    /// How dates are written (0.3.11): "dmy" day first, "mdy" month first, "" not chosen yet (the window picks from the system).
    date_order: String,
    /// 0.4.9 (#46): the style every new graph starts with: its name (for the Options page) and its settings.
    new_style: String,
    new_look: Value,
    /// 0.4.44: the AI Link was on (it comes back on at the next start).
    ai_link: bool,
    /// 0.4.48 (K1): the modules switched off (empty: all on), and whether the user chose them at the first start.
    modules_off: Vec<String>,
    modules_asked: bool,
    /// 0.4.57 (B45): curve-fit equations saved as My functions. 0.5.18: kept here (before, the window sent them but
    /// they were not saved, so they were gone at the next start).
    fit_funcs: Value,
    /// 0.5.18 (D70): saved colours and the last colours used, shared by every project.
    colours: Vec<String>,
    recent_colours: Vec<String>,
    /// 0.6.0 (J18): the window's language (en, zh-CN, ja, fr, es; English by default), whether statistical terms and
    /// the graphs' own text are translated too, and whether the first start has asked.
    lang: String,
    lang_terms: bool,
    lang_graphs: bool,
    lang_asked: bool,
    /// 0.6.6 (#118): the font of new layouts ("" = Arial).
    layout_font: String,
    /// 0.6.17 (#118): the font size a new layout starts with (0 = 8 pt; posters and slides keep their own).
    layout_font_size: f64,
}

impl Default for Options {
    fn default() -> Self {
        Self {
            theme: "auto".into(), autosave: 5, beta: false, open_last: false, decimals: -1, reps: 3, entry: "rep".into(), error: "sd".into(), width: 80.0, height: 60.0,
            font: "Arial".into(), font_size: 10.0, style: "prism".into(), dpi: 300, paper: "A4".into(), landscape: false, company: String::new(), logo: String::new(), styles: json!({}), snippets: json!({}), date_order: String::new(),
            new_style: String::new(), new_look: json!({}), ai_link: false, modules_off: Vec::new(), modules_asked: false,
            fit_funcs: json!([]), colours: Vec::new(), recent_colours: Vec::new(), lang: String::new(), lang_terms: false, lang_graphs: false, lang_asked: false, layout_font: String::new(), layout_font_size: 0.0,
        }
    }
}

impl Options {
    /// Graph settings for a new graph.
    fn graph(&self) -> GraphSettings {
        // 0.4.14 (#56): a new graph's title is its name, hidden until the user shows it
        let g = GraphSettings { error: self.error.clone(), width: self.width, height: self.height, font: self.font.clone(), font_size: self.font_size, style: self.style.clone(), title_from_name: true, show_title: false, ..Default::default() };
        styled(g, &self.new_look)
    }
    fn table(&self) -> Table {
        let entry = match self.entry.as_str() { "msn" => Entry::MeanSdN, "mesn" => Entry::MeanSemN, _ => Entry::Replicates };
        Table { sets: vec![DataSet { title: "Data set A".into(), entry, reps: self.reps.clamp(1, 50), ..Default::default() }], ..Default::default() }
    }
}

/// 0.4.9 (#46): a graph with a style's settings on top (the keys a style may set; anything else is ignored).
fn styled(g: GraphSettings, look: &Value) -> GraphSettings {
    let (Some(l), Ok(mut v)) = (look.as_object(), serde_json::to_value(&g)) else { return g };
    for k in ["font", "fontSize", "width", "height", "style", "boldTitles", "palette", "cap", "error", "setLook"] {
        if let Some(x) = l.get(k).filter(|x| !x.is_null()) {
            v[k] = x.clone();
        }
    }
    for (a, k) in [("x", "xa"), ("y", "ya")] {
        for f in ["minor", "grid"] {
            if let Some(x) = l.get(k).and_then(|o| o.get(f)).filter(|x| x.is_boolean()) {
                v[a][f] = x.clone();
            }
        }
    }
    serde_json::from_value(v).unwrap_or(g)
}

struct App {
    doc: Doc,
    opts: Options,
    rev: u64,
    /// 0.3.18: the program whose embedded graph this window edits (started with `-Embedding`).
    embedded: Option<String>,
}

struct St(Mutex<App>);
type R<T> = Result<T, String>;

/// What the window gets after every change.
#[derive(Serialize)]
struct Out<'a> {
    project: &'a Project,
    path: Option<String>,
    dirty: bool,
    undo: bool,
    redo: bool,
    /// 0.4.54: the names of the next changes Undo and Redo take back (the title bar's lists).
    undo_steps: Vec<&'static str>,
    redo_steps: Vec<&'static str>,
    rev: u64,
    embedded: Option<&'a str>,
}

fn out(a: &App) -> Value {
    let d = &a.doc;
    serde_json::to_value(Out { project: &d.p, path: d.path.as_ref().map(|p| p.display().to_string()), dirty: d.dirty, undo: d.can_undo(), redo: d.can_redo(), undo_steps: d.steps(false, 20), redo_steps: d.steps(true, 20), rev: a.rev, embedded: a.embedded.as_deref() }).unwrap_or_default()
}

fn dir(app: &AppHandle, data: bool) -> Option<PathBuf> {
    let d = if data { app.path().app_data_dir() } else { app.path().app_config_dir() }.ok()?;
    std::fs::create_dir_all(&d).ok()?;
    Some(d)
}

#[tauri::command]
fn state(st: State<St>) -> Value {
    out(&st.0.lock().unwrap_or_else(PoisonError::into_inner))
}

#[tauri::command]
fn apply(st: State<St>, op: Op) -> R<Value> {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    // New tables and graphs without settings follow the options.
    let op = match op {
        Op::AddGraph { table, settings: None } => Op::AddGraph { table, settings: Some(Box::new(a.opts.graph())) },
        Op::Import { name, entry, reps, header, rows, graph: None, dates, meta } => Op::Import { name, entry, reps, header, rows, graph: Some(Box::new(a.opts.graph())), dates, meta },
        Op::Digitize { name, calib, sets, graph: None } => Op::Digitize { name, calib, sets, graph: Some(Box::new(a.opts.graph())) },
        Op::ConvertTable { table, kind, mean, graph: None } => { let g = graph_for(&kind, a.opts.graph()); Op::ConvertTable { table, kind, mean, graph: Some(Box::new(g)) } }
        o => o,
    };
    guard(|| a.doc.apply(op))?;
    a.rev += 1;
    Ok(out(&a))
}

/// A small settings file (options, recent files, recovery details): read only if under 8 MB.
fn read_small(f: &Path) -> Option<String> {
    (std::fs::metadata(f).ok()?.len() < 8 << 20).then(|| std::fs::read_to_string(f).ok()).flatten()
}

/// Runs `f`, turning a panic into an error message (the document is untouched: edits work on a copy);
/// the panic hook has written the details to crash.log.
fn guard<T>(f: impl FnOnce() -> R<T>) -> R<T> {
    std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)).unwrap_or_else(|_| Err("Something went wrong inside Datum Plot, so that step was not done; your project is as it was. Details are in crash.log in the app's data folder.".into()))
}

/// Adds imported tables (a .pzfx project, a plate, several runs), each with its graph, as one step (A13, A14).
#[tauri::command]
fn import_tables(st: State<St>, tables: Vec<Table>) -> R<Value> {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    import_now(&mut a, tables)?;
    Ok(out(&a))
}

/// Ready tables added, each with a graph of the options' look (one Undo step); also the AI Link's imports.
fn import_now(a: &mut App, tables: Vec<Table>) -> R<()> {
    let g = a.opts.graph();
    let ops = tables.into_iter().map(|t| Op::NewTable { graph: Some(Box::new(graph_for(&t.kind, g.clone()))), table: Box::new(t) }).collect();
    guard(|| a.doc.apply(Op::Batch(ops)))?;
    a.rev += 1;
    Ok(())
}

/// File › Import Several Files: one run per file, joined when they share X (A14); with `separate`, one table
/// per file (Tools › Batch Process).
#[tauri::command]
async fn import_files(app: AppHandle, st: State<'_, St>, separate: Option<bool>, x_name: Option<String>, sheets: Option<String>) -> R<Option<Value>> {
    let Some(files) = app.dialog().file().add_filter("Data files", &["csv", "tsv", "txt", "dat", "prn", "xlsx", "xlsm"]).blocking_pick_files() else { return Ok(None) };
    let paths: Vec<String> = files.into_iter().filter_map(|f| f.into_path().ok()).map(|p| p.display().to_string()).collect();
    // 0.5.3 (A31): Batch Process picks X by the template's X title, and may take every sheet as a run
    let q = json!({ "cmd": "read_many", "paths": paths, "separate": separate.unwrap_or(false), "x_name": x_name.unwrap_or_default(), "sheets": sheets.unwrap_or_else(|| "first".into()) });
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    let tables: Vec<Table> = serde_json::from_value(r["tables"].clone()).map_err(|e| e.to_string())?;
    let mut v = import_tables(st, tables)?;
    v["notes"] = r["notes"].clone();  // 0.5.0: what happened to each file
    Ok(Some(v))
}

/// Tools › Python Console (H1): runs the user's code on the project's tables; tables it makes are added
/// (one undo step). `reset` clears the console's variables.
#[tauri::command]
async fn console(app: AppHandle, st: State<'_, St>, code: String, reset: Option<bool>) -> R<Value> {
    let q = { let a = st.0.lock().unwrap_or_else(PoisonError::into_inner); json!({ "cmd": "console", "project": a.doc.p, "code": code, "reset": reset.unwrap_or(false) }) };
    let h = app.clone();
    let mut r = tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())?
        .map_err(|e| if e.contains("longer than") { format!("The code ran for more than a minute, so the engine was restarted and the console's variables were cleared ({e}).") } else { e })?;
    let tables: Vec<Table> = serde_json::from_value(r["tables"].take()).unwrap_or_default();
    if !tables.is_empty() {
        import_tables(st, tables)?;
    }
    r["state"] = state(app.state::<St>());
    Ok(r)
}

/// Modules › guided tasks (0.5.4 on, K3–K7): the engine reads the chosen files (or the given values) by role and unit,
/// makes the tables, and says what happened to every input; the tables are added as one step and the window then adds
/// each table's analysis (`plan`).
#[tauri::command]
async fn workflow(app: AppHandle, st: State<'_, St>, kind: String, opts: Value, files: Option<bool>) -> R<Option<Value>> {
    let paths: Vec<String> = if files.unwrap_or(true) {
        let Some(fs) = app.dialog().file().add_filter("Data files", &["csv", "tsv", "txt", "dat", "prn", "xlsx", "xlsm"]).blocking_pick_files() else { return Ok(None) };
        fs.into_iter().filter_map(|f| f.into_path().ok()).map(|p| p.display().to_string()).collect()
    } else {
        vec![]
    };
    let q = json!({ "cmd": "workflow", "kind": kind, "paths": paths, "opts": opts });
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    let tables: Vec<Table> = serde_json::from_value(r["tables"].clone()).map_err(|e| e.to_string())?;
    let mut v = import_tables(st, tables)?;
    for k in ["plan", "status", "rows", "columns", "summary"] {
        v[k] = r[k].clone();
    }
    Ok(Some(v))
}

/// File › Export Study (G10, 0.5.2): the project, its data, the versions and settings, the results and the figures in
/// one .zip that Replay Study (or `DatumPlot --replay`) checks.
#[tauri::command]
async fn export_study(app: AppHandle, st: State<'_, St>) -> R<Option<String>> {
    let (name, project) = { let a = st.0.lock().unwrap_or_else(PoisonError::into_inner); (a.doc.p.name.clone(), serde_json::to_value(&a.doc.p).map_err(|e| e.to_string())?) };
    let Some(path) = app.dialog().file().add_filter("Datum Plot study", &["zip"]).set_file_name(format!("{name} study.zip")).blocking_save_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    let q = json!({ "cmd": "study", "project": project, "path": path.display().to_string(), "app": env!("CARGO_PKG_VERSION") });
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    Ok(Some(path.display().to_string()))
}

/// File › Replay Study (G10): runs every analysis of a study again and compares each value with the saved one.
#[tauri::command]
async fn replay_study(app: AppHandle) -> R<Option<Value>> {
    let Some(path) = app.dialog().file().add_filter("Datum Plot study", &["zip"]).blocking_pick_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    let q = json!({ "cmd": "study", "replay": true, "path": path.display().to_string() });
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    Ok(Some(r))
}

/// Help › Verification (J4, 0.7.0): the NIST reference datasets run through the engine's analyses.
#[tauri::command]
async fn verify(app: AppHandle) -> R<Value> {
    let q = json!({ "cmd": "verify", "app": env!("CARGO_PKG_VERSION") });
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())?
}

/// `DatumPlot --replay study.zip [report.txt]` (G10, 0.5.2): replays a study without a window, writes the check list
/// beside the study (or to report.txt), and exits 0 when everything agrees, 1 when something differs, 2 when it
/// cannot replay. The installed app uses the Python engine it prepared on its first start.
fn replay_cli(args: &[String]) -> i32 {
    let Some(zip) = args.first() else {
        eprintln!("Usage: DatumPlot --replay study.zip [report.txt]");
        return 2;
    };
    let report = args.get(1).cloned().unwrap_or_else(|| format!("{zip}.replay.txt"));
    let fail = |msg: String| {
        let _ = std::fs::write(&report, &msg);
        eprintln!("{msg}");
        2
    };
    let here = std::env::current_exe().ok().and_then(|p| p.parent().map(Path::to_path_buf));
    let script = here.map(|d| d.join("py").join("replay.py")).filter(|p| p.exists()).unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../py/replay.py"));
    let python = if cfg!(windows) && !cfg!(debug_assertions) {
        let exe = std::env::var_os("LOCALAPPDATA").map(PathBuf::from).unwrap_or_default().join("com.edgarmendonca.datumplot").join("runtime").join(runtime::number().to_string()).join("python.exe");
        if !exe.exists() {
            return fail("Start Datum Plot once first: it prepares its Python engine on the first start.".into());
        }
        exe
    } else {
        PathBuf::from(if cfg!(windows) { "python" } else { "python3" })
    };
    let mut cmd = std::process::Command::new(python);
    cmd.args(["-X", "utf8"]).arg(&script).arg(zip).arg(&report);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    match cmd.output() {
        Ok(o) => {
            print!("{}", String::from_utf8_lossy(&o.stdout));
            if o.status.code() == Some(2) && !std::path::Path::new(&report).exists() {
                let _ = std::fs::write(&report, String::from_utf8_lossy(&o.stdout).as_bytes());
            }
            o.status.code().unwrap_or(2)
        }
        Err(e) => fail(format!("Could not start the Python engine: {e}")),
    }
}

/// Tools › Notebook: the project as a Jupyter notebook (.ipynb) (H5).
#[tauri::command]
async fn export_notebook(app: AppHandle, st: State<'_, St>) -> R<Option<String>> {
    let (name, project) = { let a = st.0.lock().unwrap_or_else(PoisonError::into_inner); (a.doc.p.name.clone(), serde_json::to_value(&a.doc.p).map_err(|e| e.to_string())?) };
    let Some(path) = app.dialog().file().add_filter("Jupyter notebook", &["ipynb"]).set_file_name(format!("{name}.ipynb")).blocking_save_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    let q = json!({ "cmd": "notebook", "project": project, "path": path.display().to_string() });
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    Ok(Some(path.display().to_string()))
}

/// The region tool (E5): statistics of each curve between two X values (and Y values, for a box); 0.4.66 (E12)
/// `mode` integrate, fit (`model`), peaks or fft for the region kept on the graph.
#[tauri::command]
#[allow(clippy::too_many_arguments)]
async fn region(app: AppHandle, st: State<'_, St>, table: u32, x0: f64, x1: f64, y0: Option<f64>, y1: Option<f64>, mode: Option<String>, model: Option<String>) -> R<Value> {
    let q = {
        let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        json!({ "cmd": "region", "table": a.doc.p.table(table).ok_or("That data table no longer exists.")?, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "mode": mode, "model": model })
    };
    tauri::async_runtime::spawn_blocking(move || app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&app, &q)).await.map_err(|e| e.to_string())?
}

/// Tools › Slides (.pptx or .odp, one graph per slide) or Document (.docx or .odt: graphs, results, methods) (G5).
/// A Save dialog offering each file type; a name typed without one of their extensions gets the first.
fn save_as(app: &AppHandle, name: &str, types: &[(&str, &str)]) -> Option<PathBuf> {
    let d = types.iter().fold(app.dialog().file(), |d, (l, e)| d.add_filter(format!("{l} (.{e})"), &[*e]));
    let path = d.set_file_name(format!("{name}.{}", types[0].1)).blocking_save_file()?.into_path().ok()?;
    let ok = path.extension().and_then(|e| e.to_str()).is_some_and(|e| types.iter().any(|(_, x)| x.eq_ignore_ascii_case(e)));
    Some(if ok { path } else { path.with_extension(types[0].1) })
}

#[tauri::command]
async fn export_report(app: AppHandle, st: State<'_, St>, kind: String) -> R<Option<String>> {
    let (name, project) = { let a = st.0.lock().unwrap_or_else(PoisonError::into_inner); (a.doc.p.name.clone(), serde_json::to_value(&a.doc.p).map_err(|e| e.to_string())?) };
    let types: [(&str, &str); 2] = if kind == "slides" { [("Slides", "pptx"), ("OpenDocument slides", "odp")] } else { [("Document", "docx"), ("OpenDocument text", "odt")] };
    let Some(path) = save_as(&app, &name, &types) else { return Ok(None) };
    let q = json!({ "cmd": "report", "kind": kind, "project": project, "path": path.display().to_string() });
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    Ok(Some(path.display().to_string()))
}

/// Analyze › New Design (B35): a two-level factorial design as a new table, its runs in a random order.
/// A typed date as days since 1970 (for date boxes in the window: axis limits), or None.
#[tauri::command]
fn date_number(text: String) -> Option<f64> {
    datum_core::doc::date_number(&text, datum_core::doc::DAY_FIRST.load(std::sync::atomic::Ordering::Relaxed)).or_else(|| datum_core::doc::number(&text))
}

#[tauri::command]
fn new_design(st: State<St>, factors: usize, half: bool, reps: usize, centers: usize) -> R<Value> {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let t = Table::design(factors, half, reps, centers);
    let g = graph_for(&t.kind, a.opts.graph());
    guard(|| a.doc.apply(Op::NewTable { table: Box::new(t), graph: Some(Box::new(g)) }))?;
    a.rev += 1;
    Ok(out(&a))
}

/// A new, empty table of the given kind with its graph.
#[tauri::command]
fn new_table(st: State<St>, kind: Option<String>) -> R<Value> {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let t = assist::blank(kind.as_deref().unwrap_or("xy"), a.opts.table(), None);
    let g = graph_for(&t.kind, a.opts.graph());
    let (table, graph) = (Box::new(Table { name: String::new(), ..t }), Some(Box::new(g)));
    a.doc.apply(Op::NewTable { table, graph })?;
    a.rev += 1;
    Ok(out(&a))
}

#[tauri::command]
fn history(st: State<St>, redo: bool, steps: Option<usize>) -> Value {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    for _ in 0..steps.unwrap_or(1).clamp(1, 100) {  // 0.4.54: several at once, from the title bar's list
        if redo { a.doc.redo() } else { a.doc.undo() }
    }
    a.rev += 1;
    out(&a)
}

#[tauri::command]
fn templates() -> Vec<templates::Tpl> {
    templates::list()
}

#[tauri::command]
fn new_project(st: State<St>, template: Option<String>) -> R<Value> {
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    new_project_now(&mut a, template)?;
    Ok(out(&a))
}

/// The work of `new_project`, also for the AI Link (0.4.47).
fn new_project_now(a: &mut App, template: Option<String>) -> R<()> {
    // 0.3.13: three blank starts on Home: an XY table with its graph, an XY table alone, a column table alone.
    let blank = matches!(template.as_deref(), None | Some("table") | Some("column") | Some("grouped") | Some("matrix") | Some("empty"));
    let mut p = if blank {
        let mut p = Project::new("Project1");
        match template.as_deref() {
            Some("table") => p.add_table(a.opts.table(), None),
            Some("column") => p.add_table(Table::column(3), None),
            // 0.4.53 (I9): two more blank starts on Home: a grouped table, and a matrix with its 3D surface
            Some("grouped") => p.add_table(Table::grouped(3, 2), None),
            Some("matrix") => p.add_table(Table::matrix(5, 5), Some(GraphSettings { column: "surface".into(), palette: "viridis".into(), ..a.opts.graph() })),
            Some("empty") => 0,
            _ => p.add_table(a.opts.table(), Some(a.opts.graph())),
        };
        p
    } else {
        templates::build(template.as_deref()).ok_or("Unknown template.")?
    };
    if !blank {
        let s = a.opts.graph();
        for g in &mut p.graphs {
            let t = g.settings.clone();
            g.settings = GraphSettings { x: t.x, y: t.y, line: t.line, error: t.error, overlays: t.overlays, points: t.points, column: t.column, sets: t.sets, palette: t.palette, legend: t.legend, ..s.clone() };
        }
    }
    a.doc = Doc::new(p);
    a.rev += 1;
    Ok(())
}

fn pick(app: &AppHandle, name: &str, exts: &[&str]) -> Option<PathBuf> {
    app.dialog().file().add_filter(name, exts).blocking_pick_file().and_then(|f| f.into_path().ok())
}

#[tauri::command]
async fn open(app: AppHandle, st: State<'_, St>, path: Option<String>) -> R<Option<Value>> {
    let Some(path) = path.map(PathBuf::from).or_else(|| pick(&app, "Datum Plot", &["dplot"])) else { return Ok(None) };
    let d = guard(|| Doc::open(&path))?;
    remember(&app, &path);
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    a.doc = d;
    a.rev += 1;
    Ok(Some(out(&a)))
}

#[tauri::command]
async fn save(app: AppHandle, st: State<'_, St>, as_new: bool) -> R<Option<Value>> {
    let (known, name) = {
        let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        (a.doc.path.clone().filter(|_| !as_new), a.doc.p.name.clone())
    };
    let path = match known {
        Some(p) => p,
        None => match app.dialog().file().add_filter("Datum Plot", &["dplot"]).set_file_name(format!("{name}.dplot")).blocking_save_file() {
            Some(f) => f.into_path().map_err(|e| e.to_string())?,
            None => return Ok(None),
        },
    };
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    if a.doc.path.is_none() || as_new {
        if let Some(stem) = path.file_stem() {
            a.doc.p.name = stem.to_string_lossy().into_owned();
        }
    }
    a.doc.save(&path)?;
    remember(&app, &path);
    clear_recovery(&app);
    a.rev += 1;
    Ok(Some(out(&a)))
}

#[tauri::command]
async fn save_file(app: AppHandle, name: String, data: String) -> R<Option<String>> {
    let ext = name.rsplit('.').next().unwrap_or("txt").to_string();
    let Some(path) = app.dialog().file().add_filter(ext.to_uppercase(), &[&ext]).set_file_name(&name).blocking_save_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    write_atomic(&path, data.as_bytes())?;
    Ok(Some(path.display().to_string()))
}

const B64: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
fn base64(bytes: &[u8]) -> String {
    let mut s = String::with_capacity(bytes.len() * 4 / 3 + 4);
    for ch in bytes.chunks(3) {
        let n = (ch[0] as u32) << 16 | (*ch.get(1).unwrap_or(&0) as u32) << 8 | *ch.get(2).unwrap_or(&0) as u32;
        for k in 0..4 {
            s.push(if k <= ch.len() { B64[(n >> (18 - 6 * k) & 63) as usize] as char } else { '=' });
        }
    }
    s
}

/// Reads a picture for page headers and returns it as a data URL.
#[tauri::command]
async fn pick_logo(app: AppHandle) -> R<Option<String>> {
    let Some(path) = pick(&app, "Pictures", &["png", "jpg", "jpeg", "svg", "gif"]) else { return Ok(None) };
    if std::fs::metadata(&path).map_err(|e| e.to_string())?.len() > 1_500_000 {
        return Err("Choose a picture smaller than 1.5 MB.".into());
    }
    let bytes = std::fs::read(&path).map_err(|e| e.to_string())?;
    let mime = match path.extension().and_then(|e| e.to_str()).unwrap_or("").to_lowercase().as_str() { "svg" => "image/svg+xml", "jpg" | "jpeg" => "image/jpeg", "gif" => "image/gif", _ => "image/png" };
    Ok(Some(format!("data:{mime};base64,{}", base64(&bytes))))
}

/// 0.4.1 (E8): a picture of a graph to digitize, as a data URL with its file name.
#[tauri::command]
async fn pick_picture(app: AppHandle) -> R<Option<Value>> {
    let Some(path) = pick(&app, "Pictures of graphs", &["png", "jpg", "jpeg", "gif", "bmp", "webp"]) else { return Ok(None) };
    if std::fs::metadata(&path).map_err(|e| e.to_string())?.len() > 40_000_000 {
        return Err("Choose a picture smaller than 40 MB.".into());
    }
    let bytes = std::fs::read(&path).map_err(|e| e.to_string())?;
    let ext = path.extension().and_then(|e| e.to_str()).unwrap_or("").to_lowercase();
    let mime = match ext.as_str() { "jpg" | "jpeg" => "image/jpeg", "gif" => "image/gif", "bmp" => "image/bmp", "webp" => "image/webp", _ => "image/png" };
    let name = path.file_stem().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
    Ok(Some(json!({ "name": name, "data": format!("data:{mime};base64,{}", base64(&bytes)) })))
}

// ---------- graphs: drawn by the Python engine ----------

/// The engine's request for a graph: its settings and its table's data.
/// 0.6.0 (J18): the graphs' own text in the window's language (English → translated), set by the window when
/// File › Options › Language asks for it; none = English. Every graph request carries it, so cached pictures and
/// exports follow the choice.
static GRAPH_TEXT: Mutex<Option<Value>> = Mutex::new(None);
fn drawn(s: &datum_core::GraphSettings) -> Value {
    let mut v = serde_json::to_value(s).unwrap_or_default();
    if let Some(m) = GRAPH_TEXT.lock().unwrap_or_else(PoisonError::into_inner).clone() { v["_tr"] = m; }
    v
}
#[tauri::command]
fn set_graph_text(map: Value) {
    *GRAPH_TEXT.lock().unwrap_or_else(PoisonError::into_inner) = map.as_object().filter(|m| !m.is_empty()).map(|_| map.clone());
}

fn graph_req(st: &St, id: u32, cmd: &str) -> R<Value> {
    let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let g = a.doc.p.graph(id).ok_or("That graph no longer exists.")?;
    // 0.6.15 (D77): with the data sets it borrows from other tables
    let (t, s) = a.doc.p.drawn_with(g).ok_or("The graph's data table no longer exists.")?;
    let overlays: Vec<Value> = g.settings.overlays.iter().filter_map(|o| a.doc.p.analysis(*o)).map(|x| json!({ "id": x.id, "kind": x.kind, "sets": x.sets, "options": x.options })).collect();
    Ok(json!({ "cmd": cmd, "table": t, "graph": drawn(&s), "overlays": overlays }))
}

/// The engine's request for a page layout: the layout and, for each of its graphs, the graph's
/// settings, table and fitted curves.
fn page_req(st: &St, id: u32) -> R<Value> {
    let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let p = &a.doc.p;
    let l = p.layouts.iter().find(|l| l.id == id).ok_or("That layout no longer exists.")?;
    let mut panels = serde_json::Map::new();
    for i in l.items.iter().filter(|i| i.kind == "graph") {
        let Some(g) = p.graph(i.graph) else { continue };
        let Some((t, s)) = p.drawn_with(g) else { continue };
        let overlays: Vec<Value> = g.settings.overlays.iter().filter_map(|o| p.analysis(*o)).map(|x| json!({ "id": x.id, "kind": x.kind, "sets": x.sets, "options": x.options })).collect();
        panels.insert(g.id.to_string(), json!({ "table": t, "graph": drawn(&s), "overlays": overlays }));
    }
    Ok(json!({ "cmd": "page", "layout": l, "panels": panels, "fmt": "svg" }))
}

/// A page layout drawn by the engine (SVG and its size), cached like graphs.
#[tauri::command]
async fn render_page(app: AppHandle, st: State<'_, St>, id: u32) -> R<Value> {
    let q = page_req(&st, id)?;
    tauri::async_runtime::spawn_blocking(move || app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).render(&app, q)).await.map_err(|e| e.to_string())?
}

/// Saves a page layout at its real size: PDF, SVG, EPS, PNG or TIFF (CMYK if asked) (F2, G3).
#[tauri::command]
async fn export_page(app: AppHandle, st: State<'_, St>, id: u32, fmt: String, dpi: u32, cmyk: bool) -> R<Option<String>> {
    if !["png", "svg", "pdf", "tiff", "eps"].contains(&fmt.as_str()) {
        return Err("Unknown picture format.".into());
    }
    let mut q = page_req(&st, id)?;
    let name = st.0.lock().unwrap_or_else(PoisonError::into_inner).doc.p.layouts.iter().find(|l| l.id == id).map(|l| l.name.clone()).unwrap_or_default();
    let Some(path) = app.dialog().file().add_filter(fmt.to_uppercase(), &[&fmt]).set_file_name(format!("{name}.{fmt}")).blocking_save_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    q["fmt"] = json!(fmt);
    q["dpi"] = json!(dpi.clamp(72, 2400));
    q["cmyk"] = json!(cmyk && fmt == "tiff");
    q["path"] = json!(path.display().to_string());
    tauri::async_runtime::spawn_blocking(move || app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&app, &q).map(|_| Some(path.display().to_string()))).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn render(app: AppHandle, st: State<'_, St>, eng: State<'_, Engine>, id: u32) -> R<Value> {
    let q = graph_req(&st, id, "render")?;
    let _ = &eng;
    tauri::async_runtime::spawn_blocking(move || app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).render(&app, q)).await.map_err(|e| e.to_string())?
}

/// 0.4.51 (D48): the 3D viewer's shapes for a 3D graph (vertices, colours, axes), worked out by the engine and
/// cached like pictures; the window only draws them.
#[tauri::command]
async fn mesh(app: AppHandle, st: State<'_, St>, id: u32) -> R<Value> {
    let q = graph_req(&st, id, "mesh")?;
    tauri::async_runtime::spawn_blocking(move || app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).render(&app, q)).await.map_err(|e| e.to_string())?
}

/// An analysis's results, computed by Python (cached while nothing changes).
#[tauri::command]
async fn result(app: AppHandle, st: State<'_, St>, id: u32) -> R<Value> {
    let q = {
        let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        let x = a.doc.p.analysis(id).ok_or("That analysis no longer exists.")?;
        let t = a.doc.p.table(x.table).ok_or("The analysis's data table no longer exists.")?;
        json!({ "cmd": "analyze", "kind": x.kind, "table": t, "sets": x.sets, "options": x.options, "other": a.doc.p.other_table(x) })
    };
    tauri::async_runtime::spawn_blocking(move || app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).render(&app, q)).await.map_err(|e| e.to_string())?
}

/// Column formulas (A11): sets data set `k`'s formula to `text` (when given) and works out every formula
/// column of the table in Python. With `merge` the values join the last change (one undo step), as after an edit.
#[tauri::command]
async fn formula(app: AppHandle, table: u32, k: Option<usize>, text: Option<String>, merge: bool) -> R<Value> {
    tauri::async_runtime::spawn_blocking(move || formula_now(&app, table, k, text, merge)).await.map_err(|e| e.to_string())?
}

/// The work of `formula`, also for the AI Link's set_formula (0.4.45).
fn formula_now(app: &AppHandle, table: u32, k: Option<usize>, text: Option<String>, merge: bool) -> R<Value> {
    let st = app.state::<St>();
    let q = {
        let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        let t = a.doc.p.table(table).ok_or("That data table no longer exists.")?;
        if k.is_none() && t.sets.iter().all(|s| s.formula.is_empty()) {
            return Ok(out(&a));
        }
        json!({ "cmd": "formula", "table": t, "k": k, "text": text })
    };
    let r = calc(app, q)?;
    let sets: Vec<(usize, Vec<Option<f64>>)> = serde_json::from_value(r["sets"].clone()).map_err(|e| e.to_string())?;
    let subs: Vec<(usize, usize, Vec<Option<f64>>)> = serde_json::from_value(r["subs"].clone()).unwrap_or_default();  // 0.4.80 (#92): SD and N
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let op = Op::Formula { table, k, formula: text, sets, subs };
    guard(|| if merge { a.doc.merge(op) } else { a.doc.apply(op) })?;
    a.rev += 1;
    Ok(out(&a))
}

/// A question for the graph engine (pictures), waited for here (0.4.46: the AI Link's see_graph and export_graph).
fn draw(app: &AppHandle, q: &Value) -> R<Value> {
    app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(app, q)
}

/// A job for the Python calculator that writes a file (never from the cache).
fn calc_ask(app: &AppHandle, q: &Value) -> R<Value> {
    app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(app, q)
}

/// A question for the Python calculator (results, formulas, models), waited for here.
fn calc(app: &AppHandle, q: Value) -> R<Value> {
    app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).render(app, q)
}

/// The curve-fitting model library: [id, name, equation, description].
#[tauri::command]
async fn models(app: AppHandle) -> R<Value> {
    tauri::async_runtime::spawn_blocking(move || app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).render(&app, json!({ "cmd": "models" }))).await.map_err(|e| e.to_string())?
}

/// Tools › Export All Graphs: every graph of the project into a chosen folder (G4).
#[tauri::command]
async fn export_all(app: AppHandle, st: State<'_, St>, fmt: String, dpi: u32) -> R<Option<String>> {
    if !["png", "svg", "pdf", "tiff", "eps"].contains(&fmt.as_str()) {
        return Err("Unknown picture format.".into());
    }
    let Some(dir) = app.dialog().file().blocking_pick_folder().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    let ids: Vec<(u32, String)> = st.0.lock().unwrap_or_else(PoisonError::into_inner).doc.p.graphs.iter().map(|g| (g.id, g.name.clone())).collect();
    let mut used = std::collections::HashSet::new();
    let mut qs = vec![];
    for (id, name) in ids {
        let clean: String = name.chars().map(|c| if r#"\/:*?"<>|"#.contains(c) { '_' } else { c }).collect();
        let mut file = format!("{clean}.{fmt}");
        let mut k = 2;
        while !used.insert(file.to_lowercase()) {
            file = format!("{clean} ({k}).{fmt}");
            k += 1;
        }
        let mut q = graph_req(&st, id, "export")?;
        q["fmt"] = json!(fmt);
        q["dpi"] = json!(dpi.clamp(72, 2400));
        q["path"] = json!(dir.join(file).display().to_string());
        qs.push(q);
    }
    let n = qs.len();
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || qs.iter().try_for_each(|q| h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, q).map(|_| ()))).await.map_err(|e| e.to_string())??;
    Ok(Some(format!("{n} graph{} saved in {}", if n == 1 { "" } else { "s" }, dir.display())))
}

/// Tools › Workbook: the data tables and every result as sheets of one .xlsx or .ods file (G6).
#[tauri::command]
async fn export_workbook(app: AppHandle, st: State<'_, St>) -> R<Option<String>> {
    let (name, q) = {
        let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        (a.doc.p.name.clone(), json!({ "cmd": "workbook", "project": a.doc.p, "analyses": a.doc.p.analyses }))
    };
    let Some(path) = save_as(&app, &name, &[("Workbook", "xlsx"), ("OpenDocument spreadsheet", "ods")]) else { return Ok(None) };
    let mut q = q;
    q["path"] = json!(path.display().to_string());
    let h = app.clone();
    tauri::async_runtime::spawn_blocking(move || h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    Ok(Some(path.display().to_string()))
}

/// Saves a graph as a picture or vector file chosen in a Save dialog.
#[tauri::command]
async fn export_graph(app: AppHandle, st: State<'_, St>, id: u32, fmt: String, dpi: u32, transparent: bool, cmyk: Option<bool>) -> R<Option<String>> {
    if !["png", "svg", "pdf", "tiff", "eps"].contains(&fmt.as_str()) {
        return Err("Unknown picture format.".into());
    }
    let mut q = graph_req(&st, id, "export")?;
    let name = st.0.lock().unwrap_or_else(PoisonError::into_inner).doc.p.graph(id).map(|g| g.name.clone()).unwrap_or_default();
    let label = match fmt.as_str() { "png" => "PNG picture", "svg" => "SVG vector", "pdf" => "PDF", "tiff" => "TIFF picture", _ => "EPS vector" };
    let Some(path) = app.dialog().file().add_filter(label, &[&fmt]).set_file_name(format!("{name}.{fmt}")).blocking_save_file().and_then(|f| f.into_path().ok()) else { return Ok(None) };
    q["fmt"] = json!(fmt);
    q["dpi"] = json!(dpi.clamp(72, 2400));
    q["transparent"] = json!(transparent);
    q["cmyk"] = json!(cmyk.unwrap_or(false) && fmt == "tiff");
    q["path"] = json!(path.display().to_string());
    tauri::async_runtime::spawn_blocking(move || app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&app, &q).map(|_| Some(path.display().to_string()))).await.map_err(|e| e.to_string())?
}

/// Puts a PNG of a graph on the clipboard, for documents and slides to paste as a picture.
#[tauri::command]
async fn copy_graph(app: AppHandle, st: State<'_, St>, id: u32, dpi: u32) -> R<()> {
    let mut q = graph_req(&st, id, "export")?;
    q["fmt"] = json!("png");
    q["dpi"] = json!(dpi.clamp(72, 1200));
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    let png = base64_decode(r["data"].as_str().unwrap_or(""))?;
    let img = tauri::image::Image::from_bytes(&png).map_err(|e| format!("Could not read the picture: {e}"))?;
    app.clipboard().write_image(&img).map_err(|e| format!("Could not copy the picture: {e}"))
}

/// Copies a whole page layout as a picture (0.3.15, #28).
#[tauri::command]
async fn copy_page(app: AppHandle, st: State<'_, St>, id: u32, dpi: u32) -> R<()> {
    let mut q = page_req(&st, id)?;
    q["fmt"] = json!("png");
    q["dpi"] = json!(dpi.clamp(72, 600));
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    let png = base64_decode(r["data"].as_str().unwrap_or(""))?;
    let img = tauri::image::Image::from_bytes(&png).map_err(|e| format!("Could not read the picture: {e}"))?;
    app.clipboard().write_image(&img).map_err(|e| format!("Could not copy the picture: {e}"))
}

/// The screen pipette (0.5.18, #114): the colour of any pixel on the screen. While picking, "pipette" events carry
/// the colour under the mouse and the pixels around it for a magnified preview; the result is "#RRGGBB", or none
/// when given up (Esc or a right-click).
#[tauri::command]
async fn pick_screen_colour(app: AppHandle) -> R<Option<String>> {
    let h = app.clone();
    let hex = |c: u32| format!("#{c:06X}");
    let got = tauri::async_runtime::spawn_blocking(move || {
        datum_ole::pipette::pick_colour(|c, grid| {
            let _ = h.emit("pipette", json!({ "hex": hex(c), "grid": grid.iter().map(|&g| hex(g)).collect::<Vec<_>>(), "side": datum_ole::pipette::SIDE }));
        })
    })
    .await
    .map_err(|e| e.to_string())??;
    Ok(got.map(hex))
}

/// 0.6.8 (#114): Esc pressed in the window while the pipette picks gives it up.
#[tauri::command]
fn cancel_screen_pick() {
    datum_ole::pipette::cancel();
}

#[tauri::command]
fn copy_text(app: AppHandle, text: String) -> R<()> {
    app.clipboard().write_text(text).map_err(|e| e.to_string())
}

#[tauri::command]
fn read_clipboard(app: AppHandle) -> String {
    app.clipboard().read_text().unwrap_or_default()
}

/// File › Import: a CSV, TXT or .xlsx file read by Python, for the Import dialog.
#[tauri::command]
async fn import_file(app: AppHandle) -> R<Option<Value>> {
    let Some(path) = pick(&app, "Data files", &["csv", "tsv", "txt", "dat", "prn", "xlsx", "xlsm", "pzfx", "h5", "hdf5", "hdf", "he5", "nc", "nc4", "cdf"]) else { return Ok(None) };
    let q = json!({ "cmd": "read", "path": path.display().to_string() });
    let h = app.clone();
    let mut r = tauri::async_runtime::spawn_blocking(move || h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    r["name"] = json!(path.file_stem().map(|s| s.to_string_lossy().into_owned()).unwrap_or_default());
    *PICKED.lock().unwrap_or_else(PoisonError::into_inner) = r.get("hdf").map(|_| path.display().to_string());
    Ok(Some(r))
}

/// 0.6.7 (A32): the HDF5 or NetCDF file just chosen in File › Import (the window names variables, never a path).
static PICKED: Mutex<Option<String>> = Mutex::new(None);

/// 0.6.7 (A32): the variables chosen in the Import dialog become an XY table (X a variable or the row number), with the
/// file's units and attributes (one undo step).
#[tauri::command]
async fn import_vars(app: AppHandle, st: State<'_, St>, vars: Vec<String>, x: String, name: String) -> R<Value> {
    let path = PICKED.lock().unwrap_or_else(PoisonError::into_inner).clone().ok_or("Choose the file again in File › Import.")?;
    let q = json!({ "cmd": "read_vars", "path": path, "vars": vars, "x": x });
    let h = app.clone();
    let r = tauri::async_runtime::spawn_blocking(move || h.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &q)).await.map_err(|e| e.to_string())??;
    let rows: Vec<Vec<String>> = serde_json::from_value(r["rows"].clone()).map_err(|e| e.to_string())?;
    let meta = serde_json::from_value(r.clone()).map_err(|e| e.to_string())?;
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    let op = Op::Import { name, entry: Entry::Replicates, reps: 1, header: true, rows, graph: Some(Box::new(a.opts.graph())), dates: String::new(), meta };
    guard(|| a.doc.apply(op))?;
    a.rev += 1;
    let mut v = out(&a);
    v["note"] = r["note"].clone();
    Ok(v)
}

fn base64_decode(s: &str) -> R<Vec<u8>> {
    let val = |c: u8| match c { b'A'..=b'Z' => Some(c - b'A'), b'a'..=b'z' => Some(c - b'a' + 26), b'0'..=b'9' => Some(c - b'0' + 52), b'+' => Some(62), b'/' => Some(63), _ => None };
    let mut out = Vec::with_capacity(s.len() * 3 / 4);
    let (mut acc, mut bits) = (0u32, 0);
    for c in s.bytes().filter(|c| !c.is_ascii_whitespace() && *c != b'=') {
        acc = acc << 6 | val(c).ok_or("The picture data is damaged.")? as u32;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            out.push((acc >> bits) as u8);
        }
    }
    Ok(out)
}

#[tauri::command]
async fn restart_engine(app: AppHandle) -> R<()> {
    tauri::async_runtime::spawn_blocking(move || {
        app.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).restart(&app)?;
        app.state::<Engine>().0.lock().unwrap_or_else(PoisonError::into_inner).restart(&app).map(|_| ())
    })
    .await
    .map_err(|e| e.to_string())?
}

/// The engine's versions, or why it could not start.
#[tauri::command]
async fn engine(app: AppHandle) -> Value {
    tauri::async_runtime::spawn_blocking(move || {
        let e = app.state::<Engine>();
        let mut p = e.0.lock().unwrap_or_else(PoisonError::into_inner);
        if p.versions.is_none() {
            let _ = p.ask(&app, &json!({ "cmd": "ping" }));
        }
        json!({ "versions": p.versions, "error": p.error })
    })
    .await
    .unwrap_or_default()
}

// ---------- options, recovery, recent files ----------

fn options_file(app: &AppHandle) -> Option<PathBuf> {
    dir(app, false).map(|d| d.join("options.json"))
}

#[tauri::command]
fn options(st: State<St>) -> Options {
    st.0.lock().unwrap_or_else(PoisonError::into_inner).opts.clone()
}

#[tauri::command]
fn set_options(app: AppHandle, st: State<St>, opts: Options) -> Value {
    if let Some(f) = options_file(&app) {
        let _ = write_atomic(&f, serde_json::to_string(&opts).unwrap_or_default().as_bytes());
    }
    datum_core::doc::DAY_FIRST.store(opts.date_order != "mdy", std::sync::atomic::Ordering::Relaxed);
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    a.opts = opts;
    out(&a)
}

#[derive(Serialize, Deserialize)]
struct Recovery { name: String, path: Option<String>, saved: String }

fn recovery_files(app: &AppHandle) -> Option<(PathBuf, PathBuf)> {
    dir(app, true).map(|d| (d.join("recovery.dplot"), d.join("recovery.json")))
}

fn clear_recovery(app: &AppHandle) {
    if let Some((a, b)) = recovery_files(app) {
        let _ = std::fs::remove_file(a);
        let _ = std::fs::remove_file(b);
    }
}

#[tauri::command]
fn autosave(app: AppHandle, st: State<St>) {
    let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    // An embedded graph belongs to its document: it is never kept as this Datum Plot's recovery copy.
    if let (true, None, Some((file, meta))) = (a.doc.dirty, &a.embedded, recovery_files(&app)) {
        let info = Recovery { name: a.doc.p.name.clone(), path: a.doc.path.as_ref().map(|p| p.display().to_string()), saved: chrono::Local::now().format("%d-%b-%y %H:%M").to_string() };
        let _ = write_atomic(&file, a.doc.json().as_bytes());
        let _ = write_atomic(&meta, serde_json::to_string(&info).unwrap_or_default().as_bytes());
    }
}

#[tauri::command]
fn recovery(app: AppHandle) -> Option<Recovery> {
    if datum_ole::embedding_launch() {
        return None; // started by a document for its graph: no other work to recover here
    }
    let (file, meta) = recovery_files(&app)?;
    file.exists().then_some(())?;
    serde_json::from_str(&read_small(&meta)?).ok()
}

#[tauri::command]
fn recover(app: AppHandle, st: State<St>, keep: bool) -> R<Option<Value>> {
    let info = recovery(app.clone());
    let files = recovery_files(&app);
    if !keep {
        clear_recovery(&app);
        return Ok(None);
    }
    let (file, _) = files.ok_or("No recovered project was found.")?;
    let mut d = guard(|| Doc::open(&file))?;
    d.path = info.and_then(|i| i.path).map(PathBuf::from);
    d.dirty = true;
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    a.doc = d;
    a.rev += 1;
    Ok(Some(out(&a)))
}

#[derive(Serialize)]
struct Recent { path: String, name: String, modified: String }

fn recent_paths(app: &AppHandle) -> Vec<String> {
    options_file(app).map(|f| f.with_file_name("recent.json")).and_then(|f| read_small(&f)).and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_default()
}

fn remember(app: &AppHandle, path: &Path) {
    let p = path.display().to_string();
    let mut v = recent_paths(app);
    v.retain(|x| *x != p);
    v.insert(0, p);
    v.truncate(15);
    if let Some(f) = options_file(app).map(|f| f.with_file_name("recent.json")) {
        let _ = write_atomic(&f, serde_json::to_string(&v).unwrap_or_default().as_bytes());
    }
}

#[tauri::command]
fn recent(app: AppHandle) -> Vec<Recent> {
    recent_paths(&app)
        .into_iter()
        .filter_map(|p| {
            let m = std::fs::metadata(&p).ok()?.modified().ok()?;
            let modified = chrono::DateTime::<chrono::Local>::from(m).format("%d-%b-%y %H:%M").to_string();
            let name = Path::new(&p).file_stem()?.to_string_lossy().into_owned();
            Some(Recent { path: p, name, modified })
        })
        .collect()
}

/// A .dplot path passed on the command line (double-clicked in Explorer), or the last project.
#[tauri::command]
fn startup_file(app: AppHandle, st: State<St>) -> Option<String> {
    if datum_ole::embedding_launch() {
        return None;
    }
    let last = || if st.0.lock().unwrap_or_else(PoisonError::into_inner).opts.open_last { recent_paths(&app).into_iter().find(|p| Path::new(p).exists()) } else { None };
    std::env::args().skip(1).find(|a| a.to_lowercase().ends_with(".dplot")).or_else(last)
}

/// Opens one of the project's GitHub pages in the browser (only those).
#[tauri::command]
fn open_url(url: String) -> R<()> {
    let base = "https://github.com/Edgar-Mendonca/Datum-Plot";
    if !(url == base || url.starts_with(&format!("{base}/"))) || url.chars().any(|c| c.is_whitespace() || c.is_control() || "\"'<>^`{|}".contains(c)) {
        return Err("Only the Datum Plot GitHub pages can be opened.".into());
    }
    #[cfg(windows)]
    let r = std::process::Command::new("explorer").arg(&url).spawn();
    #[cfg(not(windows))]
    let r = std::process::Command::new("xdg-open").arg(&url).spawn();
    r.map(|_| ()).map_err(|e| e.to_string())
}

#[tauri::command]
fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

#[tauri::command]
fn quit(app: AppHandle) {
    clear_recovery(&app);
    ai::stop();
    app.exit(0);
}

#[tauri::command]
async fn check_update(st: State<'_, St>) -> R<update::Info> {
    let beta = st.0.lock().unwrap_or_else(PoisonError::into_inner).opts.beta;
    tauri::async_runtime::spawn_blocking(move || update::check(beta)).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn guide(app: AppHandle, lang: String) -> R<String> {
    tauri::async_runtime::spawn_blocking(move || update::guide(&app, &lang).map(|p| p.display().to_string())).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn install_update(app: AppHandle, url: String, sums: Option<String>) -> R<()> {
    tauri::async_runtime::spawn_blocking(move || update::install(&app, &url, sums.as_deref())).await.map_err(|e| e.to_string())?
}

// ---------- AI Link (0.4.44; ai.rs) ----------

/// AI Link: its state, the path the assistant's app needs and whether Claude Desktop knows Datum Plot.
#[tauri::command]
fn ai_info() -> Value {
    ai::info()
}

/// Switches the AI Link on or off (remembered for the next start).
#[tauri::command]
fn ai_link(app: AppHandle, st: State<St>, on: bool) -> R<Value> {
    if on { ai::start(&app)? } else { ai::stop() }
    let mut a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
    a.opts.ai_link = on;
    if let Some(f) = options_file(&app) {
        let _ = write_atomic(&f, serde_json::to_string(&a.opts).unwrap_or_default().as_bytes());
    }
    Ok(ai::info())
}

/// Adds Datum Plot to Claude Desktop's settings file (the fallback to the extension).
#[tauri::command]
fn ai_setup_claude() -> R<String> {
    ai::setup_claude()
}

/// The window says what it shows, for the assistant's get_view.
#[tauri::command]
fn ai_view_state(state: Value) {
    ai::view_state(state)
}

/// Saves `Datum Plot.mcpb` (the Claude Desktop extension) in Downloads and shows it, or opens it when Windows
/// knows the file type (Claude Desktop then asks to install it).
#[tauri::command]
fn ai_add_to_claude(app: AppHandle) -> R<Value> {
    let dir = app.path().download_dir().ok().or_else(ai::settings_dir).ok_or("No folder for the extension file.")?;
    let f = ai::extension(&dir)?;
    #[cfg(windows)]
    let opened = {
        use std::os::windows::process::CommandExt;
        let known = std::process::Command::new("reg").args(["query", "HKCR\\.mcpb"]).creation_flags(0x0800_0000).output().is_ok_and(|o| o.status.success());
        known && std::process::Command::new("explorer").arg(&f).spawn().is_ok()
            // Explorer reads /select,"path" itself: passed as one argument, a path with spaces would be quoted whole.
            || { let _ = std::process::Command::new("explorer").raw_arg(format!("/select,\"{}\"", f.display())).spawn(); false }
    };
    #[cfg(not(windows))]
    let opened = std::process::Command::new(if cfg!(target_os = "macos") { "open" } else { "xdg-open" }).arg(&f).spawn().is_ok();
    Ok(json!({ "file": f.display().to_string(), "opened": opened }))
}

/// 0.6.38 (#149): a touchpad pinch reaches the window. Tauri turns WebView2's pinch zoom off with its zoom keys, and
/// then the gesture never reaches the page; turned back on, the page receives it as Ctrl+wheel steps, cancels the
/// browser's own zoom and zooms the graph or layout instead (ui.tsx wheelZoom, main.tsx). The zoom keys stay off.
#[cfg(windows)]
fn pinch_zoom(app: &tauri::App) {
    use tauri::Manager;
    use webview2_com::Microsoft::Web::WebView2::Win32::ICoreWebView2Settings5;
    use windows_core::Interface;
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.with_webview(|v| unsafe {
            if let Ok(s) = v.controller().CoreWebView2().and_then(|c| c.Settings()) {
                if let Ok(s5) = s.cast::<ICoreWebView2Settings5>() {
                    let _ = s5.SetIsPinchZoomEnabled(true);
                }
            }
        });
    }
}

fn main() {
    // 0.4.44: started by the assistant's app as the AI Link's bridge (no window).
    if std::env::args().any(|a| a == "--mcp") {
        ai::bridge();
        return;
    }
    let args: Vec<String> = std::env::args().collect();
    if let Some(i) = args.iter().position(|a| a == "--replay") {
        std::process::exit(replay_cli(&args[i + 1..]));
    }
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_clipboard_manager::init())
        .setup(|app| {
            #[cfg(windows)]
            pinch_zoom(app);
            // A panic is written to crash.log in the app's data folder before guard() turns it into a message.
            if let Ok(dir) = app.path().app_data_dir() {
                let log = dir.join("crash.log");
                std::panic::set_hook(Box::new(move |info| {
                    let _ = std::fs::create_dir_all(log.parent().unwrap_or(&log));
                    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(&log) {
                        use std::io::Write;
                        let _ = writeln!(f, "{} Datum Plot {}: {info}", chrono::Local::now().format("%Y-%m-%d %H:%M:%S"), env!("CARGO_PKG_VERSION"));
                    }
                }));
            }
            let opts: Options = options_file(app.handle()).and_then(|f| read_small(&f)).and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_default();
            datum_core::doc::DAY_FIRST.store(opts.date_order != "mdy", std::sync::atomic::Ordering::Relaxed);
            let link = opts.ai_link;
            // 0.3.15 (#26): the app opens on Home with an empty project; a start or a sample fills it.
            let p = Project::new("Project1");
            app.manage(St(Mutex::new(App { doc: Doc::new(p), opts, rev: 0, embedded: None })));
            embed::start(app);
            // The AI Link comes back on, except in a window a document started for its embedded graph.
            if link && !datum_ole::embedding_launch() {
                let _ = ai::start(app.handle());
            }
            app.manage(Engine(Mutex::new(Py::default())));
            app.manage(Calc(Mutex::new(Py::default())));
            // Start Python now so the first graph appears quickly.
            let h = app.handle().clone();
            std::thread::spawn(move || {
                let e = h.state::<Engine>();
                let mut p = e.0.lock().unwrap_or_else(PoisonError::into_inner);
                let _ = p.ask(&h, &json!({ "cmd": "ping" }));
                let _ = h.emit("engine", json!({ "versions": p.versions, "error": p.error }));
                drop(p);
                // The second engine (results, workbooks) starts once the graphs' engine is ready.
                let _ = h.state::<Calc>().0.lock().unwrap_or_else(PoisonError::into_inner).ask(&h, &json!({ "cmd": "ping" }));
            });
            Ok(())
        })
        .on_window_event(|w, e| {
            if let WindowEvent::CloseRequested { api, .. } = e {
                let st = w.state::<St>();
                let a = st.0.lock().unwrap_or_else(PoisonError::into_inner);
                // An embedded graph's window always asks: the document must be told (and may want the update).
                if a.doc.dirty || a.embedded.is_some() {
                    api.prevent_close();
                    let _ = w.emit("close-requested", ());
                } else {
                    clear_recovery(w.app_handle());
                    ai::stop();
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            set_graph_text,
            state, apply, new_table, history, new_project, templates, open, save, save_file, pick_logo, pick_picture, render, mesh, render_page, export_page, result, models, export_study, replay_study, verify, workflow, formula, import_tables, import_files, region, export_report, console, export_notebook, export_all, export_workbook, import_vars, export_graph, copy_graph, copy_page, embed::copy_embedded, embed::ole_update, embed::ole_close, embed::ole_check, pick_screen_colour, cancel_screen_pick, copy_text, read_clipboard, import_file, restart_engine, engine,
            options, set_options, autosave, recovery, recover, recent, startup_file, version, open_url, quit, check_update, install_update, guide, new_design, date_number,
            ai_info, ai_link, ai_setup_claude, ai_view_state, ai_add_to_claude, mem::memory
        ])
        .run(tauri::generate_context!())
        .expect("Datum Plot failed to start");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_style_for_new_graphs() {
        // 0.4.9 (#46): the chosen style's settings and data-set look on top of the Options' defaults
        let o = Options { new_look: json!({ "fontSize": 7, "palette": "grey", "setLook": { "errColor": "#000000", "markerAlpha": 0.35 }, "ya": { "grid": true }, "overlays": [5] }), ..Default::default() };
        let g = o.graph();
        assert_eq!((g.font_size, g.palette.as_str(), g.font.as_str()), (7.0, "grey", "Arial"));
        assert_eq!((g.set_look.err_color.as_str(), g.set_look.marker_alpha), ("#000000", Some(0.35)));
        assert!(g.y.grid && !g.x.grid);
        assert!(g.overlays.is_empty(), "only the keys a style may set");
        assert!(g.title_from_name && !g.show_title, "0.4.14 (#56): the name as the title, hidden until shown");
        let plain = Options::default().graph();
        assert_eq!(plain.set_look, Default::default());
        let bad = Options { new_look: json!({ "fontSize": "big" }), ..Default::default() }.graph();
        assert_eq!(bad.font_size, 10.0, "a broken style leaves the defaults");
    }
}
