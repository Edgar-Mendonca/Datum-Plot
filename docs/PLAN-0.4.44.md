# Plan 0.4.44 on: AI Link (your AI assistant works in Datum Plot)

Questions first; building starts after the answers.

**Answers (2026-12-04):** the recommendations, all five: the four releases in this order; `set_graph`/`set_analysis` take settings by name, with `apply_operation`; `see_graph` returns the picture; files without the window after 0.4.47; no Python console tool. **0.4.44 done (2026-12-04). 0.4.45 done (2026-12-04). 0.4.46 done (2026-12-04). 0.4.47 done (2026-12-05): every ribbon command has a tool.** Small consecutive releases. This plan follows the hub's
`briefs/AI-LINK.md` (Datum repo), which describes Datum Plan's AI Link part by part; the code is copied from Datum
Plan (`crates/core/src/assist.rs`, `src-tauri/src/ai.rs`, `ui/src/ai.tsx`, `docs/AI-TOOLS.md`), not reinvented.

## 1. What the user sees (brief §1)

- One button, **Tools › AI Link** (group **AI**; Datum Plot has no Home tab), with the three-step dialog: (1) switch the link on, (2) **Add to Claude Desktop**
  once (saves `Datum Plot.mcpb` to Downloads; drag it onto Claude Desktop › Settings › Extensions), (3) ask. The
  switch is remembered across restarts. A small "AI Link is on" mark in the status bar.
- The assistant works on the open project: "Make a column table of these values and run a t test", "Which analyses
  have a P value under 0.05?", "Put the fit's R² on the graph and export it at 600 dpi".
- Every change shows at once, is one Undo step, and a toast says what the assistant did. Nothing is saved unless the
  user asks. Nothing listens while the link is off; only programs on this computer can reach it, with a new key each
  time.
- Labels say **AI Link**; Claude is named only as the app it works with ("Add to Claude Desktop"), per the family
  rule (hub MEMORY, Plan 0.9.7).

## 2. The parts (brief §3), and what is different in Plot

| Part | File | As in Plan | Different in Plot |
|---|---|---|---|
| Tools | `crates/core/src/assist.rs` | `tools()`, computed annotations from `changes()`, `INSTRUCTIONS`, `prompts()`, `call()` through `Doc::apply` (Plot has the same `Op` list and undo stack) | Results and graph pictures come from the Python engine, so `get_results` and `see_graph` run in the shell (like Plan's window tools), through the cached `result`/`render` commands |
| Link | `src-tauri/src/ai.rs` | `start`, `listen`/`serve` (one call at a time, 8 MB, 10 s, constant-time key), `keep`, `ours`, `stop`, `run` with `guard`, `_tools`, `view_state`, `ai-change`/`ai-ui` events | `IDENT` = `com.edgarmendonca.datumplot`, names `datum-plot` |
| Bridge | same exe, `--mcp` | `bridge`, `answer` (initialize, ping, prompts, tools/list via `_tools`, tools/call, -32601, -32700), `forward` (3 s connect, 600 s answer) | none |
| Claude Desktop | `ai::extension`, `setup_claude`, `info` | `.mcpb` (manifest 0.3, binary server, `tools_generated`), fallback config edit with `.bak`, packaged-Windows config folder first | needs the `zip` crate (`cargo deny check`) |
| UI | `ui/src/ai.tsx` | `aiOn`, `initAi()`, the dialog, the `DID` toast words | Plot's example questions; a help card `ailink`; the guide in **three** languages |
| Coverage | `docs/AI-TOOLS.md` | every ribbon command → tool (✅ / 🔜 / —), grown in batches | Plot's ribbon |
| Files without the window | `mcpfile.rs`, `--mcp-file` | optional, later | Plot has no CLI; results need the bundled Python (question 4) |

Safety rules (brief §4) and tool-design rules (brief §5) are taken as they are: verbs_nouns by prefix (`get_`,
`list_`, `add_`, `set_`, `delete_`), stable ids, read tools first, inputs as text in the app's own formats, many
changes as one all-or-nothing operation, short paged JSON results that return the new ids, errors that say what to do
next, and the escape hatch `apply_operation` (any engine `Op`, marked destructive). Tests: the five of `ai.rs`
(brief §6), annotation and per-group `call` tests in core, the dialog and an `ai-change` toast in `tests_ui`.

## 3. Proposed releases

| Release | Contents |
|---|---|
| **0.4.44** | The link, the bridge, the dialog, Add to Claude Desktop, `AI-TOOLS.md`, and ~20 tools: `project_summary`, `list_tables`, `get_table` (paged cells), `new_table` (each kind), `set_cells`, `paste_rows`, `add_rows`/`delete_rows`, `rename`, `delete_item`, `undo`/`redo`, `save_project` (only when asked), `apply_operation`; window tools `show_item`, `get_view` |
| **0.4.45** | Analyses: `list_analysis_kinds` (with their options), `add_analysis`, `set_analysis`, `get_results` (the Results tab's numbers and tables), `list_analyses`; prompts "analyse this table", "check the assumptions" |
| **0.4.46** | Graphs: `add_graph`, `set_graph` (Format Graph settings by name), `overlay_fit`, `see_graph` (the PNG, so the assistant can check its work), `export_graph`; prompt "make this graph ready for a paper" |
| **0.4.47** | Layouts, exports (report, workbook, notebook), import a file, templates, the remaining window tools, until every ribbon command has a tool |

## 4. Questions

1. **Order:** the four releases above (recommended), or another order (for example graphs before analyses)?
2. **`set_graph` / `set_analysis`:** one tool each that takes the settings by name, checked by the engine's
   validation, plus the `apply_operation` escape hatch (recommended), or one tool per option as Plan did for some
   areas (many more tools)?
3. **`see_graph`:** let the assistant get the rendered graph as a picture to check its own work (recommended)?
4. **Files without the window** (`--mcp-file`, for Claude Code on `.dplot` files): later, after 0.4.47 (recommended,
   as the brief says "optional, later"), or not at all?
5. **Python console:** leave it out of the tools (recommended), or a `run_python` tool behind its own tick box, off by
   default?
