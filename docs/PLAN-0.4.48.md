# Plan 0.4.48 on: Modules and 3D

Questions first; building starts after the answers.

**Answers so far (2026-12-06):** (1) the module names below are fine; (2) switch them both at the first start and in
Options; (3) everything on by default; (4) Engineering & Materials grows first, with the 3D work; (5) no reply to the
Discord thread; the modules follow our own plan. §5 (2026-12-06): the recommendations, all five: exports drawn by the engine at the viewer's angle plus Copy View; three.js; hidden modules open and work, with a note; today's Analyze groups, hidden with their module; then testers' requests decide. Graphs stay in the Core (every module draws), and the AI Link sees every kind whatever is switched on. **0.4.48 done (2026-12-06).** **0.4.49 done (2026-12-06).** **0.4.50 done (2026-12-06).** **0.4.51 done (2026-12-06): the plan is complete.** Small consecutive
releases, one to four features each.

Why: testers ask how far Datum Plot is from the high-end packages, naming polar graphs, broken axes and "most
importantly" 3D. Polar graphs (D11) and broken axes (D8, both axes) are done. 3D is the real gap (§3).

## 1. What the user sees

- **One installer, every module inside.** A module is a set of ribbon groups, Analyze gallery cards, Test Chooser
  answers, samples, templates and help cards. Nothing is downloaded.
- **First start:** a small window, "What do you work on?", with a tick box for each module. All are ticked; the user
  can untick the ones they do not need, or skip.
- **File › Options › Modules:** the same tick boxes, at any time. Unticking a module hides its commands; it never
  deletes anything.
- **A project that uses a hidden module still opens and works.** Its analyses and graphs show and recompute as
  usual; only the commands to add new ones are hidden. A toast offers to switch the module back on.
- The **Core** is always on: tables, the basic statistics, comparing groups, regression and curve fitting, graphs,
  layouts, exports and the AI Link.
- The AI Link lists every kind whatever is switched on (the assistant may need them).

## 2. The modules, and where today's 41 analyses go

| Module | Today (already built) | Grows with |
|---|---|---|
| **Core** (always on) | Descriptive, normality, outliers, frequency, fractions, correlation, power, t-tests, nonparametric, one-, two- and three-way ANOVA, nested, multiple t-tests, ANCOVA, contingency, linear and multiple regression, curve fit, global fit, interpolate, transform, data checks, bootstrap, PCA, clustering | testers' requests |
| **Life Sciences / Bio-chem** | IC50 / EC50, survival, ROC, Bland-Altman, agreement (kappa), area under the curve | enzyme kinetics, standard curves and unknowns, plate layouts |
| **Engineering & Materials** (first) | Tensile test, Weibull, Arrhenius, S–N curves, thermal analysis, peaks, signal processing, smoothing, surface fit; the 3D graphs | the 3D work (§3), then more materials and signal tools |
| **Quality** | Control charts and capability, two-level designs and factorial analysis | gauge R&R, Pareto charts, more designs |
| **Analytical Chemistry** | (shares peaks and calibration with the others) | detection and quantification limits, calibration with weighting, chromatogram and spectrum tools |
| **Astronomy** | — | light curves, period finding, FITS import, sky maps |
| **Paper / Report** | Layouts and the slides, document and notebook exports | a whole paper from the project: methods text from the analyses, numbered figures and tables, .docx and .tex |

A module with nothing in it yet (Astronomy, and Analytical Chemistry until its first tool) does not show in the
picker until its first release. An analysis may belong to two modules (peaks: Engineering and Analytical
Chemistry); it shows while either is on.

## 3. 3D: what we have and what we add

**Today:** surfaces and wireframes from matrix tables (colour bar, fitted surface laid over), contour and heatmap,
3D scatter from multi tables (a 4th variable as colour), and the view angle typed as tilt and turn in Format Graph.

**The gaps:** no rotating with the mouse; crossing surfaces can be drawn in the wrong order (matplotlib sorts whole
pieces, not pixels); no lighting; no 3D lines, 3D bars or several surfaces in one plot; no surface from scattered
XYZ points; no shadows of the data on the walls; slow with very large grids.

**The plan, in two steps:**

1. **Better 3D pictures from the engine** (matplotlib, as today): light shading (`LightSource`), surfaces from
   scattered XYZ points (Delaunay triangles, `plot_trisurf`), contour shadows on the floor and walls, 3D lines and
   trajectories, 3D bars, several surfaces in one plot. These print and export like every other graph (PNG, TIFF,
   SVG, PDF, EMF).
2. **An interactive 3D viewer in the window**, drawn by the graphics card (WebGL), for exploring: rotate, zoom and
   pan with the mouse, with true depth (crossing surfaces always right). The engine still computes everything (the
   mesh, the colours, the axes' ticks); the window only draws it. Turning the view writes tilt and turn back to the
   graph, so exports, layouts and the AI Link use the same angle. The library is bundled in the installer (no
   download at run time).

Volumes and isosurfaces, and very large meshes, stay later: they need a heavy 3D toolkit (hundreds of MB in the
installer), which the user's "small, efficient" rule rules out for now.

## 4. Proposed releases

| Release | Contents | ID |
|---|---|---|
| **0.4.48** | Modules: the first-start picker and File › Options › Modules; the Analyze tab, the gallery, the Test Chooser, command search, samples and help follow them; the six modules of §2 named; tests that every analysis belongs to a module | K1 |
| **0.4.49** | 3D, step 1: light shading on surfaces, surfaces from scattered XYZ points (multi tables), contour shadows on the floor and walls | D46 |
| **0.4.50** | 3D, step 2: 3D lines and trajectories, 3D bars (grouped and matrix tables), several surfaces in one plot | D47 |
| **0.4.51** | The interactive 3D viewer (surfaces, wireframes, 3D scatter and lines): rotate, zoom, pan, the angle saved to the graph, "Copy View" | D48 |
| then | Engineering & Materials grows (§5, question 5), then the next module | K2… |

Files without the window for the AI Link (J16) moves to "later, when asked".

## 5. Questions (small; the recommendation first)

1. **Exports from the viewer:** the engine draws the export at the viewer's angle, so it looks like every other
   graph and can be a vector file (recommended), with **Copy View** giving the viewer's own picture as well; or only
   the viewer's picture?
2. **The viewer's library:** three.js (open source, MIT, about 0.6 MB; we draw the axes and labels ourselves;
   recommended for "small and efficient") or a ready-made plotting library (about 3.5 MB, more 3D types for free, a
   look that differs from our graphs)?
3. **Hidden modules in a project:** open and work as usual, with a toast offering to switch the module back on
   (recommended), or switch the module on by themselves?
4. **The Analyze tab:** keep today's groups and hide a group when its module is off (recommended: the ribbon stays
   familiar), or one ribbon group per module?
5. **After the 3D work, what Engineering & Materials adds first:** (a) hardness conversions and creep, (b) baseline
   correction and spectrum tools (shared with Analytical Chemistry), (c) fracture toughness and fatigue crack growth,
   or (d) let testers' requests decide (recommended)?
