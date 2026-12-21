# PLAN-0.6.18: testers' issues #130–#144 (the user, 2026-12-20)

Fifteen new issues from the tester: six bug reports and nine feature requests (several of them long lists of options).
**Questions first**; bugs come first, then the options, in small consecutive releases.

## The issues

| # | Kind | What | Size |
|---|---|---|---|
| 131 | bug | Stacked to 100 %: a hidden row crashes the graph; a hidden data set still counts in the 100 % | small |
| 134 | bug | Settings offered but ignored: hidden rows and row order on radar, 3D bars, pie and donut; data set colours on 3D bars; fill, border, pattern on stacked bars; nested box/violin options; polar ranges and titles; a lone axis minimum or maximum; log scale where it cannot apply | medium |
| 133 | bug | Some graphs drawn partly outside their picture: radar, polar, 3D scatter, surface from points, 3D bars, wide legends, some horizontal column graphs; a "best" legend covering data | medium |
| 132 | bug | Taylor diagram: crowded at the default size, cut at larger sizes, ignores hide, symbol and legend place | medium |
| 130 | bug | Change Table Type drops column formulas | small |
| 143 | bug | AI Link: 16 graph types refused by set_graph / add_graph, many settings without help, dropped values not reported, very long answers | medium |
| 144 | feature | Legend font size on the Legend page, kept in proportion on layouts | small |
| 136 | feature | Plot page: a list of the series the graph draws (surfaces, curves, variables) with show, colour, opacity | medium |
| 137 | feature | Tables of many variables: choose each variable's role (X, Y, Z, size, colour, group) | medium |
| 135 | feature | A Plot page for the 10 graph types that have none (2D density, clustered heat map, correlation plot, wind rose, Taylor, parametric surface, Venn, estimation plot, 3D ribbons, 3D walls) | large |
| 138 | feature | Column graphs: point spread, mean line, values on bars, box, violin, before–after, raincloud, ridgeline, densities | large |
| 139 | feature | Grouped graphs: gaps, stacked segments' values, lines, heat map, radar, 3D bars | large |
| 140 | feature | Pie and donut: a list of slices, label options, shape, "Other" | medium |
| 141 | feature | XY: line style per data set, steps and smooth lines, fills; waterfall; polar | medium |
| 142 | feature | Many-variables and matrix graphs: ternary, bubble, 3D scatter, 3D line, vector, scatter matrix, margins, contour, heat map, surfaces, survival | large |

## Checked (2026-12-21)

All fifteen are real. The bugs were reproduced in the engine or confirmed in the code:
- **#131:** a hidden row raises KeyError; with a data set hidden the bars stop at about 70 %.
- **#134:** hiding rows changes nothing on radar, 3D bars or pie; a lone maximum is ignored (Y stays 0–3.1 with max 10).
- **#132:** hide and symbol change nothing on the Taylor diagram.
- **#133:** a 3D scatter puts 16 items outside its picture. Polar and radar fit at the default size here, so those cases need the
  tester's exact settings (legend title and frame, long titles), which the fix will test.
- **#143:** the AI Link's list of graph types lacks the 16 named.
- **#130:** `convert.rs` makes fresh data sets, so their formulas are lost.

The feature issues (#135–#142, #144) are sound requests; some of their items are marked "ignored now", which makes those
items bugs, and they are done first.

## How each is solved

| # | How |
|---|---|
| 131 | Work out the shown data sets first and sum over them only; skip rows not in the totals (`tot.get(r)`). Tests: a hidden row, a hidden data set. |
| 134 | One helper for hidden and reordered rows, called by grouped bars, radar, grouped 3D bars, pie and donut. Stacked bars take the data sets' fill, border, pattern and strength as grouped bars do. A lone axis minimum or maximum becomes a one-sided limit. Polar takes the X and Y ranges, steps and titles. Nested box and violin options are wired up. Settings that cannot apply (log scale on a contour's Y, a wireframe's Z, …) are greyed out in Format Graph. A test per row of the tester's table. |
| 144 | The legend's size box also on Format Graph › Legend. On a layout every text size a graph has set (title, axis titles, numbers, legend) is scaled by the layout's size ÷ the graph's own, so a smaller legend stays smaller. |
| 133 | After drawing, measure every text box (legend included) against the picture and shrink the plot until all fit, also for polar and 3D axes (today only flat axes take part). A legend wider than the plot wraps to fewer columns first. A "best" legend that would cover data goes outside instead. A test draws every graph type at 80 × 60 mm with an outside legend and long titles, and checks that nothing crosses the edge. |
| 132 | Taylor diagram: correlation ticks thinned by size, and a Correlation ticks box; standard-deviation ticks follow the X axis's step and maximum; the "Correlation" label outside the tick labels; the legend's place used and counted in the fit; "Statistics in the legend" as a choice; hidden data sets left out and each data set's symbol used; one code path for column and many-variables tables. |
| 130 | Change Table Type keeps each data set's formula when it stays a data set of its own (XY, column and many variables into each other). Formulas name data sets by letter, so their letters are rewritten to the new places. When it cannot be kept (means, matrix, grouped), the new table's notes say which formula was left out. |
| 143 | The AI Link's graph types come from the same lists as the ribbon, with a test that they match. Every setting gets help, with a test that walks the default settings and fails on a key without help. set_graph and add_graph answer with what changed and `dropped: [{setting, value, reason}]` when a value was cleared or clipped. GraphSet and AddGraph listed. A new_table example with row titles. |
| 136 | Under the Plot page, a Series list of what the graph really draws (each surface from points, each 3D waterfall curve, each variable of a scatter matrix or parallel coordinates) with show, colour and opacity. It is stored in the graph's data-set styles, so nothing new to learn. "Symbols: as the first data set" becomes a plain symbol choice. |
| 137 | A Variables block at the top of the Plot page: one pick list per role the graph has (X, Y, Z, size, colour, group, U, V). It is stored in the graph, so the table's order stays. Colour by takes a number variable (colour map) or the row titles (groups with a legend). |
| 135 | A Plot page for 2D density, clustered heat map, correlation plot, wind rose, Taylor, parametric surface, Venn, estimation plot, 3D ribbons and 3D walls, with the options the tester lists. Two releases: the colour-map graphs first (density, clustered heat map, correlation, wind rose, Taylor), then the rest. |
| 138–142 | One family per release: column, grouped, parts, XY, many variables and matrix. Each starts with the items marked "ignored now", then the most useful options (Q2). |

## Proposed releases

| Release | Issues | What |
|---|---|---|
| 0.6.18 | #131, #134, #144 | The bugs where settings fail or are ignored; the legend size |
| 0.6.19 | #133, #132 | Everything inside its picture; a Taylor diagram that fits and follows its settings |
| 0.6.20 | #130, #143 | Formulas kept by Change Table Type; the AI Link complete |
| 0.6.21 | #136, #137 | The series list under the Plot page; variable roles |
| 0.6.22–0.6.23 | #135 | Plot pages for the ten graph types without one |
| 0.6.24 → | #138–#142 | The option lists, one graph family per release |

## Questions

**Q1.** Is the order above right (bugs first, then series and roles, then the new Plot pages, then the option lists)?
*Recommended: yes.*

**Q2.** #138–#142 list well over a hundred options. Build them all (about five more releases), or a first selection?
*Recommended: first the options the tester marks as "ignored now" (they are bugs) and the most useful ones per graph:
point spread (jitter / beeswarm), line style per data set, slice list and labels on pies, values in stacked segments,
violin inner marks, bubble and vector sizes, contour levels as a list. The rest in later releases if asked.*

**Q3.** #144: the legend's size as points (as now on the Graph page) or as a step relative to the graph's font size?
*Recommended: keep points, show the box on the Legend page too, and on layouts scale every text size a graph has
set (title, axis titles, numbers, legend) by the layout's font size, so a smaller legend stays smaller.*

**Q4.** #130: keep formulas when changing a table's type; also allow a formula in the X column?
*Recommended: keep the formulas whose data sets stay as they are; no X formula for now (the tester agrees it can wait).*

**Q5.** #137: the variable roles belong to the graph (the table's column order stays as it is)?
*Recommended: yes, with "Colour by" taking a number variable (colour map) or the row titles (groups with a legend).*

**Q6.** #133: when a "best" legend would cover data, put it outside the plot instead?
*Recommended: yes.*
