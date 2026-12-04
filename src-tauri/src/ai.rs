//! AI Link: an AI assistant works on the project open in this window (Model Context Protocol), copied from
//! Datum Plan's `ai.rs` (hub brief `briefs/AI-LINK.md`).
//!
//! Claude Desktop starts `DatumPlot.exe --mcp` (the bridge, no window). The bridge answers the assistant's
//! questions about the tools itself and passes each tool call to the open window over 127.0.0.1, with the key
//! that the window wrote to `ai-link.json` in its settings folder when the link was switched on. The window runs
//! the tool on the project shown (datum_core::assist), so every change is an Undo step and appears at once.
//! Nothing listens unless the link is on.
//!
//! Claude Desktop learns about Datum Plot from an extension file (`Datum Plot.mcpb`, made by `extension`): one
//! click on Install, no settings to edit. Writing Claude Desktop's settings file (`setup_claude`) is the fallback.
use super::{calc, clear_recovery, draw, formula_now, graph_req, guard, out, remember, St};
use datum_core::{assist, doc::write_atomic};
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::Duration;
use tauri::{AppHandle, Emitter, Manager};

const IDENT: &str = "com.edgarmendonca.datumplot";
const NAME: &str = "datum-plot";
/// A request larger than this is refused (a long table of values is far below it).
const MAX_LINE: u64 = 8 << 20;

/// The settings folder (the same one Tauri uses for options.json), found without the app running.
pub fn settings_dir() -> Option<PathBuf> {
    let home = std::env::var_os(if cfg!(windows) { "APPDATA" } else { "HOME" }).map(PathBuf::from)?;
    Some(if cfg!(windows) { home.join(IDENT) } else if cfg!(target_os = "macos") { home.join("Library/Application Support").join(IDENT) } else {
        std::env::var_os("XDG_CONFIG_HOME").map(PathBuf::from).unwrap_or_else(|| home.join(".config")).join(IDENT)
    })
}
fn link_file() -> Option<PathBuf> { settings_dir().map(|d| d.join("ai-link.json")) }

/// Claude Desktop's settings file. On Windows, Claude Desktop installed as a packaged app keeps it in its own
/// folder (%LOCALAPPDATA%\Packages\Claude_…\LocalCache\Roaming\Claude), not in %APPDATA%.
pub fn claude_config() -> Option<PathBuf> {
    if cfg!(windows) {
        let packages = std::env::var_os("LOCALAPPDATA").map(|d| PathBuf::from(d).join("Packages"));
        let own = packages.and_then(|d| std::fs::read_dir(d).ok()).into_iter().flatten().flatten()
            .find(|e| e.file_name().to_string_lossy().starts_with("Claude_")).map(|e| e.path().join("LocalCache").join("Roaming").join("Claude"));
        if let Some(d) = own.filter(|d| d.is_dir()) { return Some(d.join("claude_desktop_config.json")) }
    }
    let home = std::env::var_os(if cfg!(windows) { "APPDATA" } else { "HOME" }).map(PathBuf::from)?;
    Some(if cfg!(windows) { home.join("Claude") } else if cfg!(target_os = "macos") { home.join("Library/Application Support/Claude") } else { home.join(".config/Claude") }.join("claude_desktop_config.json"))
}

/// A fresh key: 128 bits from the system's random hashing seeds and the time.
fn key() -> String {
    use std::hash::{BuildHasher, Hasher};
    let part = |salt: u64| { let mut h = std::collections::hash_map::RandomState::new().build_hasher(); h.write_u64(salt); h.write_u128(std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0)); h.finish() };
    format!("{:016x}{:016x}", part(std::process::id() as u64), part(0x5eed))
}

struct Link { port: u16, on: Arc<AtomicBool> }
static LINK: Mutex<Option<Link>> = Mutex::new(None);

pub fn is_on() -> bool { LINK.lock().map(|l| l.is_some()).unwrap_or(false) }

/// Switches the link on: listens on 127.0.0.1 (a free port) and writes the port and key for the bridge.
pub fn start(app: &AppHandle) -> Result<(), String> {
    let mut g = LINK.lock().map_err(|_| "The AI Link is busy.")?;
    if g.is_some() { return Ok(()) }
    let l = TcpListener::bind("127.0.0.1:0").map_err(|e| format!("The AI Link could not start: {e}"))?;
    let port = l.local_addr().map_err(|e| e.to_string())?.port();
    let k = key();
    let f = link_file().ok_or("No settings folder for the AI Link.")?;
    if let Some(d) = f.parent() { let _ = std::fs::create_dir_all(d); }
    let mine = json!({ "port": port, "key": k, "pid": std::process::id() }).to_string();
    write_atomic(&f, mine.as_bytes())?;
    let on = Arc::new(AtomicBool::new(true));
    let app2 = app.clone();
    listen(l, k, on.clone(), move |n, a| run(&app2, n, a));
    keep(f, mine, on.clone());
    *g = Some(Link { port, on });
    Ok(())
}

/// Keeps the link file while the link is on: another Datum Plot window (a second copy started by hand, or by an
/// assistant using the screen) may write its own and remove it when it closes; then this window writes its own
/// again, so the assistant can still reach it.
fn keep(f: PathBuf, mine: String, on: Arc<AtomicBool>) {
    std::thread::spawn(move || while on.load(Ordering::SeqCst) {
        std::thread::sleep(Duration::from_secs(2));
        if on.load(Ordering::SeqCst) && !f.exists() { let _ = write_atomic(&f, mine.as_bytes()); }
    });
}

/// Whether the link file is this window's (by its process id).
fn ours(f: &Path) -> bool {
    std::fs::read_to_string(f).ok().and_then(|t| serde_json::from_str::<Value>(&t).ok()).is_some_and(|v| v["pid"].as_u64() == Some(std::process::id() as u64))
}

/// Switches the link off: forgets the key, removes the file and stops listening.
pub fn stop() {
    if let Some(l) = LINK.lock().ok().and_then(|mut g| g.take()) {
        l.on.store(false, Ordering::SeqCst);
        let _ = TcpStream::connect(("127.0.0.1", l.port)); // wakes the listener so it ends
    }
    // Only this window's file: another window's link stays reachable.
    if let Some(f) = link_file().filter(|f| ours(f)) { let _ = std::fs::remove_file(f); }
}

/// Serves tool calls one after the other until `on` goes false.
fn listen(l: TcpListener, k: String, on: Arc<AtomicBool>, run: impl Fn(&str, &Value) -> Result<Value, String> + Send + 'static) {
    std::thread::spawn(move || {
        for s in l.incoming() {
            if !on.load(Ordering::SeqCst) { break }
            if let Ok(s) = s { serve(s, &k, &run) }
        }
    });
}

/// One tool call from the bridge: {"key", "name", "arguments"} in, {"ok": …} or {"err": …} out.
fn serve(s: TcpStream, k: &str, run: &impl Fn(&str, &Value) -> Result<Value, String>) {
    let _ = s.set_read_timeout(Some(Duration::from_secs(10)));
    let mut line = String::new();
    if BufReader::new((&s).take(MAX_LINE)).read_line(&mut line).is_err() { return }
    let req: Value = serde_json::from_str(&line).unwrap_or(Value::Null);
    let given = req["key"].as_str().unwrap_or("");
    // Same time whatever the key: compare every byte.
    let same = given.len() == k.len() && given.bytes().zip(k.bytes()).fold(0u8, |d, (a, b)| d | (a ^ b)) == 0;
    let reply = if !same { json!({ "err": "The AI Link key does not match: switch the AI Link off and on in Datum Plot, then try again." }) } else {
        match run(req["name"].as_str().unwrap_or(""), &req["arguments"]) { Ok(v) => json!({ "ok": v }), Err(e) => json!({ "err": e }) }
    };
    let mut w = s;
    let _ = writeln!(w, "{reply}");
}

/// What the window shows, as it last said (for get_view).
static VIEW: Mutex<Option<Value>> = Mutex::new(None);
pub fn view_state(v: Value) { if let Ok(mut g) = VIEW.lock() { *g = Some(v) } }

/// Asks the window to change what it shows.
fn ui(app: &AppHandle, action: &str, a: Value) { let _ = app.emit("ai-ui", json!({ "action": action, "a": a })); }

/// A .dplot path the assistant gave.
fn project_path(a: &Value) -> Result<PathBuf, String> {
    let p = PathBuf::from(a["path"].as_str().map(str::trim).filter(|x| !x.is_empty()).ok_or("path is needed (a .dplot file).")?);
    if !p.extension().is_some_and(|e| e.eq_ignore_ascii_case("dplot")) { return Err("The path must end in .dplot.".into()) }
    Ok(p)
}

/// Runs a tool on the project shown and tells the window what changed.
fn run(app: &AppHandle, name: &str, a: &Value) -> Result<Value, String> {
    // 0.4.45: tools the Python engine answers, run without holding the project.
    match name {
        "get_results" => return results(app, a),
        "list_fit_models" => return calc(app, json!({ "cmd": "models" })).map(|r| r["models"].clone()),
        "see_graph" | "export_graph" => {
            let id = a["graph"].as_u64().ok_or("graph is needed (an id from project_summary).")? as u32;
            let mut q = graph_req(&app.state::<St>(), id, "export")?;
            if name == "see_graph" {
                let dpi = a["dpi"].as_u64().unwrap_or(150).clamp(50, 300);
                q["fmt"] = json!("png");
                q["dpi"] = json!(dpi);
                let r = draw(app, &q)?;
                // The bridge sends `_image` as a picture (MCP image content), the rest as text.
                return Ok(json!({ "_image": { "data": r["data"], "mimeType": "image/png" }, "graph": id, "dpi": dpi }));
            }
            let path = PathBuf::from(a["path"].as_str().map(str::trim).filter(|x| !x.is_empty()).ok_or("path is needed (a full path ending .png, .tif, .svg, .pdf or .eps).")?);
            let ext = path.extension().map(|e| e.to_string_lossy().to_lowercase()).unwrap_or_default();
            let fmt = match ext.as_str() { "png" | "svg" | "pdf" | "eps" => ext.clone(), "tif" | "tiff" => "tiff".into(), _ => return Err("The path must end in .png, .tif, .svg, .pdf or .eps.".into()) };
            if !path.is_absolute() { return Err("Give a full path (a folder the user chose), e.g. C:\\Users\\me\\Documents\\figure1.png.".into()) }
            if !path.parent().is_some_and(Path::is_dir) { return Err("That folder does not exist.".into()) }
            if path.exists() && a["overwrite"].as_bool() != Some(true) { return Err(format!("{} exists already: ask the user, then use overwrite true.", path.display())) }
            let dpi = a["dpi"].as_u64().unwrap_or(300).clamp(72, 2400);
            q["fmt"] = json!(fmt);
            q["dpi"] = json!(dpi);
            q["transparent"] = json!(a["transparent"].as_bool() == Some(true));
            q["cmyk"] = json!(false);
            q["path"] = json!(path.display().to_string());
            draw(app, &q)?;
            return Ok(json!({ "exported": path.display().to_string(), "format": fmt, "dpi": dpi }));
        }
        "set_formula" => {
            let table = a["table"].as_u64().ok_or("table is needed (an id from project_summary).")? as u32;
            let k = a["data_set"].as_u64().ok_or("data_set is needed (0 = A).")? as usize;
            let text = a["formula"].as_str().ok_or("formula is needed (empty removes it).")?.trim().to_string();
            {
                let ap = app.state::<St>();
                let ap = ap.0.lock().unwrap_or_else(PoisonError::into_inner);
                let t = ap.doc.p.table(table).ok_or_else(|| format!("No table with id {table}; see project_summary."))?;
                if k >= t.sets.len() { return Err(format!("{} has data sets 0 to {}.", t.name, t.sets.len().saturating_sub(1))) }
            }
            let o = formula_now(app, table, Some(k), Some(text.clone()), false)?;
            let _ = app.emit("ai-change", json!({ "out": o, "tool": name, "table": table }));
            return Ok(json!({ "table": table, "data_set": k, "formula": text }));
        }
        _ => {}
    }
    let st = app.state::<St>();
    let (r, shown) = {
        let mut ap = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        let mut saved = false;
        let r = guard(|| match name {
            "_tools" => Ok(assist::tools()),
            "get_view" => Ok(json!({ "project": ap.doc.p.name, "window": VIEW.lock().ok().and_then(|g| g.clone()) })),
            "show_item" => {
                let id = a["id"].as_u64().ok_or("id is needed (from project_summary).")? as u32;
                let p = &ap.doc.p;
                let s = if p.table(id).is_some() { "data" } else if p.graph(id).is_some() { "graphs" } else if p.analysis(id).is_some() { "results" } else if p.layouts.iter().any(|l| l.id == id) { "layouts" } else { return Err(format!("No item with id {id}; see project_summary.")) };
                ui(app, "show", json!({ "s": s, "id": id }));
                Ok(json!({ "shown": id }))
            }
            "save_project" => {
                let p = ap.doc.path.clone().filter(|p| p.extension().is_some_and(|e| e.eq_ignore_ascii_case("dplot"))).ok_or("This project has no .dplot file yet: use save_project_as with a path the user gives, or ask the user to save it once (File › Save).")?;
                ap.doc.save(&p)?;
                remember(app, &p);
                clear_recovery(app);
                saved = true;
                Ok(json!({ "saved": p.display().to_string() }))
            }
            "save_project_as" => {
                let p = project_path(a)?;
                if !p.parent().is_some_and(|d| d.as_os_str().is_empty() || d.is_dir()) { return Err("That folder does not exist.".into()) }
                if p.exists() && a["overwrite"].as_bool() != Some(true) { return Err(format!("{} exists already: ask the user, then use overwrite true.", p.display())) }
                if let Some(stem) = p.file_stem() { ap.doc.p.name = stem.to_string_lossy().into_owned() }
                ap.doc.save(&p)?;
                remember(app, &p);
                clear_recovery(app);
                saved = true;
                Ok(json!({ "saved": p.display().to_string() }))
            }
            _ => {
                let new = assist::New { xy: ap.opts.table(), graph: ap.opts.graph() };
                assist::call(&mut ap.doc, &new, name, a)
            }
        });
        let changed = r.is_ok() && (assist::changes(name) || saved);
        if changed { ap.rev += 1 }
        (r, changed.then(|| out(&ap)))
    };
    if let Some(o) = shown { let _ = app.emit("ai-change", json!({ "out": o, "tool": name, "table": a["table"] })); }
    r
}

/// An analysis's results from the Python engine, as the Results tab shows them, its tables' rows paged.
fn results(app: &AppHandle, a: &Value) -> Result<Value, String> {
    let id = a["analysis"].as_u64().ok_or("analysis is needed (an id from list_analyses).")? as u32;
    let max = a["max_rows"].as_u64().unwrap_or(60).clamp(1, 1000) as usize;
    let (name, q) = {
        let st = app.state::<St>();
        let ap = st.0.lock().unwrap_or_else(PoisonError::into_inner);
        let x = ap.doc.p.analysis(id).ok_or_else(|| format!("No analysis with id {id}; see list_analyses."))?;
        let t = ap.doc.p.table(x.table).ok_or("The analysis's data table no longer exists.")?;
        (x.name.clone(), json!({ "cmd": "analyze", "kind": x.kind, "table": t, "sets": x.sets, "options": x.options }))
    };
    let r = calc(app, q).map_err(|e| format!("{name} cannot be worked out: {e}"))?;
    let tabs: Vec<Value> = r["tabs"].as_array().into_iter().flatten().map(|tab| json!({ "name": tab["name"],
        "tables": tab["tables"].as_array().into_iter().flatten().map(|t| {
            let rows = t["rows"].as_array().cloned().unwrap_or_default();
            json!({ "title": t["title"], "columns": t["columns"], "rows": rows.iter().take(max).collect::<Vec<_>>(), "more_rows": rows.len().saturating_sub(max) })
        }).collect::<Vec<_>>() })).collect();
    let checks: Vec<Value> = r["checks"].as_array().into_iter().flatten().map(|c| json!({ "ok": c[0], "text": c[1] })).collect();
    Ok(json!({ "analysis": id, "name": name, "title": r["title"], "answer": r["answer"], "tabs": tabs, "checks": checks, "methods": r["methods"], "legend": r["legend"] }))
}

/// What the window shows about the link.
pub fn info() -> Value {
    let exe = std::env::current_exe().map(|p| p.display().to_string()).unwrap_or_default();
    let cfg = claude_config();
    let set = cfg.as_ref().and_then(|c| std::fs::read_to_string(c).ok()).and_then(|t| serde_json::from_str::<Value>(&t).ok())
        .is_some_and(|v| v["mcpServers"][NAME]["command"].as_str() == Some(exe.as_str()));
    json!({ "on": is_on(), "exe": exe, "claude_config": cfg.map(|c| c.display().to_string()), "claude_set": set,
        "snippet": serde_json::to_string_pretty(&json!({ "mcpServers": { NAME: { "command": exe, "args": ["--mcp"] } } })).unwrap_or_default() })
}

/// Adds Datum Plot to Claude Desktop's settings (keeping everything else there, with a backup).
pub fn setup_claude() -> Result<String, String> {
    let f = claude_config().ok_or("Claude Desktop's settings folder was not found.")?;
    let exe = std::env::current_exe().map_err(|e| e.to_string())?.display().to_string();
    let old = std::fs::read_to_string(&f).ok();
    let mut v: Value = match &old { Some(t) if !t.trim().is_empty() => serde_json::from_str(t).map_err(|_| format!("{} is not valid JSON, so it was left as it is. Add Datum Plot by hand (the text in this dialog).", f.display()))?, _ => json!({}) };
    if !v.is_object() { return Err(format!("{} has an unexpected layout; it was left as it is.", f.display())) }
    if !v["mcpServers"].is_object() { v["mcpServers"] = json!({}); }
    v["mcpServers"][NAME] = json!({ "command": exe, "args": ["--mcp"] });
    if let Some(d) = f.parent() { std::fs::create_dir_all(d).map_err(|e| e.to_string())?; }
    if let Some(t) = old { let _ = std::fs::write(f.with_extension("json.bak"), t); }
    write_atomic(&f, serde_json::to_string_pretty(&v).unwrap_or_default().as_bytes())?;
    Ok(f.display().to_string())
}

/// The extension's manifest (MCPB): Claude Desktop runs `bin` inside the extension with --mcp.
fn manifest(bin: &str) -> Value {
    let platform = if cfg!(windows) { "win32" } else if cfg!(target_os = "macos") { "darwin" } else { "linux" };
    json!({ "manifest_version": "0.3", "name": NAME, "display_name": "Datum Plot", "version": env!("CARGO_PKG_VERSION"),
        "description": "Read and change the project open in Datum Plot: data tables, analyses, graphs and layouts.",
        "long_description": "Works with the project you have open in Datum Plot, on this computer only. Switch it on in Datum Plot (Tools › AI Link). Every change shows at once and is one Undo step in Datum Plot; nothing is saved unless you ask.",
        "author": { "name": "Datum", "url": "https://github.com/Edgar-Mendonca/Datum-Plot" }, "homepage": "https://github.com/Edgar-Mendonca/Datum-Plot", "license": "MIT",
        "icon": "icon.png", "keywords": ["statistics", "graphs", "data", "science"],
        "server": { "type": "binary", "entry_point": bin, "mcp_config": { "command": format!("${{__dirname}}/{bin}"), "args": ["--mcp"] } },
        "tools": assist::tools().as_array().into_iter().flatten().map(|t| json!({ "name": t["name"], "description": t["description"] })).collect::<Vec<_>>(),
        // Newer Datum Plot versions add tools: the client takes the list the server gives, not only these.
        "tools_generated": true, "prompts_generated": true,
        "compatibility": { "platforms": [platform] } })
}

/// Makes `Datum Plot.mcpb` in `dir`: the manifest, the icon and a copy of this program as the bridge. Claude
/// Desktop installs it with one click (Install), and it keeps working after Datum Plot updates: the bridge only
/// passes calls on, and asks the open window for the current tool list.
pub fn extension(dir: &Path) -> Result<PathBuf, String> {
    use zip::write::SimpleFileOptions;
    let bin = if cfg!(windows) { "server/datum-plot.exe" } else { "server/datum-plot" };
    let exe = std::fs::read(std::env::current_exe().map_err(|e| e.to_string())?).map_err(|e| format!("Datum Plot could not read its own program: {e}"))?;
    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    let f = dir.join("Datum Plot.mcpb");
    let tmp = f.with_extension("mcpb.part");
    let e = |x: zip::result::ZipError| x.to_string();
    let mut z = zip::ZipWriter::new(std::fs::File::create(&tmp).map_err(|e| e.to_string())?);
    let o = SimpleFileOptions::default().compression_method(zip::CompressionMethod::Deflated);
    for (name, bytes, mode) in [("manifest.json", serde_json::to_vec_pretty(&manifest(bin)).unwrap_or_default(), 0o644), ("icon.png", include_bytes!("../icons/icon.png").to_vec(), 0o644), (bin, exe, 0o755)] {
        z.start_file(name, o.unix_permissions(mode)).map_err(e)?;
        z.write_all(&bytes).map_err(|e| e.to_string())?;
    }
    z.finish().map_err(e)?;
    std::fs::rename(&tmp, &f).map_err(|e| e.to_string())?;
    Ok(f)
}

// ---------- the bridge (`DatumPlot.exe --mcp`, started by the assistant's app) ----------

/// Passes one tool call to the open window, or says why it cannot.
fn forward(name: &str, args: &Value) -> Result<Value, String> {
    const OFF: &str = "Datum Plot is not open, or its AI Link is off. Ask the user to open Datum Plot and click Tools › AI Link (off and on again if it says on). Do not use the screen or start another copy of Datum Plot instead.";
    let link: Value = link_file().and_then(|f| std::fs::read_to_string(f).ok()).and_then(|t| serde_json::from_str(&t).ok()).ok_or(OFF)?;
    let port = link["port"].as_u64().filter(|&p| p > 0 && p < 65536).ok_or(OFF)? as u16;
    let mut s = TcpStream::connect_timeout(&std::net::SocketAddr::from(([127, 0, 0, 1], port)), Duration::from_secs(3)).map_err(|_| OFF.to_string())?;
    let _ = s.set_read_timeout(Some(Duration::from_secs(600)));
    writeln!(s, "{}", json!({ "key": link["key"], "name": name, "arguments": args })).map_err(|_| OFF.to_string())?;
    let mut line = String::new();
    BufReader::new(s.take(MAX_LINE * 4)).read_line(&mut line).map_err(|e| format!("Datum Plot did not answer: {e}"))?;
    let r: Value = serde_json::from_str(&line).map_err(|_| "Datum Plot's answer could not be read.".to_string())?;
    match (r.get("ok"), r["err"].as_str()) { (Some(v), _) => Ok(v.clone()), (_, Some(e)) => Err(e.into()), _ => Err("Datum Plot's answer was empty.".into()) }
}

/// Answers one MCP message (None for a notification).
pub fn answer(msg: &Value, call: impl Fn(&str, &Value) -> Result<Value, String>) -> Option<Value> {
    let id = msg.get("id")?.clone();
    let p = &msg["params"];
    let result = match msg["method"].as_str().unwrap_or("") {
        "initialize" => Ok(json!({ "protocolVersion": p["protocolVersion"].as_str().unwrap_or("2025-06-18"), "capabilities": { "tools": {}, "prompts": {} },
            "serverInfo": { "name": NAME, "version": env!("CARGO_PKG_VERSION") }, "instructions": assist::INSTRUCTIONS })),
        "ping" => Ok(json!({})),
        "prompts/list" => Ok(json!({ "prompts": assist::prompts() })),
        "prompts/get" => assist::prompt(p["name"].as_str().unwrap_or(""), &p["arguments"])
            .map(|t| json!({ "messages": [{ "role": "user", "content": { "type": "text", "text": t } }] }))
            .map_err(|e| json!({ "code": -32602, "message": e })),
        // The open window's list (a newer Datum Plot may have more tools than this copy), else this one's.
        "tools/list" => Ok(json!({ "tools": call("_tools", &json!({})).ok().filter(Value::is_array).unwrap_or_else(assist::tools) })),
        "tools/call" => Ok(match call(p["name"].as_str().unwrap_or(""), &p["arguments"]) {
            Ok(mut v) => {
                // A picture (see_graph) goes as image content, before the words.
                let img = v.as_object_mut().and_then(|o| o.remove("_image"));
                let mut content: Vec<Value> = img.map(|i| json!({ "type": "image", "data": i["data"], "mimeType": i["mimeType"] })).into_iter().collect();
                content.push(json!({ "type": "text", "text": serde_json::to_string_pretty(&v).unwrap_or_default() }));
                json!({ "content": content, "isError": false })
            }
            Err(e) => json!({ "content": [{ "type": "text", "text": e }], "isError": true }),
        }),
        m => Err(json!({ "code": -32601, "message": format!("Method not found: {m}") })),
    };
    Some(match result { Ok(r) => json!({ "jsonrpc": "2.0", "id": id, "result": r }), Err(e) => json!({ "jsonrpc": "2.0", "id": id, "error": e }) })
}

/// The bridge: MCP messages on stdin and stdout, one per line.
pub fn bridge() {
    let (stdin, mut stdout) = (std::io::stdin(), std::io::stdout());
    for line in stdin.lock().lines() {
        let Ok(line) = line else { break };
        if line.trim().is_empty() { continue }
        let reply = match serde_json::from_str::<Value>(&line) {
            Ok(msg) => answer(&msg, forward),
            Err(e) => Some(json!({ "jsonrpc": "2.0", "id": null, "error": { "code": -32700, "message": format!("Parse error: {e}") } })),
        };
        if let Some(r) = reply { let _ = writeln!(stdout, "{r}"); let _ = stdout.flush(); }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use datum_core::{doc::Doc, GraphSettings, Project, Table};

    #[test]
    fn the_bridge_lists_tools_and_says_when_the_window_is_closed() {
        let init = answer(&json!({ "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": { "protocolVersion": "2025-06-18" } }), |_, _| Ok(json!(null))).unwrap();
        assert_eq!(init["result"]["serverInfo"]["name"], "datum-plot");
        assert!(init["result"]["instructions"].as_str().unwrap().contains("project_summary"));
        assert!(answer(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }), |_, _| Ok(json!(null))).is_none());
        let list = answer(&json!({ "jsonrpc": "2.0", "id": 2, "method": "tools/list" }), |_, _| Ok(json!(null))).unwrap();
        assert!(list["result"]["tools"].as_array().unwrap().len() >= 19);
        let off = answer(&json!({ "jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": { "name": "project_summary", "arguments": {} } }), |_, _| Err("closed".into())).unwrap();
        assert_eq!(off["result"]["isError"], true);
        assert_eq!(answer(&json!({ "jsonrpc": "2.0", "id": 4, "method": "nope" }), |_, _| Ok(json!(null))).unwrap()["error"]["code"], -32601);
        let pr = answer(&json!({ "jsonrpc": "2.0", "id": 5, "method": "prompts/get", "params": { "name": "enter_data", "arguments": { "data": "three doses" } } }), |_, _| Ok(json!(null))).unwrap();
        assert!(pr["result"]["messages"][0]["content"]["text"].as_str().unwrap().contains("three doses"));
        assert!(answer(&json!({ "jsonrpc": "2.0", "id": 6, "method": "prompts/get", "params": { "name": "enter_data", "arguments": {} } }), |_, _| Ok(json!(null))).unwrap()["error"].is_object());
        // 0.4.46: a picture (see_graph) arrives as image content, then the words.
        let pic = answer(&json!({ "jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": { "name": "see_graph", "arguments": { "graph": 2 } } }), |_, _| Ok(json!({ "_image": { "data": "iVBORw0K", "mimeType": "image/png" }, "graph": 2 }))).unwrap();
        let c = &pic["result"]["content"];
        assert_eq!((c[0]["type"].as_str(), c[0]["data"].as_str(), c[1]["type"].as_str()), (Some("image"), Some("iVBORw0K"), Some("text")));
        assert!(!c[1]["text"].as_str().unwrap().contains("_image"));
        let tools = list["result"]["tools"].as_array().unwrap();
        let ann = |n: &str| tools.iter().find(|t| t["name"] == n).unwrap()["annotations"].clone();
        assert_eq!((ann("get_table")["readOnlyHint"].as_bool(), ann("set_cells")["readOnlyHint"].as_bool(), ann("delete_item")["destructiveHint"].as_bool()), (Some(true), Some(false), Some(true)));
    }

    #[test]
    fn the_assistant_changes_the_open_project_through_the_bridge() {
        // A settings folder of its own; the "window" is a project behind the real listener.
        let dir = std::env::temp_dir().join(format!("dplot-ai-{}", std::process::id()));
        std::env::set_var("XDG_CONFIG_HOME", &dir);
        std::env::set_var("HOME", &dir);
        std::env::set_var("APPDATA", &dir);
        let off = forward("project_summary", &json!({})).unwrap_err();
        assert!(off.contains("AI Link is off"), "{off}");
        let doc = Arc::new(Mutex::new(Doc::new(Project::new("P"))));
        let l = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = l.local_addr().unwrap().port();
        let k = key();
        let f = link_file().unwrap();
        std::fs::create_dir_all(f.parent().unwrap()).unwrap();
        std::fs::write(&f, json!({ "port": port, "key": k }).to_string()).unwrap();
        let d2 = doc.clone();
        let new = assist::New { xy: Table::default(), graph: GraphSettings::default() };
        listen(l, k.clone(), Arc::new(AtomicBool::new(true)), move |n, a| assist::call(&mut d2.lock().unwrap(), &new, n, a));
        let r = forward("new_table", &json!({ "kind": "column", "data": [["A", "B"], ["1", "2"]] })).unwrap();
        assert!(r["table"].as_u64().is_some());
        assert_eq!(doc.lock().unwrap().p.tables.len(), 1, "the project behind the link changed");
        assert!(forward("set_cells", &json!({ "table": 999, "cells": [] })).is_err());
        // A wrong key is turned away.
        std::fs::write(&f, json!({ "port": port, "key": "not the key" }).to_string()).unwrap();
        assert!(forward("project_summary", &json!({})).unwrap_err().contains("key does not match"));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn the_extension_holds_a_manifest_the_icon_and_the_bridge() {
        let dir = std::env::temp_dir().join(format!("dplot-mcpb-{}", std::process::id()));
        let f = extension(&dir).unwrap();
        let mut z = zip::ZipArchive::new(std::fs::File::open(&f).unwrap()).unwrap();
        let mut m = String::new();
        z.by_name("manifest.json").unwrap().read_to_string(&mut m).unwrap();
        let m: Value = serde_json::from_str(&m).unwrap();
        let bin = m["server"]["entry_point"].as_str().unwrap().to_string();
        assert_eq!((m["name"].as_str(), m["server"]["type"].as_str()), (Some("datum-plot"), Some("binary")));
        assert_eq!(m["server"]["mcp_config"]["command"], format!("${{__dirname}}/{bin}"));
        assert_eq!(m["server"]["mcp_config"]["args"][0], "--mcp");
        assert!(m["tools"].as_array().unwrap().len() >= 19);
        assert_eq!(m["tools_generated"], true, "tools added by later versions reach the assistant");
        assert!(z.by_name("icon.png").is_ok());
        assert_eq!(z.by_name(&bin).unwrap().size(), std::fs::metadata(std::env::current_exe().unwrap()).unwrap().len());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_window_keeps_its_link_file_and_leaves_another_windows_alone() {
        let dir = std::env::temp_dir().join(format!("dplot-keep-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let f = dir.join("ai-link.json");
        let mine = json!({ "port": 1, "key": "k", "pid": std::process::id() }).to_string();
        let on = Arc::new(AtomicBool::new(true));
        keep(f.clone(), mine.clone(), on.clone());
        // Another window wrote its own file: it is not ours, and the keeper leaves it.
        std::fs::write(&f, json!({ "port": 2, "key": "x", "pid": 1 }).to_string()).unwrap();
        assert!(!ours(&f));
        std::thread::sleep(Duration::from_millis(2500));
        assert!(!ours(&f), "another window's file is left alone");
        // That window closed and removed it: this window writes its own again.
        std::fs::remove_file(&f).unwrap();
        std::thread::sleep(Duration::from_millis(2500));
        assert!(ours(&f), "the link file is back");
        on.store(false, Ordering::SeqCst);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn keys_differ() { assert_ne!(key(), key()); assert_eq!(key().len(), 32); }
}
