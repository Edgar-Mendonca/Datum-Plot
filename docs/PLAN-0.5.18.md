# PLAN 0.5.18: the tester's issues #100–#114 and a new colour picker

Written 2026-12-14, after 0.5.17. The tester opened fifteen issues against 0.5.12 (#100–#114); the user also researched
a better colour picker (a specification and a picture of a dark, compact picker with a pipette). This plan puts them
into small consecutive releases, one to four fixes each, the colour picker first. **Questions are at the end.**
Machine learning (B59) and HDF5/NetCDF import (A32), planned as 0.5.18 and 0.5.19, move after these.

## 1. The colour picker (#114, part of #108)

**Today.** Every colour box is the browser's own `<input type="color">` (12 places: Data Sets, custom legend entries,
notes, legend frame and background, gridlines…), and only the Data Sets swatches offer the scheme's colours. In the
app's window (WebView2 on Windows) that control's pipette does nothing (#114): the pipette belongs to a full browser,
not to an embedded view.

**The research.** The user's specification describes a React component (React Colorful, Lucide icons, the browser's
EyeDropper API). Datum Plot's window is SolidJS, not React, and that EyeDropper API is the same browser feature that
fails in #114. So the plan keeps the specification's design and requirements and builds them for this app:

- **One picker everywhere** (`ui/src/colour.tsx`, about 250 lines, no new library):
  - a saturation/value square, a hue bar and an opacity bar with a checkerboard (drawn on small canvases);
  - HEX (6 or 8 digits), R, G, B and opacity % fields kept in step, with Copy;
  - **the colour scheme's colours** (#108), a standard palette, **recent colours** (the last 12 used) and **saved
    colours** (+ Add), kept with your options, so they stay between sessions and projects;
  - **Automatic** (back to the scheme), where a colour can follow the scheme;
  - keyboard: arrows move the square and the bars, Enter applies, Esc cancels and leaves the colour as it was;
  - the family look: square controls, IBM Plex, light and dark themes.
- **A pipette that works anywhere on the screen** (#114): Datum Plot asks Windows for the colour under the mouse
  (Rust, a few Win32 calls: the cursor position and the screen pixel there), shows a magnified preview with the HEX
  while you move, takes the colour on a click and gives up on Esc or a right-click, keeping the opacity you had
  (as the specification asks). The browser's EyeDropper is used first where the system offers it.
- Every one of the 12 colour boxes uses it; the custom legend entries get the scheme's colours (#108).

## 2. The other issues, by release

| Release | Issues | What changes |
|---|---|---|
| **0.5.18** | #114, #108 (colours) | The new colour picker everywhere, with the screen pipette; scheme colours in the legend-entry builder. |
| **0.5.19** | #107, #108 (markers), #105 | Custom-entry previews show the chosen symbol; one rule for unfilled markers (a marker face colour in Data Sets, falling back to the line colour; Filled off = see-through) for data sets and custom entries alike; legends on a broken axis placed over the whole plot, not on its second part. |
| **0.5.20** | #100, #106 | A right Y axis keeps the axis breaks; notes on a broken axis drawn over the whole plot in data units (boxes and arrows on any part), no longer widening the gap; decimal coordinates accepted without a warning. |
| **0.5.21** | #110, #111, #101 | 3D axes: a **Z Axis** page (range, major tick spacing, minor ticks, title), major tick spacing on X and Y honoured in 3D; minor tick length from the Graph page; long wrapped titles and subtitles of 3D graphs stay inside their panel on a layout. |
| **0.5.22** | #113, #104 | Colour bar range (min and max, like the axes' Range), what happens beyond it (clip to the end colours, leave out, or own colours for over and under), triangle ends; the Z value at the cursor on heat maps and contour maps (3D graphs show no misleading X, Y readout). |
| **0.5.23** | #103, #112, #102, #109 | Ribbon tiles with three-line labels no longer hide their group's title; Format Graph's group titles level with their first row; each layout keeps its own zoom; layout texts get size, rotation and font. |
| 0.5.24 | (B59) | Machine learning, as planned. |
| 0.5.25 | (A32) | HDF5 and NetCDF import, as planned. |

Older issues stay open as before: #48 (.prism import), #47 (embedded graph in a presentation reopened as a stripe),
#5 (Linux and iOS).

## 3. Questions (answered 2026-12-14)

1. **Order.** The tester's issues (0.5.18–0.5.23) before machine learning and HDF5/NetCDF (then 0.5.24, 0.5.25)?
2. **Picker.** Build it in the app's own SolidJS (recommended: no React, no new library), or bring in a library?
3. **Pipette.** Screen-wide through Windows (recommended: works over other apps too, Windows only for now), or only
   inside Datum Plot's window?
4. **Saved colours.** With your options, shared by all projects (recommended), or saved in each project?
5. **#112.** Level the group titles in every dialog of the app (recommended: one look), or only in Format Graph?

**Answers (the user, 2026-12-14):** 1. the issues first (0.5.18–0.5.23; machine learning 0.5.24, HDF5/NetCDF 0.5.25);
2. the app's own SolidJS picker, no new library; 3. the pipette anywhere on the screen (Windows); 4. saved and recent
colours with your options. Question 5 was not asked: #112 is done for every dialog (one look), as recommended.
Catalogue: D70 (0.5.18), D71 (0.5.19), D72 (0.5.20), D73 (0.5.21), D74 (0.5.22), J17 (0.5.23).
