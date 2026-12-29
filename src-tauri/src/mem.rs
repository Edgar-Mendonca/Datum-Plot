//! 0.6.39 (#152): how much memory Datum Plot uses, for the status bar: the app and every process it started (the
//! window's browser processes and the Python engines), with the engines' share and the most seen this run.
use serde_json::{json, Value};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;
use sysinfo::{ProcessRefreshKind, ProcessesToUpdate, System};

static SYS: Mutex<Option<System>> = Mutex::new(None);
static PEAK: AtomicU64 = AtomicU64::new(0);

/// The memory of `root` and every process under it (by parent), and the share of those marked as engines.
/// `procs`: (pid, parent, bytes, is an engine).
pub fn tree(procs: &[(u32, Option<u32>, u64, bool)], root: u32) -> (u64, u64) {
    let (mut total, mut engine, mut todo, mut seen) = (0, 0, vec![root], std::collections::HashSet::new());
    while let Some(p) = todo.pop() {
        if !seen.insert(p) {
            continue;
        }
        for &(pid, parent, bytes, eng) in procs {
            if pid == p {
                total += bytes;
                if eng {
                    engine += bytes;
                }
            }
            if parent == Some(p) {
                todo.push(pid);
            }
        }
    }
    (total, engine)
}

#[tauri::command]
pub fn memory() -> Value {
    let mut g = SYS.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    if g.is_none() {
        *g = System::new().ok();
    }
    let Some(s) = g.as_mut() else { return json!(null) };  // no process list on this system: the status bar shows nothing
    s.refresh_processes_specifics(ProcessesToUpdate::All, true, ProcessRefreshKind::nothing().with_memory());
    let procs: Vec<_> = s
        .processes()
        .iter()
        .map(|(pid, p)| (pid.as_u32(), p.parent().map(|q| q.as_u32()), p.memory(), p.name().to_string_lossy().to_lowercase().contains("python")))
        .collect();
    let (total, engine) = tree(&procs, std::process::id());
    let peak = PEAK.fetch_max(total, Ordering::Relaxed).max(total);
    json!({ "total": total, "engine": engine, "peak": peak })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sums_the_app_and_what_it_started() {
        // the app (1) started a browser process (2, which started 3) and an engine (4); 5 is another program
        let p = [(1, None, 100, false), (2, Some(1), 50, false), (3, Some(2), 25, false), (4, Some(1), 200, true), (5, None, 999, false), (6, Some(5), 7, true)];
        assert_eq!(tree(&p, 1), (375, 200));
        assert_eq!(tree(&p, 2), (75, 0));
        // a loop in the parents (a reused id) is counted once
        assert_eq!(tree(&[(1, Some(2), 10, false), (2, Some(1), 20, false)], 1), (30, 0));
    }

    #[test]
    fn reads_this_process() {
        let v = memory();
        assert!(v["total"].as_u64().unwrap_or(0) > 0 && v["peak"].as_u64() >= v["total"].as_u64());
    }
}
