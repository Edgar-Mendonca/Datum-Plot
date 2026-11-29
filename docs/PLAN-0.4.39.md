# Plan 0.4.39 on: grouped graphs (#72) and a check of the graph options

Questions first; building starts after the answers. Small consecutive releases.

**Answers (2026-11-28):** the recommendations, all five: bars, dots, box plots and violins; one colour per data set; row names under each box and the data set's name under its block; a box's width between blocks; the comparison as a written list first (0.4.40). **0.4.39 done.** The comparison (2026-11-28) and the order the user chose: 0.4.40 number formats, reversed axes, bar width and gaps (D36–D37, done); 0.4.41 horizontal bars, values on bars (D38–D39); 0.4.42 grouped before–after, shaded error bands (D40–D41); 0.4.43 number at risk, estimation plot (D42–D43); later three-way graphs, floating bars (D44–D45). **0.4.40–0.4.43 done (2026-11-29).**

## 1. What the tester asks (#72)

Today a grouped graph puts one cluster per **row**, with every data set side by side inside it (rows A, B, C; in each,
data set 1, 2). The tester wants the other way as well: one block per **data set**, with every row inside it (all rows
of data set 1, then all rows of data set 2), each data set in its own colour. Other programs call these two layouts
"interleaved" and "separated". In a comment he also asks for a comparison of all graph options against another program,
the way the statistics were checked against R, and for whatever is missing.

## 2. What Datum Plot has for grouped tables today

| Style | Today | Arranged by data set |
|---|---|---|
| Bars (mean ± error) | ✅ | proposed |
| Each value as dots | ✅ (scatter) | proposed |
| Bars with each value on top | ✅ (bars + Each Replicate) | proposed |
| Box plots, violins | ✅ | proposed |
| Lines across rows (one per data set) | ✅ | already by data set |
| Stacked bars, stacked to 100 % | ✅ | not meaningful |
| Heat map | ✅ | not meaningful |
| Each subject joined across rows (before–after) | ❌ | — |
| Three-way graphs (a third factor in panels) | ❌ | — |

## 3. Proposed releases

| Release | Contents |
|---|---|
| **0.4.39** | Format Graph › **Arrange**: by row (today, the default) or by data set, for bars, dots, box plots and violins; brackets and stars from two-way ANOVA follow the boxes; the X axis names each box and, under each block, its data set |
| **0.4.40** | The written comparison of graph options (an inventory, like the one for the statistics): what exists, what is missing, what is different; shown to you before anything is built |
| **0.4.41 on** | The missing pieces you choose from that list, one to three per release (for example each subject joined across rows, three-way graphs) |

## 4. Questions

1. **Arrange by data set: which styles?** Bars, dots, box plots and violins (recommended), or also stacked bars?
2. **Colours:** in the by-data-set layout, one colour per data set (as in the tester's picture; recommended), or one colour per row?
3. **X axis labels:** row names under each box and the data set's name centred under its block (recommended), or only the row names (as in the tester's picture)?
4. **Space between blocks:** a gap between data sets about the width of one box (recommended), or no gap?
5. **The comparison (0.4.40):** a written list first, as for the statistics (recommended), or straight to building the items you already know you want?
