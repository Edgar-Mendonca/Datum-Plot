# Datum Plot after 0.1.0: the full feature catalogue, Python, fast updates

Status: **answered (session 3) — 0.1.1 built; the detailed 0.2 plan is [PLAN-0.2.0.md](PLAN-0.2.0.md) (session 4).** The answers and the new release order are in §10; they replace §7. The catalogue in §4 is mirrored in the app (`ui/src/features.ts`, Help › Roadmap) with the release numbers of §10.

This follows the family pattern: feedback → diagnosis → proposal → size → questions. §4 is the full catalogue of what Datum Plot will do: every feature gets an ID (A1, B12…) and a release, so we can tick them off one by one.

---

## 1. Your feedback on 0.1.0 (24 Oct 2026)

1. **First start:** quick, about 3–6 seconds. **Install:** under a minute. After start the app is very fast and feels optimised: keep it that way.
2. **Graph font:** the text in the graph shows in Arial, as intended (that is what "Arial" in my list meant: the font matplotlib uses for the graph's text).
3. **Copy Picture does not work.**
4. **Updates are slow:** every update downloads the whole installer, Python included.
5. There is too little in the app to evaluate yet. Brainstorm first: put the full list of features on the table, say what Datum Plot will do, then build them in steps.
6. You asked how the graph is made (see §2).

## 2. How a graph is made today (in plain words)

```mermaid
sequenceDiagram
  participant W as Window (what you see)
  participant R as Rust (the app's core)
  participant P as Python (numpy · SciPy · matplotlib)
  W->>R: you type 2.5 in a cell
  R->>R: checks it, stores it, adds an undo step
  W->>R: "draw graph 2"
  R->>P: the table's numbers + the graph's settings
  P->>P: SciPy/numpy: mean, SD, SEM, CI per X<br/>matplotlib: draws the figure
  P-->>R: the picture (SVG) + where the axes and legend are
  R-->>W: shows it; hover and double-click use those positions
```

- **matplotlib draws every graph**, on screen and in every export (PNG, TIFF, SVG, PDF, EPS). What you see is exactly what you export.
- **Python runs inside the app**: a small Python program (`py/worker.py`) starts with Datum Plot and waits for requests. Nothing is installed on your PC apart from the app.
- **Rust keeps the project**: tables, graphs, undo, files. It never calculates statistics.
- A redraw takes about 15 ms after start-up, which is why typing a value updates the graph almost at once.

## 3. Diagnosis

### 3.1 Copy Picture
`graph.tsx` uses the browser clipboard (`navigator.clipboard.write`). On Windows, Tauri 2 serves the window from `http://tauri.localhost`. That is not a "secure" address, so WebView2 switches the clipboard API off and the copy fails (it worked in the Linux test browser, which is why the tests did not catch it). The same problem affects Paste Special's fallback and the header-code copy on the Print page.
**Fix (0.1.1):** Rust puts the picture on the Windows clipboard itself (`tauri-plugin-clipboard-manager`, image + text), so it no longer depends on the browser. Documents and slides then paste it as a picture. Add an in-app test for the command, and you check it in a document.

### 3.2 Slow updates
The 0.1.0 installer is 55 MB because 50 MB of it is Python and its libraries, and every update repeats that download even when Python did not change. The app itself (Rust + window + our Python code) is about 4 MB.
**Fix (0.1.1): ship Python separately ("runtime pack").**

| | Today | Proposed |
| --- | --- | --- |
| First install | `DatumPlot-0.1.0-setup.exe`, 55 MB | `DatumPlot-x.y.z-setup.exe` with the runtime inside (same as today, about 55–80 MB) |
| Update when only Datum Plot changed | 55 MB | **about 4 MB** (`DatumPlot-x.y.z-update.exe`, app only) |
| Update when Python libraries changed (rare: new library, new versions) | 55 MB | the small update + `DatumPlot-runtime-N.zip` once |

- The runtime lives in `%LOCALAPPDATA%\com.edgarmendonca.datumplot\runtime\N\` (outside the program folder, so app updates never touch it). `N` is a runtime number that only changes when `py/requirements.txt` changes.
- Each release publishes `runtime.json` (number, size, SHA-256). The updater downloads the runtime zip only when the number is new, checks its SHA-256, unpacks it beside the old one, switches, then deletes the old one. If anything fails the old runtime stays.
- Our own Python code (`py/datum`) stays inside the small app update, because it changes with every release.
- Update now shows both steps with progress ("Downloading Datum Plot 4 MB… Downloading the Python runtime 62 MB (only this time)…").

### 3.3 Other findings while reviewing 0.1.0
- If Python ever hangs (rather than crashes), the app waits. Add a timeout and restart (0.1.1).
- Format Graph's data set table needs a horizontal scrollbar on smaller screens (seen in your screenshot); move colour, size and line to a per-data-set row editor (0.1.1).
- The graph shows at 150 % zoom by default; add "fit to window" and remember the zoom (0.1.1).

---

## 4. The feature catalogue

Releases: **0.1.1** fixes and fast updates · **0.2** compare groups · **0.3** curve fitting and regression · **0.4** two factors, interactive graphs, layouts · **0.5** survival, nested, many variables · **0.6** worksheets, 3D and signals · **0.7** Python scripting and automation · **1.0** stable. ✅ = in 0.1.0.

### A. Data tables and data entry

| ID | Feature | What it means | Release |
| --- | --- | --- | --- |
| A1 | XY table | X + data sets with replicates or mean/SD/SEM/N | ✅ |
| A2 | Column table | One group per column, values down (or mean/SD/N) — for t-tests and one-way ANOVA | ✅ 0.2.2 |
| A3 | Grouped table | Rows × data sets with replicates — two-way ANOVA, grouped bars | ✅ 0.2.3 |
| A4 | Contingency table | Counts in rows × columns — chi-square, Fisher | ✅ 0.2.4 |
| A5 | Survival table | Time + event/censored per group — Kaplan-Meier | ✅ 0.2.16 |
| A6 | Parts of whole | Values that make a whole — pie, donut, 100 % stacked | ✅ 0.2.5 |
| A7 | Multiple variables | One row per subject, many columns (numbers and text) — multiple/logistic regression, correlation matrix, PCA | ✅ 0.2.14 |
| A8 | Nested table | Sub-columns within groups (cells within animals) — nested t-test/ANOVA | ✅ 0.2.17 |
| A9 | Worksheet | Free columns with roles (X, Y, Z, error, label), long name, units, comments, sparklines | ✅ 0.2.20 (X, Y, Y error, not plotted; Z with matrices, text labels and sparklines later) |
| A10 | Matrix | A Z grid for heat maps, contours, 3D surfaces | ✅ 0.2.21 |
| A11 | Column formulas | "Set column values" with formulas, e.g. `log10(A)`, `(B - mean(B)) / sd(B)`, evaluated by numpy | ✅ 0.2.20 |
| A12 | Import CSV / TXT / XLSX | With a preview: delimiter, header rows, which columns go where | 0.1.1 |
| A13 | Import `.pzfx` | Tables, titles and replicates from .pzfx projects | ✅ 0.2.22 |
| A14 | Instrument and plate import | Plate readers (96/384 wells) with a plate map of samples, standards and blanks; spectra folders | ✅ 0.2.22 (plate blocks as grouped tables, several runs at once; plate maps later) |
| A15 | Transforms | New linked table: log, ln, reciprocal, normalise (0–100 %), subtract baseline, row means, transpose, remove blanks, fractions of total | ✅ 0.2.2 |
| A16 | Exclude, outlier flags | Exclude by hand ✅; flag outliers found by ROUT/Grubbs and exclude them in one click | 0.2 |
| A17 | Sort, find, filter | Sort rows by X, find values, hide rows by a rule | ✅ 0.2.2 |
| A18 | Data checks | Warn about text in number cells, empty X, too few replicates, duplicated X | ✅ 0.2.2 |

### B. Analyses (Python: SciPy, statsmodels, lmfit, lifelines)

| ID | Feature | Python library | Release |
| --- | --- | --- | --- |
| B1 | Descriptive statistics: n, mean, SD, SEM, CI, median, quartiles, min/max, CV, geometric mean, skewness, kurtosis | numpy, scipy.stats | 0.2 |
| B2 | Normality: Shapiro-Wilk, D'Agostino-Pearson, Anderson-Darling, Kolmogorov-Smirnov; QQ plot | scipy.stats | 0.2 |
| B3 | Outliers: Grubbs, ROUT (Q = 1 %) | own code on numpy (ROUT on the curve fit) | 0.2 |
| B4 | t-tests: unpaired (Student, Welch), paired, one-sample, ratio paired; multiple t-tests with FDR | scipy.stats, statsmodels | ✅ 0.2.2 |
| B5 | Nonparametric: Mann-Whitney, Wilcoxon, Kolmogorov-Smirnov, Kruskal-Wallis + Dunn, Friedman + Dunn | scipy.stats, scikit-posthocs | ✅ 0.2.2 |
| B6 | One-way ANOVA: ordinary, Welch, Brown-Forsythe, repeated measures (+ Greenhouse-Geisser) | scipy.stats, statsmodels | ✅ 0.2.2 |
| B7 | Multiple comparisons: Tukey, Dunnett, Šidák, Bonferroni, Holm-Šidák, Fisher LSD, Dunn; test for trend | scipy.stats, statsmodels, scikit-posthocs | ✅ 0.2.2 |
| B8 | Effect sizes with 95 % CI: mean difference, Cohen's d, Hedges' g, η², ω² | numpy, scipy (bootstrap) | ✅ 0.2.2 |
| B9 | Linear regression: slope, intercept, R², CIs, runs test, compare slopes and intercepts, through origin, Deming | scipy.stats, statsmodels | 0.3 |
| B38 | IC50 / EC50: dose-response (4PL as drc LL.4; uneven CI from log X50; 3 or 4 parameters; log10 X; normalising; pIC50) | ✅ 0.4.11 |
| B39 | Compare IC50s: extra sum-of-squares F test, ratios | ✅ 0.4.12 |
| B10 | Nonlinear curve fitting: bounds, fixed and shared parameters, weighting, CIs (asymptotic and profile), robust fit | **lmfit** (on scipy.optimize) | 0.3 |
| B11 | Model library: dose-response 3/4/5-parameter, Hill, binding (one site, two sites, competition), enzyme kinetics (Michaelis-Menten, substrate inhibition, allosteric), exponential growth/decay 1–2 phases, Gaussian, Lorentzian, Voigt, logistic, Gompertz, polynomial 1–6, sine, power, user equations | lmfit models + ours | 0.3 |
| B12 | Global fitting, compare models (extra sum-of-squares F test, AICc), compare a parameter between data sets | lmfit, scipy | ✅ 0.2.2 |
| B13 | Interpolate unknowns from a standard curve (ELISA, BCA, qPCR) | lmfit, numpy | 0.3 |
| B14 | Area under the curve, derivatives, integrals, smoothing (Savitzky-Golay, LOWESS) | numpy, scipy.signal, statsmodels | ✅ 0.2.2 |
| B15 | Two-way ANOVA (ordinary; repeated measures and mixed models moved to B32 in session 10: they had been marked done but only one-way repeated measures was built) | statsmodels | ✅ 0.2.3 |
| B16 | Correlation: Pearson, Spearman, Kendall, matrix, partial | scipy.stats, pandas | ✅ 0.2.2 |
| B17 | Contingency: chi-square (Yates), Fisher's exact, relative risk, odds ratio, sensitivity/specificity, McNemar | scipy.stats, statsmodels | ✅ 0.2.4 |
| B18 | ROC curves and AUC, Bland-Altman | numpy, scipy | ✅ 0.2.6 |
| B19 | Survival: Kaplan-Meier, log-rank, Gehan-Breslow-Wilcoxon, median survival, hazard ratio, Cox regression | statsmodels | ✅ 0.2.16 (Kaplan-Meier, median with CI, log-rank, Cox hazard ratios; Gehan-Breslow-Wilcoxon later) |
| B20 | Nested t-test, nested one-way ANOVA (mixed models) | statsmodels | ✅ 0.2.17 |
| B21 | Multiple linear, logistic and Poisson regression | statsmodels | ✅ 0.2.14 |
| B22 | PCA, clustering (hierarchical, k-means) | numpy SVD, scipy.cluster | ✅ 0.2.15 |
| B23 | Power and sample size (t-tests, ANOVA, proportions) | statsmodels.stats.power | ✅ 0.2.2 |
| B24 | Peak analysis: baseline, find peaks, areas, multi-peak fit | scipy.signal, lmfit | ✅ 0.2.18 |
| B25 | Signal processing: FFT, filters, convolution, resampling, interpolation | numpy.fft, scipy.signal | ✅ 0.2.18 (spectrum, Butterworth filters, resampling; convolution later) |
| B26 | Surface fitting (Z = f(X, Y)), implicit fits | statsmodels, scipy | ✅ 0.2.21 (plane, quadratic, cubic, 2D Gaussian; implicit fits later) |
| B27 | Tensile test analysis: modulus, 0.2 % offset yield, UTS, elongation, toughness (added session 4) | numpy, scipy | ✅ 0.2.2 |
| B28 | Arrhenius / activation energy (added session 4) | scipy | 0.2 |
| B29 | Weibull analysis of strength (added session 4) | scipy | ✅ 0.2.2 |
| B30 | Fatigue S–N curves, Basquin fit (added session 4) | scipy | ✅ 0.2.19 |
| B31 | DSC/TGA peak areas and onsets (added session 4) | scipy | ✅ 0.2.19 |

### C. Results: how answers are shown

| ID | Feature | Release |
| --- | --- | --- |
| C1 | Results sheets in the navigator, linked to their table: change a value and the result updates (the linked chain) | 0.2 |
| C2 | Tabs per result: Summary, Details, Multiple comparisons, Descriptive, Normality, Residuals | 0.2 |
| C3 | **Explain panel**: the question asked, the answer in one sentence, assumption checks (✓/⚠) and what to do if one fails | 0.2 |
| C4 | **Test chooser**: 3–4 questions (groups, paired, normal, what you want to know) open the right analysis | ✅ 0.2.2 |
| C5 | **Methods and legend text** ready to paste into a paper, with the software version | 0.2 |
| C6 | P-value styles (four-star, APA, NEJM, exact) and decimal places | 0.2 |
| C7 | Copy results to spreadsheets and documents, export as XLSX | 0.2 |
| C8 | "Show as Python code": the exact numpy/SciPy code that reproduces a result, so a reviewer can check it | 0.3 |
| C11 | Brackets per graph: which pairs and stars or P values, per analysis, in Format Graph › Graph › Analyses (#51) | ✅ 0.4.7 |
| C10 | Analyses on each graph: Format Graph › Graph lists them; an analysis the table already has opens instead of copying (#39) | ✅ 0.4.2 |
| C9 | Analysis checklist warnings (too few values, unequal variances, outliers found) | 0.2 |

### D. Graphs (matplotlib)

| ID | Feature | Release |
| --- | --- | --- |
| D1 | XY: points, lines, means ± SD/SEM/CI/range, every replicate, log axes, journal sizes | ✅ |
| D2 | Column graphs: scatter dot plot (mean/median lines), bar ± error, box (Tukey, min–max, percentiles), violin, swarm/beeswarm, before–after, estimation plot (Gardner-Altman, Cumming) | ✅ 0.2.2 |
| D3 | **Significance brackets** with stars or P values, placed automatically from the analysis and updated with it | ✅ 0.2.2 |
| D4 | Histogram, cumulative distribution, KDE, QQ plot | ✅ 0.2.2 |
| D5 | Fitted curves with confidence and prediction bands, residual plots | 0.3 |
| D6 | Grouped bars (interleaved, separated, stacked), grouped scatter, heat map | ✅ 0.2.3 |
| D7 | Pie, donut, 100 % stacked bars | ✅ 0.2.5 |
| D8 | Axis breaks (one or more), double Y axis, top/right axes, reverse, probability and reciprocal scales | ✅ 0.2.7 |
| D9 | Survival curves with censor ticks and the number-at-risk table | ✅ 0.2.16 (curves, censor ticks, CI band; the number-at-risk table later) |
| D10 | Volcano, forest, bubble, Bland-Altman, ROC | ✅ 0.2.6 |
| D11 | Contour, 3D surface and scatter, polar, ternary, waterfall, vector field, radar | ✅ 0.2.21 (contour, heat map, 3D surface and wireframe, polar; 3D scatter, ternary, waterfall, vector field and radar later) |
| D12 | Multi-panel graphs (stacked, 2×2, 3×3), insets, layers with linked axes | ✅ 0.2.12 |
| D13 | **Graph styles and themes**: open axes, framed box, Nature, Science, Cell, ACS, IEEE, presentation, greyscale; save your own | ✅ 0.2.2 |
| D14 | **Copy look**: apply one graph's formatting to others | ✅ 0.2.2 |
| D15 | Text, arrows, lines, boxes, images on the graph; Greek letters, sub/superscripts, simple LaTeX in titles (matplotlib mathtext) | ✅ 0.2.8 |
| D16 | Colour schemes: Okabe-Ito ✅, viridis family, greyscale, custom palettes; colour-blind preview | ✅ 0.2.2 |
| D17 | Large data (1 million points) with fast decimation for screen | ✅ 0.2.22 (200 000 points: draw 1.4 s, 75 kB) |

### E. Working with the graph on screen

| ID | Feature | Release |
| --- | --- | --- |
| E1 | Hover values, crosshair, double-click to format ✅ | ✅ |
| E2 | **Click to select any part** (title, axis, tick labels, legend, one data set, one point): matplotlib reports where each element is, the window highlights it and the ribbon/Format pane shows its settings | ✅ 0.2.9 |
| E3 | Drag the legend, titles and annotations; edit text in place | ✅ 0.2.9 |
| E4 | Zoom and pan the plot (box zoom, wheel), reset | ✅ 0.2.9 |
| E5 | Region of interest: drag a box to get statistics, area, a quick fit or peaks for just that region | ✅ 0.2.22 |
| E6 | Exclude points from the graph (click a point → exclude it in the table) | ✅ 0.2.9 |
| E7 | Undo every graph change ✅; graph thumbnails in the navigator | ✅ 0.2.2 |

### F. Layouts and figures for papers

| ID | Feature | Release |
| --- | --- | --- |
| F1 | Layout pages: several graphs, tables, text and pictures on a page; panel letters A, B, C; align and distribute | ✅ 0.2.11 |
| F2 | Figure sizes for journals; export a whole layout as one PDF/TIFF/SVG (drawn by matplotlib at real size) | ✅ 0.2.11 |
| F3 | Poster and slide templates | ✅ 0.2.22 |

### G. Export and sharing

| ID | Feature | Release |
| --- | --- | --- |
| G1 | PNG, TIFF, SVG, PDF, EPS export ✅ | ✅ |
| G2 | **Copy picture that works on Windows** (PNG through Rust), copy as SVG for documents and slides | 0.1.1 |
| G3 | TIFF in CMYK and LZW for journals; colour profile | ✅ 0.2.11 |
| G4 | Batch export: every graph in the project at once | ✅ 0.2.2 |
| G5 | **Slides (.pptx)**: one slide per graph; **report (.docx)**: graphs, results tables and methods text | ✅ 0.2.22 (python-pptx, python-docx) |
| G6 | Export tables and results to a workbook (.xlsx) | ✅ 0.2.2 |

### H. Python inside: scripting and extending

| ID | Feature | Release |
| --- | --- | --- |
| H1 | **Python console** in the app: tables are numpy/pandas objects (`T["Growth"]`), results and graphs too; run code, plot with matplotlib into the project | ✅ 0.2.23 |
| H2 | Your own analyses written in Python, kept with the app (never in projects) | ✅ 0.2.23 |
| H3 | Analysis templates: run the same analyses and graphs on new data with one click | ✅ 0.2.23 |
| H4 | Batch processing: a folder of files → one table, analysis and graph each, plus a summary | ✅ 0.2.23 |
| H5 | Notebook export (`.ipynb`) of a project's analyses | ✅ 0.2.23 |

### I. Speed, size and reliability

| ID | Feature | Release |
| --- | --- | --- |
| I1 | **Separate Python runtime** so updates are about 4 MB (§3.2) | 0.1.1 |
| I2 | Worker timeout and restart; a "Restart the engine" button | 0.1.1 |
| I3 | Second worker for long analyses (fits, bootstraps) so drawing never waits | ✅ 0.2.2 |
| I4 | Results and graph caches; nothing recalculated twice | ✅ graphs, 0.2 results |
| I5 | Start-up under 3 s: load Python libraries lazily (SciPy modules only when used) | 0.1.1 |
| I6 | Code signing (no SmartScreen warning), signed updates, crash reports | 0.6 |

### J. Learning and help

| ID | Feature | Release |
| --- | --- | --- |
| J1 | Getting Started, Glossary, Shortcuts ✅ | ✅ |
| J2 | A sample project for every analysis (Home › Samples), with the reason the analysis was chosen | ✅ 0.2.2 |
| J3 | Statistics guide: which test when, what P values and CIs mean, common mistakes | ✅ 0.2.2 |
| J4 | Validation page: Help › Verification runs the NIST Statistical Reference Datasets (83 cases) through the analyses, each value compared with its certified answer, with a report and a CI gate (PLAN-0.6.40). | ✅ 0.7.0 |
| J5 | ? help: a small ? beside each tool opens a card saying what it is for and how to use it; Help › What Is This Tool? lists every card (all Datum apps; ✅ 0.2.1) | 0.2.1 |
| G7 | OpenDocument export: workbooks (.ods), documents (.odt), slides (.odp) | ✅ 0.3.3 |
| G9 | Embedded graphs (Windows OLE): Copy Embedded, double-click in a document to edit, Update | ✅ 0.3.18 |
| G8 | Copy Linked: a graph kept as a picture beside the project, redrawn at every save, for slides and documents that link to it | 0.3.4, **removed in 0.3.5** (too awkward; the user decided against linking) |
| B32 | Repeated measures and mixed-effects two-way ANOVA (rows, data sets or both; missing values) | ✅ 0.3.5 |
| B33 | Multiple t-tests with false discovery rate | ✅ 0.3.6 |
| D18 | Volcano plots | ✅ 0.3.6 |
| D19 | Ternary, waterfall, radar and bubble graphs | ✅ 0.3.7 |
| D20 | Vector fields and 3D scatter | ✅ 0.3.8 |
| B34 | Three-way ANOVA, ANCOVA, kappa, McNemar, bootstrap CIs, spline fits | ✅ 0.3.9 |
| B35 | Control charts and design of experiments | ✅ 0.3.10 |
| B36 | Wavelets and spectrograms (Morlet scalogram with cone of influence, short-time Fourier spectrogram, ridge table) | ✅ 0.4.0 |
| E8 | Graph digitizer (two marks per axis, linear or log, several curves, tilt-tolerant) | ✅ 0.4.1 |
| E9 | Image tools (profiles and measurements on images) | 1.0 |
| B37 | Bayesian tests: Bayes factors beside the P values of t-tests, one-way ANOVA (independent groups) and correlation | ✅ 0.4.4 |
| I7 | Mac and Linux versions | 0.4.18 (on hold; modules first) |
| A19 | Dates and times: the X column as dates (days since 1970), typed and pasted in many forms, shown as chosen, date axes, fits per day, real dates in workbooks, Datum Plan's hand-off | ✅ 0.3.11 |
| A20 | Dates, second step: offer dates on paste and import, axis steps, lines at a date, date functions in formulas, intercepts as dates | ✅ 0.3.12 |
| A21 | Long column titles wrap onto up to three lines | ✅ 0.3.12 |
| D21 | Median error bars: median with IQR, range or 95% CI | ✅ 0.3.12 |
| J6 | The Datum Plot Guide: PDF in English, Simplified Chinese and French, numbered screenshots, Help › Guide downloads and checks it | ✅ 0.3.2 |
| J7 | Medical and engineering samples: survival study, method comparison, diagnostic test, response surface, polar pattern | ✅ 0.3.2 |
| J9 | Starts and copies: empty project start (opens on Home), duplicate a table alone or with its family, layouts copied and exported from the navigator | ✅ 0.3.15 |
| D26 | Automatic error bars from the scheme on bar, box and violin graphs; group lines in Data Sets (#43, second round) | ✅ 0.4.3 |
| D27 | Your style for new graphs (data-set look in saved styles; Options › Style for new graphs); several data sets at once; typed strengths (#46) | ✅ 0.4.9 (typed strengths 0.4.8) |
| D30 | Grouped box plots and violins; rows shown, hidden and ordered (#60) | ✅ 0.4.16 |
| D31 | Fill patterns (#59) | ✅ 0.4.17 |
| E10 | Enter confirms a value and keeps Format Graph and the other live windows open (#64) | ✅ 0.4.18 |
| D32 | Pattern strength and thickness (#63) | ✅ 0.4.18 |
| A25 | Show Only This Family from graphs and results; a table's new name carried to its graphs and results (#62) | ✅ 0.4.18 |
| C12 | Brackets across rows: two-way ANOVA comparisons within rows, within data sets or both, brackets between any two cells, stacked above the data (#61) | ✅ 0.4.19 |
| E11 | Hover a replicate: its value and place in the table (#65) | ✅ 0.4.19 |
| B40 | The Comparisons page: what to compare on a live diagram (rows, data sets, every cell, main effects), every pair / against a control / chosen pairs; one- and two-way ANOVA (#61) | ✅ 0.4.20 |
| J10 | The Analyze Data window: search, grouped list, data sets, explanation with a picture, tabbed options (#61) | ✅ 0.4.21 |
| J11 | Analyze tab: analyses that do not fit the open table greyed out, with a note (#73) | ✅ 0.4.38 |
| C13 | What will be done, in plain words, in the ANOVA windows; the repeated-measures layout picture (#61 video) | ✅ 0.4.22 |
| B41 | Residual plots (residuals, spread, normal QQ) for one- and two-way ANOVA; the false discovery rate as a correction (#61 video) | ✅ 0.4.22 |
| J11 | Recently used analyses in Analyze Data (#61 video) | ✅ 0.4.22 |
| B42 | Two-way comparisons from the model's predicted means (also main effects only, unequal n), with predicted means, SE, t and df; differences first minus second (#67) | ✅ 0.4.23 |
| D33 | Whiskers of box plots: min–max (default), Tukey, percentiles; error-bar settings hidden for box plots and violins (#66) | ✅ 0.4.24 |
| D34 | Legend with one data set (#74), off by default | ✅ 0.4.37 |
| D35 | Grouped graphs arranged by data set (#72) | ✅ 0.4.39 |
| D36 | Number formats and reversed axes | ✅ 0.4.40 |
| D37 | Bar width and the gap between groups | ✅ 0.4.40 |
| D38 | Horizontal bars | ✅ 0.4.41 |
| D39 | Values on bars | ✅ 0.4.41 |
| D40 | Grouped before–after (each subject joined across rows) | ✅ 0.4.42 |
| D41 | Shaded error bands on XY graphs | ✅ 0.4.42 |
| D42 | Number at risk under survival curves | ✅ 0.4.43 |
| D43 | Estimation plot (a t-test's difference with its CI) | ✅ 0.4.43 |
| J12 | AI Link: the user's own AI assistant (MCP) reads and changes the open project; tables, values, items, undo (PLAN-0.4.44) | ✅ 0.4.44 |
| J13 | AI Link: analyses and results; column formulas; one catalogue of analyses for the window and the tools | ✅ 0.4.45 |
| J14 | AI Link: graphs (format by name, see the picture, export) | ✅ 0.4.46 |
| J15 | AI Link: every command (layouts, import, export, templates) | ✅ 0.4.47 |
| J16 | AI Link without the window (.dplot files) | later, when asked |
| K1 | Modules: switch on the tools of your field, at the first start and in Options (PLAN-0.4.48) | ✅ 0.4.48 |
| D46 | Better 3D: light shading, surfaces from scattered XYZ points, contour shadows on the walls | ✅ 0.4.49 |
| D47 | More 3D: lines and trajectories, 3D bars, several surfaces in one plot | ✅ 0.4.50 |
| D48 | Interactive 3D viewer (WebGL): rotate, zoom, pan; the angle saved to the graph | ✅ 0.4.51 |
| D49 | 3D examples (eight samples), the 3D waterfall and Graph Tools › 3D (PLAN-0.4.52) | ✅ 0.4.52 |
| I9 | Home with pictures: New, Examples (pictures of each sample's graph, chips by field), Recent (PLAN-0.4.52) | ✅ 0.4.53 |
| I10 | A fuller Data tab, Layout Tools tab, Save As and undo steps (PLAN-0.4.52; a Table Tools tab was left out: the fuller Data tab already holds its tools) | ✅ 0.4.54 |
| K2 | One Modules tab in the ribbon (PLAN-0.4.52) | ✅ 0.4.55 |
| B44 | Curve fits with limits on parameters (at least, at most), weights 1/Y (Poisson) and 1/SD², and the prediction band. (PLAN-0.4.56) | ✅ 0.4.56 |
| B45 | About 60 fitting models in categories, a picker with each formula and picture, and your own functions saved for reuse. (PLAN-0.4.56) | ✅ 0.4.57 |
| B46 | Orthogonal distance fits when X has errors too, and implicit equations f(X, Y) = 0 such as circles and ellipses. (PLAN-0.4.56) | ✅ 0.4.62 |
| B47 | Baselines by asymmetric least squares, rolling ball, or anchor points found automatically and dragged on the graph; subtract into a new table. (PLAN-0.4.56) | ✅ 0.4.64 |
| B48 | Fit several peaks at once, each with its own shape (Gaussian, Lorentzian, Voigt, pseudo-Voigt, EMG, Pearson VII…), with fixed, shared and limited parameters. (PLAN-0.4.56) | ✅ 0.4.65 |
| E12 | A region you move and resize on the graph with live statistics, integral, quick fit, quick peaks and FFT; Keep makes it an analysis. (PLAN-0.4.56) | ✅ 0.4.66 |
| B49 | Envelope, correlation, convolution and deconvolution, power spectral density, signal-to-noise, rise and fall time, more filters. (PLAN-0.4.56) | ✅ 0.4.67 |
| A28 | Stack and unstack (wide and long), split by a group, reduce rows, remove duplicates, fill gaps. (PLAN-0.4.56) | ✅ 0.4.68 |
| A29 | Row and column statistics, pivot tables, joining tables by a key column, filters by conditions. (PLAN-0.4.56) | ✅ 0.4.69 |
| A30 | Gridding scattered XYZ points, transpose, flip, rotate, expand, shrink, crop, and profiles along a line. (PLAN-0.4.56) | ✅ 0.4.70 |
| B50 | Fit normal, log-normal, Weibull, gamma and other distributions, with probability and Q–Q plots and goodness-of-fit tests; partial correlation. (PLAN-0.4.56) | ✅ 0.4.71 |
| B51 | MANOVA, discriminant analysis, factor analysis and stepwise regression. (PLAN-0.4.56) | ✅ 0.4.75 |
| B51d | Discriminant analysis (as R's MASS::lda): coefficients, proportion of trace, the classification table. | ✅ 0.4.75 |
| B51f | Factor analysis by maximum likelihood with varimax rotation (as R's factanal). | ✅ 0.4.75 |
| B51s | Stepwise regression by AIC, forward, backward or both (as R's step), in Multiple regression. | ✅ 0.4.75 |
| D50 | Scatter plots with histograms or box plots on the edges, a scatter matrix, ridgeline and 2D density plots. (PLAN-0.4.56) | ✅ 0.5.15 |
| D51 | Third and fourth Y axes, linked axes across panels, parallel coordinates, wind rose, heat map with a dendrogram. (PLAN-0.4.56) | ✅ 0.5.16 |
| D52 | An example, New or Open asks to save the open project's changes; framed axes with breaks draw no ticks on hidden spines; minor ticks on 3D axes; Ctrl+= / − / 0 and Ctrl+scroll zoom a layout. (testers, 2026-12-08) | ✅ 0.4.58 |
| D53 | Tick length and width (major and minor), minor ticks as a number between majors or every step, axis line width; X axis breaks on tables of many variables. (testers, 2026-12-08) | ✅ 0.4.59 |
| D54 | Reverse any colour map, more colour maps, and the colour bar's place (right, left, top, bottom or none), length, thickness and title. (testers, 2026-12-08) | ✅ 0.4.60 |
| D55 | Heat maps and other heavy layers drawn as pixels at the export DPI inside vector files (off unless turned on); import a .mplstyle file as a graph style that wins over every other setting. (testers, 2026-12-08) | ✅ 0.4.61 |
| D56 | Testers' fixes (GitHub #78, #79, #80, #82, #84 first part): layouts with a colour-bar width; on 3D graphs the Graph page's ticks and axes set the 3D axes, and every colour-bar setting (its ticks too) is on Data Sets; the colour bar's gap from the plot (mm, negative is closer) and places inside the plot; axis titles centred on the whole broken axis; a style file's tick sides kept on broken axes. (testers, 2026-12-11) | ✅ 0.4.72 |
| D57 | Gridline width, colour and opacity; minor gridlines (3D too); each side of the frame on or off with its own ticks and tick direction (in, out, both) (GitHub #81, #83). (testers, 2026-12-11) | ✅ 0.4.73 |
| D58 | Your own settings win over a style or .mplstyle file, which fills only what you left at its default; a per-graph switch lets the style win (GitHub #84). (testers, 2026-12-11) | ✅ 0.4.74 |
| D59 | Testers' fixes (GitHub #85–#88): broken axes keep each part's share (0.4.72's centred title took the room), Reverse turns a broken axis as a whole, the graph title centred over an X break, break marks in the axis lines' width and colour. (testers, 2026-12-11) | ✅ 0.4.76 |
| D60 | Testers' fixes (GitHub #89, #80, #90): colour-bar gradients as vector shapes (pixels only with Rasterize), a colour bar's direction (horizontal or vertical) in the automatic place or inside the plot, a layout's panel order from a panel's menu (Earlier / Later in Order, Letters by Position) and new layouts in the navigator's order. (testers, 2026-12-11) | ✅ 0.4.77 |
| D61 | Testers' fix (GitHub #91): `mine` reaches the data sets ("sets.<n>.color/fill/edge/size/width"), so a style file's colour cycle, line width and symbol size leave what you set on a data set alone. (testers, 2026-12-11) | ✅ 0.4.78 |
| D62 | Testers' fixes (GitHub #94, #95, #97, #99): 3D subtitles (text2D), the title's pad grows with a wrapped subtitle, graph zoom 50–400 % from the keys and the wheel, titles wrapped to both parts of an X break (reversed too) with $…$ measured as mathtext and never split. (testers, 2026-12-13) | ✅ 0.4.79 |
| D63 | Testers' fixes (GitHub #92, #93, #98): mean/SD/N data sets take "mean, SD, N" formulas (Op::Formula `subs`), another data set's broken formula no longer blocks yours; the render sends each part of a broken axis (`parts`, `span`) for the cursor; the right Y axis draws only its right side and follows Frame sides › right. (testers, 2026-12-13) | ✅ 0.4.80 |
| D64 | Legend manager I (GitHub #96, PLAN-0.4.81): Format Graph › Legend with each entry (shown, its own text, order), title, columns, frame, a Custom place; layout insets without the white card. (testers, 2026-12-13) | ✅ 0.4.81 |
| D65 | Legend manager II (GitHub #96): your own entries from a builder (line, symbol, both, box with a pattern, bold text heading from the left edge), with a preview; edited and removed from the Legend page. (testers, 2026-12-13) | ✅ 0.4.82 |
| D66 | Legend manager III (GitHub #96): up to six legends on one graph (an entry's `group`, `legend.more` with title, place, columns, frame), and dragging any legend on the graph to a Custom place. (testers, 2026-12-13) | ✅ 0.4.83 |
| D67 | Text styling (GitHub #96): **bold**, *italic*, ^superscript^ and ~subscript~ typed in any text, drawn as math text in the graph's font; $…$ equations as before. (testers, 2026-12-13) | ✅ 0.4.84 |
| I11 | A lighter installer (PLAN-0.5.0): The Python libraries packed so the installer compresses them at once and shipped compiled only: a smaller download and less disk; every sample project runs on the shipped Python before each release. | ✅ 0.5.0 |
| H6 | Notebooks that run (PLAN-0.5.0): Each analysis's code in an exported notebook gets the data sets it used (excluded values left out); code that cannot run on them is shown as a sketch; missing values written as Python can read them; the tests run every notebook. | ✅ 0.5.0 |
| I12 | Import accounting (PLAN-0.5.0): No file is cut without a word: each import says how many rows and columns the file has and what was left out; Import Several Files reports each file (sheets left out, files skipped). | ✅ 0.5.0 |
| D68 | Legends that follow data sets (PLAN-0.5.0): Legend settings stay with their data set when it is renamed or moved; older files keep working. | ✅ 0.5.1 |
| B52 | Honest fit status (PLAN-0.5.0): Every fit says how it stopped and whether its uncertainty is usable; automatic starting values for your own equations; Try Several Starts. | ✅ 0.5.1 |
| G10 | Study bundle and replay (PLAN-0.5.0): Export Study: the project, its inputs, every setting and version, full-precision results and figures in one file; Replay Study reruns it and lists what matches, from the window, a command line or the AI Link. | ✅ 0.5.2 |
| A31 | Columns by meaning (PLAN-0.5.0): Templates and batch find columns by role, name and unit (with a preview), stop with a reason when unsure, and show a status per file. | ✅ 0.5.3 |
| K3 | Compare Tensile Tests (PLAN-0.5.0): Engineering & Materials: specimens from files, modulus range and offset yield shown, a status per specimen, overlaid curves, a results table and a study bundle. | ✅ 0.5.4 |
| K4 | Compare Dose–Response Curves (PLAN-0.5.0): Life Sciences: groups and replicates, normalisation, log dose, shared or free parameters, EC50s compared. | ✅ 0.5.5 |
| K5 | Calibration and Unknowns (PLAN-0.5.0): Analytical Chemistry: standards and blanks, weighting, range checks, unknowns with intervals, LOD and LOQ. | ✅ 0.5.6 |
| K6 | Assess a Process (PLAN-0.5.0): Quality: control chart, capability histogram, probability plot and capability summary on one page, with how the limits were derived. | ✅ 0.5.7 |
| K7 | Analyze a Light Curve (PLAN-0.5.0): Astronomy: times, uncertainties and flags, a periodogram and phase folding. | ✅ 0.5.8 |
| B53 | More ANOVA follow-ups (PLAN-0.5.0): Games-Howell, Tamhane T2 and Dunnett T3 without equal SDs; ANOVA with any number of factors and effect sizes; compact letters over bars; a results table under the graph. | ✅ 0.5.9 |
| B54 | Fit precision (PLAN-0.5.0): Asymmetric (profile) intervals, Hougaard's skewness, runs and replicates tests, robust fits with outliers, a parameter compared between data sets, where two lines cross. | ✅ 0.5.10 |
| B55 | Simulation and resampling (PLAN-0.5.0): Simulate a table from a model; Monte Carlo of an analysis; bootstrap intervals; PCA parallel analysis. | ✅ 0.5.11 |
| B56 | Time series (PLAN-0.5.0): Autocorrelation, ARIMA fits and forecasts with intervals, seasonal decomposition. | ✅ 0.5.12 |
| B57 | Differential-equation and piecewise fits (PLAN-0.5.0): Fit differential equations, piecewise fits with fitted breakpoints, convolution fits; fit and rank many models at once. | ✅ 0.5.13 |
| B58 | About 120 fitting models (PLAN-0.5.0): The model library doubled, in categories, each with its picture and reference. | ✅ 0.5.14 |
| D69 | Venn and Taylor diagrams, more 3D (PLAN-0.5.0): Venn and Taylor diagrams, 3D parametric surfaces, 3D ribbons and walls, a surface over its contour map. | ✅ 0.5.17 |
| D70 | A better colour picker (PLAN-0.5.18): One colour picker everywhere: a spectrum, hue and opacity, HEX and RGB, the scheme's colours, recent and saved colours, and a pipette that takes a colour from anywhere on the screen. | ✅ 0.5.18 |
| D71 | Legend markers (PLAN-0.5.18): Custom entries preview their symbol; one rule for unfilled markers, with a marker face colour; legends over the whole of a broken axis. | ✅ 0.5.19 |
| D72 | Broken axes with a right Y axis and notes (PLAN-0.5.18): A right Y axis keeps axis breaks; notes on broken axes drawn over the whole plot in data units. | ✅ 0.5.20 |
| D73 | 3D axes (PLAN-0.5.18): A Z Axis page, major tick spacing and minor tick length in 3D, long 3D titles kept inside layout panels. | ✅ 0.5.21 |
| D74 | Colour bar range and Z at the cursor (PLAN-0.5.18): The colour bar's range and what happens beyond it, triangle ends, and the Z value at the cursor on heat and contour maps. | ✅ 0.5.22 |
| J17 | Ribbon, dialogs and layouts (PLAN-0.5.18): Ribbon tiles with long labels, group titles level with their first row, each layout's own zoom, layout text size, rotation and font. | ✅ 0.5.23 |
| J18 | The window in five languages (PLAN-0.6.0): English, Simplified Chinese, Japanese, French and Spanish, chosen in Options or on the View tab; statistical terms stay English with their meaning in a tip. | ✅ 0.6.0 |
| B59 | Machine learning: classification (PLAN-0.5.24): Support vector machines, random forests and k-nearest neighbours with cross-validation, a confusion matrix, which predictors matter and decision regions. | ✅ 0.6.1 |
| B60 | Machine learning: regression and redundancy analysis (PLAN-0.5.24): Random-forest and neural-network regression with cross-validated error, redundancy analysis with a triplot, and predictions for new rows. | ✅ 0.6.2 |
| B61 | Nonlinear regression with several X variables (PLAN-0.7.1): Multiple regression › Nonlinear, your equation in Y (or a function of Y) and X1, X2 …; NIST's Nelson case on Help › Verification. | ✅ 0.7.1 |
| B62 | Bayesian estimate of a mean and SD (PLAN-0.7.1): Descriptive statistics › Bayesian, the exact posterior under the noninformative prior; NIST's six MCMC cases on Help › Verification. | ✅ 0.7.2 |
| J19 | Testers' fixes (GitHub #114, #108, #2): the screen pipette on its own hook thread (no lag; Esc and a right-click give up without reaching the window; buttons swallowed in pairs), a symbol fill for your own legend entries, dialog buttons and fallbacks translated. | ✅ 0.6.3 |
| J20 | Testers' fixes (GitHub #116, #117, #120, PLAN-0.6.4): a line at X on the right part of a broken X axis; legends on broken axes placed alike in layouts and graphs; the linked cursor on every flat XY graph, its button shown on. | ✅ 0.6.4 |
| J21 | Testers' fixes (GitHub #115, #119, PLAN-0.6.4): line style and width for annotation lines, boxes and arrows; 3D ticks following the tick direction, starting at the axis line. | ✅ 0.6.5 |
| J22 | Layout fonts and faster layouts (GitHub #118, #121, PLAN-0.6.4): the layout's font or each graph's own, a default for new layouts, only changed panels redrawn. | ✅ 0.6.6 |
| A32 | HDF5 and NetCDF import (PLAN-0.5.0): Browse an HDF5 or NetCDF file, choose what to load, and keep its units and labels. | ✅ 0.6.7 |
| J23 | Testers' fixes: the pipette (GitHub #114, third round): Esc read from the keyboard and from the window, the window's crosshair, tips and hovers off while picking. | ✅ 0.6.8 |
| J24 | Testers' fixes (GitHub #125, #115, #120, PLAN-0.6.9): dragging in the navigator, a note's line settings side by side, the linked cursor on broken axes. | ✅ 0.6.9 |
| D75 | Tick label formats (GitHub #124, PLAN-0.6.9): divide by a factor, multiples of π, engineering prefixes, decimals. | ✅ 0.6.10 |
| A33 | Change a table's type (GitHub #122, PLAN-0.6.9). | ✅ 0.6.11 |
| D76 | Options for matrix graphs (GitHub #123, PLAN-0.6.9): a Plot page in place of Data Sets; a matrix's X and Y values. | ✅ 0.6.12 |
| D78 | Options for 3D points and lines (GitHub #123, PLAN-0.6.9): a Plot page for 3D scatter, 3D lines and surfaces from points. | ✅ 0.6.13 |
| D79 | Options for the other many-variables graphs (GitHub #123, PLAN-0.6.9): bubble, ternary, vector, correlation, parallel coordinates… | ✅ 0.6.14 |
| J25 | Testers' fixes (GitHub #126, #127, #128): Esc closes the top window wherever the keyboard is and stops Region Tools and Zoom to a Box; ribbon tool tabs side by side; a region's rectangle follows its edges. | ✅ 0.6.16 |
| D80 | Notes above or below the data, a layout's font size (GitHub #129, #118): each note above or below the data and reordered; a layout's own font size and a default for new layouts. | ✅ 0.6.17 |
| J26 | Testers' fixes (GitHub #131, #134, #144, PLAN-0.6.18): settings that failed or were ignored; the legend's size. | ✅ 0.6.18 |
| J27 | Testers' fixes (GitHub #133, #132, PLAN-0.6.18): every graph inside its picture; the Taylor diagram. | ✅ 0.6.19 |
| J28 | Testers' fixes (GitHub #130, #143, PLAN-0.6.18): formulas kept by Change Table Type; the AI Link complete. | ✅ 0.6.20 |
| J29 | Testers' asks (GitHub #136, #137, PLAN-0.6.18): variable roles on graphs of many variables; series lists under the Plot page. | ✅ 0.6.21 |
| J30 | Testers' asks (GitHub #135 part 1, PLAN-0.6.18): Plot pages for the 2D density, clustered heat map, correlation plot and wind rose; colour bar number formats; normalised Taylor diagrams. | ✅ 0.6.22 |
| J31 | Testers' asks (GitHub #135 part 2, PLAN-0.6.18): options for Venn diagrams, estimation plots, 3D ribbons and walls and parametric surfaces. | ✅ 0.6.23 |
| J32 | Testers' asks (GitHub #138, PLAN-0.6.18): column graphs (the ignored settings, then point spread, violins, notches, joining lines, densities). | ✅ 0.6.24 |
| J33 | Testers' asks (GitHub #139, PLAN-0.6.18): grouped graphs (the ignored settings, then the gap inside groups, stacks, heat maps, radar, 3D bars). | ✅ 0.6.25 |
| J34 | Testers' asks (GitHub #140, PLAN-0.6.18): parts of a whole (slices list, labels, shape, small slices). | ✅ 0.6.26 |
| J35 | Testers' asks (GitHub #141, PLAN-0.6.18): XY graphs (line styles and shapes, fills, waterfall, polar). | ✅ 0.6.27 |
| J36 | Testers' asks (GitHub #142, PLAN-0.6.18): many-variable and matrix graphs (3D titles, scatter matrix, bubbles, vectors, contour levels). | ✅ 0.6.28 |
| J37 | Testers' follow-ups (GitHub #133, #144): legends on broken axes and small graphs; the size of significance text. | ✅ 0.6.29 |
| J38 | Testers' asks (GitHub #138, #136, PLAN-0.6.30): column graphs I (symbols, mean line, values on bars, box details); opacity per series. | ✅ 0.6.30 |
| J39 | Testers' asks (GitHub #138, PLAN-0.6.30): column graphs II (violins, before–after, raincloud, ridgeline, densities). | ✅ 0.6.31 |
| J40 | Testers' asks (GitHub #139, #140, PLAN-0.6.30): grouped graphs and pies (colour by row, lines apart, segment labels, label sizes, radar symbols and band, 3D bar depth, parts bar width, nested rings). | ✅ 0.6.32 |
| J41 | Testers' asks (GitHub #141, PLAN-0.6.30): XY and survival (fill between curves, waterfall shift and scale bar, polar radius title, censor marks, proportion scale, median lines, band opacity). | ✅ 0.6.33 |
| J42 | Testers' asks (GitHub #142, PLAN-0.6.30): many variables (ternary colour, names, grid, scale, joining; 3D scatter shadows and drop plane; 3D line groups, ends, arrows; margins' size, bins, colour). | ✅ 0.6.34 |
| J43 | Testers' asks (GitHub #142, PLAN-0.6.30): matrices (contour smoothing and labels; heat map decimals, size, square cells, log scale, centre; 3D box size, Z exaggeration, walls; surface contours and light). | ✅ 0.6.35 |
| J44 | Testers' asks (GitHub #145–#148, PLAN-0.6.36): engineering and π axis numbers kept; data sets from other tables with every column and their automatic colours; tab group headlines. | ✅ 0.6.36 |
| J45 | Testers' asks (GitHub #149, #150, PLAN-0.6.36): smooth touchpad zoom; a layout's font size as the least size of 3D graphs' text too, and the menu saying so. | ✅ 0.6.37 |
| J46 | Testers' asks (GitHub #149, #151, #153, #154, PLAN-0.6.38): save before updating; zoomed graphs beside Format Graph; contour lines hidden by their surface; WebView2's pinch on. | ✅ 0.6.38 |
| J47 | Tester's idea (GitHub #155, PLAN-0.6.40): a colour map for each of several surfaces from points, with a colour bar each. | ✅ 0.6.43 |
| J48 | Testers' asks (GitHub #152, PLAN-0.6.38): memory use in the status bar. | ✅ 0.6.39 |
| J49 | Independent review of 0.6.39 (PLAN-0.6.40): correct numbers (FFT Nyquist, strict study replay, DSC units, entered SD and N, TGA labels, infinity). | ✅ 0.6.40 |
| J50 | Independent review of 0.6.39 (PLAN-0.6.40): full-precision results beside the text (DP-011); one value has no SD, SEM, CI (DP-006). | ✅ 0.6.41 |
| J51 | Independent review of 0.6.39 (PLAN-0.6.40, DP-032): surface contour lines on a bounded grid, with the grid lines and local gaps. | ✅ 0.6.42 |
| J52 | NIST/SEMATECH e-Handbook worked examples, tests and summaries (PLAN-0.7.1 Part 2): eleven cases on Help › Verification; F test of variances, Bartlett's and Brown-Forsythe statistics, Grubbs' G by step, a runs test. | ✅ 0.7.3 |
| J53 | NIST/SEMATECH e-Handbook case studies (PLAN-0.7.1 Part 2): eight univariate case studies of 1.4.2 on Help › Verification; the 95% CI of the SD, the normal PPCC, ties at the median in the runs test. | ✅ 0.7.4 |
| J54 | Quadratic calibration intervals and power weights (PLAN-0.7.1 Part 2, e-Handbook 4.6): the interval for a quadratic calibration's unknowns, weights 1/X^k; the load cell and Alaska pipeline on Help › Verification. | ✅ 0.7.5 |
| J55 | NIST e-Handbook designed experiments (PLAN-0.7.1 Part 2, 5.4.7): full factorial, fractional factorial with centre points, response surface on Help › Verification; Factorial design coefficients, N-way ANOVA fit table. | ✅ 0.7.6 |
| J56 | Tolerance intervals, fatigue-life distributions, ARIMA drift (PLAN-0.7.1 Part 2): normal tolerance intervals, Birnbaum-Saunders and 3-parameter Weibull, ARIMA drift; the e-Handbook's fatigue life, aerosol ARIMA and tolerance factors on Help › Verification. | ✅ 0.7.7 |
| D77 | Data from other tables on one graph (the user, PLAN-0.6.9): data sets of other XY tables, each with its own X. | ✅ 0.6.15 |
| D44 | Three-way graphs (panels by a third factor) | later |
| D45 | Floating bars (minimum to maximum) | later |
| A26 | Decimal commas when typing or pasting (#68) | ✅ 0.4.25 |
| C14 | Four stars (P ≤ 0.0001) as a choice; ≤ thresholds (#69) | ✅ 0.4.25 |
| C15 | ROC: the AUC's CI by DeLong (default) or Hanley & McNeil, with a ? | ✅ 0.4.31 |
| C16 | Bland-Altman ratios from logs (recommended) or the plain mean, with a ? | ✅ 0.4.32 |
| C17 | Spearman's P exact (AS 89, default) or from the t distribution, with a ? | ✅ 0.4.33 |
| C18 | S–N line by ASTM E739 (log N on log S, default) or log S on log N, with a ? | ✅ 0.4.34 |
| C19 | Exact P values of rank tests (MW, Wilcoxon, KS with ties, Kendall) as R, or the approximation, with a ? | ✅ 0.4.35 |
| A27 | Ctrl+T: Paste Transposed (#70) | ✅ 0.4.25 |
| B43 | Brown-Forsythe ANOVA as most programs report it, and Mehrotra's version; ? explaining each one-way ANOVA | ✅ 0.4.27 |
| D28 | Label angles and text sizes (#55) | ✅ 0.4.13 |
| D29 | Titles: the graph's name, a subtitle, long titles wrap (#56) | ✅ 0.4.14 |
| D25 | Symbols and error bars on their own: symbols' Filled, strengths of borders and symbol fills, error-bar colour, legend borders, legends with an axis break (#40–#43) | ✅ 0.4.2 |
| D24 | Colours of bars and symbols: each on its own, Automatic, Reset all colours, symbol borders, fill strength | ✅ 0.3.21 |
| D23 | Breaks and legends: the share of the axis each side of a break takes, ticks beyond it; group legends on column graphs | ✅ 0.3.20 |
| D22 | A graph's own order of data sets; fill and border colours for bars, boxes and violins | ✅ 0.3.15 |
| A23 | Navigator colours: item fill, folder colour, shaded folder contents (#44) | ✅ 0.4.8 |
| A24 | Drag to reorder the navigator; right-click › Move Up / Move Down (#44) | ✅ 0.4.10 |
| A22 | Organising the navigator: multiple selection, folders, coloured names, a family view | ✅ 0.3.16 |
| I8 | Smaller screens: ribbon groups fold into named buttons; the File page and Home fit small windows | ✅ 0.3.17 |
| J8 | A tidier Home: three blank starts (XY table and graph, XY table, column table) and a Samples folder under headings | ✅ 0.3.13 |

---

## 5. Python libraries to add, and the size

| Library | For | Licence | Installed size (about) | When |
| --- | --- | --- | --- | --- |
| numpy, SciPy, matplotlib | everything so far | BSD / PSF | 229 MB with Python | ✅ |
| pandas | import, tables in the console, needed by statsmodels and lifelines | BSD | +60 MB | 0.1.1 (import) |
| openpyxl | .xlsx import and export | MIT | +5 MB | 0.1.1 |
| statsmodels | ANOVA (RM, two-way, mixed), regression, power, multiple comparisons | BSD | +40 MB | 0.2 |
| scikit-posthocs | Dunn and other post-hoc tests | MIT | +1 MB | 0.2 |
| lmfit | nonlinear curve fitting with parameters, bounds, global fits, CIs | BSD | +3 MB | 0.3 |
| lifelines | survival analysis | MIT | +5 MB | 0.5 |
| pybaselines | spectra baselines | BSD | +3 MB | 0.6 |
| python-pptx, python-docx | Slides (.pptx) and Document (.docx) export | MIT | +5 MB | 0.7 |

- Total about 350 MB installed, a download of about 90 MB **once** (the runtime pack), then about 4 MB per update.
- Left out on purpose: **pingouin** (GPL licence, cannot ship inside an MIT app), **scikit-learn** (large; PCA and clustering are easy with numpy/SciPy), **seaborn** (we draw with matplotlib directly, in our own style).

## 6. Architecture changes

- **Results** become a third kind of item: `Analysis { id, kind, input table, data sets, options }` in `crates/core` (Rust stores settings only), computed by `py/datum/analyses/*.py` and cached by revision. Graphs can draw from a table or from a result (fitted curves, brackets).
- **Python package layout** grows into modules: `stats.py`, `tests_group.py` (t-tests, ANOVA, post hoc), `fit.py` + `models.py` (lmfit), `survival.py`, `signal.py`, `io.py` (CSV/XLSX/pzfx), `graph/` (one module per graph family), `explain.py` (plain-language text), each with tests against R values.
- **Element geometry** (for E2–E4): matplotlib returns the bounding box of every artist with an id (`axis.x.title`, `set.1.points`, `legend`), so the window can select, drag and edit.
- **Runtime pack** (I1): `runtime.json` + the updater change in `update.rs`; `py.rs` looks for the runtime in the data folder first.

## 7. Release plan

| Version | Theme | Contents (IDs) | Size |
| --- | --- | --- | --- |
| **0.1.1** | Fix and speed | G2 Copy Picture, I1 small updates (runtime pack), I2 timeout/restart, I5 faster start, A12 CSV/XLSX import, Format Graph pane tidy, fit-to-window zoom | small |
| **0.2.0** | Compare groups | A2 Column table, A15–A18, B1–B8, C1–C7 + C9, D2–D4, D13, D14, D16, E7, G4, G6, J2–J3 | big |
| **0.3.0** | Curve fitting and regression | B9–B14, C8, D5, I3 | big |
| **0.4.0** | Two factors, interactive graphs, layouts | A3, A4, A6, A13, B15–B18, D6–D8, D10, D15, E2–E4, E6, F1–F2, G3 | big |
| **0.5.0** | Survival, nested, many variables | A5, A7, A8, B19–B23, D9, D10 | medium |
| **0.6.0** | Worksheets, 3D and signals | A9–A11, A14, B24–B26, D11, D12, D17, E5, F3, I6 | big |
| **0.7.0** | Python scripting and automation | H1–H5, G5 | medium |
| **1.0.0** | Stable | J4, user guide, polishing | — |

Each big release can go out in betas (0.2.0-beta.1, …) through the opt-in beta channel, so you can review step by step.

## 8. Ideas that set Datum Plot apart

1. **One click from data to paper**: table → analysis chosen by the test chooser → graph with brackets → methods and legend text → layout → PDF/TIFF at journal size.
2. **Explain everything**: every result says in plain words what it means and whether its assumptions hold.
3. **Reproducible**: every result can show the Python code that reproduces it; every statistic is validated against R.
4. **Python when you want it**: a console and your own analyses, without leaving the app or installing anything.
5. **Small updates, fast app**: a 4 MB update and a graph redraw in ~15 ms.

## 9. Questions for you

1. **Order:** after 0.1.1, which first: **0.2 compare groups** (t-tests, ANOVA, column graphs, brackets — the core of guided statistics) or **0.3 curve fitting** (dose-response, standard curves, kinetics)? What do you use most?
2. **Your field** (or your users'): biology/pharma, chemistry, engineering, physics? This decides the samples and the order of the worksheet and signal features.
3. **0.1.1 scope:** OK as listed (Copy Picture, small updates with the runtime pack, CSV/XLSX import, timeouts, faster start)?
4. **Libraries and size:** OK to add pandas, openpyxl, statsmodels, scikit-posthocs, lmfit, lifelines (about 350 MB installed, about 90 MB once, then about 4 MB per update)?
5. **Results:** results sheets with tabs plus the Explain panel (my proposal)?
6. **P values:** default four-star style (ns, *, **, ***, ****) or APA (*, **, ***)?
7. **Python console (H1):** important to you early, or fine in 0.7?
8. **Interactive graph editing (E2–E4: click, drag, edit in place):** keep in 0.4, or earlier?
9. **`.pzfx` import:** do you have `.pzfx` files to move over? Then it can come earlier.
10. Anything missing from the catalogue that you use in other graphing and statistics apps every day?

---

## 10. Answers (session 3, 24 Oct 2026) and the new order

The user answered in one message: no `.pzfx` files; nothing missing from the catalogue; their background is **materials science R&D (now project management)**, with a lot of **linear regression and statistical analysis of many data points**. "Build the app first: lay out the whole UI with every feature in place, then build feature by feature, so it is easier to see and understand." The other questions were left to us; decided as follows.

| # | Question | Decision |
| --- | --- | --- |
| 1 | Order | **Statistics and regression first (0.2)**, comparing groups second (0.3) — the user's own work is regression-heavy. |
| 2 | Field | Materials science and engineering first: samples for tensile tests, Arrhenius plots, calibration lines, XRD/spectra (J2, B24). |
| 3 | 0.1.1 scope | As proposed, **plus the full UI laid out**: every catalogue feature reachable now, planned ones dimmed and explaining when they come. |
| 4 | Libraries | Yes; each one is added in the release that first needs it (openpyxl in 0.1.1; statsmodels and lmfit in 0.2; …). |
| 5 | Results | Results sheets with tabs plus the Explain panel. |
| 6 | P values | **Exact P values with APA stars** by default (engineering and materials journals); four-star and others as options. |
| 7 | Python console | 0.7. |
| 8 | Graph editing | 0.4. |
| 9 | `.pzfx` | No `.pzfx` files: moved to 0.6. |
| 10 | Missing | Nothing. |

### Release order (replaces §7)

| Version | Theme | Catalogue IDs |
| --- | --- | --- |
| **0.1.1** ✅ | Fixes, fast updates, import, full layout | A12, G2, I1, I2; galleries, Roadmap, planned commands |
| **0.2.0** | Statistics and regression | A15–A18, B1–B3, B9–B14, C1–C9, D4, D5, D13, D14, D16, G4, G6, I3, J2, J3 |
| 0.3.0 | Compare groups | A2, B4–B8, D2, D3, E7 |
| 0.4.0 | Two factors, interactive graphs, layouts | A3, A4, A6, B15–B18, D6–D8, D10, D15, E2–E4, E6, F1, F2, G3 |
| 0.5.0 | Survival, nested, many variables | A5, A7, A8, B19–B23, D9 |
| 0.6.0 | Worksheets, 3D and signals | A9–A11, A13, A14, B24–B26, D11, D12, D17, E5, F3, I6 |
| 0.7.0 | Python scripting and automation | H1–H5, G5 |
| 1.0.0 | Stable | J4 |


## 11. Big builds (session 7, 25 Oct 2026)

After 0.2.0 the user asked for bigger releases: "complete the application with all the pending… build around 10 to 15 features at a time", then "complete 0.2.1 and 0.2.2 together, as one version". Meanwhile 0.2.1 shipped "? help beside the tools" (J5) from another session, so the big build is **0.2.2** and the numbers stay consecutive.

| Release | Theme | Features |
| --- | --- | --- |
| **0.2.2** ✅ | Statistics and regression complete, compare groups, materials, styles, export | A2, A15, A17, A18, B4–B8, B12, B14, B16, B23, B27, B29, C4, D2, D3, D4, D13, D14, D16, E7, G4, G6, I3, J2, J3 (28) |
| 0.2.3 | Two factors and counts | A3, A4, A6, B15, B17, B18, D6, D7, D8, D10 |
| 0.2.4 | Interactive graphs and layouts | D12, D15, E2, E3, E4, E6, F1, F2, G3 |
| 0.2.5 | Survival, nested, many variables | A5, A7, A8, B19, B20, B21, B22, D9 |
| 0.2.6 | Worksheets, 3D and signals | A9, A10, A11, B24, B25, B26, B30, B31, D11, D17, E5 |
| 0.2.7 | Python scripting and automation | A13, A14, F3, G5, H1–H5 |
| 1.0 | Stable | I6, J4 |


## 12. Small steps (session 8, 27 Oct 2026)

The user: "this is a very big gap and we are short of tokens… break it into very small steps, many small versions, and complete as much as possible this week." The 49 remaining features, one to four per release (replaces the groups in §11 after 0.2.2):

| Release | Features |
| --- | --- |
| **0.2.3** ✅ | Grouped table (A3), two-way ANOVA (B15), grouped bars and heat map (D6) |
| **0.2.4** ✅ | Contingency table (A4), chi-square and Fisher (B17) |
| **0.2.5** ✅ | Parts of whole (A6), pie and donut (D7) |
| **0.2.6** ✅ | ROC and Bland-Altman (B18), special graphs (D10: Bland-Altman, ROC, forest; volcano and bubble later) |
| **0.2.7** ✅ | Axis breaks and a second Y axis (D8) |
| **0.2.8** ✅ | Annotations (D15) |
| **0.2.9** ✅ | Select, drag and edit (E2, E3), zoom and pan (E4), exclude from the graph (E6) |
| **0.2.10** ✅ | Users' requests (session 8): new tables open at once, Remove Data Set, Significance offers t-test/ANOVA/nonparametric, empty data sets left out, X axis breaks |
| **0.2.11** ✅ | Layouts (F1), journal figures (F2), TIFF for journals (G3) |
| **0.2.12** ✅ | Multi-panel figures (D12) |
| **0.2.13** ✅ | Security: `zip` 2 → 9.1.3 (RUSTSEC-2026-0367/0368/0369), `deny.toml` and the cargo-deny CI job (FAMILY §11), reported by Datum Sim |
| **0.2.14** ✅ | Many variables (A7), multiple, logistic and Poisson regression (B21) |
| **0.2.15** ✅ | PCA and clustering (B22) |
| **0.2.16** ✅ | Survival table (A5), analysis (B19), curves (D9) |
| **0.2.17** ✅ | Nested table (A8) and tests (B20) |
| **0.2.18** ✅ | Peaks (B24), signal processing (B25) |
| **0.2.19** ✅ | DSC/TGA (B31), S–N curves (B30) |
| **0.2.20** ✅ | Worksheet (A9), column formulas (A11) |
| **0.2.21** ✅ | Users' requests (session 8, second round): axis breaks on column/grouped/nested graphs, no × in headings, resizable columns saved in the project, empty data sets dimmed and unticked in dialogs; Matrix (A10), 3D/contour/polar (D11), surface fits (B26) |
| **0.2.22** ✅ | Large data (D17), region tools (E5), .pzfx import (A13), instrument import (A14), slides and reports (G5), posters (F3) — combined at the user's request |
| **0.2.23** ✅ | Python console (H1), own analyses (H2), templates (H3), batch (H4), notebooks (H5); security, robustness and hardening review |
| **0.3.0** ✅ | The full check: security, robustness, reliability, hardening tests and speed (no new features; FAMILY §11) |
| **0.3.1** ✅ | Publisher "Datum" (family rule) |
| **0.3.2** ✅ | The guide in three languages (J6), five new samples (J7), the installer keeps a custom install folder after the publisher change |
| **0.3.3** ✅ | Testers' requests: colour schemes beside the graph with colour-blind-safe labels, OpenDocument export (G7), plain names for file types |
| **0.3.4** ✅ | Copy Linked (G8; removed in 0.3.5) |
| **0.3.5** ✅ | Repeated measures and mixed-effects two-way ANOVA (B32); Copy Linked removed |
| **0.3.6** ✅ | Multiple t-tests (B33) and volcano plots (D18) |
| **0.3.7** ✅ | Ternary, waterfall, radar and bubble graphs (D19) |
| **0.3.8** ✅ | Vector fields and 3D scatter (D20) |
| **0.3.9** ✅ | More statistics: three-way ANOVA, ANCOVA, kappa, McNemar, bootstrap CIs, spline fits (B34) |
| **0.3.10** ✅ | Control charts and design of experiments (B35) |
| **0.3.11** ✅ | Dates and times (A19) |
| **0.3.12** ✅ | Dates, second step (A20); testers' fixes: median error bars (D21), long titles (A21), Enter keeps names, one Format Graph window, right-click opens the axis clicked |
| **0.3.13** ✅ | A tidier Home: three blank starts and a Samples folder (J8), a user's request |
| **0.3.14** ✅ | Users' fixes: Error Bars keep Each Replicate, crowded dots squeezed evenly, previews under graph names, Format Graph follows the graph shown, the graph's name above it |
| **0.3.15** ✅ | Users' requests (GitHub #20–#33): start-up crash fixed and an empty start, layouts delete/copy/export, significance per graph, duplicates with results or table only, graph ＋ menu, preview menus, data-set order and fill colours (D22, J9), a wider panel |
| **0.3.16** ✅ | Organising the navigator (A22; GitHub #31, #32) |
| **0.3.17** ✅ | Smaller screens (I8; GitHub #9) |
| **0.3.18** ✅ | Embedded graphs (G9; GitHub #12): Copy Embedded, edit in Datum Plot from a document, Update |
| **0.3.19** ✅ | Embedded graphs, first fix from testing: the window a document opens shows the graph and its Update bar (it showed Home) |
| **0.3.20** ✅ | Users' requests (GitHub #34–#36): Ctrl+Z/Ctrl+Y with Format Graph open, column-graph legends, the axis break's position and ticks (D23) |
| **0.3.21** ✅ | Colours of bars and symbols (D24; GitHub #38) |
| **0.4.0** ✅ | Wavelets and spectrograms (B36); the user started the 0.4 series here |
| **0.4.1** ✅ | Graph digitizer (E8); image tools moved to E9 |
| **0.4.2** ✅ | Testers' requests #39–#43: symbols and error bars on their own (D25), analyses on each graph (C10) |
| **0.4.3** ✅ | Error bars from the scheme, clearer Data Sets (D26; #43) |
| **0.4.4** ✅ | Bayesian tests (B37) |
| **0.4.5** ✅ | Fix: one-way ANOVA with a Bayes factor ("math domain error"), a t-test takes two data sets (GitHub #50) |
| **0.4.6** ✅ | Fixes: many significance brackets stay readable (GitHub #52); resize columns from their titles (#49) |
| **0.4.7** ✅ | Brackets per graph (C11; GitHub #51) |
| **0.4.8** ✅ | Format Graph on the Graph tab, duplicates on the Format tab only (#45); folder and item colours, folder shading (A23, #44); typed strengths (#46) |
| **0.4.9** ✅ | Your style for new graphs; several data sets at once (D27, #46) |
| **0.4.10** ✅ | Drag to reorder the navigator (A24, #44) |
| **0.4.11** ✅ | IC50 / EC50 (B38; GitHub #53) |
| **0.4.12** ✅ | Compare IC50s (B39); equal values centred on their column (GitHub #54) |
| **0.4.13** ✅ | Label angles and text sizes (D28; GitHub #55) |
| **0.4.14** ✅ | Titles: the graph's name, a subtitle, long titles wrap (D29; #56) |
| **0.4.15** ✅ | Fixes: the colour scheme box (GitHub #57), colour pop-ups after moving Format Graph (#58) |
| **0.4.16** ✅ | Grouped box plots and violins; rows on grouped graphs (D30; #60) |
| **0.4.17** ✅ | Fill patterns (D31; #59) |
| **0.4.18** ✅ | Testers' fixes: Enter keeps Format Graph open (E10; #64), pattern strength and thickness (D32; #63), families and names (A25; #62) |
| **0.4.19** ✅ | Brackets across rows (C12; #61); hover a replicate (E11; #65) |
| **0.4.20** ✅ | The Comparisons page with diagrams (B40; #61) |
| **0.4.21** ✅ | The Analyze Data window (J10; #61) |
| **0.4.23** ✅ | Comparisons from the model's predicted means, first minus second (B42; #67) |
| **0.4.24** ✅ | Whiskers of box plots (D33; #66) |
| **0.4.47** ✅ | AI Link: every command (J15): `list_templates`, `apply_template`, `add_layout`, `get_layout`, `set_layout`, `see_layout`, `export_layout`, `results_to_table`, `import_file`, `import_files`, `export_project`, `export_all_graphs`, `new_project`, `open_project` (45 tools) |
| **0.4.46** ✅ | AI Link: graphs (J14): `get_graph`, `add_graph`, `set_graph` (settings by name, checked against `crates/core/src/graph_settings.json`), `see_graph` (a PNG as image content), `export_graph`; prompt prepare_figure |
| **0.4.45** ✅ | AI Link: analyses and results (J13): `list_analysis_kinds`, `list_analyses`, `add_analysis`, `set_analysis`, `get_results`, `list_fit_models`, `set_formula`; prompts analyse_table, check_assumptions; `crates/core/src/analyses.json` |
| **0.4.44** ✅ | AI Link (J12): Tools › AI Link, the `--mcp` bridge, Add to Claude Desktop (.mcpb), 19 tools (PLAN-0.4.44, `docs/AI-TOOLS.md`) |
| **0.4.43** ✅ | Number at risk (D42); estimation plots (D43). The four releases of the graph-options comparison are done; three-way graphs and floating bars (D44–D45) wait |
| **0.4.42** ✅ | Each subject joined across rows (D40); shaded error bands (D41) |
| **0.4.41** ✅ | Horizontal bars (D38); values on bars (D39) |
| **0.4.40** ✅ | Number formats and reversed axes (D36); bar width and gaps (D37) |
| **0.4.39** ✅ | Grouped graphs arranged by row or by data set (D35; #72); plan for the graph-options comparison in PLAN-0.4.39 |
| **0.4.38** ✅ | The Analyze tab greys out analyses meant for another kind of table, with a note (J11; #73); the Analyze window's suggestions for worksheets |
| **0.4.37** ✅ | Testers' fixes: long titles no longer run off narrow graphs (#75); more room between stacked brackets (#76); a legend with one data set when asked (D34; #74) |
| **0.4.36** ✅ | Full check, step 4 (the window): stars and P values on 300 column and 150 grouped graphs equal the analyses' and sit over the right pairs; the results sheet shows the engine's text exactly; an edit recomputes; a slower earlier reply no longer replaces a newer result; two-way ANOVA falls back from Tukey |
| **0.4.35** ✅ | Full check, step 3: about 7 500 random data sets through 16 analyses against R; exact rank tests (C19); KS with ties fixed; Wilcoxon's W; Dunnett repeatable; clear messages for Welch with a constant group, polynomials on too few X values and perfect separation |
| **0.4.34** ✅ | Full check, steps 2b–2c: line through the origin, polynomials, unknowns, fixed parameters, dose-response (3 parameters, normalised, comparison), clustering, surfaces matched R; X̄–R, X̄–S, p charts matched the published constants; tensile, DSC, TGA, filters, spectra, wavelets, derivatives and histograms gave the known answers; area under the curve split exactly at baseline crossings (a fix); S–N two ways (C18) |
| **0.4.33** ✅ | Full check, step 2a: column statistics, Grubbs, Holm-Šidák, unbalanced two-way ANOVA, the Geisser-Greenhouse correction (all three designs), multiple t-tests, correlation matrix, Kendall, weighted kappa and its SE, McNemar, Bowker, power, parts of whole matched R; Spearman's P exact or t (C17) |
| **0.4.32** ✅ | Full check, step 1: 1/Y² weighting fixed (prediction band, comparing lines, weighted sums in curve fits, global fits), your own equations that overflow while searching now fit, Bland-Altman ratios two ways (C16); Friedman, the diagnostic table, Savitzky-Golay and LOWESS confirmed against R |
| **0.4.31** ✅ | The ROC curve's AUC confidence interval by DeLong (default) or Hanley & McNeil, with a ? (C15) |
| **0.4.30** ✅ | Hardening: materials, quality and signals checked; every analysis on awkward data; graphs equal results; 20 000 dots per group drawn in about a second |
| **0.4.29** ✅ | Relationships, survival and descriptive statistics checked against R: the normality table's rows |
| **0.4.28** ✅ | Regression and curve fitting checked against R: AICc counts the residual variance; F of equal fits is 0 |
| **0.4.27** ✅ | Comparing groups checked against R: repeated-measures comparisons' df, nested ANOVA with unequal subgroups, Dunn's sign, Brown-Forsythe (B43) |
| **0.4.26** ✅ | Fix: deleting the selected data set froze the table (#71) |
| **0.4.25** ✅ | Percentile whiskers fixed (#66), decimal commas (A26; #68), four stars (C14; #69), Ctrl+T (A27; #70) |
| **0.4.22** ✅ | What will be done, the repeated-measures layout (C13), residual plots and the false discovery rate (B41), recently used (J11); from #61's video |
| **0.4.48** ✅ | Modules (K1; PLAN-0.4.48) |
| **0.4.49** ✅ | Better 3D pictures (D46) |
| **0.4.50** ✅ | More 3D graphs (D47) |
| **0.4.51** ✅ | Interactive 3D viewer (D48) |
| **0.4.52** ✅ | 3D examples, 3D waterfall, Graph Tools › 3D (D49) |
| **0.4.53** ✅ | Home with pictures (I9) |
| **0.4.54** ✅ | A fuller Data tab and context tabs (I10) |
| **0.4.55** ✅ | The Modules tab (K2) |
| **0.4.56** ✅ | Curve fits: limits, weights and the prediction band (B44) |
| **0.4.57** ✅ | About 60 fitting models (B45) |
| **0.4.58** ✅ | Testers' fixes: saving before an example, framed breaks, 3D minor ticks, layout zoom keys (D52) |
| **0.4.59** ✅ | Ticks and spines: length, width, minor ticks by number or step; X breaks on more tables (D53) |
| **0.4.60** ✅ | Colour maps reversed and more; colour bar position and size (D54) |
| **0.4.61** ✅ | Rasterized layers for small vector files; your own .mplstyle style (D55) |
| **0.4.62** ✅ | Fits with errors in X and Y, and implicit equations (B46) |
| **0.4.63** ✅ | Testers' fix: the axis title of a grouped graph arranged by data set sits below the data sets' names (#77) |
| **0.4.64** ✅ | Baselines for peaks (B47) |
| **0.4.65** ✅ | Fitting several peaks at once (B48) |
| **0.4.66** ✅ | Tools on the graph (E12) |
| **0.4.67** ✅ | More signal tools (B49) |
| **0.4.68** ✅ | Reshaping tables (A28) |
| **0.4.69** ✅ | Pivot tables, joins and row statistics (A29) |
| **0.4.70** ✅ | Matrix tools (A30) |
| **0.4.71** ✅ | Distribution fitting (B50) |
| **0.4.72** ✅ | Testers' fixes: layouts, 3D axes and colour-bar settings, axis titles with breaks (D56) |
| **0.4.73** ✅ | Gridlines and frame sides (D57) |
| **0.4.74** ✅ | Your settings win over styles (D58) |
| **0.4.75** ✅ | MANOVA, discriminant and factor analysis (B51) |
| **0.4.76** ✅ | Testers' fixes: axis breaks (D59) |
| **0.4.77** ✅ | Testers' fixes: colour bars, layout panel order (D60) |
| **0.4.78** ✅ | Testers' fix: data sets' look under style files (D61) |
| **0.4.79** ✅ | Testers' fixes: titles, subtitles and zoom (D62) |
| **0.4.80** ✅ | Testers' fixes: cursor on broken axes, right Y axis, formulas for mean/SD/N (D63) |
| **0.4.81** ✅ | Legend manager I (D64) |
| **0.4.82** ✅ | Legend manager II: your own entries (D65) |
| **0.4.83** ✅ | Legend manager III: several legends, dragging (D66) |
| **0.4.84** ✅ | Text styling (D67) |
| **0.5.0** ✅ | A lighter installer, notebooks that run, import accounting (I11, H6, I12) |
| **0.5.1** ✅ | Legends that follow their data sets, and fits that say whether their uncertainty can be used (D68, B52) |
| **0.5.2** ✅ | Studies: the whole project in one file that anyone can replay and check, in the window, from a command line or through the AI Link (G10) |
| **0.5.3** ✅ | Templates and batch processing that find data sets by name, not by place (A31) |
| **0.5.4** ✅ | The first guided task: Compare Tensile Tests, from specimen files to lots compared (K3) |
| **0.5.5** ✅ | A second guided task: Compare Dose–Response Curves, from files to compared IC50s (K4) |
| **0.5.6** ✅ | A new module, Analytical Chemistry: calibration with LOD, LOQ and unknown samples, and its guided task (K5) |
| **0.5.7** ✅ | Assess a Process: control chart, capability, parts per million and normality on one page, and its guided task (K6) |
| **0.5.8** ✅ | A new module, Astronomy: a light curve's period with its error and false-alarm probability, and its guided task (K7) |
| **0.5.9** ✅ | Comparisons without equal SDs, compact letters, a table under the graph, and ANOVA with any number of factors (B53) |
| **0.5.10** ✅ | Fit precision: profile-likelihood intervals, outliers found by a robust fit, Hougaard's skewness, the replicates test, parameters compared between data sets and where two lines cross (B54) |
| **0.5.11** ✅ | Simulation and resampling: data from a model with noise, Monte Carlo studies, bootstrap intervals for curve fits and parallel analysis for principal components (B55) |
| **0.5.12** ✅ | Time series: autocorrelation, ARIMA models with forecasts and their intervals, and seasonal decomposition (B56) |
| **0.5.13** ✅ | Fitting depth: differential-equation, segmented and convolution fits, and every model fitted and ranked by AICc (B57) |
| **0.5.14** ✅ | About 120 fitting models, in eleven categories (B58) |
| **0.5.15** ✅ | Distribution graphs: raincloud, ridgeline, kernel densities, scatter matrix, marginal plots and 2D density (D50) |
| **0.5.16** ✅ | Clustered heat maps, correlation plots, parallel coordinates, wind roses, third and fourth Y axes, and linked cursors on page layouts (D51) |
| **0.5.17** ✅ | Venn and Taylor diagrams, 3D ribbons and walls, parametric surfaces, and a surface over its contour map (D69) |
| **0.5.18** ✅ | A new colour picker for every colour, with a pipette that takes a colour from anywhere on the screen (D70) |
| **0.5.19** ✅ | Symbol fill colours, see-through unfilled symbols, the right preview for legend entries, and legends across axis breaks (D71) |
| **0.5.20** ✅ | Axis breaks keep a right Y axis, and notes cross the parts of a broken axis (D72) |
| **0.5.21** ✅ | A Z Axis page and tick spacing for 3D graphs, 3D minor tick length, and long 3D titles kept inside layout panels (D73) |
| **0.5.22** ✅ | The colour bar's range and what is drawn beyond it, and Z at the cursor on heat and contour maps (D74) |
| **0.5.23** ✅ | Ribbon names on two lines, group titles level with their first row, a zoom for each layout, and a page's text with its own size, rotation and font (J17) |
| **0.6.0** ✅ | The window in five languages: English, Chinese, Japanese, French and Spanish (J18) |
| **0.6.1** ✅ | Machine learning, first step: classification, in the new Machine Learning module (B59) |
| **0.6.2** ✅ | Machine learning, second step: regression by a random forest or a neural network, redundancy analysis, and predictions for new rows (B60) |
| **0.6.3** ✅ | Testers' fixes: the screen pipette, your own legend entries' symbol fill, and translations (J19) |
| **0.6.4** ✅ | Testers' fixes: notes and legends on broken axes, and the linked cursor in layouts (J20) |
| **0.6.5** ✅ | Testers' fixes: line style and width for annotations, and 3D ticks that follow the tick direction (J21) |
| **0.6.6** ✅ | A layout's own font, a default font for new layouts, and faster layouts (J22) |
| **0.6.7** ✅ | Import of HDF5 and NetCDF files: choose the variables, keep their units and attributes (A32) |
| **0.6.8** ✅ | Testers' fixes: the pipette's Esc and the graph's crosshair (J23) |
| **0.6.9** ✅ | Testers' fixes: dragging in the navigator, notes' line settings, the linked cursor on broken axes (J24) |
| **0.6.10** ✅ | Tick labels divided by a factor, in multiples of π or with engineering prefixes, and with fixed decimals (D75) |
| **0.6.11** ✅ | Change a table's type: the same values as another kind of table (A33) |
| **0.6.12** ✅ | A Plot page for matrix graphs, and a matrix's X and Y values (D76) |
| **0.6.13** ✅ | A Plot page for 3D scatter, 3D lines and surfaces from points (D78) |
| **0.6.14** ✅ | A Plot page for the other graphs of many variables (D79) |
| **0.6.15** ✅ | Data from other tables on one graph, each with its own X values (D77) |
| **0.6.16** ✅ | Testers' fixes: Esc, ribbon tabs and regions (J25) |
| **0.6.17** ✅ | Notes above or below the data, and a layout's font size (D80) |
| **0.6.18** ✅ | Testers' fixes: settings that were ignored, and the legend's size (J26) |
| **0.6.19** ✅ | Testers' fixes: every graph inside its picture, and the Taylor diagram (J27) |
| **0.6.20** ✅ | Formulas kept by Change Table Type, and a complete AI Link (J28) |
| **0.6.21** ✅ | Choose which variable takes each role on graphs of many variables, and show, hide, order and colour their series (J29) |
| **0.6.22** ✅ | Plot pages for the 2D density, clustered heat map, correlation plot and wind rose; colour bar number formats; normalised Taylor diagrams (J30) |
| **0.6.23** ✅ | Options for Venn diagrams, estimation plots, 3D ribbons and walls and parametric surfaces; the new Plot pages laid out properly (J31) |
| **0.6.24** ✅ | Column graphs: No symbol honoured, axis ranges on distribution graphs, point spread, violin marks, notches, joining lines and density options (J32) |
| **0.6.25** ✅ | Grouped graphs: shaded bands and heat map titles honoured, the gap inside groups, stack totals and order, heat map cells, radar layout, 3D bars by height (J33) |
| **0.6.26** ✅ | Pies and donuts: a slices list with colours and pull-out, labels inside or outside, start, direction, borders, the donut's hole, and small slices as Other (J34) |
| **0.6.27** ✅ | XY graphs: line styles per data set, straight, stepped or smooth lines, fills, symbols every nth point, waterfall and polar options (J35) |
| **0.6.28** ✅ | Many-variable and matrix graphs: 3D axis titles honoured, scatter matrix panels, bubble sizing and labels, vector arrows, typed contour levels (J36) |
| **0.6.29** ✅ | Legends on broken axes and small graphs fixed; significance stars and P values take a size of their own (J37) |
| **0.6.30** ✅ | Column graphs: one symbol for all groups, the mean line, values on bars and the table beside horizontal bars, box details; opacity per series (J38) |
| **0.6.31** ✅ | Column graphs: split violins and their scale, before–after without means, raincloud, ridgeline and density options (J39) |
| **0.6.32** ✅ | Grouped graphs and pies: colour by row, lines apart, segment labels and label sizes, radar symbols and error band, 3D bar depth, nested rings (J40) |
| **0.6.33** ✅ | XY and survival graphs: fill between two curves, slanted waterfalls with a scale bar, the polar radius title's place, censor marks, proportion scale and median lines (J41) |
| **0.6.34** ✅ | Many variables: ternary colours, names, grid and scale; 3D scatter shadows and drop planes; 3D lines per group with ends and arrows; the margins' size, bins and colour (J42) |
| **0.6.35** ✅ | Matrices: smooth contours with sized and spaced labels, heat map scales and values, the 3D box, contour lines on a surface and its light (J43) |
| **0.6.36** ✅ | Testers' fixes: engineering and π axis numbers kept, data sets from other tables with every setting and their automatic colours, tab headlines that fit (J44) |
| **0.6.37** ✅ | Touchpad zoom on graphs and layouts, and a layout's font size reaching 3D graphs (J45) |
| **0.6.38** ✅ | Testers' fixes: save before updating, zoomed graphs beside Format Graph, contour lines hidden by their surface, the touchpad pinch on Windows (J46) |
| **0.6.39** ✅ | Memory use in the status bar (J48) |
| **0.6.40** ✅ | Correct numbers: the spectrum's top-frequency amplitude, strict study replay, DSC enthalpy units, entered SD and N checked (J49) |
| **0.6.41** ✅ | Full-precision results beside the rounded text, and no SD from one value (J50) |
| **0.6.42** ✅ | Contour lines on 3D surfaces: a bounded grid at any data size, the grid lines back, and gaps handled locally (J51) |
| **0.6.43** ✅ | A colour map and colour bar for each surface from points (J47) |
| **0.7.0** ✅ | Help › Verification against the NIST reference datasets, with more exact nonlinear, polynomial and ANOVA results (J4) |
| **0.7.1** ✅ | Nonlinear regression with several X variables, and NIST's last nonlinear case on Help › Verification (B61) |
| **0.7.2** ✅ | Bayesian estimate of a mean and SD, and NIST's six MCMC cases: every NIST reference dataset on Help › Verification (B62) |
| **0.7.3** ✅ | NIST/SEMATECH e-Handbook worked examples on Help › Verification, and the statistics they print shown in the results (J52) |
| **0.7.4** ✅ | Eight NIST/SEMATECH e-Handbook case studies on Help › Verification, the 95% CI of the SD and the normal PPCC (J53) |
| **0.7.5** ✅ | An interval for quadratic calibrations, weights 1/X^k, and the handbook's process-modelling examples on Help › Verification (J54) |
| **0.7.6** ✅ | The NIST/SEMATECH e-Handbook's designed experiments on Help › Verification, coefficients in Factorial design and fit statistics in N-way ANOVA (J55) |
| **0.7.7** ✅ | Tolerance intervals, the Birnbaum-Saunders and 3-parameter Weibull distributions, ARIMA with drift, and the last of the NIST/SEMATECH e-Handbook examples (J56) |
| later | The AI Link without the window (J16), when asked; Mac and Linux versions (I7), on hold |
| 1.0 | Signed installer (I6, needs a code-signing certificate from the user), validation report (J4) |
