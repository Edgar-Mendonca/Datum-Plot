# Changelog

## 0.7.7 — 2027-01-02

Tolerance intervals, the Birnbaum-Saunders and 3-parameter Weibull distributions, ARIMA with drift, and the last of the NIST/SEMATECH e-Handbook examples

**New**
- **Tolerance intervals** (Descriptive statistics › Tolerance): the range that holds a chosen proportion of the population (e.g. 95%) with a chosen confidence (e.g. 95%), assuming normal data. Two-sided limits use Howe's factor, as in the NIST/SEMATECH e-Handbook; one-sided limits use the exact non-central t factor.
- **Distribution fit** offers the **Birnbaum-Saunders** (fatigue life) and **3-parameter Weibull** distributions, ticked on request because the 3-parameter fit is slower. A new **Parameters** table gives every estimate and SE in its own cell.
- **Time series › ARIMA**: an optional **drift**, a constant in a once-differenced model. The parameters name it, and the model table adds the residual SD beside σ².
- **Help › Verification** adds four more handbook examples, all agreeing:
  - the fatigue-life fits (gamma, Birnbaum-Saunders, 3-parameter Weibull);
  - the aerosol particle-size ARIMA(2,1,0) and ARIMA(0,1,1) with drift, including every standard error;
  - the tolerance factors k₂ = 2.217 and k₁ = 1.8740.
- This completes the handbook part of the plan: 120 cases, 118 agree, and the same 2 fits from a far-off start say they failed.

## 0.7.6 — 2027-01-01

The NIST/SEMATECH e-Handbook's designed experiments on Help › Verification, coefficients in Factorial design and fit statistics in N-way ANOVA

**New**
- **Factorial design** shows each term's **coefficient** (half the effect) and its standard error beside the effect, as most texts give them. The model table adds the intercept, adjusted R², the residual SD and its degrees of freedom.
- **N-way ANOVA** adds a **Goodness of fit** table: R², adjusted R², the residual SD (root mean square error), the mean of the response and the number of observations.
- **Help › Verification** adds the three designed experiments of the NIST/SEMATECH e-Handbook (section 5.4.7), all agreeing:
  - a 2⁵ full factorial on ceramic strength: all 25 sums of squares, R², adjusted R² and the root mean square error;
  - a 2⁵⁻¹ fractional factorial with centre points (catapult): every coefficient and its standard error;
  - a response surface in two factors (deposition uniformity): the full quadratic's coefficients, standard errors, R² and residual SD.
- 116 cases in all: 114 agree, and the same 2 fits from a far-off start say they failed.

## 0.7.5 — 2027-01-01

An interval for quadratic calibrations, weights 1/X^k, and the handbook's process-modelling examples on Help › Verification

**New**
- **Calibration with a quadratic fit** now gives each unknown's SD (s_x0) and 95% interval (before: "—"). The interval's ends are the concentrations where the 95% prediction bounds meet the unknown's response, as in the NIST/SEMATECH e-Handbook (section 4.6.1.10); it need not be symmetric.
- **Weights 1/X^k** with any power k, for measurements whose scatter grows as a power of X:
  - in Linear regression and the curve fits (Weighting › 1/X^k);
  - in Calibration (Weighting › 1/x^k, beside 1/x and 1/x²).
- **Linear regression**: a weighted line's prediction band now uses the weights the fit used.
- **Help › Verification** adds three handbook process-modelling examples, all agreeing:
  - the load cell calibration: load 1705106 ± 593 for a new deflection;
  - the Alaska pipeline line, unweighted;
  - the Alaska pipeline line weighted 1/X^1.5.
- 113 cases in all: 111 agree, and the same 2 fits from a far-off start say they failed.

## 0.7.4 — 2027-01-01

Eight NIST/SEMATECH e-Handbook case studies on Help › Verification, the 95% CI of the SD and the normal PPCC

**New**
- **Help › Verification** adds eight case studies from the NIST/SEMATECH e-Handbook (section 1.4.2): normal and uniform random numbers, a random walk, Josephson junction cryothermometry, beam deflections, filter transmittance, a standard resistor and a heat flow meter. Each checks, with the handbook's data:
  - the mean, median and SD;
  - the straight line on run order;
  - the lag-1 autocorrelation and the runs test;
  - the Anderson-Darling statistic and the normal probability plot correlation;
  - Grubbs' G;
  - the 95% confidence intervals of the mean and the SD.
- All eight agree to the 4 digits the handbook's single-precision output can carry. A few printed values are left out, each with the reason shown: values tied at the median in the runs test, tied data in Anderson-Darling, and two printed values that no usual formula gives.
- 110 cases in all: 108 agree, and the same 2 fits from a far-off start say they failed.

**In the results**
- **Descriptive statistics**: the **95% confidence interval of the SD**.
- **Normality tests**: the **normal probability plot correlation (PPCC)**.
- **Time series › Autocorrelation**: the runs test says how many values equal the median (they are left out).

## 0.7.3 — 2027-01-01

NIST/SEMATECH e-Handbook worked examples on Help › Verification, and the statistics they print shown in the results

**New**
- **Help › Verification** adds eleven worked examples from the NIST/SEMATECH e-Handbook of Statistical Methods (section 1.3.5), with the handbook's own data. All eleven agree:
  - the mean, SD and 95% confidence interval;
  - one- and two-sample t-tests;
  - the F test for two variances;
  - one-way ANOVA with Bartlett's and Levene's tests;
  - a four-factor ANOVA;
  - autocorrelation;
  - the runs test;
  - Grubbs' outlier test.
- The handbook prints rounded, single-precision results, so each value needs its printed digits less one.
  - In the four-factor ANOVA the handbook's own sums of squares are off in the fifth digit. Exact arithmetic on the published data gives Datum Plot's values, and the report says so.
  - 102 cases in all: 100 agree, and the same 2 fits from a far-off start say they failed.

**In the results**
- **t-test** (unpaired): an **F test** of equal variances (F, its degrees of freedom and P), and the t value kept at full precision.
- **One-way ANOVA**: the Brown-Forsythe statistic W and **Bartlett's** statistic T are shown beside their P values.
- **Outliers**: a table of Grubbs' test step by step (the value tested, G, the critical G, n).
- **Time series › Autocorrelation**: a **runs test** (values above and below the median: runs, Z, P).

## 0.7.2 — 2027-01-01

Bayesian estimate of a mean and SD, and NIST's six MCMC cases: every NIST reference dataset on Help › Verification

**New**
- **Bayesian estimate of a mean and SD** (Analyze › Descriptive statistics › Bayesian). For each data set, a second table gives the posterior mean, SD and 2.5%, 50% and 97.5% quantiles of the mean and of the SD, under the usual noninformative prior.
  - They are computed exactly (no random sampling), so the same data always give the same numbers.
  - The 95% credible interval of the mean equals the usual 95% confidence interval; the SD's interval is new.
- **Help › Verification** now includes NIST's six Markov chain Monte Carlo cases. The hardest have 13 and 14 identical leading digits; on those, the report explains how many digits of the spread a computer number can keep.
  - All of NIST's Statistical Reference Datasets are now covered: 91 cases. 89 agree, and the same 2 fits from a far-off start say they failed.

## 0.7.1 — 2027-01-01

Nonlinear regression with several X variables, and NIST's last nonlinear case on Help › Verification

**New**
- **Nonlinear regression with several X variables** (Analyze › Multiple regression › Model: Nonlinear). Type your own equation in the outcome Y and the predictors X1, X2 …, for example `log(Y) = lnA - E/X1 + m*log(X2)` for a rate law in temperature and concentration. The left side can be Y or a function of it, such as log(Y); starting values are optional.
  - The result gives each parameter with its standard error and 95% CI, R², Sy.x, the sum of squares, AICc and the fit status.
  - It also lists which data set is X1, X2 …, gives the correlation of the parameters, and plots the residuals against the fitted values.
  - The fit is refined to full precision, as the curve fits are since 0.7.0.
- **Help › Verification** now includes NIST's last nonlinear case (Nelson), which uses two X variables. It agrees to 8 digits from both starting points: 85 cases, 83 agree, and the same 2 fits from a far-off start say they failed.

## 0.7.0 — 2027-01-01

Help › Verification against the NIST reference datasets, with more exact nonlinear, polynomial and ANOVA results

**New**
- **Help › Verification**: the NIST Statistical Reference Datasets, published reference problems with certified answers, run through Datum Plot's own analyses. There are 83 cases:
  - 9 of summary statistics;
  - 11 of linear and polynomial regression;
  - 11 of one-way ANOVA;
  - 26 nonlinear fits, each from both of NIST's starting points.
- For each value the dialog shows the certified answer, Datum Plot's answer and how many significant digits agree. **Copy report** and **Save report…** keep the full list as text.
- Result: 81 cases agree. The other 2 are nonlinear fits from NIST's far-off first start: they do not reach the answer, and the app says so itself ("did not converge", "ambiguous fit"), so no wrong answer is given silently. From the second start both agree.
- Where the data hold fewer digits than a computer number can carry through, the case says so and asks for what can be reached.
- The data files come with the app, and the same check runs before every release.

**More exact**
- **Nonlinear fits**: after the fit, a final refinement brings the estimates to 8–11 significant digits and the standard errors to 7–10 (before: about 5 and 4).
- **Polynomial regression**: high orders keep their digits. An order-10 fit on NIST's hardest case went from no correct digit to 7, and quadratic fits from 6 to 12.
- **One-way ANOVA** on values far from zero (such as 1000000000000.4) keeps every digit the data allow.
- **Fit and rank models**: two ways of writing the same curve now tie exactly, and the library's order decides which is listed first.

## 0.6.43 — 2027-01-01

A colour map and colour bar for each surface from points

**New**
- **A colour map for each surface** (surfaces from points, Format Graph › Plot): the list of surfaces has a **Colour map** column.
  - Each surface takes one colour (as before) or a colour map over its own Z range.
  - Each mapped surface gets its own colour bar, titled with its name, in the order of the list. The graph's colour bar settings apply to all of them.
  - Surfaces in one colour stay in the legend.
  - The interactive 3D view colours the surfaces the same way (with a colour bar when one surface is mapped).
- The AI Link can set it too (a data set's `cmap`).

## 0.6.42 — 2026-12-31

Contour lines on 3D surfaces: a bounded grid at any data size, the grid lines back, and gaps handled locally

**Fixed**
- **Contour lines on a 3D surface** (since 0.6.38):
  - They are drawn on a grid of about 100 × 100 cells whatever the data's size: finer than a small grid, coarser than a large one. A 300 × 300 matrix used to draw 90 000 cells.
  - The surface's grid lines appear again, at the spacing set with Grid density ("every nth line"); they used to vanish.
  - A missing value removes only the lines around it; one empty cell used to turn every line off.

## 0.6.41 — 2026-12-30

Full-precision results beside the rounded text, and no SD from one value

**New**
- **Full-precision results**: every number in a result keeps its full precision beside the text shown to five significant digits.
  - Point at a rounded number to see its full value.
  - **Copy full precision**, beside Copy, copies a table with the full numbers for calculations in a spreadsheet. Copy still copies the table as shown, for documents.
  - The workbook export (.xlsx, .ods) writes the full numbers.
  - **Replay Study** compares the full numbers (to one part in a million) as well as the shown text. Studies made before 0.6.41 are compared as before.
  - The AI Link's results give the full numbers as `values`.

**Fixed**
- **Descriptive statistics with one value**: SD, SEM, CI and the coefficient of variation show as — (they cannot be worked out from one value), no longer 0 or 0 %.

## 0.6.40 — 2026-12-30

Correct numbers: the spectrum's top-frequency amplitude, strict study replay, DSC enthalpy units, entered SD and N checked

**Fixed** (found by an independent review of 0.6.39 and checked here)
- **Spectrum (FFT)**: with an even number of points, the highest frequency (the Nyquist frequency) showed twice its true amplitude, in Signal processing and in the spectrum of a selected region. Other frequencies were right.
- **Replay Study**: a study now fails replay when a file it lists is missing, a file was added or changed, an analysis's saved result is missing, or there is nothing to check. Before, a trimmed or empty study could pass with "0 checks agree".
- **DSC enthalpy units**: the enthalpy follows the table's Y unit. W/g and mW/g give J/g; W or mW (not per gram) give J, or J/g when you enter the new **Sample mass**; any other unit is reported as unit × s. Before, it was always labelled J/g, so heat flow in mW/g gave a number 1000 times too large.
- **Mean, SD (or SEM) and N entered**: a negative SD or SEM, or an N that is not a whole number, now stops the graph or analysis with a message naming the data set and row. Before, it gave a negative error bar or an N cut to a whole number.
- **TGA without percent** (an option set through the AI Link): masses are labelled in the table's Y unit, not %.
- **Large tables**: an infinite value counts as empty everywhere.

## 0.6.39 — 2026-12-29

Memory use in the status bar

**New**
- **Memory in the status bar**: the status bar shows how much memory Datum Plot uses, refreshed every few seconds. The figure covers the app, its window and the Python engines together; its tooltip gives the engines' share and the most used this run.

## 0.6.38 — 2026-12-29

Testers' fixes: save before updating, zoomed graphs beside Format Graph, contour lines hidden by their surface, the touchpad pinch on Windows

**Fixed** (testers' reports)
- **Updating**: Update now asks to save unsaved changes first (Save, Don't Save or Cancel), as closing the app does. It used to start the installer at once, which closed the app and lost them.
- **Zoomed graphs beside Format Graph**: a graph zoomed wider than its page now scrolls to its left edge; part of it used to stay out of reach. The room kept on the right for Format Graph follows where you drag the dialog, and there is none once it is on the left half.
- **Contour lines on a 3D surface**: they are now drawn into the surface itself, so the surface hides the parts behind it. Since 0.6.35 they were drawn over it and showed through.
- **Touchpad zoom on Windows**: the window now receives a touchpad pinch. Tauri had switched the gesture off with the browser's own zoom keys, so 0.6.37's smooth zoom never saw it.

## 0.6.37 — 2026-12-28

Touchpad zoom on graphs and layouts, and a layout's font size reaching 3D graphs

**New**
- **Touchpad zoom**: a pinch on a touchpad zooms graphs and layouts smoothly, following the fingers. A mouse wheel notch with Ctrl still zooms about 10 %. A pinch elsewhere in the window does nothing.

**Fixed**
- **A layout's font size and 3D graphs**: no text of a 3D graph on a layout is now smaller than the layout's font size, as was already so for flat graphs. 3D graphs draw their numbers and titles a little smaller than the font size so they fit their box, which left them smaller than the graphs beside them. A crowded 3D axis shows fewer numbers when they grow, unless you set its tick step.
- The layout's **Font Size** menu now says what it does: no graph's text smaller than it, or, with **Same size for all graphs**, every graph's text that size. A graph with a larger size of its own keeps it.

## 0.6.36 — 2026-12-28

Testers' fixes: engineering and π axis numbers kept, data sets from other tables with every setting and their automatic colours, tab headlines that fit

**Fixed** (testers' reports)
- **Axis numbers**: Engineering (10k, 2.5m) and Multiples of π now stay chosen. They fell back to Automatic at once, on every axis, and the AI Link's requests for them were dropped too.
- **Data sets from other tables** (Format Graph › Data Sets › From other tables):
  - their colour shows as drawn, marked automatic (it showed near-black), and Automatic can be chosen again;
  - they have every column the table's own data sets have: symbol border and fill, filled or not, the line, its width and style, the error bars' colour and the Y axis (left, right, third, fourth), and Show.
- **Ribbon**: the Graph Tools and Layout Tools headlines are as wide as their tabs. They were wider, and grew with every tab.

## 0.6.35 — 2026-12-28

Matrices: smooth contours with sized and spaced labels, heat map scales and values, the 3D box, contour lines on a surface and its light

**New** (matrices, on Format Graph › Plot)
- **Contour maps**:
  - smoothing draws them on a finer grid through a smooth surface;
  - the values on the lines take their own size;
  - every nth line can be labelled.
- **Heat map of a matrix**:
  - the values' decimals and size;
  - square cells;
  - a logarithmic colour scale, or colours centred on a value.
- **3D matrix graphs**:
  - the box's size in the canvas;
  - Z stretched or flattened;
  - the walls in a colour.
- **3D surface**:
  - contour lines on it;
  - the light from any direction.

## 0.6.34 — 2026-12-27

Many variables: ternary colours, names, grid and scale; 3D scatter shadows and drop planes; 3D lines per group with ends and arrows; the margins' size, bins and colour

**New** (graphs of many variables, on Format Graph › Plot)
- **Ternary**:
  - coloured by a fourth variable (with a colour bar) or by the row titles as groups (with a legend), chosen in the Colour role;
  - the grid's step and a 0–100 or 0–1 scale;
  - points named by their row titles or joined in row order.
- **3D scatter**:
  - drop lines to a Z of your choice;
  - each point's shadow on the floor and the far walls.
- **3D line**:
  - one line per group when the Colour role is the row titles;
  - start and end marked, and an arrow head at the end.
- **Scatter with margins**: the margins' size, the histograms' bins and their colour.

**Unchanged**: a ternary graph keeps its one colour unless its Colour role names a variable or the row titles.

## 0.6.33 — 2026-12-27

XY and survival graphs: fill between two curves, slanted waterfalls with a scale bar, the polar radius title's place, censor marks, proportion scale and median lines

**New** (XY and survival graphs, on Format Graph › Data Sets)
- **Fill between two curves**: pick two data sets; the area between them takes the first one's colour or its own, with its opacity.
- **Waterfall**:
  - each curve can shift right by some X units more than the one before;
  - a scale bar at the right gives the Y units.
- **Polar**: the radius title can stand at the radius labels, along the left side, below the graph, or be hidden.
- **Survival curves**:
  - censored subjects marked with ticks, plus signs, crosses, circles or squares, in their own size, or not marked;
  - Y in percent or as a proportion;
  - lines to each median;
  - the CI band's opacity.

## 0.6.32 — 2026-12-27

Grouped graphs and pies: colour by row, lines apart, segment labels and label sizes, radar symbols and error band, 3D bar depth, nested rings

**New** (grouped graphs and pies, on Format Graph › Data Sets)
- **Colour by row**: bars arranged by data set can take each row's colour, the same row alike in every data set; the legend then names the rows.
- **Grouped lines**:
  - drawn a little apart, so error bars at one row don't cover each other;
  - each data set's line style (also on radar graphs) in the data sets table.
- **Segment labels**: stacked bars, and a parts graph's bars, set the smallest segment labelled and the labels' size.
- **Label sizes**: heat map and pie labels have their own size.
- **Radar**:
  - symbols at the spokes can be hidden or sized;
  - an error band of the replicates' SD or SEM.
- **3D bars**: a depth of their own.
- **Parts of a whole**:
  - the bars follow Bar width;
  - a donut can show several wholes as nested rings.

## 0.6.31 — 2026-12-27

Column graphs: split violins and their scale, before–after without means, raincloud, ridgeline and density options

**New** (column graphs, on Format Graph › Data Sets)
- **Violins**: all as wide, all of equal area, or width by n.
- **Split violins**: pairs of groups share a violin, one half each, labelled "A | B".
- **Before–after**: the mean bars can be hidden.
- **Raincloud**:
  - the cloud on either side;
  - the box white or in the group's colour, with its width;
  - the points' spread;
  - a legend of the groups.
- **Ridgeline**:
  - colours from the colour map;
  - the fill's opacity and the line's width;
  - quartile lines and a rug.
- **Kernel densities**: a histogram behind the curves.

## 0.6.30 — 2026-12-27

Column graphs: one symbol for all groups, the mean line, values on bars and the table beside horizontal bars, box details; opacity per series

**New** (column graphs, on Format Graph › Data Sets)
- **One symbol for all groups**: every group can take the first group's symbol.
- **Mean line**: its own width, length and colour.
- **Values on bars**:
  - past the bar's end, inside its middle, or at its base;
  - in their own size;
  - with decimals.
- **Table under the graph**: on a horizontal graph it now stands beside the bars, and it takes the same decimals.
- **Box plots**:
  - the box's width;
  - the whisker caps' width;
  - the median line's colour and width;
  - the outliers' symbol, size and colour.
- **Opacity per series**: the series list of a Plot page (surfaces from points, 3D waterfalls, the scatter matrix) gives each series its own opacity.

## 0.6.29 — 2026-12-26

Legends on broken axes and small graphs fixed; significance stars and P values take a size of their own

**Fixed**
- **Broken axes:** a legend with a title or a frame squeezed both parts of the plot into thin strips, with the upper part's numbers running into each other. Now it sits over the plot without taking any room from it, as a plain legend always did.
- **Small graphs:** a legend beside a plot too small to hold it moves under the plot, in as many columns as fit, instead of crushing the plot or running past the picture's edge.

**New**
- **Graph › Text sizes › stars and P values:** the significance stars, "ns", P values and letters take a size of their own. Leave it empty to keep following the font size. Like the other text sizes, it keeps its proportion on a layout.

## 0.6.28 — 2026-12-25

Many-variable and matrix graphs: 3D axis titles honoured, scatter matrix panels, bubble sizing and labels, vector arrows, typed contour levels

**Fixed**
- 3D scatter, 3D line and 3D surfaces from points now use the X, Y and Z axes' own titles. They used to always show the variables' names.

**New** (graphs of many variables and matrices, on Format Graph › Plot)
- **Scatter matrix**:
  - the diagonal as densities, histograms or names;
  - above it r, scatter plots or nothing;
  - r in one size and with its decimals;
  - a fitted line in each scatter;
  - the first row now has its Y label.
- **Bubbles**:
  - the value sets the area or the width;
  - the smallest bubble's size;
  - the size key on or off;
  - row titles on the bubbles.
- **Vector field**:
  - the arrows' length and head;
  - from, centred on or ending at each point;
  - all one length;
  - a reference arrow.
- **Contour map**:
  - typed levels (0, 5, 10, or first:step:last such as 0:2:20);
  - levels below zero dashed;
  - the line labels' decimals.

## 0.6.27 — 2026-12-23

XY graphs: line styles per data set, straight, stepped or smooth lines, fills, symbols every nth point, waterfall and polar options

**New** (XY graphs, on Format Graph › Data Sets)
- **Line style per data set**: solid, dashed, dotted or dash-dot. It also applies on polar graphs and waterfalls.
- **Lines**:
  - straight, steps, or smooth (a curve that never goes past a point);
  - fill under each curve;
  - a symbol every so many points;
  - the error bars' line width.
- **Waterfall**: curves filled underneath; colours from the colour map; the names at each line's end, in a legend, or hidden.
- **Polar**:
  - where 0° stands, and clockwise or anticlockwise;
  - angle labels in degrees or radians;
  - the angle the radius labels stand along.

## 0.6.26 — 2026-12-23

Pies and donuts: a slices list with colours and pull-out, labels inside or outside, start, direction, borders, the donut's hole, and small slices as Other

**New** (parts of a whole, on Format Graph › Data Sets)
- **Slices list**: the parts of a pie, donut or 100 % bars (the table's rows). Each can be shown, hidden, ordered and given a colour of its own; on a pie or donut, it can be pulled out.
- **Labels**:
  - percent, name, value, or name or value with the percent, or none;
  - inside the slices, or outside with leader lines;
  - their decimals, the smallest slice that gets one (4 % as before), and their colour.
- **Shape**:
  - where the first slice starts, and clockwise or anticlockwise;
  - slice borders' colour and width;
  - a donut's hole size and text in the hole ({total} gives the whole's total).
- **Small slices**: parts below a percentage in every whole are shown together as Other.

## 0.6.25 — 2026-12-23

Grouped graphs: shaded bands and heat map titles honoured, the gap inside groups, stack totals and order, heat map cells, radar layout, 3D bars by height

**Fixed**
- Grouped **line** graphs now draw the error as a shaded band when asked. The setting was ignored on them.
- A grouped **heat map** now shows the X and Y axes' titles. The colour bar keeps its own title (Colour bar title, or the table's Y title as before).

**New** (grouped and contingency graphs, on Format Graph › Data Sets)
- **Grouped bars**: a gap between the bars inside each group.
- **Stacked bars**: each stack's total above it, and the last data set at the bottom.
- **Heat map**:
  - rows and data sets swapped, and square cells;
  - the values black or white by the cell, in one colour, or hidden, with their decimals;
  - cell borders.
- **Radar**:
  - where the first spoke stands and which way they run;
  - a grid of circles or polygons;
  - values along a spoke on or off;
  - the fill on or off, and its opacity.
- **3D bars**: coloured by each data set or by height, with a colour bar.

## 0.6.24 — 2026-12-23

Column graphs: No symbol honoured, axis ranges on distribution graphs, point spread, violin marks, notches, joining lines and density options

**Fixed**
- **No symbol** on a data set now hides its points on every column graph. It used to fall back to circles, on violins too.
- Rainclouds now follow the Y axis's range and gridlines, ridgelines the X axis's range, and kernel densities both, plus their line width.

**New** (column graphs, on Format Graph › Data Sets)
- **Point spread**: a bee swarm, a repeatable jitter or a straight line, and how wide.
- **Violins**: inside, a quartile bar and the median, quartile lines, the median line, or nothing.
- **Box plots**: notches (the median's 95 % confidence interval) and the mean as a symbol.
- **Before–after**: joining lines in grey, coloured by direction (up or down) or in one colour, with their width and opacity.
- **Kernel densities**: curves as densities, counts per unit of X or scaled to a top of 1; filled or not; with or without the rug.

## 0.6.23 — 2026-12-23

Options for Venn diagrams, estimation plots, 3D ribbons and walls and parametric surfaces; the new Plot pages laid out properly

**New**
- **Venn diagram** (Format Graph › Data Sets):
  - circles to scale or equal;
  - their opacity and borders;
  - what each region shows: the count, the percentage of all items, both, or nothing;
  - the names outside, inside, in a legend or hidden.
- **Estimation plot**:
  - the effect as the mean difference (Welch), the median difference (bootstrap), Cohen's d or Hedges' g;
  - a 90, 95 or 99 % confidence interval;
  - the gap before the effect;
  - the right axis's range and title.
- **3D ribbons and walls**:
  - the ribbon width, opacity and edges;
  - one fill colour while the lines keep their own;
  - the data sets in a legend instead of along the depth axis;
  - the Z Axis page's range now applies.
- **Parametric surface**: a Plot page with one colour or the colour map, opacity, grid lines and their density, and its true shape or stretched to the box.

**Fixed**
- On the Plot pages added in 0.6.22 (2D density, clustered heat map, correlation plot, wind rose), the options pushed the rest of the page out of line. Every option now sits beside its label.
- The Variables row no longer stretches each choice across the window.
- The machine-learning regression now gives the same numbers for the same seed on any computer: it trains on one thread.

## 0.6.22 — 2026-12-21

Plot pages for the 2D density, clustered heat map, correlation plot and wind rose; colour bar number formats; normalised Taylor diagrams

**New**
- **Format Graph › Plot** for four more graphs of many variables:
  - **2D density**: filled contours, lines or both; the lowest level filled or clear; the points shown or hidden, with their colour, size and opacity.
  - **Clustered heat map**:
    - scale by variable, by row or not at all;
    - cluster rows, variables, both or neither, with Ward, average, complete or single linkage and the distance;
    - the dendrograms' size, or none;
    - row titles; each cell's value.
    - Its colour map is now yours to choose (red–blue as before unless you pick another).
  - **Correlation plot**:
    - Pearson or Spearman, and the decimals;
    - circles, squares, ellipses that lean with r, or whole coloured cells;
    - what each triangle shows;
    - pairs that are not significant crossed out or greyed.
    - Its colour map is now yours to choose.
  - **Wind rose**:
    - its colour map;
    - 8, 16 or 32 sectors;
    - speed classes typed as edges (2, 4, 8) or as equal steps;
    - the radial scale in percent or counts, up to a maximum you set;
    - calm winds below a speed, written in a circle at the middle.
- Every colour bar can format its numbers like an axis (plain, scientific, percent, thousands, engineering) and set their decimals.
- **Taylor diagram**: standard deviations as shares of the reference's (normalised), and the RMS difference arcs can be switched off.

## 0.6.21 — 2026-12-21

Choose which variable takes each role on graphs of many variables, and show, hide, order and colour their series

**New**
- Graphs of many variables: **Format Graph › Plot › Variables** says which variable takes each role. This covers X, Y and Z, the bubble size and the colour, a ternary graph's corners, a vector field's components, and a wind rose's direction and speed. You no longer need to reorder the table's columns.
- A 3D scatter or bubble graph can take its colour from the row titles: each group gets its own colour and a legend entry. Or choose no colour variable at all. The interactive 3D viewer follows these choices.
- The Plot page lists the variables, to show, hide and order them. Each surface of a 3D surface from points, and each variable of a scatter matrix, can have its own colour.
- A matrix's 3D waterfall lists its curves, to show, hide and colour each one.
- On a scatter of a table of many variables, **Format Graph › Data Sets › Order** chooses the variable on X.

**Changed**
- A 3D scatter's symbol choice now reads "Circle (usual)" instead of "As the first data set".

## 0.6.20 — 2026-12-21

Formulas kept by Change Table Type, and a complete AI Link.

**Fixed**
- Change Table Type keeps column formulas. The data set letters in them move to the new places: X becomes A when an XY table becomes a column table, and back. A formula is kept when every data set it uses stays a single column. The new table's notes name any formula left out.
- AI Link:
  - **set_graph** and **add_graph** accept every graph type the window offers, including raincloud, ridgeline, densities, estimation plots, Venn and Taylor diagrams, the graphs of many variables and 3D ribbons and walls.
  - **get_graph**'s help explains every setting: colour bars, lines and ticks, frame sides, the legend's fields, the Plot page, tick label factors and decimals, notes' line style and layer, and more. The palette list includes every colour map.
  - **set_graph** and **add_graph** answer with the settings that changed, and list under `dropped` any value the graph keeps differently (cleared, clipped or replaced), instead of the whole settings tree.
  - **new_table** with `col: -1` (row titles first) on a column, grouped, contingency or parts table now puts the values into the data sets, not the hidden X column. Its description has a grouped example.
  - **list_operations** names GraphSet and AddGraph.

## 0.6.19 — 2026-12-21

Testers' fixes: every graph inside its picture, and the Taylor diagram.

**Fixed**
- Every graph keeps its text, titles and legend inside its picture. When something would cross the edge (a legend outside the plot, the labels of a polar or 3D graph), the plot shrinks to make room. A legend wider than its plot gets a smaller font.
- A legend in the **Best place** that would still cover data now goes outside the plot.
- The Taylor diagram:
  - fits its picture at any size, with fewer correlation ticks on a small graph and the "Correlation" title clear of them;
  - leaves hidden data sets out and draws each in its own symbol;
  - puts its legend where the Legend page says;
  - takes the X axis's maximum and tick step for its standard deviations.
  - Format Graph › Data Sets sets its **Correlation ticks**, and whether the legend shows r and RMSD (only when there is room, unless you choose).

## 0.6.18 — 2026-12-21

Testers' fixes: settings that were ignored, and the legend's size.

**Fixed**
- Stacked to 100 % no longer fails when a row is hidden, and each bar reaches 100 % of the data sets shown.
- Hidden rows and the row order now apply to radar graphs, grouped 3D bars, pies and donuts. A part keeps its colour when another is hidden.
- Grouped 3D bars use the data sets' colours, hide hidden data sets, and take the X, Y and Z axis titles.
- Stacked bars take each data set's fill, strength, border and pattern. **Values on bars** writes each segment's value, or its percentage, inside it.
- Bars stacked to 100 % of parts of a whole can lie sideways, and take gridlines and an X title.
- An axis with only a minimum or only a maximum typed now uses it. This also works on bubble graphs, which ignored axis ranges.
- Polar graphs:
  - take the angle's range (a sector) and step;
  - take the radius's range and step;
  - show both axis titles.
- Radar graphs take the Y axis's tick step. 3D waterfalls and wireframes take their own Z title.
- Matrix, 3D and polar axes no longer offer a log scale they cannot draw. Nested graphs' Data Sets list shows the symbols they draw, not bar settings.

**New**
- Format Graph › Legend has the legend's **Text size**. On a layout, every text size a graph has set (title, axis titles, numbers, legend) keeps its proportion to the graph's font size.

## 0.6.17 — 2026-12-20

Notes above or below the data, and a layout's font size.

**New**
- Notes can be drawn under the data: tick **Below data** in Format Graph › Notes. The ▲ ▼ buttons order the notes, and later ones are drawn over earlier ones.
- A layout's **Font ▾** menu sets:
  - its **Font Size** (the smallest size of its graphs' text);
  - **Same size for all graphs**, which gives every graph that size;
  - its **Panel Letter Size**.
- Options › Font for new layouts also sets the font size a new layout starts with. Posters and slides keep their own sizes.

## 0.6.16 — 2026-12-20

Testers' fixes: Esc, ribbon tabs and regions.

**Fixed**
- Esc closes a window even after you have clicked outside it. With several windows open, Esc closes the top one first, one at a time, and a click anywhere on a window brings it to the top.
- Esc stops Zoom to a Box, Pan and Region Tools wherever the keyboard is, also when they were chosen from the right-click menu.
- A graph's extra ribbon tabs (such as Format and 3D under Graph Tools) sit side by side instead of one above the other, so they take no room from the graph.
- Dragging a region's edge or the region itself moves its rectangle as you drag, and the region is worked out once when you let go. Over the edges the pointer becomes a resize arrow.

## 0.6.15 — 2026-12-19

Data from other tables on one graph, each with its own X values.

**New**
- An XY graph can draw data sets of other XY tables, each with its own X values. No need any more to stack them in one table.
  - Format Graph › Data Sets › **Add from Another Table…** lists the other tables' data sets.
  - The **From other tables** list sets each one's colour, symbol, size and line, or removes it.
- The graph follows those tables as they change, also on layouts, in exports and in embedded graphs. Hovering a point names its data set and its table.

## 0.6.14 — 2026-12-19

A Plot page for the other graphs of many variables.

**New**
- Ternary, bubble, vector, parallel-coordinates, scatter-matrix and scatter-with-margins graphs (tables of many variables) also get a **Plot** page instead of a list of data sets. Each graph shows the options it uses:
  - One colour (instead of the scheme or the colour map), and the **Opacity**.
  - The symbols and their size, and the symbols' border.
  - The **Largest bubble**, in points across.
  - The **Arrow width**, and the width of parallel-coordinates lines.

## 0.6.13 — 2026-12-19

A Plot page for 3D scatter, 3D lines and surfaces from points.

**New**
- 3D scatter, 3D lines and surfaces from points (tables of many variables) also get a **Plot** page instead of a list of data sets:
  - One colour or the scheme (or the fourth variable's colour map), and the **Opacity**.
  - The **Symbols** and their size.
  - The symbols' border (white, a colour of its own, or none).
  - **Drop lines** from each point down to the floor.
  - The line width of 3D lines, and the triangles' edges on surfaces.
  - Whether the **Measured points** show, and their size.

## 0.6.12 — 2026-12-19

A Plot page for matrix graphs, and a matrix's X and Y values.

**New**
- On a matrix graph (contour map, heat map, 3D surface, wireframe, 3D bars, 3D waterfall), Format Graph's first page is now **Plot**: the graph's own options instead of a list of data sets that did nothing there.
  - **One colour** or the colour map, and the **Opacity**.
  - Grid lines on surfaces, cell borders on heat maps, bar edges and contour lines: as usual, a colour of their own or none, and their width.
  - **Grid density** of surfaces and wireframes (every nth grid line).
  - Contour maps filled, lines only, or both, with **Values on the lines**.
  - Each cell's value written on a heat map.
  - The width of 3D bars, and the line width of wireframes and 3D waterfalls.
- **Set X and Y Values…** (on the Plot page) replaces a matrix's X and Y values with equal steps from a first to a last value. The Z values stay, and Undo takes it back.

## 0.6.11 — 2026-12-19

Change a table's type: the same values as another kind of table.

**New**
- Data › Reshape ▾ › **Change Table Type** (also on a table's right-click menu) makes a new table of another type with the same values, plus a graph of it. The original table, its graphs and its results stay as they are. It converts:
  - XY, column and many-variables tables into each other. Each replicate gets its own column, or tick the box for their mean. For example, a column table of X, Y and Z becomes a many-variables table for a 3D scatter.
  - A matrix into rows of X, Y and Z.
  - A grouped table into a column table (one data set per group and data set), and a column table into a grouped one.

## 0.6.10 — 2026-12-19

Tick labels divided by a factor, in multiples of π or with engineering prefixes, and with fixed decimals.

**New**
- Format Graph › X, Y and Z Axis › **Labels**:
  - **divided by** a factor (π, 1000, 10⁶ or any number), with ticks on round numbers of the divided values. The axis title says by what (×10³, / π) unless you untick it.
  - **decimals**: a fixed number of decimal places on every label (empty is automatic).
- Two new **Numbers** formats:
  - **Engineering**: 10 000 → 10k, 0.0025 → 2.5m.
  - **Multiples of π**: ticks at multiples of π, labelled π/2, π, 3π/2 (for phase data in radians).

## 0.6.9 — 2026-12-19

Testers' fixes: dragging in the navigator, notes' line settings, the linked cursor on broken axes.

**Fixed**
- Dragging tables, results, graphs and layouts in the navigator works on Windows, also into and out of folders. The window's shell used to take every drag for itself.
- Format Graph › Notes keeps a line's style and width side by side, so rows with lines no longer grow taller.
- On a layout, the linked cursor works on every part of a graph with an axis break: one reading in each part of an X break, and one line through both parts of a Y break.

## 0.6.8 — 2026-12-19

Testers' fixes: the pipette's Esc and the graph's crosshair.

**Fixed**
- Esc now always gives the screen pipette up. It is read from the keyboard directly and from the window too, so it no longer depends on a watcher that some computers skip.
- While the pipette picks, the graph's crosshair, tips and hover colours are switched off. Before, the crosshair sat under the mouse and tinted the colour taken from a graph's data area.

## 0.6.7 — 2026-12-19

Import of HDF5 and NetCDF files: choose the variables, keep their units and attributes.

**New**
- Import reads HDF5 and NetCDF files (.h5, .hdf5, .he5, .nc, .nc4, .cdf). The Import dialog lists the file's numeric variables with their size and units: tick the ones to load and choose X. A coordinate such as time is chosen for you, or use the row number.
- Each 1-D variable becomes a data set, as does each column of a 2-D one; fields of HDF5 tables can be loaded too.
- Units go into the titles and onto the axis, fill values become empty cells, packed values are unpacked, and the file's attributes are kept in the table's notes.
- The AI Link's import_file loads HDF5 and NetCDF variables too.

## 0.6.6 — 2026-12-18

A layout's own font, a default font for new layouts, and faster layouts.

**New**
- Layouts have a Font ▾ button: the font of the layout's text and panel letters, and Same font for all graphs, which draws every panel in that font without changing the graphs themselves.
- Options › Font for new layouts sets the font a new layout starts with.

**Fixed**
- The layout font now reaches every text on the page, also in exported files: panels no longer fall back to a different font family when the chosen one is a common system font.
- Large layouts are much faster: moving or resizing a panel redraws only the page, not every graph and thumbnail, and panels that did not change are not worked out again.

## 0.6.5 — 2026-12-18

Testers' fixes: line style and width for annotations, and 3D ticks that follow the tick direction.

**New**
- Annotation lines, arrows, boxes and lines at an X value have their own line style (solid, dashed, dotted, dash-dot) and width: the new Line column in Format Graph › Notes.

**Fixed**
- Ticks on 3D axes follow the tick direction: out, in or across, from the graph style or Format Graph › Graph › Frame sides (X and Y follow the bottom side, Z the left one). Ticks can be turned off there too.
- 3D ticks start at the axis line. Before, every tick reached a little inside and outside it, so short minor ticks looked as if they floated away from the axis.

## 0.6.4 — 2026-12-18

Testers' fixes: notes and legends on broken axes, and the linked cursor in layouts.

**Fixed**
- On a graph with a broken X axis, a line at an X value is drawn on the part its value is in, measured against the break. Changing the line's X in the notes table now moves the whole line.
- Legends on graphs with an axis break keep their place in layouts, the same as in the graph: a corner, Outside or a Custom place. Before, the legend kept where the plot was before the layout placed it, so it could sit off to the side.
- Notes on column graphs with a Y axis break are placed across both parts, as on XY graphs.
- Linked Cursor in layouts works on every flat XY graph. Before, it showed nothing on graphs with a graph style set, which is most of them. Its button is highlighted while it is on.

## 0.6.3 — 2026-12-18

Testers' fixes: the screen pipette, your own legend entries' symbol fill, and translations.

**Fixed**
- The screen pipette no longer slows the mouse. Before, the mouse could lag for seconds while picking, and Windows could stop the pipette from seeing the keyboard and the mouse.
- Esc now gives the pipette up: it no longer closes Format Graph while the pipette stays on.
- A right-click gives the pipette up without opening a menu.
- After the pipette, the mouse always reaches other programs again. Before, giving up could leave the mouse unable to click outside Datum Plot until a restart.
- Buttons of some dialogs (for example Create in New Data Table) and a few other texts now show in the chosen language.
- The Number group on the Data tab is now translated as number formats in Chinese, Japanese and French.

**New**
- Your own legend entries have a symbol fill colour, as data sets do (Format Graph › Legend › Add Entry…); automatic is the entry's colour.

## 0.6.2 — 2026-12-17

Machine learning, second step: regression by a random forest or a neural network, redundancy analysis, and predictions for new rows.

**New**
- **Modules › Machine Learning › Regression:** predict a number from the other columns of a table of many variables with a **random forest** or a small **neural network** (the predictors and the answer are scaled for it). Choose the **Answer**; the other ticked columns are the predictors.
- Each row is predicted by a model that did not learn from it (**cross-validation**: 5 folds by default, 10, or leave-one-out for small tables). The results give R², RMSE and MAE of those predictions next to a least-squares fit of the same predictors, so you see whether machine learning is worth it, and say when the model learns noise.
- **Which predictors matter:** each predictor shuffled in turn, and how much the cross-validated R² drops (mean and spread over 10 shuffles), as a table and a bar graph. **Predicted vs measured** is drawn with the 1:1 line, least squares beside it.
- **Redundancy Analysis:** how much of several response variables a set of explanatory variables explains: total, constrained and unconstrained variance, R² and adjusted R², each axis's share, permutation tests of the whole model and of each axis, and a **triplot** of the rows, the responses and the explanatory arrows. Responses can be scaled to SD 1 when their units differ.
- **Predict New Rows:** open a table of new rows whose columns are named as a model's predictors and choose the model. It is fitted again to every row of its own table and predicts each new row, marking rows outside the range it learned from. It works for regression now and for classification models too.
- A **seed** (1 by default) fixes every random step and is shown in the results: the same data give the same numbers on every computer.

## 0.6.1 — 2026-12-17

Machine learning, first step: classification, in the new Machine Learning module.

**New**
- **Modules › Machine Learning › Classification:** on a table of many variables, learn which group each row belongs to from its other values. The **Answer** is the group (the row titles, or a variable of group numbers 1, 2, 3…); the other ticked variables are the predictors. Rows with a missing value are left out and counted.
- Three methods: a **support vector machine** (RBF kernel for curved boundaries or linear for straight ones, with its cost C), a **random forest** (many decision trees voting) or **k-nearest neighbours**. The support vector machine and k-nearest neighbours scale each predictor to mean 0 and SD 1 within each training set, and the results say so.
- **Cross-validation** says how well the model does on rows it has not seen: 5 stratified folds by default (or 10, 3, or leave-one-out for small tables). The results give the accuracy, the balanced accuracy, Cohen's kappa, each group's precision, recall and F1, the accuracy of always guessing the largest group (with a P value for doing better), and the accuracy on the training rows, so overfitting shows.
- **The confusion matrix** as a table and a heat map; **which predictors matter** (permutation importance: the drop in accuracy on held-out rows when one predictor is shuffled, with its spread) as a bar graph; with two predictors, a picture of the **decision regions** with the rows over them (crosses for those the cross-validation got wrong); each row's actual and predicted group.
- **Reproducible:** a **seed** (1 by default) fixes every random step and is shown in the results, so the same data give the same numbers on every computer.
- The k-nearest neighbours predictions were checked against R's class::knn.

## 0.6.0 — 2026-12-14

The window in five languages: English, Chinese, Japanese, French and Spanish.

**New**
- **Languages:** the window in English, 简体中文, 日本語, Français and Español. Choose it in File › Options › Language or on the View tab; it changes at once, with no restart. English stays the default; at the first start, if Windows uses one of these languages, Datum Plot asks once whether to use it.
- Menus, dialogs, messages, help cards, the File page, the roadmap and results (titles, row labels, answers and checks) are translated.
- Statistical terms (P value, SD, SEM, CI, R², ANOVA, test names) stay in English, with their meaning in a tip; tick **Terms too** to translate them.
- The text Datum Plot writes in graphs and in results' plots (axis titles, labels) stays in English, as most papers are, unless you tick **Draw the graphs' own text in this language**. Text you type is never changed.
- Methods texts, exported workbooks and text files, the console and the AI Link stay in English.

**Note**
- The translations are machine-made. Corrections from native speakers are welcome on GitHub.

## 0.5.23 — 2026-12-14

Ribbon names on two lines, group titles level with their first row, a zoom for each layout, and a page's text with its own size, rotation and font.

**New**
- A page's text has its own **Size**, **Rotation** and **Font**: double-click a text on a layout, or use Add Text, for the Text dialog. A turned text turns about the middle of its box.
- Each layout keeps its own zoom while the app is open, so a large poster and a small figure no longer share one.

**Fixed**
- Ribbon buttons with long names (Compare Dose–Response, Calibration and Unknowns, Check Embedded Graphs) no longer push their group's name out of the ribbon: the button widens so the name fits on two lines.
- In Format Graph and the other settings windows, a group's title sits level with the first row of its settings, not in the middle of the group, so it is clear which settings it names.

## 0.5.22 — 2026-12-14

The colour bar's range and what is drawn beyond it, and Z at the cursor on heat and contour maps.

**New**
- **Colour bar range**: set the values the colours span (from, to) on heat maps, contour maps, surfaces and every other colour-mapped graph. Leave a box empty to take that end from the data.
- **Beyond the range**: values above or below the range can take the end colour, be left out, or get a colour of their own.
- **Triangle ends** on the colour bar show where the range cuts the data.
- On heat maps and contour maps, the readout under the mouse also gives Z: the cell's value on a heat map, read between the grid points on a contour map.

**Fixed**
- 3D graphs no longer show an X and Y readout under the mouse. It read a flat plane that is not in the picture, so it misled.

## 0.5.21 — 2026-12-14

A Z Axis page and tick spacing for 3D graphs, 3D minor tick length, and long 3D titles kept inside layout panels.

**New**
- 3D graphs have a **Z Axis** page in Format Graph: Z's range, title, major tick spacing and minor ticks. While it is left as it is, Z follows the Y axis as before.

**Fixed**
- **Major tick spacing** now works on 3D axes (X, Y and Z).
- The length of minor ticks on 3D axes follows the setting. Before, it was always half the major tick length.
- On a page layout, a long 3D graph title that wraps onto several lines stays inside its panel.

## 0.5.20 — 2026-12-14

Axis breaks keep a right Y axis, and notes cross the parts of a broken axis.

**Fixed**
- Putting a data set on the right Y axis no longer removes an axis break (Y or X). With a Y break, the right axis spans the whole plot. With an X break, it continues on both sides of the gap with one scale.
- Notes on a graph with an axis break are placed in data units across its parts. A note in the top or right part stays there, and boxes, lines and arrows can cross the gap. Before, they followed the first part only, and a box on the second part was invisible.
- Notes no longer widen the gap of a broken axis.
- Number boxes accept decimals without a warning: note coordinates, axis ranges and every other number field.

## 0.5.19 — 2026-12-14

Symbol fill colours, see-through unfilled symbols, the right preview for legend entries, and legends across axis breaks.

**New**
- **Symbol fill** (Format Graph › Data Sets, graphs without bars): the symbols' inside can have a colour of its own. Automatic means the symbol's colour.

**Changed**
- A symbol that is not Filled is now see-through everywhere, as your own legend entries' symbols are (before, data sets drew it white).

**Fixed**
- The preview of a legend entry you build shows the symbol chosen (down triangle, pentagon, hexagon, star); before, those showed a circle.
- On a graph with an axis break, the legend is placed in the whole plot, across the gap, with its corner, Best, Outside or Custom place. Before, it sat in the second part and could widen the gap.

## 0.5.18 — 2026-12-14

A new colour picker for every colour, with a pipette that takes a colour from anywhere on the screen.

**New**
- **A new colour picker, used for every colour in the app:**
  - A square for saturation and brightness, a hue bar, and an opacity bar where a colour has an opacity (a fill's strength).
  - HEX, R, G, B and opacity fields, and Copy (the HEX, with the opacity as two more digits when it is below 100 %).
  - The graph's colour scheme first, then a standard palette, your recent colours, and colours you keep with + Add. Saved colours are shared by every project; right-click one to remove it.
  - Automatic, back to the scheme, wherever a colour can follow it.
  - Arrow keys nudge the square and the bars (Shift: further); Enter applies and closes; Esc closes.
  - A drag is applied when you let go, so each change is one undo step.
- **A pipette that works:** it takes a colour from anywhere on the screen, also from other programs. A magnified view follows the mouse with the HEX under it; click to take the colour, or press Esc or right-click to give up and keep the colour as it was. The opacity you had is kept.
- Legend entries you build now offer the graph's scheme colours too, like data sets.

**Fixed**
- The pipette in the colour box did nothing.
- Equations saved under My functions are kept when the app restarts (they were lost before).

## 0.5.17 — 2026-12-13

Venn and Taylor diagrams, 3D ribbons and walls, parametric surfaces, and a surface over its contour map.

**New**
- **Venn diagram** (column tables, Graph › Column Graph): two or three data sets of items, where each value is an item such as a gene number or a sample ID. Circle areas are the counts, two circles overlap by exactly their shared items, and every region shows its count.
- **Taylor diagram** (column tables or tables of many variables): the first data set is the reference and the others are models. Each model is placed at its standard deviation and correlation, with arcs of equal centred RMS difference.
- **3D ribbons and 3D walls** (XY tables, Graph Style): each data set at its own depth, for spectra over time or runs side by side.
- **Parametric Surface** (Analyze): X(U, V), Y(U, V) and Z(U, V) make a table of U, V, X, Y and Z, drawn as a 3D surface (a torus to start with).
- **A surface over its contour map** (matrix tables, Format Graph › 3D look).

## 0.5.16 — 2026-12-13

Clustered heat maps, correlation plots, parallel coordinates, wind roses, third and fourth Y axes, and linked cursors on page layouts.

**New**
- New graphs for tables of many variables (Graph › Graph Style):
  - **Clustered heat map**: rows and variables reordered by hierarchical clustering, with their dendrograms.
  - **Correlation plot**: circles sized and coloured by r, with the values below the diagonal; variables in cluster order.
  - **Parallel coordinates**: each row a line across the variables, coloured by its row title.
  - **Wind rose**: direction in degrees, then speed, in 16 sectors stacked by speed class.
- **Third and fourth Y axes**: Format Graph › Data Sets › Y axis puts a data set on the left, on the right, or on a third or fourth axis further out on the right, drawn in the data set's colour.
- **Linked Cursor** on page layouts: move over any XY panel, and the same X is marked on every XY panel with each data set's value there.

## 0.5.15 — 2026-12-13

Distribution graphs: raincloud, ridgeline, kernel densities, scatter matrix, marginal plots and 2D density.

**New** (Graph › Column Graph or Graph Style)
- For column tables:
  - **Raincloud**: half a violin, a box and the points of each group.
  - **Ridgeline**: each group's density on its own baseline, overlapping.
  - **Kernel densities**, overlaid with a rug of the values.
- For tables of many variables:
  - **Scatter matrix**: every pair of variables, with densities on the diagonal and the correlation r above it.
  - **Scatter with marginal distributions**: histograms, box plots or densities on the edges.
  - **2D density**: contours of a two-dimensional kernel density over the points.
- **Format Graph › Density** sets the bandwidth (Scott's rule times a factor), the margins and the ridgeline's overlap. Projects keep these settings.

## 0.5.14 — 2026-12-13

About 120 fitting models, in eleven categories.

**New**
- **About 120 fitting models** (Curve Fit), up from about 60, in eleven categories. Each has its equation, a small picture and its automatic starting values.
- New categories: **Materials and physics** (Ramberg-Osgood, Planck's law, Einstein heat capacity, Cauchy and Sellmeier dispersion, Antoine vapour pressure, the WLF shift, Malus's law, Rayleigh scattering, Debye-Hückel, Langevin, Debye relaxation) and **Biology** (Boltzmann activation, Q10, Ricker, Holling type III, photosynthesis–light, Monod with death).
- More in every category:
  - Half-life and doubling-time forms of the exponentials.
  - Zero-order, n-th order and consecutive reactions, and adsorption kinetics.
  - Growth curves with lag, rate and plateau.
  - Inhibition curves, two-site competition, Emax models and pharmacokinetic models.
  - Asymmetric, logistic and three-Gaussian peaks.
  - Polynomials, more isotherms and waveforms.
- The source of a model is named in its description where there is one.
- Every model is checked to recover its own curve from its automatic starting values.

## 0.5.13 — 2026-12-13

Fitting depth: differential-equation, segmented and convolution fits, and every model fitted and ranked by AICc.

**New** (Analyze › Regression)
- **Fit and Rank**: every library model (or one category) fitted to each data set and ranked by AICc, with Akaike weights. Models that are the same curve written differently are marked, and the best is drawn.
- **Segmented**: a broken line with one to three breakpoints, all fitted. It gives each breakpoint with its interval, each segment's slope, and an F test of whether the line bends at all.
- **ODE Fit**: fit a differential equation, such as dY/dX = r*Y*(1 - Y/K) for growth or dY/dX = -k*Y for kinetics. It is solved numerically at each step, with the starting value Y0 fitted or fixed. It matches the fit of the closed-form solution.
- **Convolution Fit**: fit a model blurred by the instrument response, a Gaussian of fitted width or a response measured in another data set. It recovers an exponential decay from its blurred form exactly.

## 0.5.12 — 2026-12-13

Time series: autocorrelation, ARIMA models with forecasts and their intervals, and seasonal decomposition.

**New**
- **Time Series** (Analyze): for an XY table whose X holds evenly spaced times.
  - **Autocorrelation**: the ACF and PACF with the white-noise band, and the Ljung-Box test of whether the series is white noise.
  - **ARIMA**: a model fitted by maximum likelihood. Type the order (with a seasonal part if you like) or let AICc choose it. The forecast is drawn on the graph with its 95 % interval, and the residuals are tested.
  - **Seasonal decomposition**: trend, season and remainder by STL (robust) or moving averages, with the strength of the trend and of the season and each step's seasonal effect.
  - The models, standard errors and forecasts equal R's arima and predict on its classic examples.

## 0.5.11 — 2026-12-13

Simulation and resampling: data from a model with noise, Monte Carlo studies, bootstrap intervals for curve fits and parallel analysis for principal components.

**New**
- **Simulate** (Analyze): a table made from a model with random noise.
  - A curve: an equation with its parameters' values, the X range, points, replicates, and noise as an SD or a % of Y. It is fitted with the same equation.
  - Groups: their means, an SD and n each, compared by a t-test or one-way ANOVA.
  - A seed gives the same data every time.
- **Monte Carlo**: the analysis repeated on up to 2000 simulated data sets.
  - For a curve: each parameter's mean, SD, bias and how often its 95 % CI holds the true value, with a table of every estimate.
  - For groups: how often P < 0.05, the power. It agrees with the textbook power formulas.
- **Bootstrap intervals** for curve fits (Curve Fit › Bootstrap): the residuals are resampled for each parameter's 95 % interval.
- **Parallel analysis** for principal components (on by default): the components whose eigenvalues beat those of random data of the same size are kept. The scree plot shows both.

## 0.5.10 — 2026-12-13

Fit precision: profile-likelihood intervals, outliers found by a robust fit, Hougaard's skewness, the replicates test, parameters compared between data sets and where two lines cross.

**New**
- **Profile-likelihood intervals** (Curve Fit › Intervals): asymmetric 95 % intervals, more accurate for curves than the symmetric ones. They equal R's confint for nonlinear fits to every digit shown.
- **Outliers** (Curve Fit › Outliers): a robust fit finds outliers by the false discovery rate Q (1 % by default) and leaves them out. Least squares then fits the rest, and the points left out are listed with their residuals.
- **Hougaard's skewness** of each parameter: how far it is from behaving as in a linear model, in words (very close, reasonably close, apparent or considerable nonlinearity).
- **The replicates test**: when X values repeat, is the curve as close to the data as the replicates are to each other?
- **Each parameter compared between data sets**: the difference with its 95 % CI, t and P.
- **Where two lines cross** (linear regression of two data sets): X and Y, with the 95 % CI of X.

## 0.5.9 — 2026-12-13

Comparisons without equal SDs, compact letters, a table under the graph, and ANOVA with any number of factors.

**New**
- **Comparisons without equal SDs**: after a one-way ANOVA (Welch's, for example), **Games-Howell**, **Tamhane's T2** and **Dunnett's T3** compare the groups, each pair with its own standard error and degrees of freedom. Games-Howell matches a reference implementation to every digit shown.
- **Compact letters** (Graph › Compact letters): letters over the groups instead of brackets. Groups that share a letter do not differ, and the highest gets a. They need every pair to be compared.
- **Table under the graph** (Format Graph, column graphs): n, the mean, SD, SEM, median or the 95 % CI written under each group.
- **N-way ANOVA** (Analyze, multiple-variable tables): any number of factors, each a variable whose values are its levels.
  - Interactions up to the order you choose, and Type II or III sums of squares.
  - Each effect's F, P, partial η² and partial ω², and the cell means.
  - A warning for unbalanced designs and single-value cells.

## 0.5.8 — 2026-12-13

A new module, Astronomy: a light curve's period with its error and false-alarm probability, and its guided task.

**New**
- **A new module: Astronomy** (on for everyone; switch it off in File › Options like the others).
- **Light Curve** (Modules › Astronomy, or Analyze): in an XY table, X is the time and a data set the brightness, a magnitude or a flux. A Mean/SD/N data set gives each point's uncertainty as its SD, used as weights.
  - The generalised Lomb-Scargle periodogram (floating mean, weighted), over an automatic period range or the one you type.
  - The best period with its standard error, the semi-amplitude and the time of greatest brightness.
  - The false-alarm probability of the highest peak (Baluev 2008), and the five highest peaks with theirs.
  - The folded light curve over two cycles with the model, the periodogram and the light curve with the model. Magnitudes are drawn with the axis reversed.
  - Warnings when the data cover fewer than three cycles, when a period may be an alias, or when a second peak is nearly as high.
  - The power and false-alarm probability equal those of the reference implementation in astronomy to six digits.
- **Analyze a Light Curve**, a guided task: one file per object, with a time column (BJD, HJD, MJD…), a magnitude or flux, its error and a quality flag. Rows with a flag other than 0 are left out and counted. Each object gets its table, analysis and graph, and every file gets a status.

## 0.5.7 — 2026-12-13

Assess a Process: control chart, capability, parts per million and normality on one page, and its guided task.

**New**
- **Process Assessment** (Modules › Quality, or Analyze): a process on one page, for one value per row in time order or subgroups across a row's sub-columns.
  - The control chart, with points beyond the 3σ limits and runs of 8 on one side flagged.
  - Cp and Cpk from the spread within subgroups, Pp and Ppk from the overall standard deviation, and Cpm when you give a target.
  - The parts per million outside the specification: observed, and expected from the normal curve.
  - The Anderson–Darling normality test, a capability histogram with both normal curves and the limits, and a normal probability plot.
  - A table of how every number was found (the average moving range or range and its constant, the overall SD, the mean).
  - It warns when the process is not in control or not normal, since the indices then mean little.
- **Assess a Process**, a guided task: type the specification limits, then choose the files in time order. A measurement column (Value, Measurement, Diameter…) is found by its heading, and a Subgroup (or Batch, Lot) column makes subgroups of its equal values. Every file gets a status.

## 0.5.6 — 2026-12-13

A new module, Analytical Chemistry: calibration with LOD, LOQ and unknown samples, and its guided task.

**New**
- **A new module: Analytical Chemistry** (on for everyone; switch it off in File › Options like the others).
- **Calibration** (Modules › Analytical Chemistry, or Analyze): in an XY table, X is the standards' concentration, one data set their responses (replicates allowed) and another the unknown samples' responses (one sample per row, its row title the sample's name, X empty).
  - A straight line, a line through zero or a quadratic, weighted 1/x or 1/x² when the scatter grows with the concentration.
  - The slope and intercept with their standard errors and 95 % intervals, R², the residual SD, and a lack-of-fit test when standards are replicated.
  - The limits of detection and quantitation, LOD = 3.3σ/S and LOQ = 10σ/S (ICH Q2).
  - Each unknown's concentration with its standard deviation (s_x0) and 95 % interval, flagged when below the LOD or LOQ or outside the standards (dilute and measure again).
  - It reproduces the textbook worked example of Miller & Miller to every digit shown.
- **Calibration and Unknowns**, a guided task: choose files with a Sample, a Concentration and one or more Response columns. Rows with a concentration are standards (a row named Blank counts as 0) and rows without one are unknowns. The table and its calibration are made for you, and every file gets a status.

## 0.5.5 — 2026-12-13

A second guided task: Compare Dose–Response Curves, from files to compared IC50s.

**New**
- **Modules › Life Sciences › Compare Dose–Response**, a guided task. Choose the files:
  - A dose column (Dose or Concentration, with its unit: nM, µM, M, or ng/mL, µg/mL, mg/L) and response columns are found by their headings.
  - The columns of one compound share its name with a replicate number (Drug A rep 1, Drug A rep 2). A file with a single response column is the compound named after the file.
  - Doses from different files are brought to one unit (nM, or ng/mL for masses); molar and mass units are not mixed.
  - **Normalise** each file to its own controls: Vehicle or DMSO columns (or the rows at dose 0) are 100 %, Blank or Positive columns 0 %, with the curves' bottom and top fixed at 0 and 100 % if you like. Or normalise each compound to its own range, or not at all.
  - Every compound is fitted (4 or 3 parameters), their IC50s or EC50s are compared, and the graph's dose axis is logarithmic. Rows at dose 0 are left out of the curve, with a note.
  - Every file gets a status: used (and how it was read), or skipped with the reason.

## 0.5.4 — 2026-12-13

The first guided task: Compare Tensile Tests, from specimen files to lots compared.

**New**
- **Modules › Engineering & Materials › Compare Tensile Tests**, the first guided task. Choose one file per specimen (CSV, TXT or a workbook):
  - The strain and stress (or the load and extension) are found by their column headings, in any order, and their units in brackets are read and converted: MPa, GPa, Pa, psi; N, kN; mm, m; % or mm/mm.
  - Load and extension become stress and strain from the cross-section area and gauge length you give.
  - Each specimen's Young's modulus, offset yield (Rp0.2 by default) and UTS come from its own points.
  - Specimens are grouped into lots by their file names ("Lot A_1", "Lot A_2" … are lot "Lot A").
  - Each lot becomes a table of curves with its tensile test drawn on its graph. With two lots or more, the modulus, yield and UTS are compared between lots (a t-test, or a one-way ANOVA for three or more).
  - Every specimen gets a status: used, used with a note (it never reaches the offset line, or too few points lie in the elastic range for a reliable modulus), or skipped with the reason (no headings, two columns that could be the strain, no geometry for load and extension…).
- Everything the task makes is an ordinary table, analysis and graph: edit it, export it as a study, and the project opens even with the module off.

## 0.5.3 — 2026-12-13

Templates and batch processing that find data sets by name, not by place.

**Changed**
- **Analysis Template and Batch Process find data sets by name, not by place.** A table or file whose columns come in another order now gets the right data sets: names are compared without regard to case, spaces or units in brackets. Before, a different column order could silently change what an analysis used. Untitled data sets still go by place.
- **Analysis Template previews what each table gets** before you apply it: each analysis found (and how), or skipped because a data set is missing or appears twice, with the reason. A unit that differs between tables (mg here, g there) is pointed out.
- **Batch Process** takes X from the column with the template's X title, wherever it is in each file (or the first column, with a note); **Every sheet with numbers is a run** uses all of a workbook's sheets; and the summary lists each run's status (done, done with warnings, skipped and why) beside its answer, with what happened to each file.
- The AI Link's import of several files takes the same X title and sheet choice, and returns what happened to each file.

## 0.5.2 — 2026-12-13

Studies: the whole project in one file that anyone can replay and check, in the window, from a command line or through the AI Link.

**New**
- **Export Study** (Tools › Study, or File › Export) saves the whole project as a study: one .zip with the project, each table's data (.csv), a manifest (the versions of Datum Plot and its libraries, every analysis's settings and data sets, a checksum of every table and file), every result as shown (.json and one .csv) and every graph (.svg).
- **Replay Study** opens a study, checks its data against the checksums, runs every analysis again and lists what agrees (✓), what does not (✗), and notes such as a library version that changed. Values agree within 1 part in 10 000, since the last of five digits can differ between computers.
- **From a command line**: `DatumPlot.exe --replay study.zip` replays without the window, writes the list beside the study (or to a file you name) and ends with 0 when everything agrees, 1 when something differs and 2 when it cannot replay. Start Datum Plot once first, so it can prepare its Python engine.
- **Through the AI Link**: your AI assistant can export and replay studies (two new tools).

**Tests**
- Every sample project is exported as a study and replayed in the release checks, on the exact Python that ships.

## 0.5.1 — 2026-12-13

Legends that follow their data sets, and fits that say whether their uncertainty can be used.

**New**
- **Your own equation needs no starting values.** When you leave them empty, Datum Plot searches: many starting points drawn from your data's own scales are tried, the best few are fitted, and the best usable fit is kept. On NIST's Misra1a problem it now finds the certified answer with no help; before, it stopped at nonsense marked "converged".
- **Try several starts** (Curve Fit) runs the same search for any model.
- Every fit shows its **Fit status** ("Converged; uncertainty usable", "Converged, but the standard errors cannot be computed", "Did not converge" or "Converged with a parameter on a limit"), **why it stopped**, and **where it started** (yours, the model's own guess, or a search).

**Fixed**
- **Legend settings follow their data set.** Your own text, hiding, order and legend for an entry now stay with the data set when you rename or move it; before, they were lost on a rename. Files saved with 0.4.81–0.4.84 keep their settings, found by the entry's text as before.
- A fit whose parameters cannot be told apart (only their combination is estimated) is now reported as ambiguous, even when the optimiser gives huge standard errors instead of none.

## 0.5.0 — 2026-12-13

The 0.5 series begins: a lighter installer, notebooks that run, and imports that never cut a file without saying so.

**Changed**
- **A lighter installer.** The Python libraries inside are packed so the installer compresses them all at once, and they are shipped as compiled files only. The download is smaller and the libraries take about 60 MB less on disk. Before each release, every sample project now runs through the exact Python that is shipped.

**Fixed**
- **Notebook export (Tools › Notebook) now runs on the right data.** Each analysis's code used the table's first two columns, whatever data sets the analysis used: a regression on data set B gave data set A's slope. Now each analysis gets exactly the data sets it used, with excluded values left out. Code that cannot run on them as it stands is shown as a method sketch rather than as code that would fail.
- **A missing value no longer breaks the notebook.** It was written in a form Python cannot read; the tests now run every exported notebook, not only read it.
- **Imports never cut a file without saying so.** A file with more than 500 columns or a million rows was cut silently. Now the import says how many rows and columns the file has and what was left out.
- **Import Several Files** reports what it did with each file: a workbook's other sheets left out (only the first sheet with data is used; File › Import lets you choose), and files skipped because they hold no numbers.

## 0.4.84 — 2026-12-13

Text styling in every text field, the last part of the legend manager plan.

**New**
- Any text can be styled as you type: `**bold**`, `*italic*`, `^superscript^` (m^2^) and `~subscript~` (H~2~O). It works in titles, subtitles, axis titles, data set names, legend texts and titles, notes and a layout's text, and is drawn in the graph's own font. Equations between $ signs work as before, and a lone star, as in `2 * 3`, stays a star (#96).
- The title, subtitle and legend title boxes show these marks when you hover over them.

## 0.4.83 — 2026-12-13

The legend manager, part three: several legends on one graph, and dragging a legend into place.

**New**
- **Format Graph › Legend › Add Another Legend** adds a second legend (up to six in all), each with its own title, place, columns and frame. In the entries list, the **Legend** column says which legend shows each entry, so data and fits, for example, can have separate legends (#96).
- Drag a legend on the graph to place it: it gets a **Custom place** where you drop it. This works for every legend, the main one included.

## 0.4.82 — 2026-12-13

The legend manager, part two: legend entries of your own.

**New**
- **Format Graph › Legend › Add Entry…** builds a legend entry of your own, with a preview: a line (solid, dashed, dotted or dash-dot), a symbol, a line with a symbol, a filled box (with a fill pattern) or text only. You choose its colours, line width, symbol and size. A text-only entry reads as a bold heading starting at the legend's left edge (#96).
- Your entries join the list on the Legend page: move them with ↑ ↓, hide them, change their text, **Edit…** them again or remove them with ×.
- Adding an entry shows the legend also on a graph with a single data set.

**Fixed**
- The guide PDFs in 0.4.81 were still 0.4.80's; this release brings the current ones.

## 0.4.81 — 2026-12-13

The legend manager, part one: choose, order and rename the legend's entries; title, columns and frame.

**New**
- **Format Graph › Legend** (also **Format › Legend Options** in the ribbon) is the legend's own page. It lists every entry as the graph draws it (data sets, fits and curves): untick one to leave it out, type its own text to rename it in the legend only (the data set keeps its name), and reorder entries with ↑ ↓. New data sets join at the end (#96).
- The legend can have a **Title**, several **Columns** (1–6) and a **Frame** with its line width and colour, rounded corners, and a background colour and opacity.
- **Custom place** puts the legend's top-left corner anywhere, in % of the plot.
- On a layout, an inset can drop its white card (right-click › **Inset Without Its Card**), so a graph that is only a legend can sit on the page.

**Changed**
- The legend's Show, place and **Show with one data set** moved from the Graph page to the Legend page.

## 0.4.80 — 2026-12-13

Testers' fixes: the cursor on broken axes, the right Y axis, formulas for mean, SD and N.

**Fixed**
- On a graph with an axis break, the cursor's crosshair and X/Y readout worked only on the first part; they now work on both parts (#93).
- A data set on the right Y axis brought back all four sides of the frame. The right axis now draws only the right side, which follows **Format Graph › Graph › Frame sides › right** (line, ticks and their direction), and the plot keeps your other sides (#98).
- After switching a data set with a formula to mean, SD and N, no other column's formula could be set. A formula that no longer works on another data set no longer stops you; only the one you are setting has to work (#92).

**New**
- A data set entered as mean, SD (or SEM) and N takes three formulas separated by commas, for example `sin(X), 0.1, 3`; one formula fills only the mean, and an empty part leaves that column (#92).

## 0.4.79 — 2026-12-13

Testers' fixes: titles, subtitles and zoom.

**Fixed**
- A subtitle on a 3D graph stopped the graph from drawing, with an error; 3D graphs now show it (#99).
- A subtitle long enough to wrap onto a second line ran into the title; the title now sits above it, however many lines it has (#97).
- Ctrl+= and Ctrl+mouse wheel stopped zooming a graph at 267 %; they now go to 400 %, as the slider does (#95).
- On a graph with an X axis break, a long title wrapped at the width of the first part (narrower still when the axis was reversed); it now wraps at the width of the whole axis. An equation between $ signs is measured as it is drawn, so commands like \mathrm{} no longer make the line break early, and it is never split across lines (#94).

## 0.4.78 — 2026-12-11

Testers' fixes: your data sets' look stays under a style file.

**Fixed**
- With an imported .mplstyle file on a graph, a data set's colour, symbol size and line width could not be changed: the style file's always won. Now what you set on a data set stays, as your other settings have since 0.4.74, unless **Format Graph › Graph › Styles › The style wins over my settings** is ticked. Changes made before this release still count as the style's; set them again once and they stay (#91).

## 0.4.77 — 2026-12-11

Testers' fixes: colour bars and the order of a layout's panels.

**Fixed**
- In .svg and .pdf exports the colour bar's gradient was a small picture, so it looked shifted or blurred next to its outline when zoomed in; it is now drawn as shapes, sharp at any size. **Rasterize** still turns it into pixels when asked (#89).

**New**
- **Format Graph › Data Sets › Colour bar** can turn the bar **Horizontal** or **Vertical** when it sits in the automatic place or inside a corner of the plot (#80).
- A layout's panel letters follow the panels' order, and now you choose it: right-click a panel › **Earlier in Order** or **Later in Order**, or **Letters by Position** (also in **Arrange**) to letter them left to right, top to bottom. A new layout takes the graphs in the navigator's order (#90).

## 0.4.76 — 2026-12-11

Testers' fixes: axis breaks.

**Fixed**
- With an axis break placed before the middle, the second part stopped at half the axis and a wide gap opened between the parts; each part now takes its share again (#85). This came with 0.4.72's centred axis titles, which stay centred.
- **Reverse** on an axis with a break turned only the first part; now the whole axis turns: both parts swap places, so the values run from high to low across the gap, and the frame, numbers, titles and break marks follow (#86).
- The graph's title and subtitle on a graph with an X axis break are centred on the whole axis, not on the first part (#88).

**Changed**
- The break marks are as thick as the axis lines (Format Graph › Graph › Lines and ticks) and take their colour (#87).

## 0.4.75 — 2026-12-11

Multivariate statistics: MANOVA, discriminant analysis, factor analysis and stepwise regression.

**New**
- **Analyze › More › MANOVA**: do groups differ on several variables taken together? Pillai's trace, Wilks' lambda, the Hotelling-Lawley trace and Roy's largest root with their F tests, the group means and each variable's one-way ANOVA. Groups come from the row titles or a variable that numbers them.
- **Analyze › Regression › Discriminant**: the combinations of variables that best separate the groups, the share of the separation each carries, how well they classify the rows, and a plot of the rows on the first two discriminants.
- **Analyze › More › Factor Analysis**: hidden factors behind many variables, by maximum likelihood with varimax rotation: loadings, uniquenesses, variance explained and a test of whether that many factors are enough.
- **Multiple regression › Choose predictors**: stepwise by AIC, forward, backward or both ways, with each step listed.
- All four checked against R (summary.manova, MASS::lda, factanal, step): the same statistics, coefficients, classifications and chosen models.

## 0.4.74 — 2026-12-11

Testers' request: your own settings win over styles.

**Changed**
- A style (a built-in one, one of yours, or an imported .mplstyle file) now fills only what you have not set yourself: the settings you change in Format Graph (fonts, sizes, lines, ticks, colour scheme, gridlines, frame…) stay when you choose another style (#84).
- **Format Graph › Graph › Styles › The style wins over my settings** turns this around for one graph (as before this version); **Forget My Changes** hands your settings back to styles. Settings changed before this version count as the style's.

## 0.4.73 — 2026-12-11

Testers' requests: gridlines and each side of the frame.

**New**
- **Format Graph › Graph › Gridlines**: the gridlines' width, colour and opacity, and **minor gridlines**, turned on by giving them a width, on every axis whose gridlines are on (minor ticks are added for them where there are none, their marks hidden). 3D graphs follow these too (#81).
- **Format Graph › Graph › Frame sides**: for the top, right, bottom and left, the line on or off, the ticks on or off, and their direction: in, out or across. Empty follows the graph's style; on a broken axis the sides inside the gap stay hidden (#83).
- Saved styles carry the gridline and frame settings, and the colour bar's own ticks.

## 0.4.72 — 2026-12-11

Testers' fixes: layouts with colour bars, 3D axes and colour-bar settings, axis titles on broken axes.

**Fixed**
- A layout no longer fails ("SubFigure … get_size_inches") when one of its graphs has a colour-bar thickness set (#78).
- On 3D graphs, the Graph page's tick settings now change the 3D axes, not the colour bar (#79).
- The axis title of a broken axis is centred on the whole axis, both parts and the gap, not on the first part (#82). The legend of a graph with a broken Y axis is placed against the panels where they end up, too.
- A style file with ticks off on the top and right keeps them off on graphs with an axis break (#84).

**New**
- **Format Graph › Data Sets › Colour bar**: a **gap** from the plot in mm (negative moves it closer, useful next to 3D graphs), four places **inside the plot** (each corner), and the colour bar's own **ticks** (length, width, direction) and outline (#79, #80).

## 0.4.71 — 2026-12-10

Distribution fitting, and partial correlation.

**New**
- **Analyze › Distribution Fit**: which distribution each data set's values follow. Normal, log-normal, Weibull, gamma, exponential, logistic and Gumbel are fitted by maximum likelihood, with their parameters and standard errors, and listed best first by AIC (with ΔAIC). Kolmogorov-Smirnov and Anderson-Darling tests have P values from a parametric bootstrap, as the parameters come from the same data. The fitted curves are drawn over a histogram, with a Q–Q plot of the best. Checked against R (fitdistr): the same estimates, standard errors and log-likelihoods.
- **Correlation › Hold constant**: partial correlations of the other variables, with their P values (checked against R).

## 0.4.70 — 2026-12-10

Matrix tools: gridding scattered points, and transposing, rotating, resizing, cropping and profiling matrices.

**New**
- **Data › Reshape ▾ › Matrix Tools** makes a new, linked table:
  - **Grid**: scattered X, Y, Z points (any three columns) into a matrix table, by linear, cubic, nearest-point or radial-basis (thin-plate spline) interpolation, on a grid of the size you choose. Linear and cubic leave the cells outside the points empty; the radial basis fills them all.
  - On a matrix table: **Transpose** (swap X and Y), **Mirror** (in X or Y), **Rotate** (quarter turns about the centre of the grid), **Expand** (a finer grid, interpolated), **Shrink** (means of blocks), **Crop** (a range of X and Y) and **Profile** (Z along a line, as an XY table of distance against Z).

## 0.4.69 — 2026-12-10

Pivot tables, joins, row and column statistics, and filters.

**New**
- **Data › Reshape** has five more, each a new linked table:
  - **Row statistics**: N, mean, SD, SEM, median, quartiles, lowest, highest and sum of each row (across the chosen data sets; X kept).
  - **Column statistics**: the same for each data set, one row per data set.
  - **Pivot table**: a grouped table of rows × columns, each cell the mean, sum, count, median, lowest, highest or SD of a value; rows and columns from the row titles or any column.
  - **Join**: another table's columns added row by row, matched by a key column (or the row titles); only matching rows, or every row of this table.
  - **Filter**: the rows meeting one or two conditions (less than, at least, between, outside…).

## 0.4.68 — 2026-12-10

Reshaping tables: stack and unstack, split, reduce rows, remove duplicates, fill gaps.

**New**
- **Data › Reshape** makes a new table from the open one, linked to it like any result:
  - **Stack**: one row per value (wide → long), with the data set numbered in Group, the row it came from in Row and its name as the row title; X comes along on XY tables.
  - **Unstack** (tables of many variables and worksheets): back to one data set per group, the groups from the row titles or a variable; with an X variable an XY table (replicates where a group has several values at one X), otherwise a column table.
  - **Split**: one table per group (or per data set); **All tables** makes them all at once.
  - **Reduce rows**: keep one row in n, or average each block of n.
  - **Remove duplicates**: rows the same in every cell, or in one variable.
  - **Fill gaps**: empty cells by straight lines between their neighbours (along X, or the rows), the ends too if you like.

## 0.4.67 — 2026-12-10

More signal tools: envelope, correlation, convolution, power spectral density, signal-to-noise, rise and fall time.

**New**
- **Signal › Operation** has eight more: **Envelope** (Hilbert transform: the swing and the instantaneous frequency), **Correlation** (how far each data set follows the first; one data set: its autocorrelation and period), **Convolve** and **Deconvolve** (a Gaussian response of a given width, or the last data set as the response; deconvolution with a noise setting), **Power spectral density** (Welch's method), **Signal-to-noise** (noise from the point-to-point changes), **Rise and fall time** (10–90 % or your own levels) and **Decimate** (keep one point in q, after an anti-aliasing filter). Each gives its table and, where there is a new curve, a data table to graph.
- **Smooth** adds a **moving median** (spikes go, steps stay sharp) and a **moving percentile**.

## 0.4.66 — 2026-12-09

Tools on the graph: a region you move and resize, with live results.

**New**
- **Region Tools** (Graph › Zoom ▾, or right-click the graph; it was Statistics of a Region): drag over part of the curves and the region now stays on the graph. Drag inside it to move it and its edges to resize it; its panel works the results out again as you drag.
- The panel's tabs: **Statistics** (as before), **Integrate** (the area, the area above the line joining the ends, the mean), **Quick Fit** (a straight line or any model of the library, drawn over the region), **Quick Peaks** (numbered on the graph, with their baseline) and **FFT** (the strongest frequencies).
- **Keep** turns the region into a linked analysis limited to its X range: a linear regression, an area under the curve, a curve fit, a peak analysis or a Fourier spectrum. Peak analyses and Fourier spectra can now be limited to an X range too.

## 0.4.65 — 2026-12-09

Fitting several peaks at once: overlapping peaks, each its own shape.

**New**
- **Modules › Engineering › Multi-peak Fit** (and Peaks › Fit): eight peak shapes (Gaussian, Lorentzian, Voigt, pseudo-Voigt, exponentially modified Gaussian for tailing peaks, Pearson VII, log-normal, skewed Gaussian), one shape for all or one per peak, one width shared by all, and any parameter fixed or limited (p1_center, p2_sigma…).
- Peaks can be found **by the second derivative**, which also finds shoulders and strongly overlapping peaks, or placed at centres you type.
- The baseline can be **fitted together with the peaks** (a straight line or an exponential) instead of subtracted first.
- The report gives each peak's centre, height, FWHM and area with standard errors and its **% of the total area**, then R², the residual SD and whether the fit converged. On the graph each peak is dotted and their sum solid; a residual plot shows what is left.
- Checked against the certified values of a standard reference data set of two strongly blended peaks on a decaying background, to seven significant digits.

## 0.4.64 — 2026-12-09

Baselines for peaks: asymmetric least squares, a rolling ball, and anchor points you drag on the graph.

**New**
- **Peaks › Baseline** has three more choices. **Asymmetric least squares** is a smooth curve that settles under the peaks (with its smoothness and asymmetry); it matches the published method to nine decimal places. **Rolling ball** is the highest a ball can reach from below, with its radius as a percentage of the graph. **Through anchor points** is a smooth curve or straight lines through points found for you: the lowest point of each stretch of X.
- On the graph, the anchors are small squares: drag one to move the baseline there, and right-click to add an anchor, delete one or find them all again. The results update as you go.
- The baseline-corrected data, as before, become a new data table from the results.

## 0.4.63 — 2026-12-08

A tester's fix: the axis title of a grouped graph no longer sits on the line of the data sets' names.

**Fixed**
- On a grouped graph arranged by data set (Format Graph › Data Sets › Arrange), the X axis title was drawn on the same line as the data sets' names under the blocks, and on a small graph they overlapped. The title now goes on its own line below them, whatever the size of the graph or the angle of the labels; horizontal bars too.

## 0.4.62 — 2026-12-08

Fits with errors in X and Y, and implicit equations such as circles and ellipses.

**New**
- **Curve Fit › Errors in X**: when X is measured with errors too, the fit counts each point by its distance from the curve in both directions (orthogonal distance regression), with the ratio of the SD of X to the SD of Y. The results add the orthogonal sum of squares and how far the X values moved; checked against the reference ODRPACK library to every digit shown.
- **Analyze › Regression › Implicit Fit**: fits a circle (centre and radius, diameter, area), an ellipse (centre, half-axes, angle, area, eccentricity) or your own equation in X and Y such as X^2/a^2 + Y^2/b^2 = 1. Each point counts by its distance from the curve; the curve is drawn on the graph, with a plot of the distances.

## 0.4.61 — 2026-12-08

Small vector files for heat maps and surfaces, and your own .mplstyle style files.

**New**
- **Format Graph › Graph › Vector files**: heat maps, contour maps, surfaces and dense layers can be drawn as pixels at the export's dpi inside SVG, PDF and EPS files, while the axes, lines and text stay vector. A large heat map's PDF becomes several times smaller. Off unless you tick it.
- **Graph › Styles › Import .mplstyle File**: a style file becomes one of your styles. It wins over every other setting of the graph: colours, fonts, sizes, lines, ticks and gridlines. Settings that would break drawing or saving (the figure size, the dpi, LaTeX) are left out. **Format Graph › Graph › Style file › Remove** takes it off; choosing another style does too.

**Fixed**
- A colour-bar title (0.4.60) or a colour name longer than its limit could stop a project from opening when the cut fell inside an accented or non-Latin letter; it is now cut between letters.

## 0.4.60 — 2026-12-08

More colour maps, any of them reversed, and a colour bar you can place and size.

**New**
- **Twelve colour maps** for heat maps, contour maps, surfaces and every graph with a colour bar: Viridis, Cividis, Magma, Plasma, Inferno, Turbo, Greys, Cool–warm, Red–blue, Spectral, Yellow–green–blue and Terrain.
- **Reverse** turns any colour map around (Format Graph › Data Sets, or Graph Tools › 3D › Colour Map).
- **Colour bar**: on the right, left, top or bottom, or none; its length, its thickness and its own title.
- Bubble, 3D scatter and vector graphs now follow the chosen colour map too (they were always Viridis).

**Fixed**
- The numbers in a grouped heat map pick black or white by the colour of their own cell, so they stay readable on any map, reversed or not.

## 0.4.59 — 2026-12-08

Ticks and axis lines the way a journal asks for them, and X axis breaks on more graphs.

**New**
- **Format Graph › Graph › Lines and ticks**: the axis lines' width, and the length and width of the major and minor ticks, in points. Empty keeps the usual look.
- **Minor ticks** can be a set number between two major ticks, or one every so many units of the axis (Format Graph › X Axis or Y Axis, with Minor ticks ticked). 3D axes follow the same setting.
- **X axis breaks** on XY graphs of tables of many variables, as on XY tables.
- Saved graph styles keep the lines and ticks.

## 0.4.58 — 2026-12-08

Fixes from a tester: no more lost changes when opening an example, cleaner framed breaks, minor ticks in 3D, and zoom keys for layouts.

**Fixed**
- Opening an example, a new project or a recent one no longer discards unsaved changes: Datum Plot asks first whether to save them.
- With the framed axis style, an axis break no longer draws ticks on the hidden axis lines between the pieces.
- Minor ticks now show on 3D axes (X follows the X axis, Y and Z follow the Y axis).

**New**
- Zoom a page layout with Ctrl+= and Ctrl+−, or Ctrl and the mouse wheel; Ctrl+0 goes back to 100 %.

## 0.4.57 — 2026-12-07

Four times as many curve-fitting models, sorted by field, and your own saved functions.

**New**
- **60 fitting models** (from 15) in nine categories: Exponential (one to three phases, association, stretched), Kinetics (first and second order, Michaelis-Menten, substrate inhibition, Hill, Avrami, Arrhenius, Eyring, Vogel-Fulcher-Tammann), Growth and sigmoidal (logistic, Gompertz, Richards, Verhulst, von Bertalanffy, Chapman-Richards, Weibull, tanh), Pharmacology (dose-response with concentration or log, 5-parameter asymmetric, binding to one or two sites, competitive binding), Peaks (Gaussian, by area, Lorentzian, pseudo-Voigt, Pearson VII, log-normal, Gumbel, two peaks), Power and rational (Hall-Petch, Curie-Weiss), Adsorption (Langmuir, Freundlich, Sips, BET), Waveforms (sine, damped sine, sine on a line) and Baselines.
- The chosen model shows its **equation and a small picture** of its curve.
- **Save as My Function** keeps an equation you typed under **My functions**, for every project.

Every model is tested: it fits data made from its own curve from its automatic starting values.

## 0.4.56 — 2026-12-07

Curve fits with limits, more kinds of weighting and a working prediction band.

**New**
- **Limits** in Curve Fit: keep a parameter at least or at most a value (for example k=0, A=100). A fit that stops on a limit is flagged, as its error and CI are then not reliable.
- **Weighting** in Curve Fit: 1/Y (Poisson, for counts) and 1/SD² (fits the means, weighted by the SD of the replicates at each X or the SD typed in), beside none and 1/Y². The Methods text names the weighting and the limits.

**Fixed**
- Curve fits now draw the **95% prediction band** when it is chosen in **On the graph** (only straight lines drew it before).

**Security**
- A library that reads JSON is updated to its fixed version (a newly published advisory).

Checked against R's nls(): Poisson and 1/SD² weights, an upper limit and the prediction band.

## 0.4.55 — 2026-12-07

The tools of each field get their own ribbon tab.

**New**
- **Modules tab** (after Analyze): a group for each module that is on. **Life Sciences**: IC50 / EC50, Survival, Bland-Altman, ROC Curve, Agreement, Area. **Engineering & Materials**: Tensile Test, Weibull, Arrhenius, S–N Curves, DSC / TGA, Peaks, Signal, Smooth, Surface Fit. **Quality**: Control Chart, New Design, Factorial Analysis.
- **Examples ▾** in a module's group opens one of that field's example projects.
- The **Modules** button (on the Modules tab and in View) switches modules on or off, as File › Options › Modules does.

**Better**
- The Analyze tab is shorter: it keeps the analyses every field uses (statistics, comparing groups, regression, curve fits and more).

## 0.4.54 — 2026-12-07

A fuller Data tab, a list of undo steps and tools for page layouts.

**New**
- **Data tab**: its tools are now buttons in clear groups: **Create** (New Table, New Graph, Import, Several Files, Digitize Graph), **Data Sets** (add, remove and format data sets, Add 10 Rows, Fill Down), **Editing** (Find, Sort, Exclude, Check Data, Find Outliers, Column Formula, Transform) and **Number** (more or fewer decimal places, or values as typed).
- **Undo ▾ and Redo ▾** in the quick access bar list the last steps by name (such as Typing or Format graph); pick one to go back several steps at once. **Save As** is there too.
- **Layout Tools › Arrange**: a coloured tab while a page layout is open, with Add Graph, Add Text, Grid, Bring to Front, Send to Back, Delete Item, Align to Page (left, centre, right, top, middle, bottom), Journal Figure, Panel Letters and the export buttons.

**Better**
- On a narrow window the least-used ribbon groups fold first, and the ribbon packs its buttons a little tighter before folding any.

## 0.4.53 — 2026-12-07

Home sorted as in the other Datum apps, with a picture of every example.

**New**
- **Home › New**: the blank starts, each with a picture of the table it makes: Empty project, XY table, XY table and graph, Column table, and two new ones, **Grouped table** and **Matrix (3D) table** (with its 3D surface), plus Import data.
- **Home › Examples**: all 34 samples right on Home, each with a picture of its graph as Datum Plot's engine draws it, under their headings. Buttons above them show one field at a time: Core, Life Sciences, Engineering, Quality or 3D (modules that are off are left out).
- **User guide** and **Roadmap** now sit in the File page's side bar.

## 0.4.52 — 2026-12-07

Eight new 3D examples, a 3D waterfall and a 3D tab in the ribbon.

**New**
- **Eight 3D samples** under File › Home › Samples › 3D graphs: a lit surface with shadows (Two peaks surface), a surface through scattered points (Wafer thickness), two crossing surfaces (Model and measurement), a 3D line (Tool path), 3D bars (Yield by temperature and catalyst), a 3D scatter coloured by a fourth variable (Composition and hardness), a wireframe with its fitted surface (Fitted response surface) and a 3D waterfall (Spectra over time).
- **3D waterfall** for matrix tables: one curve per column (a spectrum per time), set back in depth and coloured by its time. It also opens in Graph › 3D View.
- **Graph Tools › 3D**: a ribbon tab beside Format whenever the graph is 3D, with 3D View, 3D Type, ready views (Corner, Front, Side, Top), Turn Left/Right, Tilt Up/Down, Light Shading, Shadows and Colour Map.

## 0.4.51 — 2026-12-06

An interactive 3D viewer: turn and zoom 3D graphs with the mouse.

**New**
- **Graph › 3D View** opens a 3D surface, wireframe, 3D bars, 3D line, 3D scatter or surface from points in a viewer drawn by your graphics card. Drag to turn, scroll to zoom, right-drag to move.
- Depth is worked out for every pixel, so surfaces that cross are always drawn right.
- **Use This View** gives the graph the angle you see, so exports, layouts and prints draw it the same way. **Copy View** copies what you see as a picture; **Reset** goes back to the graph's view.
- The numbers, colours and titles still come from Datum Plot's engine, so the viewer shows exactly the graph's data.

## 0.4.50 — 2026-12-06

More 3D graphs: lines and trajectories, bars, and several surfaces in one plot.

**New**
- **3D bars.** Grouped tables draw a bar per row and data set, as tall as the mean, each data set in its colour; matrix tables draw a bar per cell, coloured by Z with a colour bar.
- **3D line.** A path or trajectory through X, Y and Z in row order, for tables of many variables; a fourth variable colours the line, with a colour bar.
- **Several surfaces in one plot.** In a table of many variables, every variable after X and Y becomes its own surface through the points, each in its colour, with a legend.
- Choose them in **Graph › Graph Type** or **Format Graph › Graph**; tilt and turn set the view.

## 0.4.49 — 2026-12-06

Better 3D pictures: lit surfaces, surfaces from scattered points, shadows on the floor and walls.

**New**
- **Light shading.** 3D surfaces are lit from the upper left, so hills and valleys are easy to read. Untick **Format Graph › Graph › Light shading** for flat colours.
- **Shadows on the floor and walls.** Filled contours under the surface and its profiles on the back walls show where the peaks are; the Z numbers stay within the data.
- **3D surface from points.** X, Y and Z measured anywhere (not on a grid), in a table of many variables, are joined by triangles into a coloured, lit surface with the points shown on it (**Graph › Graph Type**).

## 0.4.48 — 2026-12-06

Modules: show the tools of your field, keep the rest out of the way.

**New**
- **Modules.** Beside the Core (tables, statistics, comparing groups, regression and curve fits, graphs, layouts, exports and the AI Link), the tools of each field are grouped in modules: **Life Sciences / Bio-chem** (IC50 / EC50, survival, ROC, Bland-Altman, kappa, area under the curve), **Engineering & Materials** (tensile tests, Weibull, Arrhenius, S–N curves, DSC / TGA, peaks, signals, smoothing, surface fits) and **Quality** (control charts, designs of experiments).
- All modules are on. The first start asks once, **What do you work on?**; untick a field you do not need and its commands leave the Analyze tab, Analyze Data, command search and the samples. Change it any time in **File › Options › Modules**.
- Nothing is removed: a project that uses a module that is off opens, shows and recomputes as usual, with a note saying how to switch the module back on.

## 0.4.47 — 2026-12-05

AI Link: every command in Datum Plot now has a tool, so your AI assistant never needs the screen.

**New**
- **Layouts**: the assistant puts graphs on a page as a figure with panels A, B, C (in columns, or stacked sharing the X axis), changes the page size, letters and fonts, looks at the page and saves it as .pdf, .svg, .eps, .png or .tif.
- **Files**: it imports data files (.csv, .txt, .xlsx and others, one or several), exports the project as a workbook (.xlsx/.ods), slides (.pptx/.odp), a document (.docx/.odt) or a notebook (.ipynb), and saves every graph into a folder.
- **Projects**: it starts a new project (blank or from a sample) or opens a .dplot file, but only after asking you when the open project has unsaved changes.
- **Automate**: it repeats one table's analyses on other tables (Analysis Template), which with importing several files is Batch Process, and makes a new table from results such as Transform or Frequency distribution.
- Files are only read from and written to places you give, and an existing file is never replaced without asking.

## 0.4.46 — 2026-12-04

AI Link: your AI assistant formats graphs, looks at them and saves them.

**New**
- The assistant changes any Format Graph setting when you ask, for example "bars with SEM, 85 mm wide, 8 pt Arial, Y axis from 0 titled Weight (g)": graph type, error bars, size, fonts, axes (titles, ranges, log scale, ticks), legend, colours of each data set, annotations. Names and values are checked, so a mistake is refused with the allowed choices instead of changing the graph.
- It can add another graph of a table, and **look at the finished graph** as a picture to check its own work (labels, overlaps, colours) before it tells you it is done.
- It saves a graph as a picture file (.png, .tif, .svg, .pdf or .eps, at the resolution you ask) where you tell it to, and never replaces a file without asking.
- A ready-made request in Claude Desktop, **prepare_figure**, makes a graph ready for a paper or slides.
- Every change is still one Undo step, with a note saying what was done.

## 0.4.45 — 2026-12-04

AI Link: your AI assistant analyses your data and reads you the results.

**New**
- The assistant sees which analyses suit a table, adds one with the options you ask for (for example "a one-way ANOVA with Dunnett's test against Control"), changes its options later, and reads its results: the answer in words, every results table, the checks and the methods text. Significance brackets and fitted curves appear on the table's graphs as when you add the analysis yourself.
- It can also set column formulas, and use Transform, Data Checks and Frequency Distribution.
- Two ready-made requests in Claude Desktop: **analyse_table** (choose and run the right analysis and explain it) and **check_assumptions** (does an analysis's data meet its assumptions?).
- Every change is still one Undo step, with a note saying what was done.

## 0.4.44 — 2026-12-04

AI Link: your own AI assistant reads and changes the project you have open.

**New**
- **Tools › AI Link**: switch it on, add Datum Plot to Claude Desktop once (**Add to Claude Desktop** saves `Datum Plot.mcpb` in Downloads; drag it onto Claude Desktop › Settings › Extensions), then ask in a chat, for example "Put these values in a column table with a graph". Claude Code works too (a command to copy in the dialog). It connects through MCP with your own account; no API key.
- The assistant can read the project and its tables, make tables of every kind with their values, type and paste values, add and delete rows, set titles and units, rename, duplicate and delete items, and undo. Every change shows at once, is one Undo step and a note says what was done.
- **Safe by design**: nothing listens while the link is off; only programs on this computer can reach it, with a key that changes each time; the assistant asks before deleting and never saves unless you ask.
- Analyses, results and graphs follow in the next versions (0.4.45–0.4.47).

## 0.4.43 — 2026-11-29

Graph options, fourth part: the number at risk under survival curves, and estimation plots.

**New**
- Format Graph › Graph › **Number at risk**: under a survival graph, how many subjects of each group are still followed at each tick of the X axis, in the group's colour.
- Graph style **Estimation plot** (column tables, two groups): each value of both groups, and on its own axis, whose zero is the first group's mean, the mean difference with its 95% confidence interval (Welch's t), so the size of the effect is seen beside the data.

## 0.4.42 — 2026-11-29

Graph options, third part: each subject joined across rows, and shaded error bands.

**New**
- Format Graph › Graph › **Subjects**: on grouped dot and bar graphs, each subject (a replicate column) joined by a thin line from row to row, for before–after and time-course designs, arranged by row or by data set.
- Format Graph › Graph › **Error as a shaded band**: on XY graphs of means, the error (SD, SEM, CI or range) drawn as a shaded band around each line instead of error bars.

## 0.4.41 — 2026-11-29

Graph options, second part: horizontal bars and values on bars.

**New**
- Format Graph › Graph › **Horizontal**: column and grouped graphs (bars, dots, box plots, violins, stacked bars) drawn sideways, the first group at the top. Significance brackets turn with them, and the axis settings follow (numbers, reverse).
- Format Graph › Graph › **Values on bars**: the mean, n, or both written past the end of each bar; brackets start beyond them.

## 0.4.40 — 2026-11-29

Graph options, first part: number formats, reversed axes, bar width and gaps.

**New**
- Format Graph › X Axis / Y Axis › **Numbers**: automatic, plain (no ×10ⁿ), scientific (1×10⁻³), fraction as percent (0.25 → 25%), add % (25 → 25%) or thousands separated (12,500); with a ? that explains each.
- **Reverse**: an axis from high to low.
- Format Graph › Graph › **Bars**: the bars' width (% of normal) and, on grouped graphs, the gap between groups.

## 0.4.39 — 2026-11-28

Grouped graphs arranged by data set.

**New**
- Format Graph › **Arrange**: a grouped graph by row (each row a cluster with its data sets side by side, as before) or by data set (each data set a block with its rows side by side, its name underneath), for bars, dots, box plots and violins. Brackets and stars from a two-way ANOVA follow the boxes. A ? explains both.

## 0.4.38 — 2026-11-28

The Analyze tab shows which analyses fit the open table.

**New**
- On the Analyze tab, analyses meant for another kind of table are greyed out. Their tooltip says which table they are meant for, and so does a click, which still opens them (some work on other tables too). Analyze… still lists everything.

**Fixes**
- Analyze… suggests the analyses that suit a worksheet (it suggested none).

## 0.4.37 — 2026-11-28

Testers' fixes: titles on narrow graphs, room around significance brackets, a legend for a single data set.

**Fixes**
- Long graph titles no longer run off the right edge of narrow graphs (when a long Y axis title moved the plot after the title was first laid out).
- Stacked significance brackets have more room: a bracket's stars or "ns" no longer almost touch the line of the bracket above.

**New**
- Format Graph › Graph › Legend › **Show with one data set**: a legend also when the graph shows a single data set. Off by default, so existing graphs stay as they were.

**Security**
- Two libraries of the window updated for newly published advisories (url 2.5.9, cookie 0.18.3).

## 0.4.36 — 2026-11-21

Full check, step 4: what the window shows is what the engine works out. The full check is complete.

The stars and P values on 300 random column graphs and 150 grouped graphs were exactly the analyses' P values, each over the right pair, whatever the correction, the choice of significant or all comparisons, and stars or P values. The results sheet shows every value exactly as calculated, and any change to the data recalculates the results and the graph.

**Fixes**
- After two quick changes, or switching quickly between analyses, a slower earlier calculation could replace the newer result on the results sheet; only the newest is shown now.
- Two-way ANOVA given a correction it does not offer (for example from a file made elsewhere) uses Šidák instead of stopping with an error.

## 0.4.35 — 2026-11-21

Full check, step 3: about 7 500 random data sets through 16 analyses, every number compared with R.

Random data of every size and shape (ties, missing values, unequal groups, skewed values) went through t-tests, nonparametric tests, one-way ANOVA with every correction, correlation, contingency tables, kappa, Bland-Altman, ROC, linear and curve fits, column statistics, normality, two-way ANOVA, multiple regression, survival and Weibull analysis, and each result was compared with R. They matched, apart from what is fixed here.

**Fixes**
- Kolmogorov-Smirnov with tied values: the P value was wrong (it assumed no ties); it is now exact with ties, as R gives it.
- Mann-Whitney and Kendall's τ used an approximation from 9 values (Mann-Whitney) or 34 pairs (Kendall) on; they are now exact up to 49 without ties, as R, so P values change slightly (by up to about 0.01).
- Wilcoxon: the row "sum of positive ranks" showed the smaller rank sum; it now shows the positive one. The P value was right.
- Dunnett's P value could differ in the fourth decimal from one run to the next; the same data now always give the same P.
- Clear messages instead of a misleading answer: Welch's ANOVA when a group has the same value throughout, a polynomial with too few different X values, and logistic regression when a predictor separates the outcomes perfectly.

**New**
- Nonparametric tests: **P value** exact (recommended) or the approximation, with a ? that explains both; the results say which was used. Kendall's τ follows the correlation's **Rank correlations' P**.

## 0.4.34 — 2026-11-21

Full check, step 2 done: regression, quality, materials and signals compared with R, published constants and curves with known answers.

Lines through the origin, polynomials, reading unknowns, fixed parameters, dose-response curves (3 parameters, normalised, comparing IC50s), clustering and surface fits matched R. Control charts matched the published constants, and tensile tests, DSC, TGA, filters, spectra, wavelets, derivatives and histograms gave the right answers on curves whose answers are known.

**New**
- S–N curves: fitted as the ASTM E739 standard prescribes (life on stress; the default), or stress on life, with a ? that explains both.

**Fixes**
- Area under the curve: when the curve crosses the baseline between two points, the positive and negative areas (and each peak's area) were too large; the crossing is now found and the areas split there. The total area was right.
- Frequency distributions say which bin a value on a boundary goes into; filters say that running forwards and backwards halves the amplitude at the cut-off.

## 0.4.33 — 2026-11-21

Full check, step 2 (first part): the statistics that only our own tests covered, now compared with R.

Column statistics, Grubbs' outliers, the Holm-Šidák correction, two-way ANOVA with unequal groups, the Geisser-Greenhouse correction for repeated measures (rows, data sets or both), multiple t-tests with each correction, the correlation matrix, Kendall's τ, weighted kappa and its standard error, McNemar's and Bowker's tests, power and sample size, and the confidence intervals of parts of a whole all matched R.

**New**
- Spearman's correlation: the P value exact (the default, as R gives it) or from the t distribution, with a ? that explains both. The two differ a little with few pairs (for example 0.026 and 0.024 with 20).

**Fixes**
- Multiple t-tests without a correction no longer show two columns both called "P".

## 0.4.32 — 2026-11-21

Full check, step 1: the analyses that had not been checked against an independent reference.

Friedman's test, the diagnostic table (sensitivity, specificity, predictive values), Savitzky-Golay and LOWESS smoothing were compared with R and matched. Fitting with 1/Y² weighting, curve fits with your own equation and Bland-Altman ratios were not right in every case, and are fixed.

**Fixes**
- Straight lines weighted by 1/Y²: the prediction band was as narrow as the confidence band; it now widens with the size of the values, as it should.
- Comparing two weighted lines now uses the weights (it used unweighted fits).
- Curves weighted by 1/Y² report the weighted sum of squares, Sy.x and R², and the model comparison and global fits use them.
- A curve with your own equation, such as Y = A*exp(-B*X) + C, no longer fails when the search briefly tries values that are too large to compute. A second equation to compare starts from the first one's values.
- The model comparison no longer writes "P = < 0.0001".

**New**
- Bland-Altman: ratios from logarithms (recommended; Bland & Altman 1999), beside the plain mean of the ratios, with a ? that explains every way of plotting.

## 0.4.31 — 2026-11-20

The ROC curve's AUC confidence interval, two ways.

**New**
- ROC curve: choose how the AUC's 95% confidence interval is worked out: DeLong's method (the default; it uses the data themselves and is what most statistics software reports today) or Hanley & McNeil's simpler formula. A ? explains both, and the results and the methods text name the one used.

## 0.4.30 — 2026-11-20

Hardening: materials, quality and signals checked; awkward data; speed.

Weibull, Arrhenius, control charts, factorial designs, peaks and Fourier spectra were checked against R and against signals with known answers, and matched. Every analysis was then run on awkward data (empty groups, single values, all-equal values, ties, missing cells, very small and very large numbers, thousands of rows), and the error bars drawn on graphs were checked against the results.

**Fixes**
- Box plots, violins and dot plots that show each value now draw quickly with many values: 20 000 values per group take about a second instead of three minutes.
- Agreement (kappa) on an empty table explains what to enter, instead of an internal error.
- Outliers says "No outliers found" when there are none.

## 0.4.29 — 2026-11-20

Relationships, survival and statistics, checked against R.

Correlation, contingency tables, ROC curves, survival (Kaplan-Meier, log-rank, Cox), multiple, logistic and Poisson regression, PCA, Bland-Altman, kappa, power and descriptive statistics were checked against R and matched. One display fix:

**Normality tests**
- The results table showed some values on the wrong rows: after D'Agostino-Pearson's K2, the Anderson-Darling and Kolmogorov-Smirnov rows and the number of values were shifted, and three P values were missing. Each test now shows its statistic, P value and answer on its own rows. (The Shapiro-Wilk result, used for the answer, was always right.)

## 0.4.28 — 2026-11-20

Regression and curve fitting, checked against R.

Every model of the curve-fit library, linear regression (straight line, through the origin, polynomial, weighted, Deming, comparing lines), global fits, interpolation and the area under the curve were checked against R. All the fitted values, standard errors and confidence intervals matched; two details are fixed.

**Comparing models**
- **AICc** now counts the residual variance as a parameter, as R and other programs do. AICc values are a little larger and the probability that each model is correct can change slightly.
- When the second model fits no better at all, the F test shows F = 0 (it could show a tiny negative number).

## 0.4.27 — 2026-11-20

Comparing groups, checked against R.

Every t-test, nonparametric test and ANOVA (with all their comparisons) was checked number by number against R, the statistics reference. Almost everything matched; these are the fixes.

**Repeated measures two-way ANOVA**
- Comparing the data sets at one time point (when each subject belongs to one data set) now uses the right degrees of freedom (Satterthwaite's, combining the between- and within-subject errors). Before, the P values of these comparisons were too large. Comparisons within subjects were already right.

**Nested t-test and ANOVA**
- When subgroups hold different numbers of values, the groups are now tested from the mixed model with Satterthwaite's degrees of freedom. Before, the classic F test was used, which gave P values that were too small in that case. With equal subgroup sizes the result is unchanged.

**One-way ANOVA**
- **Brown-Forsythe** is now the test as most programs report it (Brown & Forsythe, 1974). The earlier, more cautious version is still there as **Brown-Forsythe with Mehrotra's correction**.
- A new **?** beside the ANOVA choice explains each kind of one-way ANOVA and when to use it.

**Kruskal-Wallis**
- Dunn's comparisons now show "A vs B" as A − B, like every other comparison (the P values were already right).

## 0.4.26 — 2026-11-20

A fix for deleting data sets.

**Data tables**
- Deleting a data set while its column was selected (for example after right-clicking its header) showed an error, left the column on screen and stopped the table taking input until another table was opened. The selection now always stays inside the table, so the data set goes and the table keeps working.

## 0.4.25 — 2026-11-20

Testers' fixes: whiskers, decimal commas, four stars and a paste shortcut.

**Box plots**
- **Percentile whiskers** (10th–90th, 5th–95th, 1st–99th) now end exactly at the percentile, so they show even with a few values per box; before, they could disappear into the box.
- **Tukey** whiskers are labelled "best with 10 or more values per box": with fewer values a whisker can be short or missing, which is how Tukey whiskers are defined.

**Data tables**
- Numbers written with a **decimal comma** (1,5) are read as 1.5 when typed or pasted. A pasted block that uses decimal commas also reads 1,234 as 1.234.
- **Ctrl+T** pastes **transposed** (rows become columns); it is also in the table's right-click menu and the Paste menu.

**Significance stars**
- A new choice, **Stars up to \*\*\*\*** (P ≤ 0.0001), beside stars up to \*\*\* and P values, for the graph's brackets and the results.
- Stars now use ≤ as journals write them (\* for P ≤ 0.05), which only changes a P value of exactly 0.05, 0.01 or 0.001.

## 0.4.24 — 2026-11-19

Box plots' whiskers.

**Box and whisker graphs** (Format Graph › Graph)
- A new **Whiskers** choice: **min to max** (all the data; now the default, as most programs draw box plots), **Tukey** (1.5 × the box height, with values beyond drawn as points; the earlier look), or the **10th–90th**, **5th–95th** or **1st–99th percentiles**.
- Box plots and violins no longer offer error bar settings or an error bar colour, which never applied to them.

## 0.4.23 — 2026-11-19

Two-way comparisons that follow the model.

**Two-way ANOVA comparisons**
- The comparisons now use the fitted model's **predicted means**. Without the interaction (main effects only) they follow that model, as they should; before, they compared the raw cell averages, which gave larger P values. With the interaction included nothing changes. Unequal group sizes are handled the same way.
- Each comparison now also shows the two **predicted means**, the **SE of the difference**, **t** and **DF**, so it can be checked by hand.
- Cells are named row first ("Astro Grade 2 · Low Density").

**All ANOVA comparisons**
- A difference "A vs B" is now **A − B** (first minus second), as other programs and R report it. Differences in existing results change sign; their P values do not.

## 0.4.22 — 2026-11-19

Analysis windows that explain themselves.

**One- and two-way ANOVA**
- **What will be done**: a box at the bottom of the window says in plain words what will be run (the design, the comparisons and how many, the correction, what goes on the graph), and follows every change.
- **Repeated measures** now show a small picture of the table with one subject's values outlined, so it is clear which values are matched.
- **Residual plots** (Graph tab): the residuals, their spread and a normal QQ plot on the results sheet, to check the model.
- **False discovery rate** (Benjamini-Hochberg) is now offered as a correction for the comparisons.

**Analyze Data**
- **Recently used** lists the analyses you chose last at the top.

## 0.4.21 — 2026-11-18

A new Analyze Data window.

**Analyze Data** (Analyze › Analyze…)
- One window: a **Search** box, every analysis in a list with those that suit the open table first (**Suggested for this … table**), then every group.
- **Analyze which data sets?** on the right: tick the data sets to include before going on.
- Below, a short explanation of the analysis you picked. **Next…** (or a double-click) opens its options with those data sets.

**Options in tabs**
- One- and two-way ANOVA now show their options in three tabs: **Model**, **Comparisons** and **Graph**.

## 0.4.20 — 2026-11-18

The Comparisons page: choose what to compare and see it on a picture of your table.

**Two-way ANOVA › Comparisons**
- **What to compare** (tick any): the data sets within each row, the rows within each data set (across rows), every cell with every other, the data sets' means (main effect) and the rows' means (main effect).
- **How many**: every pair, each against a control (choose the control data set and row), or only the pairs you choose.
- A small **picture of the table** under the choices draws a line for each comparison and fills the control, and says how many comparisons there are. Each kind of comparison is corrected for its own number.
- This works with and without repeated measures.

**One-way ANOVA › Comparisons**
- Every pair (Tukey), each against a control group of your choice (Dunnett), or only the pairs you choose, with the same picture.

## 0.4.19 — 2026-11-18

Brackets across rows, and the value behind each point.

**Two-way ANOVA**
- **Compare** now has two tick boxes: **The data sets within each row** and **The rows within each data set (across rows)**. Tick one or both; each kind is corrected for its own number of comparisons and has its own table in the results.
- Brackets can now join the same data set in two different rows (for example Control in Row 1 and Row 3), stacked over the graph with the others so none overlap. This works on grouped bars, dots, box plots and violins, with or without repeated measures.

**Hover**
- On a graph that shows each value, hovering one point shows that value and where it is in the table (its row, and its replicate on grouped and XY tables). Hovering a mean still shows the mean, SD and n.

## 0.4.18 — 2026-11-18

Testers' fixes: Enter in Format Graph, stronger patterns, and families that are easier to follow.

**Format Graph**
- **Enter** now confirms the value you typed and keeps Format Graph (and Colour Schemes) open; it used to close the window.

**Patterns**
- A pattern now has its own **strength** (in its colour's pop-up) and **Pattern lines** (thin, normal, thick, extra thick), so it shows clearly even in the same colour as its fill.

**Navigator**
- **Show Only This Family** now works from a graph or a result too: it shows their data table and everything made from it.
- Renaming a data table renames its graphs and results that carry its name ("t-test · Exp 1" becomes "t-test · Exp 2"); names you chose yourself stay, and Undo puts everything back.

## 0.4.17 — 2026-11-17

Fill patterns.

**Patterns** (Format Graph › Data Sets)
- Bars, boxes and violins can have a **Pattern** over their fill: diagonal stripes either way, horizontal or vertical stripes, cross-hatching, diagonal cross-hatching, dots, circles or stars, so many groups stay apart even in one colour or in black and white.
- **Pattern colour**: automatic (a darker shade of the border) or any colour. The legend shows the patterns too.

## 0.4.16 — 2026-11-17

Box plots and violins for grouped tables, and their rows per graph.

**Grouped graphs**
- Grouped (and contingency) tables can now be drawn as **Grouped box and whiskers** or **Grouped violins**: one box or violin per data set inside each row's group, with each value on top if you like, and a legend.
- **Format Graph › Data Sets › Rows**: show or hide each row (the groups along the X axis) and change their order on this graph; the table keeps its own.

## 0.4.15 — 2026-11-17

Fixes for colours.

**Fixes**
- Format Graph's **Colours** box always showed Okabe-Ito, whatever scheme the graph used, and choosing Okabe-Ito again did nothing. It now shows the graph's scheme, and every scheme can be chosen again. (The same fix applies to every drop-down list.)
- After moving the Format Graph window, a colour's pop-up could open far from its square, even off the screen. It now always opens next to it.

## 0.4.14 — 2026-11-17

Titles: the graph's name, a subtitle, and long titles that wrap.

**Titles** (Format Graph › Graph)
- **Use the graph's name**: the title is the graph's name and follows when you rename it. New graphs start with it, hidden until you tick **Show**; graphs you made before keep their own title.
- **Subtitle**: a smaller line under the title.
- Long titles and axis titles wrap onto more lines instead of running off the graph.

## 0.4.13 — 2026-11-17

Label angles and text sizes of their own.

**Group names and X axis labels**
- **Format Graph › X Axis › Label angle**: **Automatic** tilts the labels only when they would overlap (now measured, so long group names no longer collide), or choose **Horizontal**, **30°**, **45°** or **90°** to keep all your graphs alike.

**Text sizes** (Format Graph › Graph)
- The **title**, the **axis titles**, the **axis numbers and group names** and the **legend** can each have their own size; empty follows the font size. The legend's boxes grow and shrink with its text.

## 0.4.12 — 2026-11-15

Compare IC50s between compounds; equal values centred on their column.

**IC50 / EC50**
- **Compare** (on by default): do the data sets' IC50s or EC50s differ? An extra sum-of-squares F test of one shared IC50 against one per compound, with each compound's ratio to the first (for example "Compound B / Compound A = 7.3, less potent").
- The Dose-response sample shows it.

**Fix**
- On column graphs that show each value, an even number of equal values (two, four…) sat half a dot to the right of the column's centre. Every row of dots is now centred.

## 0.4.11 — 2026-11-15

IC50 and EC50: dose-response curves.

**IC50 / EC50** (Analyze › Regression › IC50 / EC50)
- Put the concentrations in X and each compound's responses in a data set; each curve is fitted and drawn with its 95% confidence band.
- The results give the **IC50** (falling response) or **EC50** (rising) with its 95% confidence interval, taken from its logarithm so it is uneven around the value, as dose-response results should be; the Hill slope, Top, Bottom, R²; and **pIC50** when you give the concentration unit.
- **4 parameters** (variable slope) or **3** (Hill slope fixed at 1); X as the concentration or its log10; zero concentrations (blanks) are used.
- **Normalise** to 0–100 % of each data set's own range or of control responses you type, and fix Bottom at 0 % and Top at 100 % if you like.
- Checked against reference results of a widely used open-source dose-response package.

**Samples**
- The Dose-response sample now shows its fitted curves and EC50s.

## 0.4.10 — 2026-11-14

Put the navigator in your own order.

**Navigator**
- Drag a table, result, graph or layout up or down to put it where you want; a line shows where it will land. Several picked items move together.
- Drop it next to an item in a folder to put it in that folder, or onto a folder to add it at the end.
- Or right-click › **Move Up** / **Move Down**. Every move can be undone, and the order is saved in the project.

## 0.4.9 — 2026-11-14

Your own style for every new graph, and several data sets changed at once.

**Your style for new graphs**
- **Graph › Styles › Save This Graph's Style** now also keeps the data sets' look: the error bars' colour, the strengths of fills and borders, and whether symbols are filled.
- **File › Options › Style for new graphs**: choose one of the built-in styles or your own, and every new graph starts with it, for example black error bars and symbol fills at 35 %. Data sets added later follow it too.

**Several data sets at once** (Format Graph › Data Sets)
- Click a data set's letter to pick it; Ctrl+click or Shift+click picks several, and **All** picks every one. Any change to a picked data set (a colour, a strength, Filled, Automatic) then applies to all of them.

## 0.4.8 — 2026-11-14

Format Graph on the Graph tab, colours in the navigator, and strengths you can type.

**Graph tab**
- **Format Graph** is now on the Graph tab, beside New Graph and Graph Type.
- Each tab has a clear job: the Graph tab makes, analyses and shares a graph; the Format tab holds its look (text, notes, axis break, size, legend, framed axes), which no longer appear twice.

**Navigator**
- Right-click an item › **Fill Colour** gives it a light background colour (beside **Text Colour**).
- Right-click a folder › **Colour** colours the folder.
- An open folder's items sit in a lightly shaded block edged in the folder's colour, so you can see where the folder ends.

**Colours**
- A strength (of a fill, a border or a symbol) can be typed in % beside its slider.

## 0.4.7 — 2026-11-14

Each graph chooses its own significance brackets.

**Brackets per graph** (Format Graph › Graph › Analyses)
- Beside each analysis a graph shows, choose which brackets this graph draws (**every pair**, **significant pairs** or **none**) and **stars** or **P values**. The same analysis can show every pair on one graph and only the significant ones on another, without changing the analysis.
- **As the analysis** (the default) keeps following the analysis's own options.

## 0.4.6 — 2026-11-14

Many significance brackets stay readable, and columns resize from their titles.

**Fixes**
- With many groups, significance brackets no longer crowd together: each label stays clear of the other brackets' lines, so you can always see which stars belong to which bracket. When there are more brackets than the graph's height can hold, the labels get smaller instead of overlapping; a taller graph shows them full size again.
- "ns" is drawn a little smaller, in proportion to the stars.
- A data set's column can be widened by dragging the right edge of its title, not only the row below it.

## 0.4.5 — 2026-11-13

A fix for one-way ANOVA with a Bayes factor, and t-tests take two data sets.

**Fixes**
- One-way ANOVA could stop with "math domain error" when some groups held the same values (for example 1, 2, 3 in several columns). The Bayes factor is now worked out in a way that cannot fail, and gives the same values as before wherever it worked.
- If a Bayes factor ever cannot be worked out, it shows as "—" with a note; the rest of the analysis is never stopped by it.
- A t-test now starts with the first two data sets ticked (it compares two) and says so if you tick a third; one-way ANOVA compares three or more.

## 0.4.4 — 2026-11-11

Bayesian tests: Bayes factors beside the P values.

**Bayes factors** (t-tests, one-way ANOVA and correlation)
- The results show the Bayes factor **BF₁₀** (how many times more likely the data are with a difference than without one), its inverse BF₀₁, and the strength of evidence in words, from "anecdotal" to "extreme", for a difference or for no difference.
- Unlike a P value, a Bayes factor can show evidence that there is **no** difference.
- The default priors of the Bayesian t-test and ANOVA are used, so the numbers agree with other statistics software; choose a **wide** or **ultrawide** prior in the options.
- On for new analyses (untick **Show BF₁₀ beside the P value** to hide it); analyses made before stay as they were. Analyze › Bayesian tests starts a t-test with it.

## 0.4.3 — 2026-11-10

Error bars from the colour scheme, and a clearer Data Sets page.

**Error bars**
- On bar, box and violin graphs, automatic error bars take the colour scheme's colour, so changing a symbol's fill no longer changes them. Scatter dot plots and grouped bars keep their dark grey. The **Error bars** square still sets any colour.

**Format Graph › Data Sets**
- A line marks where the bars', the symbols' and the error bars' settings start, and each heading sits at the start of its group.

Graphs made with earlier versions open looking exactly as before.

## 0.4.2 — 2026-11-10

Testers' requests: symbols and error bars on their own, tidier legends, and choosing which analyses each graph shows.

**Symbols and error bars** (Format Graph › Data Sets)
- On bar, box and violin graphs the symbols have their own **Filled** tick box: unfilled bars no longer empty the symbols.
- An automatic symbol border follows the colour scheme, so changing a symbol's fill no longer changes its border.
- **Strength** for the bars' border and for the symbols' fill and border, in their colour pop-ups.
- The error bars have their own **colour** (Automatic keeps the usual one).

**Legends**
- The bars' border always shows in the legend, not only when its colour was chosen by hand.
- On a graph with a Y axis break the legend sits where you ask (Top left is the top left of the whole graph), no longer in the lower part.

**Analyses on each graph**
- **Format Graph › Graph › Analyses** lists the table's analyses that can be drawn: tick the ones this graph shows (fits, brackets and stars). Results › Show on [graph] still works.
- Running an analysis the table already has first offers to **open** it (or tick it on the graph you are on) or **Make Another**, so copies are not made by accident.

Graphs made with earlier versions open looking exactly as before.

## 0.4.1 — 2026-11-10

The graph digitizer: points from a picture of a graph.

**Digitize Graph** (Data › Insert)
- Open a picture of a graph (PNG, JPG, GIF, BMP or WebP), click two ticks on each axis and type their values, then click the points.
- Logarithmic axes, several curves in their own colours; a right-click removes the last point.
- **Make Table** gives one X column and one column per curve, with a graph. A slightly tilted scan still reads right.

## 0.4.0 — 2026-11-10

Wavelets and spectrograms: how a signal's frequencies change over time. The 0.4 series begins.

**Time–frequency pictures** (Analyze › Signals and spectra › Wavelets and spectrograms, or Signals › Operation)
- **Wavelet scalogram** (Morlet wavelet): a heat map of time against frequency, sharp in time for fast events and in frequency for slow ones. The pale area at each end (the cone of influence) is where the start and end of the record distort the power.
- **Spectrogram** (short-time Fourier transform): the same picture from a sliding window; choose the window's length.
- Choose the range of frequencies, or let Datum Plot take it from the record.
- The answer names the strongest frequency and when it happens; the **strongest frequency at each time** becomes a data table to graph.

## 0.3.21 — 2026-11-10

Colours of bars and symbols.

**Each colour on its own**
- On bar, box and violin graphs, **Format Graph › Data Sets** now lists the bars' settings first (**Filled**, **Fill**, **Border**) and then the symbols' (**Shape**, **Size**, **Fill**, **Border**). Changing a symbol's colour no longer changes the bars' border.
- Symbols can have their own **border** colour, on every kind of graph.

**A colour pop-up**
- Each colour is a small square showing the colour as drawn; click it for the colour scheme's colours, a colour of your own, or **Automatic** (back to the scheme). A square marked A is automatic.
- A fill's square shows its real, lighter colour, and its pop-up sets the fill's **Strength** (35 % for bars by default).
- **Reset all colours** puts every colour of the graph back to the colour scheme.

Graphs made with earlier versions open looking exactly as before.

## 0.3.20 — 2026-11-10

Users' requests.

**Undo from the keyboard**
- **Ctrl+Z** and **Ctrl+Y** undo and redo while Format Graph or Colour Schemes is open, and after changing a colour, a box or a list. In a text box they still undo your typing.

**Legends on column graphs**
- Column graphs (scatter, bars, box, violin, mean) can show a legend of their groups, with each group's colour or symbol: **Legend** in the ribbon, or **Format Graph › Graph › Legend › Show**, in the corner you choose or outside. Graphs made before keep no legend until you switch it on.

**Axis breaks where you want them**
- **Format Graph › Y Axis** (and X Axis on XY graphs): with a break set, choose how much of the axis the part below (or before) the break takes, such as 25 % or 70 %, and the **ticks beyond the break**, separately from the main part.

**Embedded graphs in a word processor**
- The guide now says it: paste with **Paste Special › Datum Plot Graph Object** (a plain paste may give a picture).

## 0.3.19 — 2026-11-07

Embedded graphs: the fixes from testing.

- **Double-clicking an embedded graph works.** In 0.3.18 it failed ("the server application … returned an unknown error", or nothing at all): Datum Plot started and read the graph, but could not reach its window from the thread the document called on. Every call from the document now comes to the window's thread.
- Double-clicking an embedded graph in a document opens Datum Plot **on that graph**, with the bar "Editing a graph embedded in …" and its **Update** button. In 0.3.18 the window could open on the Home page instead, hiding the graph and the bar.
- The bar now stands out (teal, with a white Update button), and **Graph › Share › Update Document** does the same.
- **Help › Check Embedded Graphs** starts Datum Plot the way a document does and says what happened, step by step; every step is also written to `embed.log` in Datum Plot's data folder, for reporting a problem.

## 0.3.18 — 2026-11-07

Embedded graphs: edit a pasted graph again in Datum Plot (Windows).

**Copy Embedded**
- **Graph › Copy Embedded** (also in the graph's and the navigator's right-click menus) copies the graph with its data. Paste it into a document, slides or a workbook: it looks like the picture.
- **Double-click it there** and Datum Plot opens it. Change anything, then click **Update** in the bar at the top (or press Ctrl+S, or close the window and choose **Update and Close**): the graph in the document changes.
- The data is kept inside the document, so anyone with Datum Plot can open the graph from it.
- **Copy Picture** stays as before: a plain picture.
- Windows only, like other programs' embedded objects: on a Mac or in a browser the graph shows as its picture.

This is the first version of embedded graphs: please tell us how it works in your office programs.

## 0.3.17 — 2026-11-07

Smaller screens.

**Ribbon**
- On a narrow window (a laptop screen), ribbon groups fold from the right into one button each that keeps the group's name, such as **Style ▾**. Click it and the group's commands open below it, with their names. No more rows of icons without names.

**File page and Home**
- On short screens the File page lists its commands in a compact column that scrolls, so **Roadmap**, **Options** and **Updates** stay reachable.
- On narrow windows the Home page puts the update card below the tiles.
- Format Graph takes less room beside the graph on narrow windows.

## 0.3.16 — 2026-11-07

Organising the navigator.

**Select several items**
- **Ctrl+click** adds items to a selection; **Shift+click** selects a run. Right-click the selection to **delete them together** (one undo step), move them to a folder or colour their names. **Delete** deletes the selection; **Esc** clears it.

**Folders and colours**
- Right-click › **Move to Folder** › **New Folder…** groups tables, results, graphs or layouts under a folder you name. Click a folder to open or close it; right-click it to rename it or remove it (its items stay).
- Right-click › **Colour**: red, orange, green, blue, pink or grey names, to find things at a glance.
- Folders and colours are saved with the project.

**A table's family**
- Right-click a data table › **Show Only This Family**: the navigator shows just that table, its results, its graphs and the layouts that show them. **Show All** brings back the rest.

## 0.3.15 — 2026-11-07

Users' requests.

**Fixes**
- Typing into the table of a new project no longer fails with an error on every value.
- **Delete** now deletes layouts from their right-click menu.
- Significance stars and fits added from a graph are drawn on that graph only, not on every graph of the same table.
- Right-clicking a graph's preview in the navigator opens the same menu as its name.

**Starting**
- Datum Plot opens on the Home page. Choose **Empty project**, **Blank XY table**, **Blank XY table and graph** or **Blank column table**, or open a sample. An empty project shows how to add a table or import data.

**Graphs**
- **Format Graph › Data Sets › Order**: move data sets earlier or later on a column, grouped, pie or nested graph; the table keeps its own order.
- **Fill** and **Border** colours for bars, boxes and violins, separate from the symbols. The Line and Width settings (now **Connect** and **Line width**) show only on graphs that draw lines.

**Navigator**
- The **＋** beside Graphs offers a new graph of any table, or a copy of the open graph with all its formatting.
- Right-click a table › **Duplicate with Graphs and Results** or **Duplicate Table Only**.
- Right-click a layout › **Copy Picture** or **Export**.
- Drag the right edge of the navigator to widen it; long names show in full on hover.

## 0.3.14 — 2026-11-03

Fixes from users.

**Graphs**
- Choosing **Error Bars** from the ribbon no longer switches **Each Replicate** off on column and grouped graphs.
- Groups with many values spread their dots evenly across the group's width instead of piling the extra dots in a column at one edge.

**Format Graph**
- The Format Graph window always works on the graph you are looking at: open another graph and it follows it, on the same page; open a table, results or a layout and it closes.

**Finding your graph**
- The graph's name is shown above it (double-click to rename).
- In the navigator, each graph's preview sits right under its name. Right-click a graph › **Hide Previews** (or **View › Thumbnails**) to save space.

## 0.3.13 — 2026-11-02

A tidier Home page.

**Three blank starts**
- **Blank XY table and graph**, as before; **Blank XY table** without a graph, for when you only want to enter and analyse data; **Blank column table** without a graph, groups side by side for t-tests and ANOVA. A graph can be added at any time.

**A Samples folder**
- The sample projects moved from Home into **Samples**, which opens inside Home with every sample under a heading: curves and regression, comparing groups, survival and reliability, medical tests, signals and thermal analysis, maps and special graphs.
- Home now shows only the starts, Samples, Open, Import data, Guide, Roadmap and your recent projects.

## 0.3.12 — 2026-11-02

Dates, second step; median error bars; fixes from testers.

**Fixes from testers**
- Pressing **Enter** in a name box (renaming a data set, a table and so on) now keeps the new name before the window closes.
- **Right-click an axis › Format Axes** opens the page of the axis you clicked (X, Y or the right Y axis), not always X.
- **One Format Graph window**: Format Axes, Format Graph and double-clicks switch the open window to the page asked for instead of opening another. **×**, Close and Esc close the window they belong to, not the newest one.
- **Long data set titles** wrap onto up to three lines and the heading grows to fit. Drag the right edge of a heading to widen a column; double-click it to fit.
- The date axis's **Tick labels** choice is now kept in the project (0.3.11 forgot it).

**Median error bars**
- **Error Bars** offer the **median with its interquartile range**, **with its range**, or **with a 95% confidence interval** (from the order statistics), on XY, column, grouped and nested graphs. The point or bar shows the median.

**Dates, second step**
- Pasting or importing text that looks like dates into a number X column offers to **treat the column as dates**.
- **Format Graph › X Axis › Major ticks every** day, week, 2 weeks, month, 3 months or year; minor ticks one step finer.
- **Format Graph › Notes › Line at a date**: a dashed line across the graph at a date you type, with a label.
- Column formulas know dates: `date(2026, 11, 5)`, `today()`, `year(X)`, `month(X)`, `day(X)`, `days(B, A)`, `hours(B, A)`.
- Straight-line fits on dates give the X-intercept and interpolated X values as dates, and the fitted value at the first date.

**Public text**
- Product and file-format names are trademarks of their owners and are used only to describe file compatibility; code and documents name file types by extension, checked by a test.

## 0.3.11 — 2026-11-01

Dates and times.

**Dates in tables**
- The X column of an XY table can hold **dates** or **dates and times**: right-click its heading and choose how they are shown (5 Nov 2026, 05-Nov-26, 2026-11-05, 05/11/2026 or Nov 2026). Nothing changes for tables you leave as numbers, and older files open as before.
- Type or paste dates in many forms: 2026-11-05, 2026-11-05 14:30, 5-Nov-26, 5 Nov 2026, Nov 5, 2026, 05/11/2026; impossible dates (31 Feb) are refused. **File › Options › Dates** sets whether 05/11/2026 is day first or month first (the first time, from your system's language).
- Dates are kept as numbers, days since 1 January 1970, so everything else works on them unchanged.

**Dates on graphs**
- A date X axis with automatic ticks (the year once, then months or days), or day and month, month and year, ISO or week numbers (**Format Graph › X Axis**), with the range typed as dates. Hovering shows the date, and every export keeps the date ticks.

**Analyses and exports**
- Straight-line fits on dates give the slope **per day**. Workbook exports (.xlsx, .ods) write real dates.

**From Datum Plan**
- **Datum Plot 0.3.11 is the first version that opens Datum Plan's time charts with dates** (`xFormat: "date"`, days since 1970): they open on a date axis with no questions asked.

**New sample**
- **Readings over time**: weekly dissolved oxygen at two river sites, on a date axis, with the fall per day.

## 0.3.10 — 2026-11-01

Control charts and design of experiments.

**Control charts** (Analyze › Quality › Control Chart)
- **Individuals and moving range** for one value per row, **X̄ and R** or **X̄ and S** for subgroups (each row a subgroup in its sub-columns), and the **p chart** for defectives out of the number inspected.
- 3σ limits, points beyond them and runs of 8 on one side of the centre line are flagged; give the specification limits for **Cp and Cpk**.

**Design of experiments**
- **New Design** makes a two-level factorial design as a table: 2 to 7 factors, full factorial or half fraction, replicates and centre points, the factors coded −1/+1 and the runs in a random order (row titles). Type each result in the Response column.
- **Factorial Analysis** gives each factor's and interaction's effect with its test (Lenth's method when there are no replicates), a Pareto chart of the effects and the main-effect plot.

**Checked**: the control limits equal the textbook constants (A2, D4, A3, B4, 2.66, 3.267) and the binomial limits of the p chart; known effects are recovered from a simulated design; designs are balanced and orthogonal.

## 0.3.9 — 2026-11-01

More statistics: three-way ANOVA, ANCOVA, agreement, bootstrap confidence intervals and spline fits.

**Compare groups**
- **Three-way ANOVA**: a grouped table whose rows are the first factor and whose data sets are named by two levels with a slash ("Young / Drug", "Old / Placebo"…). Main effects and every interaction, with effect sizes.
- **ANCOVA**: an XY table with the covariate in X and one data set per group. Checks that the slopes are parallel, then compares the groups' adjusted means (with Šidák comparisons) and draws the parallel lines on the graph.

**Relationships**
- **Agreement**: a contingency table of paired ratings (the first rating in the rows, the second in the data sets). Cohen's kappa with its 95% CI and strength, weighted for ordered categories, and McNemar's test (2 × 2) or Bowker's test (larger tables) for a systematic difference.

**Statistics and fitting**
- **Bootstrap confidence intervals** of each data set's mean, median or SD, and of the difference between the first two, without assuming a distribution (BCa, repeatable).
- **Spline fit**: Smooth has a smoothing spline whose smoothness is chosen automatically; it is drawn on the graph.

**Fixed**
- Double-clicking an item in the Analyze or Graph gallery now closes the gallery behind the window it opens.

**Checked** against independent results: kappa by its formula, McNemar's exact test by the binomial distribution, three-way sums of squares by hand, ANCOVA by nested models, the spline by SciPy.

## 0.3.8 — 2026-10-31

Vector fields and 3D scatter graphs.

**New graph styles** for tables of many variables (Graph › Graph Style, or Format Graph › Graph)
- **3D scatter**: the first three variables as X, Y and Z, coloured by a fourth when there is one. Tilt and turn the view in Format Graph.
- **Vector field**: an arrow at each X, Y with its two components from the next two variables, coloured by its length. Arrows are scaled so the longest is about the distance between neighbouring arrows.

## 0.3.7 — 2026-10-31

Ternary, waterfall, radar and bubble graphs.

**New graph styles** (Graph › Graph Style, or Format Graph › Graph)
- **Waterfall** (XY tables): each data set's curve is lifted above the last and labelled at its end, for spectra, runs or temperatures. The lift is automatic, or set it in Format Graph.
- **Ternary** (tables of many variables): the first three variables of each row as shares of 100 % on a triangle, for compositions.
- **Bubble** (tables of many variables): X, Y, bubble size from the third variable, and colour from a fourth if there is one, with a size key and a colour bar.
- **Radar** (grouped tables): the rows are the spokes and each data set is an outline through its means, for comparing profiles.
- A graph style a table cannot make says why (a radar needs at least three rows, a ternary three variables).

**New sample**
- **Composition triangle**: copper, nickel and zinc in 18 alloys on a ternary graph; switch to Bubble to see hardness as bubble size.

## 0.3.6 — 2026-10-31

Multiple t-tests and volcano plots.

**Multiple t-tests**
- **Analyze › Multiple t-tests** (in Compare Groups): a grouped table with one row per gene, protein or compound and two data sets (for example Control and Treated) with their replicates. Each row gets its own test: Welch's or ordinary unpaired t-test, paired t-test, or the Mann-Whitney test.
- The P values are corrected for the number of rows by the false discovery rate (Benjamini-Hochberg, or the two-stage method of Benjamini, Krieger and Yekutieli) or by Holm-Šidák or Bonferroni. Rows below the threshold (q < 0.05 by default) are discoveries, and the answer says how many went up and down.
- The results list every row by P value with the means, the difference, the log₂ fold change, t, P and q.

**Volcano plots**
- The result shows a volcano plot: log₂ fold change (or the difference) against −log₁₀ P, discoveries coloured and the strongest labelled by their row names.
- **New table from result** turns it into an editable graph, with every row's name kept.

**Checked**
- Each row's test equals SciPy's, and the false discovery rates equal the Benjamini-Hochberg step-up worked by hand.

## 0.3.5 — 2026-10-31

Repeated measures and mixed-effects two-way ANOVA; Copy Linked is removed again.

**Repeated measures**
- **Two-way ANOVA** has a new **Repeated measures** option for grouped tables where the same subjects are measured again (one sub-column per subject): in every row (for example at each time point), in every data set, or in both.
- With complete data it is a repeated measures ANOVA with the right error term for each effect and the Geisser-Greenhouse correction for sphericity. When values are missing it fits a mixed-effects model instead, so no subject is thrown away.
- Multiple comparisons within each row or each data set, with stars on the graph, come from the fitted model. The results show the variance between subjects and the sphericity estimates.
- Checked against independent calculations: the fully repeated design matches a reference repeated measures ANOVA exactly, and the classic and mixed-model tests agree for complete data.

**Removed**
- **Copy Linked** (0.3.4) is gone: it depended on other programs' linking steps and was too awkward to use. Copy Picture, Export, Slides, Document and Workbook remain. Projects saved with 0.3.4 open as before.

## 0.3.4 — 2026-10-31

Copy Linked: slides and documents follow your graph.

**Copy Linked**
- **Graph › Copy Linked** (also on the graph's right-click menu) keeps the graph as a picture in a folder beside the project, and redraws it every time you save. Insert that picture into your slides or document *as a link* once: from then on they show the new graph whenever their links are updated, in any program. The Linked Picture window gives the steps; its path is already on the clipboard.
- **Tools › Update Linked Pictures** redraws every linked picture at once; **Stop Linking** ends it for one graph.
- A project file can only name pictures inside its own pictures folder.

**Roadmap**
- The next releases are planned in Help › Roadmap: repeated measures and mixed-effects ANOVA, multiple t-tests and volcano plots, ternary, waterfall, radar, bubble, vector and 3D scatter graphs, more statistics, control charts and design of experiments, wavelets, a graph digitizer, Bayesian tests, and then Mac and Linux versions.
- The roadmap now says plainly that two-way ANOVA is ordinary only for now; repeated measures and mixed models for two and three factors come next.

## 0.3.3 — 2026-10-30

Testers' requests: colour schemes beside the graph, OpenDocument export, and plain names for file types.

**Colours**
- **Graph › Colour Schemes** now sits beside the graph, so each scheme you click shows on the graph at once. Its table is compact again (the colour columns were far too wide).
- Schemes whose colours stay easy to tell apart for colour-blind readers carry a small **colour-blind safe** label: Okabe-Ito (the default), Bright, Muted and Cividis. We checked them by simulating the three common kinds of colour-blindness.
- **Format Graph › Data Sets** shows each data set's colour as it is drawn in the chosen scheme, and its quick colours are that scheme's colours.
- Every window can be moved by dragging its title bar.

**OpenDocument**
- **Tools › Workbook** saves .xlsx or .ods, **Tools › Slides** .pptx or .odp, and **Tools › Document** .docx or .odt: choose the type in the Save dialog. Datum Plot writes the OpenDocument files itself.

**Plain names**
- Buttons and texts name the file type, not another company's product: **Workbook**, **Slides** and **Document**; texts say "a spreadsheet", "a document" or "slides". The "Classic" colour scheme and the "Open axes" and "Framed box" graph styles have plain names too.

## 0.3.2 — 2026-10-30

The Datum Plot Guide in English, Chinese and French, and five new samples.

**Guide**
- **Help › Guide** (and the Guide tile on the File page): a step-by-step guide with numbered pictures, from your first table to analyses, graphs, layouts, export and the Python console, with a "which test when" table, a glossary and shortcuts. Choose English, 中文 or Français: the PDF downloads from this release, is checked against its checksum, is saved in your Downloads folder and opens. The installer stays the same size.

**New samples**
- **Survival study**: months to relapse on two treatments, with Kaplan-Meier curves, the log-rank test and the hazard ratio.
- **Method comparison**: a bedside glucose meter against the lab, with Bland-Altman bias and limits of agreement.
- **Diagnostic test**: a biomarker in healthy people and patients, with the ROC curve, its AUC and the best cut-off.
- **Response surface**: process yield over temperature and time, with a contour map and a quadratic surface fit that finds the best settings.
- **Polar pattern**: the radiation pattern of two antennas on a polar graph.

**Installer**
- An installation in a folder of your own choosing is updated in place after last version's publisher change.

## 0.3.1 — 2026-10-29

The family publisher name.

**Installer**
- Windows now lists the publisher as Datum.

## 0.3.0 — 2026-10-29

A full check of the whole application: security, robustness, reliability and speed. No new features; everything that was there works more safely.

**Nothing is lost**
- Saving a project, the options and every export (pictures, pages, .xlsx, .pptx, .docx, notebooks) now writes a temporary file first and swaps it in only when it is complete: a crash, a full disk or a power cut never leaves a half-written file.
- If something unexpected goes wrong inside the app during an edit, that one step is refused, your project stays exactly as it was, and the details go to `crash.log` in the app's data folder instead of closing the app.
- A project whose internal numbers were damaged (repeated or impossible identifiers) is repaired on opening, with every graph, result and layout still linked to its data.

**Safe files**
- Graph settings out of range in a project file (sizes, fonts, angles, contour levels, marker sizes) are brought back within limits when it opens.
- Damaged or unreadable data files (broken workbooks, garbled text, cut-off .pzfx files) give a clear message instead of an engine error.
- Spreadsheet exports never contain live formulas: text that looks like one (starting with `=`) is written as text. Notebook CSV files mark text starting with `=`, `+`, `-` or `@` so a spreadsheet will not run it.

**Safe updates and window**
- The updater accepts only an installer with the expected name, requires the release's checksum file, limits the download size and saves it in a new private folder.
- The window refuses frames, plug-ins, forms and remote scripts (a stricter content security policy).

**Tested to break**
- New robustness tests feed the engine hundreds of random and hostile projects and edit sequences, damaged and truncated files, and impossible values; they found and fixed one crash (pasting at an impossible position).
- An engine check runs every sample project through the real Python engine: every analysis, every graph type on every kind of table, every export format, layouts, slides, reports, notebooks and the console (532 requests, no failures).
- The checks now also run on Windows and macOS on every change.

**Faster**
- Typing a value in a very large table (a million rows) is about seven times quicker (0.05 s instead of 0.4 s): checking whether an edit changed anything no longer compares a million empty row titles one by one.

## 0.2.23 — 2026-10-28

The Python console, your own analyses, templates, batch processing and notebooks; and a full security, robustness and hardening review.

**Python console**
- Tools › **Python Console**: write Python in the box, press ▶ Run (or Ctrl+Enter), and see what you print, the value of the last line and any figure you draw. Your tables are ready as pandas DataFrames (`tables`, `table(0)`, `tables['Name']`), with numpy, pandas, SciPy and matplotlib loaded. `new_table(...)` puts results back into the project and `result(...)` reads an analysis's numbers. Variables last between runs.
- **How to use** is built in: the ⓘ How to use button in the console and the ? beside it in the ribbon explain where to write, how to run, how to reach your data and how to put results back; Examples ▾ fills in working code to start from.

**Your own analyses, templates, batches, notebooks**
- **My Analyses**: save console code under a name and run it again from Tools › My Analyses on any project. It is kept with the app, never inside projects.
- **Analysis Template**: repeat one table's analyses (with their options) and its graph's look on other tables.
- **Batch Process**: choose a template table and many files; each file becomes a table with those analyses and a graph, and the answers are listed together.
- **Notebook**: save the project as a Jupyter notebook (.ipynb): its tables, each analysis's answer and the Python behind it.
- Every command in the ribbon now works: none are left “coming soon”.

**Security and hardening**
- Updates are installed only when the release's checksum file is there and matches the download exactly; links open only on this project's own pages.
- Project files with impossible sizes, and files larger than 1 GB, are refused or kept within limits (a million rows, 1000 data sets, 50 replicates) instead of exhausting memory; imported files are limited to 300 MB.
- Code never runs from a project: the console runs only what you type when you press Run, and My Analyses stay with the app.
- Every change is now also checked for known vulnerabilities in the window's packages and the bundled Python packages, as it already was for the Rust ones.

**Robustness**
- Every analysis was run on awkward data (identical values, a single value, gaps, empty cells, numbers near the limits) on every kind of table: where something cannot be worked out, it now says why in plain words instead of failing. Editing with impossible values (rows beyond the end, columns that do not exist) is refused safely.
- Tables can now hold up to a million rows (before: 100 000, and larger imports were cut off). Undo keeps fewer steps for very large projects, so memory stays bounded.
- A damaged .pzfx file, or an unexpected number in a result, gives a message instead of stopping the engine.

## 0.2.22 — 2026-10-28

Large data, region statistics, importing projects, plates and many runs, and slides, reports and posters.

**Large data**
- Graphs with hundreds of thousands of points stay quick: a line is thinned to what the screen can show, and dense points are drawn as a picture inside SVG and PDF files while the text stays text. 200 000 points draw in about a second (before: over six) and export at 75 kB (before: 21 MB). Analyses of large tables are faster too.

**Statistics of a region**
- Right-click a graph › **Statistics of a Region** (or Graph › Zoom ▾), then drag a box over part of the curves: for each curve, the points inside, mean, SD, range, area, slope and highest point. Copy the table, or open a linear fit limited to that range.

**Import**
- **.pzfx projects**: File › Import reads every table of a .pzfx file (XY, column, grouped, contingency, survival, parts of whole and nested) with titles, replicates, row titles and excluded values, each with its graph.
- **Plate readers**: a sheet with a 96- or 384-well block (columns 1, 2, 3… and rows A, B, C…) is offered as a plate: a grouped table with rows A–H and columns 1–12, ready for a heat map.
- **Several files at once**: Data › Several Files reads many runs (tensile tests, spectra): one data set per file, in one table when they share their X values.

**Slides, reports and posters**
- Tools › **Slides**: a 16:9 deck with a title slide, every graph on its own slide and a slide per result (.pptx).
- Tools › **Document**: the project's details, every graph with a numbered caption, every result with its answer and main table, and the methods text (.docx).
- Layout › **Poster** (A0) and **Slide** (16:9): a page with a large title and your graphs in a grid; graph text grows to suit the page. New page sizes: poster A0 and A1, slide 4:3.

**Behind the scenes**
- The built-in Python adds two libraries for slides and documents, so the first start after this update unpacks a new Python runtime (about a minute, once).

## 0.2.21 — 2026-10-28

Testers' requests (axis breaks on column graphs, wider columns, empty columns left alone), and matrices with contour maps, 3D surfaces, polar graphs and surface fits.

**Your requests**
- **Axis breaks on column, grouped and nested graphs**: Graph › Axis Break now works on dot plots, bars, box plots and grouped bars, not only on XY graphs (Format Graph › Y Axis › Axis break). Where a break cannot apply, the page says why instead of showing nothing.
- **Wider columns**: drag the right edge of any column heading to widen it, or double-click the edge to fit its name and values. Widths are saved with the project.
- **More room for names**: the × that deleted a data set from its heading is gone, so the name has the whole heading. Delete a data set from its right-click menu, or with Data › Remove Data Set.
- **Empty columns stay out of the way**: graphs and analyses already left out data sets without values; now the analysis dialogs leave them unticked and dim them, and Format Graph marks them “(empty)”, so 3 or 20 columns make no difference.

**Matrices and 3D**
- File › New Table › **Matrix**: Z values on an X–Y grid. X runs down the first column, the Y values are the column titles, and each cell is a Z value (Z title in the bar above the table).
- Its graph is a **contour map** (with contour lines), a **heat map**, a **3D surface** or a **3D wireframe** (Graph › Column Graph, or Format Graph), with a colour bar, a choice of colour maps, the number of contour levels and the 3D viewing angle.
- **Polar graphs**: Format Graph › Data Sets › Polar draws an XY graph with X as the angle in degrees and Y as the radius.

**Surface fits**
- Analyze › Regression › **Surface Fit**: fits Z = f(X, Y) to a matrix, or to three columns (X, Y, Z) of a table of many variables or a worksheet: a plane, a quadratic surface (with its maximum, minimum or saddle point), a cubic surface or a 2D Gaussian peak (centre, height and widths). Coefficients with standard errors and 95% CIs, R², and residual plots; on a matrix graph the fit is drawn as dashed contours or a wireframe.
- A new sample on the Home page, **Hardness map**: hardness across a weld on a 21 × 9 grid, with a 2D Gaussian fit of the hard zone.

## 0.2.20 — 2026-10-28

Worksheets with free columns, and column formulas.

**Worksheets**
- File › New Table › **Worksheet**: free columns, one value per row, for raw instrument data. Each column has a **role** (X, Y, Y error or not plotted), a long name, **units** and a **comment** (Format Data Set, or double-click its heading).
- The graph uses the X column for X, and each Y column as a data set; a Y error column right after a Y column gives its error bars. Units go into the axis titles. Linear regression, curve fits and the other XY analyses work on worksheets the same way.
- A new sample on the Home page, **Worksheet**: a cooling curve with an error column and a formula column in kelvin.

**Column formulas**
- Data › Transform › **Column Formula** (or Format Data Set › Formula): fills a data set from the others, for example `log10(A)`, `B + 273.15`, `(B - mean(B)) / sd(B)` or `if(C > 0, C, 0)`. A, B, C… are the data sets, X the X column, i the row number, `col("title")` a data set by its title; with log10, ln, exp, sqrt, abs, sin, mean, sd, sum, min, max, median, cumsum, diff and more.
- Works on any table, for data sets with one value per row; a heading marked ƒ has a formula.
- Formula columns **update by themselves** when their data change, left to right, and Undo takes back an edit together with its recalculation.

## 0.2.19 — 2026-10-28

Thermal analysis (DSC and TGA) and fatigue S–N curves.

**DSC and TGA**
- Analyze › More › **DSC / TGA**, for curves with temperature in X.
- **DSC** (heat flow): for each peak, the extrapolated onset (where the steepest tangent meets the baseline), the peak and endset temperatures, the area and the **enthalpy** (area ÷ heating rate: J/g when Y is in W/g). Endotherms down or up; a straight or polynomial baseline; a temperature range to look in.
- **TGA** (mass): for each step, the onset, the temperature of fastest loss (the peak of the derivative), the end and the mass lost, plus the residue and the temperature at 5% loss. The derivative curve (DTG) is shown beside the results.
- The DSC sample on the Home page now uses it, and a new **TGA steps** sample shows a filled polymer losing mass in two steps.

**S–N fatigue curves**
- Analyze › Materials › **S–N Curves**: stress amplitude against cycles to failure, fitted with Basquin's law S = A·N^b (or against reversals 2N). Gives A and b with its 95% CI, R², and the **fatigue strength** at the lives you choose (10⁶ and 10⁷ cycles by default).
- **Run-outs** (specimens that did not fail) are marked with an arrow and left out of the fit.
- A new **S–N curve** sample: an aluminium alloy with two run-outs at 10⁷ cycles.

## 0.2.18 — 2026-10-28

Peaks and signals: find and fit peaks, Fourier spectra and filters.

**Peak analysis**
- Analyze › More › **Peaks**: finds the peaks of each XY data set above a baseline, a straight line from the first to the last point or a polynomial that follows a curved background. For each peak: its position, height, width at half height and area. Dips (endotherms, absorption bands) work too.
- Optionally fits all the peaks at once as **Gaussian, Lorentzian or Voigt** peaks: centres and areas with their standard errors, so overlapping peaks are separated.
- The graph shows the baseline (dashed), the fitted curve and a number at each peak. New table from result gives the baseline-corrected data. Noise is not counted as peaks.
- A new sample on the Home page, **Spectrum peaks**: three overlapping bands on a curved background.

**Signal processing**
- Analyze › More › **Signal**: the **Fourier spectrum** (which frequencies a signal holds, and the strongest one), **low-, high- and band-pass filters** (Butterworth, run forwards and backwards so nothing shifts), and **resampling** onto evenly spaced X. Unevenly spaced data are interpolated first, and the result says so.

## 0.2.17 — 2026-10-28

Nested data: subgroups within groups, the nested t-test and the nested one-way ANOVA.

**Nested tables**
- File › New Table › **Nested**: for measurements that come in subgroups, such as specimens from batches or cells from animals. Each group is a data set; its sub-columns are its subgroups, with the replicates down the rows.
- The graph shows each group's subgroups side by side as small columns of dots with their means, and the group mean with an error bar across the subgroup means (Format Graph › Error bars).
- A new sample on the Home page, **Batches**: specimens from three batches of each of three suppliers.

**Nested t-test and ANOVA**
- Analyze › Compare Groups › **Nested** (or Significance on a nested graph): tests the groups against the spread between subgroups, because replicates from one subgroup are not independent. Two groups give the nested t-test, more give the nested one-way ANOVA.
- The full table (between groups, between subgroups within groups, residual), each group's subgroup means, and the variance components from a mixed model: how much of the variation lies between subgroups (intraclass correlation).

## 0.2.16 — 2026-10-28

Survival: time-to-event tables, Kaplan-Meier curves, the log-rank test and hazard ratios.

**Survival tables**
- File › New Table › **Survival**: one row per subject (a patient, a specimen, a component). Enter the time in X and, in that subject's group column, 1 if the event happened (death, failure) or 0 if it was censored (still going when the study ended, or lost).
- A new sample on the Home page, **Time to failure**: bare and coated steel specimens in a salt-spray test stopped at 1000 hours.

**Survival analysis**
- Analyze › More › **Survival**: the Kaplan-Meier survival of each group, its median survival with a 95% confidence interval, and the full survival table (at risk, events, survival, standard error and 95% CI at each time).
- With two or more groups: the log-rank test of whether the curves differ, and hazard ratios against the first group with their 95% CIs (Cox model). Checked against R (`survfit`, `survdiff`, `coxph`).

**Survival curves**
- A survival table's graph draws a staircase per group from 100%, with a tick at each censored subject. Format Graph › **Confidence band** shades each curve's 95% CI. Hovering shows the survival and the number still at risk.

## 0.2.15 — 2026-10-28

Patterns in many variables: principal component analysis and clustering.

**Principal components**
- Analyze › More › **PCA**: finds the few directions that carry most of the variation in many variables. You get each component's eigenvalue and share of the variance, the loadings (which variables make up each component), the scores of every row, how many components are worth keeping, a scree plot and a biplot (rows as points, variables as arrows).
- Each variable is scaled to SD 1 by default, so units do not matter; untick it to keep the original scales. Checked against R (`prcomp`).

**Clustering**
- Analyze › More › **Clusters**: groups similar rows. Hierarchical clustering (Ward's, average or complete linkage) with a dendrogram, or k-means (the best of ten starts). You choose the number of clusters and get each cluster's size and means, the cluster of every row, the mean silhouette (how distinct the clusters are) and a picture of the clusters on the first two components.

**Results become tables**
- **New table from result** turns the PC scores, or the data with each row's cluster number, into a table of many variables to graph or analyse further.

## 0.2.14 — 2026-10-28

Many variables: a table with one row per sample, and multiple, logistic and Poisson regression.

**Many variables**
- File › New Table › **Many variables**: one row per sample (name the rows), one column per measured property. Its graph puts the first variable on X and the others on Y; every XY analysis (linear regression, curve fits…) works on it the same way.
- A new sample on the Home page, **Many variables**: the hardness of 24 steels from their carbon content and tempering temperature.

**Multiple regression**
- Analyze › Regression › **Multiple**: predict one variable (the outcome) from several others at once. Choose the model:
  - **Linear** for a measurement: each predictor's effect with its standard error, P value and 95% CI; R², adjusted R², the F test, AIC, and how much the predictors overlap (VIF).
  - **Logistic** for an outcome of 0 or 1 (fail or pass): odds ratios with their 95% CIs, the likelihood ratio test, pseudo R² and how many rows the model classifies correctly.
  - **Poisson** for counts: rate ratios, and a check for counts that vary more than the model expects.
- Rows with a missing value are left out and counted. Plots of predicted against actual values and of the residuals. Checked against R (`lm` and `glm`).

**How to cite**
- The README says how to cite Datum Plot, and GitHub's "Cite this repository" button gives APA and BibTeX.

## 0.2.13 — 2026-10-28

Security: updated the library that unpacks the Python engine.

**Security**
- The library that unpacks the built-in Python engine on the first start (`zip`) moves from version 2 to 9.1.3, which fixes three reported problems with symbolic links and file permissions (RUSTSEC-2026-0367, 0368 and 0369). Datum Plot only ever unpacks its own bundled file and did not use the affected function, so the risk was low, but it is now gone.
- Every change is now checked for security advisories, licences and where libraries come from (`cargo deny`), as in the other Datum apps.

**Roadmap**
- Multiple variables and regression move to 0.2.14, and the releases after them one number up (Help › Roadmap).

## 0.2.12 — 2026-10-28

Multi-panel figures: lined-up axes, stacked panels sharing one X axis, and insets.

**Lined-up axes**
- On a layout, graphs in the same column line up their plot frames left and right, and graphs in the same row top and bottom, even when their Y numbers or titles differ in width (Arrange › Line Up the Axes; on by default).

**Stacked panels**
- Arrange › **Stack, sharing the X axis**: the graphs in one column with no gaps; only the bottom one keeps its X axis title and numbers. Any panel can drop them (right-click › Hide X Axis Title and Numbers).

**Insets**
- Right-click a graph panel › **Add an Inset Here**: a small graph on a white card in its top-right corner, with smaller text and no panel letter. Move and resize it like any panel; any panel can be made an inset.
- **Bring to Front** puts a panel over the others.

## 0.2.11 — 2026-10-27

Page layouts: several graphs on one page with panel letters, at a journal's size, exported as one file.

**Layouts**
- **New Layout** (Layout tab, or ＋ beside Layouts in the navigator) starts with up to four of the project's graphs, two per row; right-click a graph › **New Layout with This Graph** for one.
- **Drag** a panel to move it and its corner to resize it (whole millimetres); **Delete** removes it; double-click opens the graph. **＋ Graph** and **＋ Text** add more (a caption, a label).
- **Arrange** puts the graphs in one to four columns; **Panel Letters**: A, a, (a) or none.
- The graphs stay linked: change the data and the layout updates.

**Journal figures**
- **Journal Figure** sets the page to a column width (85, 114, 174 or 183 mm) or a page (A4, Letter, a 16:9 slide); or type the size.
- **Export Layout**: PDF, SVG or EPS (vector, text stays text) or PNG and TIFF at 300–1200 dpi, at the page's real size.

**TIFF for journals**
- **TIFF for Journals**: CMYK, LZW-compressed, 600 dpi. Single graphs can be exported as CMYK TIFF too (Export › TIFF › CMYK).

## 0.2.10 — 2026-10-27

Your requests: new tables open at once, data sets are easy to remove, Significance lets you pick the test, and gaps work on the X axis too.

**New tables open at once**
- File › New Table (choose a kind, Create) now closes the File page and shows the new table, instead of staying on the Home page.

**Remove data sets**
- Data › **Remove Data Set**: tick the data sets (columns) to delete. Also on the right-click menu of the table (**Delete Data Set**) and as a small **×** on each data set's heading. Undo brings them back.

**Choose the test for significance stars**
- Graph › Significance now offers **t-test**, **one-way ANOVA** or a **nonparametric** test, with only the groups that hold values ticked. A column table with two filled groups and empty ones can now use a t-test.
- Empty data sets are left out of t-tests, ANOVA, nonparametric tests and other comparisons (the checks say so) instead of stopping them.

**Gaps in axes**
- Axis breaks now work on the **X axis** as well as the Y axis (Format Graph › X Axis or Y Axis › Axis break), and are easier to find: **Axis Break** on the Graph tab and on the graph's right-click menu.

**Roadmap**
- Page layouts move to 0.2.11, and the releases after them one number up (Help › Roadmap).

## 0.2.9 — 2026-10-27

Work directly on the graph: move notes, zoom and pan, exclude points.

**Select, drag and edit**
- Click a note to select it, **drag it** to move it, press **Delete** to remove it, **double-click** it to edit its text.

**Zoom and pan**
- Format › Zoom and Pan (or right-click the graph): **Zoom to a Box** (drag around the part you want), **Pan** (drag the graph until Esc), **Zoom Out**, **Reset Axes**. The ranges are saved with the graph, so exports show the same view.

**Exclude from the graph**
- Right-click a point: **Exclude** it (its replicates at that X stay in the table in blue italics, and graphs and analyses leave them out), or format its data set.

## 0.2.8 — 2026-10-27

Notes on graphs: text, arrows, lines and boxes.

**Annotations**
- Format › Annotate (or Graph › Annotation): **Text** — click where it goes and type it; **Arrow**, **Line** and **Box** — drag on the graph. An arrow can carry a label at its start, a box a title.
- Format Graph › **Notes** lists every note: change its text, position, colour, size or boldness, or delete it.
- Notes sit in the units of the axes, so they stay on their data when the graph is resized, zoomed or exported, and they never change the axis ranges. Copy Look leaves each graph's notes alone.

## 0.2.7 — 2026-10-27

Axis breaks and a second Y axis.

**Second Y axis**
- Tick **Right Y** for a data set (Format Graph › Data Sets, or Format › Second Y Axis): it is drawn against its own axis on the right, with its own title, scale, range and ticks (Format Graph › Right Y Axis). Fitted curves follow their data set's axis; hovering shows the values.

**Axis breaks**
- Format Graph › Y Axis › **Axis break**: leave out a stretch of the Y axis (for example 12 to 95) when one data set sits far above the others. The graph splits into a short top panel and a tall bottom one, with break marks.

## 0.2.6 — 2026-10-27

Do two methods agree, and how good is a test: Bland-Altman and ROC curves.

**Bland-Altman**
- Analyze › **Bland-Altman**: two methods measured on the same items (one row each). Gives the bias and the 95% limits of agreement with their confidence intervals, a check for proportional bias, and the Bland-Altman plot. Differences can be plain, as % of the mean, or ratios.

**ROC curves**
- Analyze › **ROC Curve**: the values of a test in controls and in cases. Gives the area under the curve with its 95% CI and P value, the best cut-off (Youden) with its sensitivity and specificity, every cut-off in a table, and the ROC curve.

**Special graphs**
- Bland-Altman and ROC plots in the results; **New table from result** turns either into a data table to graph and style.
- One-way ANOVA now shows a **forest plot** of the differences between groups with their 95% CIs.

## 0.2.5 — 2026-10-27

Parts of a whole: pie and donut charts, and each part as a percentage.

**Parts of whole**
- File › New Table › **Parts of whole**: the parts in the rows (such as phases or elements), one whole per data set (such as two heat treatments).
- Graphs: **pie**, **donut**, or bars stacked to 100%, one per data set, with the percentages on them (Graph › Column Graph).
- Analyze › **Fractions**: each part as a percentage of its whole; when the values are counts, with 95% confidence intervals (Wilson).

**Also**
- A new sample: Phase fractions (point counts of annealed and quenched steel).

## 0.2.4 — 2026-10-27

Counts: contingency tables with the chi-square and Fisher's exact tests.

**Contingency tables**
- File › New Table › **Contingency**: counts of outcomes (data sets, such as passed and failed) in each group (rows, such as two processes).
- Graphs as bars, stacked bars or **stacked to 100%** (Graph › Column Graph).

**Tests on counts**
- Analyze › **Contingency**: the chi-square test (with Yates' correction if you want it), Cramér's V, observed and expected counts, and row percentages. A check warns when expected counts are too small.
- For 2 × 2 tables: **Fisher's exact test**, the **relative risk** and **odds ratio** with 95% CIs, and the difference of the proportions; for a diagnostic test also the sensitivity, specificity and predictive values. Checked against R.

**Also**
- A new sample: Pass or fail (two coating processes).

## 0.2.3 — 2026-10-27

Two factors at once: grouped tables, two-way ANOVA and grouped graphs.

**Grouped tables**
- File › New Table › **Grouped**: one factor in the rows (named by the row titles, such as alloys), the other in the data sets (such as heat treatments), with replicates side by side.

**Two-way ANOVA**
- Analyze › Two-way ANOVA: the effect of each factor and their **interaction**, with SS, DF, MS, F, P and the % of total variation (Type III sums of squares, so unequal numbers of replicates are fine). Checked against R.
- Partial η² for each effect, the cell means, and checks of equal SDs and normal residuals.
- Comparisons within each row (or within each data set) with Šidák, Holm-Šidák, Bonferroni or no correction, drawn as **stars over the bars**.

**Grouped graphs**
- Grouped bars, stacked bars, grouped dots, lines (an interaction plot) and a **heat map** of the means (Graph › Column Graph).

**Also**
- A new sample: Two factors (three alloys, as received and aged).
- Results checks now always show their ✓ or ⚠ mark.
- The roadmap is now in small steps: one or two features per release, 0.2.4 to 0.2.24, then 1.0 (Help › Roadmap).

## 0.2.2 — 2026-10-25

A big update: comparing groups, materials testing, data tools, graph styles and exporting everything at once (28 features).

**Compare groups**
- **Column tables** (New Table › Column): one group per column, values down the rows, or entered as mean, SD and N.
- **Column graphs**: scatter dots (bee swarm) with mean and error bars, bars, box and whiskers, violins, mean ± error, and before–after lines (Graph › Column Graph).
- **t-tests**: unpaired (Welch or Student), paired, ratio paired and one-sample, with the difference and its 95% CI. Works from entered means, SDs and Ns too.
- **One-way ANOVA**: ordinary, Welch, Brown-Forsythe and repeated measures (Geisser-Greenhouse), with **multiple comparisons** (Tukey, Dunnett, Holm-Šidák, Šidák, Bonferroni, Fisher LSD) and a test for linear trend.
- **Nonparametric tests**: Mann-Whitney, Wilcoxon, Kolmogorov-Smirnov, Kruskal-Wallis with Dunn's test, Friedman.
- **Effect sizes**: Cohen's d and Hedges' g with 95% CIs; η² and ω² for ANOVA.
- **Significance brackets**: stars (or P values) over the groups, kept up to date from the analysis (Graph › Significance).
- **Correlation** (Pearson with 95% CI, Spearman, Kendall, correlation matrix) and **power and sample size** (t-tests, ANOVA, proportions).

**Materials**
- **Tensile test**: Young's modulus, 0.2% offset yield, UTS, strain at UTS, elongation at break and toughness for every specimen, with mean ± SD; the offset line is drawn on the graph.
- **Weibull analysis**: Weibull modulus and characteristic strength by maximum likelihood (with 95% CIs) or regression, the Weibull plot, and strengths at 1% and 10% failure probability.

**Fitting**
- **Global fit**: share parameters across data sets and test whether they differ (extra sum-of-squares F test).
- **Compare two models** for each data set (F test and AICc, with the probability each is right).
- **Area under the curve** with peaks above a baseline (zero, a value, or a straight line from the first to the last point), shaded on the graph.
- **Smoothing** (Savitzky-Golay, LOWESS, moving average), **derivatives** and **cumulative integrals**.

**Data tools**
- **Transform**: log, ln, 1/X, square root, powers, °C ↔ K, scale or shift, subtract a baseline, normalise to 0–100%, replicates to mean, SD and N.
- **New table from result**: transforms, histograms and smoothed curves become data tables you can graph and analyse.
- **Sort**, **Find** (Ctrl+F), **Exclude rows by a rule**, and **Check Data** (missing X, missing N, typing mistakes, values a log axis cannot show).
- **Frequency distributions**: histograms with a normal curve, cumulative distributions and QQ plots.

**Graphs and export**
- **Styles**: open axes, framed box, Nature, Science, ACS, IEEE, presentation and greyscale; save your own.
- **Colour schemes**: Okabe-Ito, Tol bright and muted, classic, viridis, cividis, magma, greyscale or your own colours, each previewed as people with colour-blindness see it.
- **Copy Look** gives other graphs a graph's fonts, sizes, colours and symbols.
- **Thumbnails** of the graphs in the navigator (View › Thumbnails).
- **Export All Graphs** into a folder, and a **spreadsheet workbook (.xlsx)** with every data table and result (Tools tab).

**Help and samples**
- **Test Chooser**: a few questions open the right analysis. **Statistics Guide**: which test when, P values, confidence intervals, SD or SEM, common mistakes.
- New samples: Compare groups (ANOVA with brackets), Weibull strength, DSC peak (area = enthalpy); the Tensile sample has a tensile analysis.

**Faster**
- A second Python engine calculates results, so a long fit never holds up the graphs.

**Roadmap**
- Two factors and counts are next (0.2.3), then interactive graphs and layouts (0.2.4) (Help › Roadmap).

## 0.2.1 — 2026-10-25

A small "?" beside the tools: click it to see what the tool is for and how to use it.

**Help beside every tool**
- Every ribbon group with working tools has a small **?** next to its name. A click opens a short card: what the tool does, how to use it, and a tip where one helps.
- The navigator (Data tables, Results, Graphs), the Info sheet, the data table, the graph, the results sheet, Format Graph, Export, Import, the analysis options and the New Data Table, Analyze Data and Graph Type galleries have one too.
- Help › **What Is This Tool?** lists every card, so you can read about a tool before you look for it.

**Roadmap**
- The data tools and the releases after them each move up one number: data tools are now 0.2.2 (Help › Roadmap).

## 0.2.0 — 2026-10-25

Statistics, linear regression and curve fitting, with results that stay linked to your data and explain themselves.

**Results**
- Analyze… (or the Analyze tab) adds an analysis to the project. It appears under **Results** in the navigator, linked to its table: change a value and the result updates.
- Each results sheet has tabs (Summary, Details, Interpolated) with tables you can copy straight into a spreadsheet or a document, and small plots (residuals, QQ plots, Arrhenius plots).
- The panel on the right gives **the answer in one sentence**, **checks** of the assumptions (✓, ⚠), **methods text** and a figure legend to paste into a report, and **Python code** that reproduces the calculation.
- P values are exact (or < 0.0001) with APA stars.

**Statistics**
- **Descriptive statistics**: n, mean, SD, SEM, 95% CI, quartiles, median, range, CV, geometric mean and SD, skewness, kurtosis.
- **Normality tests**: Shapiro-Wilk, D'Agostino-Pearson, Anderson-Darling and Kolmogorov-Smirnov (Lilliefors), with QQ plots.
- **Outliers**: Grubbs' test; one click excludes the outliers (they stay in the table in blue).

**Linear regression**
- Slope, intercept, X-intercept, R², adjusted R², Sy.x, ANOVA table, runs test, with standard errors and 95% confidence intervals.
- **Fit only part of the data** (Fit X from … to …), for example the elastic region of a stress–strain curve.
- Through the origin, polynomials (order 2–6), **Deming regression** (errors in X and Y), weighting by 1/Y², every replicate or only the means.
- **Compare lines**: are the slopes (then the intercepts) of the data sets different?
- **Interpolate**: read X for unknown Y values off the line.

**Curve fitting**
- A model library: exponential decay and growth, two-phase decay, power law, logarithmic, logistic, Gompertz, dose-response, Gaussian, Lorentzian, Michaelis-Menten, Langmuir, Freundlich, Arrhenius and Avrami.
- **Your own equation**, such as `Y = A*exp(-k*X) + C`, with starting values and fixed parameters.
- Best-fit values with standard errors and 95% CIs, R², AICc, parameter correlations, residuals, convergence checks.

**Arrhenius**
- Rates at several temperatures (°C or K) give the **activation energy** (kJ/mol, eV, kcal/mol) and the pre-exponential factor, with confidence intervals and the Arrhenius plot.

**On the graph**
- Fits are drawn on the table's graphs with their 95% confidence band (or prediction band) and the **equation and R²**, placed where they do not cover the data. Each result can be shown or hidden per graph.

**Samples**
- **Tensile test** (elastic modulus of two alloys from the elastic region) and **Arrhenius** (activation energies of two catalysts), each with its analysis ready.

**Releases**
- One installer per release, used both to install and to update. Python is unpacked once more on the first start of this version (new libraries: statsmodels and lmfit).

## 0.1.1 — 2026-10-24

Copy Picture works, updates are small, data import, and the whole app laid out: every planned feature has its place and says when it arrives.

**Small, fast updates**
- Python and its libraries are now a separate "runtime pack". Update now downloads only Datum Plot itself (a few MB); the runtime is downloaded again only when its libraries change.
- The first start after installing unpacks the Python engine once (a short wait, shown in the status bar). Later starts are as fast as before.
- The copy of Python that 0.1.0 kept in the program folder is removed.

**Copy Picture works**
- Copy Picture (and Ctrl+C on a graph) now puts the graph on the Windows clipboard as a picture, so it pastes into documents, slides and email. Paste Special and the Print page's codes use the Windows clipboard too.

**Import data**
- File › Import, Data › Import or Home › Import data: CSV, TSV, TXT and spreadsheet (.xlsx) files.
- A preview shows the file. Choose the sheet, whether the first row holds titles, the X column, and how many replicates make one data set (guessed from the titles, such as "Sample 1, , Sample 2, ,").
- Semicolon files with decimal commas (1,5) are read correctly.

**Everything laid out**
- **Help › Roadmap** (also on the File page and Home): all 99 features (ready and planned), what each does, the Python library behind it and the release it arrives in. Search it or filter by release.
- Planned commands already sit in the ribbon, dimmed with an amber dot. Clicking one tells you what it will do and when.
- New ribbon tabs: **Layout** (layouts, journal figures, posters) and **Tools** (Python console, your own analyses, batch processing, slide and document export, Restart Engine).
- **Analyze…** opens a gallery of every analysis by family: statistics, regression and fitting, comparing groups, relationships, survival, signals and spectra, planning.
- **New Table** opens a gallery of every kind of data table; **Graph Type** a gallery of every kind of graph.

**Reliability**
- If the Python engine ever takes longer than a minute, it is restarted instead of freezing the app. Tools › Restart Engine does it by hand.

**What comes next**
- 0.2: statistics and regression: descriptive statistics, normality, outliers, linear and polynomial regression, nonlinear curve fitting with a model library, interpolation, results sheets with explanations.

## 0.1.0 — 2026-10-24

The first version of Datum Plot: the application, automatic updates, an XY data table and publication-quality graphs drawn by a built-in Python engine.

**Install and update**
- A Windows installer for your user account, with no administrator rights needed. It brings its own Python with numpy, SciPy and matplotlib, so there is nothing else to install.
- The Home page shows your version and checks GitHub for new releases. **Update now** downloads the new version, checks its SHA-256 checksum, installs it and restarts.
- An **Update available** badge appears in the title bar when a new version is out. Beta versions can be turned on in Options.

**Projects**
- A project holds an Info sheet, data tables and graphs, listed in the navigator next to the sidebar (Info, Data, Results, Graphs, Layouts).
- Save and open `.dplot` files (Ctrl+S, Ctrl+O). Double-clicking a `.dplot` file opens it. Recent projects are on the Home page.
- Undo and redo (Ctrl+Z, Ctrl+Y), up to 200 steps. A recovery copy is kept while you work, and Datum Plot asks before closing with unsaved changes.
- Samples on the Home page: a growth curve, a standard curve (entered as mean, SD and N) and a dose-response experiment on a log axis.

**XY data table**
- An X column, then data sets A, B, C… Each data set has replicate columns (Y1, Y2, …), or takes a mean with its SD or SEM and N.
- Titles and units for X and Y become the axis titles. Row titles for samples or animals.
- Works like a spreadsheet: select ranges with the mouse, Shift and Ctrl; copy and paste with spreadsheets (a first row of headings becomes the titles, and the table grows to fit); fill handle with series; Paste Special; bold, italic, colours and alignment.
- **Exclude** a value with Ctrl+E: it stays in the table, shown in blue and struck through, and graphs leave it out.
- Sum, Average and Count of the selected cells above the grid.

**Graphs**
- Every table comes with a graph; add more with New Graph.
- Means with error bars (SD, SEM, 95% confidence interval or range, above, below or both), or every replicate. Points can be joined by lines.
- Linear or logarithmic axes, automatic or fixed ranges, tick spacing, minor ticks and gridlines.
- Open axes with outward ticks or a framed box, Okabe-Ito colours that people with colour-blindness can tell apart, eight symbols, a legend, and the graph's size in millimetres with journal presets (single, 1.5 and double column).
- **Format Graph** opens beside the graph and every change shows at once. Double-click an axis, the legend or the data to open the right page.
- Hover over a point to see its mean, n, SD and SEM; elsewhere the crosshair shows the X and Y values.

**Export and print**
- Export as PNG or TIFF at 150 to 1200 dpi, or as SVG, PDF or EPS with the text kept as text (editable in drawing programs). Transparent backgrounds too.
- Copy a graph (Ctrl+C on the graph) and paste it into a document, a slide or an email.
- File › Print with a live preview: the graph at its real size or fitted to the page, a caption saying what the points show, headers and footers with your logo, page numbers and Info fields. Choose "Save as PDF" to make a PDF. Data tables and the Info sheet print too.

**Known limits in 0.1**
- No analyses yet: column statistics arrive in 0.1.1, t-tests, ANOVA and curve fitting in 0.2.0. The Analyze tab says what comes when.
- Only XY tables. Column, grouped, contingency and survival tables come later.
- No CSV or spreadsheet import yet: copy the cells in a spreadsheet and paste them into a table.
- No page layouts with several graphs yet (0.3).
- The installer is larger than Datum Plan's because it carries Python, numpy, SciPy and matplotlib. The first start after installing takes a few seconds longer while matplotlib reads the installed fonts.
