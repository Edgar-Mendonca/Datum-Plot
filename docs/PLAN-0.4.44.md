# Plan 0.4.44 on: AI Link (Claude controls Datum Plot)

Questions first; building starts after the answers. Small consecutive releases. Copied from Datum Plan's AI Link
(0.9.0–0.9.31, `src-tauri/src/ai.rs`, `crates/core/src/assist.rs`, `ui/src/ai.tsx`, `docs/AI-TOOLS.md`), not reinvented.

## 1. What it is

A switch, **AI Link**, in a new ribbon group **AI**. While it is on, an AI app on the same computer (Claude Desktop,
Claude Code) can read the open project and change it through named tools: make a table, type data, run an analysis,
read its results, make and format a graph, build a layout, export. Every change is one Undo step and shows in the
window at once, with a short note of what was done. Nothing leaves the computer except what the AI app itself sends.

## 2. How it works (as in Datum Plan)

| Piece | Where | What it does |
|---|---|---|
| The tools | `crates/core/src/assist.rs` (Rust, unit-tested) | `tools()`: the list with JSON schemas and hints (read-only / destructive); `call(doc, name, args)`: each change goes through `Doc::apply` (so Undo works); `prompts()`: ready-made requests |
| The link | `src-tauri/src/ai.rs` | Listens on 127.0.0.1, a free port, only while the switch is on; writes `{port, key}` to `ai-link.json` in the settings folder; refuses calls without the key |
| The bridge | the same `DatumPlot.exe --mcp` | The MCP server the AI app starts (stdio). It reads `ai-link.json`, gets the tool list from the window (so new tools need no reinstall) and forwards each call; says "Datum Plot is not open or AI Link is off" when it can't reach it |
| Setup | AI › **Add to Claude Desktop** | Writes `DatumPlot.mcpb` (manifest, icon, a copy of the exe) to Downloads; you drag it onto Claude Desktop › Settings › Extensions. Fallback: writes `claude_desktop_config.json` (with a `.bak`). A card shows the line for Claude Code |
| The window | `ui/src/ai.tsx` | The switch, the dialog, a note per tool ("Claude added a t test"), window-only tools (open a tab, show a graph) via an `ai-ui` event |
| The list | `docs/AI-TOOLS.md` | Every ribbon command against its tool, ticked as batches ship |

What differs from Datum Plan: results and graph pictures come from the Python engine, so tools that read numbers or
look at a graph ask the window's engine (the `result`/`render` commands, cached as today). Headless use without the
window (Datum Plan's `--mcp-file`) would need Python too, so it is left for later (question 5).

## 3. Proposed tool batches

| Release | Tools |
|---|---|
| **0.4.44** | The link, the bridge, the switch, Add to Claude Desktop, and the first tools: read the project (tables, analyses, graphs, layouts), read a table's cells, make a table of each kind, write cells / paste rows, rename, delete, undo / redo, save |
| **0.4.45** | Analyses: list the kinds with their options, add one, change its options, read its results (the numbers and tables the Results tab shows), with prompts such as "check the assumptions of this analysis" |
| **0.4.46** | Graphs: add, change any Format Graph setting (one tool with the settings as JSON, checked by core validation), overlay a fit, **see the graph** (returns the PNG so Claude can look at it), export a graph |
| **0.4.47** | Layouts, exports (report, workbook, notebook), import a file, templates, window tools (open a tab, select) |

About 60–90 tools in all, fewer than Datum Plan's 193, because one `set_graph` and one `set_analysis` carry the
settings as JSON instead of one tool per option.

## 4. Questions

1. **Start:** build this from 0.4.44 in the four batches above (recommended), or all in one bigger release?
2. **Graph and analysis settings:** one tool each that takes the settings as JSON (recommended; fewer tools, every
   option reachable at once), or one tool per option as Datum Plan does (easier for the AI, many more tools)?
3. **Seeing graphs:** let Claude get the rendered graph as a picture so it can check its own work (recommended), or
   only the settings?
4. **Python console:** expose the in-app Python console as a tool (powerful; Claude could run any code on the
   project's data; off by default behind its own tick box), or leave it out (recommended for now)?
5. **Without the window:** later, a headless mode that edits `.dplot` files without opening Datum Plot (needs the
   bundled Python for results), or window only (recommended)?
6. **Your write-up from Datum Plan:** please send it; anything in it overrides this plan where they differ.
