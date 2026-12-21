# AI Link tools: every command and its tool

The AI Link (Tools › AI Link, 0.4.44) lets the user's own AI assistant work on the open project through MCP. The rule,
from Datum Plan: **every command has a tool**, so the assistant never needs the screen. This table maps each ribbon
group to its tools: ✅ has a tool, 🔜 planned (the release), — on purpose not.

The tools live in `crates/core/src/assist.rs` (project, tables, operations) and `src-tauri/src/ai.rs` (the window:
what it shows, files, and from 0.4.45 the Python engine's results and pictures). Plan: `docs/PLAN-0.4.44.md`.

| Tab › group | Command | Tool |
|---|---|---|
| File | New project, Open, templates and samples | ✅ `new_project`, `open_project` (never over unsaved changes unasked), `list_templates` |
| File | Save, Save As | ✅ `save_project`, `save_project_as` |
| File | Project details (Info) | ✅ `project_summary` (reads), `apply_operation` `Info` / `ProjectName` |
| File | Print, Options, Recover | — (the user's own settings and printer) |
| Data › Clipboard | Cut, copy, paste, paste special, transposed | ✅ `paste_rows`, `set_cells`, `get_table` |
| Data › Font, Alignment | Text formatting of cells | ✅ `apply_operation` `Style` |
| Data › Insert | New Table (every kind) | ✅ `new_table` |
| Data › Insert | Import (also HDF5 and NetCDF variables, 0.6.7), Several Files, Digitize Graph | ✅ `import_file`, `import_files` (Digitize: — it needs the user's clicks) |
| Data › Insert | Add / Remove Data Set | ✅ `apply_operation` `SetDef` |
| Data › Insert | Add / remove rows | ✅ `insert_rows`, `delete_rows` |
| Data › Transform | Transform, Column Formula | ✅ `add_analysis` kind transform, `set_formula` |
| Data › Transform | Sort | ✅ `apply_operation` `Sort` |
| Data › Transform | Find, Exclude Rows, Check Data | ✅ `get_table`, `apply_operation` `Exclude`, `add_analysis` kind check |
| Data › Values | Exclude / Include | ✅ `apply_operation` `Exclude` |
| Data › Values | Format Data Set | ✅ `apply_operation` `SetDef`, `XFormat` |
| Data › Graph | New Graph, Show Graph | ✅ `add_graph`, `show_item` |
| Data › Item | Rename, Duplicate, Delete | ✅ `rename_item`, `duplicate_item`, `delete_item` |
| Analyze | Analyze…, Test Chooser, every analysis button (41 kinds, `crates/core/src/analyses.json`) | ✅ `list_analysis_kinds`, `add_analysis`, `set_analysis`, `list_analyses`, `get_results`, `list_fit_models` |
| Analyze | Show an analysis on a graph or not | ✅ `add_analysis` `graph`/`on_graphs`, `apply_operation` `Overlay` |
| Results | Make a data table from the results | ✅ `results_to_table` |
| Graph, Format | Graph type, Format Graph (data sets, axes, text, legend, size), error bars, log axes | ✅ `get_graph` (help: every setting and its values, `crates/core/src/graph_settings.json`; a test fails on a setting without help), `set_graph` (0.6.20: answers with what changed and what was `dropped`; every graph type the window offers) |
| Graph › Add | Fit a Curve, Significance, Annotation | ✅ `add_analysis` (with `graph`), `set_graph` `notes` |
| Graph › 3D View | Turn and zoom a 3D graph, Use This View, Copy View (0.4.51) | ✅ `set_graph` `elev`/`azim` (the angle), `see_graph`; turning with the mouse: — (the user's hands) |
| Graph › Style | Styles, Copy Look, Colour Schemes | ✅ `set_graph` (font, size, style, palette), `apply_operation` `CopyLook` |
| Graph › Share | Export, Copy Picture, Print | ✅ `export_graph`, `see_graph` (Copy Picture and Print: — the user's clipboard and printer) |
| Layout | New Layout, Arrange, Stack, Letters, Page Size, Poster, Slide, Export Layout | ✅ `add_layout`, `get_layout`, `set_layout` (columns, stack, page size, letters, text items), `see_layout`, `export_layout` |
| Tools › AI | AI Link | — (the user switches it) |
| Tools › Python | Python Console, My Analyses | — (decided 2026-12-04: no console tool) |
| Tools › Python | Notebook | ✅ `export_project` (.ipynb) |
| Tools › Automate | Analysis Template, Batch Process | ✅ `apply_template`; Batch Process = `import_files` (separate) + `apply_template` + `get_results` |
| Tools › Export | Export All Graphs, Workbook, Slides, Document | ✅ `export_all_graphs`, `export_project` (.xlsx/.ods, .pptx/.odp, .docx/.odt) |
| View | Info, Data, Graphs, Navigator, Zoom, Theme | ✅ `show_item`, `get_view` (zoom and theme: —) |
| Help | Guide, help cards, roadmap | — |
| Every change | Undo, Redo | ✅ `undo`, `redo` |
| Anything else | Any engine operation | ✅ `list_operations`, `apply_operation` |

Since 0.4.47 every ribbon command has a tool (45 in all). Without the window (`--mcp-file`, `.dplot` files for Claude Code, J16): later, when the user asks (it needs the bundled Python for results).
