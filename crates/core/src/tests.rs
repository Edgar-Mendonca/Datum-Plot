use crate::doc::{number, Doc, ImportMeta, Op};
use crate::*;

fn doc() -> (Doc, u32) {
    let d = Doc::new(templates::build(None).unwrap());
    let id = d.p.tables[0].id;
    (d, id)
}
fn cells(t: u32, v: &[(usize, i64, &str)]) -> Op {
    Op::Cells { table: t, cells: v.iter().map(|(r, c, s)| (*r, *c, s.to_string())).collect() }
}

#[test]
fn numbers_as_people_type_them() {
    for (s, v) in [("1.5", 1.5), ("-2", -2.0), ("1e-3", 0.001), ("1,234.5", 1234.5), ("−4", -4.0), (" 7 ", 7.0), ("12%", 0.12), ("12,345,678", 12345678.0), ("1,2", 1.2), ("12,34", 12.34)] {
        assert_eq!(number(s), Some(v), "{s}");
    }
    // 0.4.25 (#68): "1,2" and "12,34" are decimal commas now (they were refused before)
    for s in ["", "abc", "1.2.3", "NaN", "inf", "1,2,3"] {
        assert_eq!(number(s), None, "{s}");
    }
}

#[test]
fn new_project_has_a_table_and_its_graph() {
    let (d, id) = doc();
    let t = &d.p.tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.width(), t.cols.len()), ("xy", 20, 4, 4));
    assert_eq!(d.p.graphs.len(), 1);
    assert_eq!(d.p.graphs[0].table, id);
    assert!(d.p.next_id > d.p.graphs[0].id);
}

#[test]
fn typing_values_grows_rows_and_data_sets() {
    let (mut d, id) = doc();
    d.apply(cells(id, &[(0, 0, "1"), (0, 1, "2.5"), (25, 0, "9"), (0, 6, "4")])).unwrap();
    let t = &d.p.tables[0];
    assert_eq!(t.rows, 26);
    assert_eq!(t.sets.len(), 2, "column 6 needs a second data set of 3 replicates");
    assert_eq!(t.sets[1].title, "Data set B");
    assert_eq!((t.get(0, 1), t.get(25, 0), t.get(0, 6)), (Some(2.5), Some(9.0), Some(4.0)));
    let e = d.apply(cells(id, &[(1, 1, "abc")])).unwrap_err();
    assert!(e.contains("not a number"), "{e}");
    d.apply(cells(id, &[(0, 1, ""), (2, -1, "Mouse 1")])).unwrap();
    assert_eq!(d.p.tables[0].get(0, 1), None);
    assert_eq!(d.p.tables[0].row_titles[2], "Mouse 1");
}

#[test]
fn paste_with_headings_sets_titles() {
    let (mut d, id) = doc();
    let rows = vec![vec!["Time".into(), "Control".into(), "".into(), "".into(), "Drug".into()], vec!["0".into(), "1".into(), "1.1".into(), "0.9".into(), "2".into()]];
    d.apply(Op::Paste { table: id, row: 0, col: 0, rows }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((t.x_title.as_str(), t.sets[0].title.as_str(), t.sets[1].title.as_str()), ("Time", "Control", "Drug"));
    assert_eq!((t.get(0, 0), t.get(0, 3), t.get(0, 4)), (Some(0.0), Some(0.9), Some(2.0)));
}

#[test]
fn changing_replicates_keeps_values_and_exclusions_in_place() {
    let (mut d, id) = doc();
    d.apply(Op::SetDef { table: id, k: None, set: Some(DataSet { title: "B".into(), ..Default::default() }) }).unwrap();
    d.apply(cells(id, &[(0, 1, "1"), (0, 3, "3"), (0, 4, "10"), (0, 6, "30")])).unwrap();
    d.apply(Op::Exclude { table: id, cells: vec![(0, 4)], on: true }).unwrap();
    // Set A goes from 3 to 2 replicates: its third value is dropped, set B moves one column left.
    d.apply(Op::SetDef { table: id, k: Some(0), set: Some(DataSet { title: "A".into(), entry: Entry::Replicates, reps: 2, ..Default::default() }) }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!(t.width(), 6);
    assert_eq!((t.get(0, 1), t.get(0, 2), t.get(0, 3), t.get(0, 5)), (Some(1.0), None, Some(10.0), Some(30.0)));
    assert_eq!(t.excluded, vec![[0, 3]]);
    // Mean/SD/N always has three columns; removing set A moves B to column 1.
    d.apply(Op::SetDef { table: id, k: Some(0), set: None }).unwrap();
    assert_eq!((d.p.tables[0].get(0, 1), d.p.tables[0].excluded.clone()), (Some(10.0), vec![[0, 1]]));
    assert!(d.apply(Op::SetDef { table: id, k: Some(0), set: None }).is_err(), "the last data set stays");
}

#[test]
fn inserting_and_deleting_rows_moves_data() {
    let (mut d, id) = doc();
    d.apply(cells(id, &[(0, 0, "1"), (1, 0, "2"), (2, 0, "3")])).unwrap();
    d.apply(Op::Exclude { table: id, cells: vec![(2, 0)], on: true }).unwrap();
    d.apply(Op::Rows { table: id, at: 1, count: 2 }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((t.rows, t.get(0, 0), t.get(1, 0), t.get(3, 0), t.get(4, 0)), (22, Some(1.0), None, Some(2.0), Some(3.0)));
    assert_eq!(t.excluded, vec![[4, 0]]);
    d.apply(Op::Rows { table: id, at: 0, count: -4 }).unwrap();
    assert_eq!((d.p.tables[0].rows, d.p.tables[0].get(0, 0), d.p.tables[0].excluded.clone()), (18, Some(3.0), vec![[0, 0]]));
}

#[test]
fn undo_redo_and_unchanged_edits() {
    let (mut d, id) = doc();
    d.apply(cells(id, &[(0, 0, "5")])).unwrap();
    assert!(d.dirty && d.can_undo());
    d.apply(cells(id, &[(0, 0, "5")])).unwrap();
    d.undo();
    assert_eq!(d.p.tables[0].get(0, 0), None, "a repeated edit adds no undo step");
    d.redo();
    assert_eq!(d.p.tables[0].get(0, 0), Some(5.0));
    // 0.4.54: the undo list names each change, the next first; undoing moves the name to the redo list
    d.apply(Op::Rename { id, name: "Run 2".into() }).unwrap();
    assert_eq!((d.steps(false, 5), d.steps(false, 1)), (vec!["Rename", "Typing"], vec!["Rename"]));
    d.undo();
    assert_eq!((d.steps(false, 5), d.steps(true, 5)), (vec!["Typing"], vec!["Rename"]));
    assert_eq!(Op::Batch(vec![Op::Rows { table: id, at: 0, count: -1 }]).name(), "Remove rows");
}

#[test]
fn deleting_a_table_deletes_its_graphs_and_duplicates_copy_both() {
    let (mut d, id) = doc();
    d.apply(Op::Duplicate { id, only: false }).unwrap();
    assert_eq!((d.p.tables.len(), d.p.graphs.len()), (2, 2));
    assert_eq!(d.p.tables[1].name, "Data 1 copy");
    d.apply(Op::Delete { id }).unwrap();
    assert_eq!((d.p.tables.len(), d.p.graphs.len()), (1, 1));
    assert_eq!(d.p.graphs[0].table, d.p.tables[0].id);
    let ids: Vec<u32> = d.p.tables.iter().map(|t| t.id).chain(d.p.graphs.iter().map(|g| g.id)).collect();
    assert!(ids.iter().all(|i| *i < d.p.next_id));
}

#[test]
fn graph_settings_are_checked() {
    let (mut d, _) = doc();
    let g = d.p.graphs[0].id;
    let s = GraphSettings { width: 5.0, ..Default::default() };
    assert!(d.apply(Op::GraphSet { graph: g, settings: Box::new(s) }).is_err());
    let s = GraphSettings { error: "sem".into(), x: Axis { scale: "log".into(), ..Default::default() }, ..Default::default() };
    d.apply(Op::GraphSet { graph: g, settings: Box::new(s) }).unwrap();
    assert_eq!(d.p.graphs[0].settings.x.scale, "log");
}

#[test]
fn files_round_trip_and_newer_files_are_refused() {
    for id in [None, Some("growth"), Some("standard"), Some("dose"), Some("modulus"), Some("arrhenius")] {
        let p = templates::build(id).unwrap();
        let text = serde_json::to_string(&p).unwrap();
        assert_eq!(Project::from_json(&text).unwrap(), p, "{id:?}");
        assert!(text.contains("\"xTitle\""), "camelCase keys for the window and Python");
    }
    let dir = std::env::temp_dir().join("datum-plot-test.dplot");
    let mut d = Doc::new(templates::build(Some("dose")).unwrap());
    d.save(&dir).unwrap();
    assert!(!d.dirty);
    assert_eq!(Doc::open(&dir).unwrap().p, d.p);
    let _ = std::fs::remove_file(dir);
    assert!(Project::from_json(r#"{"format": 99}"#).unwrap_err().contains("newer"));
    // Missing fields take defaults; short columns are padded.
    let p = Project::from_json(r#"{"tables":[{"id":3,"rows":2,"cols":[[1]]}]}"#).unwrap();
    assert_eq!((p.tables[0].cols.len(), p.tables[0].cols[0].len(), p.next_id), (4, 2, 4));
}

#[test]
fn edits_with_impossible_values_are_refused_not_crashing() {
    let mut d = Doc::new(Project::new("P"));
    d.apply(Op::NewTable { table: Box::new(Table::column(2)), graph: Some(Box::new(GraphSettings::default())) }).unwrap();
    let id = d.p.tables[0].id;
    let ops = vec![
        Op::Cells { table: id, cells: vec![(usize::MAX, 99, "1".into()), (0, -5, "x".into())] },
        Op::Paste { table: id, row: usize::MAX / 2, col: 1, rows: vec![vec!["1".into()]] },
        Op::Rows { table: id, at: usize::MAX, count: i64::MIN },
        Op::Rows { table: id, at: 0, count: i64::MAX },
        Op::Sort { table: id, col: 999, desc: true },
        Op::Exclude { table: id, cells: vec![(usize::MAX, usize::MAX)], on: true },
        Op::SetDef { table: id, k: Some(99), set: None },
        Op::Formula { table: id, k: Some(99), formula: Some("A".into()), sets: vec![], subs: vec![] },
        Op::Formula { table: id, k: None, formula: None, sets: vec![(0, vec![Some(1.0); 5_000_000])], subs: vec![] },
        Op::Style { table: id, cells: vec![("99999999:99999".into(), "b".into()), ("x".into(), "y".into())] },
        Op::Delete { id: 12345 }, Op::Rename { id: 12345, name: "x".into() }, Op::Duplicate { id: 12345, only: false },
        Op::Overlay { graph: 12345, analysis: 1, on: true }, Op::CopyLook { from: 12345, to: vec![1, 2] },
        Op::AddGraph { table: 12345, settings: None },
        Op::Batch(vec![Op::Rename { id, name: "ok".into() }, Op::Delete { id: 12345 }]),
    ];
    for op in ops {
        let _ = d.apply(op); // an error is fine; a panic or a runaway table is not
        let t = &d.p.tables[0];
        assert!(t.rows <= MAX_ROWS && t.cols.iter().all(|c| c.len() == t.rows), "table stays well formed");
    }
}

#[test]
fn hostile_files_are_kept_in_bounds() {
    // Absurd sizes in a file must not allocate without limit.
    let p = Project::from_json(r#"{"name":"x","tables":[{"id":1,"name":"T","rows":4000000000,"sets":[{"title":"A","entry":"rep","reps":99999999}]}]}"#).unwrap();
    let t = &p.tables[0];
    assert_eq!((t.sets[0].reps, t.width()), (50, 51));
    assert!(t.rows * t.width() <= MAX_CELLS && t.cols.iter().all(|c| c.len() == t.rows));
    let many = format!(r#"{{"name":"x","tables":[{{"id":1,"name":"T","rows":5,"sets":[{}]}}]}}"#, vec![r#"{"title":"A","entry":"rep","reps":1}"#; 3000].join(","));
    assert_eq!(Project::from_json(&many).unwrap().tables[0].sets.len(), MAX_SETS);
    let mut d = Doc::new(Project::new("big"));
    d.apply(Op::NewTable { table: Box::new(Table { rows: 3_000_000, ..Table::column(2) }), graph: None }).unwrap();
    for i in 0..30 {
        d.apply(Op::Rename { id: d.p.tables[0].id, name: format!("T{i}") }).unwrap();
    }
    let mut n = 0;
    while d.can_undo() {
        d.undo();
        n += 1;
    }
    assert_eq!(n, 20, "a 3-million-cell project keeps 60M / 3M = 20 undo steps");
    let big = Table { rows: 2_000_000, ..Table::column(1) };
    let mut b = big;
    b.normalize();
    assert_eq!(b.rows, MAX_ROWS);
}

#[test]
fn worksheets_and_formulas() {
    let mut d = Doc::new(Project::new("P"));
    d.apply(Op::NewTable { table: Box::new(Table::sheet(3)), graph: None }).unwrap();
    let id = d.p.tables[0].id;
    let t = &d.p.tables[0];
    assert_eq!((t.kind.as_str(), t.width(), t.sets[0].role.as_str(), t.sets[1].role.as_str(), t.sets[2].title.as_str()), ("sheet", 4, "x", "", "C"));
    d.apply(Op::Cells { table: id, cells: vec![(0, 1, "2".into()), (1, 1, "4".into())] }).unwrap();
    // Setting a formula and its values is one step; a recalculation merges into the step before it.
    d.apply(Op::Formula { table: id, k: Some(2), formula: Some(" B*2 ".into()), sets: vec![(2, vec![Some(4.0), Some(8.0)])], subs: vec![] }).unwrap();
    assert_eq!((d.p.tables[0].sets[2].formula.as_str(), d.p.tables[0].get(1, 3)), ("B*2", Some(8.0)));
    d.apply(Op::Cells { table: id, cells: vec![(1, 1, "5".into())] }).unwrap();
    d.merge(Op::Formula { table: id, k: None, formula: None, sets: vec![(2, vec![Some(4.0), Some(10.0), Some(f64::NAN)])], subs: vec![] }).unwrap();
    assert_eq!((d.p.tables[0].get(1, 3), d.p.tables[0].get(2, 3)), (Some(10.0), None));
    d.undo();
    assert_eq!((d.p.tables[0].get(1, 1), d.p.tables[0].get(1, 3)), (Some(4.0), Some(8.0)), "undo takes back the edit and its recalculation together");
    assert!(d.apply(Op::Formula { table: id, k: None, formula: None, sets: vec![(9, vec![])], subs: vec![] }).is_err());
    let json = Project::from_json(&d.json()).unwrap();
    assert_eq!(json.tables[0].sets[2].formula, "B*2");
    assert_eq!(Project::from_json(r#"{"name":"old","tables":[{"id":1,"name":"T","sets":[{"title":"A","entry":"rep","reps":2}]}]}"#).unwrap().tables[0].sets[0].role, "");
}

#[test]
fn templates_make_sense() {
    let l = templates::list();
    assert_eq!(l.len(), 34);
    assert!(l.iter().all(|t| templates::GROUPS.contains(&t.group)), "every sample sits under a heading of Home › Samples");
    assert!(l.windows(2).all(|w| templates::GROUPS.iter().position(|g| *g == w[0].group) <= templates::GROUPS.iter().position(|g| *g == w[1].group)), "listed heading by heading");
    assert!(l.iter().all(|t| t.dots.len() >= 2 && t.dots.iter().all(|d| d.0.is_finite() && d.1.is_finite())), "every tile has a picture");
    let pics = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../ui/public/samples");
    for t in &l {
        assert!(pics.join(format!("{}.png", t.id)).exists(), "{}: its picture on Home is missing; run scripts/sample_pics.py", t.id);
    }
    for (id, n) in [("modulus", 2), ("arrhenius", 1), ("groups", 1), ("dsc", 1), ("twoway", 1), ("spectrum", 1), ("tga", 1), ("fatigue", 1), ("trial", 1), ("surface", 1)] {
        let p = templates::build(Some(id)).unwrap();
        assert_eq!((p.analyses.len(), p.graphs[0].settings.overlays.clone()), (n, vec![p.analyses[0].id]), "{id}");
        assert!(p.next_id > p.analyses[n - 1].id);
    }
    let t = &templates::build(Some("twoway")).unwrap().tables[0];
    assert_eq!((t.kind.as_str(), t.sets.len(), t.width(), t.row_titles[1].as_str(), t.get(2, 6).is_some()), ("grouped", 2, 7, "7075", true));
    let t = &templates::build(Some("counts")).unwrap().tables[0];
    assert_eq!((t.kind.as_str(), t.width(), t.rows, t.get(1, 2)), ("contingency", 3, 2, Some(45.0)));
    let t = &templates::build(Some("phases")).unwrap().tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.sets.len(), t.get(2, 2)), ("parts", 4, 2, Some(885.0)));
    let p = templates::build(Some("hardness")).unwrap();
    let t = &p.tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.width(), t.row_titles[23].as_str(), p.analyses[0].kind.as_str()), ("multi", 24, 4, "S24", "multireg"));
    assert!((0..24).all(|r| t.get(r, 3).is_some()) && Table::multi(4, 0).rows == 1);
    let t = &templates::build(Some("worksheet")).unwrap().tables[0];
    assert_eq!((t.kind.as_str(), t.sets[0].role.as_str(), t.sets[2].role.as_str(), t.sets[3].formula.as_str(), t.get(0, 4).zip(t.get(0, 2)).map(|(k, c)| ((k - c) * 100.0).round())), ("sheet", "x", "yerr", "B + 273.15", Some(27315.0)));
    let p = templates::build(Some("hardmap")).unwrap();
    let t = &p.tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.sets.len(), t.sets[2].title.as_str(), p.analyses[0].kind.as_str(), p.graphs[0].settings.column.as_str()), ("matrix", 21, 9, "3", "surface", "contour"));
    assert_eq!((Table::matrix(0, 3).rows, Table::matrix(4, 3).sets[1].title.as_str()), (2, "2"));
    let p = templates::build(Some("batches")).unwrap();
    let t = &p.tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.width(), t.sets[2].reps, p.analyses[0].kind.as_str()), ("nested", 5, 10, 3, "nested"));
    assert!((1..10).all(|c| (0..5).all(|r| t.get(r, c).is_some())) && Table::nested(2, 0).sets[0].reps == 1);
    let p = templates::build(Some("corrosion")).unwrap();
    let t = &p.tables[0];
    assert_eq!((t.kind.as_str(), t.rows, t.width(), p.analyses[0].kind.as_str()), ("survival", 28, 3, "survival"));
    assert!((0..28).all(|r| t.get(r, 0).is_some_and(|h| h <= 1000.0) && t.get(r, 1 + r / 14).is_some() && t.get(r, 2 - r / 14).is_none()));
    assert!((0..28).any(|r| t.get(r, 1 + r / 14) == Some(0.0)), "some specimens outlast the test");
    for id in ["groups", "weibull"] {
        let p = templates::build(Some(id)).unwrap();
        assert!(p.tables[0].kind == "column" && p.tables[0].sets.iter().all(|s| s.reps == 1), "{id}");
    }
    assert!(l.iter().all(|t| t.dots.len() >= 2 && t.dots.iter().all(|(x, y)| (0.0..=1.0).contains(x) && (0.0..=1.0).contains(y))));
    let p = templates::build(Some("standard")).unwrap();
    assert_eq!((p.tables[0].sets[0].entry, p.tables[0].width()), (Entry::MeanSdN, 4));
    assert!(templates::build(Some("nope")).is_none());
}

#[test]
fn import_builds_a_table_with_titles_and_sets() {
    let (mut d, _) = doc();
    let rows: Vec<Vec<String>> = [vec!["Strain", "Sample 1", "", "Sample 2", ""], vec!["0", "0", "0.1", "0", "0.2"], vec!["0.01", "70", "72", "68", "x"]]
        .iter().map(|r| r.iter().map(|s| s.to_string()).collect()).collect();
    d.apply(Op::Import { name: "Tensile".into(), entry: Entry::Replicates, reps: 2, header: true, rows, graph: Some(Box::default()), dates: String::new(), meta: Default::default() }).unwrap();
    let t = d.p.tables.last().unwrap();
    assert_eq!((t.name.as_str(), t.x_title.as_str(), t.rows, t.sets.len(), t.width()), ("Tensile", "Strain", 2, 2, 5));
    assert_eq!((t.sets[0].title.as_str(), t.sets[1].title.as_str()), ("Sample 1", "Sample 2"));
    assert_eq!((t.get(1, 0), t.get(1, 2), t.get(1, 4)), (Some(0.01), Some(72.0), None), "text that is not a number stays empty");
    assert_eq!(d.p.graphs.last().unwrap().table, t.id);
}

#[test]
fn import_keeps_a_files_units_and_notes() {
    let (mut d, _) = doc();
    let rows = vec![vec!["time".to_string(), "Temperature".into()], vec!["0".into(), "20".into()]];
    let meta = ImportMeta { notes: "Imported from run.h5.".into(), x_units: "s".into(), y_title: "Temperature".into(), y_units: "degC".into() };
    d.apply(Op::Import { name: "Run".into(), entry: Entry::Replicates, reps: 1, header: true, rows, graph: None, dates: String::new(), meta }).unwrap();
    let t = d.p.tables.last().unwrap();
    assert_eq!((t.x_units.as_str(), t.y_title.as_str(), t.y_units.as_str(), t.notes.as_str()), ("s", "Temperature", "degC", "Imported from run.h5."));
}

#[test]
fn analyses_are_linked_to_their_table_and_drawn_on_its_graphs() {
    let (mut d, id) = doc();
    let a = Analysis { table: id, kind: "linear".into(), options: serde_json::json!({ "model": "line" }), ..Default::default() };
    d.apply(Op::AddAnalysis { analysis: Box::new(a), overlay: true, graph: None }).unwrap();
    let aid = d.p.analyses[0].id;
    assert_eq!(d.p.analyses[0].name, "linear · Data 1");
    assert_eq!(d.p.graphs[0].settings.overlays, vec![aid]);
    assert!(!d.p.graphs[0].settings.line, "a fit replaces the joining lines");
    let mut b = d.p.analyses[0].clone();
    b.options = serde_json::json!({ "model": "origin" });
    b.table = 999;
    d.apply(Op::SetAnalysis { analysis: Box::new(b) }).unwrap();
    assert_eq!((d.p.analyses[0].options["model"].as_str(), d.p.analyses[0].table), (Some("origin"), id), "the table cannot change");
    d.apply(Op::Overlay { graph: d.p.graphs[0].id, analysis: aid, on: false }).unwrap();
    assert!(d.p.graphs[0].settings.overlays.is_empty());
    d.apply(Op::Overlay { graph: d.p.graphs[0].id, analysis: aid, on: true }).unwrap();
    d.apply(Op::Delete { id: aid }).unwrap();
    assert!(d.p.analyses.is_empty() && d.p.graphs[0].settings.overlays.is_empty(), "deleting removes the curves too");
    d.apply(Op::AddAnalysis { analysis: Box::new(Analysis { table: id, kind: "describe".into(), ..Default::default() }), overlay: false, graph: None }).unwrap();
    d.apply(Op::Duplicate { id, only: false }).unwrap();
    let t2 = d.p.tables[1].id;
    d.apply(Op::Delete { id }).unwrap();
    assert!(d.p.analyses.iter().all(|a| a.table == t2) && d.p.analyses.len() == 1, "a table's analyses go with it; the copy keeps its own (0.3.15)");
    assert!(d.p.table(t2).is_some());
}

#[test]
fn sort_moves_whole_rows_and_keeps_empty_rows_last() {
    let (mut d, id) = doc();
    d.apply(cells(id, &[(0, -1, "a"), (0, 0, "3"), (0, 1, "30"), (1, -1, "b"), (1, 0, "1"), (1, 1, "10"), (2, 0, "2"), (2, 1, "20"), (3, 1, "99")])).unwrap();
    d.apply(Op::Exclude { table: id, cells: vec![(0, 1)], on: true }).unwrap();
    d.apply(Op::Sort { table: id, col: 0, desc: false }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((0..4).map(|r| (t.get(r, 0), t.get(r, 1))).collect::<Vec<_>>(), vec![(Some(1.0), Some(10.0)), (Some(2.0), Some(20.0)), (Some(3.0), Some(30.0)), (None, Some(99.0))]);
    assert_eq!((t.row_titles[0].as_str(), t.row_titles[2].as_str(), t.excluded.clone()), ("b", "a", vec![[2, 1]]));
    d.apply(Op::Sort { table: id, col: 1, desc: true }).unwrap();
    assert_eq!(d.p.tables[0].get(0, 1), Some(99.0));
    assert!(d.apply(Op::Sort { table: id, col: 99, desc: false }).is_err());
}

#[test]
fn copy_look_keeps_titles_ranges_and_curves() {
    let (mut d, id) = doc();
    d.apply(Op::AddGraph { table: id, settings: None }).unwrap();
    let (a, b) = (d.p.graphs[0].id, d.p.graphs[1].id);
    let mut s = d.p.graphs[0].settings.clone();
    (s.font, s.font_size, s.palette, s.title, s.y.title, s.y.scale) = ("Times New Roman".into(), 7.0, "viridis".into(), "Mine".into(), "Force".into(), "log".into());
    d.apply(Op::GraphSet { graph: a, settings: Box::new(s) }).unwrap();
    let mut s = d.p.graphs[1].settings.clone();
    (s.title, s.overlays, s.notes) = ("Other".into(), vec![], vec![Note::default()]);
    s.y.title = "Stress".into();
    d.apply(Op::GraphSet { graph: b, settings: Box::new(s) }).unwrap();
    d.apply(Op::CopyLook { from: a, to: vec![b] }).unwrap();
    let g = &d.p.graphs[1].settings;
    assert_eq!((g.font.as_str(), g.font_size, g.palette.as_str(), g.y.scale.as_str()), ("Times New Roman", 7.0, "viridis", "log"));
    assert_eq!((g.title.as_str(), g.y.title.as_str(), g.notes.len()), ("Other", "Stress", 1), "notes stay with their graph");
    let a: Axis = serde_json::from_str(r#"{"breakFrom": 12, "breakTo": 95}"#).unwrap();
    let n: Note = serde_json::from_str(r#"{"kind": "arrow", "x": 1, "y2": 3, "text": "peak"}"#).unwrap();
    assert_eq!((n.kind.as_str(), n.x, n.y2, n.size, n.text.as_str()), ("arrow", 1.0, 3.0, 0.0, "peak"));
    assert_eq!((a.break_from, a.break_to, a.scale.as_str()), (Some(12.0), Some(95.0), "lin"));
}

#[test]
fn layouts_hold_graphs_and_lose_deleted_ones() {
    let (mut d, _) = doc();
    let gid = d.p.graphs[0].id;
    let items = vec![LayoutItem { graph: gid, ..Default::default() }, LayoutItem { kind: "text".into(), text: "Figure 1".into(), ..Default::default() }];
    d.apply(Op::AddLayout { layout: Box::new(Layout { items, ..Default::default() }) }).unwrap();
    let l = d.p.layouts[0].clone();
    assert_eq!((l.name.as_str(), l.items.len(), l.id > gid, l.align), ("Layout 1", 2, true, true));
    let it: LayoutItem = serde_json::from_str(r#"{"graph": 3, "inset": true, "hideX": true}"#).unwrap();
    assert!(it.inset && it.hide_x && it.kind == "graph");
    // 0.5.23 (#109): a text's rotation and font round-trip; an older file has none
    let t: LayoutItem = serde_json::from_str(r#"{"kind": "text", "text": "A", "angle": 90, "font": "Georgia", "size": 14}"#).unwrap();
    assert_eq!((t.angle, t.font.as_str(), t.size, it.angle, it.font.as_str()), (90.0, "Georgia", 14.0, 0.0, ""));
    d.apply(Op::LayoutSet { layout: Box::new(Layout { width: 89.0, ..l.clone() }) }).unwrap();
    assert_eq!(d.p.layouts[0].width, 89.0);
    d.apply(Op::Duplicate { id: l.id, only: false }).unwrap();
    d.apply(Op::Rename { id: l.id, name: "Figure 1".into() }).unwrap();
    assert_eq!((d.p.layouts.len(), d.p.layouts[0].name.as_str()), (2, "Figure 1"));
    d.apply(Op::Delete { id: gid }).unwrap();
    assert!(d.p.layouts.iter().all(|l| l.items.len() == 1 && l.items[0].kind == "text"), "a deleted graph leaves its layouts");
    d.apply(Op::Delete { id: l.id }).unwrap();
    assert_eq!(d.p.layouts.len(), 1);
}

#[test]
fn projects_saved_with_copy_linked_still_open() {
    // 0.3.4 stored a linked picture name in each graph's settings; 0.3.5 removed the feature.
    let p = Project::from_json(r#"{"name":"old","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"linked":"G.png","width":90}}],"nextId":3}"#).unwrap();
    assert_eq!((p.graphs.len(), p.graphs[0].settings.width), (1, 90.0));
}

#[test]
fn factorial_designs_are_balanced_and_orthogonal() {
    let t = Table::design(3, false, 2, 3);
    assert_eq!((t.kind.as_str(), t.rows, t.sets.len(), t.sets[3].title.as_str()), ("multi", 19, 4, "Response"));
    for a in 1..=3 {
        let col: Vec<f64> = (0..16).map(|r| t.get(r, a).unwrap()).collect();
        assert_eq!(col.iter().sum::<f64>(), 0.0, "each factor is balanced");
        for b in a + 1..=3 {
            assert_eq!((0..16).map(|r| t.get(r, a).unwrap() * t.get(r, b).unwrap()).sum::<f64>(), 0.0, "factors are orthogonal");
        }
    }
    assert!((16..19).all(|r| (1..=3).all(|a| t.get(r, a) == Some(0.0))) && (0..19).all(|r| t.get(r, 4).is_none()));
    let mut order: Vec<String> = t.row_titles.clone();
    order.sort_by_key(|s| s[4..].parse::<usize>().unwrap());
    assert_eq!(order, (1..=19).map(|i| format!("Run {i}")).collect::<Vec<_>>(), "every run once in the random order");
    let h = Table::design(4, true, 1, 0);
    assert_eq!(h.rows, 8);
    assert!((0..8).all(|r| h.get(r, 4).unwrap() == h.get(r, 1).unwrap() * h.get(r, 2).unwrap() * h.get(r, 3).unwrap()), "D = ABC");
}

#[test]
fn dates_are_days_since_1970() {
    use crate::doc::{date_number, days_from_civil};
    let day = |s: &str| date_number(s, true);
    assert_eq!(days_from_civil(1970, 1, 1), Some(0.0));
    assert_eq!(days_from_civil(2026, 10, 12), Some(20738.0), "Datum Plan's sample: 20738 is 12 Oct 2026");
    for s in ["2026-11-05", "05/11/2026", "5-Nov-26", "5 Nov 2026", "Nov 5, 2026", "5 November 2026", "05.11.2026", "2026/11/05"] {
        assert_eq!(day(s), days_from_civil(2026, 11, 5), "{s}");
    }
    assert_eq!(date_number("11/05/2026", false), days_from_civil(2026, 11, 5), "month first");
    assert_eq!(day("2026-11-05 14:30"), Some(days_from_civil(2026, 11, 5).unwrap() + 14.5 / 24.0));
    assert_eq!(day("2026-11-05T06:00:00"), Some(days_from_civil(2026, 11, 5).unwrap() + 0.25));
    assert_eq!(day("1970-01-02 06:00"), Some(1.25), "the brief's example");
    assert_eq!(day("12:00"), Some(0.5), "a time alone is a fraction of a day");
    assert_eq!(day("2:30 pm"), Some(14.5 / 24.0));
    for bad in ["31 Feb 2026", "2026-02-29", "2026-13-01", "32/01/2026", "hello", "12", "2026-11-05 25:00", "1/2"] {
        assert_eq!(day(bad), None, "{bad}");
    }
    assert_eq!(day("29 Feb 2024"), days_from_civil(2024, 2, 29), "a leap day");
}

#[test]
fn a_date_column_reads_dates_and_old_files_stay_numbers() {
    let old = Project::from_json(r#"{"name":"old","tables":[{"id":1,"name":"T","cols":[[20738]]}],"nextId":2}"#).unwrap();
    assert_eq!(old.tables[0].x_format, "", "no xFormat: numbers, as before");
    let mut d = Doc::new(templates::build(Some("growth")).unwrap());
    let id = d.p.tables[0].id;
    d.apply(Op::XFormat { table: id, format: "date".into(), display: String::new() }).unwrap();
    d.apply(Op::Cells { table: id, cells: vec![(0, 0, "5-Nov-26".into()), (1, 0, "20738".into())] }).unwrap();
    assert_eq!((d.p.tables[0].get(0, 0), d.p.tables[0].get(1, 0)), (crate::doc::days_from_civil(2026, 11, 5), Some(20738.0)));
    d.undo();
    d.undo();
    assert_eq!(d.p.tables[0].x_format, "", "undo restores the number column");
    let hostile = Project::from_json(r#"{"name":"h","tables":[{"id":1,"name":"T","xFormat":"evil","xDisplay":"x"}],"nextId":2}"#).unwrap();
    assert_eq!((hostile.tables[0].x_format.as_str(), hostile.tables[0].x_display.as_str()), ("", ""));
    // Datum Plan's hand-off file opens with its dates flagged.
    let plan = r##"{"format":1,"name":"S","info":{"title":"Project S-curve","notes":"copy"},"tables":[{"id":1,"name":"Project S-curve","kind":"xy","xTitle":"Date","xUnits":"","xFormat":"date","yTitle":"Cumulative progress","yUnits":"%","rows":3,"rowTitles":["2026-10-12","2026-10-19","2026-10-26"],"sets":[{"title":"Planned (baseline)","entry":"rep","reps":1},{"title":"Actual","entry":"rep","reps":1}],"cols":[[20738,20745,20752],[0,12.5,31.0],[0,10.0,null]]}],"graphs":[{"id":2,"table":1,"name":"Project S-curve","settings":{"line":true,"error":"none","width":160,"height":100,"sets":[{"color":"#A3ABB8","symbol":"none","line":true},{"color":"#3B82F6","symbol":"none","line":true}]}}],"analyses":[],"layouts":[],"nextId":3,"ui":{}}"##;
    let p = Project::from_json(plan).unwrap();
    assert_eq!((p.tables[0].x_format.as_str(), p.tables[0].get(2, 0), p.graphs.len()), ("date", Some(20752.0), 1));
}

#[test]
fn date_axis_choices_are_kept_and_imports_read_dates() {
    // 0.3.11 lost the tick-label choice (the Axis had no field for it); 0.3.12 keeps it and the major step.
    let g: GraphSettings = serde_json::from_str(r#"{"x":{"dates":"monthyear","dateStep":"w2"}}"#).unwrap();
    assert_eq!((g.x.dates.as_str(), g.x.date_step.as_str()), ("monthyear", "w2"));
    assert!(serde_json::to_string(&g).unwrap().contains(r#""dateStep":"w2""#));
    let rows = vec![vec!["Date".into(), "DO".into()], vec!["2026-11-05".into(), "8.1".into()], vec!["12 Nov 2026".into(), "7.9".into()]];
    let mut d = Doc::new(Project::default());
    d.apply(Op::Import { name: "River".into(), entry: Entry::Replicates, reps: 1, header: true, rows: rows.clone(), graph: None, dates: "date".into(), meta: Default::default() }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((t.x_format.as_str(), t.get(0, 0), t.get(1, 0)), ("date", crate::doc::days_from_civil(2026, 11, 5), crate::doc::days_from_civil(2026, 11, 12)));
    d.apply(Op::Import { name: "Numbers".into(), entry: Entry::Replicates, reps: 1, header: true, rows, graph: None, dates: String::new(), meta: Default::default() }).unwrap();
    assert_eq!((d.p.tables[1].x_format.as_str(), d.p.tables[1].get(0, 0)), ("", None), "without the offer, dates stay empty as before");
}

#[test]
fn typing_in_a_table_made_in_code_works() {
    // #26: the start-up table (made from the options, not normalised) panicked on every typed value.
    let mut p = Project::new("P");
    p.add_table(Table { sets: vec![DataSet { title: "A".into(), ..Default::default() }], ..Default::default() }, None);
    let id = p.tables[0].id;
    let mut d = Doc::new(p);
    d.apply(Op::Cells { table: id, cells: vec![(0, 0, "1".into()), (0, 1, "2.5".into()), (3, 2, "7".into())] }).unwrap();
    assert_eq!((d.p.tables[0].get(0, 0), d.p.tables[0].get(0, 1), d.p.tables[0].get(3, 2)), (Some(1.0), Some(2.5), Some(7.0)));
    let mut raw = Table::default();
    raw.cols.clear();
    assert!(crate::doc::put_for_test(&mut raw, 2, 1, "4"), "even a table without columns takes a value");
}

#[test]
fn significance_goes_on_one_graph_and_duplicates_bring_the_family() {
    let mut d = Doc::new(templates::build(Some("groups")).unwrap());
    let t = d.p.tables[0].id;
    d.apply(Op::Duplicate { id: d.p.graphs[0].id, only: false }).unwrap();
    let (g1, g2) = (d.p.graphs[0].id, d.p.graphs[1].id);
    let before = d.p.graph(g2).unwrap().settings.overlays.clone();
    d.apply(Op::AddAnalysis { analysis: Box::new(Analysis { table: t, kind: "ttest".into(), ..Default::default() }), overlay: true, graph: Some(g1) }).unwrap();
    let a = d.p.analyses.last().unwrap().id;
    assert!(d.p.graph(g1).unwrap().settings.overlays.contains(&a), "#33: drawn on the graph it was made from");
    assert_eq!(d.p.graph(g2).unwrap().settings.overlays, before, "#33: and on no other graph of the table");
    // #32: the whole family, results included, the copied graph drawing the copied result; or the table alone.
    let (na, ng, nt) = (d.p.analyses.len(), d.p.graphs.len(), d.p.tables.len());
    d.apply(Op::Duplicate { id: t, only: false }).unwrap();
    let nt_id = d.p.tables.last().unwrap().id;
    assert_eq!((d.p.tables.len(), d.p.graphs.len(), d.p.analyses.len()), (nt + 1, ng * 2, na * 2));
    let copied: Vec<u32> = d.p.analyses.iter().filter(|x| x.table == nt_id).map(|x| x.id).collect();
    assert!(d.p.graphs.iter().filter(|g| g.table == nt_id).all(|g| g.settings.overlays.iter().all(|o| copied.contains(o))));
    d.apply(Op::Duplicate { id: t, only: true }).unwrap();
    let last = d.p.tables.last().unwrap().id;
    assert!(!d.p.graphs.iter().any(|g| g.table == last) && !d.p.analyses.iter().any(|a| a.table == last), "the table alone");
}

#[test]
fn an_embedded_graph_keeps_its_table_and_drawn_analyses() {
    let p = templates::build(Some("modulus")).unwrap();
    let g = &p.graphs[0];
    let e = p.graph_only(g.id).unwrap();
    assert_eq!((e.tables.len(), e.graphs.len(), e.graphs[0].id, e.tables[0].id), (1, 1, g.id, g.table));
    assert_eq!(e.analyses.len(), g.settings.overlays.len());
    assert!(e.analyses.iter().all(|a| a.table == g.table));
    let back = Project::from_json(&serde_json::to_string(&e).unwrap()).unwrap();
    assert_eq!(back.graphs[0].settings, g.settings, "the document's copy opens as it was");
    assert!(p.graph_only(999_999).is_none());
}

#[test]
fn break_position_and_ticks_are_kept_and_checked() {
    let p = Project::from_json(r#"{"name":"b","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"y":{"breakFrom":10,"breakTo":90,"breakRatio":7,"breakStep":-1},"x":{"breakRatio":0.25,"breakStep":5},"legend":{"groups":true}}}],"nextId":3}"#).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.y.break_ratio, s.y.break_step), (Some(0.9), None), "kept within 10–90 %, no negative step");
    assert_eq!((s.x.break_ratio, s.x.break_step, s.legend.groups), (Some(0.25), Some(5.0), true));
    assert!(!Project::from_json(r#"{"name":"o","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{}}],"nextId":3}"#).unwrap().graphs[0].settings.legend.groups, "older graphs: no group legend");
}

#[test]
fn older_graphs_keep_their_bar_colours_and_new_ones_are_independent() {
    // Before 0.3.21 a bar's fill and border followed the data set's colour: an older file keeps its look.
    let old = Project::from_json(r##"{"name":"o","tables":[{"id":1,"name":"T","kind":"column"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"color":"#123456"},{"color":"#abcdef","edge":"#000000"},{}]}}],"nextId":3}"##).unwrap();
    let s = &old.graphs[0].settings;
    assert_eq!((s.sets[0].fill.as_str(), s.sets[0].edge.as_str()), ("#123456", "#123456"));
    assert_eq!((s.sets[1].fill.as_str(), s.sets[1].edge.as_str()), ("#abcdef", "#000000"), "a border set by hand stays");
    assert!(s.sets[2].fill.is_empty() && s.colors2);
    // Saved again and reopened: converted once, never again (a symbol colour chosen later leaves the bars alone).
    let mut again = Project::from_json(&serde_json::to_string(&old).unwrap()).unwrap();
    again.graphs[0].settings.sets[2].color = "#ff0000".into();
    let back = Project::from_json(&serde_json::to_string(&again).unwrap()).unwrap();
    assert!(back.graphs[0].settings.sets[2].fill.is_empty(), "#38: the symbol colour no longer changes the bar");
    let alpha = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"alpha":7}]}}],"nextId":3}"##).unwrap();
    assert_eq!(alpha.graphs[0].settings.sets[0].alpha, Some(1.0));
}

#[test]
fn older_graphs_keep_their_symbols_look() {
    // 0.4.2 (#42, #43): unfilled bars emptied the symbols too, and an automatic symbol border took the symbol's colour.
    let old = Project::from_json(r##"{"name":"o","tables":[{"id":1,"name":"T","kind":"column"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"colors2":true,"sets":[{"color":"#123456","filled":false},{"color":"#abcdef","markerEdge":"#000000"},{}]}}],"nextId":3}"##).unwrap();
    let s = &old.graphs[0].settings;
    assert_eq!((s.sets[0].marker_filled, s.sets[0].marker_edge.as_str()), (Some(false), "#123456"));
    assert_eq!((s.sets[1].marker_filled, s.sets[1].marker_edge.as_str()), (None, "#000000"), "a border set by hand stays");
    assert!(s.sets[2].marker_edge.is_empty() && s.colors3);
    // Converted once: a symbol colour chosen later leaves the automatic border to the scheme.
    let mut again = Project::from_json(&serde_json::to_string(&old).unwrap()).unwrap();
    again.graphs[0].settings.sets[2].color = "#ff0000".into();
    again.graphs[0].settings.sets[2].filled = false;
    let back = Project::from_json(&serde_json::to_string(&again).unwrap()).unwrap();
    assert!(back.graphs[0].settings.sets[2].marker_edge.is_empty() && back.graphs[0].settings.sets[2].marker_filled.is_none(), "#42, #43");
    let a = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"edgeAlpha":-1,"markerAlpha":0.4,"markerEdgeAlpha":9,"errColor":"#111111"}]}}],"nextId":3}"##).unwrap();
    let st = &a.graphs[0].settings.sets[0];
    assert_eq!((st.edge_alpha, st.marker_alpha, st.marker_edge_alpha, st.err_color.as_str()), (Some(0.0), Some(0.4), Some(1.0), "#111111"));
}

#[test]
fn older_graphs_keep_their_error_bar_colours() {
    // 0.4.3 (#43): on bars, means and before-after graphs automatic error bars took the symbols' colour; on scatter
    // dot plots they were dark grey (nothing to keep).
    let json = |column: &str| format!(r##"{{"name":"o","tables":[{{"id":1,"name":"T","kind":"column"}}],"graphs":[{{"id":2,"table":1,"name":"G","settings":{{"colors2":true,"colors3":true,"column":"{column}","sets":[{{"color":"#123456"}},{{"color":"#abcdef","errColor":"#000000"}},{{}}]}}}}],"nextId":3}}"##);
    let p = Project::from_json(&json("bars")).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.sets[0].err_color.as_str(), s.sets[1].err_color.as_str(), s.sets[2].err_color.as_str()), ("#123456", "#000000", ""));
    assert!(s.colors4);
    assert!(Project::from_json(&json("scatter")).unwrap().graphs[0].settings.sets[0].err_color.is_empty());
    // Converted once: a symbol colour chosen later leaves the automatic error bars to the scheme.
    let mut again = p.clone();
    again.graphs[0].settings.sets[2].color = "#ff0000".into();
    let back = Project::from_json(&serde_json::to_string(&again).unwrap()).unwrap();
    assert!(back.graphs[0].settings.sets[2].err_color.is_empty());
}

#[test]
fn a_graph_keeps_its_own_bracket_choice() {
    // 0.4.7 (#51): per graph, by analysis id; kept only for analyses the graph shows and with known values.
    let p = Project::from_json(r##"{"name":"b","tables":[{"id":1,"name":"T","kind":"column"}],"analyses":[{"id":3,"table":1,"name":"A","kind":"anova"},{"id":4,"table":1,"name":"B","kind":"ttest"}],
        "graphs":[{"id":2,"table":1,"name":"G","settings":{"overlays":[3],"bracketOpts":{"3":{"brackets":"all","ptext":"p"},"4":{"brackets":"sig"},"9":{"brackets":"all"}}}}],"nextId":5}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!(s.bracket_opts.len(), 1);
    assert_eq!((s.bracket_opts[&3].brackets.as_str(), s.bracket_opts[&3].ptext.as_str()), ("all", "p"));
    assert!(serde_json::to_string(&p).unwrap().contains(r##""bracketOpts":{"3":{"brackets":"all","ptext":"p"}}"##));
    let bad = Project::from_json(r##"{"name":"b","tables":[{"id":1,"name":"T"}],"analyses":[{"id":3,"table":1,"name":"A","kind":"anova"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"overlays":[3],"bracketOpts":{"3":{"brackets":"<script>"}}}}],"nextId":5}"##).unwrap();
    assert!(bad.graphs[0].settings.bracket_opts.is_empty(), "unknown values are dropped");
    // Duplicating the table with its graphs and results carries the choice to the copied analysis.
    let mut d = Doc::new(p);
    d.apply(Op::Duplicate { id: 1, only: false }).unwrap();
    let g = d.p.graphs.last().unwrap();
    let a = *g.settings.overlays.first().unwrap();
    assert_ne!(a, 3);
    assert_eq!(g.settings.bracket_opts[&a].brackets, "all");
}

#[test]
fn label_angle_and_text_sizes_are_kept_clean() {
    // 0.4.13 (#55)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"xAngle":"45","titleSize":14,"axisTitleSize":-3,"tickSize":1e9,"legendSize":7}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.x_angle.as_str(), s.title_size, s.axis_title_size, s.tick_size, s.legend_size), ("45", 14.0, 0.0, 96.0, 7.0));
    let q = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"xAngle":"17"}}],"nextId":3}"##).unwrap();
    assert_eq!(q.graphs[0].settings.x_angle, "", "only the offered angles");
}

#[test]
fn tick_settings_are_kept_clean() {
    // 0.4.59 (tester)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"axisWidth":2,"tickLength":-1,"tickWidth":1e9,"minorLength":3,"x":{"minor":true,"minorCount":99,"minorStep":-2},"y":{"minorCount":0,"minorStep":0.5}}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.axis_width, s.tick_length, s.tick_width, s.minor_length, s.minor_width), (2.0, 0.0, 20.0, 3.0, 0.0));
    assert_eq!((s.x.minor_count, s.x.minor_step, s.y.minor_count, s.y.minor_step), (Some(20), None, None, Some(0.5)));
}

#[test]
fn colour_bar_settings_are_kept_clean() {
    // 0.4.60 (tester)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"cmapReverse":true,"cbarLoc":"middle","cbarLength":150,"cbarWidth":4,"cbarTitle":"Z"}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.cmap_reverse, s.cbar_loc.as_str(), s.cbar_length, s.cbar_width, s.cbar_title.as_str()), (true, "", 100.0, 4.0, "Z"));
    // a long title in letters of two bytes is cut between letters, never inside one
    let t = "é".repeat(150);
    let q = Project::from_json(&format!(r##"{{"name":"a","tables":[{{"id":1,"name":"T"}}],"graphs":[{{"id":2,"table":1,"name":"G","settings":{{"cbarTitle":"x{t}"}}}}],"nextId":3}}"##)).unwrap();
    assert_eq!(q.graphs[0].settings.cbar_title.len(), 199);
}

#[test]
fn colour_bar_gap_place_and_ticks_are_kept_clean() {
    // 0.4.72 (#79, #80)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"cbarLoc":"inside-ur","cbarPad":-4,"cbarTickLength":6,"cbarTickWidth":1.5,"cbarTickDir":"in","cbarLineWidth":0.5,"cbarOrient":"horizontal"}},{"id":3,"table":1,"name":"H","settings":{"cbarLoc":"inside-middle","cbarPad":-99,"cbarTickDir":"sideways","cbarTickLength":-2,"cbarOrient":"diagonal"}}],"nextId":4}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.cbar_loc.as_str(), s.cbar_pad, s.cbar_tick_length, s.cbar_tick_width, s.cbar_tick_dir.as_str(), s.cbar_line_width), ("inside-ur", -4.0, 6.0, 1.5, "in", 0.5));
    let t = &p.graphs[1].settings;
    assert_eq!((t.cbar_loc.as_str(), t.cbar_pad, t.cbar_tick_dir.as_str(), t.cbar_tick_length), ("", -30.0, "", 0.0));
    assert_eq!((s.cbar_orient.as_str(), t.cbar_orient.as_str()), ("horizontal", ""));
}

#[test]
fn gridlines_and_frame_sides_are_kept_clean() {
    // 0.4.73 (#81, #83)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"gridWidth":1.2,"gridColor":"#4060C0","gridAlpha":0.5,"minorGridWidth":0.4,"sides":{"top":{"line":"on","ticks":"off","dir":"out"},"left":{"dir":"sideways","line":"maybe"}}}},{"id":3,"table":1,"name":"H","settings":{"gridAlpha":3,"minorGridWidth":-1}}],"nextId":4}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.grid_width, s.grid_color.as_str(), s.grid_alpha, s.minor_grid_width), (1.2, "#4060C0", 0.5, 0.4));
    assert_eq!((s.sides.top.line.as_str(), s.sides.top.ticks.as_str(), s.sides.top.dir.as_str()), ("on", "off", "out"));
    assert_eq!((s.sides.left.line.as_str(), s.sides.left.dir.as_str(), s.sides.bottom.line.as_str()), ("", "", ""));
    let t = &p.graphs[1].settings;
    assert!(t.grid_alpha <= 1.0 && t.minor_grid_width == 0.0);
}

#[test]
fn your_settings_and_the_style_switch_are_kept() {
    // 0.4.74 (#84)
    let long = "x".repeat(80);
    let p = Project::from_json(&format!(r##"{{"name":"a","tables":[{{"id":1,"name":"T"}}],"graphs":[{{"id":2,"table":1,"name":"G","settings":{{"mine":["fontSize","x.grid","","{long}"],"styleWins":true}}}}],"nextId":3}}"##)).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.mine.clone(), s.style_wins), (vec!["fontSize".to_string(), "x.grid".to_string()], true));
    let q = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{}}],"nextId":3}"##).unwrap();
    assert!(q.graphs[0].settings.mine.is_empty() && !q.graphs[0].settings.style_wins, "older graphs: the style's settings, yours from now on");
}

#[test]
fn a_title_from_the_graphs_name() {
    // 0.4.14 (#56): drawn with the graph's current name; older graphs keep their own title
    let mut p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"Growth","settings":{"title":"Old","titleFromName":true,"subtitle":"24 h"}},{"id":3,"table":1,"name":"B","settings":{"title":"Mine"}}],"nextId":4}"##).unwrap();
    assert_eq!(p.graphs[0].drawn().title, "Growth");
    assert_eq!(p.graphs[0].drawn().subtitle, "24 h");
    p.graphs[0].name = "Renamed".into();
    assert_eq!(p.graphs[0].drawn().title, "Renamed", "follows a rename");
    assert_eq!(p.graphs[1].drawn().title, "Mine");
    assert!(!p.graphs[1].settings.title_from_name, "older graphs: off");
}

#[test]
fn fill_patterns_are_kept_clean() {
    // 0.4.17 (#59)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"pattern":"diag","patternColor":"#000000"},{"pattern":"<x>"}]}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings.sets;
    assert_eq!((s[0].pattern.as_str(), s[0].pattern_color.as_str(), s[1].pattern.as_str()), ("diag", "#000000", ""));
    // 0.4.18 (#63): a pattern's strength and thickness, kept in range
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"patternAlpha":3,"patternWidth":99},{"patternAlpha":0.5,"patternWidth":1.5}]}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings.sets;
    assert_eq!((s[0].pattern_alpha, s[0].pattern_width, s[1].pattern_alpha, s[1].pattern_width), (Some(1.0), Some(5.0), Some(0.5), Some(1.5)));
}

#[test]
fn symbol_borders_travel_as_marker_edge() {
    let p = Project::from_json(r##"{"name":"m","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"markerEdge":"#010203"}]}}],"nextId":3}"##).unwrap();
    assert_eq!(p.graphs[0].settings.sets[0].marker_edge, "#010203");
    assert!(serde_json::to_string(&p).unwrap().contains(r##""markerEdge":"#010203""##));
}

#[test]
fn digitized_points_become_a_table() {
    use crate::digitize::{table, value, Calib, Mark, Traced};
    // A picture where X 0..10 spans pixels 100..600 and Y 0..50 spans pixels 400..100 (pixels grow downwards).
    let c = Calib { x: [Mark { px: 100.0, py: 400.0, value: 0.0 }, Mark { px: 600.0, py: 400.0, value: 10.0 }], y: [Mark { px: 100.0, py: 400.0, value: 0.0 }, Mark { px: 100.0, py: 100.0, value: 50.0 }], xlog: false, ylog: false };
    let sets = vec![Traced { title: "A".into(), points: vec![(350.0, 250.0), (100.0, 400.0)] }, Traced { title: "B".into(), points: vec![(600.0, 100.0)] }];
    let t = table("Paper fig 2", &c, &sets).unwrap();
    assert_eq!((t.rows, t.sets.len(), t.name.as_str()), (3, 2, "Paper fig 2"));
    assert_eq!((t.get(0, 0), t.get(0, 1), t.get(1, 0), t.get(1, 1)), (Some(0.0), Some(0.0), Some(5.0), Some(25.0)), "sorted by X within the set");
    assert_eq!((t.get(2, 0), t.get(2, 1), t.get(2, 2)), (Some(10.0), None, Some(50.0)));
    // A tilted scan (2° turn): a point on the X axis still reads its value.
    let a = std::f64::consts::PI / 90.0;
    let rot = |x: f64, y: f64| (x * a.cos() - y * a.sin(), x * a.sin() + y * a.cos());
    let (p0, p1, q) = (rot(0.0, 0.0), rot(500.0, 0.0), rot(250.0, 0.0));
    let v = value(&Mark { px: p0.0, py: p0.1, value: 0.0 }, &Mark { px: p1.0, py: p1.1, value: 10.0 }, false, q).unwrap();
    assert!((v - 5.0).abs() < 1e-9);
    // A log axis: halfway between 1 and 100 is 10.
    let l = value(&Mark { px: 0.0, py: 0.0, value: 1.0 }, &Mark { px: 100.0, py: 0.0, value: 100.0 }, true, (50.0, 0.0)).unwrap();
    assert!((l - 10.0).abs() < 1e-9);
    // Mistakes say what to do.
    let same = Calib { x: [c.x[0], Mark { value: 0.0, ..c.x[1] }], ..c.clone() };
    assert!(table("", &same, &sets).unwrap_err().contains("different values"));
    let logneg = Calib { xlog: true, ..c.clone() };
    assert!(table("", &logneg, &sets).unwrap_err().contains("above zero"));
    assert!(table("", &c, &[]).unwrap_err().contains("Click some points"));
    let mut d = Doc::new(Project::new("P"));
    d.apply(Op::Digitize { name: "Fig".into(), calib: c, sets, graph: Some(Box::default()) }).unwrap();
    assert_eq!((d.p.tables.len(), d.p.graphs.len()), (1, 1));
}

#[test]
fn whiskers_are_kept_clean() {
    // 0.4.24 (#66): known whisker choices stay, others become min to max ("")
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"whiskers":"p5"}},{"id":3,"table":1,"name":"H","settings":{"whiskers":"<x>"}}],"nextId":4}"##).unwrap();
    assert_eq!((p.graphs[0].settings.whiskers.as_str(), p.graphs[1].settings.whiskers.as_str()), ("p5", ""));
}

#[test]
fn arrange_is_kept_clean_and_round_trips() {
    // 0.4.39 (#72): grouped graphs by row ("") or by data set ("sets"); anything else becomes by row
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"arrange":"sets"}},{"id":3,"table":1,"name":"H","settings":{"arrange":"<x>"}}],"nextId":4}"##).unwrap();
    assert_eq!((p.graphs[0].settings.arrange.as_str(), p.graphs[1].settings.arrange.as_str()), ("sets", ""));
    let again = Project::from_json(&serde_json::to_string(&p).unwrap()).unwrap();
    assert_eq!(again.graphs[0].settings.arrange, "sets");
}

#[test]
fn axis_formats_and_bar_sizes_are_kept_clean() {
    // 0.4.40: known number formats stay (others become automatic); bar width and group gap within their ranges
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"y":{"format":"sci","reverse":true},"x":{"format":"<x>"},"barWidth":500,"groupGap":-3}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.y.format.as_str(), s.y.reverse, s.x.format.as_str()), ("sci", true, ""));
    assert_eq!((s.bar_width, s.group_gap), (Some(200.0), Some(0.0)));
    // 0.6.36 (#147): engineering and multiples of π are kept (they fell back to automatic)
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"x":{"format":"pi"},"y":{"format":"eng"},"z":{"format":"eng"}}}],"nextId":3}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.x.format.as_str(), s.y.format.as_str(), s.z.format.as_str()), ("pi", "eng", "eng"));
}

#[test]
fn horizontal_and_bar_labels_are_kept() {
    // 0.4.41: sideways graphs and values on bars round-trip; an unknown label choice becomes none
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"horizontal":true,"barLabels":"meann"}},{"id":3,"table":1,"name":"H","settings":{"barLabels":"<x>"}}],"nextId":4}"##).unwrap();
    assert!(p.graphs[0].settings.horizontal);
    assert_eq!((p.graphs[0].settings.bar_labels.as_str(), p.graphs[1].settings.bar_labels.as_str()), ("meann", ""));
}

#[test]
fn colour_bar_range_is_kept() {
    // 0.5.22 (#113): the range and what is drawn beyond it round-trip; unknown choices go back to the default
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"cbarMin":0.2,"cbarMax":0.8,"cbarOver":"hide","cbarUnder":"colour","cbarUnderColor":"#000000","cbarEnds":"tri"}},{"id":3,"table":1,"name":"H","settings":{"cbarOver":"<x>","cbarEnds":"round"}}],"nextId":4}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.cbar_min, s.cbar_max, s.cbar_over.as_str(), s.cbar_under.as_str(), s.cbar_ends.as_str()), (Some(0.2), Some(0.8), "hide", "colour", "tri"));
    assert_eq!((p.graphs[1].settings.cbar_over.as_str(), p.graphs[1].settings.cbar_ends.as_str()), ("", ""));
}

#[test]
fn z_axis_is_kept() {
    // 0.5.21 (#110): a 3D graph's Z axis (range, major tick spacing, title) round-trips
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"column":"surface","z":{"auto":false,"min":0,"max":2,"step":0.5,"title":"Height"}}}],"nextId":3}"##).unwrap();
    let z = &p.graphs[0].settings.z;
    assert_eq!((z.auto, z.min, z.max, z.step, z.title.as_str()), (false, Some(0.0), Some(2.0), Some(0.5), "Height"));
}

#[test]
fn contour_below_is_kept() {
    // 0.5.17 (D69): a surface over its contour map round-trips
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"column":"surface","contourBelow":true}}],"nextId":3}"##).unwrap();
    assert!(p.graphs[0].settings.contour_below);
}

#[test]
fn third_and_fourth_axes_are_kept() {
    // 0.5.16 (D51): a data set's further Y axis round-trips; anything but 3 or 4 means none
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"sets":[{"axis":3},{"axis":4},{"axis":7}]}}],"nextId":3}"##).unwrap();
    assert_eq!(p.graphs[0].settings.sets.iter().map(|s| s.axis).collect::<Vec<_>>(), vec![3, 4, 0]);
}

#[test]
fn density_settings_are_kept() {
    // 0.5.15 (D50): bandwidth, margins and overlap round-trip within their ranges; an unknown margin becomes a histogram
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"bw":50,"margin":"kde","overlap":0.3}},{"id":3,"table":1,"name":"H","settings":{"margin":"<x>"}}],"nextId":4}"##).unwrap();
    let s = &p.graphs[0].settings;
    assert_eq!((s.bw, s.margin.as_str(), s.overlap), (Some(10.0), "kde", Some(0.3)));
    assert_eq!(p.graphs[1].settings.margin, "");
}

#[test]
fn table_under_graph_and_letters_are_kept() {
    // 0.5.9 (B53): the rows of the table under a column graph (unknown ones dropped) and compact letters round-trip
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"analyses":[{"id":5,"table":1,"name":"A","kind":"anova"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"underTable":"n,x,mean,ci","overlays":[5],"bracketOpts":{"5":{"brackets":"letters"}}}}],"nextId":6}"##).unwrap();
    assert_eq!(p.graphs[0].settings.under_table, "n,mean,ci");
    assert_eq!(p.graphs[0].settings.bracket_opts[&5].brackets, "letters");
}

#[test]
fn joined_subjects_and_error_bands_are_kept() {
    // 0.4.42: both settings round-trip and default to off
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"joinReps":true,"errorBand":true}},{"id":3,"table":1,"name":"H","settings":{}}],"nextId":4}"##).unwrap();
    assert!(p.graphs[0].settings.join_reps && p.graphs[0].settings.error_band);
    assert!(!p.graphs[1].settings.join_reps && !p.graphs[1].settings.error_band);
    let again = Project::from_json(&serde_json::to_string(&p).unwrap()).unwrap();
    assert!(again.graphs[0].settings.join_reps && again.graphs[0].settings.error_band);
}

#[test]
fn number_at_risk_is_kept() {
    // 0.4.43: the number at risk round-trips; the estimation plot is a graph style like the others
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"atRisk":true,"column":"estimation"}}],"nextId":3}"##).unwrap();
    let again = Project::from_json(&serde_json::to_string(&p).unwrap()).unwrap();
    assert!(again.graphs[0].settings.at_risk);
    assert_eq!(again.graphs[0].settings.column, "estimation");
}

#[test]
fn renaming_a_table_renames_its_family() {
    // 0.4.18 (#62): graphs and results named after their table follow its new name; other names and tables stay.
    use crate::doc::renamed;
    assert_eq!(renamed("One-way ANOVA · Exp 1", "Exp 1", "Exp 2"), "One-way ANOVA · Exp 2");
    assert_eq!(renamed("Exp 1 (2)", "Exp 1", "Day 3"), "Day 3 (2)");
    assert_eq!(renamed("Exp 10", "Exp 1", "X"), "Exp 10");
    assert_eq!(renamed("My figure", "Exp 1", "X"), "My figure");
    let mut d = Doc::new(Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"Exp 1"},{"id":5,"name":"Exp 1"}],"graphs":[{"id":2,"table":1,"name":"Exp 1"},{"id":3,"table":1,"name":"Figure 2"},{"id":6,"table":5,"name":"Exp 1"}],"analyses":[{"id":4,"table":1,"name":"t-test · Exp 1","kind":"ttest"}],"nextId":7}"##).unwrap());
    d.apply(Op::Rename { id: 1, name: "Control".into() }).unwrap();
    let names: Vec<&str> = d.p.graphs.iter().map(|g| g.name.as_str()).chain(d.p.analyses.iter().map(|a| a.name.as_str())).collect();
    assert_eq!(names, ["Control", "Figure 2", "Exp 1", "t-test · Control"]);
    d.undo();
    assert_eq!(d.p.graphs[0].name, "Exp 1");
}

#[test]
fn decimal_commas_paste_and_type() {
    // 0.4.25 (#68): "1,5" is 1.5; "1,234" alone stays one thousand two hundred and thirty-four, but in a block that
    // uses decimal commas it is 1.234; thousands with several groups and dots still read as before.
    assert_eq!((number("1,5"), number("-0,25"), number("0,123"), number("1,234"), number("12,345,678"), number("1,234.5")), (Some(1.5), Some(-0.25), Some(0.123), Some(1234.0), Some(12345678.0), Some(1234.5)));
    let mut d = Doc::new(templates::build(None).unwrap());
    let id = d.p.tables[0].id;
    let rows = vec![vec!["1".to_string(), "1,5".to_string()], vec!["2".to_string(), "1,234".to_string()]];
    d.apply(Op::Paste { table: id, row: 0, col: 0, rows }).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((t.cols[1][0], t.cols[1][1]), (Some(1.5), Some(1.234)), "not taken for a row of titles, and read with decimal commas");
}

#[test]
fn deleting_any_data_set_works_in_every_sample() {
    // 0.4.25 (#71): the core side of deleting a data set: every data set of every sample can go (when it is not the
    // last), its columns go with it, and the project stays valid.
    for tp in templates::list() {
        let base = Doc::new(templates::build(Some(tp.id)).unwrap());
        for t in base.p.tables.iter().filter(|t| t.sets.len() > 1) {
            for k in 0..t.sets.len() {
                let mut d = Doc::new(base.p.clone());
                d.apply(Op::SetDef { table: t.id, k: Some(k), set: None }).unwrap_or_else(|e| panic!("{} {} {k}: {e}", tp.id, t.name));
                let after = d.p.table(t.id).unwrap();
                assert_eq!((after.sets.len(), after.cols.len()), (t.sets.len() - 1, t.cols.len() - t.spans()[k].1), "{} {} {k}", tp.id, t.name);
            }
        }
    }
}

#[test]
fn an_analysis_names_its_second_table() {
    // 0.4.69 (A29): Reshape › Join reads a second table, named by the `other` option
    let mut p = Project::default();
    let a = p.add_table(Table::default(), None);
    let b = p.add_table(Table { name: "Doses".into(), ..Table::default() }, None);
    let mut x = Analysis { id: 99, table: a, name: "Join".into(), kind: "reshape".into(), sets: vec![], options: serde_json::json!({ "op": "join", "other": b }) };
    assert_eq!(p.other_table(&x).map(|t| t.name.as_str()), Some("Doses"));
    x.options = serde_json::json!({ "op": "stack" });
    assert!(p.other_table(&x).is_none());
    x.options = serde_json::json!({ "op": "join", "other": 12345 });
    assert!(p.other_table(&x).is_none());  // a deleted table: the engine says to choose one
}

#[test]
fn mean_sd_n_data_sets_take_three_formulas() {
    // 0.4.80 (#92): a mean/SD/N data set's formula fills its three columns; a replicate set keeps one
    let p = Project::from_json(r#"{"name":"a","tables":[{"id":1,"name":"T","kind":"column","rows":2,"sets":[{"title":"A","entry":"rep","reps":1},{"title":"B","entry":"msn"}]}],"nextId":2}"#).unwrap();
    let mut d = Doc::new(p);
    let f = |sets, subs| Op::Formula { table: 1, k: Some(1), formula: Some("A, 0.1, 3".into()), sets, subs };
    d.apply(f(vec![(1, vec![Some(1.0), Some(2.0)])], vec![(1, 1, vec![Some(0.1); 2]), (1, 2, vec![Some(3.0); 2])])).unwrap();
    let t = &d.p.tables[0];
    assert_eq!((t.sets[1].formula.as_str(), t.get(1, 2), t.get(1, 3), t.get(1, 4)), ("A, 0.1, 3", Some(2.0), Some(0.1), Some(3.0)));
    assert!(d.apply(f(vec![], vec![(1, 3, vec![])])).is_err(), "three columns only");
    assert!(d.apply(f(vec![], vec![(0, 1, vec![])])).is_err(), "a replicate set has one value per row");
}

#[test]
fn legend_settings_are_kept_clean() {
    // 0.4.81 (#96): title, columns, frame, Custom place and entries; old files load as before
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"legend":{"show":true,"loc":"custom","title":"Runs","cols":9,"frame":true,"frameWidth":-1,"fillAlpha":3,"x":400,"y":20,"entries":[{"key":"A","text":"First","show":false},{"key":"B"}]}}},{"id":3,"table":1,"name":"H","settings":{"legend":{"show":true,"loc":"middle"}}}],"layouts":[{"id":4,"name":"L","items":[{"graph":2,"inset":true,"noCard":true}]}],"nextId":5}"##).unwrap();
    let l = &p.graphs[0].settings.legend;
    assert_eq!((l.loc.as_str(), l.title.as_str(), l.cols, l.frame, l.frame_width, l.fill_alpha, l.x, l.y), ("custom", "Runs", 6, true, 0.0, 1.0, 150.0, 20.0));
    assert_eq!((l.entries[0].text.as_str(), l.entries[0].show, l.entries[1].show), ("First", false, true), "an entry is shown unless hidden");
    assert_eq!((p.graphs[1].settings.legend.loc.as_str(), p.graphs[1].settings.legend.entries.len()), ("best", 0));
    assert!(p.layouts[0].items[0].no_card);
}

#[test]
fn custom_legend_entries_are_kept_clean() {
    // 0.4.82 (#96): your own entries: known kinds and styles, sizes in range, each with its own id
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"legend":{"show":true,"loc":"best","custom":[{"id":"c1","kind":"box","text":"Range","pattern":"diag","width":99},{"id":"c1","kind":"symbol"},{"id":"","kind":"line"},{"id":"c2","kind":"spiral","line":"wavy","size":-3}]}}}],"nextId":3}"##).unwrap();
    let c = &p.graphs[0].settings.legend.custom;
    assert_eq!(c.len(), 2, "a repeated or missing id is dropped");
    assert_eq!((c[0].kind.as_str(), c[0].text.as_str(), c[0].pattern.as_str(), c[0].width), ("box", "Range", "diag", 20.0));
    assert_eq!((c[1].kind.as_str(), c[1].line.as_str(), c[1].size, c[1].filled), ("line", "solid", 0.0, true));
}

#[test]
fn more_legends_are_kept_clean() {
    // 0.4.83 (#96): other legends, and entries pointing at one that is gone go back to the main legend
    let p = Project::from_json(r##"{"name":"a","tables":[{"id":1,"name":"T"}],"graphs":[{"id":2,"table":1,"name":"G","settings":{"legend":{"show":true,"loc":"best","more":[{"title":"Fits","loc":"middle","cols":8,"x":-90}],"entries":[{"key":"A","group":1},{"key":"B","group":3}]}}}],"nextId":3}"##).unwrap();
    let l = &p.graphs[0].settings.legend;
    assert_eq!((l.more[0].title.as_str(), l.more[0].loc.as_str(), l.more[0].cols, l.more[0].x), ("Fits", "upper right", 6, -50.0));
    assert_eq!((l.entries[0].group, l.entries[1].group), (1, 0));
}

#[test]
fn data_sets_keep_their_own_number() {
    // 0.5.1 (D68): each data set gets a number of its own that stays when it is renamed or moved; new and repeated ones get the next
    let p = Project::from_json(r#"{"name":"a","tables":[{"id":1,"name":"T","sets":[{"title":"A","reps":1},{"title":"B","reps":1,"uid":7},{"title":"C","reps":1,"uid":7}]}],"nextId":2}"#).unwrap();
    let u: Vec<u32> = p.tables[0].sets.iter().map(|s| s.uid).collect();
    assert_eq!(u, vec![8, 7, 9], "the first had none, the third repeated 7");
    let again = Project::from_json(&serde_json::to_string(&p).unwrap()).unwrap();
    assert_eq!(again.tables[0].sets.iter().map(|s| s.uid).collect::<Vec<_>>(), u, "saved and opened: the same");
}

/// 0.6.11 (A33, #122): Change Table Type makes a new table of the other type with the same values; the original stays.
#[test]
fn convert_keeps_every_value() {
    use crate::convert::{convert, targets};
    let col = |v: &[f64]| v.iter().map(|x| Some(*x)).collect::<Vec<_>>();
    // a column table of three data sets (two replicates in the first) becomes many variables, and an XY table
    let mut c = Table { name: "Runs".into(), kind: "column".into(), rows: 3, y_title: "Force".into(), ..Default::default() };
    c.sets = vec![DataSet { title: "A".into(), reps: 2, ..Default::default() }, DataSet { title: "B".into(), reps: 1, ..Default::default() }, DataSet { title: "C".into(), reps: 1, ..Default::default() }];
    c.cols = vec![vec![None; 3], col(&[1.0, 2.0, 3.0]), col(&[1.5, 2.5, 3.5]), col(&[10.0, 20.0, 30.0]), vec![Some(5.0), None, Some(7.0)]];
    c.normalize();
    let m = convert(&c, "multi", false).unwrap();
    assert_eq!((m.kind.as_str(), m.name.as_str(), m.sets.iter().map(|s| s.title.as_str()).collect::<Vec<_>>()), ("multi", "Runs as many variables", vec!["A 1", "A 2", "B", "C"]));
    assert_eq!((m.get(2, 2), m.get(1, 4), m.y_title.as_str()), (Some(3.5), None, "Force"));
    let mean = convert(&c, "multi", true).unwrap();
    assert_eq!((mean.sets.len(), mean.get(0, 1)), (3, Some(1.25)));
    let xy = convert(&c, "xy", false).unwrap();
    assert_eq!((xy.x_title.as_str(), xy.get(1, 0), xy.sets.len(), xy.get(1, 1)), ("A 1", Some(2.0), 3, Some(2.5)));
    // and back: XY's X becomes the first variable
    let back = convert(&xy, "column", false).unwrap();
    assert_eq!((back.sets[0].title.as_str(), back.get(2, 1)), ("A 1", Some(3.0)));
    // column → grouped: one row per data set, its values side by side
    let g = convert(&c, "grouped", false).unwrap();
    assert_eq!((g.rows, g.row_titles[3].as_str(), g.sets[0].reps, g.get(3, 1), g.get(3, 2)), (4, "C", 3, Some(5.0), Some(7.0)));
    // grouped → column: one data set per group and data set
    let gc = convert(&g, "column", false).unwrap();
    assert_eq!((gc.sets[0].title.as_str(), gc.get(1, 1)), ("A 1 · Force", Some(2.0)));
    // a matrix becomes X, Y, Z rows (Y from the data sets' titles)
    let mut mx = Table { kind: "matrix".into(), rows: 2, x_title: "x".into(), ..Default::default() };
    mx.sets = vec![DataSet { title: "0.5".into(), reps: 1, ..Default::default() }, DataSet { title: "1.5".into(), reps: 1, ..Default::default() }];
    mx.cols = vec![col(&[0.0, 1.0]), col(&[1.0, 2.0]), col(&[3.0, 4.0])];
    mx.normalize();
    let p = convert(&mx, "multi", false).unwrap();
    assert_eq!((p.rows, p.sets.iter().map(|s| s.title.as_str()).collect::<Vec<_>>()), (4, vec!["x", "Y", "Z"]));
    assert_eq!((p.get(1, 1), p.get(1, 2), p.get(1, 3)), (Some(0.0), Some(1.5), Some(3.0)));
    // what cannot be converted says so
    assert!(convert(&mx, "grouped", false).unwrap_err().contains("cannot become"));
    assert!(targets("survival").is_empty());
    // as an edit: one undo step, the original kept
    let (mut d, _) = doc();
    let id = d.p.tables[0].id;
    let n = d.p.tables.len();
    d.apply(Op::ConvertTable { table: id, kind: "multi".into(), mean: false, graph: None }).unwrap();
    assert_eq!((d.p.tables.len(), d.p.tables.last().unwrap().kind.as_str()), (n + 1, "multi"));
    d.undo();
    assert_eq!(d.p.tables.len(), n);
}

/// 0.6.12 (D76, #123): a matrix's X and Y values from a start and an end, in equal steps; other tables refuse.
#[test]
fn matrix_values_replace_x_and_y() {
    let (mut d, _) = doc();
    let mut m = Table { kind: "matrix".into(), rows: 3, ..Default::default() };
    m.sets = (0..4).map(|k| DataSet { title: format!("{k}"), reps: 1, ..Default::default() }).collect();
    m.cols = vec![vec![Some(1.0), Some(2.0), Some(3.0)]; 5];
    d.apply(Op::NewTable { table: Box::new(m), graph: None }).unwrap();
    let id = d.p.tables.last().unwrap().id;
    d.apply(Op::MatrixValues { table: id, x: Some([0.0, 1.0]), y: Some([-0.3, 0.6]) }).unwrap();
    let t = d.p.tables.last().unwrap();
    assert_eq!(t.cols[0], vec![Some(0.0), Some(0.5), Some(1.0)]);
    assert_eq!(t.sets.iter().map(|s| s.title.as_str()).collect::<Vec<_>>(), vec!["-0.3", "0", "0.3", "0.6"]);
    assert_eq!(t.get(1, 2), Some(2.0), "the Z values stay");
    d.apply(Op::MatrixValues { table: id, x: None, y: Some([1.0, 4.0]) }).unwrap();
    assert_eq!((d.p.tables.last().unwrap().cols[0][2], d.p.tables.last().unwrap().sets[3].title.as_str()), (Some(1.0), "4"));
    let xy = d.p.tables[0].id;
    assert!(d.apply(Op::MatrixValues { table: xy, x: Some([0.0, 1.0]), y: None }).is_err());
}

/// 0.6.15 (D77): a graph draws data sets of other XY tables, each with its own X values, on rows of their own.
#[test]
fn graph_borrows_data_sets_from_other_tables() {
    use crate::model::Extra;
    let (mut d, _) = doc();
    let mk = |name: &str, xs: &[f64], ys: &[Option<f64>]| {
        let mut t = Table { name: name.into(), kind: "xy".into(), rows: xs.len(), ..Default::default() };
        t.sets = vec![DataSet { title: format!("{name} Y"), reps: 1, ..Default::default() }];
        t.cols = vec![xs.iter().map(|x| Some(*x)).collect(), ys.to_vec()];
        t
    };
    d.apply(Op::NewTable { table: Box::new(mk("A", &[0.0, 1.0], &[Some(1.0), Some(2.0)])), graph: Some(Box::default()) }).unwrap();
    d.apply(Op::NewTable { table: Box::new(mk("B", &[0.5, 1.5, 2.5], &[Some(5.0), None, Some(7.0)])), graph: None }).unwrap();
    let (a, b) = (d.p.tables[d.p.tables.len() - 2].id, d.p.tables.last().unwrap().id);
    let uid = d.p.tables.last().unwrap().sets[0].uid;
    let mut g = d.p.graphs.iter().find(|g| g.table == a).unwrap().clone();
    g.settings.extra = vec![Extra { table: b, uid, style: SetStyle { color: "#FF0000".into(), ..Default::default() } }, Extra { table: 999, uid: 1, style: SetStyle::default() }];
    d.apply(Op::GraphSet { graph: g.id, settings: Box::new(g.settings.clone()) }).unwrap();
    let g = d.p.graphs.iter().find(|x| x.id == g.id).unwrap();
    let (t, s) = d.p.drawn_with(g).unwrap();
    assert_eq!((t.rows, t.sets.len(), t.sets[1].title.as_str()), (4, 2, "B Y"), "the empty row of B is left out, the missing table skipped");
    assert_eq!(t.cols[0], vec![Some(0.0), Some(1.0), Some(0.5), Some(2.5)]);
    assert_eq!((t.get(0, 1), t.get(2, 1), t.get(2, 2), t.get(1, 2)), (Some(1.0), None, Some(5.0), None));
    assert_eq!((s.sets.len(), s.sets[1].color.as_str(), s.extra.len()), (2, "#FF0000", 0));
    // an embedded copy of the graph takes the borrowed table along
    assert_eq!(d.p.graph_only(g.id).unwrap().tables.len(), 2);
}

/// 0.6.20 (#130): Change Table Type keeps column formulas, their letters moved to the new places; the others are named.
#[test]
fn convert_keeps_formulas() {
    use crate::convert::convert;
    let col = |v: &[f64]| v.iter().map(|x| Some(*x)).collect::<Vec<_>>();
    let mut xy = Table { name: "Run".into(), kind: "xy".into(), rows: 2, x_title: "Time".into(), ..Default::default() };
    xy.sets = vec![
        DataSet { title: "A".into(), reps: 1, ..Default::default() },
        DataSet { title: "B".into(), reps: 1, formula: "2 * A + X".into(), ..Default::default() },
        DataSet { title: "C".into(), reps: 1, formula: "col(\"A\") + B".into(), ..Default::default() },
    ];
    xy.cols = vec![col(&[1.0, 2.0]), col(&[3.0, 4.0]), col(&[7.0, 10.0]), col(&[10.0, 14.0])];
    xy.normalize();
    // XY → column: X becomes A, so A → B, B → C
    let c = convert(&xy, "column", false).unwrap();
    assert_eq!((c.sets[2].formula.as_str(), c.sets[3].formula.as_str()), ("2 * B + A", "col(\"A\") + C"));
    // and back: A becomes X
    let back = convert(&c, "xy", false).unwrap();
    assert_eq!((back.sets[1].formula.as_str(), back.sets[2].formula.as_str()), ("2 * A + X", "col(\"A\") + B"));
    // a formula naming a data set of several replicates (split into columns) is left out and named in the notes
    let mut rep = Table { name: "Reps".into(), kind: "column".into(), rows: 2, ..Default::default() };
    rep.sets = vec![DataSet { title: "P".into(), reps: 2, ..Default::default() }, DataSet { title: "Q".into(), reps: 1, formula: "A / 2".into(), ..Default::default() }];
    rep.cols = vec![vec![None; 2], col(&[1.0, 2.0]), col(&[3.0, 4.0]), col(&[1.0, 1.5])];
    rep.normalize();
    let m = convert(&rep, "multi", false).unwrap();
    assert_eq!(m.sets[2].formula, "");
    assert!(m.notes.contains("“Q”"));
    // with the mean of the replicates, A is one column again: the formula stays
    let m2 = convert(&rep, "multi", true).unwrap();
    assert_eq!((m2.sets[1].formula.as_str(), m2.notes.contains("left out")), ("A / 2", false));
}
