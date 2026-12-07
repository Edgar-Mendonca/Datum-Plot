# Plan 0.4.52 on: a fuller ribbon, a Home page like Datum Schema's, module tabs, 3D examples

Questions first; building starts after the answers.

**Answers (2026-12-07):** (1) the first tab stays **Data**; (2) **one Modules tab** with a group per module; (3) **real pictures** of each sample's graph; (4) the 3D examples first; (5) the eight examples of §D as they are. **0.4.52 done (2026-12-07).** **0.4.53 done (2026-12-07).** **0.4.54 done (2026-12-07;** no Table Tools tab: the fuller Data tab holds its tools). **0.4.55 done (2026-12-07).**

Why (the user, 2026-12-07): the ribbon's tabs hold fewer tools than Datum Plan's and Datum Schema's, so they look thin
and send people to menus; Home should be sorted the way Datum Schema's is; modules should be reachable from the ribbon,
not only from File › Options; and testers asked on Discord for more 3D examples.

## 1. What we have today

- **Data tab:** Clipboard, Font, Alignment, then five small groups (Insert, Transform, Values, Graph, Item) whose
  tools sit behind drop-downs. Datum Plan's Home tab shows its tools as buttons (Wrap Text, Merge, Indent, Outdent,
  Information, Link…) and adds coloured context tabs (Gantt Chart Tools, Sheet Tools).
- **Analyze tab:** Core analyses plus the Quality and Materials groups; Life Sciences tools are mixed into Regression
  and More. Modules are switched only in File › Options › Modules.
- **Graph tab:** good, but nothing special for 3D graphs beyond the 3D View button.
- **Home:** nine same-looking tiles (blank starts, Samples, Open, Import, Guide, Roadmap); the 26 samples hide behind
  the Samples tile with dot pictures. Datum Schema's Home shows **New** (blank starts) and **Examples** (each with a
  picture) directly, with User guide and Roadmap in the side bar.
- **3D samples:** only two (Hardness map, Response surface).

## 2. Proposals

### A. The ribbon, fuller (Datum Plan's Home tab as the model)

- **The first tab is called Home** (as in Datum Plan and Datum Schema), with the tools shown, not hidden:
  Clipboard · Font · Alignment · **Number** (decimal places +/−, General, Scientific, Percent) · **Cells** (Insert
  and Delete rows and data sets, Add 10 Rows) · **Editing** (Fill Down, Fill Series, Find and Replace, Sort, Exclude,
  Clear) · **Data Set** (Format, Column Formula, Transform, Replicates) · **Create** (New Table, Import, New Graph,
  Analyze).
- **Context tabs with coloured headers**, as in Datum Plan: **Table Tools › Design** (table kind, titles and units,
  replicates, transpose, data checks) when a table is open; **Graph Tools › Format** (as today); **Graph Tools › 3D**
  when the graph is 3D: 3D View, views (Front, Side, Top, Corner), Light shading, Shadows, Colour map, Box aspect;
  **Layout Tools › Arrange** when a layout is open (align, distribute, bring forward, grid).
- **Quick access bar:** Save As, and Undo/Redo with a drop-down of the steps (as Datum Plan).

### B. Modules in the ribbon

- **One tab per module that is switched on**, after Analyze, under a coloured **Modules** header (as Datum Plan's
  coloured context headers): **Life Sciences** (IC50/EC50, survival, ROC, Bland-Altman, kappa, AUC; their samples;
  later enzyme kinetics, plates), **Engineering** (tensile, Weibull, Arrhenius, S–N, DSC/TGA, peaks, signal, smoothing,
  surface fit, the 3D graphs and samples), **Quality** (control charts, capability, designs, factorial analysis).
- Each module tab ends with a **Modules** button that opens the module picker; the Core's Analyze tab keeps only the
  Core analyses (the module groups move to their tabs).
- View › Modules opens the same picker.

### C. Home, sorted as Datum Schema's

- Side bar: Home, New, Open, Import, Save, Save As, Export, Print, **User guide**, **Samples**, then Roadmap, Options,
  Updates (Guide and Roadmap leave the tiles).
- **New:** Empty project, Blank XY table, XY table and graph, Column table, Grouped table, Matrix (3D) table: each
  with a picture of the table it makes.
- **Examples:** the samples right on Home, each with a **real picture of its graph** (drawn by the engine once and
  kept), with chips to filter by field (All, Core, Life Sciences, Engineering, Quality, 3D), modules switched off left
  out.
- **Recent:** as today, with the date and a picture of the project's first graph.

### D. 3D examples (a new **3D graphs** group of samples, Engineering module)

| Sample | Graph | Shows |
|---|---|---|
| Two peaks surface | surface, lit, with floor and wall shadows | light shading and shadows |
| Wafer thickness | surface from scattered X, Y, Z points | Delaunay surface, colour bar |
| Model and measurement | two surfaces from points | several surfaces, legend, crossing in the viewer |
| Tool path | 3D line coloured by time | trajectories |
| Yield by temperature and catalyst | 3D bars from a grouped table | 3D bars |
| Composition and hardness | 3D scatter with a 4th variable as colour | colour by a variable |
| Fitted response surface | wireframe with the fitted surface over it | surface fit |
| Spectra over time | 3D lines, one per time (a 3D waterfall) | many curves in depth |

Plus the two we have (Hardness map, Response surface). The data are made up from formulas (no testers' data).

## 3. Proposed releases (small steps)

| Release | Contents |
|---|---|
| **0.4.52** | The 3D examples (§D, with a new 3D waterfall for "Spectra over time") and the Graph Tools › 3D context tab (D49) |
| **0.4.53** | Home as Datum Schema's (§C): New, Examples with real pictures and field chips, Recent, side bar (I9) |
| **0.4.54** | The fuller Data tab (named Data, §A otherwise as proposed), Table Tools and Layout Tools context tabs, the quick access bar (I10) |
| **0.4.55** | One Modules tab with a group per module that is on, its Modules button, View › Modules (K2; §B changed by answer 2) |

## 4. Questions (small; the recommendation first)

1. **The first tab:** rename Data to **Home** as in the family (recommended), or keep Data?
2. **Modules in the ribbon:** one tab per module under a coloured Modules header (recommended), or one Modules tab
   with a group per module?
3. **Pictures on Home:** real pictures of each sample's graph drawn by the engine (recommended), or simple line
   drawings as Datum Schema's?
4. **Order:** 3D examples first, as testers are waiting (recommended), or Home and the ribbon first?
5. **The Discord comments:** paste the 3D asks (or a screenshot) so the examples match them; otherwise the list in
   §D stands.
