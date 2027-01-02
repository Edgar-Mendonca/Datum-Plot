# Datum Plot Guide

## Welcome

Datum Plot is a program for Windows that analyses scientific data and makes publication-ready graphs. You type, paste or import your data into a table; choose an analysis; and Datum Plot shows the results with a plain-language answer, draws the graph and lays out the figure for a journal, a poster or a slide. Everything stays linked: change a value in the table and every result and graph that uses it updates.

The calculations and the drawing are done by Python (numpy, SciPy and matplotlib) inside the app. Nothing else needs to be installed, and your data never leaves your computer.

This guide takes you through Datum Plot step by step, from installing it to an exported figure. You do not need to read it in one go: each chapter stands on its own.

How to read this guide:

- Names in **bold** are tabs, buttons and boxes exactly as they appear in Datum Plot.
- An arrow › is a path: **Analyze › Test Chooser** means the **Analyze** tab, then the **Test Chooser** button.
- Keys are shown like this: [[Ctrl+S]].
- The orange numbers on the pictures match the numbered lists under them.

> **Tip.** Almost every tool in Datum Plot has a small **?** beside its name. Click it for a short card that says what the tool does and how to use it.

## Install, update and start

### Install

1. Download `DatumPlot-x.y.z-setup.exe` from the Releases page: github.com/Edgar-Mendonca/Datum-Plot/releases.
2. Run it. It installs for your own Windows account, so you do not need administrator rights.
3. The first time, Windows may show **Windows protected your PC**, because the installer is not code-signed yet. Click **More info**, then **Run anyway**.

The first start takes a little longer while Datum Plot prepares its Python engine. The status bar says **Ready** when the engine has started.

### Updates

Datum Plot checks for a new version when it starts. When one is ready, an **Update x.y.z available** button appears in the title bar; click it, or open **File › Updates** and click **Update now**. The download is checked against its checksum before it installs, and Datum Plot restarts by itself. Your projects are not touched.

![File › Updates: the version, the update check and the links to GitHub.](img/updates.png)

### The Home page

![The Home page (File › Home).](img/home.png)

1. **New.** Datum Plot opens here. **Empty project**: nothing in it yet. **XY table**: a table without a graph, to enter and analyse data only. **XY table and graph**: the same with its graph. **Column table**: groups side by side, for t-tests and ANOVA. **Grouped table**: rows × data sets with replicates side by side, for two-way ANOVA. **Matrix (3D) table**: Z on an X–Y grid, with its 3D surface. **Import data**: a CSV, TXT or .xlsx file. A graph can be added later with **Graph › New Graph**.
2. **Examples.** Small, complete projects with real-looking data, analyses and graphs, each with a picture of its graph, under headings: curves and regression, comparing groups, survival and reliability, medical tests, signals and thermal analysis, maps and special graphs, 3D graphs. The chips above them show one field at a time: **Core**, a module, or **3D**. Open one to see how a finished project looks, then replace the data with yours. Your recent projects are listed below. If the open project has unsaved changes, Datum Plot asks first whether to save them (also for **New** and **Open**).
3. **The File page.** **New**, **Open**, **Import**, **Save**, **Save As**, **Export**, **Print**, the **User guide** (this guide, in English, Chinese or French) and the **Roadmap**; at the bottom **Options** and **Updates**. The arrow at the top goes back to the project.

![The 3D examples (the 3D chip).](img/samples.png)

### Modules

The tools of each field are grouped in modules: **Life Sciences / Bio-chem** (IC50 / EC50, survival, ROC curves, Bland-Altman, kappa, area under the curve), **Engineering & Materials** (tensile tests, Weibull, Arrhenius, S–N curves, DSC / TGA, peaks, signals, smoothing, surface fits) , **Quality** (control charts, designs of experiments) , **Analytical Chemistry** (calibration, LOD and LOQ, unknown samples) and **Astronomy** (light curves and their periods). The Core (tables, statistics, comparing groups, regression, graphs, layouts, exports and the AI Link) is always on.

The **Modules** tab, after **Analyze**, holds a group for each module that is on: **Life Sciences** (IC50 / EC50, Survival, Bland-Altman, ROC Curve, Agreement, Area), **Engineering & Materials** (Tensile Test, Weibull, Arrhenius, S–N Curves, DSC / TGA, Peaks, Signal, Smooth, Surface Fit) and **Quality** (Control Chart, New Design, Factorial Analysis, Process Assessment). **Examples ▾** in a group opens one of that field's example projects. **Guided tasks** take a whole job from the files to the results: **Compare Tensile Tests** (Engineering & Materials) takes one file per specimen, finds the strain and stress (or load and extension, with the cross-section area and gauge length) by their headings and units, gives each specimen its modulus, offset yield and UTS from its own points, groups the specimens into lots by their file names, adds a table of curves with its tensile test for each lot, compares the lots, and lists every specimen's status (used, used with a note, or skipped and why). **Compare Dose–Response** (Life Sciences) reads a dose column (with its unit: nM, µM, M or ng/mL, µg/mL…) and response columns, groups the columns of each compound by name (Drug A rep 1, Drug A rep 2), can normalise each file to its own controls (vehicle or DMSO = 100 %, blank or positive = 0 %, or dose 0), brings the doses to one unit, fits every compound, compares their IC50s and puts the dose axis on a log scale. **Calibration and Unknowns** (Analytical Chemistry) reads a Sample, a Concentration and one or more Response columns: rows with a concentration are standards (a row named Blank counts as 0) and rows without one are unknown samples; it fits the line (straight, through zero or quadratic; weighted 1/x or 1/x² if you like), gives LOD and LOQ (3.3σ/S and 10σ/S), and reads each unknown off it with its 95 % interval, flagged below the limits or outside the standards. **Modules › Analytical Chemistry › Calibration** does the same on a table you made. **Assess a Process** (Quality) asks for the specification limits (and a target if you like), then reads the files in time order: a measurement column (Value, Measurement, Diameter…) and, if there is one, a Subgroup (or Batch, Lot) column whose equal values form subgroups. **Process Assessment** shows the control chart, Cp and Cpk (σ within subgroups), Pp and Ppk (the overall SD), Cpm, the parts per million outside the specification (observed and expected), the Anderson–Darling normality test, a capability histogram and a normal probability plot, with how each number was found. **Analyze a Light Curve** (Astronomy) takes one file per object with a time column (BJD, HJD, MJD…), a magnitude or a flux, its error and a quality flag (rows flagged other than 0 are left out and counted); **Light Curve** gives the weighted Lomb-Scargle periodogram, the period with its standard error, the semi-amplitude, the false-alarm probability of the highest peak (below 0.01 the period is unlikely to come from noise) and the curve folded on the period, with magnitudes drawn on a reversed axis. The **Analyze** tab keeps the Core analyses.

All modules are on. At the first start Datum Plot asks once, **What do you work on?**: untick a field you do not need and its commands leave the **Modules** tab, **Analyze Data**, command search and the samples. Change it any time with the **Modules** button (on the **Modules** tab and in **View**) or in **File › Options › Modules**. Nothing is removed: a project that uses a module that is off still opens and recomputes as usual.

### Language

The window speaks English, 简体中文, 日本語, Français or Español (0.6.0). Choose it in **File › Options › Language** or on the **View** tab (**Language**); it changes at once, and your data, titles and projects stay as they are. At the first start, when Windows itself uses one of these languages, Datum Plot asks once whether to use it. Menus, dialogs, messages, help cards and results are translated; statistical terms (P value, SD, SEM, CI, R², ANOVA…) stay in English with their meaning in a tip unless you tick **Terms too**, and the text Datum Plot writes in graphs (axis titles, labels) stays in English, as most papers are, unless you tick **Draw the graphs' own text in this language**. Methods texts, exported workbooks and the console stay in English. The translations are machine-made; corrections are welcome on GitHub.

## The window at a glance

![The Datum Plot window with a graph open.](img/window.png)

1. **Tabs.** **File** opens the File page. **Data**, **Analyze**, **Modules**, **Graph**, **Layout**, **Tools**, **View** and **Help** each show their own ribbon.
2. **Ribbon.** The tools of the current tab, in named groups. When the window is narrow (a laptop screen), groups fold from the right into one button each with the group's name, such as **Style ▾**: click it for its commands. On short screens the File page lists its commands in a compact column.
3. **Sidebar.** Jumps between the project's **Info** sheet, **Data**, **Results**, **Graphs** and **Layouts**.
4. **Navigator.** Every data table, result, graph and layout in the project, with small pictures of the graphs. Right-click an item to rename, duplicate or delete it; **Show Only This Family** (on a table, a result or a graph) shows one table with everything made from it. Renaming a table also renames its graphs and results that carry its name.
5. **The open item.** Here a graph; it can also be a data table, a results sheet or a page layout.

The box **Tell me what you want to do** at the top (or [[Ctrl+K]]) finds any command by name: type "log axis" or "t-test" and press [[Enter]].

### How a project is linked

A project holds data tables, analyses, graphs and layouts:

- A **data table** holds the numbers.
- An **analysis** reads a data table and gives a **results sheet**.
- A **graph** draws a data table, and can show the curves and significance stars of its analyses.
- A **layout** places graphs and text on a page.

When you change a value, every result and graph that depends on it is worked out again. You never need to "refresh".

## Data tables

### Kinds of table

Choose the kind of table that matches your experiment: **Data › New Table**.

![Data › New Table: choose a kind of table.](img/new-table.png)

1. **Groups of tables.** Data tables, and Worksheets and 3D.
2. **The kinds.** Click one to read what it is for; double-click to create it.

| Kind | What it holds | Typical analyses |
|---|---|---|
| **XY** | X values (time, dose, strain…) and Y data sets with replicates | regression, curve fitting |
| **Column** | each column is a group | t-tests, ANOVA, Bland-Altman, ROC |
| **Grouped** | two factors: rows and data sets | two-way ANOVA |
| **Contingency** | counts of outcomes per group | chi-square, Fisher's exact test |
| **Survival** | one row per subject: time, and 1 (event) or 0 (censored) | Kaplan-Meier, log-rank |
| **Parts of whole** | parts of a total | fractions, pie and donut |
| **Many variables** | one row per sample, many properties | multiple regression, PCA, clustering |
| **Nested** | groups with subgroups (batches, animals) | nested t-test and ANOVA |
| **Worksheet** | free columns with roles, units and formulas | raw instrument data |
| **Matrix** | Z values on an X–Y grid | contour maps, 3D surfaces, surface fits |

### Entering data

![A data table (Data tab).](img/table.png)

1. **Data › Create, Data Sets, Editing, Number.** **Create**: **New Table**, **New Graph**, **Import**, **Several Files**, **Digitize Graph**. **Data Sets**: add, remove and format data sets, **Add 10 Rows**, **Fill Down**. **Editing**: **Find**, **Sort**, **Exclude**, **Check Data**, **Column Formula**, **Transform**, **Reshape** (stack one row per value, unstack back to one data set per group, split by a group, reduce rows, remove duplicates, fill gaps, row and column statistics, a pivot table, join another table by a key column, filter rows by conditions; each a new table; its ▾ has **Matrix Tools**: grid scattered X, Y, Z points into a matrix, and transpose, mirror, rotate, expand, shrink or crop a matrix, or take Z along a line; **Change Table Type**: a new table of another type with the same values, such as a column table as a many-variables table for a 3D scatter, the original kept; 0.6.11; it keeps the column formulas whose data sets stay single columns, and the new table's notes name any it left out, 0.6.20). **Number**: more or fewer decimal places, or **As typed**. On a narrow window the least-used groups fold first.
2. **Headings.** The X title and units, and each data set's title. Double-click a heading to change it, the replicates or the way values are entered. Long titles wrap onto up to three lines. Drag the right edge of a heading to widen its column; double-click the edge to fit the title and values.
3. **Cells.** Type a value and press [[Enter]]. Copy and paste work with spreadsheets ([[Ctrl+C]], [[Ctrl+V]]); [[Ctrl+D]] fills down. Decimal commas (1,5) are understood; [[Ctrl+T]] pastes transposed (rows become columns).

A data set can be entered as replicates (each value in its own column) or as **mean, SD and N** or **mean, SEM and N** from a paper or another program: choose it in the data set's heading.

To leave a value out of graphs and analyses without deleting it, select it and press [[Ctrl+E]] (**Data › Exclude**). Excluded values are shown in blue italics, struck through.

### Formulas and transforms

- **Data › Column Formula** fills a column from the others, for example `(B - A) / A * 100`. The column updates when the data change. A data set entered as mean, SD (or SEM) and N takes three formulas separated by commas, for example `sin(X), 0.1, 3`; one formula fills only the mean. Dates work too: `date(2026, 11, 5)`, `today()`, `year(X)`, `month(X)`, `day(X)`, and `days(B, A)` or `hours(B, A)` for the time between two dates.
- **Data › Transform** makes a new table of transformed values: logarithms, 1/X, °C to K, a baseline subtracted, normalised.
- **Data › Check Data** looks for typing mistakes, missing values and values a log axis cannot show.

### Import

**Data › Import** (or **File › Import**) reads CSV, TXT and TSV files, .xlsx workbooks and .pzfx projects. A preview shows how the columns will be read; choose the header row and the replicates and click **Import**. When the X column holds dates, **The X column holds dates** is ticked for you. **Data › Several Files** imports many runs at once: one data set per file in one table when they share their X values, otherwise one table per file. Any import says how many rows and columns the file has and what was left out (a table takes at most 500 columns and a million rows); **Several Files** also lists each file's outcome (a workbook's other sheets left out, files skipped). Plate-reader layouts (96 and 384 wells) are recognised.

**HDF5 and NetCDF files** (.h5, .hdf5, .he5, .nc, .nc4, .cdf) open a list of their numeric variables with each one's size and units. Tick the ones to load and choose **X**; a coordinate such as time is chosen for you, or choose **Row number**. Each 1-D variable becomes a data set, as does each column of a 2-D one. Units go into the titles and the axis, fill values become empty cells, packed values are unpacked, and the file's attributes are kept in the table's notes (0.6.7).

### Points from a picture of a graph

**Data › Digitize Graph** reads the points of a published graph from its picture (PNG, JPG, GIF, BMP or WebP) into a new table. Click **X mark 1** and then a tick on the X axis whose value you know, and type that value; do the same for **X mark 2**, **Y mark 1** and **Y mark 2**, picking marks far apart. Tick **Log** for an axis on a logarithmic scale. Then click **Points** and each point of the curve; a right-click removes the last one, and **＋ Data set** starts another curve in its own colour. **Make Table** gives one X column and one column per data set, with a graph. A slightly tilted scan still reads right, because each click is measured along the line through its axis's two marks.

### Dates and times

The X column of an XY table can hold dates. Right-click its heading (or choose **Format X Column** from the right-click menu of a cell) and pick **Dates** or **Dates and times**, and how they are shown: `5 Nov 2026`, `05-Nov-26`, `2026-11-05`, `05/11/2026` or `Nov 2026`.

- Pasting dates into a number X column asks whether to treat the column as dates.
- Type or paste dates as `2026-11-05`, `5-Nov-26`, `5 Nov 2026`, `Nov 5, 2026` or `05/11/2026`, with a time if you like (`2026-11-05 14:30`). **File › Options › Dates** says whether `05/11/2026` is day first or month first.
- Dates are kept as numbers, days since 1 January 1970, so graphs and fits work on them: the graph gets a date axis (**Format Graph › X Axis › Tick labels**: automatic, day and month, month and year, ISO or week number; **Major ticks every** day, week, 2 weeks, month, 3 months or year), and a straight-line fit gives its slope **per day**, the X-intercept as a date and the value at the first date.
- **Format Graph › Notes › Line at a date** draws a dashed line across the graph at a date you type, with a label.
- Workbook exports (.xlsx, .ods) write real dates. Files from Datum Plan open with their dates already set.

## Analyses and results

### Choosing an analysis

![The Analyze tab.](img/analyze-tab.png)

1. **Analyze… and Test Chooser.** **Analyze…** lists every analysis; **Test Chooser** asks three questions about your data and suggests the right test.

The other groups of the Analyze tab start an analysis directly: **Statistics**, **Compare Groups**, **Regression** and **More**; the analyses of each field are on the **Modules** tab. Analyses meant for another kind of table are greyed out; point at one, or click it, to see which table it is meant for.

![Analyze…: search, every analysis, the data sets.](img/analyze.png)

1. **Search.** Type part of a name or what you want to do ("ANOVA", "IC50", "peaks"); the arrow keys move through the list.
2. **Analyses.** Those that suit the open table come first (**Suggested for this … table**), then every group: statistics, regression and fitting, materials, compare groups, relationships, survival, signals and spectra.
3. **Analyze which data sets?** Tick the data sets to include (**Select All**, **Deselect All**).
4. **What it does.** A short explanation of the analysis chosen. **Next…** (or a double-click) opens its options with those data sets.

Long option windows are in tabs: one- and two-way ANOVA have **Model**, **Comparisons** and **Graph**. A yellow box at the bottom, **What will be done**, says in plain words what will be run and follows every change; with repeated measures a small picture outlines one subject's values. **Graph › Residual plots** adds the residuals, their spread and a normal QQ plot to the results, and the comparisons can be corrected by the **false discovery rate**. Analyses you chose lately are listed first under **Recently used**. In the results, each comparison shows the predicted means of both sides, the SE of the difference, t and DF; a difference "A vs B" is A − B. On the **Graph** tab, stars can go up to \*\*\*\* (P ≤ 0.0001) for journals that ask for it. In one-way ANOVA, the **?** beside **ANOVA** explains each kind (ordinary, Welch, Brown-Forsythe, Brown-Forsythe with Mehrotra's correction, repeated measures) and when to use it.

When the groups' SDs differ, **Comparisons › Correction** offers **Games-Howell**, **Tamhane's T2** and **Dunnett's T3**, which do not assume equal SDs. On the **Graph** tab, **Compact letters (a, b, ab)** writes letters over the groups instead of brackets: groups that share a letter do not differ, and the highest gets a. **Format Graph › Table under the graph** writes n, the mean, SD, SEM, median or the 95 % CI under each group of a column graph. **N-way ANOVA** (multiple-variable tables) takes any number of factors, each a variable whose values are its levels, with their interactions, Type II or III sums of squares, partial η² and ω², and the cell means.

![One-way ANOVA › Comparisons: each group against a control.](img/comparisons.png)

1. **Tabs.** **Model** (the kind of ANOVA, the significance level), **Comparisons**, **Graph** (the brackets and stars).
2. **How many.** **Every pair**, **Each against a control** (choose the control) or **Only the pairs I choose**; two-way ANOVA also sets **What to compare**.
3. **The picture.** A circle for each mean and a line for each comparison; the control is filled. Under it, how many comparisons are made.

### The results sheet

![A results sheet: a logistic curve fit.](img/results.png)

1. **Result tables.** The numbers, with standard errors and 95% confidence intervals. **Copy** copies a table for a spreadsheet or a document.
2. **The answer.** What the analysis found, in plain words.
3. **Checks.** Whether the assumptions hold (for example, whether residuals scatter randomly), with a tick or a warning.

Below them are the **Methods** text, ready to paste into a paper (**Copy methods text**), and the figure legend. **Change…** reopens the options; **Python code** shows the Python behind the result so you can repeat it elsewhere. Tick **Show on graph** to draw a fit or the significance stars on the graph. Tick **Show on graph** to draw a fit or the significance stars on the graph. From the graph's side, **Format Graph › Graph › Analyses** lists the table's analyses: tick the ones this graph shows, and beside each choose which brackets this graph draws (every pair, significant pairs or none) and stars or P values; **As the analysis** follows the analysis's own options. If you run an analysis the table already has, Datum Plot first offers to open it (or tick it on the graph you are on) or **Make Another**.

> **Tip.** Not sure what a number means? Click **?** beside it, or open **Help › Glossary**.

### What Datum Plot can analyse

- **Statistics:** descriptive statistics, normality tests, outliers, frequency distributions, fractions of a total, bootstrap confidence intervals of the mean, median or SD, **Distribution Fit** (normal, log-normal, Weibull, gamma, exponential, logistic and Gumbel fits compared by AIC, with Kolmogorov-Smirnov and Anderson-Darling tests and a Q–Q plot), and partial correlations (Correlation › **Hold constant**).
- **Compare groups:** t-tests (unpaired, Welch, paired), nonparametric tests (exact P values wherever they can be had, or the approximation, under **P value**), one-way and two-way ANOVA with multiple comparisons, repeated measures and mixed-effects models, multiple t-tests with the false discovery rate and volcano plots, nested t-tests and ANOVA, effect sizes, power, three-way ANOVA, ANCOVA (groups compared allowing for a covariate). The t-tests, one-way ANOVA and correlation also give a **Bayes factor** (BF₁₀): how many times more likely the data are with a difference than without one; unlike a P value it can also show evidence for no difference. In one- and two-way ANOVA, the **Comparisons** part of the window sets what is compared: in two-way ANOVA **the data sets within each row**, **the rows within each data set** (across rows), **every cell with every other** or either factor's means (main effects), and **How many**: every pair, each against a control, or only the pairs you choose. A small picture of the table draws a line for each comparison and fills the control; brackets for the comparisons are drawn on the graph.
- **Relationships:** correlation, Bland-Altman method comparison (differences, % or ratios; ratios best from logs), rank correlations' P exact or approximate (**Rank correlations' P**), ROC curves (the AUC's confidence interval by DeLong's method or by Hanley & McNeil's, chosen under **CI of the AUC**), contingency tables (chi-square, Fisher, relative risk, odds ratio), agreement of paired ratings (Cohen's kappa, McNemar's and Bowker's tests).
- **Regression and fitting:** linear regression, curve fitting from a library of about 120 models in eleven categories (among them materials and physics, and biology) (each with its equation and a small picture) or your own equation (**Save as My Function** keeps it for every project; its starting values are found by a search over the data's scales when you leave them empty, and **Try several starts** does the same for any model; every fit shows its **Fit status**, why it stopped and where it started, so a fit whose uncertainty cannot be used says so), **IC50 / EC50** (dose-response curves with each IC50 or EC50, its 95% CI, the Hill slope and pIC50; normalising to 0–100 %; whether the compounds' IC50s differ, and by how much), global fits and model comparison, limits on parameters (**Limits**: at least, at most), weighting by 1/Y², 1/Y (counts) or 1/SD² (the SD at each X), errors in X as well as Y (**Errors in X**: orthogonal distance regression, with the ratio of the two SDs), implicit fits of circles, ellipses or any equation f(X, Y) = 0 (**Implicit Fit**), confidence and prediction bands, interpolation, area under the curve, smoothing, multiple, logistic and Poisson regression, principal components and clustering, **MANOVA** (groups compared on several variables together), **Discriminant** analysis (what separates groups, and a classification table), **Factor Analysis** (maximum likelihood, varimax) and stepwise regression (**Multiple › Choose predictors**, by AIC), all checked against R, surface fits, smoothing splines.
- **Fit precision** (Curve Fit): **Intervals › Profile likelihood** gives asymmetric 95 % intervals, more accurate for curves (as R's confint for nonlinear fits); **Outliers › Find them with a robust fit and leave them out** fits robustly, flags points by the false discovery rate Q (1 % by default) and fits the rest by least squares, listing what was left out; **Hougaard's skewness** says how far each parameter is from behaving linearly; **Compare each parameter between the data sets** gives each difference with its 95 % CI and P. When X values repeat, the **replicates test** asks whether the curve is as close to the data as the replicates are to each other. Linear regression of two lines says **where the lines cross**, with the 95 % CI of X.
- **Fitting depth:** **Regression › Fit and Rank** fits every library model (or one category) and ranks them by AICc with Akaike weights, marking models that are the same curve written differently; **Segmented** fits a broken line with one to three breakpoints, all fitted, with each segment's slope and a test of the bend; **ODE Fit** fits a differential equation such as dY/dX = r*Y*(1 - Y/K), solved numerically, with Y0 fitted; **Convolution Fit** fits a model blurred by the instrument response (a Gaussian of fitted width, or a measured response in another data set).
- **Simulation and resampling:** **Analyze › Simulate** makes a table from a model with random noise: a curve (an equation with its parameters' values, the X range, points, replicates, and noise as an SD or a % of Y) fitted with the same equation, or groups (means, an SD and n each) compared by a t-test or one-way ANOVA. A **Monte Carlo** study repeats the analysis on up to 2000 simulated data sets: each parameter's mean, SD, bias and how often its 95 % CI holds the true value, or how often P < 0.05 (the power). A seed gives the same data every time. **Curve Fit › Bootstrap** resamples the residuals for each parameter's 95 % interval, and PCA's **parallel analysis** (Horn) keeps the components whose eigenvalues beat those of random data.
- **Time series:** **Analyze › Time Series** on an XY table whose X holds evenly spaced times: the **autocorrelation** (ACF and PACF with the white-noise band, and the Ljung-Box test), an **ARIMA** model (the order typed, with a seasonal part, or chosen by AICc) whose forecast is drawn on the graph with its 95 % interval, or a **seasonal decomposition** into trend, season and remainder (STL or moving averages). The models and forecasts equal R's arima and predict.
- **Survival:** Kaplan-Meier curves, the log-rank test and hazard ratios.
- **Signals and spectra:** peak finding above a baseline (a straight line, a polynomial, **asymmetric least squares**, a **rolling ball**, or a curve **through anchor points**, found for you; drag a square on the graph to move one, right-click to add or delete one; the corrected data become a new table), fitting several peaks at once (**Multi-peak Fit**: Gaussian, Lorentzian, Voigt, pseudo-Voigt, tailing, Pearson VII, log-normal and skewed shapes, one per peak if you like, a shared width, fixed or limited parameters, the baseline fitted with the peaks; each peak drawn dotted with their sum, and each one's centre, height, FWHM, area and % of area), Fourier spectra and filters, the **envelope**, **correlation** between data sets (or a signal with itself, for its period), **convolution** and **deconvolution**, the **power spectral density**, **signal-to-noise**, **rise and fall times** and **decimation** (all under Signal › Operation; Smooth also has moving median and percentile filters), and how the frequencies change over time: a **wavelet scalogram** or a **spectrogram** (Signals › Operation), a heat map of time against frequency with the strongest frequency at each time as a table to graph.
- **Quality:** control charts (individuals, X̄–R, X̄–S, p) with rule checks and Cp/Cpk; **Analyze › New Design** makes a two-level factorial design (full or half fraction) to fill in, and Factorial Analysis gives the effects, a Pareto chart and the main effects.
- **Materials:** tensile tests, Weibull strength, Arrhenius activation energies, S–N fatigue curves (fitted as ASTM E739 prescribes, or log S on log N, under **Fit**), DSC and TGA thermal analysis.
- **Machine learning** (the **Machine Learning** module): **Classification** learns which group each row of a table of many variables belongs to (the **Answer**: the row titles or a variable of group numbers) from the other ticked variables, by a **support vector machine** (RBF or linear kernel), a **random forest** or **k-nearest neighbours** (the support vector machine and k-nearest neighbours scale the predictors). **Cross-validation** (5 stratified folds by default, or leave-one-out for small tables) gives the accuracy on rows the model has not seen, the balanced accuracy, Cohen's kappa and each group's precision, recall and F1, beside the accuracy of always guessing the largest group; the **confusion matrix** (a table and a heat map), the **permutation importance** of each predictor (a bar graph) and, with two predictors, the **decision regions**. A **Seed** (1 by default) makes the same data give the same numbers.
- **Machine learning: regression** (Machine Learning module): **Regression** predicts a number (the **Answer**) from the other ticked columns of a table of many variables with a **Random forest** or a small **Neural network**; every row is predicted by a model that did not learn from it (**Cross-validation**: 5 or 10 folds, or leave-one-out), and its R², RMSE and MAE stand beside a least-squares fit of the same predictors, with **Which predictors matter** (the drop in R² when a predictor is shuffled) and **Predicted vs measured**. **Redundancy Analysis** says how much of several responses the ticked **Explanatory** variables explain (constrained and unconstrained variance, adjusted R², permutation tests of the model and of each axis, a triplot). **Predict New Rows** applies a model to a table of new rows whose columns carry the predictors' names, marking rows outside the range it learned from. The **Seed** fixes every random step.

![A one-way ANOVA results sheet with multiple comparisons.](img/anova-results.png)

## Graphs

### The Graph tab

![The Graph tab.](img/graph-tab.png)

1. **Graph.** **New Graph**, **Graph Type** (scatter, bars, box, violin, before–after, lines and more), **Format Graph** (every setting of the graph) and **Data Table** (back to the data).
2. **Axes.** Logarithmic axes and **Format Axes**.
3. **Style.** Ready-made **Styles** for journals and presentations (**Save This Graph's Style** keeps yours, data sets' look included, and **File › Options › Style for new graphs** makes every new graph start with one; **Import .mplstyle File** turns a style file into a style: colours, fonts, sizes, lines, ticks and grid, and **Format Graph › Graph › Style file › Remove** takes it off again; any style fills only what you have not set yourself, as settings you change in Format Graph stay (a data set's colours, symbol size and line width too), unless **Format Graph › Graph › Styles › The style wins over my settings** is ticked; **Forget My Changes** hands them back to styles), **Copy Look** to other graphs, and **Colour Schemes** (including colour-blind-safe ones).
4. **Share.** **Export**, **Copy Picture** (paste straight into a document or slides), **Copy Embedded** (a graph the document can open again in Datum Plot) and **Print**.

The other groups set the **Error Bars** (the mean with SD, SEM, 95% CI or range, or the median with its interquartile range, range or 95% CI), show **Each Replicate**, connect points, and add a curve fit, significance stars or annotations. The look of the graph (text, notes, **Axis Break**, **Size**, the legend, framed axes) is on the **Format** tab beside it; on a column graph the legend names each group by its colour. With an **Axis Break**, **Format Graph › Y Axis** also sets how much of the axis each part takes and the ticks beyond the break. XY graphs of a table of many variables take X axis breaks too. On a broken axis, **Reverse** turns the whole axis: both parts swap places, so the values run from high to low across the gap; the axis title and the graph title are centred on the whole axis, and the break marks are as thick as the axis lines.

### Formatting a graph

Double-click any part of a graph (an axis, a data set, the title) to format it, or right-click an axis › **Format Axes**, or use **Graph › Format Axes**. There is one Format Graph window: these commands switch it to the page you asked for, and it always works on the graph you are looking at (open another graph and it follows; open a table or results and it closes). Changes apply as you make them: [[Enter]] confirms a typed value and keeps the window open. The graph's name is shown above it; in the navigator each graph's preview sits under its name (right-click › **Hide Previews** to save space). Drag the navigator's right edge to widen it. Ctrl+click (or Shift+click) selects several items: right-click them to delete them together, move them to a folder (**Move to Folder › New Folder…**) or colour their names (**Text Colour**) or their background (**Fill Colour**); right-click a folder › **Colour** to colour it. An open folder's items sit in a lightly shaded block, so you can see where it ends. Drag an item up or down (or right-click › **Move Up** / **Move Down**) to put the navigator in your own order; drop it onto a folder, or next to an item in one, to move it into that folder. Right-click a data table › **Show Only This Family** to see just that table with its results, graphs and layouts; **Show All** brings back the rest. The **＋** beside Graphs makes a new graph of any table or copies the open graph with its formatting; right-click a table › **Duplicate with Graphs and Results** or **Duplicate Table Only**; right-click a layout › **Copy Picture** or **Export**. In **Format Graph › Data Sets**, **Order** moves data sets along a column graph (the table keeps its order); on a grouped graph, **Rows** shows, hides and orders the groups along the X axis, and **Graph Type** offers grouped box plots and violins too; and **Fill** and **Border** colour bars, boxes and violins.

![Format Graph, docked beside the graph.](img/format.png)

1. **Pages.** **Data Sets** (symbols, colours, lines, error bars, the right Y axis, which draws only the right side of the frame and follows **Frame sides › right**), **X Axis**, **Y Axis**, **Graph** (size and fonts; separate sizes for the title, axis titles, axis numbers and the legend), **Legend** and notes. The **Legend** page (also **Format › Legend Options** in the ribbon) shows or hides the legend and places it (a corner, outside, or **Custom place** in % of the plot); **Show with one data set** gives a legend even when the graph shows a single data set; it sets a **Title**, the **Columns** (1–6) and a **Frame** (line width and colour, **Rounded**, background colour and opacity). Its list has every entry as drawn: untick one to leave it out, type **Its text** to rename it in the legend only, and use ↑ ↓ to reorder. These settings follow their data set when you rename or move it. **Add Entry…** builds an entry of your own, with a preview: a line (solid, dashed, dotted or dash-dot), a symbol, a line with a symbol, a filled box (with a pattern) or text only, which reads as a bold heading from the legend's left edge; its colours, widths and size; **Edit…** changes it again and × removes it. **Add Another Legend** adds a second (up to a sixth) legend with its own title, place, columns and frame; the list's **Legend** column says which legend shows each entry. Drag any legend on the graph to place it: it takes a **Custom place** where you drop it. A layout inset can drop its white card (right-click › **Inset Without Its Card**), so a graph that is only a legend can sit on a page. Beside the title, **Use the graph's name** makes the graph's name its title (new graphs start this way, hidden until you tick **Show**), and **Subtitle** adds a smaller line under it (on 3D graphs too); long titles and subtitles wrap to the whole plot's width (both parts of an axis break), and an equation between $ signs is measured as drawn and never split. Any text (titles, subtitles, axis titles, data set names, legend texts and titles, notes, a layout's text) can be styled as you type: `**bold**`, `*italic*`, `^superscript^` (m^2^) and `~subscript~` (H~2~O), drawn in the graph's own font; a lone star, as in `2 * 3`, stays a star. **X Axis › Label angle** tilts the group names: automatically when they would overlap, or always at 30°, 45° or 90°. On each axis, **Numbers** writes them plain, scientific (1×10⁻³), as percentages or with thousands separated, and **Reverse** runs the axis from high to low; **Numbers** also offers **Engineering** (10k, 2.5m) and **Multiples of π** (π/2, π, 3π/2), and **Labels** divides the labels by π, 1000 or any number (the axis title says by what, ×10³ or / π) and fixes their decimal places (0.6.10); **Graph › Lines and ticks** sets the axis lines' width and the ticks' length and width, for major and minor ticks (empty is automatic; 3D axes follow them too), **Graph › Gridlines** sets the gridlines' width, colour and opacity, and a **minor** width above 0 adds minor gridlines, **Graph › Frame sides** turns each side's line and ticks on or off and sets their direction (in, out or across), and with **Minor ticks** ticked an axis can put a set number of them between two major ticks, or one every so many units; **Graph › Bars** sets the bars' width and, on grouped graphs, the gap between groups; **Horizontal** turns column and grouped graphs sideways, and **Values on bars** writes the mean, n or both past each bar. On grouped dot and bar graphs, **Subjects** joins each subject (a replicate column) from row to row; on XY graphs of means, **Error as a shaded band** draws the error as a band around each line. Survival graphs can show the **Number at risk** under the X axis, and two groups of a column table can be drawn as an **Estimation plot**: each value, and on a second axis the mean difference with its 95% CI.
2. **Settings.** Changes apply at once.
3. **The graph** stays visible while you work.

### Colours

![Graph › Colour Schemes, beside the graph.](img/colours.png)

1. **Schemes.** Click one: the graph changes at once, because the window sits beside the graph. Schemes labelled **colour-blind safe** stay easy to tell apart for people with any of the three common kinds of colour-blindness; the default, Okabe-Ito, is one of them.
2. **How colour-blind readers see it.** The three columns show each scheme as people with red-, green- and blue-blindness see it.

Your own colours go in the last row (#hex, separated by commas). In **Format Graph › Data Sets**, each colour is a small square showing the colour as drawn. Click it for the colour picker (0.5.18): a square for saturation and brightness, a hue bar and an **Opacity** bar (the **Strength** of a fill), **HEX**, **R**, **G**, **B** and **Opacity %** fields, **Copy**, the graph's **Colour scheme**, a **Standard** palette, your **Recent** colours and the colours you keep with **＋ Add** (**Saved**, for every project; right-click one to remove it), and **Automatic** (back to the scheme); a square marked A is automatic. The **pipette** takes a colour from anywhere on the screen, also from other programs: move over it (a magnified view shows the pixels and their HEX), click to take it; Esc or a right-click gives up and leaves the colour as it was. The same picker sets every colour in the app: legend entries, notes, gridlines and the legend's frame. On bar, box and violin graphs the bars' fill and border come first, then the symbols' shape, size, fill and border, each set on its own. Bars, boxes and violins can also have a **Pattern** (stripes, cross-hatching, dots and more) in a **Pattern colour** of your choice (its pop-up sets the pattern's strength too) and thickness (**Pattern lines**), which helps when there are more groups than colours. On those graphs the symbols also have their own **Filled** tick box, the bars' border and the symbols' fill and border have a **Strength**, and the **Error bars** square sets the error bars' colour (automatic: the scheme's colour). A line marks where each group of settings starts. An automatic symbol border follows the scheme, so a new fill leaves it alone. **Reset all colours** puts every colour back to the scheme. To change several data sets at once, click their letters (Ctrl+click or Shift+click for more, **All** for every one): a change to one then applies to all of them. On graphs without bars, **Symbol fill** gives the symbols an inside colour of their own (automatic: the symbol's colour), and a symbol that is not **Filled** is see-through, as your own legend entries' are (0.5.19). Your own legend entries have a **fill** colour for their symbol too (0.6.3). While the pipette picks, Esc or a right-click gives it up without closing a window or opening a menu. On a graph with an axis break, the legend is placed in the whole plot, across the gap, and never widens it. A data set on the right Y axis keeps an axis break (0.5.20), and notes on a broken axis are placed in data units across its parts: a note in the top part stays there, and a box or an arrow can cross the gap. Any window can be moved by dragging its title bar.

### Working on the graph

- Hover a point to see its values: on a mean, the mean, n, SD and SEM; on a single value (when the graph shows each value), that value with its row and replicate in the table.
- Box plots: **Format Graph › Whiskers** sets where the whiskers end: min to max (the default), Tukey (1.5 × IQR, values beyond as points) or percentiles.
- Drag a note to move it; double-click it to edit. In **Format Graph › Notes**, the **Line** column sets the line of a line, arrow, box or line at X: its style (solid, dashed, dotted, dash-dot) and width in points (0.6.5).
- **Below data** draws a note under the data (over the background and gridlines), and ▲ ▼ order the notes: later ones are drawn over earlier ones (0.6.17).
- **Format Graph › Legend › Text size** sets the legend's size in points (the same setting as **Graph › Text sizes**). On a layout, every text size a graph sets keeps its proportion to the graph's font size, so a smaller legend stays smaller (0.6.18). **Graph › Text sizes › stars and P values** sets the significance stars', "ns"'s, P values' and letters' own size (0.6.29). With a broken axis, a legend with a title or frame no longer squeezes both parts of the plot, and a legend beside a plot too small to hold it moves under the plot (0.6.29).
- Every graph keeps its text, titles and legend inside its picture: when something would cross the edge (an outside legend, the labels of a polar or 3D graph), the plot shrinks to make room, and a legend wider than its plot gets a smaller font. A legend in the **Best place** that would still cover data goes outside the plot. On a **Taylor diagram**, **Format Graph › Data Sets** has the **Correlation ticks** (empty: fewer on a small graph) and whether the legend shows r and RMSD; it follows hidden data sets, symbols, the legend's place and the X axis's maximum and step (0.6.19).
- Right-click a point to exclude it.
- **Zoom to a Box**, **Pan** and **Region Tools** are in the graph's right-click menu; [[Ctrl]] and the mouse wheel zoom the view.
- **Region Tools**: drag over part of the curves and the region stays on the graph. Move it, or drag its edges; its panel follows as you drag, with **Statistics**, **Integrate**, **Quick Fit** (a line or any model), **Quick Peaks** and **FFT**. **Keep** turns it into a linked analysis limited to that X range.
- [[Esc]] stops **Zoom to a Box**, **Pan** and **Region Tools** wherever the keyboard is, and otherwise closes the window on top (one at a time; click a window to bring it to the top). While a region's edge is dragged its rectangle follows, and the pointer becomes a resize arrow over the edges (0.6.16).

### Graphs for every kind of data

![Compare groups: each value, mean and SD, with significance stars from the ANOVA.](img/anova.png)

On a matrix graph, Format Graph's first page is **Plot**: the graph's own look instead of a list of data sets. Choose **One colour** or the colour map, the **Opacity**, the grid lines, cell borders or bar edges (a colour of their own, or none, and their width), the **Grid density** of surfaces and wireframes, whether contour maps are filled, lines only or both with **Values on the lines**, each cell's value written on a heat map, and the width of 3D bars. **Set X and Y Values…** replaces the matrix's X and Y values with equal steps from a first to a last value (0.6.12).

3D scatter, 3D lines and surfaces from points of a many-variables table have a **Plot** page too: one colour or the scheme (or the fourth variable's colour map), the **Opacity**, the **Symbols** and their size, the symbols' border, **Drop lines** from each point to the floor, the line width, the triangles' edges, and whether the **Measured points** show (0.6.13).

Ternary, bubble, vector, parallel-coordinates, scatter-matrix and scatter-with-margins graphs have a **Plot** page as well: one colour, the **Opacity**, the symbols and their size, the **Largest bubble** (in points across), the symbols' border, the **Arrow width** and the line width, wherever the graph uses them (0.6.14).

On the **Plot** page of a graph of many variables, **Variables** says which variable takes each role: X, Y, Z or the bubble size, the colour, a ternary graph's corners, a vector's components, a wind rose's direction and speed (**Next in order** takes the next one). A 3D scatter or bubble graph can take its **Colour** from the **Row titles (groups)**, each group in its colour with a legend, or **None**. The list under it shows, hides and orders the variables (with no role chosen, the first ones take the roles), and gives each surface of a 3D surface from points, or each variable of a scatter matrix, a colour of its own; a matrix's **3D waterfall** lists its **Curves** to show, hide and colour. On the **Data Sets** page of a scatter of many variables, **Order** chooses the variable on X (the first one) (0.6.21).

The 2D density, clustered heat map, correlation plot and wind rose have a **Plot** page too (0.6.22). The **2D density**: **Contours** filled, lines or both, the lowest level filled or clear, and the points shown or hidden, with their colour, size and opacity. The **clustered heat map**: **Scale** by variable, by row or not at all; **Cluster** rows, variables, both or neither, with the linkage (Ward, average, complete, single) and the distance; the **Dendrograms**' share of the picture (0 hides them); the row titles; and each cell's value. The **correlation plot**: Pearson or Spearman and the decimals; the **Shape** (circles, squares, ellipses leaning with r, or whole coloured cells); what the **Triangles** show; and pairs that are **Not significant** crossed out or greyed. The **wind rose**: its colour map, 8, 16 or 32 **Sectors**, **Speed classes** typed as edges (2, 4, 8) or as equal steps, the **Radial scale** in percent or counts up to a maximum, and **Calm** winds below a speed, written in a circle at the middle. These graphs take their colour map, and every colour bar its **Colour bar numbers** (the formats of an axis, with decimals), from the same page. A **Taylor diagram** can show its standard deviations as shares of the reference's (normalised) and leave out the RMS difference arcs (**Format Graph › Data Sets**; the largest standard deviation is the X axis's maximum).

The rest of #135 (0.6.23): a **Venn diagram**'s **Data Sets** page sets its **Circles** (areas to scale, or equal circles), their **Opacity** and **Borders**, what is written **In each region** (the count, the percentage of all items, both or nothing) and where the **Names** go (outside, inside, in a legend or nowhere). An **estimation plot** shows the **Effect** as the mean difference (Welch), the median difference (bootstrap), Cohen's d or Hedges' g, with a 90, 95 or 99 % CI, the **Gap before it**, and the **Right axis**'s range and title. **3D ribbons** and **3D walls** set the **Ribbon width**, **Opacity**, **Edges**, one **Fill** colour (the lines keep their own), the **Names** in a legend instead of along the depth axis, and the Z range on the **Z Axis** page. A **parametric surface** has a **Plot** page: one colour or the colour map, opacity, grid lines and their density, and its true **Shape** or stretched to the box.

Column graphs (0.6.24): **No symbol** on a data set now hides its points on every column graph (violins, box plots and rainclouds included). The **Data Sets** page sets the **Point spread** (a bee swarm, a repeatable jitter or a straight line, and how wide), a violin's **Inside** mark (a quartile bar and the median, quartile lines, the median line or nothing), box **Notches** and **The mean as a symbol**, and the before–after **Joining lines** (grey, coloured by direction or one colour, with their width and opacity). **Kernel densities** draw their **Curves** as densities, counts per unit of X or scaled to a top of 1, with their width, filled or not and with or without the rug. Rainclouds take the Y axis's range and gridlines, ridgelines the X axis's range, and kernel densities both.

More for column graphs (0.6.30): every group can take the first one's **Symbols**; the **Mean line** has its own width, length and colour; **Values on bars** go past the bar's end, inside its middle or at its base, in their own size, with the **Decimals** they share with the table under the graph, which stands beside the bars on a horizontal graph. Box plots set the **Box** width and its whisker caps, the **Median line**'s colour and width, and the **Outliers**' symbol, size and colour. The series list of a Plot page (surfaces from points, 3D waterfalls, the scatter matrix) gives each series its own **Opacity**. The rest (0.6.31): **Violins** can all be as wide, all of equal area or as wide as their n, and **Split** pairs of groups share a violin, one half each ("A | B" below it); before–after graphs can hide the mean bars (**Means**); a raincloud's **Cloud** goes on either side, its **Box** white or in the group's colour, with its width and the points' spread, and the legend of the groups shows it; a ridgeline's **Curves** take their colours from the colour map, with their opacity and line width, and **Marks** adds quartile lines and a rug; kernel densities can have **A histogram behind**.

Grouped graphs and pies (0.6.32): bars arranged by data set can take **Each row's colour**, the same row alike in every data set, with the rows in the legend; grouped lines can be drawn **Lines apart** so their error bars don't cover each other, and each data set's **Line style** (also on radar graphs) is in the data sets table; **Segment labels** of stacked bars (and of a parts graph's bars, whose width follows **Bar width**) set the smallest segment labelled and their size, as heat maps' and pies' values do; radar graphs hide or size their **Symbols** and draw an **Error band** of the replicates' SD or SEM; 3D bars have their own **Bar depth**; and a donut shows several wholes **As nested rings**.

XY and survival graphs (0.6.33): an XY graph can **Fill between** two data sets' curves, in the first one's colour or its own, with its opacity; a waterfall can **Shift right** each curve by some X units more than the one before, and a **Scale bar** at the right gives the Y units the axis no longer shows; a polar graph's **Radius title** stands at the radius labels, along the left side, below the graph or not at all; survival curves mark **Censored** subjects with ticks, plus signs, crosses, circles or squares in their own size (or not at all), give the **Y axis** in percent or as a proportion, draw **Lines to each median**, and set the CI band's opacity.

Many variables (0.6.34): a ternary graph takes a **Colour** role like the 3D scatter (a fourth variable with a colour bar, or the row titles as groups with a legend), sets its **Grid** step and a 0–100 or 0–1 scale, and its **Points** can be named by their row titles or joined in row order; a 3D scatter draws drop lines down to a Z of your choice and **Shadows** of the points on the floor and the far walls; a 3D line draws one line per group when its Colour role is the row titles, and its **Ends** can be marked, with an arrow head at the end; a scatter with margins sets the **Margins**' size, the histograms' bins and their colour.

Matrices (0.6.35): a contour map's **Smoothing** draws it on a finer grid through a smooth surface, and its values on the lines take their own size and can label every nth line; a matrix heat map sets its **Cell values**' decimals and size and its **Colour scale** (square cells, logarithmic, or centred on a value); 3D matrix graphs set their **Box** (its size in the canvas, Z stretched or flattened, the walls in a colour), and a **Surface** can carry contour lines and take its light from any direction.

Fixes for testers (0.6.36): the axes' **Numbers** keep Engineering and Multiples of π (they fell back to Automatic); data sets added **From other tables** have every column the table's own data sets have (symbol border and fill, line, its width and style, error bars, Y axis), with their Automatic colours as drawn; the Graph Tools and Layout Tools headlines are as wide as their tabs. Then (0.6.37): a touchpad pinch zooms graphs and layouts smoothly with the fingers (a mouse notch still zooms about 10 %), and a pinch elsewhere in the window does nothing. A layout's **Font Size** says what it does: no graph's text smaller than it (3D graphs now too, with fewer numbers on a crowded 3D axis), or, with **Same size for all graphs**, every graph's text that size.

Fixes for testers (0.6.38): **Update now** asks to save unsaved changes first, as closing does; a graph zoomed wider than its page scrolls to its left edge beside Format Graph, and the room kept for the dialog follows where you drag it; **Contour lines on it** are drawn into a 3D surface, so the surface hides the parts behind it; and a touchpad pinch now reaches the window on Windows. Then (0.6.39): the status bar shows the **Memory** Datum Plot uses (the app, its window and the Python engines together), and its tooltip the engines' share and the most this run.

Correct numbers (0.6.40): a spectrum's top frequency (with an even number of points) shows its true amplitude, no longer double; **Replay Study** fails a study with a file missing, added or changed, a saved result missing, or nothing to check; DSC enthalpy follows the table's Y unit (W/g or mW/g give J/g; W or mW give J, or J/g with the **Sample mass**); a mean with a negative SD or SEM, or a fractional N, stops with a message naming the row. Then (0.6.41): every number in a result keeps its full precision beside the text shown to five digits: point at a rounded number to see it whole, **Copy full precision** copies a table with full numbers, the workbook export writes them, **Replay Study** compares them, and the AI Link reads them; with one value, SD, SEM, CI and CV show as —. Then (0.6.42): **Contour lines on it** draw quickly at any grid size, keep the grid lines at the spacing you set, and a gap in the data removes only the lines beside it. Then (0.6.43): in a surface from points, the Plot page's list gives each surface a **Colour map**: one colour, or a colour map over its own Z range with its own colour bar, titled with its name; surfaces in one colour stay in the legend, and the interactive 3D view follows. Then (0.7.0): **Help › Verification** runs the NIST Statistical Reference Datasets (83 cases: summary statistics, linear and nonlinear regression, one-way ANOVA) through the app's own analyses and shows, for each value, the certified answer, Datum Plot's answer and the digits that agree; **Save report…** keeps the list as a text file. The same release makes polynomial fits, one-way ANOVA on values far from zero and nonlinear fits more exact. Then (0.7.1): **Multiple regression** has a **Nonlinear** model: type your equation in the outcome Y (or a function of it, such as log(Y)) and the predictors X1, X2 …, with starting values if needed; the result gives each parameter with its standard error and CI, lists which data set is X1, X2 …, and plots the residuals. **Help › Verification** now includes NIST's last nonlinear case, which uses two X variables (85 cases). Then (0.7.2): **Descriptive statistics** can also give a **Bayesian estimate of the mean and SD**: the posterior mean, SD and 2.5 %, 50 % and 97.5 % quantiles of each, computed exactly with the usual noninformative prior; **Help › Verification** checks it with NIST's six Markov chain Monte Carlo cases (all of NIST's reference datasets are now in: 91 cases). Then (0.7.3): the unpaired **t-test** adds an **F test** of equal variances, **One-way ANOVA** shows the Brown-Forsythe and **Bartlett** statistics beside their P values, **Outliers** lists Grubbs' G step by step, and **Time series › Autocorrelation** adds a **runs test**; **Help › Verification** checks them with eleven worked examples of the NIST/SEMATECH e-Handbook (102 cases). Then (0.7.4): **Descriptive statistics** adds the **95% confidence interval of the SD**, **Normality tests** add the **normal probability plot correlation (PPCC)**, the runs test says how many values equal the median, and **Help › Verification** adds eight case studies of the NIST/SEMATECH e-Handbook (normal and uniform numbers, a random walk, cryothermometry, beam deflections, filter transmittance, a standard resistor, a heat flow meter: 110 cases). Then (0.7.5): **Calibration** with a quadratic fit gives each unknown's SD and 95% interval (the ends where the prediction bounds meet its response), **Calibration** and **Linear regression** take weights **1/X^k** with any power k, and **Help › Verification** adds the handbook's load cell calibration and Alaska pipeline fits (113 cases). Then (0.7.6): **Factorial design** shows each term's **coefficient** (half the effect) with its SE, the intercept, adjusted R² and residual SD; **N-way ANOVA** adds R², adjusted R², the root mean square error and the mean; **Help › Verification** adds the handbook's three designed experiments (a full factorial, a fractional factorial with centre points, a response surface: 116 cases). Then (0.7.7): **Descriptive statistics** can add a **tolerance interval** (the range that holds a chosen proportion of the population with a chosen confidence), **Distribution fit** offers the **Birnbaum-Saunders** and **3-parameter Weibull** distributions and lists every parameter in its own cell, **Time series › ARIMA** can add a **drift**, and **Help › Verification** adds the handbook's fatigue-life fits, aerosol ARIMA models and tolerance factors (120 cases).

Grouped graphs (0.6.25): **Lines** draw the error **As a shaded band** when asked, and a **heat map** shows the X and Y axes' titles. On the **Data Sets** page, grouped bars take a **Gap between bars** inside each group; **Stacks** can show **Each stack's total above it** and put **The last data set at the bottom**; a heat map's **Cells** can be swapped (**Rows across, data sets down**) and **Square**, its **Values** black or white by the cell, one colour or hidden, with their decimals, and **Cell borders**; a **radar** sets where its first spoke stands and whether the spokes run **Clockwise**, a **Grid** of circles or polygons, the **Values along a spoke** and its **Fill**; **3D bars** take their **Bar colours** from each data set or by height, with a colour bar.

Parts of a whole (0.6.26): the **Data Sets** page of a pie, donut or bars stacked to 100 % lists the **Slices** (the table's rows): each can be shown, hidden and ordered, take a colour of its own and, on a pie or donut, be **Pulled out**. **Labels** show the percent, the name, the value or a mix, inside the slices or **Outside, with lines**, with their decimals, the smallest slice labelled and their colour. **Slices** sets where the first one starts and whether they run **Anticlockwise**; **Small slices** below a percentage in every whole become one slice, Other; **Slice borders** take a colour and width. A donut's **Hole** sets its size and can hold text ({total} for the whole's total).

XY graphs (0.6.27): each data set's **Line style** (solid, dashed, dotted, dash-dot) is in the **Data Sets** table. The page also sets the **Lines** (straight, steps, or smooth: a curve that never goes past a point), **Fill under each curve**, **Symbols** every so many points and the error bars' width. A **waterfall**'s curves can be **Filled underneath** and take their colours **From the colour map**, with their **Names** at each line's end, in a legend or hidden. A **polar** graph sets where 0° stands and whether **Angles** run **Clockwise**, labels them in degrees or radians, and sets the angle of the **Radius labels**.

Graphs of many variables and matrices (0.6.28): 3D scatter, 3D line and 3D surfaces from points take the X, Y and Z axes' own titles. The **Plot** page of a **scatter matrix** sets its **Panels** (densities, histograms or names on the diagonal; r, scatter plots or nothing above it) and **Correlations** (r in one size, its decimals, a fitted line in each scatter). A **bubble** graph's **Bubble sizes** follow the area or the width, from a smallest size, and its **Bubble labels** are the size key and the row titles. A **vector field**'s **Arrows** set their length, head and pivot, and **Arrow lengths** draws them all one length or adds a reference arrow. A **contour map**'s **Levels** can be typed (0, 5, 10 or first:step:last), with those **Below zero dashed** and the labels' decimals.

![A matrix table as a contour map with a surface fit.](img/contour.png)

![A survival study: Kaplan-Meier curves with censored subjects marked.](img/survival.png)

XY graphs can also be polar graphs (**Format Graph › Graph › Polar**) or waterfalls, with each curve lifted above the last (**Graph › Graph Style › Waterfall**). Tables of many variables can be ternary graphs (the first three variables as shares of 100 %) bubble graphs (X, Y, bubble size and colour), 3D scatter graphs (X, Y, Z and colour) or vector fields (arrows at X, Y with their two components); grouped tables can be radar graphs (the rows are the spokes), and their bars, dots, box plots and violins can be arranged by row or by data set (**Format Graph › Arrange**: by data set, each data set is a block of its rows with its name underneath). Matrix tables can be drawn as contour maps, heat maps, 3D surfaces or wireframes. Wherever a graph has a colour bar (these, grouped heat maps, bubble, 3D scatter, 3D line and vector graphs), **Format Graph › Data Sets** sets its **Colour map**: twelve of them, ordered (Viridis, Magma, Inferno…), rainbow (Turbo) or diverging around a middle value (Cool–warm, Red–blue, Spectral), and **Reverse** turns any of them around. **Colour bar** puts the bar on the right, left, top or bottom, inside a corner of the plot, or hides it, turns it **Horizontal** or **Vertical** where its place leaves that open (the automatic place or a corner), and sets its length (% of the plot's side), its thickness (mm), its **gap** from the plot (mm; negative moves it closer), its own title, and its own **ticks** (length, width, direction) and outline. The Graph page's tick settings are the axes' (3D axes too), not the colour bar's. **Colour bar range** sets the values the colours span (empty: from the data) on maps, surfaces and every other colour-mapped graph; **Beyond the range** draws values above or below it in the end colour, leaves them out, or gives them a colour of their own, and **Triangle ends** marks the cut ends on the bar (0.5.22). On a heat map or a contour map, the readout under the mouse also gives Z (the cell's value on a heat map, read between the grid points on a contour map); 3D graphs show no readout, as a flat X and Y under the mouse would mislead.

An XY graph can also draw data sets of other XY tables, each with its own X values: **Format Graph › Data Sets › Add from Another Table…** lists their data sets, and the **From other tables** list sets each one's colour, symbol, size and line, or removes it. The graph follows those tables as they change (0.6.15).

Distributions (0.5.15): a column table can be a **Raincloud** (half a violin, a box and the points), a **Ridgeline** (each group's density on its own baseline) or **Kernel densities** overlaid; a table of many variables a **Scatter matrix** (every pair of variables, densities on the diagonal and the correlation r above it), a **Scatter with marginal distributions** (histograms, box plots or densities on the edges) or a **2D density** (contours over the points). **Format Graph › Density** sets the bandwidth (Scott's rule times a factor: larger is smoother), the margins and the ridgeline's overlap.

Tables of many variables can also be a **Clustered heat map** (rows and variables reordered by hierarchical clustering, with their dendrograms), a **Correlation plot** (circles sized and coloured by r, the values below the diagonal), **Parallel coordinates** (each row a line across the variables, coloured by its row title) or a **Wind rose** (direction in degrees, then speed, in 16 sectors). In **Format Graph › Data Sets**, **Y axis** puts a data set on the left, the right, or a **third** or **fourth** axis further out on the right, in the data set's colour.

More diagrams and 3D (0.5.17): a column table can be a **Venn diagram** (two or three data sets of items, each value an item such as a gene number; circle areas are the counts and each region shows its count) or a **Taylor diagram** (the first data set the reference, the others models: each model at its standard deviation and correlation, with arcs of equal centred RMS difference). An XY table can be **3D ribbons** or **3D walls** (each data set at its own depth). **Analyze › Parametric Surface** makes a table of U, V, X, Y and Z from three equations and draws the surface; a matrix's 3D surface can sit over its **contour map** (**Format Graph › 3D look**).

### 3D graphs

3D surfaces are lit, so their shape is easy to read (untick **Format Graph › Graph › Light shading** for flat colours), and **Shadows on the floor and walls** adds filled contours under the surface and its profiles on the back walls. Measured points that are not on a grid (X, Y and Z in a table of many variables) make a **3D surface from points**: Datum Plot joins them with triangles and shows the points on the surface. **Tilt** and **turn** set the view. Minor ticks (**Format Axes › Minor ticks**) work on 3D axes too, with their own length. 3D ticks follow the tick direction (the graph style's, or **Format Graph › Graph › Frame sides**: X and Y follow the bottom side, Z the left one) and start at the axis line (0.6.5). The **Z Axis** page (0.5.21) sets Z's range, title, major tick spacing and minor ticks; while it is left as it is, Z follows the Y axis as before. **Major tick spacing** works on all three 3D axes. On a page layout, a long title stays inside its panel.

More 3D graphs (**Graph › Graph Type**): **3D bars** for grouped tables (a bar per row and data set, as tall as the mean) and matrix tables (a bar per cell, coloured by Z); a **3D line** through X, Y and Z in row order, for paths and trajectories, coloured by a fourth variable if there is one; and **several surfaces in one plot**: in a table of many variables, every variable after X and Y becomes its own surface, each in its colour, with a legend.

**Graph › 3D View** opens any of these 3D graphs in a viewer drawn by your graphics card: drag to turn it, scroll to zoom, right-drag to move it. Surfaces that cross are always drawn right, as each pixel is sorted by depth. **Use This View** gives the graph the angle you see (its tilt and turn), so exports, layouts and prints draw it that way; **Copy View** copies what you see as a picture; **Reset** goes back to the graph's own view.

**Graph Tools › 3D**, beside **Format** whenever the graph is 3D, gathers these: **3D View**, **3D Type**, ready views (**Corner**, **Front**, **Side**, **Top**), **Turn Left**, **Turn Right**, **Tilt Up** and **Tilt Down**, **Light Shading**, **Shadows** and **Colour Map**. A **3D waterfall** (matrix tables) draws one curve per column, such as a spectrum per time, set back in depth and coloured by its column title. **File › Home › Examples** has eight ready-made 3D examples (the **3D** chip) to start from.

## Layouts and export

### Page layouts

A layout places several graphs and text on one page: a multi-panel figure for a journal, a poster or a slide.

**Linked Cursor** (on the layout's bar): move over any XY panel, and the same X is marked on every XY panel with each data set's value there. While it is on, its button is highlighted (0.6.4).

**Font ▾** (on the layout's bar): the font of the layout's text and panel letters, and **Same font for all graphs**, which draws every panel in that font without changing the graphs themselves. **Options › Font for new layouts** sets the font a new layout starts with. Moving or resizing a panel redraws only the page, so large layouts stay quick (0.6.6). **Font ▾ › Font Size** sets the layout's font size, the least size of its graphs' text, and **Same size for all graphs** gives every graph that size; **Panel Letter Size** sets the letters'. **Options** has the font size new layouts start with (0.6.17).

![A two-panel figure (Layout tab).](img/layout.png)

1. **Layout.** **New Layout**, **Panel Letters** (A, a, (a)), **Arrange** (line up and size panels), **Journal Figure** (a single or double column of a journal) and **Add Graph**.
2. **The page.** Drag a panel to move it; drag a corner to resize it. Right-click a panel for more choices.

The **Templates** group starts a **Poster** or a **Slide**. The **Export** group saves the page.

While a layout is open, the coloured **Layout Tools › Arrange** tab adds **Add Graph**, **Add Text**, **Grid**, **Bring to Front**, **Send to Back**, **Delete Item**, the **Align to Page** buttons (Left, Center, Right, Top, Middle, Bottom) for the selected panel, **Journal Figure**, **Panel Letters** and the export buttons. **Panel letters** follow the panels' order, and a new layout takes the graphs in the navigator's order. Right-click a panel › **Earlier in Order** or **Later in Order** to move it (and its letter) one place; **Letters by Position** (also in **Arrange**) letters the panels left to right, top to bottom. To zoom the page, use the **−** and **＋** buttons, [[Ctrl+=]] and [[Ctrl+−]], or [[Ctrl]] and the mouse wheel; [[Ctrl+0]] goes back to 100 %. Each layout keeps its own zoom while the app is open (0.5.23). **Add Text**, or a double-click on a text, opens the **Text** window: the words, **Size** (empty: the page's), **Rotation** (degrees, anticlockwise, about the middle of the text's box; **90°** for a label up the side), **Font** and **Bold**.

### Export

![File › Export: the formats.](img/export.png)

1. **File › Export** exports the open graph.
2. **Formats.** **PNG** for slides and the web; **TIFF** (300–1200 dpi, CMYK if asked) for journals; **SVG**, **PDF** and **EPS** vectors that stay sharp at any size. A heat map or a surface of thousands of cells makes a large vector file: tick **Format Graph › Graph › Vector files** to draw those layers as pixels at the export's dpi, while the axes, lines and text stay vector (off unless you tick it). **Copy picture** puts the graph on the clipboard.

Other ways to share, under **Tools**:

- **Export All Graphs** at once.
- **Workbook**: every table and result as sheets of a .xlsx or .ods file.
- **Slides**: every graph on its own slide, and a slide per result (.pptx or .odp).
- **Document**: the project's details, every graph with a caption, every result and the methods text (.docx or .odt).

Choose the file type in the Save dialog. The .ods, .odt and .odp files are OpenDocument, the open standard.

### Graphs you can edit again from a document

**Graph › Copy Embedded** (or right-click a graph) copies the graph with its data. Paste it into a document, slides or a workbook on Windows: it looks like the picture, and **double-clicking it there opens it in Datum Plot**. Change the data, colours or axes, then click **Update** in the bar at the top (or close the window and choose **Update and Close**): the graph in the document changes. The data travels inside the document, so a colleague with Datum Plot can open it too.

- **Copy Picture** stays the simple choice: a picture that is not linked to Datum Plot.
- On a Mac, or in a browser, the embedded graph shows as its picture and cannot be opened.
- The first graph of the window is the one the document shows.
- In a word processor, paste with **Paste Special › Datum Plot Graph Object** (a plain paste may give a picture).
- If double-clicking does nothing, **Help › Check Embedded Graphs** tests it and says what went wrong.

### Print

**File › Print** prints a graph with a header and footer, or saves it as a PDF.

## The Python console and automation

### Python console

The Python console runs your own Python code on the project's data.

![Tools › Python Console.](img/console.png)

1. **Code.** Write Python here. Your tables are ready as pandas DataFrames: `tables` lists them, `table(0)` is the first, `tables['Name']` one by its name.
2. **Run** (or [[Ctrl+Enter]]).
3. **Output.** What you print, the value of the last line, and any figure you draw with `plt`.
4. **How to use.** A short guide inside the console; **Examples** fills in working code to start from.

Ready to use: `np` (numpy), `pd` (pandas), `stats` (scipy.stats), `scipy` and `plt` (matplotlib). `new_table('Name', data)` adds a table to the project; `result('Analysis name')` gives an analysis's numbers. Variables stay between runs until you press **Reset**.

> **Note.** The console runs code you write, with your rights, like any Python script. Projects never contain code: opening a project from someone else never runs anything.

### Automation

![The Tools tab.](img/tools-tab.png)

1. **Python.** **Python Console**, **My Analyses** (code you saved with **Save As My Analysis**) and **Notebook** (the project as a Jupyter notebook: each analysis's code runs on the data sets that analysis used; code that needs data filled in first is shown as a sketch). **Study › Export Study** (also File › Export) saves the whole project as a study: one .zip with the project, each table's data (.csv), a manifest of the versions and of every analysis's settings and data sets with checksums, every result as shown and every graph (.svg). **Replay Study** opens one, checks the data against the checksums, runs every analysis again and lists what agrees (✓), what does not (✗) and notes such as a library version that changed; values agree within 1 part in 10 000. Without the window: `DatumPlot.exe --replay study.zip` writes the same list beside the study and ends with 0 when everything agrees. Your AI assistant can do both through the AI Link.

- **Analysis Template** repeats one table's analyses (with their options) and its graph's look on other tables. Each analysis's data sets are found in the other tables by name (case, spaces and units in brackets do not matter), so their order may differ; the dialog previews what each table gets, and an analysis whose data sets a table lacks (or has twice) is skipped with the reason. Untitled data sets go by place.
- **Batch Process** takes a template table and many files: each file becomes a table with those analyses and a graph, and the answers are listed together. X is the column with the template's X title wherever it is in each file (else the first), data sets are found by name, **Every sheet with numbers is a run** takes a workbook's other sheets too, and the summary gives each run's status (done, done with warnings, skipped and why) beside its answer.

### AI Link

**Tools › AI Link** lets your own AI assistant (Claude Desktop or Claude Code, through MCP, with your own account) read and change the project you have open.

1. **Turn on.** Only programs on this computer can reach the link, with a key that changes each time. It stays on until you turn it off.
2. **Add to Claude Desktop** (once). Datum Plot saves **Datum Plot.mcpb** in your Downloads folder; drag it onto Claude Desktop › Settings › Extensions and click **Install**. For Claude Code, copy the command in the dialog and run it once.
3. **Ask** in a new chat, for example *“Put these values in a column table with a graph”*.

Every change the assistant makes shows at once, is one step of **Undo**, and a note at the bottom says what was done. The assistant never saves your project unless you ask, and asks before deleting. It can make and fill tables, add analyses with the options you ask for (for example *“Compare these groups with a one-way ANOVA and Dunnett's test against Control”*), read their results and checks back to you, and set column formulas. It formats graphs as you ask (*“bars with SEM, 85 mm wide, Y axis from 0”*), looks at the finished graph to check its work, and saves it as a picture file where you tell it. Every other command has a tool too: page layouts, importing data files, exporting the project (workbook, slides, document, notebook), templates, and new or open projects; the assistant asks before it replaces a file or a project with unsaved changes.

## Files

- **Save** ([[Ctrl+S]]) keeps the whole project in one `.dplot` file: tables, analyses, graphs and layouts. Saving is atomic: a crash or a full disk never leaves a half-written file.
- **Open** ([[Ctrl+O]]) opens a `.dplot` file; you can also double-click it in Windows.
- Datum Plot saves a recovery copy every few minutes (**File › Options**). If it closes unexpectedly, it offers to recover your work at the next start.
- **Undo** and **Redo** ([[Ctrl+Z]], [[Ctrl+Y]]) go back through every change. The **▾** beside them in the quick access bar lists the last steps by name (such as *Typing* or *Format graph*); pick one to go back several steps at once. **Save As** sits there too.

## Help in the app

![The Help tab.](img/help-tab.png)

1. **Learn.** **Guide** (this guide), **Getting Started**, **Roadmap** (what Datum Plot will do, and when), **Glossary**, **What Is This Tool?**, **Statistics Guide**, **Test Chooser**, **Shortcuts** and **Tell Me**.
2. **Updates.** **Check for Updates**.

![Help › Guide: choose a language.](img/guide-dialog.png)

1. **Languages.** English, 中文 or Français. The guide downloads from GitHub, is checked against its checksum, is saved in your Downloads folder and opens.

## Which test when

| Your question | Your data | Analysis |
|---|---|---|
| Do two groups differ? | two columns of values | t-test (Mann-Whitney if not normal) |
| Did the same items change? | before and after, paired by row | paired t-test (Wilcoxon if not normal) |
| Do three or more groups differ? | columns of values | one-way ANOVA with multiple comparisons (Kruskal-Wallis if not normal) |
| Do two factors matter? | grouped table | two-way ANOVA (repeated measures if the same subjects are measured again) |
| Are proportions different? | counts | chi-square or Fisher's exact test |
| How are X and Y related? | XY | linear regression or curve fit |
| Do two variables move together? | two columns | correlation |
| Which of many genes or proteins changed? | grouped table, one row each, two data sets | multiple t-tests and a volcano plot |
| Do two methods agree? | paired values | Bland-Altman |
| Do two raters agree? | contingency table of paired ratings | Agreement (Cohen's kappa) |
| Do groups differ once a covariate is allowed for? | XY: covariate in X, one data set per group | ANCOVA |
| How well does a test detect a condition? | values of controls and cases | ROC curve |
| How long until an event? | times with events and censored subjects | Kaplan-Meier and log-rank |

> **Tip.** **Analyze › Test Chooser** asks these questions for you.

## Glossary

| Term | Meaning |
|---|---|
| **Data set** | One series of values in a table (a column, or a group of replicate columns). |
| **Replicate** | A repeated measurement of the same thing. |
| **SD** | Standard deviation: how spread out the values are. |
| **SEM** | Standard error of the mean: how precisely the mean is known (SD/√n). |
| **95% CI** | 95% confidence interval: the range that contains the true value with 95% confidence. |
| **P value** | How likely a difference this large would be if there were no real difference. |
| **Bayes factor (BF₁₀)** | How many times more likely the data are if there is a difference than if there is none; above 3 is moderate evidence for a difference, below 1/3 moderate evidence for none. |
| **R²** | The share of the variation that a fitted line or curve explains. |
| **Censored** | A subject whose event had not happened when it was last seen. |
| **Residual** | The distance of a point from the fitted curve. |

## Shortcuts and troubleshooting

### Shortcuts

| Keys | Action |
|---|---|
| [[Ctrl+S]] / [[Ctrl+Shift+S]] | Save / Save As |
| [[Ctrl+O]] / [[Ctrl+N]] | Open / New |
| [[Ctrl+Z]] / [[Ctrl+Y]] | Undo / Redo |
| [[Ctrl+C]] / [[Ctrl+V]] | Copy / paste (works with spreadsheets) |
| [[Ctrl+E]] | Exclude or include values |
| [[Ctrl+D]] | Fill down |
| [[Ctrl+C]] on a graph | Copy the graph as a picture |
| [[Ctrl+P]] | Print |
| [[Ctrl+K]] | Tell me what you want to do |
| [[F1]] | All shortcuts |

### Troubleshooting

- **The status bar says the graph engine is not available.** Click **Tools › Restart Engine**. If it still fails, reinstall Datum Plot from the Releases page; your projects are not affected.
- **An analysis says it cannot be worked out.** The message says why (too few values, identical values, a missing X). Fix the data or choose other data sets with **Change…**.
- **A graph shows no points on a log axis.** Values of zero or below cannot be drawn on a log axis; **Data › Check Data** finds them.
- **Something else went wrong.** That step is refused and your project stays as it was; the details are in `crash.log` in the app's data folder. Please report it with **Help › Report an Issue**.
