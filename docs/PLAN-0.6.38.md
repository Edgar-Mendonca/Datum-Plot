# Plan for 0.6.38–0.6.39: #149 again, and the tester's #151–#155

#149 came back: the 0.6.37 pinch zoom does nothing on the tester's laptop (Windows 11 26H2). Five new issues came on
2026-12-28. Each was checked against the code before this plan.

## What each issue is

| Issue | Kind | Real? | What the code shows | Fixable |
|---|---|---|---|---|
| #149 Zoom via touchpad (reopened) | feature | **Yes** | Tauri's webview (wry 0.57, `webview2/mod.rs`) switches WebView2's **pinch zoom off** together with its keyboard zoom (`SetIsPinchZoomEnabled(zoom_hotkeys_enabled)`, false by default). With pinch off, the touchpad gesture most likely never reaches the page, so 0.6.37's handler (which works for Ctrl+wheel) gets nothing. | Likely: turn WebView2's pinch back on for the window (a few lines of Windows-only Rust); the page already cancels the browser's own zoom and zooms the graph instead. It cannot be tried here: CI builds it on Windows, the tester confirms. |
| #151 A zoomed graph with Format Graph open cannot be scrolled to its left part | bug | **Yes, confirmed** | With Format Graph open, the graph page always keeps up to 680 px free on the right (`styles.css`, `.ov.dock`), wherever the dialog is. The page centres the graph with flexbox, and a centred graph wider than the page spills past the left edge, where no scroll bar reaches. | Yes: centre it in a way that never spills (it scrolls from its left edge when wider), and keep room only where the dialog really is |
| #152 Memory use in the status bar | feature | **Yes** | Nothing reports memory now. The window can read its own process's memory, and the Python engine can report its own. | Yes: "Memory: 310 MB (engine 240 MB)" in the status bar, every few seconds, the peak in its tooltip |
| #153 Install Update discards unsaved changes | bug | **Yes, confirmed** | Opening a project and quitting ask to save first (`confirmClose`); **Install Update** (`backstage.tsx`) starts the installer straight away, and the installer closes the app. | Yes: the same Save / Don't Save / Cancel question first |
| #154 Contour lines on a 3D surface show through it | bug | **Yes** (0.6.35's own trade-off) | matplotlib sorts a 3D graph by whole layers, not by line pieces, so lines drawn with the surface were hidden entirely; 0.6.35 drew them over it, which shows the parts behind it too. | Yes: draw the lines into the surface itself (each level marked on the surface's own cells, on a finer grid), so its own depth order hides them correctly. A new OpenGL engine (the tester's idea) is not needed for this. |
| #155 A colour map for each of several surfaces from points | feature | **Yes** | With several surfaces, each takes one colour and the colour map is off; one colour bar per surface would be new. The tester says it is not critical. | Yes, but larger (one colour bar per surface, a colour bar page). See Q2. |

## Roadmap

| Release | Issues | Contents |
|---|---|---|
| **0.6.38** | #153, #151, #154, #149 | Save before an update; the zoomed graph scrolls fully beside Format Graph and keeps room only where the dialog is; contour lines that the surface hides; WebView2's pinch turned on |
| **0.6.39** | #152 (and #155 if Q2 says so) | Memory use in the status bar |

Each release: tests (engine, core, window), translations, the guide where the window changes, the changelog and
catalogue, the full checks, CI, the release, and a reply for each issue.

## Questions

**Q1 (#154).** Contour lines that the surface hides (drawn into it, slightly stepped on a very coarse grid), or keep a
choice between those and the 0.6.35 lines always on top?
*Recommended: hidden lines only; they are what a contour on a surface means.*

**Q2 (#155).** A colour map per surface, with a colour bar for each, now (0.6.39), later, or not at all?
*Recommended: later (an idea in the catalogue); the reply says so. The tester calls it not critical.*

**Q3 (#152).** Memory in the status bar always, or only when switched on in Options?
*Recommended: always, small, at the right of the status bar.*

**Q4 (#149).** Ship the WebView2 change and ask the tester to try again?
*Recommended: yes.*

**Answered** (the user, 2026-12-29): as recommended (Q1 hidden lines only, Q2 later as J47, Q3 always, Q4 yes); started with 0.6.38.

**Done** (2026-12-29): 0.6.38 and 0.6.39 released; #151–#154 answered, #149 waits on the tester's touchpad, #155 noted for later (J47).
