# Plan 0.4.56 on: closing the gap with the full analysis packages (tools first)

Questions first; building starts after the answers.

**The user (2026-12-07):** the leading commercial graphing and analysis package has more features than we do; close the
gap. **Answers so far:** (1) for every field, not one; (2) **the tools first** (make the daily tools as deep as
theirs), new graph types after; (3) no tester has named a missing feature yet; (4) files: our own `.dplot`, CSV/TXT and
spreadsheets (.xlsx/.ods), nothing else (no other program's project files); (5) small consecutive releases.

**Small questions (2026-12-07): "go with your recommendations"**: fitting first; ~60 models plus your own; gadgets live while dragging; Peaks and Signal move to the Core (with 0.4.63); graph types after 0.4.71. **0.4.56 done (2026-12-07)**, **0.4.57 done (2026-12-07)** (the correlation matrix of the parameters was already in the fit report; the prediction band was offered but not drawn for curve fits, now fixed).

Public text never names that package (FAMILY §13); here it is "the reference package".

## 1. What we have, checked in the code

| Area | Datum Plot today | The reference package |
|---|---|---|
| Curve fitting | 15 built-in models, your own equation, starting values, fixed parameters, weight 1 or 1/Y², fit range, global fits with shared parameters, model comparison (F test, AICc), confidence bands | ~200 built-in functions in categories, parameter **limits** and linear constraints, weights from an **error column** (1/σ²), Poisson and others, **errors in X and Y**, **implicit** equations, a function builder |
| Peaks | find peaks above a baseline (none, minimum, line, iterative polynomial), widths and areas, one shape for all (Gaussian, Lorentzian, Voigt) | a peak wizard: **many baseline methods**, anchor points you drag, baseline subtraction; peak finding by local maximum, window, 1st and 2nd derivative, residual; **each peak its own shape** (dozens), fix, share and limit parameters; overlapping peaks; saved settings reused in batch |
| Tools on the graph | region tools (statistics and area of a region), the digitizer | **gadgets**: a region of interest you move and resize, with live statistics, integration, quick fit, quick peaks, FFT, baseline |
| Signal | FFT, low/high/band-pass filters, resampling, smoothing, derivative, integral, wavelets, spectrogram | also Hilbert transform and **envelope**, correlation, convolution and deconvolution, **power spectral density**, signal-to-noise ratio, **rise and fall time**, decimation, percentile and adjacent-average filters |
| Worksheet | tables of several kinds, column formulas, transforms (normalise, baseline, ...), sort, find, exclude, data checks, paste transposed, import several files | **stack and unstack** (wide ↔ long), split by a group, **reduce rows** (every n, average of n, by X bins), remove duplicates, fill gaps, **row and column statistics**, **pivot tables**, **join tables** by a key, a data filter (slicer) |
| Matrix (3D data) | matrix tables, surfaces, contours, surfaces from scattered points (triangles) | **gridding** scattered XYZ to a matrix (several methods), transpose, flip, rotate, expand, shrink, crop, **profiles** along a line |
| Statistics | broad (see PLAN-0.5 validation): tests, ANOVAs, mixed models, regression, PCA, clusters, survival, ROC, power, Bayesian | also **distribution fitting** with probability plots and goodness-of-fit tests, **partial correlation**, **MANOVA**, **discriminant analysis**, **factor analysis**, **stepwise regression** |
| Graph types | about 60 kinds, 2D and 3D | also marginal histograms and box plots, scatter matrix, ridgeline, 2D density, parallel coordinates, heat map with a dendrogram, wind rose, more Y axes (Y3, Y4 …) and linked axes |

**Testers first (2026-12-08):** a tester's list came in; the user chose to ship it first as 0.4.58–0.4.61 (D52–D55),
so the releases below moved up by four (0.4.62–0.4.71); a tester's fix (#77) went first as 0.4.63, so 0.4.63–0.4.71 moved up by one more (0.4.64–0.4.72). A second tester's seven issues (#78–#84) go first as 0.4.72–0.4.74 (2026-12-11, the user), so Statistics II is 0.4.75. Rasterized layers stay off unless the user turns them on, and
an imported .mplstyle file wins over every other setting (the user's answers).

## 2. The releases (tools first; one to four features each)

| Release | Contents | ID |
|---|---|---|
| **0.4.56** | Fitting I: parameter **limits** (min, max); weights from an **SD/error column** (1/σ²) and Poisson (1/Y); **prediction bands** and the parameter correlation matrix in the fit report | B44 |
| **0.4.57** | Fitting II: the **model library to ~60** functions in categories (exponential, growth and sigmoidal, peaks, power and rational, waveforms, kinetics, pharmacology, baselines), a picker with each formula and a small picture, your own functions saved for reuse | B45 |
| **0.4.62** | Fitting III: **errors in X and Y** (orthogonal distance regression) and **implicit** equations f(X, Y) = 0 (circles, ellipses) | B46 |
| **0.4.64** | Peaks I: **baselines**: asymmetric least squares, rolling ball, anchor points found automatically and **dragged on the graph**; subtract into a new table | B47 |
| **0.4.65** | Peaks II: **multi-peak fitting**, each peak its own shape (Gaussian, Lorentzian, Voigt, pseudo-Voigt, exponentially modified Gaussian, Pearson VII, log-normal, asymmetric), fix, share and limit, peak finding by derivatives, overlapping peaks, the sum curve and each peak drawn, a report (centre, FWHM, height, area, % area) | B48 |
| **0.4.66** | **Graph gadgets**: a region you move and resize on the graph, with a live panel: Statistics, Integrate, Quick Fit (any model), Quick Peaks, FFT; **Keep** turns it into a linked analysis | E12 |
| **0.4.67** | Signal: Hilbert transform and **envelope**, correlation, convolution, deconvolution, **power spectral density**, signal-to-noise, **rise and fall time**, decimation, median/percentile and adjacent-average filters, LOWESS | B49 |
| **0.4.68** | Worksheet I: **stack and unstack** (wide ↔ long), split by a group, **reduce rows**, remove duplicates, fill gaps by interpolation | A28 |
| **0.4.69** | Worksheet II: **row and column statistics** into a new table, **pivot tables**, **join tables** by a key column, a filter by conditions | A29 |
| **0.4.70** | Matrix tools: **gridding** scattered XYZ (linear, cubic, radial basis), transpose, flip, rotate, expand, shrink, crop, **profiles** along a line | A30 |
| **0.4.71** | Statistics I: **distribution fitting** (normal, log-normal, Weibull, gamma, exponential, …) with probability and Q–Q plots and Kolmogorov–Smirnov and Anderson–Darling tests; **partial correlation** | B50 |
| **0.4.75** | Statistics II: **MANOVA**, **discriminant analysis**, **factor analysis**, **stepwise regression** | B51 |
| later | Graph types (answer 2: after the tools): marginal plots, scatter matrix, ridgeline, 2D density, parallel coordinates, heat map with dendrogram, wind rose, Y3/Y4 axes, linked axes | D50, D51 |

Every new analysis is checked against R or NIST as in PLAN-0.5 (values only in the scratch area), gets a sample, a ?
card, a guide paragraph in three languages and UI tests.

**Left out (answer 4):** opening other programs' project files and other file formats; data come in as CSV/TXT or a
spreadsheet.

## 3. Questions (small; the recommendation first)

1. **Order:** fitting first (the peak tools are built on it), as above (recommended), or peaks first?
2. **Model library:** ~60 common functions plus your own saved ones (recommended), or aim for all ~200?
3. **Gadgets:** results update live while you drag the region (recommended), or when you let go?
4. **Where the new tools sit:** fitting, gadgets, worksheet, matrix and statistics in the Core (Analyze and Data tabs);
   peaks and signal move from Engineering to the **Core** too, as every field uses them (recommended), or stay in the
   Engineering module?
5. **Graph types:** after 0.4.72 as planned (recommended), or slip one graph release in between (e.g. marginal plots and
   scatter matrix after 0.4.65)?
