# PLAN 0.6.4: the tester's issues #115–#121

Written 2026-12-18, after 0.6.3. The tester (GiovanniKl) opened seven issues against 0.6.0. All can be solved; the
user asked to solve them now, before HDF5/NetCDF import (which moves to 0.6.7). Small consecutive releases:

| Release | Issues | What changes |
|---|---|---|
| **0.6.4** (J20) | #116, #117, #120 | A line at an X value goes on the part of a broken X axis its value is in, measured against the break (and both its ends follow when its X is edited); legends on broken axes keep their place in layouts as in the graph (the box around the parts was never told that the parts moved, so a legend kept the plot's first place); the linked cursor works on every flat XY graph (before, only on graphs with no style set, so on almost none) and its button shows that it is on. |
| **0.6.5** (J21) | #115, #119 | Line style and width for annotation lines, boxes and arrows (the Bold box stays: older files use it, and `**…**` covers the rest); 3D axes follow the tick direction and the ticks start at the axis line. |
| **0.6.6** (J22) | #118, #121 | A layout's font (with "use each graph's own font") and a default font for new layouts in Options; faster layouts (only the panels that changed are drawn again, and nothing else redraws while a layout is edited). |
| 0.6.7 (A32) | | HDF5 and NetCDF import, as planned. |

Decisions taken without asking (the user: "if solvable, go ahead"): the Bold box in notes and layout texts stays (#115);
the 3D "Frame sides" become no X/Y/Z switch for now, only the tick direction and the ticks' start (#119).
