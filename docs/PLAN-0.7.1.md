# PLAN-0.7.1: second audit, and what to verify next

Status: **Part 1 done** (0.7.1, 0.7.2 released 2027-01-01). **Part 1 answered** (the user, 2027-01-01: "start part one 0.7.1, once complete continue 0.7.2": Part 1 as planned, without Q1's exception; Q2 yes). Q3–Q8 still open for the later parts. Written 2027-01-01 after 0.7.0; reordered the same day at the user's
request: finish the reference benchmarks first (NIST, then other published standards that help the modules and
researchers), and the audit fixes and further verification after that.

After 0.7.0 nothing was planned beyond the last NIST case. The user asked for an overall audit (anything to correct)
and for more benchmarks, reviews and verifications. Four independent reviews were run on 0.7.0 (the engine's numbers,
the Rust core and shell, the window, and tests/CI/releases); each finding below was reproduced by the reviewer and the
important ones checked again against the code.

## 1. Findings

### A. Engine: wrong or silently changed results (all reproduced)

| ID | Where | What | Effect |
|---|---|---|---|
| A1 | `analysis.py` `compare_lines` | Lines through the origin are compared with lines that have their own intercepts | "Slopes equal? P = 0.82" where the right test gives P = 0.0002; a meaningless intercepts row |
| A2 | `groups.py` two-way ANOVA | One cell with a single value turns the interaction off for the whole model; the note says "only one value per cell" | Interaction hidden (P = 0.012 in the example), main effects wrong |
| A3 | `groups.py` one-way ANOVA | Welch / Brown-Forsythe on Mean-SD-N data silently becomes ordinary ANOVA | P = 0.067 instead of Welch's 0.034 |
| A4 | `groups.py` post-hoc | Tukey / Dunnett on Mean-SD-N data are really Holm-Šidák, titled Tukey, with unadjusted CIs | A CI that excludes 0 next to P > 0.05 |
| A5 | `groups.py` repeated measures | The ANOVA uses complete subjects only; the comparisons and the Groups table use every value | Differences and means from different subjects |
| A6 | `more.py` ANCOVA | An empty data set crashes (IndexError) | "Something went wrong" |
| A7 | `repeated.py` two-way RM | An empty data set crashes (PatsyError) | "Something went wrong" |
| A8 | `analysis.py` | Weighted line's band assumes 1/Y² weights (true today, fragile); Holm CIs unadjusted (method choice; say so in the note) | Minor |

Checked and correct: t-tests with missing values, ordinary ANOVA and Tukey on raw data, Kruskal-Wallis and Dunn,
Mann-Whitney and Wilcoxon with ties and zeros, RM ε, two-way RM and split-plot sums of squares, regression with
replicates and exclusions, IC50 with zero dose, Grubbs, Spearman exact P, nested ANOVA; a fuzz run of every analysis
on awkward tables found no other crash.

### B. Window: data changed or lost (B1–B5 reproduced)

| ID | Where | What |
|---|---|---|
| B1 | `datatable.tsx` copy/cut/paste/fill | Copies the **shown** number (10 digits, or the chosen decimals), so moving data truncates it (0.123456789012345 → "0.12" with 2 decimals) |
| B2 | `ui.tsx` `Dialog.done` | OK can run twice while the first is still working: a double-click on Delete in Remove Data Sets deletes A, then B |
| B3 | `layout.tsx` | Backspace in the page-size box deletes the selected panel (Undo restores it) |
| B4 | `format.tsx` | The picked data sets carry over to the next graph: an edit goes to sets you did not pick |
| B5 | `datatable.tsx` Format Data Set | An empty Replicates box becomes 1 replicate and drops Y2…Yn |
| B6 | `api.ts` `num` | "As typed" shows 10 digits, and long numbers are cut with "…" |
| B7 | `main.tsx` | Discard on the recovery prompt keeps the old copy; the recovery interval is read once at start |
| B8 | `store.ts`, `datatable.tsx` | No ordering guard on project state (latent); the data grid has no screen-reader roles, the formula bar no label |

Checked and clean: no script injection (release notes escaped, engine pictures as images), listeners cleaned up,
shortcuts skipped in text boxes, edits go to the right table when switching, no leftover English in French.

### C. Shell and core: robustness (C1, C3 reproduced)

| ID | Where | What |
|---|---|---|
| C1 | `runtime.rs` `python()` | On first start both engines unpack the Python runtime into the same folder at once: "Could not set up the Python runtime", or an incomplete runtime that is never repaired (a reinstall deletes the new zip unread) |
| C2 | `main.rs` recovery | Two Datum Plot windows (two processes) share one recovery file: one window's save or clean exit deletes the other's safety copy |
| C3 | `doc.rs` `put` | A cell beyond the size limit (a 700 000 × 31 import, typing at row 900 000) panics; caught, but the user sees "Something went wrong" instead of "too large" |
| C4 | `py.rs`, `doc.rs` | Render/result caches keyed by the whole request (a large table: ~70 MB a key, 64 keys per engine); undo keeps ≥ 10 full copies |
| C5 | `py.rs` | One 60-second limit for every engine job: a long export, study, batch or Verify is killed and the Console loses its variables |
| C6 | `main.rs` | `autosave`, `apply`, `state` and the memory poll run on the window's thread: freezes on large projects |
| C7 | `crates/ole/src/win.rs` | A crafted embedded picture size overflows and aborts (Windows) |
| C8 | `update.rs`, `main.rs` | The download URL check is a text prefix (dot segments pass); should compare the parsed host and path |

Checked and sound: the AI Link (local only, off by default, 128-bit key, size limits), zip-slip, file open limits and
atomic saves, worker crash handling, no deadlocks, undo invariants; the updater checks SHA-256 over HTTPS before it runs.

### D. Tests, CI and releases

| ID | What |
|---|---|
| D1 | Installed apps keep the old Python runtime unless `py/runtime.txt` is bumped by hand (a security fix in a library may never arrive) |
| D2 | The installer is unsigned; the updater trusts a checksum file from the same release (a compromised release could push anything) |
| D3 | The release downloads "the newest" embeddable CPython 3.13 from python.org with no pinned version or hash |
| D4 | Only top-level Python packages are pinned; their dependencies resolve fresh, nothing is hash-checked |
| D5 | The release workflow does not itself wait for CI or run the full tests (today the release routine waits for green CI by hand) |
| D6 | The stripped runtime that ships is never unit-tested; no job installs the setup file and starts the app |
| D7 | Windows-only shell code is not linted; actions pinned by tag, not commit; no `permissions:` in ci.yml; no pinned Rust toolchain; the audit job never runs on a schedule |
| D8 | `test_catalogue` swallows errors for three analyses; three-way ANOVA, ANCOVA, bootstrap and agreement have no value checks |

Python line coverage is 95 % (570 tests).

## 2. Part 1: finish NIST (checked on NIST's site, 2027-01-01)

The NIST Statistical Reference Datasets (Standard Reference Database 140) have five groups. After 0.7.0:

| Group | Datasets | In Datum Plot |
|---|---|---|
| Univariate summary statistics | 9 | all 9 ✅ |
| One-way ANOVA | 11 | all 11 ✅ |
| Linear regression | 11 | all 11 ✅ |
| Nonlinear regression | 27 | 26 ✅; **Nelson** missing: log(Y) = b1 − b2·X1·exp(−b3·X2), a fit with **two X variables**, which the app cannot do yet |
| Markov chain Monte Carlo | 6 | **none**: the posterior of a mean and SD (flat prior on μ and log σ), certified posterior mean, SD and 2.5/50/97.5 % quantiles of μ and σ; the app has no Bayesian estimate of a mean yet |

Both gaps are new features that researchers can use on their own data, each checked by NIST:

| Release | Content |
|---|---|
| **0.7.1** | **Fits with several X variables**: Y (or a transform of Y) = f(X1, X2, …) with your equation, on a many-variables table (response surfaces, rate laws in temperature and concentration, dose and time); estimates, SEs, CIs, residuals; NIST Nelson from both starts on the Verification page (83 → 85 cases) |
| **0.7.2** | **Bayesian estimate of a mean and SD** (Analyze › Column statistics): posterior mean, SD and credible intervals of μ and σ with the standard noninformative prior (exact, no sampling needed), beside the usual CI; NIST's six MCMC cases on the Verification page, including the hard ones with 13 and 14 constant leading digits |

## 3. Part 2: the NIST/SEMATECH e-Handbook of Statistical Methods (same site, public)

NIST's handbook has worked case studies with published data and results for many of the app's modules. Each release
adds one group to Help › Verification (data shipped with the app, values as published) and fixes what it finds:

| Release | Handbook source | Modules checked |
|---|---|---|
| 0.7.3 | 1.3.5 quantitative techniques: t-tests, F and Bartlett and Levene tests, one- and two-factor ANOVA, chi-square, Kolmogorov-Smirnov, Anderson-Darling, Grubbs, runs test, autocorrelation | Compare groups, normality, outliers, equal variances |
| 0.7.4 | 1.4.2 EDA case studies (normal and uniform numbers, random walk, cryothermometry, beam deflections, filter transmittance, standard resistor, heat flow meter, ceramic strength) | Descriptive statistics, distribution fits, runs and autocorrelation, multi-factor ANOVA |
| 0.7.5 | 4.6 process modelling (load cell calibration, Alaska pipeline with weights; the ultrasonic block and copper data are NIST StRD Chwirut1 and Hahn1, already checked) | Calibration with a quadratic fit (its interval, new), power weights 1/X^k (new) |
| 0.7.6 | 5.6 DOE case studies (full and fractional factorial, response surface) | Factorial analysis, response surfaces |
| 0.7.7 | 6.6 process control (lithography, aerosol particle size) and 8 reliability (fatigue life: Weibull and lognormal), 7.2 tolerance intervals and percentiles | Control charts, capability, reliability/Weibull, tolerance intervals |

Part 2 done with 0.7.7 (2027-01-02). Not checkable from the handbook: the control-chart limits of 6.6.1 (pictures only), the Anderson-Darling, Kolmogorov-Smirnov and chi-square examples of 1.3.5 (unpublished random numbers); not yet compared: the lithography nested variance components (6.6.1.3, three nested levels), the percentile of 7.2.6.2 (the handbook's (N+1)p definition, Datum Plot uses R's type 7), Tietjen-Moore (1.3.5.17.2) and the chi-square test of one variance (1.3.5.8), which the app does not have.

## 4. Part 3: other standards that help the modules and researchers

| Release | Reference | What it gives users | Notes |
|---|---|---|---|
| 0.7.8 | **Distribution accuracy**: normal, t, F, chi-square, binomial and Poisson P values and quantiles far into the tails, against 50-digit arithmetic (mpmath) | Every P value and CI in the app is checked where software usually loses digits (P < 10⁻¹⁰, large df) | mpmath from the package index (allowed) |
| 0.7.9 | **Physical constants (CODATA 2022)** in column formulas and the calculator (c, h, k_B, N_A, R, F, e …, with units), from the copy that comes with SciPy | Standard values without typing them; the value and its uncertainty cited | Offline |
| 0.7.10 | **Classic published examples with book values**: enzyme kinetics (Michaelis-Menten on the puromycin data, Bates & Watts), agreement (Bland & Altman 1986), ROC AUC and its SE (Hanley & McNeil 1982), survival (Kaplan-Meier and log-rank on textbook data), dose-response ED50 | Each module shows it reproduces the published numbers | Values from the publications; R to cross-check (Q4) |
| 0.7.11 | **Awkward-data test set**: a classic published set of columns built to break statistics programs | Summaries and correlations that survive huge, tiny, constant and missing values | Small, published |
| later | **Measurement uncertainty (GUM)**: a tool that propagates uncertainties through a formula (by the GUM's first-order law and by Monte Carlo, JCGM 100/101), checked against the GUM's own worked examples | Uncertainty budgets for researchers and labs | New module; needs bipm.org allowed (Q6) |

## 5. Part 4: then the audit fixes and further verification

After Parts 1–3 (the user's order): the engine fixes A1–A7, the window fixes B1–B7, the shell fixes C1–C8, the release
pipeline D1–D8, then graph baselines, speed and memory benchmarks, fuzzing, a Windows install test, native-speaker
and screen-reader reviews and an outside review before 1.0.

## 6. Questions

**Q1 (order).** Parts 1 → 2 → 3, then Part 4, as asked. One exception recommended: the four engine results that are
wrong today (A1–A4: origin line comparison, two-way interaction, Welch and Tukey from entered means and SDs) are small
fixes; do them as **0.7.1** and shift Part 1 by one (Nelson 0.7.2, MCMC 0.7.3, …)? Recommended: yes, so no one keeps
getting those wrong numbers while the benchmarks are added.

**Q2 (new features).** Fits with several X variables (0.7.1) and a Bayesian estimate of a mean and SD (0.7.2) are new
analyses, needed to complete NIST. Agreed? Recommended: yes.

**Q3 (handbook data).** Ship the handbook case-study data with the app, as the NIST files are (public, small)?
Recommended: yes.

**Q4 (R).** Allow installing R here through the conda package channel (already allowed) to cross-check published
values? Nothing of R ships. Recommended: yes.

**Q5 (Verification page).** Show every new reference group on Help › Verification beside NIST? Recommended: yes.

**Q6 (uncertainty tool).** Plan the GUM uncertainty propagation tool (needs bipm.org allowed for its worked examples)?
Recommended: yes, after Part 3.

**Q7 (audit questions, for Part 4).** Signing (recommended: sign the checksum file with a free key now, a certificate
before 1.0); two windows (recommended: one recovery file per window); release gate (recommended: green CI on the
commit).

**Q8 (constants).** CODATA constants in formulas (0.7.9)? Recommended: yes.
