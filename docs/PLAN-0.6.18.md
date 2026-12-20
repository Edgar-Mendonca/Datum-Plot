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
