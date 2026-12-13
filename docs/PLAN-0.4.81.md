# Plan 0.4.81 on: the legend manager (GitHub #96)

Questions first; building starts after the answers. **Complete (2026-12-13): 0.4.81–0.4.84 released.** Subscript is typed `~sub~` (not `_sub_`: underscores are common in names).

**Answers (the user, 2026-12-13):** a **Legend page** in Format Graph with a Legend… button in the ribbon; **every entry** (data sets, fits, curves, overlays), each with **its own text** (empty follows the name); **all optional parts are in**: several legends and dragging (0.4.83), text styling in every text field (0.4.84), layout insets without the white card (0.4.81); building starts with **0.4.81** next, in the order 0.4.81 → 0.4.84.

**The tester (#96, 2026-12-12):** a legend window: choose and reorder the entries (fewer than the data sets), custom
entries (a line, a symbol, a patch), a legend title, several columns (the title kept centred across them), the frame
(on or off, line width and colour, rounded corners, background colour and opacity); optionally several legends on one
graph and bold or italic text. **The user (2026-12-13):** custom entries come from a **builder dialog only** (no typed
code); a big plan, discussed properly before building; small consecutive releases.

## 1. What we have, checked in the code

| Part | Datum Plot today |
|---|---|
| Settings | `legend`: show, place (best, four corners, outside right), `groups` (column graphs: the groups), `single` (with one data set); `legendSize` (text size) |
| Entries | made by matplotlib from what is drawn: each data set's name and look, in data-set order; fits and other curves only where the graph type adds them |
| Frame | always off (`frameon=False`) |
| Drawing | about ten places in `graph.py` build a legend (XY, column, grouped, survival, bubble, 3D, broken axes …), each with `ax.legend(...)`; the analysis pictures have their own small ones |
| Window | Format Graph › Graph › Legend: Show, place, Show with one data set; nothing per entry |

So the work is: one place in the engine that builds every graph's legend from a description (`legend.entries`), the
window to edit that description, and the frame and title options.

## 2. The proposal: three or four small releases

| Release | Contents |
|---|---|
| **0.4.81** | **Legend I: the entries and the frame.** A new **Legend** page in Format Graph (the current legend row moves there): the list of entries (each data set, and fits and curves where drawn) with **show**, **its own text** (the data set keeps its name), and **up / down**; a **title**; **columns** (1–6); the **frame**: on or off, line width, colour, rounded corners, background colour and opacity; place as today plus **Custom** (X and Y in % of the plot). Styles carry the frame and columns. One engine function (`legend_entries`) used by every graph type. |
| **0.4.82** | **Legend II: your own entries.** **Add Entry…** opens a builder: kind (line, symbol, line and symbol, filled box, text only), colour, line style and width, symbol and size, fill, border and pattern, its text; a small live preview. Text-only rows act as headings; a heading row can span all columns. Entries are saved in the graph (no code). **Done in 0.4.82**: a heading is bold and starts at the left edge (matplotlib lays a legend out cell by cell, so a row cannot span the columns; the legend Title is the centred heading). |
| **0.4.83** | **Legend III (optional): several legends and dragging.** A second (third …) legend, each with its own entries, title, frame and place; drag a legend on the graph to place it (the Custom place). |
| **0.4.84** | **Text styling (optional, all text fields):** `**bold**`, `*italic*`, `^superscript^`, `_subscript_` typed in titles, axis titles, notes and legend texts, turned into matplotlib's math text when drawn (the $…$ equations stay as they are). |

Also small, from the same issue: **layout insets without their white card** (a switch), so a graph that is only a legend
can sit on a layout as an inset.

## 3. Questions

1. **Where does it live?** (a) a new **Legend** page in Format Graph, with a **Legend…** button in the ribbon's Graph tab that opens it (recommended); (b) a separate Legend dialog.
2. **Which entries are listed?** (a) every data set, plus fits, curves and overlays where the graph draws them (recommended); (b) data sets only.
3. **Entry text:** (a) each entry has its own text, empty = the data set's name, so renaming a data set still updates the legend unless you typed your own (recommended); (b) the legend always shows the data set's name.
4. **Several legends (0.4.83):** (a) yes, after I and II (recommended); (b) not now.
5. **Text styling (0.4.84):** (a) yes, as a separate release for every text field (recommended); (b) not now; (c) legend texts only.
6. **Dragging the legend on the graph:** (a) yes, with the Custom place (in 0.4.83, recommended); (b) only typed X and Y.
7. **Layout insets without the white card:** (a) a switch in the panel's right-click menu, in 0.4.81 (recommended); (b) later.
8. **Order:** (a) 0.4.81 → 0.4.84 as above (recommended); (b) only 0.4.81 and 0.4.82 now, the rest later.

## 4. Notes for building

- Every graph type's legend goes through one function: `legend_entries(ax, graph, handles, labels)` returns the handles
  and labels in the saved order with the saved texts, hidden ones out, custom ones built from their description
  (`Line2D`, `Patch`), then one `ax.legend(...)` with title, `ncols`, frame (`frameon`, `fancybox`, `edgecolor`,
  `facecolor`, `framealpha`, line width via `get_frame()`), and place (`loc` or `bbox_to_anchor` for Custom).
- An entry is identified by what it shows (`set:3`, `fit:12`, `custom:0`), so reordering data sets keeps the legend.
- Rust: `Legend` gains `entries: Vec<LegendEntry>`, `title`, `cols`, `frame: LegendFrame`, `x`, `y`; all checked in
  `normalize` (lengths, ranges, known kinds); old files load as today.
- Tests: Python (order, hidden, own text, custom kinds, columns, frame, every graph type keeps its legend), Rust
  (validation, old files), UI (the page, up/down, the builder).
