//! The tools an AI assistant uses on the open project (the window's AI Link, Model Context Protocol), copied
//! from Datum Plan's `assist.rs`: read the project and its tables, and change it only through the engine's named
//! operations, so every change is one Undo step and is checked like the user's own. Results and graph pictures
//! come from the Python engine, so the window runs those tools (and its files and views) itself.
use crate::{doc::{exec, set_letter, Doc, Op}, model::*};
use serde_json::{json, Value};

/// Table kinds a new table can be, with what they hold.
pub const KINDS: [(&str, &str); 10] = [("xy", "X and Y values (data sets of replicates)"), ("column", "one column per group"), ("grouped", "rows × data sets, replicates side by side"),
    ("contingency", "counts: rows × outcomes"), ("parts", "parts of a whole"), ("multi", "many variables, one row per sample"), ("survival", "time in X, 1 (event) or 0 (censored) per group"),
    ("nested", "groups with subgroup columns"), ("sheet", "free columns, the first X"), ("matrix", "Z values on an X–Y grid")];

/// A new, empty table of a kind (`groups` data sets where it has them); `xy` is the options' XY table.
pub fn blank(kind: &str, xy: Table, groups: Option<usize>) -> Table {
    let g = |d: usize| groups.unwrap_or(d).clamp(1, 100);
    match kind {
        "column" => Table::column(g(3)),
        "grouped" => Table::grouped(3, g(2)),
        "contingency" => Table::contingency(2, g(2)),
        "parts" => Table::parts(4, g(1)),
        "multi" => Table::multi(g(3), 12),
        "survival" => Table::survival(g(2)),
        "nested" => Table::nested(g(2), 3),
        "sheet" => Table::sheet(g(3)),
        "matrix" => Table::matrix(10, g(5)),
        _ => {
            let mut t = xy;
            if let Some(n) = groups {
                let s = t.sets.first().cloned().unwrap_or_default();
                t.sets = (0..n.clamp(1, 100)).map(|k| DataSet { title: format!("Data set {}", set_letter(k)), ..s.clone() }).collect();
            }
            t
        }
    }
}

/// A new table's graph: the options' look with what suits its kind.
pub fn graph_for(kind: &str, g: GraphSettings) -> GraphSettings {
    match kind {
        "column" | "multi" => GraphSettings { points: "each".into(), ..g },
        "grouped" => GraphSettings { column: "bars".into(), ..g },
        "survival" => GraphSettings { error: "none".into(), ..g },
        "nested" => GraphSettings { error: "sd".into(), ..g },
        "matrix" => GraphSettings { column: "contour".into(), palette: "viridis".into(), ..g },
        "parts" => GraphSettings { column: "pie".into(), error: "none".into(), ..g },
        "contingency" => GraphSettings { column: "percent".into(), error: "none".into(), ..g },
        _ => g,
    }
}

/// What a new table starts from: the options' XY table and graph look.
pub struct New {
    pub xy: Table,
    pub graph: GraphSettings,
}

/// The tool list (name, description, input schema, annotations), the window's own tools included.
pub fn tools() -> Value {
    let obj = |props: Value, req: &[&str]| json!({ "type": "object", "properties": props, "required": req });
    let none = || obj(json!({}), &[]);
    let id = |what: &str| json!({ "type": "integer", "description": format!("The {what}'s id, from project_summary") });
    let rows = || json!({ "type": "array", "items": { "type": "array", "items": { "type": "string" } }, "description": "Rows of cells as text, as copied from a spreadsheet: [[\"0\",\"1.2\",\"1.4\"],[\"1\",\"2.3\",\"2.1\"]]" });
    let sets = || json!({ "type": "array", "items": { "type": ["integer", "string"] }, "description": "Data sets by number (0 = A) or title" });
    let kinds: Vec<&str> = KINDS.iter().map(|k| k.0).collect();
    let about: Vec<String> = KINDS.iter().map(|(k, d)| format!("{k} ({d})")).collect();
    let mut all: Vec<Value> = match json!([
        { "name": "project_summary", "description": "The open project: its name and file, whether it has unsaved changes, and every table (id, name, kind, rows, data sets), graph (id, name, its table), analysis (id, name, kind, its table) and layout (id, name). Read this first: ids identify items in every other tool.", "inputSchema": none() },
        { "name": "get_table", "description": "A data table's values: its columns (grid column number, data set, replicate), row titles and cells, paged by rows. Grid column 0 is X (or the row's label column in column tables); data sets follow, one grid column per replicate (Mean, SD, N for summary entry). Empty cells are null; excluded cells are listed.", "inputSchema": obj(json!({ "table": id("table"), "offset": { "type": "integer", "description": "First row (0-based)" }, "limit": { "type": "integer", "description": "At most 1000 rows (default 200)" } }), &["table"]) },
        { "name": "list_operations", "description": "Every named operation the engine has, with an example, for apply_operation.", "inputSchema": none() },
        { "name": "new_table", "description": format!("Add a data table, with a graph of it (unless graph is false). kind: {}. groups sets how many data sets or groups; reps the replicates per data set (xy and grouped). data (optional) fills it like paste_rows from row 0, at grid column 0 (X) for xy, survival, matrix and sheet tables and at grid column 1 (the first data set) for the others, or at col (-1 = the row titles first): a first row of words becomes the column titles. Example, a grouped table with row titles: {{\"kind\": \"grouped\", \"reps\": 2, \"col\": -1, \"data\": [[\"\", \"Control\", \"\", \"Treated\", \"\"], [\"Day 1\", 1.2, 1.4, 2.0, 2.1], [\"Day 3\", 1.8, 1.7, 3.2, 3.0]]}}. Returns the new table's and graph's ids.", about.join(", ")),
            "inputSchema": obj(json!({ "kind": { "type": "string", "enum": kinds }, "name": { "type": "string" }, "groups": { "type": "integer" }, "reps": { "type": "integer" }, "data": rows(), "col": { "type": "integer" }, "graph": { "type": "boolean" } }), &["kind"]) },
        { "name": "set_cells", "description": "Type values into a table's cells: [{\"row\":0,\"col\":1,\"value\":\"2.5\"}]. col is the grid column from get_table (0 = X, -1 = the row title). Values as people type them (1.5, -2, 1e-3, 12%; dates in a date X column, YYYY-MM-DD); an empty value clears the cell. The table grows to fit. Cells that cannot take their text are skipped and counted.", "inputSchema": obj(json!({ "table": id("table"), "cells": { "type": "array", "items": { "type": "object", "properties": { "row": { "type": "integer" }, "col": { "type": "integer" }, "value": { "type": "string" } }, "required": ["row", "col", "value"] } } }), &["table", "cells"]) },
        { "name": "paste_rows", "description": "Paste rows of values into a table at a cell (default row 0, grid column 0), as from a spreadsheet: a first row of words at row 0 becomes the column titles, and the table grows (rows, and data sets like the last one) to fit.", "inputSchema": obj(json!({ "table": id("table"), "row": { "type": "integer" }, "col": { "type": "integer" }, "rows": rows() }), &["table", "rows"]) },
        { "name": "insert_rows", "description": "Insert empty rows into a table before row at (0-based; at = the row count adds them at the end).", "inputSchema": obj(json!({ "table": id("table"), "at": { "type": "integer" }, "count": { "type": "integer" } }), &["table", "at", "count"]) },
        { "name": "delete_rows", "description": "Delete count rows of a table from row at (0-based), with their values. Ask the user first.", "inputSchema": obj(json!({ "table": id("table"), "at": { "type": "integer" }, "count": { "type": "integer" } }), &["table", "at", "count"]) },
        { "name": "set_table_fields", "description": "Change a table's name, X and Y titles and units, or notes: {\"name\":\"Growth\",\"x_title\":\"Time\",\"x_units\":\"h\",\"y_title\":\"OD\",\"y_units\":\"\",\"notes\":\"…\"}. All or nothing.", "inputSchema": obj(json!({ "table": id("table"), "fields": { "type": "object" } }), &["table", "fields"]) },
        { "name": "rename_item", "description": "Rename a table, graph, analysis or layout (by id). A table's graphs and analyses that carry its name follow.", "inputSchema": obj(json!({ "id": id("item"), "name": { "type": "string" } }), &["id", "name"]) },
        { "name": "duplicate_item", "description": "Copy a table (with its graphs and analyses, or alone with only), a graph, an analysis or a layout. Returns the copy's id.", "inputSchema": obj(json!({ "id": id("item"), "only": { "type": "boolean" } }), &["id"]) },
        { "name": "delete_item", "description": "Delete a table (with its graphs and analyses), a graph, an analysis or a layout. Ask the user first.", "inputSchema": obj(json!({ "id": id("item") }), &["id"]) },
        { "name": "undo", "description": "Undo the last change to the project (the user's or the assistant's).", "inputSchema": none() },
        { "name": "redo", "description": "Redo the change undone last.", "inputSchema": none() },
        { "name": "apply_operation", "description": "Any other change, as one named operation (see list_operations), e.g. {\"Exclude\":{\"table\":3,\"cells\":[[0,1]],\"on\":true}}. A failed operation changes nothing.", "inputSchema": obj(json!({ "operation": { "type": "object" } }), &["operation"]) },
        // 0.4.45: analyses and their results.
        { "name": "list_analysis_kinds", "description": "The analyses Datum Plot has: kind, name, the table kinds each works with, what it draws on graphs, its default options and what each option means. With table, only those that work with that table. Read this before add_analysis.", "inputSchema": obj(json!({ "table": id("table"), "kind": { "type": "string", "description": "Only this kind" } }), &[]) },
        { "name": "list_analyses", "description": "The project's analyses (or one table's): id, name, kind, table, data sets, every option and the graphs it is drawn on.", "inputSchema": obj(json!({ "table": id("table") }), &[]) },
        { "name": "add_analysis", "description": "Analyse a table: kind from list_analysis_kinds, data_sets (numbers from 0 or titles; empty = every data set with values; a t-test takes two), options by name (the rest keep their defaults). Curves and significance brackets are drawn on the table's graphs (graph: only that one; on_graphs false: none). The result stays linked to the table. Returns the analysis id: read the numbers with get_results.", "inputSchema": obj(json!({ "table": id("table"), "kind": { "type": "string" }, "data_sets": sets(), "options": { "type": "object" }, "name": { "type": "string" }, "graph": id("graph"), "on_graphs": { "type": "boolean" } }), &["table", "kind"]) },
        { "name": "set_analysis", "description": "Change an analysis: options by name (merged into its options; unknown names are refused with the list of known ones), data_sets, or name. One Undo step.", "inputSchema": obj(json!({ "analysis": id("analysis"), "options": { "type": "object" }, "data_sets": sets(), "name": { "type": "string" } }), &["analysis"]) },
        { "name": "get_results", "description": "An analysis's results, worked out by the engine as the Results tab shows them: the answer in words, every results table (rows paged by max_rows, default 60; `values` holds each cell's full-precision number, null where a cell is not one number: use them for calculations, the rows' text is rounded to about 5 digits), the checks (assumptions, warnings) and the methods text for a paper.", "inputSchema": obj(json!({ "analysis": id("analysis"), "max_rows": { "type": "integer" } }), &["analysis"]) },
        { "name": "list_fit_models", "description": "The curve-fitting model library for the fit analysis: [model id, name, equation, what it is for].", "inputSchema": none() },
        { "name": "set_formula", "description": "A data set's column formula (Data › Column Formula), worked out for every row and kept up to date when the table changes: e.g. \"A * 2\", \"log10(B)\", \"(A + B) / 2\" (data sets by letter, X, and numpy functions). An empty formula removes it (the values stay). The data set must hold one value per row.", "inputSchema": obj(json!({ "table": id("table"), "data_set": { "type": "integer", "description": "The data set (0 = A)" }, "formula": { "type": "string" } }), &["table", "data_set", "formula"]) },
        // 0.4.46: graphs.
        { "name": "get_graph", "description": "A graph: its table, the analyses drawn on it, and every setting (as Format Graph has them). With help true, also what each setting means and its allowed values (read once before set_graph).", "inputSchema": obj(json!({ "graph": id("graph"), "help": { "type": "boolean" } }), &["graph"]) },
        { "name": "add_graph", "description": "Add another graph of a table, with settings by name (the rest as a new graph of that kind) and an optional name. Returns the graph id.", "inputSchema": obj(json!({ "table": id("table"), "settings": { "type": "object" }, "name": { "type": "string" } }), &["table"]) },
        { "name": "set_graph", "description": "Change a graph's settings by name, as Format Graph does: only what you give changes, e.g. {\"column\":\"bars\",\"error\":\"sem\",\"width\":85,\"fontSize\":8,\"y\":{\"title\":\"Weight (g)\",\"min\":0},\"legend\":{\"loc\":\"upper left\"},\"sets\":[{},{\"color\":\"#d55e00\"}]}. Names and values are checked (get_graph with help true lists them); one Undo step. Fitted curves and brackets come from analyses (add_analysis).", "inputSchema": obj(json!({ "graph": id("graph"), "settings": { "type": "object" }, "name": { "type": "string" } }), &["graph", "settings"]) },
        { "name": "see_graph", "description": "The graph as the engine draws it, as a PNG picture: look at it to check your work (labels, overlaps, colours, brackets).", "inputSchema": obj(json!({ "graph": id("graph"), "dpi": { "type": "integer", "description": "50–300 (default 150)" } }), &["graph"]) },
        { "name": "export_graph", "description": "Save a graph as a picture file (a full path ending .png, .tif, .svg, .pdf or .eps) at a resolution (dpi, default 300; journals often ask 600 for line art). Only to a place the user gives; an existing file is replaced only with overwrite true, after asking the user.", "inputSchema": obj(json!({ "graph": id("graph"), "path": { "type": "string" }, "dpi": { "type": "integer" }, "transparent": { "type": "boolean" }, "overwrite": { "type": "boolean" } }), &["graph", "path"]) },
        // The window's own tools (what it shows, the project's file).
        { "name": "get_view", "description": "What the window shows: the open item (a table, graph, analysis or layout) and the ribbon tab.", "inputSchema": none() },
        { "name": "show_item", "description": "Show a table, graph, analysis's results or layout (by id) in the window.", "inputSchema": obj(json!({ "id": id("item") }), &["id"]) },
        { "name": "save_project", "description": "Save the project to its .dplot file. Only when the user asks; a project never saved needs save_project_as.", "inputSchema": none() },
        { "name": "save_project_as", "description": "Save the project as a new .dplot file (a full path). Only when the user asks; an existing file is replaced only with overwrite true, after asking the user.", "inputSchema": obj(json!({ "path": { "type": "string" }, "overwrite": { "type": "boolean" } }), &["path"]) },
    ]) { Value::Array(v) => v, _ => vec![] };
    if let Value::Array(v) = json!([
        // 0.4.47: every other command: templates, layouts, files.
        { "name": "list_templates", "description": "The ready-made projects for new_project (id, group, name, what it holds).", "inputSchema": none() },
        { "name": "apply_template", "description": "Analysis Template: give other tables the same analyses (same options, each linked to its own data) as one table, and their graphs that table's graph look (copy_look, default true). One Undo step. With import_files (separate true) this is Batch Process.", "inputSchema": obj(json!({ "from_table": id("table"), "to_tables": { "type": "array", "items": { "type": "integer" } }, "copy_look": { "type": "boolean" } }), &["from_table", "to_tables"]) },
        { "name": "add_layout", "description": "A page layout of graphs (for a figure with panels A, B, C…), arranged in a grid of columns (default 2 when there are several). width and height in mm (default 174 × 130 for several graphs, 85 × 70 for one); letters A, a, (a) or none. Returns the layout id.", "inputSchema": obj(json!({ "graphs": { "type": "array", "items": { "type": "integer" } }, "name": { "type": "string" }, "columns": { "type": "integer" }, "width": { "type": "number" }, "height": { "type": "number" }, "letters": { "type": "string" } }), &["graphs"]) },
        { "name": "get_layout", "description": "A page layout: its page size, letters and fonts, and its items (graphs and text, placed in mm from the top left).", "inputSchema": obj(json!({ "layout": id("layout") }), &["layout"]) },
        { "name": "set_layout", "description": "Change a layout: settings by name (name, width, height, letters, letterSize, font, fontSize, align), items (the whole list: {kind: graph or text, graph, x, y, w, h, text, size, bold, inset, hideX}), then columns (arrange the graphs in a grid) or stack true (one column sharing the X axis). One Undo step.", "inputSchema": obj(json!({ "layout": id("layout"), "settings": { "type": "object" }, "items": { "type": "array", "items": { "type": "object" } }, "columns": { "type": "integer" }, "stack": { "type": "boolean" } }), &["layout"]) },
        { "name": "see_layout", "description": "The layout as a PNG picture, to check it.", "inputSchema": obj(json!({ "layout": id("layout"), "dpi": { "type": "integer", "description": "50–300 (default 100)" } }), &["layout"]) },
        { "name": "export_layout", "description": "Save a layout at its real size as a file (a full path ending .pdf, .svg, .eps, .png or .tif; dpi default 300). Only where the user says; overwrite only after asking.", "inputSchema": obj(json!({ "layout": id("layout"), "path": { "type": "string" }, "dpi": { "type": "integer" }, "overwrite": { "type": "boolean" } }), &["layout", "path"]) },
        { "name": "results_to_table", "description": "Make a new data table (with its graph) from an analysis's results, as the Results tab's button does (Transform, Frequency distribution, Smooth and others that give values).", "inputSchema": obj(json!({ "analysis": id("analysis") }), &["analysis"]) },
        { "name": "import_file", "description": "Import a data file (a full path: .csv, .tsv, .txt, .dat, .prn, .xlsx, .xlsm, a .pzfx project, or an HDF5 or NetCDF file: .h5, .hdf5, .hdf, .he5, .nc, .nc4, .cdf) into a new table. HDF5/NetCDF: vars names the variables to load (default every 1-D one; the result lists them all with shape and units), x a variable's name (default the first coordinate; \"\" = the row number); units and attributes are kept. sheet: a workbook sheet's name or number; x: the column to use as X (default 0); header: the first row holds titles (default: when it is words); reps: replicate columns per data set (default 1); dates: \"\", date or datetime (the X column); plate: a plate reader's sheet as a grouped table. Returns the new table ids.", "inputSchema": obj(json!({ "path": { "type": "string" }, "name": { "type": "string" }, "sheet": { "type": ["string", "integer"] }, "x": { "type": ["integer", "string"] }, "vars": { "type": "array", "items": { "type": "string" } }, "header": { "type": "boolean" }, "reps": { "type": "integer" }, "dates": { "type": "string" }, "plate": { "type": "boolean" } }), &["path"]) },
        { "name": "import_files", "description": "Import Several Files (full paths): one run per file, joined in one table when they share X; with separate true one table per file (for Batch Process with apply_template).", "inputSchema": obj(json!({ "paths": { "type": "array", "items": { "type": "string" } }, "separate": { "type": "boolean" }, "x_name": { "type": "string", "description": "The X column's heading, found wherever it is in each file (0.5.3)" }, "sheets": { "type": "string", "enum": ["first", "all"], "description": "A workbook's first sheet with numbers, or every sheet as a run (0.5.3)" } }), &["paths"]) },
        { "name": "export_project", "description": "Export the whole project to a file by its extension: .xlsx or .ods (a workbook: every table and result), .pptx or .odp (slides, one graph each), .docx or .odt (a document: graphs, results, methods), .ipynb (a notebook that redoes the analyses in Python). Only where the user says; overwrite only after asking.", "inputSchema": obj(json!({ "path": { "type": "string" }, "overwrite": { "type": "boolean" } }), &["path"]) },
        { "name": "export_study", "description": "Export the project as a study bundle (.zip, 0.5.2): the project, each table's data (.csv), a manifest (the app's and libraries' versions, every analysis's settings and data sets, a checksum of every table and file), every result as shown (.json and one .csv) and every graph (.svg). Anyone can replay it to check that the results come from the data. Only where the user says; overwrite only after asking.", "inputSchema": obj(json!({ "path": { "type": "string" }, "overwrite": { "type": "boolean" } }), &["path"]) },
        { "name": "replay_study", "description": "Replay a study bundle (.zip made by Datum Plot): check its data against the checksums, run every analysis again and compare each value with the saved one. Returns agrees, a list of checks (true, false, or null for a note such as a library version that differs) and a summary. Reads the file only; the open project is not changed.", "inputSchema": obj(json!({ "path": { "type": "string" } }), &["path"]) },
        { "name": "export_all_graphs", "description": "Save every graph of the project into a folder (a full path the user gives) as png, tif, svg, pdf or eps, named after the graphs.", "inputSchema": obj(json!({ "folder": { "type": "string" }, "format": { "type": "string" }, "dpi": { "type": "integer" }, "overwrite": { "type": "boolean" } }), &["folder", "format"]) },
        { "name": "new_project", "description": "Start a new project in the window: blank (an XY table and graph), or template: an id from list_templates. The open project is replaced, so if it has unsaved changes this is refused unless discard is true: ask the user first (or save it).", "inputSchema": obj(json!({ "template": { "type": "string" }, "discard": { "type": "boolean" } }), &[]) },
        { "name": "open_project", "description": "Open a .dplot project (a full path) in the window, replacing the open one; refused when that has unsaved changes unless discard is true (ask the user first).", "inputSchema": obj(json!({ "path": { "type": "string" }, "discard": { "type": "boolean" } }), &["path"]) },
    ]) { all.extend(v) }
    // How the assistant may treat each tool: reading only, or changing something it cannot easily get back.
    for t in &mut all {
        let n = t["name"].as_str().unwrap_or("").to_string();
        t["annotations"] = json!({ "readOnlyHint": !changes(&n) && !WRITES.contains(&n.as_str()) && n != "show_item",
            "destructiveHint": n.starts_with("delete_") || matches!(n.as_str(), "apply_operation" | "save_project_as" | "export_graph" | "export_layout" | "export_project" | "export_all_graphs" | "export_study" | "new_project" | "open_project"), "openWorldHint": false });
    }
    Value::Array(all)
}

/// The tools the window runs itself (what it shows, files, the Python engine); `call` does not know them.
pub const WINDOW_TOOLS: [&str; 20] = ["get_view", "show_item", "save_project", "save_project_as", "get_results", "list_fit_models", "set_formula", "see_graph", "export_graph",
    "see_layout", "export_layout", "results_to_table", "import_file", "import_files", "export_project", "export_all_graphs", "new_project", "open_project",
    "export_study", "replay_study"];
/// Window tools that write a file.
pub const WRITES: [&str; 7] = ["save_project", "save_project_as", "export_graph", "export_layout", "export_project", "export_all_graphs", "export_study"];

/// Does a tool change the project?
pub fn changes(name: &str) -> bool {
    matches!(name, "new_table" | "set_cells" | "paste_rows" | "insert_rows" | "delete_rows" | "set_table_fields" | "rename_item" | "duplicate_item" | "delete_item" | "undo" | "redo" | "apply_operation" | "add_analysis" | "set_analysis" | "set_formula" | "add_graph" | "set_graph"
        | "apply_template" | "add_layout" | "set_layout" | "results_to_table" | "import_file" | "import_files" | "new_project" | "open_project")
}

/// What the assistant is told when it connects.
pub const INSTRUCTIONS: &str = "You are connected to the Datum Plot window the user has open: a project of data tables, analyses (results), graphs and page layouts for scientific statistics and graphing. \
Read before you change: project_summary (ids identify tables, graphs, analyses and layouts), then get_table. Change only with the tools; each change is one Undo step the user sees at once. \
Cells are addressed by row (0-based) and grid column (0 = X, then each data set's replicate columns, -1 = the row title); values are text as people type them. \
Analyses: list_analysis_kinds (what suits a table, and the options), add_analysis, then get_results for the numbers; they update by themselves when the data change. Report P values and conclusions as get_results gives them, with its checks. \
Graphs: get_graph (help true once for the settings), set_graph, then see_graph to look at the result before you say it is done. \
Files: only paths the user gives, full paths; never replace a file or the open project without asking. \
Ask before deleting and before saving; never save unless asked. \
Work on Datum Plot only through these tools: do not control its window through the screen, and do not start or install another copy of Datum Plot (a second copy takes over the link). \
If a tool says the link is off, ask the user to turn the AI Link off and on in Datum Plot (Tools › AI Link), then try again.";

/// Ready-made requests the assistant can offer (MCP prompts): name, description, arguments.
pub fn prompts() -> Value {
    let arg = |n: &str, d: &str, req: bool| json!({ "name": n, "description": d, "required": req });
    json!([
        { "name": "enter_data", "description": "Put data you paste or describe into a new table of the right kind, with its graph.", "arguments": [arg("data", "The values, or what they are", true), arg("kind", "xy, column, grouped… (optional)", false)] },
        { "name": "describe_project", "description": "A short description of the open project: its tables, what they hold, and its graphs and analyses.", "arguments": [] },
        { "name": "analyse_table", "description": "Choose and run the analysis that suits a table and the question, then explain the results in plain words.", "arguments": [arg("table", "The table's name or id", true), arg("question", "What you want to know (optional)", false)] },
        { "name": "check_assumptions", "description": "Check whether an analysis's assumptions hold (normality, equal spread, outliers, sample size) and say what to change if not.", "arguments": [arg("analysis", "The analysis's name or id", true)] },
        { "name": "prepare_figure", "description": "Make a graph ready for a paper or slides: size, fonts, axis titles with units, colours, legend; look at it, then export it if you give a file.", "arguments": [arg("graph", "The graph's name or id", true), arg("target", "Where it goes, e.g. a single journal column, a slide (optional)", false), arg("file", "Where to save the picture (optional)", false)] },
        { "name": "check_table", "description": "Look over a table for mistakes (empty or odd values, titles, units) and propose fixes, without changing it.", "arguments": [arg("table", "The table's name or id", false)] },
    ])
}

/// The text of a prompt with its arguments filled in.
pub fn prompt(name: &str, a: &Value) -> Result<String, String> {
    let g = |k: &str| a[k].as_str().map(str::trim).filter(|x| !x.is_empty());
    Ok(match name {
        "enter_data" => format!("Put this data into Datum Plot: {}.{} Read project_summary first. Choose the table kind that suits the data (new_table lists them), make the table with its data (new_table with data), give it titles and units (set_table_fields), then get_table to check every value arrived, and tell me what you made.",
            g("data").ok_or("data is needed.")?, g("kind").map(|k| format!(" Use a {k} table.")).unwrap_or_default()),
        "describe_project" => "Describe the project open in Datum Plot: use project_summary and get_table on each table. Say what each table holds (kind, rows, data sets, titles and units), which graphs and analyses use it, and anything that looks unfinished. Change nothing.".into(),
        "check_table" => format!("Check {} in Datum Plot for mistakes: use project_summary and get_table. List empty or odd values (outliers, typos such as 1.2.3 or a wrong decimal place), missing titles or units, and data sets of different lengths, with the fix you propose. Change nothing until I agree.", g("table").map(|t| format!("the table {t}")).unwrap_or_else(|| "the tables".into())),
        "analyse_table" => format!("Analyse the table {} in Datum Plot{}. Read project_summary and get_table, then list_analysis_kinds with that table to see what suits it. Tell me which analysis you choose and why (and its main options), add it with add_analysis, read get_results, and explain the answer in plain words with the P values, effect sizes and the checks it reports.",
            g("table").ok_or("table is needed.")?, g("question").map(|q| format!(" to answer: {q}")).unwrap_or_default()),
        "check_assumptions" => format!("Check the assumptions of the analysis {} in Datum Plot: read list_analyses and get_results (its checks), and get_table for the data. Say for each assumption (normality, equal SDs, independence, outliers, enough values) whether it holds and how you know; if one fails, propose a better choice (for example Welch's correction or a nonparametric test). Change nothing until I agree.", g("analysis").ok_or("analysis is needed.")?),
        "prepare_figure" => format!("Make the graph {} in Datum Plot ready for {}. Use get_graph (help true) and see_graph first. Then with set_graph: the size for that use (a single journal column is about 85 mm wide, fonts 7–9 pt; a slide 240 × 135 mm, 18 pt), axis titles with units, a colour-blind safe palette (okabe), a legend that does not cover data, error bars that say what they are (SD, SEM or 95% CI: tell me which and why). Look again with see_graph and fix what overlaps. {}Tell me what you changed; each change can be undone.",
            g("graph").ok_or("graph is needed.")?, g("target").unwrap_or("a paper"), g("file").map(|f| format!("Then export it with export_graph to {f} at 600 dpi. ")).unwrap_or_default()),
        x => return Err(format!("No prompt called {x}.")),
    })
}

/// Every operation with an example (for list_operations).
fn operations() -> Value {
    json!([
        ["Cells", { "table": 1, "cells": [[0, 1, "2.5"]] }, "typed values: (row, grid column, text); column -1 is the row title"],
        ["Paste", { "table": 1, "row": 0, "col": 0, "rows": [["1", "2"]] }, "rows pasted at a cell"],
        ["Rows", { "table": 1, "at": 5, "count": 2 }, "inserts rows (count < 0 deletes)"],
        ["Exclude", { "table": 1, "cells": [[0, 1]], "on": true }, "leaves cells [row, grid column] out of graphs and analyses (on false includes them)"],
        ["TableSet", { "table": 1, "field": "xTitle", "value": "Time" }, "name, xTitle, xUnits, yTitle, yUnits or notes"],
        ["SetDef", { "table": 1, "k": null, "set": { "title": "Data set C", "entry": "rep", "reps": 3 } }, "adds (k null), replaces or (set null) removes a data set; entry rep, msn (mean, SD, N) or mesn (mean, SEM, N)"],
        ["Sort", { "table": 1, "col": 0, "desc": false }, "sorts the rows by a grid column"],
        ["Overlay", { "graph": 2, "analysis": 5, "on": false }, "shows or hides an analysis's curves or brackets on a graph"],
        ["XFormat", { "table": 1, "format": "date", "display": "iso" }, "the X column as numbers (\"\"), date or datetime"],
        ["Style", { "table": 1, "cells": [["0:1", "b"]] }, "text formatting of cells (\"row:col\" → style; empty clears)"],
        ["Rename", { "id": 2, "name": "Growth" }, "renames an item"],
        ["Duplicate", { "id": 2, "only": false }, "copies an item"],
        ["Delete", { "id": 2 }, "deletes an item"],
        ["Info", { "info": { "title": "", "experiment": "", "researcher": "", "organisation": "", "date": "", "notes": "" } }, "the project's Info page"],
        ["ProjectName", { "name": "Assay 3" }, "the project's name"],
        ["Batch", [{ "Rename": { "id": 2, "name": "A" } }, { "Rename": { "id": 3, "name": "B" } }], "several operations as one step"],
        ["GraphSet", { "graph": 2, "settings": {} }, "a graph's whole settings (set_graph changes them by name, checked, and is easier)"],
        ["AddGraph", { "table": 1, "settings": null }, "a new graph of a table (add_graph does this by name, checked)"],
    ])
}

fn s(a: &Value, k: &str) -> Option<String> { a[k].as_str().map(|x| x.trim().to_string()) }
fn n(a: &Value, k: &str) -> Option<i64> { a[k].as_i64().or_else(|| a[k].as_f64().filter(|v| v.fract() == 0.0).map(|v| v as i64)) }
fn id_of(a: &Value, k: &str) -> Result<u32, String> { n(a, k).filter(|v| *v > 0 && *v < u32::MAX as i64).map(|v| v as u32).ok_or_else(|| format!("{k} is needed (an id from project_summary).")) }
fn table_of(doc: &Doc, a: &Value) -> Result<u32, String> {
    let t = id_of(a, "table")?;
    doc.p.table(t).map(|_| t).ok_or_else(|| format!("No table with id {t}; see project_summary."))
}
/// Rows of text from JSON (numbers are taken as they are written).
fn text_rows(v: &Value) -> Result<Vec<Vec<String>>, String> {
    v.as_array().ok_or("rows is a list of rows, each a list of cells.")?.iter()
        .map(|r| r.as_array().map(|c| c.iter().map(|x| match x { Value::String(t) => t.clone(), Value::Null => String::new(), o => o.to_string() }).collect()).ok_or_else(|| "Each row is a list of cells.".to_string()))
        .collect()
}

/// A date (days since 1970-01-01) as YYYY-MM-DD (H. Hinnant's algorithm), with the time when it has one.
fn civil(v: f64) -> String {
    let z = v.floor() as i64 + 719468;
    let era = z.div_euclid(146097);
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let (d, m) = (doy - (153 * mp + 2) / 5 + 1, if mp < 10 { mp + 3 } else { mp - 9 });
    let y = yoe + era * 400 + i64::from(m <= 2);
    let mins = ((v - v.floor()) * 1440.0).round() as i64;
    if mins == 0 { format!("{y:04}-{m:02}-{d:02}") } else { format!("{y:04}-{m:02}-{d:02} {:02}:{:02}", mins / 60 % 24, mins % 60) }
}

fn summary(doc: &Doc) -> Value {
    let p = &doc.p;
    let tname = |id: u32| p.table(id).map(|t| t.name.clone());
    json!({ "name": p.name, "file": doc.path.as_ref().map(|f| f.display().to_string()), "unsaved": doc.dirty, "info": p.info,
        "tables": p.tables.iter().map(|t| json!({ "id": t.id, "name": t.name, "kind": t.kind, "rows": t.rows, "data_sets": t.sets.iter().map(|s| &s.title).collect::<Vec<_>>(),
            "x_title": t.x_title, "y_title": t.y_title, "x_dates": !t.x_format.is_empty() })).collect::<Vec<_>>(),
        "graphs": p.graphs.iter().map(|g| json!({ "id": g.id, "name": g.name, "table": g.table, "table_name": tname(g.table) })).collect::<Vec<_>>(),
        "analyses": p.analyses.iter().map(|x| json!({ "id": x.id, "name": x.name, "kind": x.kind, "table": x.table, "table_name": tname(x.table), "data_sets": x.sets })).collect::<Vec<_>>(),
        "layouts": p.layouts.iter().map(|l| json!({ "id": l.id, "name": l.name, "graphs": l.items.iter().filter(|i| i.graph > 0).map(|i| i.graph).collect::<Vec<_>>() })).collect::<Vec<_>>() })
}

fn get_table(doc: &Doc, a: &Value) -> Result<Value, String> {
    let t = doc.p.table(table_of(doc, a)?).ok_or("No such table.")?;
    let from = n(a, "offset").unwrap_or(0).clamp(0, t.rows as i64) as usize;
    let to = (from + n(a, "limit").unwrap_or(200).clamp(1, 1000) as usize).min(t.rows);
    let dates = !t.x_format.is_empty();
    let mut cols = vec![json!({ "col": 0, "title": if t.kind == "xy" || t.kind == "survival" || t.kind == "matrix" || dates { if t.x_title.is_empty() { "X" } else { &t.x_title } } else { "X (unused)" } })];
    for (k, (c0, w)) in t.spans().into_iter().enumerate() {
        let st = &t.sets[k];
        let subs: Vec<String> = match st.entry { Entry::MeanSdN => vec!["Mean".into(), "SD".into(), "N".into()], Entry::MeanSemN => vec!["Mean".into(), "SEM".into(), "N".into()], Entry::Replicates => (1..=w).map(|r| format!("Y{r}")).collect() };
        for (j, sub) in subs.into_iter().enumerate().take(w) {
            cols.push(json!({ "col": c0 + j, "data_set": k, "title": st.title, "sub": sub, "role": st.role, "formula": (!st.formula.is_empty()).then_some(&st.formula) }));
        }
    }
    let cell = |r: usize, c: usize| match t.get(r, c) { Some(v) if c == 0 && dates => json!(civil(v)), Some(v) => json!(v), None => Value::Null };
    let cells: Vec<Value> = (from..to).map(|r| Value::Array((0..t.width()).map(|c| cell(r, c)).collect())).collect();
    let titles = t.row_titles[from..to].iter().any(|x| !x.is_empty()).then(|| &t.row_titles[from..to]);
    Ok(json!({ "id": t.id, "name": t.name, "kind": t.kind, "x_title": t.x_title, "x_units": t.x_units, "y_title": t.y_title, "y_units": t.y_units, "notes": t.notes,
        "x_dates": dates, "rows": t.rows, "offset": from, "columns": cols, "row_titles": titles, "cells": cells,
        "excluded": t.excluded.iter().filter(|[r, _]| (from..to).contains(r)).collect::<Vec<_>>(), "more_rows": t.rows - to }))
}

/// The ids in `after` not in `before`.
fn added(before: &Project, after: &Project) -> Vec<u32> {
    let ids = |p: &Project| p.tables.iter().map(|t| t.id).chain(p.graphs.iter().map(|g| g.id)).chain(p.analyses.iter().map(|x| x.id)).chain(p.layouts.iter().map(|l| l.id)).collect::<Vec<_>>();
    let old = ids(before);
    ids(after).into_iter().filter(|i| !old.contains(i)).collect()
}

fn new_table(doc: &mut Doc, new: &New, a: &Value) -> Result<Value, String> {
    let kind = s(a, "kind").unwrap_or_default();
    if !KINDS.iter().any(|k| k.0 == kind) { return Err(format!("kind is one of: {}.", KINDS.map(|k| k.0).join(", "))) }
    let mut t = blank(&kind, new.xy.clone(), n(a, "groups").map(|g| g.clamp(1, 100) as usize));
    if let Some(r) = n(a, "reps").filter(|_| matches!(kind.as_str(), "xy" | "grouped")) {
        for st in &mut t.sets { st.reps = r.clamp(1, 50) as usize; }
    }
    t.name = s(a, "name").unwrap_or_default();
    t.normalize();
    // The data goes in before the table is added, so the table and its values are one Undo step.
    if !a["data"].is_null() {
        let mut tmp = Project::new("");
        let id = tmp.add_table(t, None);
        let uses_x = matches!(kind.as_str(), "xy" | "survival" | "matrix" | "sheet");
        let col = n(a, "col").unwrap_or(if uses_x { 0 } else { 1 }).max(-1);
        let mut rows = text_rows(&a["data"])?;
        if col == -1 && !uses_x {  // 0.6.20 (#143): the row titles, then the data sets; the X column these tables hide stays empty
            for r in &mut rows { if !r.is_empty() { r.insert(1, String::new()) } }
        }
        exec(&mut tmp, Op::Paste { table: id, row: 0, col, rows })?;
        t = tmp.tables.remove(0);
    }
    let graph = (a["graph"].as_bool() != Some(false)).then(|| Box::new(graph_for(&kind, new.graph.clone())));
    let before = doc.p.clone();
    doc.apply(Op::NewTable { table: Box::new(t), graph })?;
    let ids = added(&before, &doc.p);
    let t = doc.p.tables.iter().find(|t| ids.contains(&t.id)).ok_or("The table was not added.")?;
    Ok(json!({ "table": t.id, "name": t.name, "rows": t.rows, "data_sets": t.sets.iter().map(|s| &s.title).collect::<Vec<_>>(), "graph": doc.p.graphs.iter().find(|g| ids.contains(&g.id)).map(|g| g.id) }))
}

/// 0.4.45: the analyses (one catalogue with the window's Analyze dialogs).
pub fn catalogue() -> &'static serde_json::Map<String, Value> {
    static C: std::sync::OnceLock<serde_json::Map<String, Value>> = std::sync::OnceLock::new();
    C.get_or_init(|| serde_json::from_str(include_str!("analyses.json")).expect("analyses.json"))
}

/// Does an analysis of `kind` draw on the graphs of table `t` (curves, or brackets on column graphs)?
pub fn draws(kind: &str, t: &Table) -> bool {
    match &catalogue().get(kind).map(|c| c["draws"].clone()) {
        Some(Value::String(_)) => t.kind == if kind == "twoway" { "grouped" } else { "column" },
        Some(Value::Bool(true)) => matches!(t.kind.as_str(), "xy" | "multi" | "sheet" | "matrix"),
        _ => false,
    }
}

fn fits(c: &Value, t: &Table) -> bool { c["tables"].as_array().is_none_or(|l| l.iter().any(|k| k == t.kind.as_str())) }

fn kinds_list(doc: &Doc, a: &Value) -> Result<Value, String> {
    let t = if a["table"].is_null() { None } else { Some(doc.p.table(table_of(doc, a)?).ok_or("No such table.")?) };
    let only = s(a, "kind").filter(|k| !k.is_empty());
    if let Some(k) = &only { if !catalogue().contains_key(k) { return Err(format!("No analysis kind {k}; kinds: {}.", catalogue().keys().cloned().collect::<Vec<_>>().join(", "))) } }
    Ok(Value::Array(catalogue().iter().filter(|(k, c)| only.as_ref().is_none_or(|o| o == *k) && t.is_none_or(|t| fits(c, t)))
        .map(|(k, c)| json!({ "kind": k, "name": c["name"], "tables": c["tables"], "draws": match &c["draws"] { Value::String(_) => json!("brackets"), d => json!(if d == true { "curves" } else { "nothing" }) },
            "options": c["options"], "more_options": c.get("more"), "choices": c["choices"] })).collect()))
}

/// Data sets by number or title; None when not given.
fn sets_of(t: &Table, v: &Value) -> Result<Option<Vec<usize>>, String> {
    let Some(list) = v.as_array() else { return Ok(None) };
    let mut out = list.iter().map(|x| match x {
        Value::String(n) => t.sets.iter().position(|st| st.title.trim().eq_ignore_ascii_case(n.trim())).ok_or_else(|| format!("No data set called {n} in {}.", t.name)),
        _ => x.as_u64().map(|k| k as usize).filter(|k| *k < t.sets.len()).ok_or_else(|| format!("{x} is not a data set of {} (0 to {}).", t.name, t.sets.len().saturating_sub(1))),
    }).collect::<Result<Vec<_>, _>>()?;
    out.sort_unstable();
    out.dedup();
    Ok(Some(if out.len() == t.sets.len() { vec![] } else { out }))
}

/// Options by name merged into `base`; names the kind does not have are refused.
fn merge_options(kind: &str, base: &Value, given: &Value) -> Result<Value, String> {
    let c = &catalogue()[kind];
    let mut o = c["options"].as_object().cloned().unwrap_or_default();
    if let Some(b) = base.as_object() { o.extend(b.clone()) }
    if given.is_null() { return Ok(Value::Object(o)) }
    let g = given.as_object().ok_or("options is an object of option names and values.")?;
    let known: Vec<&str> = c["options"].as_object().map(|m| m.keys().map(String::as_str).collect::<Vec<_>>()).unwrap_or_default().into_iter()
        .chain(c["more"].as_array().map(|m| m.iter().filter_map(Value::as_str).collect::<Vec<_>>()).unwrap_or_default()).collect();
    for (k, v) in g {
        if !known.contains(&k.as_str()) { return Err(format!("{} has no option {k}; its options: {}.", c["name"].as_str().unwrap_or(kind), if known.is_empty() { "none".into() } else { known.join(", ") })) }
        o.insert(k.clone(), v.clone());
    }
    Ok(Value::Object(o))
}

fn analysis_json(p: &Project, x: &Analysis) -> Value {
    let t = p.table(x.table);
    let all = x.sets.is_empty();
    json!({ "id": x.id, "name": x.name, "kind": x.kind, "kind_name": catalogue().get(&x.kind).map(|c| c["name"].clone()), "table": x.table, "table_name": t.map(|t| &t.name),
        "data_sets": t.map(|t| t.sets.iter().enumerate().filter(|(k, _)| all || x.sets.contains(k)).map(|(k, s)| json!([k, s.title])).collect::<Vec<_>>()),
        "options": x.options, "drawn_on": p.graphs.iter().filter(|g| g.settings.overlays.contains(&x.id)).map(|g| g.id).collect::<Vec<_>>() })
}

fn add_analysis(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let table = table_of(doc, a)?;
    let kind = s(a, "kind").unwrap_or_default();
    let c = catalogue().get(&kind).ok_or_else(|| format!("No analysis kind {kind:?}: see list_analysis_kinds."))?;
    let t = doc.p.table(table).ok_or("No such table.")?;
    if !fits(c, t) { return Err(format!("{} works with {} tables; {} is a {} table. See list_analysis_kinds with this table.", c["name"].as_str().unwrap_or(&kind), c["tables"].as_array().map(|l| l.iter().filter_map(Value::as_str).collect::<Vec<_>>().join(", ")).unwrap_or_default(), t.name, t.kind)) }
    let options = merge_options(&kind, &Value::Null, &a["options"])?;
    let filled: Vec<usize> = t.spans().iter().enumerate().filter(|(_, (c0, w))| (*c0..c0 + w).any(|c| (0..t.rows).any(|r| t.get(r, c).is_some()))).map(|(k, _)| k).collect();
    let sets = match sets_of(t, &a["data_sets"])? {
        Some(s) => s,
        None if kind == "ttest" && options["test"] != "one" && filled.len() > 2 => filled[..2].to_vec(),
        None if filled.is_empty() || filled.len() == t.sets.len() => vec![],
        None => filled,
    };
    if kind == "ttest" && options["test"] != "one" && (if sets.is_empty() { t.sets.len() } else { sets.len() }) != 2 { return Err("A t-test compares two data sets: give data_sets with two (one-way ANOVA compares three or more).".into()) }
    let name = s(a, "name").filter(|n| !n.is_empty()).unwrap_or_else(|| format!("{} · {}", c["name"].as_str().unwrap_or(&kind), t.name));
    let graph = if a["graph"].is_null() { None } else { Some(id_of(a, "graph")?) };
    if let Some(g) = graph { if doc.p.graph(g).is_none_or(|g| g.table != table) { return Err(format!("Graph {g} is not a graph of {}.", t.name)) } }
    let overlay = a["on_graphs"].as_bool() != Some(false) && draws(&kind, t);
    let before = doc.p.clone();
    doc.apply(Op::AddAnalysis { analysis: Box::new(Analysis { id: 0, table, name, kind, sets, options }), overlay, graph })?;
    let id = *added(&before, &doc.p).first().ok_or("The analysis was not added.")?;
    let x = doc.p.analysis(id).ok_or("The analysis was not added.")?;
    Ok(json!({ "analysis": analysis_json(&doc.p, x), "next": "get_results with this analysis id" }))
}

fn set_analysis(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let id = id_of(a, "analysis")?;
    let mut x = doc.p.analysis(id).cloned().ok_or_else(|| format!("No analysis with id {id}; see list_analyses."))?;
    let t = doc.p.table(x.table).ok_or("The analysis's table no longer exists.")?;
    if !catalogue().contains_key(&x.kind) { return Err(format!("{} cannot be changed here.", x.name)) }
    x.options = merge_options(&x.kind, &x.options, &a["options"])?;
    if let Some(sets) = sets_of(t, &a["data_sets"])? { x.sets = sets }
    if let Some(n) = s(a, "name") { if n.is_empty() { return Err("An analysis's name cannot be empty.".into()) } x.name = n }
    doc.apply(Op::SetAnalysis { analysis: Box::new(x) })?;
    Ok(json!({ "analysis": analysis_json(&doc.p, doc.p.analysis(id).ok_or("No such analysis.")?) }))
}

/// 0.4.46: what each graph setting means and its allowed values (`graph_settings.json`).
fn gdoc() -> &'static Value {
    static G: std::sync::OnceLock<Value> = std::sync::OnceLock::new();
    G.get_or_init(|| serde_json::from_str(include_str!("graph_settings.json")).expect("graph_settings.json"))
}

/// Settings the graph's analyses and file versions own, not set by name.
const HIDDEN: [&str; 4] = ["overlays", "colors2", "colors3", "colors4"];

fn settings_help() -> Value {
    let d = gdoc();
    let mut out = serde_json::Map::new();
    for (k, v) in d["help"].as_object().into_iter().flatten() {
        let vals = d["enums"][k].as_array().map(|l| format!(" One of: {}.", l.iter().map(|x| format!("{x}")).collect::<Vec<_>>().join(", "))).unwrap_or_default();
        out.insert(k.clone(), json!(format!("{}{vals}", v.as_str().unwrap_or(""))));
    }
    out.insert("column".into(), json!(column_help()));
    out.insert("palette names".into(), d["palettes"].clone());
    Value::Object(out)
}

/// font_size → fontSize (the settings' own names are accepted too).
fn camel(k: &str) -> String {
    let mut out = String::new();
    let mut up = false;
    for ch in k.chars() {
        if ch == '_' { up = true } else if up { out.extend(ch.to_uppercase()); up = false } else { out.push(ch) }
    }
    out
}

/// Merges settings by name into `cur` (objects key by key; `sets` by data set number); unknown names are refused.
fn merge(cur: &mut Value, given: &Value, path: &str) -> Result<(), String> {
    let (Some(c), Some(g)) = (cur.as_object_mut(), given.as_object()) else { return Err(format!("{} is an object of settings.", if path.is_empty() { "settings" } else { path })) };
    for (k, v) in g {
        let k = camel(k);
        let p = if path.is_empty() { k.clone() } else { format!("{path}.{k}") };
        if path.is_empty() && HIDDEN.contains(&k.as_str()) { return Err(format!("{k} is not set by name: analyses are drawn on a graph with add_analysis (graph) or apply_operation Overlay.")) }
        let slot = c.get_mut(&k).ok_or_else(|| format!("No setting {p}; get_graph with help true (or get_layout) lists them."))?;
        if p == "sets" {
            let list = v.as_array().ok_or("sets is a list, one entry per data set: [{}, {\"color\": \"#d55e00\"}].")?;
            let have = slot.as_array_mut().ok_or("sets")?;
            for (i, sv) in list.iter().enumerate() {
                while have.len() <= i { have.push(serde_json::to_value(SetStyle::default()).map_err(|e| e.to_string())?) }
                if !sv.is_null() { merge(&mut have[i], sv, "sets")? }
            }
        } else if slot.is_object() && v.is_object() && p != "bracketOpts" {
            merge(slot, v, &p)?;
        } else {
            *slot = v.clone();
        }
    }
    Ok(())
}

/// The graph types of each table kind (`column`): those the ribbon and Format Graph offer (0.6.20, #143: a test keeps
/// them the same as the window's lists).
fn types_for(kind: &str) -> &'static [&'static str] {
    match kind {
        "column" => &["scatter", "bars", "box", "violin", "mean", "paired", "estimation", "raincloud", "ridgeline", "kde", "venn", "taylor"],
        "grouped" | "contingency" => &["bars", "box", "violin", "stacked", "percent", "scatter", "lines", "heatmap", "radar", "bars3d"],
        "parts" => &["pie", "donut", "percent"],
        "xy" | "sheet" => &["scatter", "waterfall", "ribbon3d", "wall3d"],
        "multi" => &["scatter", "param3d", "taylor", "clustermap", "corrplot", "parallel", "windrose", "matrix", "marginal", "density2d", "ternary", "bubble", "scatter3d", "trisurf", "line3d", "vector"],
        "matrix" => &["contour", "heatmap", "surface", "wireframe", "bars3d", "waterfall3d"],
        _ => &[],
    }
}

/// The `column` help: each table kind's graph types, from `types_for`.
fn column_help() -> String {
    let kinds = [("column", "column tables"), ("grouped", "grouped and contingency"), ("parts", "parts of a whole"), ("xy", "xy and sheet"), ("multi", "many variables (multi)"), ("matrix", "matrix")];
    format!("The graph's type for its table kind. {}.", kinds.iter().map(|(k, n)| format!("{n}: {}", types_for(k).join(", "))).collect::<Vec<_>>().join(". "))
}

/// Settings by name on top of `base`, checked: names, allowed values, the graph type for the table, types.
fn graph_settings(base: &GraphSettings, given: &Value, kind: &str) -> Result<GraphSettings, String> {
    if given.is_null() { return Ok(base.clone()) }
    let b = serde_json::to_value(base).map_err(|e| e.to_string())?;
    let mut v = b.clone();
    merge(&mut v, given, "")?;
    // Only values that change are checked (a file may hold older values).
    let d = gdoc();
    let bad = |p: &str, x: &Value, ok: &[Value]| -> Result<(), String> {
        if ok.contains(x) { Ok(()) } else { Err(format!("{p} cannot be {x}; one of: {}.", ok.iter().map(|o| o.to_string()).collect::<Vec<_>>().join(", "))) }
    };
    for (p, ok) in d["enums"].as_object().into_iter().flatten() {
        let ok = ok.as_array().map(Vec::as_slice).unwrap_or_default();
        match p.split_once('.') {
            Some((list @ ("sets" | "notes"), f)) => for (i, x) in v[list].as_array().into_iter().flatten().enumerate() { if !x[f].is_null() && x[f] != b[list][i][f] { bad(p, &x[f], ok)? } },
            Some((a, f)) => if v[a][f] != b[a][f] { bad(p, &v[a][f], ok)? },
            None => if v[p.as_str()] != b[p.as_str()] { bad(p, &v[p.as_str()], ok)? },
        }
    }
    let types = types_for(kind);
    if given.get("column").is_some() && !types.is_empty() && !types.iter().any(|t| v["column"] == *t) {
        return Err(format!("A {kind} table's graph type (column) is one of: {}.", types.join(", ")));
    }
    let pal = v["palette"].as_str().unwrap_or("");
    let hex = |c: &str| c.len() == 7 && c.starts_with('#') && c[1..].chars().all(|h| h.is_ascii_hexdigit());
    if v["palette"] != b["palette"] && !(pal.is_empty() || d["palettes"].as_array().is_some_and(|l| l.iter().any(|x| x == pal)) || pal.split(',').all(|c| hex(c.trim()))) {
        return Err(format!("palette is a scheme ({}) or colours \"#1b9e77, #d95f02\".", d["palettes"].as_array().map(|l| l.iter().filter_map(Value::as_str).collect::<Vec<_>>().join(", ")).unwrap_or_default()));
    }
    serde_json::from_value(v).map_err(|e| format!("A graph setting has the wrong type of value ({e}); get_graph with help true lists them."))
}

fn graph_json(p: &Project, g: &Graph, help: bool) -> Value {
    let t = p.table(g.table);
    let mut set = serde_json::to_value(&g.settings).unwrap_or_default();
    if let Some(o) = set.as_object_mut() { for h in HIDDEN { o.remove(h); } }
    let mut v = json!({ "id": g.id, "name": g.name, "table": g.table, "table_name": t.map(|t| &t.name), "table_kind": t.map(|t| &t.kind),
        "data_sets": t.map(|t| t.sets.iter().map(|s| &s.title).collect::<Vec<_>>()), "graph_types": t.map(|t| types_for(&t.kind)),
        "analyses_drawn": g.settings.overlays.iter().filter_map(|o| p.analysis(*o)).map(|x| json!({ "id": x.id, "name": x.name, "kind": x.kind })).collect::<Vec<_>>(),
        "settings": set });
    if help { v["settings_help"] = settings_help() }
    v
}

/// 0.6.20 (#143): what a set_graph or add_graph call asked for, as stored: `changed` (each given setting by its path)
/// and `dropped` (those the graph keeps differently: cleared, clipped or replaced), so nothing is lost without a word.
fn outcome(given: &Value, now: &Value) -> (Value, Vec<Value>) {
    fn same(a: &Value, b: &Value) -> bool {
        match (a.as_f64(), b.as_f64()) { (Some(x), Some(y)) => (x - y).abs() <= 1e-9 * x.abs().max(1.0), _ => a == b }
    }
    fn walk(g: &Value, n: &Value, path: String, ch: &mut serde_json::Map<String, Value>, dr: &mut Vec<Value>) {
        match g {
            Value::Object(o) if path != "bracketOpts" => for (k, v) in o { let k = camel(k); walk(v, &n[k.as_str()], if path.is_empty() { k } else { format!("{path}.{k}") }, ch, dr) },
            Value::Array(l) if path == "sets" => for (i, v) in l.iter().enumerate() { if !v.is_null() { walk(v, &n[i], format!("sets.{i}"), ch, dr) } },
            _ => {
                ch.insert(path.clone(), n.clone());
                if !same(g, n) { dr.push(json!({ "setting": path, "value": g, "now": n, "reason": if n.is_null() || n == "" { "not a value this setting takes" } else { "kept within the setting's range or values" } })) }
            }
        }
    }
    let (mut ch, mut dr) = (serde_json::Map::new(), vec![]);
    walk(given, now, String::new(), &mut ch, &mut dr);
    (Value::Object(ch), dr)
}

fn graph_of(doc: &Doc, a: &Value) -> Result<u32, String> {
    let g = id_of(a, "graph")?;
    doc.p.graph(g).map(|_| g).ok_or_else(|| format!("No graph with id {g}; see project_summary."))
}

fn add_graph(doc: &mut Doc, new: &New, a: &Value) -> Result<Value, String> {
    let table = table_of(doc, a)?;
    let kind = doc.p.table(table).map(|t| t.kind.clone()).unwrap_or_default();
    let settings = graph_settings(&graph_for(&kind, new.graph.clone()), &a["settings"], &kind)?;
    let add = Op::AddGraph { table, settings: Some(Box::new(settings)) };
    let mut tmp = doc.p.clone();
    exec(&mut tmp, add.clone())?;
    let id = *added(&doc.p, &tmp).first().ok_or("The graph was not added.")?;
    let mut ops = vec![add];
    if let Some(n) = s(a, "name").filter(|n| !n.is_empty()) { ops.push(Op::Rename { id, name: n }) }
    doc.apply(Op::Batch(ops))?;
    let g = doc.p.graph(id).ok_or("The graph was not added.")?;
    let (changed, dropped) = outcome(&a["settings"], &serde_json::to_value(&g.settings).unwrap_or_default());
    Ok(json!({ "graph": id, "name": g.name, "table": g.table, "type": g.settings.column, "changed": changed, "dropped": dropped, "next": "see_graph to look at it; get_graph for every setting" }))
}

fn set_graph(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let id = graph_of(doc, a)?;
    let g = doc.p.graph(id).ok_or("No such graph.")?;
    let kind = doc.p.table(g.table).map(|t| t.kind.clone()).unwrap_or_default();
    let settings = graph_settings(&g.settings, &a["settings"], &kind)?;
    let mut ops = vec![Op::GraphSet { graph: id, settings: Box::new(settings) }];
    if let Some(n) = s(a, "name") { if n.is_empty() { return Err("A graph's name cannot be empty.".into()) } ops.push(Op::Rename { id, name: n }) }
    doc.apply(Op::Batch(ops))?;
    let g = doc.p.graph(id).ok_or("No such graph.")?;
    let (changed, dropped) = outcome(&a["settings"], &serde_json::to_value(&g.settings).unwrap_or_default());
    Ok(json!({ "graph": id, "name": g.name, "changed": changed, "dropped": dropped, "next": "see_graph to check it; get_graph for every setting" }))
}

/// 0.4.47: Layout › Arrange: the graphs in a grid of `cols` columns, text along the bottom (as the window does).
fn arrange(l: &mut Layout, cols: usize) {
    const GAP: f64 = 3.0;
    let n = l.items.iter().filter(|i| i.kind == "graph").count();
    if n == 0 { return }
    let cols = cols.clamp(1, n);
    let cap = if l.items.iter().any(|i| i.kind != "graph") { 12.0 } else { 0.0 };
    let rows = n.div_ceil(cols);
    let (w, h) = ((l.width - GAP * (cols - 1) as f64) / cols as f64, (l.height - cap - GAP * (rows - 1) as f64) / rows as f64);
    let (mut g, mut t) = (0, 0);
    for it in &mut l.items {
        if it.kind == "graph" {
            (it.x, it.y, it.w, it.h, it.inset, it.hide_x) = ((g % cols) as f64 * (w + GAP), (g / cols) as f64 * (h + GAP), w, h, false, false);
            g += 1;
        } else {
            (it.x, it.y, it.w, it.h) = (0.0, l.height - cap + t as f64 * 5.0, l.width, 10.0);
            t += 1;
        }
    }
}

/// One column with no gaps; only the bottom graph keeps its X axis title and numbers.
fn stack(l: &mut Layout) -> Result<(), String> {
    let n = l.items.iter().filter(|i| i.kind == "graph" && !i.inset).count();
    if n < 2 { return Err("Stacking needs two or more graphs.".into()) }
    let h = (l.height - if l.items.iter().any(|i| i.kind == "text") { 12.0 } else { 0.0 }) / n as f64;
    l.align = true;
    for (k, it) in l.items.iter_mut().filter(|i| i.kind == "graph" && !i.inset).enumerate() { (it.x, it.y, it.w, it.h, it.hide_x) = (0.0, k as f64 * h, l.width, h, k < n - 1) }
    Ok(())
}

fn check_layout(p: &Project, l: &Layout) -> Result<(), String> {
    if !(10.0..=2000.0).contains(&l.width) || !(10.0..=2000.0).contains(&l.height) { return Err("A layout's page is 10 to 2000 mm wide and high.".into()) }
    if !["A", "a", "(a)", "none"].contains(&l.letters.as_str()) { return Err("letters is A, a, (a) or none.".into()) }
    for it in &l.items {
        match it.kind.as_str() {
            "graph" => if p.graph(it.graph).is_none() { return Err(format!("No graph with id {}; see project_summary.", it.graph)) },
            "text" => {}
            k => return Err(format!("A layout item is a graph or text, not {k}.")),
        }
    }
    Ok(())
}

fn layout_of(doc: &Doc, a: &Value) -> Result<Layout, String> {
    let id = id_of(a, "layout")?;
    doc.p.layouts.iter().find(|l| l.id == id).cloned().ok_or_else(|| format!("No layout with id {id}; see project_summary."))
}

fn layout_json(p: &Project, l: &Layout) -> Value {
    json!({ "layout": l, "graph_names": l.items.iter().filter(|i| i.kind == "graph").map(|i| json!([i.graph, p.graph(i.graph).map(|g| &g.name)])).collect::<Vec<_>>() })
}

fn ids(v: &Value, what: &str) -> Result<Vec<u32>, String> {
    v.as_array().ok_or_else(|| format!("{what} is a list of ids."))?.iter().map(|x| x.as_u64().filter(|k| *k > 0 && *k < u32::MAX as u64).map(|k| k as u32).ok_or_else(|| format!("{what} holds ids from project_summary."))).collect()
}

fn add_layout(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let gs = ids(&a["graphs"], "graphs")?;
    let wide = gs.len() > 1;
    let num = |k: &str| a[k].as_f64();
    let mut l = Layout { id: 0, name: s(a, "name").unwrap_or_default(), width: num("width").unwrap_or(if wide { 174.0 } else { 85.0 }), height: num("height").unwrap_or(if gs.len() > 2 { 130.0 } else { 70.0 }),
        letters: s(a, "letters").unwrap_or_else(|| (if wide { "A" } else { "none" }).into()), items: gs.iter().map(|g| LayoutItem { graph: *g, ..LayoutItem::default() }).collect(), ..Layout::default() };
    arrange(&mut l, n(a, "columns").map(|c| c.clamp(1, 12) as usize).unwrap_or(if wide { 2 } else { 1 }));
    check_layout(&doc.p, &l)?;
    let before = doc.p.clone();
    doc.apply(Op::AddLayout { layout: Box::new(l) })?;
    let id = *added(&before, &doc.p).first().ok_or("The layout was not added.")?;
    let l = doc.p.layouts.iter().find(|l| l.id == id).ok_or("The layout was not added.")?;
    Ok(json!({ "layout": l.id, "name": l.name, "next": "see_layout to look at it" }))
}

fn set_layout(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let mut l = layout_of(doc, a)?;
    if !a["settings"].is_null() {
        let mut v = serde_json::to_value(&l).map_err(|e| e.to_string())?;
        let o = v.as_object_mut().ok_or("layout")?;
        let (id, items) = (o.remove("id"), o.remove("items"));
        merge(&mut v, &a["settings"], "")?;
        v["id"] = id.unwrap_or_default();
        v["items"] = items.unwrap_or_default();
        l = serde_json::from_value(v).map_err(|e| format!("A layout setting has the wrong type of value ({e})."))?;
    }
    if !a["items"].is_null() { l.items = serde_json::from_value(a["items"].clone()).map_err(|e| format!("items: {e}"))? }
    if let Some(c) = n(a, "columns") { arrange(&mut l, c.clamp(1, 12) as usize) }
    if a["stack"].as_bool() == Some(true) { stack(&mut l)? }
    check_layout(&doc.p, &l)?;
    let id = l.id;
    doc.apply(Op::LayoutSet { layout: Box::new(l) })?;
    Ok(layout_json(&doc.p, doc.p.layouts.iter().find(|l| l.id == id).ok_or("No such layout.")?))
}

/// Tools › Analysis Template: one table's analyses (and its graph's look) on other tables, one step.
fn apply_template(doc: &mut Doc, a: &Value) -> Result<Value, String> {
    let from = id_of(a, "from_table")?;
    let src = doc.p.table(from).ok_or_else(|| format!("No table with id {from}; see project_summary."))?;
    let to = ids(&a["to_tables"], "to_tables")?;
    let p = &doc.p;
    let as_: Vec<&Analysis> = p.analyses.iter().filter(|x| x.table == from).collect();
    if as_.is_empty() { return Err(format!("{} has no analyses to repeat: add them first (add_analysis).", src.name)) }
    let g0 = p.graphs.iter().find(|g| g.table == from);
    let mut ops = vec![];
    for t in &to {
        let tt = p.table(*t).ok_or_else(|| format!("No table with id {t}; see project_summary."))?;
        if *t == from { return Err("to_tables are other tables than from_table.".into()) }
        for x in &as_ {
            let name = format!("{} · {}", x.name.split(" · ").next().unwrap_or(&x.name), tt.name);
            ops.push(Op::AddAnalysis { analysis: Box::new(Analysis { id: 0, table: *t, name, ..(*x).clone() }), overlay: g0.is_some_and(|g| g.settings.overlays.contains(&x.id)), graph: None });
        }
    }
    let look: Vec<u32> = p.graphs.iter().filter(|g| to.contains(&g.table)).map(|g| g.id).collect();
    if let (Some(g), false, true) = (g0, look.is_empty(), a["copy_look"].as_bool() != Some(false)) { ops.push(Op::CopyLook { from: g.id, to: look }) }
    let before = doc.p.clone();
    doc.apply(Op::Batch(ops))?;
    Ok(json!({ "new_analyses": added(&before, &doc.p), "next": "get_results for each" }))
}

/// Runs a tool on the project. Window tools are answered by the window, never here.
pub fn call(doc: &mut Doc, new: &New, name: &str, a: &Value) -> Result<Value, String> {
    let a = if a.is_object() { a } else { &Value::Null };
    match name {
        "project_summary" => Ok(summary(doc)),
        "get_table" => get_table(doc, a),
        "list_operations" => Ok(operations()),
        "new_table" => new_table(doc, new, a),
        "list_analysis_kinds" => kinds_list(doc, a),
        "list_analyses" => {
            let t = if a["table"].is_null() { None } else { Some(table_of(doc, a)?) };
            Ok(Value::Array(doc.p.analyses.iter().filter(|x| t.is_none_or(|t| x.table == t)).map(|x| analysis_json(&doc.p, x)).collect()))
        }
        "add_analysis" => add_analysis(doc, a),
        "list_templates" => Ok(Value::Array(crate::templates::list().into_iter().map(|t| json!({ "id": t.id, "group": t.group, "name": t.name, "about": t.desc })).collect())),
        "apply_template" => apply_template(doc, a),
        "add_layout" => add_layout(doc, a),
        "get_layout" => { let l = layout_of(doc, a)?; Ok(layout_json(&doc.p, &l)) }
        "set_layout" => set_layout(doc, a),
        "get_graph" => { let g = graph_of(doc, a)?; Ok(graph_json(&doc.p, doc.p.graph(g).ok_or("No such graph.")?, a["help"].as_bool() == Some(true))) }
        "add_graph" => add_graph(doc, new, a),
        "set_graph" => set_graph(doc, a),
        "set_analysis" => set_analysis(doc, a),
        "set_cells" => {
            let table = table_of(doc, a)?;
            let list = a["cells"].as_array().ok_or("cells is a list of {row, col, value}.")?;
            let cells = list.iter().map(|c| match (n(c, "row"), n(c, "col")) {
                (Some(r), Some(k)) if r >= 0 && k >= -1 => Ok((r as usize, k, match &c["value"] { Value::String(t) => t.clone(), Value::Null => String::new(), o => o.to_string() })),
                _ => Err("Each cell needs row (0 or more) and col (-1 for the row title, 0 for X, then the data sets' columns).".to_string()),
            }).collect::<Result<Vec<_>, _>>()?;
            let before = doc.p.table(table).cloned();
            doc.apply(Op::Cells { table, cells: cells.clone() })?;
            // What did not take its text stays as it was: count the cells that now read what was asked.
            let t = doc.p.table(table).ok_or("No such table.")?;
            let skipped = cells.iter().filter(|(r, c, x)| *c >= 0 && !x.trim().is_empty() && t.get(*r, *c as usize).is_none()).count();
            Ok(json!({ "set": cells.len() - skipped, "skipped": skipped, "rows": t.rows, "changed": before.as_ref() != Some(t) }))
        }
        "paste_rows" => {
            let table = table_of(doc, a)?;
            let row = n(a, "row").unwrap_or(0).max(0) as usize;
            doc.apply(Op::Paste { table, row, col: n(a, "col").unwrap_or(0).max(-1), rows: text_rows(&a["rows"])? })?;
            let t = doc.p.table(table).ok_or("No such table.")?;
            Ok(json!({ "rows": t.rows, "data_sets": t.sets.iter().map(|s| &s.title).collect::<Vec<_>>() }))
        }
        "insert_rows" | "delete_rows" => {
            let table = table_of(doc, a)?;
            let at = n(a, "at").ok_or("at is needed (a row, 0-based).")?.max(0) as usize;
            let count = n(a, "count").filter(|c| *c > 0).ok_or("count is needed (1 or more).")?;
            doc.apply(Op::Rows { table, at, count: if name == "delete_rows" { -count } else { count } })?;
            Ok(json!({ "rows": doc.p.table(table).map(|t| t.rows) }))
        }
        "set_table_fields" => {
            let table = table_of(doc, a)?;
            let f = a["fields"].as_object().ok_or("fields is an object, e.g. {\"x_title\":\"Time\"}.")?;
            let ops = f.iter().map(|(k, v)| {
                let field = match k.as_str() { "name" => "name", "x_title" | "xTitle" => "xTitle", "x_units" | "xUnits" => "xUnits", "y_title" | "yTitle" => "yTitle", "y_units" | "yUnits" => "yUnits", "notes" => "notes",
                    x => return Err(format!("No table field {x}: name, x_title, x_units, y_title, y_units, notes.")) };
                Ok(Op::TableSet { table, field: field.into(), value: v.as_str().map(String::from).unwrap_or_else(|| v.to_string()) })
            }).collect::<Result<Vec<_>, String>>()?;
            if f.get("name").and_then(Value::as_str).is_some_and(|x| x.trim().is_empty()) { return Err("A table's name cannot be empty.".into()) }
            doc.apply(Op::Batch(ops))?;
            Ok(json!({ "changed": f.keys().collect::<Vec<_>>() }))
        }
        "rename_item" | "duplicate_item" | "delete_item" => {
            let id = id_of(a, "id")?;
            let p = &doc.p;
            if p.table(id).is_none() && p.graph(id).is_none() && p.analysis(id).is_none() && !p.layouts.iter().any(|l| l.id == id) { return Err(format!("No item with id {id}; see project_summary.")) }
            let before = doc.p.clone();
            match name {
                "rename_item" => doc.apply(Op::Rename { id, name: s(a, "name").filter(|x| !x.is_empty()).ok_or("name is needed.")? })?,
                "duplicate_item" => doc.apply(Op::Duplicate { id, only: a["only"].as_bool().unwrap_or(false) })?,
                _ => doc.apply(Op::Delete { id })?,
            }
            Ok(match name { "duplicate_item" => json!({ "new_ids": added(&before, &doc.p) }), "delete_item" => json!({ "deleted": id }), _ => json!({ "renamed": id }) })
        }
        "undo" => { if !doc.can_undo() { return Err("Nothing to undo.".into()) } doc.undo(); Ok(json!({ "undone": true })) }
        "redo" => { if !doc.can_redo() { return Err("Nothing to redo.".into()) } doc.redo(); Ok(json!({ "redone": true })) }
        "apply_operation" => {
            let op: Op = serde_json::from_value(a["operation"].clone()).map_err(|e| format!("Not an operation ({e}); see list_operations."))?;
            let before = doc.p.clone();
            doc.apply(op)?;
            Ok(json!({ "changed": before != doc.p, "new_ids": added(&before, &doc.p) }))
        }
        x if WINDOW_TOOLS.contains(&x) => Err(format!("{x} works only through the Datum Plot window (AI Link).")),
        x => Err(format!("Unknown tool {x}.")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn new() -> New { New { xy: Table::default(), graph: GraphSettings::default() } }
    fn run(doc: &mut Doc, name: &str, a: Value) -> Result<Value, String> { call(doc, &new(), name, &a) }

    #[test]
    fn tools_have_schemas_and_hints() {
        let t = tools();
        let all = t.as_array().unwrap();
        assert!(all.iter().all(|x| x["inputSchema"]["type"] == "object" && x["annotations"]["readOnlyHint"].is_boolean()));
        let ann = |n: &str| all.iter().find(|x| x["name"] == n).unwrap()["annotations"].clone();
        assert_eq!(ann("get_table")["readOnlyHint"], true);
        assert_eq!(ann("set_cells")["readOnlyHint"], false);
        assert_eq!(ann("save_project")["readOnlyHint"], false);
        assert_eq!(ann("show_item")["readOnlyHint"], false);
        assert_eq!((ann("delete_item")["destructiveHint"].as_bool(), ann("apply_operation")["destructiveHint"].as_bool(), ann("new_table")["destructiveHint"].as_bool()), (Some(true), Some(true), Some(false)));
        // Every tool is either run here or by the window, and each name is used once.
        let mut names: Vec<&str> = all.iter().map(|x| x["name"].as_str().unwrap()).collect();
        let k = names.len();
        names.sort_unstable();
        names.dedup();
        assert_eq!(names.len(), k);
        let mut doc = Doc::new(Project::new("P"));
        for n in names {
            if let Err(e) = run(&mut doc, n, json!({})) { assert!(!e.starts_with("Unknown tool"), "{n}: {e}") }
        }
        assert!(prompt("enter_data", &json!({ "data": "three doses" })).unwrap().contains("three doses"));
        assert!(prompt("enter_data", &json!({})).is_err());
    }

    #[test]
    fn a_table_is_made_filled_and_read() {
        let mut doc = Doc::new(Project::new("P"));
        let r = run(&mut doc, "new_table", json!({ "kind": "column", "name": "Doses", "data": [["Control", "Treated"], ["1.5", "2.5"], ["1.7", "2.9"]] })).unwrap();
        // 0.6.20 (#143): row titles first on a grouped table: the values go to the data sets, not the hidden X column
        let gr = run(&mut doc, "new_table", json!({ "kind": "grouped", "reps": 2, "col": -1, "graph": false, "data": [["", "Control", "", "Treated", ""], ["Day 1", "1.2", "1.4", "2.0", "2.1"]] })).unwrap();
        let gt = doc.p.table(gr["table"].as_u64().unwrap() as u32).unwrap();
        assert_eq!((gt.row_titles[0].as_str(), gt.get(0, 0), gt.get(0, 1), gt.get(0, 4), gt.sets[1].title.as_str(), gt.x_title.as_str() == "Control"), ("Day 1", None, Some(1.2), Some(2.1), "Treated", false));
        doc.undo();
        let id = r["table"].as_u64().unwrap() as u32;
        assert!(r["graph"].as_u64().is_some());
        assert_eq!(doc.p.tables[0].sets[0].title, "Control");
        assert!(doc.can_undo());
        doc.undo();
        assert!(doc.p.tables.is_empty(), "the table and its data are one Undo step");
        doc.redo();
        let r = run(&mut doc, "set_cells", json!({ "table": id, "cells": [{ "row": 2, "col": 1, "value": "1.9" }, { "row": 2, "col": 2, "value": "abc" }, { "row": 2, "col": -1, "value": "third" }] })).unwrap();
        assert_eq!((r["set"].as_u64(), r["skipped"].as_u64()), (Some(2), Some(1)));
        let g = run(&mut doc, "get_table", json!({ "table": id, "limit": 2, "offset": 1 })).unwrap();
        assert_eq!(g["cells"][0][1], 1.7);
        assert_eq!(g["cells"][1][1], 1.9);
        assert_eq!(g["row_titles"][1], "third");
        assert_eq!(g["columns"][1]["title"], "Control");
        run(&mut doc, "set_table_fields", json!({ "table": id, "fields": { "y_title": "Weight", "y_units": "g" } })).unwrap();
        assert_eq!((doc.p.tables[0].y_title.as_str(), doc.p.tables[0].y_units.as_str()), ("Weight", "g"));
        assert!(run(&mut doc, "set_table_fields", json!({ "table": id, "fields": { "colour": "red" } })).is_err());
        assert!(run(&mut doc, "set_cells", json!({ "table": 999, "cells": [] })).unwrap_err().contains("project_summary"));
        let n0 = doc.p.tables[0].rows;
        run(&mut doc, "insert_rows", json!({ "table": id, "at": 0, "count": 2 })).unwrap();
        run(&mut doc, "delete_rows", json!({ "table": id, "at": 0, "count": 1 })).unwrap();
        assert_eq!(doc.p.tables[0].rows, n0 + 1);
    }

    #[test]
    fn dates_items_and_operations() {
        let mut doc = Doc::new(Project::new("P"));
        let id = run(&mut doc, "new_table", json!({ "kind": "xy", "groups": 2, "reps": 1, "graph": false })).unwrap()["table"].as_u64().unwrap() as u32;
        assert_eq!(doc.p.tables[0].sets.len(), 2);
        assert!(doc.p.graphs.is_empty());
        run(&mut doc, "apply_operation", json!({ "operation": { "XFormat": { "table": id, "format": "date", "display": "iso" } } })).unwrap();
        run(&mut doc, "set_cells", json!({ "table": id, "cells": [{ "row": 0, "col": 0, "value": "2026-11-05" }] })).unwrap();
        assert_eq!(run(&mut doc, "get_table", json!({ "table": id })).unwrap()["cells"][0][0], "2026-11-05");
        assert_eq!(civil(20397.5), "2025-11-05 12:00");
        let copy = run(&mut doc, "duplicate_item", json!({ "id": id })).unwrap()["new_ids"][0].as_u64().unwrap();
        run(&mut doc, "rename_item", json!({ "id": copy, "name": "Second" })).unwrap();
        assert_eq!(summary(&doc)["tables"][1]["name"], "Second");
        run(&mut doc, "delete_item", json!({ "id": copy })).unwrap();
        assert_eq!(doc.p.tables.len(), 1);
        assert!(run(&mut doc, "delete_item", json!({ "id": copy })).is_err());
        assert!(run(&mut doc, "apply_operation", json!({ "operation": { "Nope": {} } })).unwrap_err().contains("list_operations"));
        run(&mut doc, "undo", json!({})).unwrap();
        assert_eq!(doc.p.tables.len(), 2);
        // The examples in list_operations are real operations.
        for op in operations().as_array().unwrap() {
            let v = json!({ op[0].as_str().unwrap(): op[1].clone() });
            serde_json::from_value::<Op>(v).unwrap_or_else(|e| panic!("{op}: {e}"));
        }
    }

    #[test]
    fn analyses_are_added_checked_and_changed() {
        let mut doc = Doc::new(Project::new("P"));
        let r = run(&mut doc, "new_table", json!({ "kind": "column", "name": "Doses", "data": [["Control", "Low", "High"], ["1.5", "2.5", "3.1"], ["1.7", "2.9", "3.6"], ["1.6", "2.7", "3.3"]] })).unwrap();
        let (t, g) = (r["table"].as_u64().unwrap(), r["graph"].as_u64().unwrap());
        // What suits a column table: the t-test, not a curve fit; every kind has a name, options and choices.
        let k = run(&mut doc, "list_analysis_kinds", json!({ "table": t })).unwrap();
        let has = |n: &str| k.as_array().unwrap().iter().any(|x| x["kind"] == n);
        assert!(has("ttest") && has("anova") && !has("linear"));
        assert!(catalogue().values().all(|c| c["name"].is_string() && c["options"].is_object() && c["choices"].is_string()));
        assert!(run(&mut doc, "add_analysis", json!({ "table": t, "kind": "linear" })).unwrap_err().contains("list_analysis_kinds"));
        // A one-way ANOVA of every data set, with its brackets on the table's graph.
        let a = run(&mut doc, "add_analysis", json!({ "table": t, "kind": "anova", "options": { "posthoc": "dunnett", "vs": "control", "control": 0 } })).unwrap()["analysis"].clone();
        assert_eq!((a["kind"].as_str(), a["options"]["posthoc"].as_str(), a["options"]["alpha"].as_f64()), (Some("anova"), Some("dunnett"), Some(0.05)));
        assert_eq!(a["drawn_on"], json!([g]));
        assert_eq!(a["data_sets"].as_array().unwrap().len(), 3);
        // A t-test takes two data sets: the first two with values, or two by title.
        let tt = run(&mut doc, "add_analysis", json!({ "table": t, "kind": "ttest", "on_graphs": false })).unwrap()["analysis"].clone();
        assert_eq!(tt["data_sets"], json!([[0, "Control"], [1, "Low"]]));
        assert_eq!(tt["drawn_on"], json!([]));
        assert!(run(&mut doc, "add_analysis", json!({ "table": t, "kind": "ttest", "data_sets": [0, 1, 2] })).is_err());
        assert!(run(&mut doc, "add_analysis", json!({ "table": t, "kind": "ttest", "options": { "colour": 1 } })).unwrap_err().contains("welch"));
        let id = tt["id"].as_u64().unwrap();
        let c = run(&mut doc, "set_analysis", json!({ "analysis": id, "data_sets": ["Control", "High"], "options": { "test": "paired" }, "name": "Paired" })).unwrap()["analysis"].clone();
        assert_eq!((c["data_sets"][1][1].as_str(), c["options"]["test"].as_str(), c["options"]["welch"].as_bool(), c["name"].as_str()), (Some("High"), Some("paired"), Some(true), Some("Paired")));
        assert!(run(&mut doc, "set_analysis", json!({ "analysis": id, "data_sets": ["Nope"] })).is_err());
        assert_eq!(run(&mut doc, "list_analyses", json!({ "table": t })).unwrap().as_array().unwrap().len(), 2);
        run(&mut doc, "undo", json!({})).unwrap();
        assert_eq!(doc.p.analysis(id as u32).unwrap().options["test"], "unpaired", "each change is one Undo step");
        assert!(changes("add_analysis") && !changes("list_analyses") && !changes("get_results") && changes("set_formula"));
    }

    #[test]
    fn graphs_are_read_added_and_changed_by_name() {
        let mut doc = Doc::new(Project::new("P"));
        let r = run(&mut doc, "new_table", json!({ "kind": "column", "data": [["Control", "Treated"], ["1.5", "2.5"], ["1.7", "2.9"]] })).unwrap();
        let (t, g) = (r["table"].as_u64().unwrap(), r["graph"].as_u64().unwrap());
        let v = run(&mut doc, "get_graph", json!({ "graph": g, "help": true })).unwrap();
        assert!(v["settings"]["error"].is_string() && v["settings"].get("overlays").is_none());
        assert!(v["settings_help"]["error"].as_str().unwrap().contains("sem"));
        assert_eq!(v["graph_types"][1], "bars");
        // Settings by name (either spelling), nested axes and one data set's colour; one Undo step.
        let c = run(&mut doc, "set_graph", json!({ "graph": g, "name": "Figure 1", "settings": { "column": "bars", "error": "sem", "font_size": 8, "y": { "title": "Weight (g)", "min": 0, "auto": false }, "sets": [null, { "color": "#d55e00" }] } })).unwrap();
        let s = &doc.p.graph(g as u32).unwrap().settings;
        assert_eq!((s.column.as_str(), s.error.as_str(), s.font_size, s.y.title.as_str(), s.y.min, s.sets[1].color.as_str()), ("bars", "sem", 8.0, "Weight (g)", Some(0.0), "#d55e00"));
        assert_eq!((c["name"].as_str(), c["changed"]["y.title"].as_str(), c["changed"]["sets.1.color"].as_str(), c["dropped"].as_array().map(Vec::len)), (Some("Figure 1"), Some("Weight (g)"), Some("#d55e00"), Some(0)));
        // 0.6.20 (#143): values the graph keeps differently are reported, not dropped without a word
        let d = run(&mut doc, "set_graph", json!({ "graph": g, "settings": { "overlap": 50, "underTable": "n,zzz" } })).unwrap();
        assert!(d["dropped"].as_array().is_some_and(|l| l.iter().any(|x| x["setting"] == "overlap" && x["now"] == 1.0)), "{d}");
        doc.undo();
        doc.undo();
        assert_eq!(doc.p.graph(g as u32).unwrap().settings.column, "scatter", "settings and name are one Undo step");
        // Checked: names, values, the graph type for the table, the colours, the sizes, what analyses own.
        for (bad, says) in [(json!({ "colour": "red" }), "No setting colour"), (json!({ "error": "huge" }), "error cannot be"), (json!({ "column": "pie" }), "column table"),
            (json!({ "palette": "rainbow" }), "palette"), (json!({ "width": 5000 }), "1000 mm"), (json!({ "overlays": [1] }), "add_analysis"), (json!({ "y": { "scale": "ln" } }), "y.scale"), (json!({ "fontSize": "big" }), "wrong type")] {
            let e = run(&mut doc, "set_graph", json!({ "graph": g, "settings": bad })).unwrap_err();
            assert!(e.contains(says), "{bad}: {e}");
        }
        run(&mut doc, "set_graph", json!({ "graph": g, "settings": { "palette": "#1b9e77, #d95f02" } })).unwrap();
        // A second graph of the table, named, with its own settings.
        let n = run(&mut doc, "add_graph", json!({ "table": t, "name": "Box plot", "settings": { "column": "box" } })).unwrap();
        let id = n["graph"].as_u64().unwrap() as u32;
        assert_eq!((doc.p.graph(id).unwrap().name.as_str(), doc.p.graph(id).unwrap().settings.column.as_str()), ("Box plot", "box"));
        doc.undo();
        assert!(doc.p.graph(id).is_none(), "a new graph and its name are one Undo step");
        assert!(changes("set_graph") && !changes("get_graph") && WRITES.contains(&"export_graph"));
        // 0.6.20 (#143): every graph type the window offers is accepted
        for ty in ["raincloud", "estimation", "taylor", "venn"] {
            run(&mut doc, "set_graph", json!({ "graph": g, "settings": { "column": ty } })).unwrap();
        }
    }

    /// 0.6.20 (#143): the AI Link's graph types are the window's (the ribbon's lists and Format Graph's), and every
    /// setting a graph has is explained by get_graph's help (by its own name, or in its group's text).
    #[test]
    fn graph_types_and_help_are_complete() {
        let src = [include_str!("../../../ui/src/ribbon.tsx"), include_str!("../../../ui/src/format.tsx")].concat();
        for (name, kind) in [("COLUMNS", "column"), ("GROUPED", "grouped"), ("PARTS", "parts"), ("XYTYPES", "xy"), ("MULTITYPES", "multi"), ("MATRIX", "matrix")] {
            let at = src.find(&format!("const {name}: [string, string][] = [")).unwrap_or_else(|| panic!("{name} in the window"));
            let list = &src[at..at + src[at..].find("]];").unwrap()];
            for id in list.split("[\"").skip(1).filter_map(|x| x.split('"').next()) {
                assert!(types_for(kind).contains(&id), "{kind}: {id} is offered by the window but not by the AI Link");
            }
        }
        let help = settings_help();
        let has = |k: &str, group: &str, field: &str| help.get(k).is_some() || help.get(format!("{group}.{field}")).is_some() || help[group].as_str().is_some_and(|t| t.contains(field));
        let g = serde_json::to_value(GraphSettings::default()).unwrap();
        for (k, v) in g.as_object().unwrap() {
            if HIDDEN.contains(&k.as_str()) { continue }
            assert!(help.get(k).is_some(), "no help for {k}");
            let group = if ["x", "y", "y2", "z"].contains(&k.as_str()) { "x" } else { k.as_str() };
            for f in v.as_object().into_iter().flatten().map(|(f, _)| f) {
                assert!(has(&format!("axis.{f}"), group, f) || has("", group, f), "no help for {k}.{f}");
            }
        }
        for (list, v) in [("sets", serde_json::to_value(SetStyle::default()).unwrap()), ("notes", serde_json::to_value(crate::model::Note::default()).unwrap())] {
            for f in v.as_object().unwrap().keys() {
                assert!(help[list].as_str().unwrap().contains(f.as_str()), "no help for {list}.{f}");
            }
        }
    }

    #[test]
    fn templates_repeat_and_layouts() {
        let mut doc = Doc::new(Project::new("P"));
        assert!(run(&mut doc, "list_templates", json!({})).unwrap().as_array().is_some_and(|l| !l.is_empty() && l[0]["id"].is_string()));
        let mk = |doc: &mut Doc, v: &str| run(doc, "new_table", json!({ "kind": "column", "data": [["A", "B"], ["1", v], ["2", "5"], ["3", "6"]] })).unwrap();
        let (t1, t2) = (mk(&mut doc, "4")["table"].as_u64().unwrap(), mk(&mut doc, "9")["table"].as_u64().unwrap());
        // Analysis Template: t1's analyses repeated on t2, linked to t2, in one step.
        assert!(run(&mut doc, "apply_template", json!({ "from_table": t1, "to_tables": [t2] })).unwrap_err().contains("no analyses"));
        run(&mut doc, "add_analysis", json!({ "table": t1, "kind": "ttest", "options": { "test": "paired" } })).unwrap();
        let r = run(&mut doc, "apply_template", json!({ "from_table": t1, "to_tables": [t2] })).unwrap();
        let x = doc.p.analysis(r["new_analyses"][0].as_u64().unwrap() as u32).unwrap();
        assert_eq!((x.table as u64, x.kind.as_str(), x.options["test"].as_str()), (t2, "ttest", Some("paired")));
        assert!(run(&mut doc, "apply_template", json!({ "from_table": t1, "to_tables": [999] })).is_err());
        // A layout of both graphs, two columns; then one column, stacked, own letters, and checks.
        let gs: Vec<u32> = doc.p.graphs.iter().map(|g| g.id).collect();
        let l = run(&mut doc, "add_layout", json!({ "graphs": gs, "name": "Figure 2" })).unwrap()["layout"].as_u64().unwrap();
        let lay = |doc: &Doc| doc.p.layouts.iter().find(|x| x.id as u64 == l).unwrap().clone();
        let a = lay(&doc);
        assert_eq!((a.name.as_str(), a.letters.as_str(), a.items.len()), ("Figure 2", "A", 2));
        assert!(a.items[1].x > a.items[0].x && a.items[0].y == a.items[1].y, "side by side");
        run(&mut doc, "set_layout", json!({ "layout": l, "settings": { "letters": "(a)", "font_size": 9 }, "columns": 1 })).unwrap();
        let b = lay(&doc);
        assert!(b.items[1].y > b.items[0].y && b.letters == "(a)" && b.font_size == 9.0);
        run(&mut doc, "set_layout", json!({ "layout": l, "stack": true })).unwrap();
        assert!(lay(&doc).items[0].hide_x && !lay(&doc).items[1].hide_x);
        assert!(run(&mut doc, "set_layout", json!({ "layout": l, "settings": { "letters": "I" } })).is_err());
        assert!(run(&mut doc, "set_layout", json!({ "layout": l, "settings": { "colour": 1 } })).is_err());
        assert!(run(&mut doc, "set_layout", json!({ "layout": l, "items": [{ "kind": "graph", "graph": 999 }] })).is_err());
        assert!(run(&mut doc, "add_layout", json!({ "graphs": [999] })).is_err());
        assert_eq!(run(&mut doc, "get_layout", json!({ "layout": l })).unwrap()["graph_names"].as_array().unwrap().len(), 2);
        doc.undo();
        assert!(!lay(&doc).items[0].hide_x, "each layout change is one Undo step");
        assert!(changes("import_file") && WRITES.contains(&"export_project") && WINDOW_TOOLS.contains(&"open_project"));
    }
}
