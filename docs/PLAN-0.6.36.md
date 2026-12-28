# Plan for 0.6.36–0.6.37: the tester's issues #145–#150

The six issues opened on 2026-12-27 against 0.6.34. Each was checked against the code before this plan.

## What each issue is

| Issue | Kind | Real? | What the code shows | Fixable |
|---|---|---|---|---|
| #147 "Engineering" and "π multiples" fall back to Automatic | bug | **Yes, confirmed** | The engine draws both formats (since 0.6.15), but the project model's check (`model.rs`, `normalize`) still lists only the six older formats, so every save resets `eng` and `pi` to Automatic. | Yes: a one-line fix, plus a test |
| #146 Data sets from other tables: wrong colour in the dialog, no Automatic | bug | **Yes, confirmed** | The graph colours them correctly (the scheme continues after the table's own data sets), but the dialog's colour box is given no automatic colour, so it shows near-black and offers no Automatic. | Yes |
| #145 Data sets from other tables: all the line and symbol settings | feature | **Yes** | They already store every setting the table's own data sets have, and the engine draws them all; the dialog shows only colour, symbol, size and line. | Yes: show them as rows of the main data sets table (with every column), marked as from another table |
| #148 The headline over the extra ribbon tabs is too wide | bug | **Yes, confirmed** | The tab group is a wrapping flex box, and such a box measures its natural width as everything on one line: the title plus all its tabs. So it is always wider than its tabs and grows with each tab. | Yes: tabs in their own row under the title |
| #149 Zoom with touchpad gestures | feature | **Partly** | Graphs and layouts already zoom on Ctrl+wheel, which is what a Windows precision touchpad's pinch sends. But each event zooms a full 10 %, so a pinch jumps or races, and the window's own page zoom may take the gesture first. This cannot be tried here (no Windows laptop). | Likely: zoom by the gesture's own amount, smoothly; the tester confirms on Windows |
| #150 Layout font size does not reach 3D graphs | bug + question | **Partly** | Measured: 3D graphs do follow it, but their text is drawn at 80–85 % of the size (at 16 pt: 2D numbers 16 pt, 3D numbers 12.8 pt), so they change less. Without "Same size for all graphs" the size is a minimum: a graph whose own size is larger keeps it, so a 3D graph may not change at all. | Yes, once Q1 is answered |

## Roadmap (small releases, as before)

| Release | Issues | Contents |
|---|---|---|
| **0.6.36** | #147, #146, #145, #148 | Engineering and π number formats kept; data sets from other tables as full rows of the Data Sets table (every column, the Automatic colour from the scheme); the ribbon tab group as wide as its tabs |
| **0.6.37** | #149, #150 | Smooth touchpad pinch zoom on graphs and layouts; the layout font size as Q1 decides |

Each release: the fix with tests (engine, model, window), the translations, the guide where the window changes, the
changelog and catalogue, the full checks, CI, the release, and a reply for each issue.

## Questions

**Q1 (#150).** What should the layout's **Font Size** do when "Same size for all graphs" is off?
- (a) Stay a minimum (posters and slides: no text smaller than it), and make 3D graphs honour it too: no 3D text below it. The menu says "at least" so it is clear.
- (b) Do nothing to the graphs (the tester's suggestion): only the default size of new text boxes on the layout.
*Recommended: (a). It keeps what layouts made for posters already rely on, and fixes the 3D case.*

**Q2.** This split (bugs first in 0.6.36; zoom and font size in 0.6.37), or everything in one release?
*Recommended: this split.*

**Q3 (#149).** It cannot be tried on a Windows touchpad here. Ship the smooth zoom and ask the tester to confirm?
*Recommended: yes; the reply asks them to try it.*

**Answered** (the user, 2026-12-28): as recommended (Q1 a, this split, the tester confirms the zoom); started with 0.6.36.

**Done** (2026-12-28): 0.6.36 and 0.6.37 released; #145–#150 answered (#149 waits on the tester's confirmation on a Windows touchpad).
