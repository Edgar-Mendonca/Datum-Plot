# Plan for 0.6.40 onward: what the independent audit of 0.6.39 found, checked against the code

An independent review of 0.6.39 (by another AI agent, 2026-12-29) scored the app and listed defects and gaps. The
review itself stays private (it compares the app with other products by name); this plan keeps only what was checked
here against the code. Every "confirmed" item below was re-read in the source, not taken on trust.

## What the audit got right (checked here)

| ID | What | Checked here | Real severity | Fix size |
|---|---|---|---|---|
| DP-031 | FFT amplitude doubles the Nyquist bin | `signal.py`: `a = 2·|rfft|/N` for every bin, so with an even number of points the last bin (Nyquist) is twice its true size. Interior bins are right. | **High**: a wrong number in a result | One line and tests |
| DP-001 | Study replay passes a trimmed or empty study | `study.py replay`: a file listed in the manifest but missing is skipped; only result files present are compared; an empty manifest gives "0 checks agree" and ok. | **High**: replay exists to catch exactly this | Small |
| DP-003 | DSC enthalpy always labelled J/g | `thermal.py`: enthalpy = area ÷ rate assumes Y in W/g; with mW/g (a common unit) the number is 1000× too large but still labelled J/g. The window says "Y in W/g gives J/g", but nothing checks. | **High**: silently wrong units | Small: read the table's Y units |
| DP-005 | Mean/SD/N entry accepts a negative SD or a fractional N | `stats.from_summary`: SD −2 gives a negative SEM and CI; N 2.5 becomes 2; a missing SD becomes 0. | **Medium**: bad input gives nonsense instead of a message | Small |
| DP-011 | Results lose precision | Result tables hold text at about 5 significant digits (`g(v, 5)`): a mean of 10000002 shows as 1.0000e+07, and replay, export and the AI Link see only that text. | **Medium–high**: blocks exact checks against reference values | Larger: keep the full numbers beside the text |
| DP-032 | Contour lines on a surface ignore the grid density | `three.surface` (0.6.38) always draws a ~120 × 120 fine grid (14,400 cells) and ignores "every nth grid line"; one empty cell turns all contour lines off. | **Medium**: slow, and lines vanish with gaps | Small–medium |
| DP-006 | One value shows SD = SEM = CI = 0 | `stats.describe`: with N = 1 these are not zero but unknown. Error bars are 0 (invisible), which is fine; tables printing 0 suggest precision that isn't there. | **Low–medium** | Small, see Q2 |

## Where the audit overstates (checked here)

| Claim | What the code shows |
|---|---|
| DP-002 TGA mislabels raw mass as % (P0) | Only with the option `percent: false`, which the window never offers (it always normalises to the starting mass). Reachable through the AI Link only. A label fix, not P0. |
| DP-004 infinity in the fast summary path | Real in the engine, but a cell refuses infinity when typed (`doc.rs`) and JSON cannot carry it, so the app never sends one. A one-line hardening. |
| "544 tests, 5 failures, 245 errors" | The audit's environment lacked lmfit, statsmodels and h5py and had other library versions. With the pinned requirements every test passes here and in CI. |
| The 78.2 / 100 score | A reviewer's judgement on its own rubric, not a measurement. Useful as direction, not as a target. |
| Windows-only checks (touchpad #149, embedded graphs #47, OLE, high DPI) | True that they need a real Windows machine; they cannot be run in this cloud container. They need the user or the tester. |

## What the audit recommends that is worth doing

1. **Correctness first.** Fix every confirmed wrong number before adding features (agreed).
2. **Full-precision results.** Keep each result's numbers at full precision beside the shown text; export, replay and
   the AI Link use the numbers; replay compares numbers, not text (DP-011).
3. **A Verification page in the app (Help › Verification).** Reference cases with published certified values
   (the NIST Statistical Reference Datasets: 58 cases in univariate statistics, linear and nonlinear regression and
   ANOVA), run through the app's own analyses, compared at stated tolerances, with pass or fail per value and an
   exportable report; CI runs them before every release. Today two NIST cases (Misra1a, Gauss3) are in the tests,
   and nothing is shown to users. This was already on the roadmap as J4 (Validation report) for 1.0.

## #155: a colour map for each of several surfaces (J47)

Kept on the roadmap. How it would be built:
- **Plot page:** the series list of a surface from points gains a **Colour** choice per surface: one colour (as now) or a
  colour map (picked from the usual maps).
- **Engine (`special.trisurf_figure`, `three.trisurf`):** each surface coloured by its own map and its own Z range;
  surfaces in one colour keep the legend.
- **Colour bars:** one per mapped surface, stacked at the right (or along the bottom when the bar is horizontal), each
  titled with its surface's name; the graph's colour bar settings (length, numbers, ticks) apply to all of them.
- **Tests:** an engine test (two maps, two bars, the right ranges), a window test (picking a map for one surface).
- **Size:** one release.

## Proposed releases

| Release | Contents |
|---|---|
| **0.6.40** | Correct numbers: FFT Nyquist (DP-031); strict study replay (DP-001); DSC units from the table's Y units (DP-003); Mean/SD/N entry checked (DP-005); TGA labels and the infinity hardening (DP-002, DP-004) |
| **0.6.41** | Full-precision results kept beside the text; replay, export and the AI Link use them; N = 1 shown as "—" (DP-011, DP-006) |
| **0.6.42** | Surface contour lines that respect the grid density, a capped fine grid, and gaps handled locally (DP-032) |
| **0.6.43** | #155: a colour map and a colour bar for each surface (J47) |
| **0.7.0** | Help › Verification, phase 1: reference cases run through the real analyses with pass/fail against certified values, a report, and a CI gate (J4, moved forward) |
| 0.7.x | The remaining NIST cases (the data have to be fetched from NIST; see Q4) |
| later | #5, #47, #48 as before; Windows-only checks with the user or the tester |

## Questions

**Q1.** This order (correct numbers, then precision, then contour speed, then #155, then the Verification page)?
*Recommended: yes. Wrong numbers come first; #155 is wanted but not urgent.*

**Q2 (DP-006).** With one value, show SD, SEM and CI as "—" (unknown) instead of 0?
*Recommended: yes, in result tables and exports; graphs draw no error bar either way.*

**Q3 (DP-003).** How should DSC handle units?
- (a) Read the table's Y units: W/g and mW/g converted to J/g; W or mW (not per gram) give J, or J/g when a sample mass is entered; anything else gives the enthalpy in "Y unit × s" with a note.
- (b) Keep W/g and only warn.
*Recommended: (a).*

**Q4 (Verification page).** The NIST reference data have to be downloaded from NIST's website (itl.nist.gov), which this
environment's network does not allow yet. Allow that host when we reach 0.7.0, or ship only the cases whose data and
certified values are already at hand?
*Recommended: allow the host then; the data are U.S. government works, credited in the app.*

**Answered** (the user, 2026-12-30): as recommended (Q1 this order, Q2 "—", Q3 (a), Q4 allow itl.nist.gov at 0.7.0); started with 0.6.40.
