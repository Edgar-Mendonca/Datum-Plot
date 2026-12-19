# PLAN-0.6.9: testers' issues #120–#125 (the user, 2026-12-19)

The tester's new issues (#122–#125), and two follow-ups on released fixes (#115, #120). Small consecutive releases.
**Questions first** for #122, #123 and #124; the quick fixes (0.6.9) are built straight away.

**Answers (the user, 2026-12-19):** "start with the updates as per the roadmap": the recommended answers are taken
(Q1–Q11); each can still be changed before its release. The user also asked for **data from other tables on one
graph** (D77, below). One change to Q2 while building: the decimals box is empty for automatic, so 0 can mean whole numbers. One change to Q6: Change Table Type lists, for each type it offers, the graphs it brings (3D scatter, scatter matrix…), and New Graph stays as it is. Q4 as recommended, but the new table is a plain copy (not linked): it does not change when the original does.

| Release | ID | Issues | What |
|---|---|---|---|
| **0.6.9** | J24 | #125, #115, #120 | Dragging in the navigator works; a note's line style and width side by side; the linked cursor on every part of a broken axis. |
| 0.6.10 | D75 | #124 | Tick labels: divide by a factor (π, 1000…), multiples of π, engineering prefixes (10k, 2m), a number of decimals. |
| 0.6.11 | A33 | #122 | Change a table's type (for example a column table into a many-variables table for a 3D scatter). |
| 0.6.12 → 0.6.14 | D76 | #123 | Options for each 3D and matrix graph in place of the Data Sets list that does nothing there; X and Y values of a matrix. |
| 0.6.15 | D77 | the user | Data from other tables on one graph: data sets with different X values side by side. |

## 0.6.9 (J24): built now

- **#125**: the window's shell took every drag for dropping files (a default of the Windows shell), so the navigator's own
  dragging never started. The window now handles drags itself (`dragDropEnabled: false`); Datum Plot does not open files
  dropped on the window, so nothing is lost.
- **#115**: the Line column keeps the style and the width on one row.
- **#120**: a page's linked cursor knows every part of a broken axis: an X break gives a reading in each part, a Y break
  one line through both parts.

## 0.6.10 (D75): tick labels (#124)

Format Graph › X / Y / Z Axis › Numbers gets:
1. **Divide by**: a factor the labels are divided by (π, 1000, 10⁶ or any number), with the factor shown in the axis
   title, e.g. "Time (ms)" stays as you type it, or an automatic "× 10³" at the axis end.
2. **Multiples of π**: ticks placed at multiples of π (or π/2, π/4) and labelled π/2, π, 3π/2, 2π.
3. **Engineering**: 10 000 → 10k, 0.002 → 2m, with SI prefixes (p, n, µ, m, k, M, G, T).
4. **Decimals**: 0 = automatic, otherwise that many decimals in every format that shows decimals.

**Q1.** π labels as fractions (π/2, 3π/4) or as decimals of π (0.5π, 0.75π)? *Recommended: fractions, with halves and quarters.*
**Q2.** Decimals as **decimal places** (2 → 0.25, 12.50) or **significant digits** (2 → 0.25, 13)? *Recommended: decimal places,
as the tester describes; engineering labels use significant digits (1 or 2) so 2.5k stays short.*
**Q3.** Where the factor shows: only the labels change and you write the unit in the title, or Datum Plot adds "× 10³"
or "/π" to the title by itself? *Recommended: a tick box "Show the factor in the axis title", on by default.*

## 0.6.11 (A33): change a table's type (#122)

Many tables hold the same columns and differ only in their type, which decides the graphs and analyses offered.
Proposed: **Data › Change Table Type…** (also on the table's right-click menu) with a preview, for the conversions that
keep every value:

| From | To | How |
|---|---|---|
| Column, Many variables, XY, Worksheet | each other | one column per variable or data set; XY's X becomes the first variable and back |
| Matrix | Many variables | one row per cell: X, Y, Z (back again: the Matrix tools' gridding, already there) |
| Grouped | Column | one data set per group and data set (Group A · Control …) |
| Column | Grouped | one row per data set, as the first factor |

**Q4.** Change the table itself (one undo step; its graphs and analyses are redrawn or flagged when they no longer fit) or
make **a new table** and keep the original? *Recommended: a new table, linked like the Reshape tools, so nothing breaks.*
**Q5.** Replicates (several sub-columns per data set): each sub-column its own variable, or their mean? *Recommended: each
its own variable, named "Control 1, Control 2…"; a tick box for the mean.*
**Q6.** Also offer each graph on every table that has its columns (3D scatter straight from a column table, as the
tester suggests as an alternative)? *Recommended: no, keep each type's list short; New Graph instead says "3D scatter
needs a Many variables table" with a button that converts the table.*

## 0.6.12 → (D76): options for 3D and matrix graphs (#123)

On matrix graphs (contour, heat map, surface, wireframe, 3D bars, waterfall…) and many-variables graphs (3D scatter,
3D line, surface from points, bubble, ternary, vector, correlation plot…) the Data Sets list does nothing. It is
replaced by a **Plot** page with that graph's own options. A first list, to choose from:

- **Colour**: colour map and its range (min, max, reversed), or one colour; transparency; edge or line colour and width.
- **Surfaces**: shading and light direction, grid lines on or off and their density, contour lines projected on the floor.
- **Points and lines (3D scatter, 3D line, bubble, ternary)**: symbol, size (or size by a variable), edge, line style and width, drop lines to the floor.
- **Contour and heat map**: number of levels or the levels typed, filled or lines only, labels on the lines, cell values written in the cells.
- **Bars (3D bars, waterfall)**: bar width and depth, gaps, edges.
- **X and Y values of a matrix (#123's suggestion)**: start and end values for X and Y (equal steps), which *replace* the
  matrix's own values, not zoom.

**Q7.** Which graphs first? *Recommended: (a) the matrix graphs, flat and 3D (surface, wireframe, contour, heat map, 3D bars,
waterfall) in 0.6.12; (b) the 3D points and lines (3D scatter, 3D line, surface from points) in 0.6.13; (c) the other
many-variables graphs in 0.6.14.*
**Q8.** Which options from the list above? *Recommended: all of them, spread over those three releases.*
**Q9.** The X and Y values of a matrix: change the table (its X column and its Y titles, so analyses and exports agree)
or only the graph? *Recommended: the table, through Data › Matrix Tools › Set X and Y values, with a button on the
Plot page; the tester asks for the values to be replaced, not zoomed.*

## 0.6.15 (D77): data from other tables on one graph (the user)

Today a graph draws one table, and a table has one X column; data sets measured at different X values must share
that column (each data set's empty cells are skipped). Proposed: **Format Graph › Data Sets › Add from Another Table…**
picks data sets of other XY tables (or worksheets); each keeps its own X, colour, symbol and legend entry, and the
graph updates when any of those tables changes. Analyses drawn on the graph (fits) stay those of the graph's own table.

**Q10.** Which tables can lend data sets? *Recommended: XY tables and worksheets (their X columns are numbers or dates),
onto XY graphs; column and grouped graphs later if asked.*
**Q11.** On a layout or in an export, is anything different? *Recommended: no, the graph is drawn the same everywhere;
the table that lends data sets lists the graph among its links (Show Family), and deleting it removes its data sets
from the graph, which says so.*

## Done

0.6.9–0.6.15 released (2026-12-19); #123 grew into three releases (D76 matrix graphs, D78 3D points and lines, D79 the other
many-variables graphs), so data from other tables (D77) is 0.6.15.

## Afterwards

The guide in Japanese and Spanish (0.6.x, the site's "Next"), then #47 (needs the tester's log) and #48.
