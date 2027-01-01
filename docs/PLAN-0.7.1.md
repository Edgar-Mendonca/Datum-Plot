# PLAN-0.7.1: second audit, and what to verify next

Status: **questions open** (Q1–Q6 below). Written 2027-01-01 after 0.7.0.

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

## 2. More verification and benchmarks (proposed)

1. **NIST Nelson** (the last NIST case): needs fits with two X variables.
2. **Reference results for the common tests** on the Verification page: t-tests, ANOVA (ordinary, Welch, repeated
   measures, two-way), post-hoc tests, nonparametric tests, chi-square and Fisher, correlation, survival (log-rank,
   Cox), logistic regression; published example datasets with their values computed once by R and stored with the
   source and R version (the way 0.4.27–0.4.36 checked against R, but shown to users and run in CI).
3. **Distribution accuracy**: P values and quantiles of the normal, t, F and chi-square far into the tails, checked
   against 50-digit arithmetic (mpmath), as statistical software reviews do.
4. **Awkward-data test set**: a classic published set of columns built to break statistics programs (huge and tiny
   values, constant columns, missing values): every summary and correlation on it.
5. **Graph baselines**: reference pictures of the main graph types; a change of more than a few pixels fails CI.
6. **Speed and memory benchmarks**: fixed large tables (100 000 and 1 000 000 rows), timed and measured in CI with
   limits, so a slowdown fails.
7. **Fuzzing the importers and .dplot files** (random and damaged files must give a message, never a crash).
8. **Windows install test in CI**: install the setup file silently, start the app, wait for the engine.
9. **People**: native speakers review the Chinese, Japanese, French and Spanish texts; a screen-reader check; an
   independent outside review again before 1.0.

## 3. Releases (small steps, in this order)

| Release | Content |
|---|---|
| **0.7.1** | Engine correctness: A1–A7 (A4 Tukey-Kramer and Dunnett from means and SDs, A3 Welch from means and SDs), each with a test against R or a hand value |
| **0.7.2** | Window data safety: B1–B7 |
| **0.7.3** | Shell robustness: C1–C8 |
| **0.7.4** | Release pipeline: D1, D3–D8 (runtime folder named by content, pinned CPython with its hash, a hashed lock file, release gated on CI and the full tests on the shipped runtime, Windows lint, pinned actions and toolchain, a weekly audit) |
| **0.7.5** | NIST Nelson (fits with two X variables) |
| **0.7.6–0.7.8** | Verification page phase 2: distribution accuracy (2.3), reference results for the common tests (2.2), the awkward-data set (2.4) |
| **0.8.x** | Graph baselines, speed and memory benchmarks, fuzzing, the Windows install test (2.5–2.8) |
| D2 | Signing: see Q2 |

## 4. Questions

**Q1.** This order: engine correctness first, then the window, the shell, the release pipeline, then new verification?
Recommended: yes (wrong numbers and lost data before everything else).

**Q2 (signing, D2).** (a) Sign the checksum file with a free key now (the public half built into the app, the secret in
the repository's GitHub secrets; the updater refuses an unsigned release), and buy a code-signing certificate for the
installer later; (b) buy the certificate now (a yearly cost; also removes the Windows "unknown publisher" warning);
(c) leave as is. Recommended: (a) now, (b) before 1.0.

**Q3 (two windows, C2).** (a) Each window keeps its own recovery file (simple); (b) make Datum Plot one process, a
second file opening as another window (larger change). Recommended: (a).

**Q4 (reference values, 2.2).** Computing R's values needs R in this environment; it can be installed from the conda
package channel, which the network already allows. Allow that? Recommended: yes (only to compute the stored values;
nothing of R ships).

**Q5 (Verification page phase 2).** Show the new reference checks (2.2–2.4) on the Verification page beside NIST, or
keep them as tests only? Recommended: on the page, in their own groups.

**Q6 (release gating, D5).** Releases are made from this development branch, not `main`; gate the release workflow on
the commit's CI being green (not on the branch name). Recommended: yes.
