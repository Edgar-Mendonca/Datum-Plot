# PLAN-0.6.30: the rest of the testers' option lists (#136, #138–#142)

Written 2026-12-27, after 0.6.29. Issues #5, #47 and #48 wait until later (the user's decision).

## Where things stand

| Issue | Done in | What is left |
|---|---|---|
| #130–#132, #134, #135, #137, #143 | 0.6.18–0.6.23 | nothing: ready to close with their replies |
| #133, #144 | 0.6.19, 0.6.29 | nothing: ready to close with the 0.6.29 replies |
| #136 per-series control | 0.6.21 | opacity per series |
| #138 column graphs | 0.6.24 (first selection) | see 0.6.30 and 0.6.31 |
| #139 grouped graphs | 0.6.25 (first selection) | see 0.6.32 |
| #140 parts of a whole | 0.6.26 (most) | see 0.6.32 |
| #141 XY graphs | 0.6.27 (most) | see 0.6.33 |
| #142 many variables, matrices | 0.6.28 (first selection) | see 0.6.33–0.6.35 |

## Roadmap (one graph family per release, as before)

| Release | Issues | Contents |
|---|---|---|
| **0.6.30** | #138, #136 | Column graphs I: the same symbol for all groups; the mean or median line's width, length and colour; values on bars (place, decimals, size) and the table under a horizontal graph; box plots (box width, outlier symbol, size and colour, median line, whisker caps); opacity per series |
| **0.6.31** | #138 | Column graphs II: violins (scale by area, width or n; split violins); before–after without the mean bars; raincloud (side of the cloud, box look, point symbol and spread, legend); ridgeline (opacity, line width, quartile lines, rug, colours from a colour map); a histogram behind kernel densities |
| **0.6.32** | #139, #140 | Grouped graphs and pies: colour by row when arranged by data set; the smallest stacked segment that gets a label; line style per data set and a small sideways offset on grouped lines; heat map and pie label font sizes; radar symbols and error band; 3D bar depth; the bar version of parts (bar width); several wholes as nested rings |
| **0.6.33** | #141, #142 | XY and survival: fill between two curves; waterfall sideways shift and a Y scale bar; the polar radius title's place; survival censor marks (shape, size), Y as percent, band opacity, median drop lines |
| **0.6.34** | #142 | Many variables: ternary (colour by a variable or group, point labels, grid step, 0–1 or 0–100, joined in row order); 3D scatter projections on the walls and drop lines to a chosen plane; 3D line (several lines, start and end markers, arrow heads); scatter with margins (margin size, bins, colour) |
| **0.6.35** | #142 | Matrices: contour labels (font size, spacing) and smoothing; matrix heat map (decimals, font, square cells, log colour scale, centre value); 3D surface and wireframe (fill the canvas, wall colours, Z exaggeration, contour lines on the surface, light direction) |
| later | #5, #47, #48 | Linux and iOS; embedded graphs in .odp; importing .prism files |

Each release: the engine (py/datum) with tests, the options on Format Graph, the four translations, the guide in three
languages, the changelog and catalogue, the full checks, CI, the release, and a reply for the issue.

## Questions

**Q1.** This order (column graphs first, matrices last), or the tester's own priorities first if they answer the
replies?
*Recommended: this order; move an item forward when the tester names it.*

**Q2.** Close the nine finished issues (#130, #131, #132, #133, #134, #135, #137, #143, #144) now with their replies,
and keep #136 and #138–#142 open until their last release?
*Recommended: yes.*

**Q3.** Six releases of four to six options each, as since 0.6.24, or smaller ones?
*Recommended: as now.*

**Answered** (the user, 2026-12-27): as recommended; started with 0.6.30.

**Done** (2026-12-28): 0.6.30–0.6.35 released; #136, #138, #139, #140, #141 and #142 answered. #5, #47 and #48 remain for later.
