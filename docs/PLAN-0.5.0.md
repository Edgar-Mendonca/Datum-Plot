# Plan 0.5.0 on: trustworthy, reproducible and deeper (the 0.5 series)

Questions first; building starts after the answers.

**Answers (the user, 2026-12-13):** (1) **trust first**, in the order below; (2) **the command line too**, in 0.5.2; (3) new libraries **scikit-learn** and **h5py + netCDF4** are allowed (they get releases of their own, 0.5.18 and 0.5.19; `py/runtime.txt` is bumped with them); (4) **all five** module workflows; (5) not asked: old legend settings move to the data-set identity where the match is clear (the recommendation).

**Second round (the user, 2026-12-13):** the AI Link gets **Export Study** and **Replay Study** tools in 0.5.2; old legend settings (0.4.81–0.4.84, by name) are linked to their data set where the name matches and **kept by name** otherwise (nothing lost); libraries **h5py, netCDF4 and scikit-learn** (0.5.18, 0.5.19); **a smaller installer with 0.5.0** (trim unused library parts, ship compiled Python only, stronger compression; each step measured and kept only if the full Windows test run passes). **Wait for the user's go before building** (the user wants to see the roadmap first).

**The user (2026-12-13):** after a review of what scientific graphing and analysis tools offer, close the gaps
**and go beyond them**; start the 0.5 series (0.5.0, 0.5.1, … consecutive, small steps). The review itself stays
private: this plan names no product and copies nothing from one (FAMILY §13).

## 1. Where we stand (checked in the code, 0.4.84)

Strong: the linked chain (data → analysis → results → graph → layout), experiment statistics, curve and peak fitting,
signal and materials tools, figures and layouts, the guide, modules. Weak, by the review's measure and confirmed here:

| Problem found | Confirmed in the code |
|---|---|
| **Notebook export runs the wrong data**: its code always uses the table's first two columns, whatever data sets the analysis used (a regression on B gave A's slope) | `console.notebook`: `x, y = df.iloc[:, 0], df.iloc[:, 1]` |
| **Notebook export fails on a missing value**: JSON `null` is written into Python code (`NameError`) | `json.dumps(...)` inside `pd.DataFrame(...)`; the test compiles the notebook but never runs it |
| **Wide files are cut silently**: imports stop at 500 columns (and 1,000,000 rows) without a word | `io.MAX_COLS`, `MAX_ROWS` |
| **Legend settings follow the drawn text**: renaming a data set loses its own text, order and hidden state | 0.4.81's `key` (a known limit) |
| **Fit status**: a fit from poor starting values can read "converged" while its standard errors are unavailable | the headline does not carry the diagnostic |
| **Templates and batch use positions**: a file with its columns in another order changes the meaning | templates copy data set positions |
| **Reproducibility**: a project can be shared, but there is no bundle that someone else reruns to get the same numbers | — |

## 2. The aim: better, not only level

Three things nobody in this field does well together, which we can:

1. **Every number can be trusted and rerun.** A study bundle (the project, its inputs, a manifest of every setting
   and version, full-precision results and the figures) that Datum Plot replays and checks, in the window or from a
   command line, saying exactly what matches and what does not.
2. **Guided tasks, not only tools.** Module workflows (Compare Tensile Tests, Compare Dose–Response Curves,
   Calibration and Unknowns …) that map the inputs by role and unit, check them, run the existing methods, and end in
   a figure, a results table and a bundle.
3. **Depth where scientists look first.** The statistics, fitting and graph types still missing (§3, phases 4–6).

## 3. The releases (proposal; one to four features each)

**Phase 1: trust (the problems in §1)**

| Release | Contents |
|---|---|
| **0.5.0** | **A smaller installer** (see the second round). **Notebook export that runs**: each analysis's code uses its own data sets, exclusions and options; missing values written as valid Python; unsupported analyses marked as a report snapshot; the test **executes** the notebook. **Import accounting**: no silent cuts: a file over the limits says so and offers the part to load; every import reports rows, columns, sheets loaded and skipped. |
| **0.5.1** | **Legends that follow data sets, not their names** (moved over from old files where the match is clear). **Fit status on every fit**: starting values used, how it stopped, whether the uncertainty is usable ("converged, but standard errors unavailable: try other starting values"), automatic starting values for your own equations, and **Try Several Starts**. |

**Phase 2: the reproducible study (the main difference)**

| Release | Contents |
|---|---|
| **0.5.2** | **Study bundle**: File › Export Study (.zip): the project, its inputs (or references with checksums), a manifest (versions, every analysis's settings, data sets, ranges, exclusions, starting values, seeds), results in full precision (.csv/.json) and the figures. **Replay Study**: opens a bundle, reruns everything and shows a check list (matches, differences, missing inputs); the same from a command line for automation. |
| **0.5.3** | **Mapping by role**: templates and batch bind columns by role, name, unit and aliases, with a preview per file; ambiguous files stop with a reason; a per-file status table (done, skipped, failed, why); a clear rule for workbooks with several sheets. |

**Phase 3: module workflows (one shared contract, one task at a time)**

| Release | Contents |
|---|---|
| **0.5.4** | Engineering & Materials › **Compare Tensile Tests**: specimens from files, load–extension with geometry or stress–strain, units, the modulus range and offset-yield method shown, a status per specimen, overlaid curves, results table, bundle. |
| **0.5.5** | Life Sciences › **Compare Dose–Response Curves**: groups and replicates, normalisation, log dose, shared or free parameters, comparison of EC50s, figure, bundle (the second use of the same contract). |
| **0.5.6** | Analytical Chemistry (new module) › **Calibration and Unknowns**: standards, blanks, weighting, range checks, concentrations of unknowns with intervals, LOD/LOQ. |
| **0.5.7** | Quality › **Assess a Process**: subgroups and order, rules, control chart, capability histogram, probability plot and capability summary on one page, with how the limits were derived. |
| **0.5.8** | Astronomy (new module) › **Analyze a Light Curve**: time conventions, uncertainties and flags, periodogram, phase folding. |

**Phase 4: statistics depth**

| Release | Contents |
|---|---|
| **0.5.9** | ANOVA without equal SDs followed by **Games-Howell, Tamhane T2 and Dunnett T3**; **N-way ANOVA** with effect sizes; **compact letters** (a, b, ab) over bars and boxes; a **results table under the graph**. |
| **0.5.10** | Fit precision: **asymmetric (profile) intervals**, **Hougaard's skewness**, runs and replicates tests, **robust fitting** with outlier detection, compare a parameter between data sets, the intersection of two lines. |
| **0.5.11** | **Simulation**: simulate a table from a model with noise; **Monte Carlo** of any analysis (power, coverage); bootstrap intervals; PCA **parallel analysis** and PC regression. |
| **0.5.12** | **Time series**: autocorrelation, ARIMA fitting and forecast with intervals, seasonal decomposition. |

**Phase 5: fitting depth**

| Release | Contents |
|---|---|
| **0.5.13** | Fit **differential equations** (kinetics, growth, pharmacokinetics), **piecewise (segmented)** fits with fitted breakpoints, **convolution** fits (a model convolved with an instrument response), **fit and rank** many models in one step (AICc table). |
| **0.5.14** | The model library from 60 to **about 120**, in categories, each with a picture and its reference. |

**Phase 6: graphs**

| Release | Contents |
|---|---|
| **0.5.15** | D50: **marginal plots**, scatter matrix, **kernel density**, ridgeline, 2D density, **raincloud** (half violin, box and points). |
| **0.5.16** | D51: **heat map with dendrograms**, correlation plot, third and fourth Y axes, **linked cursors across panels** (values read at one X on every panel), parallel coordinates, wind rose. |
| **0.5.17** | **Venn diagrams**, Taylor diagrams, **3D parametric functions**, 3D ribbons and walls, stacked 3D layers (a surface over its contour map). |

**Phase 6b: from the answers (new libraries)**

| Release | Contents |
|---|---|
| **0.5.18** | **Machine learning** (scikit-learn): classification (support vector machines, random forests) with cross-validation and a confusion matrix; neural-network and random-forest regression with held-out error; redundancy analysis. |
| **0.5.19** | **HDF5 and NetCDF import** (h5py, netCDF4): browse the file's groups and variables, pick what to load, keep its metadata (units, attributes) with the table. |

**Phase 7: delivery and checks** (alongside): an **export gallery** test (SVG/PDF/TIFF size, fonts, text, vector and pixel
layers, panel letters and legends checked in the files); an installed-application smoke test; the NIST and R
reference cases extended (poor starting values, ill-defined fits).

## 4. Questions

1. **Order.** (a) as above: trust → reproducible study → module workflows → statistics → fitting → graphs (recommended); (b) features first (phases 4–6), the study and workflows after; (c) another order.
2. **Command line.** A `DatumPlot --replay study.zip` (and `--run`) for automation and CI: (a) yes, in 0.5.2 (recommended); (b) only in the window.
3. **New libraries** (each adds to the installer): (a) only where needed and small: statsmodels already covers time series, SciPy covers ODEs; no machine learning library (recommended); (b) also scikit-learn (~40 MB) for classification and neural-network regression (a later release); (c) also HDF5/NetCDF readers (h5py, netCDF4, ~15 MB) for instrument files.
4. **Modules.** (a) the five workflows as listed, new modules Analytical Chemistry and Astronomy included (recommended); (b) only the three existing modules for now; (c) another choice.
5. **Old legends and fits.** Legend settings from 0.4.81–0.4.84 files are moved to the new data-set identity where the match is clear and dropped otherwise (with a note): (a) yes (recommended); (b) keep both ways.
