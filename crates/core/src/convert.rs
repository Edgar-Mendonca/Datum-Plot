//! 0.6.11 (A33, GitHub #122): a table of another type holding the same values (Data › Change Table Type…). The
//! original stays as it is; the new table is added beside it. Kinds that hold one value per row and column (XY,
//! column, many variables) become each other; a matrix becomes rows of X, Y, Z; a grouped table becomes a column
//! table (one data set per group and data set) and back.

use crate::doc::set_letter;
use crate::model::{DataSet, Entry, Table};

/// Where a column of the new table came from: the old table's X column, or one data set's single column (one replicate,
/// or the mean of its replicates). Columns split from several replicates have none.
#[derive(Clone, Copy, PartialEq)]
enum Src {
    X,
    Set(usize),
}

/// The kinds a table of `kind` can become.
pub fn targets(kind: &str) -> &'static [&'static str] {
    match kind {
        "xy" => &["column", "multi"],
        "column" => &["xy", "multi", "grouped"],
        "multi" => &["xy", "column"],
        "matrix" => &["multi"],
        "grouped" => &["column"],
        _ => &[],
    }
}

/// A table's values as named columns (X first where the table uses it): each replicate its own column ("Control 1",
/// "Control 2" …), or with `mean` one column of their mean; mean/SD/N data sets give their three columns.
fn columns(t: &Table, mean: bool) -> Vec<(String, Vec<Option<f64>>)> {
    sourced(t, mean).into_iter().map(|(n, v, _)| (n, v)).collect()
}

/// The same, with where each column came from (0.6.20, #130).
fn sourced(t: &Table, mean: bool) -> Vec<(String, Vec<Option<f64>>, Option<Src>)> {
    let mut out = Vec::new();
    if t.kind == "xy" {
        out.push((t.x_title.clone(), (0..t.rows).map(|r| t.get(r, 0)).collect(), Some(Src::X)));
    }
    for (k, (s, (c0, w))) in t.sets.iter().zip(t.spans()).enumerate() {
        let named = |j: usize| match s.entry {
            Entry::Replicates if w == 1 => s.title.clone(),
            Entry::Replicates => format!("{} {}", s.title, j + 1),
            Entry::MeanSdN => format!("{} ({})", s.title, ["mean", "SD", "N"][j]),
            Entry::MeanSemN => format!("{} ({})", s.title, ["mean", "SEM", "N"][j]),
        };
        if mean && s.entry == Entry::Replicates && w > 1 {
            let m = (0..t.rows).map(|r| {
                let v: Vec<f64> = (c0..c0 + w).filter_map(|c| t.get(r, c)).collect();
                (!v.is_empty()).then(|| v.iter().sum::<f64>() / v.len() as f64)
            });
            out.push((s.title.clone(), m.collect(), Some(Src::Set(k))));
        } else {
            let one = (w == 1).then_some(Src::Set(k));
            out.extend((0..w).map(|j| (named(j), (0..t.rows).map(|r| t.get(r, c0 + j)).collect(), one)));
        }
    }
    out
}

/// A formula with its references moved (A, B… the data sets, X the X column), or None when it names one that has no
/// single column of its own any more. Text in quotes (col("title")) is left as it is.
fn moved(f: &str, map: &std::collections::HashMap<String, String>) -> Option<String> {
    let (mut out, cs): (String, Vec<char>) = (String::new(), f.chars().collect());
    let mut i = 0;
    while i < cs.len() {
        let c = cs[i];
        if c == '"' || c == '\'' {
            let j = cs[i + 1..].iter().position(|&d| d == c).map_or(cs.len(), |p| i + 1 + p + 1);
            out.extend(&cs[i..j.min(cs.len())]);
            i = j;
        } else if c.is_ascii_alphabetic() || c == '_' {
            let j = cs[i..].iter().position(|d| !(d.is_ascii_alphanumeric() || *d == '_')).map_or(cs.len(), |p| i + p);
            let w: String = cs[i..j].iter().collect();
            if w.chars().all(|d| d.is_ascii_uppercase()) && w.len() <= 2 {
                out.push_str(map.get(&w)?);
            } else {
                out.push_str(&w);
            }
            i = j;
        } else {
            out.push(c);
            i += 1;
        }
    }
    Some(out)
}

/// 0.6.20 (#130): the old table's column formulas on the new table, their references moved to the new places; those that
/// cannot be kept are named in the notes.
fn keep_formulas(t: &Table, n: &mut Table, src: &[Option<Src>], xy: bool) -> Vec<String> {
    let off = usize::from(xy);
    let mut map = std::collections::HashMap::new();
    for (i, s) in src.iter().enumerate() {
        let new = if xy && i == 0 { "X".to_string() } else { set_letter(i - off) };
        match s {
            Some(Src::X) => { map.insert("X".to_string(), new); }
            Some(Src::Set(k)) => { map.insert(set_letter(*k), new); }
            None => {}
        }
    }
    let mut kept = vec![false; t.sets.len()];
    for (j, set) in n.sets.iter_mut().enumerate() {
        if let Some(Some(Src::Set(k))) = src.get(j + off) {
            let f = t.sets[*k].formula.trim();
            if !f.is_empty() {
                if let Some(g) = moved(f, &map) {
                    set.formula = g;
                    kept[*k] = true;
                }
            }
        }
    }
    t.sets.iter().enumerate().filter(|(k, s)| !s.formula.trim().is_empty() && !kept[*k]).map(|(_, s)| s.title.clone()).collect()
}

/// A new table of `kind` from named columns: one data set (a single column) each; an XY table takes the first as X.
fn from_columns(kind: &str, mut cols: Vec<(String, Vec<Option<f64>>)>) -> Table {
    let mut t = Table { kind: kind.into(), x_title: String::new(), y_title: String::new(), ..Default::default() };
    let x = if kind == "xy" && !cols.is_empty() { Some(cols.remove(0)) } else { None };
    t.rows = cols.iter().chain(x.iter()).map(|c| c.1.len()).max().unwrap_or(0).max(1);
    t.sets = cols.iter().map(|(n, _)| DataSet { title: n.clone(), reps: 1, ..Default::default() }).collect();
    let (xt, xv) = x.unwrap_or_default();
    t.x_title = if kind == "xy" { xt } else { "X".into() };
    t.cols = std::iter::once(xv).chain(cols.into_iter().map(|c| c.1)).collect();
    t
}

/// The new table (named "<name> as <kind>"), or why the table cannot become that kind.
pub fn convert(t: &Table, kind: &str, mean: bool) -> Result<Table, String> {
    if !targets(&t.kind).contains(&kind) {
        return Err(format!("A {} table cannot become a {} table.", name(&t.kind), name(kind)));
    }
    let mut lost: Vec<String> = vec![];
    let mut n = match (t.kind.as_str(), kind) {
        ("matrix", _) => {
            // one row per cell: X down the rows, Y from the data sets' titles, Z the value
            let ys: Vec<Option<f64>> = t.sets.iter().map(|s| s.title.trim().parse().ok()).collect();
            let (mut x, mut y, mut z) = (vec![], vec![], vec![]);
            for r in 0..t.rows {
                for (k, (c0, _)) in t.spans().into_iter().enumerate() {
                    if let Some(v) = t.get(r, c0) {
                        x.push(t.get(r, 0));
                        y.push(ys[k].or(Some(k as f64 + 1.0)));
                        z.push(Some(v));
                    }
                }
            }
            let ny = if t.y_title.is_empty() { "Y".to_string() } else { t.y_title.clone() };
            from_columns("multi", vec![(if t.x_title.is_empty() { "X".into() } else { t.x_title.clone() }, x), (ny, y), ("Z".into(), z)])
        }
        ("grouped", _) => {
            // one data set per group (row) and data set: its replicates down the rows
            let mut cols = vec![];
            for r in 0..t.rows {
                let g = t.row_titles.get(r).filter(|s| !s.trim().is_empty()).cloned().unwrap_or_else(|| format!("Row {}", r + 1));
                for (s, (c0, w)) in t.sets.iter().zip(t.spans()) {
                    let v: Vec<Option<f64>> = (c0..c0 + w).map(|c| t.get(r, c)).collect();
                    if v.iter().any(Option::is_some) {
                        cols.push((format!("{g} · {}", s.title), v));
                    }
                }
            }
            from_columns("column", cols)
        }
        (_, "grouped") => {
            // one row per data set, its values side by side as replicates
            let cols = columns(t, false);
            let w = cols.iter().map(|c| c.1.iter().filter(|v| v.is_some()).count()).max().unwrap_or(0).max(1);
            if w > 50 {
                return Err(format!("A data set holds {w} values; a grouped table takes at most 50 per row."));
            }
            let mut g = Table { kind: "grouped".into(), rows: cols.len().max(1), x_title: String::new(), y_title: t.y_title.clone(), ..Default::default() };
            g.row_titles = cols.iter().map(|c| c.0.clone()).collect();
            g.sets = vec![DataSet { title: if t.y_title.is_empty() { "Values".into() } else { t.y_title.clone() }, reps: w, ..Default::default() }];
            g.cols = vec![vec![None; g.rows]; 1 + w];
            for (r, (_, v)) in cols.iter().enumerate() {
                for (j, x) in v.iter().flatten().enumerate() {
                    g.cols[1 + j][r] = Some(*x);
                }
            }
            g
        }
        _ => {
            let cols = sourced(t, mean);
            let src: Vec<Option<Src>> = cols.iter().map(|c| c.2).collect();
            let mut n = from_columns(kind, cols.into_iter().map(|(a, b, _)| (a, b)).collect());
            lost = keep_formulas(t, &mut n, &src, kind == "xy");
            n
        }
    };
    if !matches!((t.kind.as_str(), kind), ("xy" | "column" | "multi", "xy" | "column" | "multi")) {
        lost = t.sets.iter().filter(|s| !s.formula.trim().is_empty()).map(|s| s.title.clone()).collect();
    }
    n.name = format!("{} as {}", t.name, name(kind));
    if n.kind != "xy" && n.kind != "grouped" {
        n.y_title = t.y_title.clone();
    }
    n.y_units = t.y_units.clone();
    if kind == "xy" && t.kind == "xy" {
        n.x_units = t.x_units.clone();
    }
    n.notes = format!("Made from “{}” ({} table) by Change Table Type.", t.name, name(&t.kind));
    if !lost.is_empty() {
        n.notes += &format!(" The column formulas of {} were left out: they use data sets that are not single columns in this table.", lost.iter().map(|s| format!("“{s}”")).collect::<Vec<_>>().join(", "));
    }
    n.normalize();
    Ok(n)
}

/// A kind as the window names it.
pub fn name(kind: &str) -> &'static str {
    match kind {
        "xy" => "XY",
        "column" => "column",
        "multi" => "many variables",
        "matrix" => "matrix",
        "grouped" => "grouped",
        _ => "other",
    }
}
