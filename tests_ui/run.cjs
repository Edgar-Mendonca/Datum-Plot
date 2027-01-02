// UI tests: the built window (ui/dist) in Chromium, with the engine's real output for a sample
// project (cargo run -p datum-core --example dump > tests_ui/fixture.json) and a real graph from the
// Python engine, behind a mocked Tauri bridge. Run: npm run test:ui
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs"), http = require("http"), path = require("path");
const root = path.join(__dirname, "../ui/dist"), fix = JSON.parse(fs.readFileSync(path.join(__dirname, "fixture.json")));
const P = fix.state.project;
// The graph as the Python engine draws it (numpy, scipy, matplotlib must be installed).
const py = `import json,sys; sys.path.insert(0, sys.argv[1]); from datum import graph; p = json.load(open(sys.argv[2]))["state"]["project"]; print(json.dumps(graph.render(p["tables"][0], p["graphs"][0]["settings"])))`;
const render = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", py, path.join(__dirname, "../py"), path.join(__dirname, "fixture.json")], { maxBuffer: 1 << 26 }).toString());
// 0.4.19 (#65): one single value drawn on its own (made up, away from the means), to hover.
render.dots = [[0, render.points.find(Boolean)[1], (render.ylim[0] + render.ylim[1]) * 0.5, 1, 2]];
// 0.4.64 (B47): one baseline anchor of analysis 99 (made up), away from the points, to drag.
render.handles = [[99, 0, render.xlim[0] + (render.xlim[1] - render.xlim[0]) * 0.55, render.ylim[0] + (render.ylim[1] - render.ylim[0]) * 0.92]];
// A real linear regression of the sample's first data set, for the results sheet.
const pyr = `import json,sys; sys.path.insert(0, sys.argv[1]); from datum import analysis; p = json.load(open(sys.argv[2]))["state"]["project"]; print(json.dumps({"result": analysis.run("linear", p["tables"][0], [], {"xmax": 10}), "models": analysis.model_list()}))`;
const lin = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", pyr, path.join(__dirname, "../py"), path.join(__dirname, "fixture.json")], { maxBuffer: 1 << 26 }).toString());
// 0.6.4 (#120): the page the engine draws for the fixture's layout (Figure 1: the first graph), with its linked-cursor data
const pyp = `import json,sys; sys.path.insert(0, sys.argv[1]); from datum import graph; p = json.load(open(sys.argv[2]))["state"]["project"]; t = {x["id"]: x for x in p["tables"]}; g = p["graphs"][0]
print(json.dumps(graph.page({"width": 174, "height": 70, "letters": "A", "items": [{"kind": "graph", "graph": g["id"], "x": 0, "y": 0, "w": 85, "h": 70}]}, {str(g["id"]): {"table": t[g["table"]], "graph": g["settings"], "overlays": []}})))`;
const page0 = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", pyp, path.join(__dirname, "../py"), path.join(__dirname, "fixture.json")], { maxBuffer: 1 << 26 }).toString());
// 0.4.51 (D48): a real 3D viewer mesh from the engine (a matrix surface), for the 3D View.
const pym = `import json,sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1] + "/tests"); from datum import viewer; from test_surface import matrix; print(json.dumps(viewer.mesh(matrix(lambda x, y: x * y), {"column": "surface"})))`;
const mesh3d = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", pym, path.join(__dirname, "../py")], { maxBuffer: 1 << 26 }).toString());
const types = { ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".woff": "font/woff", ".html": "text/html" };
const srv = http.createServer((q, r) => {
  const f = path.join(root, q.url === "/" ? "index.html" : decodeURIComponent(q.url.split("?")[0]));
  fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { "content-type": types[path.extname(f)] ?? "application/octet-stream" }); r.end(b); });
});
let failed = 0;
const check = (name, ok, info = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : "  " + info}`); if (!ok) failed++; };
// FAMILY §13: the window never names another company's product. The built bundle keeps every string the window can
// show (comments are gone), so a name anywhere in it is a name a user could read.
const BRANDS = /Prism|GraphPad|OriginPro|OriginLab|\bOrigin\b|Excel|PowerPoint|\bWord\b|Microsoft|MS Office|\bOffice\b|SigmaPlot|Tableau|Illustrator|SPSS|Minitab|\bJMP\b|MATLAB|KaleidaGraph|Primavera|MS Project/g;
{
  const files = fs.readdirSync(path.join(root, "assets")).filter(f => f.endsWith(".js")).map(f => path.join(root, "assets", f)).concat(path.join(root, "index.html"));
  // 0.6.0: in the French catalogue "Tableau" is the word for a table, not the product
  const named = files.flatMap(f => [...fs.readFileSync(f, "utf8").matchAll(BRANDS)].map(m => m[0]).filter(m => !(m === "Tableau" && /^fr-/.test(path.basename(f)))));
  check("no text in the window names another company's product", named.length === 0, [...new Set(named)].join(", "));
}

// 0.5.3 (A31): templates and batch find data sets by name (ui/src/match.ts, compiled here with TypeScript)
{
  const ts = require("typescript"), m = { exports: {} };
  new Function("module", "exports", "require", ts.transpileModule(fs.readFileSync(path.join(__dirname, "../ui/src/match.ts"), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText)(m, m.exports, require);
  const { matchSets } = m.exports, tb = (...names) => ({ sets: names.map(n => ({ title: n })) });
  const src = tb("Control", "Drug (mg)", "Placebo");
  const moved = matchSets(src, tb("placebo", "drug (g)", "CONTROL"), [0, 1]);
  check("templates find data sets by name, whatever their order, case or units (0.5.3)", moved.ok && moved.sets.join() === "2,1" && moved.note.includes("A→C") && moved.note.includes("mg here, g there"), JSON.stringify(moved));
  const lost = matchSets(src, tb("Control", "Vehicle"), [0, 1]), twice = matchSets(src, tb("Control", "Control", "Drug"), [0]);
  check("…and skip a table that lacks one or has it twice, saying why", !lost.ok && lost.note.includes("no data set called “Drug (mg)”") && !twice.ok && twice.note.includes("two data sets called “Control”"), JSON.stringify([lost, twice]));
  const plain = matchSets(tb("", ""), tb("", "", ""), [1]), every = matchSets(src, tb("x"), []);
  check("…untitled data sets go by place, and “all data sets” stays all", plain.ok && plain.sets.join() === "1" && plain.how === "places" && every.ok && every.sets.length === 0, JSON.stringify([plain, every]));
}

(async () => {
  await new Promise(ok => srv.listen(0, ok));
  const url = `http://localhost:${srv.address().port}/`;
  const b = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  p.on("pageerror", e => errors.push(e.message));
  await p.addInitScript(([f, rd, ln]) => {
    f.state.undo = true; f.state.undo_steps = ["Typing", "Format graph"];  // 0.4.54 (I10): named undo steps
    f.state.project.analyses = [{ id: 99, table: f.state.project.tables[0].id, name: "Growth fit", kind: "linear", sets: [], options: { xmax: 10 } }];
    f.state.project.layouts = [{ id: 98, name: "Figure 1", width: 174, height: 70, letters: "A", letterSize: 10, font: "Arial", fontSize: 8,
      items: [{ kind: "graph", graph: f.state.project.graphs[0].id, x: 0, y: 0, w: 85, h: 70, text: "", size: 0, bold: false }, { kind: "text", graph: 0, x: 90, y: 60, w: 80, h: 8, text: "Caption", size: 0, bold: false }] }];
    f.state.project.ui = { ...(f.state.project.ui ?? {}), nav: { folder: { "98": "Figures" }, color: {} } };  // 0.4.8 (#44): a folder to colour
    f.state.project.graphs.push({ ...f.state.project.graphs[0], id: 97, name: "Growth copy" });  // 0.3.14: Format Graph follows the graph shown
    const opts = { theme: "light", modulesAsked: true, autosave: 0, beta: false, openLast: false, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, style: "prism", dpi: 300, paper: "A4", landscape: false, company: "", logo: "", styles: { "Black bars": { palette: "okabe", setLook: { errColor: "#000000", markerAlpha: 0.35 } } } };
    const m = { state: f.state, options: opts, startup_file: null, recovery: null, check_update: null, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd, workflow: { ...f.state, plan: [], summary: "1 of 2 specimens used, in 1 lot; 1 skipped (see why below).", columns: ["Specimen", "Lot", "Young's modulus (GPa)"], rows: [["Lot A_1", "Lot A", "200"]], status: [["Lot A_1", "Lot A", "used", "stress–strain"], ["odd", "odd", "skipped", "two columns could be the strain: “Strain”, “Strain rate”"]] }, export_study: "C:/data/p study.zip", verify: { summary: "1 of 2 reference cases agree with their certified values. 1 more did not reach the answer from NIST's starting values and said so: no wrong answer was given silently.", text: "Datum Plot test — verification\nPASS Norris\n", passed: 1, total: 2, cases: [{ group: "Linear regression", name: "Norris", level: "Lower", what: "Linear regression (straight line)", error: "", pass: true, flagged: false, digits: 12.4, note: "", status: "", values: [{ label: "B1", certified: "1.00211681802045", got: 1.002116818020454, digits: 14.1, need: 6, pass: true }] }, { group: "Nonlinear regression", name: "BoxBOD (start 1)", level: "Higher", what: "Nonlinear fit from start 1: Y = b1*(1-exp(-b2*X))", error: "", pass: false, flagged: true, digits: 0, note: "", status: "Did not converge: the values are not a best fit", values: [{ label: "b1", certified: "2.1380940889E+02", got: 172.5, digits: 0.7, need: 5, pass: false }] }] }, replay_study: { agrees: false, summary: "1 of 3 checks do not agree.", made: "2026-12-13T10:00:00+00:00", app: "0.5.2", checks: [[true, "table “Growth”: the data are the same (5 rows)"], [null, "numpy 2.5.4 when made, 2.5.5 now"], [false, "Line B: 1 of 9 values differ: Slope Best-fit value: 10 → 12.5"]] }, console: { out: "42", figures: [], tables: [], error: false, state: f.state }, result: ln.result, models: { models: ln.models }, engine: { versions: { python: "3", numpy: "2" }, error: null }, new_project: f.state, new_design: f.state,
      region: { x0: 1, x1: 2, columns: ["Data set", "Points", "Area"], rows: [["Control", "5", "12.5"]], curves: [], marks: [] },  // 0.4.66: the region tool
      pick_picture: { name: "scan", data: "data:image/svg+xml," + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'><rect width='400' height='300' fill='white'/></svg>") },
      import_file: { name: "tensile", sheets: [{ name: "tensile", rows: [["Strain", "Sample 1", "", "Sample 2", ""], ["0", "0", "0.2", "0", "0.1"], ["0.002", "140", "138", "150", "148"]] }] } };
    // 0.4.44: the AI Link (off until switched on)
    m.ai_info = { on: false, exe: "C:\\Apps\\Datum Plot\\datum-plot.exe", claude_config: null, claude_set: false, snippet: "{}" };
    m.ai_link = { ...m.ai_info, on: true };
    m.ai_add_to_claude = { file: "C:\\Users\\me\\Downloads\\Datum Plot.mcpb", opened: false };
    m.pick_screen_colour = "#12A4B8";  // 0.5.18 (D70): the screen pipette's answer
    window.__calls = [];
    window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); if (c in m) return m[c]; if (c === "apply" || c === "history" || (c === "new_table" && window.__newTableReturns)) return f.state; return null; } }, event: { listen: async (e, fn) => { (window.__ev ??= {})[e] = fn; return () => {}; } } };
  }, [fix, render, lin]);
  const calls = (c) => p.evaluate(c => window.__calls.filter(x => x[0] === c).map(x => x[1]), c);
  const ops = async () => (await calls("apply")).map(a => a.op);
  const reset = () => p.evaluate(() => { window.__calls = []; });
  // 0.3.17: a ribbon command may sit in a folded group (narrow windows, or wider fonts on the test machine): open the
  // group first, as a user would.
  const click0 = p.click.bind(p);
  p.click = async (sel, o) => {
    if (typeof sel === "string" && sel.startsWith(".ribbon ") && !sel.includes("gfold")) {
      await p.waitForTimeout(60);  // the ribbon re-fits shortly after a tab change
      const el = await p.$(sel);
      if (el && !(await el.isVisible())) { await el.evaluate(e => { const g = e.closest(".grp"); if (g && !g.classList.contains("open")) g.querySelector(".gfold")?.click(); }); await p.waitForTimeout(150); }
    }
    return click0(sel, o);
  };
  await p.goto(url);
  await p.waitForTimeout(700);

  // 1. Home: the samples from the engine, and the updates card.
  // 0.4.53 (I9): Home as in the other Datum apps: New (seven starts), Examples (every sample with its picture, under
  // its heading, with chips by field), Recent; the guide and the roadmap in the side bar.
  const newTiles = await p.$$eval(".home > div > .tiles:first-of-type .tile b", bs => bs.map(b => b.textContent));
  check("Home › New: empty, XY table, XY table and graph, column, grouped, matrix and import", newTiles.length === 7 && newTiles[4] === "Grouped table", JSON.stringify(newTiles));
  await reset();
  await p.click('.home .tile:has-text("Empty project")'); await p.waitForTimeout(300);
  check("Empty project starts a project with nothing in it", JSON.stringify(await calls("new_project")) === JSON.stringify([{ template: "empty" }]), JSON.stringify(await calls("new_project")));
  await reset(); await p.click("button.file"); await p.waitForTimeout(300);
  await p.click('.home .tile:has(b:text-is("XY table"))'); await p.waitForTimeout(300);
  check("XY table starts a project without a graph", JSON.stringify(await calls("new_project")) === JSON.stringify([{ template: "table" }]), JSON.stringify(await calls("new_project")));
  await reset(); await p.click("button.file"); await p.waitForTimeout(300);
  await p.click('.home .tile:has(b:text-is("Matrix (3D) table"))'); await p.waitForTimeout(300);
  check("Matrix (3D) table starts a matrix", JSON.stringify(await calls("new_project")) === JSON.stringify([{ template: "matrix" }]), JSON.stringify(await calls("new_project")));
  await p.click("button.file"); await p.waitForTimeout(300);
  const sheads = await p.$$eval(".examples h3", hs => hs.map(h => h.textContent));
  check("Examples lists every sample under its heading", sheads.length === 7 && sheads[0] === "Curves and regression" && sheads[6] === "3D graphs" && (await p.$$(".examples .tile")).length === 34, JSON.stringify(sheads));
  check("…each with the engine's picture of its graph", await p.$eval(".examples .tile img.spic", i => i.getAttribute("src") === "samples/growth.png"));
  await p.click('.chips button:text-is("3D")'); await p.waitForTimeout(150);
  check("…and the 3D chip shows the 3D examples only", (await p.$$(".examples .tile")).length === 8 && (await p.$$eval(".examples h3", hs => hs.map(h => h.textContent))).join() === "3D graphs");
  await p.click('.chips button:text-is("All")'); await p.waitForTimeout(150);
  check("the side bar has the user guide and the roadmap", (await p.textContent(".bs aside")).includes("User guide") && (await p.textContent(".bs aside")).includes("Roadmap"));
  check("updates card names the app", (await p.textContent(".card .brand")).includes("Datum Plot"));
  await p.click(".examples .tile >> nth=0");
  await p.waitForTimeout(600);
  check("a sample opens on its graph", !!(await p.$(".gpaper img.gimg")) && !(await p.$(".bs")));
  check("the graph image is the engine's SVG at its size", await p.evaluate(() => { const i = document.querySelector(".gpaper .gimg"); return i.src.startsWith("data:image/svg+xml") && i.width > 200; }));

  // 2. Double-click on the X axis opens Format Graph on the X Axis page; changes apply at once.
  const plot = await p.evaluate(() => { const r = document.querySelector(".gpaper").getBoundingClientRect(); return [r.left, r.top]; });
  const k = 1.5 * 96 / 72, [x0, , x1, y1] = render.plot;
  // 0.4.83 (#96): drag the legend to place it (its Custom place, in % of the plot)
  {
    const L = render.legends[0], cx = plot[0] + (L.box[0] + L.box[2]) / 2 * k, cy = plot[1] + (L.box[1] + L.box[3]) / 2 * k;
    await reset();
    await p.mouse.move(cx, cy); await p.mouse.down(); await p.mouse.move(cx + 60, cy + 45, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(200);
    const dl = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.legend;
    const ex = Math.round(((L.box[0] + 60 / k - L.ref[0]) / (L.ref[2] - L.ref[0])) * 1000) / 10;
    check("dragging the legend gives it a Custom place where it was dropped (0.4.83)", dl?.loc === "custom" && Math.abs(dl.x - ex) < 0.6 && dl.y > 0, JSON.stringify([dl?.loc, dl?.x, dl?.y, ex]));
  }
  await p.mouse.dblclick(plot[0] + (x0 + x1) / 2 * k, plot[1] + (y1 + 12) * k);
  await p.waitForTimeout(300);
  check("double-click on the X axis opens Format Graph › X Axis", (await p.textContent(".dlg .dtabs button.on").catch(() => "")).includes("X Axis"));
  await reset();
  await p.selectOption(".dlg .fmtpage select", "log");
  await p.waitForTimeout(200);
  const gs = (await ops()).find(o => o.GraphSet);
  check("choosing a log scale sends the graph's settings", gs && gs.GraphSet.settings.x.scale === "log" && gs.GraphSet.graph === P.graphs[0].id, JSON.stringify(gs));
  await p.click('.dlg .dtabs button:has-text("Y Axis")');
  await p.waitForTimeout(100);
  check("Format Graph › Y Axis offers an axis break", ((await p.textContent(".dlg .fmtpage")) || "").includes("Axis break"));
  // 0.6.10 (#124): labels divided by a factor (in the title unless unticked), engineering and π formats, decimals
  {
    await reset();
    await p.fill(".dlg .tickfac input[list]", "1e3"); await p.press(".dlg .tickfac input[list]", "Tab"); await p.waitForTimeout(150);
    await p.fill('.dlg .tickfac input[type=number]', "2"); await p.press(".dlg .tickfac input[type=number]", "Tab"); await p.waitForTimeout(150);
    const ys = (await ops()).filter(o => o.GraphSet).map(o => o.GraphSet.settings.y);
    const opts = await p.$$eval(".dlg .fmtpage select option", os => os.map(o => o.value));
    check("Format Graph › Y Axis › Labels: divided by a factor, decimals, and the engineering and π formats (0.6.10, #124)", ys.some(y => y.factor === "1e3") && ys.some(y => y.decimals === 2) && opts.includes("eng") && opts.includes("pi"), JSON.stringify([ys.map(y => [y.factor, y.decimals]), opts.length]));
  }
  // 0.4.18 (#64): Enter in Format Graph confirms the value and keeps the window open.
  await reset();
  await p.fill(".dlg .fmtpage input[type=number] >> nth=0", "7"); await p.keyboard.press("Enter"); await p.waitForTimeout(250);
  check("Enter in Format Graph applies the value and keeps the window open", (await p.$$(".dlg")).length === 1 && !!(await ops()).find(o => o.GraphSet), JSON.stringify(await ops()));
  // 0.4.37 (#74): a legend for a single data set too, when asked (off by default)
  {
    const page = await p.$$eval(".dlg .dtabs button", bs => bs.map(b => b.textContent.trim()).find(t => /^Legend/.test(t)) || "");  // 0.4.81: the legend has its own page
    if (page) { await p.click(`.dlg .dtabs button:has-text("${page}")`); await p.waitForTimeout(100); }
    // 0.6.18 (#144): the legend's text size on the Legend page
    await reset();
    await p.fill(".dlg .legsize input", "7"); await p.press(".dlg .legsize input", "Tab"); await p.waitForTimeout(150);
    check("Format Graph › Legend has the legend's text size (0.6.18, #144)", (await ops()).some(o => o.GraphSet?.settings?.legendSize === 7), JSON.stringify((await ops()).map(o => o.GraphSet?.settings?.legendSize)));
    const box = '.dlg .fmtpage label:has-text("Show with one data set") input';
    const found = !!(await p.$(box));
    check("Format Graph offers a legend with one data set, off by default", found && !(await p.$eval(box, b => b.checked)), page);
    if (found) {
      await reset(); await p.click(box); await p.waitForTimeout(250);
      const op = (await ops()).find(o => o.GraphSet);
      check("…and ticking it switches it on", JSON.stringify(op || {}).includes('"single":true'), JSON.stringify(op || {}).slice(0, 200));
    }
    // 0.4.81 (#96): the Legend page: title, columns, frame, the Custom place and the entries
    await reset();
    await p.fill(".dlg .legtitle", "Runs"); await p.press(".dlg .legtitle", "Tab"); await p.waitForTimeout(150);
    const lt = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.legend;
    await reset();
    await p.click('.dlg .legframe label:has-text("Frame") input'); await p.waitForTimeout(150);
    const lf = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.legend;
    const lopts = await p.$$eval(".dlg .legendpage select >> nth=0", ss => [...ss[0].options].map(o => o.value)).catch(() => []);
    const ltxt = (await p.textContent(".dlg")) || "";
    check("Format Graph › Legend sets its title, frame and place, and lists its entries (0.4.81)", lt?.title === "Runs" && lf?.frame === true && lopts.includes("custom") && (ltxt.includes("Entry as drawn") || ltxt.includes("entries appear here")), JSON.stringify([lt?.title, lf?.frame, lopts]));
    // 0.4.82 (#96): your own entry from the builder
    await reset();
    await p.click(".dlg .addentry"); await p.waitForTimeout(150);
    await p.selectOption(".dlg .entryform select >> nth=0", "box"); await p.fill(".dlg .entrytext", "Range"); await p.waitForTimeout(100);
    const pv = !!(await p.$(".dlg .entryform svg.entrypv rect"));
    // 0.5.19 (#107): a symbol entry's preview shows the chosen symbol (a star: ten corners), not a circle
    await p.selectOption(".dlg .entryform select >> nth=0", "symbol"); await p.waitForTimeout(80);
    await p.selectOption('.dlg .entryform select:has(option[value="star"])', "star"); await p.waitForTimeout(80);
    const star = await p.$eval(".dlg .entryform svg.entrypv polygon", el => el.getAttribute("points").trim().split(/\s+/).length).catch(() => 0);
    check("a legend entry's preview shows the symbol chosen (a star), not always a circle (0.5.19)", star === 10, String(star));
    // 0.6.3 (#108): a filled symbol entry has a Symbol fill of its own, as data sets do
    check("…and a filled symbol entry offers its own symbol fill (0.6.3)", !!(await p.$(".dlg .entryform .symfill button")));
    await p.selectOption(".dlg .entryform select >> nth=0", "box"); await p.waitForTimeout(80);
    await p.click('.dlg:has(.entryform) .btn.pri'); await p.waitForTimeout(200);
    const lc = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.legend;
    await reset();
    await p.click(".dlg .addlegend"); await p.waitForTimeout(150);
    const lm = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.legend;
    check("Legend › Add Another Legend adds a second legend (0.4.83)", lm?.more?.length === 1 && lm.more[0].loc === "upper right", JSON.stringify(lm?.more));
    check("Legend › Add Entry… builds an entry of your own, with a preview (0.4.82)", pv && lc?.custom?.[0]?.kind === "box" && lc.custom[0].text === "Range" && lc.custom[0].id === "c1", JSON.stringify(lc?.custom));
  }
  await p.click('.dlg .dtabs button:has-text("Data Sets")');
  await p.waitForTimeout(100);
  // 0.3.21: each colour is a square (the colour as drawn) whose pop-up offers the graph's scheme.
  const hex = (rgb) => "#" + (rgb.match(/\d+/g) || []).slice(0, 3).map(v => (+v).toString(16).padStart(2, "0")).join("").toUpperCase();
  const squares = (await p.$$eval(".dlg .setfmt tbody tr", rs => rs.map(r => getComputedStyle(r.querySelector(".swbtn i")).backgroundColor)));
  await p.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await p.waitForTimeout(150);
  const offered = await p.$$eval(".swpop .swset button", bs => bs.map(b => b.title));
  await p.click(".dlg header", { position: { x: 20, y: 10 } }); await p.waitForTimeout(100);
  check("each data set's colour shows the colour the engine drew, and its pop-up offers the graph's scheme",
    JSON.stringify(squares.map(hex)) === JSON.stringify(render.colors.map(c => c.toUpperCase())) && offered.join() === "#0072B2,#E69F00,#009E73,#D55E00,#CC79A7,#56B4E9,#F0E442,#000000", JSON.stringify([squares.map(hex), offered]));
  check("a group's title in Format Graph sits level with its first row, not in the middle of the group (0.5.23)", await p.evaluate(() => { const l = document.querySelector(".dlg .form > label:not(.chk)"); return !!l && getComputedStyle(l).alignSelf === "start"; }));
  check("number boxes take decimals without a warning (step any) (0.5.20)", await p.evaluate(() => [...document.querySelectorAll('input[type="number"]')].every(e => e.getAttribute("step"))));
  check("XY data sets have their own symbol fill colour (0.5.19)", ((await p.textContent(".dlg .setfmt thead")) || "").includes("Symbol fill"));
  check("Data Sets can go on a right, third or fourth Y axis (0.5.16)", ((await p.textContent(".dlg .setfmt thead")) || "").includes("Y axis") && (await p.$$eval(".dlg .setfmt tbody select option", os => os.map(o => o.textContent))).includes("Fourth"));
  // 0.3.20 (#35): Ctrl+Z and Ctrl+Y work while Format Graph is open (it is docked beside the graph).
  await reset();
  await p.locator(".dlg .dtabs").click(); await p.keyboard.press("Control+z"); await p.keyboard.press("Control+y"); await p.waitForTimeout(150);
  check("Ctrl+Z and Ctrl+Y undo and redo with Format Graph open", (await calls("history")).length === 2, JSON.stringify(await calls("history")));
  // 0.3.21 (#38): a colour opens a pop-up with the scheme's colours and Automatic; Reset all colours.
  await p.click('.dlg .dtabs button:has-text("Data Sets")'); await p.waitForTimeout(100);
  await reset();
  await p.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await p.waitForTimeout(150);
  await p.click(".swpop .swset button >> nth=3"); await p.waitForTimeout(200);
  const sw = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.sets[0];
  check("a colour's pop-up sets a colour from the scheme", sw && /^#[0-9A-Fa-f]{6}$/.test(sw.color), JSON.stringify(sw));
  {  // 0.5.18 (D70, #114): the colour picker: square, bars, fields, palettes; the pipette takes a screen colour; HEX typed
    await reset();
    await p.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await p.waitForTimeout(150);
    const parts = await p.evaluate(() => [".cp-sv", ".cp-hue", ".cp-pip", ".cp-hex", ".cp-nums input", ".cp-swatches button"].map(s => !!document.querySelector(".swpop " + s)));
    if (process.env.PICKSHOT) await (await p.$(".swpop")).screenshot({ path: process.env.PICKSHOT });
    await p.click(".swpop .cp-pip"); await p.waitForTimeout(250);
    const picked = (await ops()).filter(o => o.GraphSet).pop()?.GraphSet.settings.sets[0]?.color;
    check("the colour picker has a square, hue and opacity bars, fields and palettes, and its pipette takes a colour from the screen (0.5.18)",
      parts.every(Boolean) && (await calls("pick_screen_colour")).length === 1 && picked?.toUpperCase() === "#12A4B8", JSON.stringify([parts, picked]));
    await reset();
    await p.fill(".swpop .cp-hex", "#336699"); await p.press(".swpop .cp-hex", "Enter"); await p.waitForTimeout(200);
    const typedC = (await ops()).filter(o => o.GraphSet).pop()?.GraphSet.settings.sets[0]?.color;
    const kept = (await calls("set_options")).pop()?.opts?.recentColours ?? [];
    check("…a typed HEX is applied and kept among the recent colours, with your options", typedC?.toUpperCase() === "#336699" && kept[0] === "#336699" && !(await p.$(".swpop")), JSON.stringify([typedC, kept]));
    // 0.6.3 (#114): while the pipette picks, Esc belongs to it: Format Graph and the picker stay open, the colour still comes
    await p.evaluate(() => { const inv = window.__TAURI__.core.invoke; window.__inv0 = inv; window.__TAURI__.core.invoke = async (c, a) => (c === "pick_screen_colour" ? new Promise(r => setTimeout(() => r("#AA5500"), 700)) : inv(c, a)); });
    await reset();
    await p.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await p.waitForTimeout(150);
    await p.click(".swpop .cp-pip"); await p.waitForTimeout(100);
    const picking = await p.evaluate(() => document.body.classList.contains("picking") && getComputedStyle(document.querySelector(".gpaper")).pointerEvents === "none");
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    const open2 = !!(await p.$(".dlg .setfmt")) && !!(await p.$(".swpop"));
    const cancelled = (await calls("cancel_screen_pick")).length === 1;
    await p.waitForTimeout(900);
    const slow = (await ops()).filter(o => o.GraphSet).pop()?.GraphSet.settings.sets[0]?.color;
    await p.evaluate(() => { window.__TAURI__.core.invoke = window.__inv0; });
    check("…while the pipette picks, Esc closes neither Format Graph nor the picker, and the colour is taken (0.6.3, #114)", open2 && slow?.toUpperCase() === "#AA5500", JSON.stringify([open2, slow]));
    const after = await p.evaluate(() => document.body.classList.contains("picking"));
    check("…while it picks, the graph's crosshair and hovers are off, and Esc in the window gives the pipette up (0.6.8, #114)", picking && cancelled && !after, JSON.stringify([picking, cancelled, after]));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  }
  await reset();
  await p.click('.dlg button:has-text("Reset all colours")'); await p.waitForTimeout(200);
  const rs = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.sets;
  check("Reset all colours puts every colour back to the scheme", rs && rs.every(v => !v.color && !v.fill && !v.edge && !v.markerEdge && v.alpha == null), JSON.stringify(rs));
  check("Format Graph is docked so the graph stays visible", await p.evaluate(() => { const d = document.querySelector(".dlg").getBoundingClientRect(), g = document.querySelector(".gpaper").getBoundingClientRect(); return g.right <= d.left + 1; }));
  // 0.3.12 (testers): one Format Graph window that switches page; right-click › Format Axes opens the axis clicked.
  const [, gy0] = render.plot, pl = await p.evaluate(() => { const r = document.querySelector(".gpaper").getBoundingClientRect(); return [r.left, r.top]; });  // the graph moved aside for the docked window
  const yAxis = [pl[0] + (x0 - 14) * k, pl[1] + (gy0 + y1) / 2 * k];
  await p.mouse.dblclick(...yAxis); await p.waitForTimeout(250);
  check("double-clicking the Y axis with Format Graph open switches it to Y Axis, no second window", (await p.$$(".dlg")).length === 1 && (await p.textContent(".dlg .dtabs button.on")).includes("Y Axis"), String((await p.$$(".dlg")).length));
  await p.click('.dlg .dtabs button:has-text("Data Sets")'); await p.waitForTimeout(100);
  await p.mouse.click(...yAxis, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Format Axes")'); await p.waitForTimeout(250);
  check("right-click on the Y axis › Format Axes opens the Y Axis page", (await p.$$(".dlg")).length === 1 && (await p.textContent(".dlg .dtabs button.on")).includes("Y Axis"), await p.textContent(".dlg .dtabs button.on"));
  await p.click('.dlg .dtabs button:has-text("Data Sets")'); await p.waitForTimeout(100);
  check("error bars offer the median with its IQR, range or CI", await p.evaluate(() => ["Median and interquartile range", "Median and range", "Median ± 95% CI"].every(m => [...document.querySelectorAll(".dlg option")].some(o => o.textContent === m))));
  await p.click('.tabs button:text-is("Graph")'); await p.waitForTimeout(80);
  await p.click('.ribbon .rb:has-text("Graph Type")'); await p.waitForTimeout(250);
  const heads = async () => p.$$eval(".dlg header", hs => hs.map(h => h.textContent.replace(/[?×]/g, "")));
  const before = await heads();
  await p.evaluate(() => document.querySelector(".dlg header button.x").click()); await p.waitForTimeout(150);  // the older window's ×
  const after = await heads();
  check("× closes its own window, not the newest one", before.length === 2 && after.length === 1 && !after[0].startsWith("Format Graph") && after[0] === before[1], JSON.stringify([before, after]));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  if ((await p.$$(".dlg")).length) await p.keyboard.press("Escape");

  // 0.3.14 (users): Format Graph follows the graph on screen and closes without one; names and previews.
  await p.click('.tabs button:text-is("Graph")'); await p.waitForTimeout(80);
  await p.click('.ribbon .rb.big:has-text("Format Axes")'); await p.waitForTimeout(250);
  await p.click('.nav .nitem:has-text("Growth copy")'); await p.waitForTimeout(300);
  check("Format Graph follows the graph you switch to", (await p.textContent(".dlg header")).includes("Growth copy") && (await p.textContent(".gview .thead")).includes("Growth copy"), await p.textContent(".dlg header").catch(() => "none"));
  check("each graph's preview sits under its name", await p.evaluate(() => [...document.querySelectorAll(".nav .nthumbs")].every(t => t.previousElementSibling && t.previousElementSibling.classList.contains("nitem"))) && (await p.$$(".nav .nthumbs")).length === 2);
  await p.click('.nav .nitem >> nth=1'); await p.waitForTimeout(300);
  check("Format Graph closes when no graph is shown", (await p.$$(".dlg")).length === 0);
  await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await p.waitForTimeout(400);
  check("the graph page names its graph", (await p.textContent(".gview .thead b")) === "Growth", await p.textContent(".gview .thead b"));
  // 0.3.16 (#31, #32): select several items, delete them together, folders, colours, a family view.
  await reset();
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { modifiers: ["Control"] });
  await p.click('.nav .nitem:has(span:text-is("Growth fit"))', { modifiers: ["Control"] }); await p.waitForTimeout(150);
  check("Ctrl+click selects several items", (await p.$$(".nav .nitem.sel")).length >= 2 && ((await p.textContent(".nav .nfamily")) || "").includes("selected"));
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { button: "right" }); await p.waitForTimeout(150);
  check("right-click on a selection offers to delete them together", ((await p.textContent(".menu")) || "").includes("Items"), await p.textContent(".menu"));
  p.once("dialog", d => d.accept());
  await p.click('.menu button:has-text("Items")'); await p.waitForTimeout(250);
  const del = (await ops()).find(o => o.Batch);
  check("…in one undo step", del && del.Batch.length >= 2 && del.Batch.every(o => o.Delete), JSON.stringify(del));
  await p.keyboard.press("Escape"); await p.click('.nav .nfamily button').catch(() => {}); await p.waitForTimeout(100);
  await reset();
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { button: "right" }); await p.waitForTimeout(150);
  await p.hover('.menu button:has-text("Move to Folder")'); await p.waitForTimeout(150);
  p.once("dialog", d => d.accept("Drafts"));
  await p.click('.menu button:has-text("New Folder")'); await p.waitForTimeout(250);
  const fo = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("Move to Folder › New Folder saves the folder in the project", fo && fo.Ui.value.folder["97"] === "Drafts", JSON.stringify(fo));
  await reset();
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { button: "right" }); await p.waitForTimeout(150);
  await p.hover('.menu button:has-text("Text Colour")'); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Green")'); await p.waitForTimeout(250);
  const co = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("Text Colour › Green colours the name", co && co.Ui.value.color["97"] === "#009E73", JSON.stringify(co));
  // 0.4.8 (#44): a fill colour for an item, a colour for a folder, and an open folder's items in a shaded block
  await reset();
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { button: "right" }); await p.waitForTimeout(150);
  await p.hover('.menu button:has-text("Fill Colour")'); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Blue")'); await p.waitForTimeout(250);
  const fl = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("Fill Colour › Blue fills the item", fl && fl.Ui.value.fill?.["97"] === "#0072B2", JSON.stringify(fl));
  check("an open folder's items sit in a shaded block", !!(await p.$('.nav .nfoldbox .nitem:has(span:text-is("Figure 1"))')));
  await reset();
  await p.click('.nav .nfolder:has-text("Figures")', { button: "right" }); await p.waitForTimeout(150);
  await p.hover('.menu button:has-text("Colour")'); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Orange")'); await p.waitForTimeout(250);
  const fc = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("a folder's Colour › Orange colours the folder", fc && fc.Ui.value.fcolor?.["layouts:Figures"] === "#E69F00", JSON.stringify(fc));
  // 0.4.10 (#44): your own order: right-click › Move Up, or drag an item above another
  await reset();
  await p.click('.nav .nitem:has(span:text-is("Growth copy"))', { button: "right" }); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Move Up")'); await p.waitForTimeout(250);
  const mu = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("Move Up puts the graph before the one above it", mu && JSON.stringify(mu.Ui.value.order?.graphs) === JSON.stringify([97, 2]), JSON.stringify(mu?.Ui.value.order));
  await reset();
  await p.locator('.nav .nitem:has(span:text-is("Growth copy"))').dragTo(p.locator('.nav .nitem:has(span:text-is("Growth")) >> nth=1'), { targetPosition: { x: 20, y: 3 } });
  await p.waitForTimeout(250);
  const dg = (await ops()).find(o => o.Ui && o.Ui.key === "nav");
  check("dragging a graph above another puts it first", dg && JSON.stringify(dg.Ui.value.order?.graphs) === JSON.stringify([97, 2]), JSON.stringify(dg?.Ui.value.order));
  await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=0', { button: "right" }); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Show Only This Family")'); await p.waitForTimeout(200);
  check("Show Only This Family filters the navigator", ((await p.textContent(".nav .nfamily")) || "").includes("Family of") && (await p.$$(".nav .nitem:has(span:text-is('Figure 1'))")).length === 1);
  await p.click('.nav .nfamily button:has-text("Show All")'); await p.waitForTimeout(150);
  // 0.4.18 (#62): a graph shows its table's family too.
  await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1', { button: "right" }); await p.waitForTimeout(150);
  await p.click('.menu button:has-text("Show Only This Family")'); await p.waitForTimeout(200);
  check("a graph's Show Only This Family shows its table's family", ((await p.textContent(".nav .nfamily")) || "").includes("Family of") && (await p.$$(".nav .nitem:has(span:text-is('Figure 1'))")).length === 1);
  await p.click('.nav .nfamily button:has-text("Show All")'); await p.waitForTimeout(150);
  await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await p.waitForTimeout(400);
  // 3. Hovering a point shows its values.
  const pt = render.points.find(Boolean);
  const toPx = (x, y) => { const [a, b] = render.xlim, [c, d] = render.ylim, [px0, py0, px1, py1] = render.plot; return [plot[0] + (px0 + (x - a) / (b - a) * (px1 - px0)) * k, plot[1] + (py1 - (y - c) / (d - c) * (py1 - py0)) * k]; };
  const [hx, hy] = toPx(pt[1], pt[2]);
  await p.mouse.move(hx, hy);
  await p.waitForTimeout(150);
  check("hovering a point shows its data set, mean and n", ((await p.textContent(".gtip").catch(() => "")) || "").includes("mean"), await p.textContent(".gtip").catch(() => "none"));
  const [dx, dy] = toPx(render.dots[0][1], render.dots[0][2]);
  await p.mouse.move(dx, dy); await p.waitForTimeout(150);
  const dtip = (await p.textContent(".gtip").catch(() => "")) || "";
  check("hovering a single value shows it and its place in the table (0.4.19)", dtip.includes("value") && dtip.includes("row 2") && dtip.includes("replicate 2") && !dtip.includes("mean"), dtip);

  // 0.4.64 (B47): a peak baseline's anchor: drag it, add one, a baseline keeps two
  const [ax_, ay_] = toPx(render.handles[0][2], render.handles[0][3]);
  await reset();
  await p.mouse.move(ax_, ay_); await p.mouse.down(); await p.mouse.move(ax_ + 20, ay_ + 15, { steps: 4 }); await p.mouse.up(); await p.waitForTimeout(150);
  const anc = (await ops()).find(o => o.SetAnalysis)?.SetAnalysis.analysis;
  const moved = anc?.options.anchors?.["0"];
  check("dragging a baseline anchor saves where it went on its analysis (0.4.64)", anc?.id === 99 && moved?.length === 1 && moved[0][0] > render.handles[0][2] && moved[0][1] < render.handles[0][3], JSON.stringify(anc?.options));
  await reset();
  await p.mouse.click(ax_ - 60, ay_ + 20, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Add Baseline Anchor Here")'); await p.waitForTimeout(150);
  check("…right-click adds an anchor where you clicked", (await ops()).find(o => o.SetAnalysis)?.SetAnalysis.analysis.options.anchors?.["0"]?.length === 2);
  await reset();
  await p.mouse.click(ax_, ay_, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Delete Anchor")'); await p.waitForTimeout(150);
  check("…and a baseline keeps at least two", !(await ops()).some(o => o.SetAnalysis) && ((await p.textContent("#toast").catch(() => "")) || "").includes("two"));
  // 0.4.66 (E12): the region tool stays on the graph: tabs, resize, Keep
  await reset();
  await p.mouse.click(hx + 40, hy - 40, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Region Tools")'); await p.waitForTimeout(100);
  const [bandX0, bandY0] = [plot[0] + (render.plot[0] + 20) * k, plot[1] + (render.plot[1] + 30) * k], bandX1 = plot[0] + (render.plot[0] + 90) * k;
  await p.mouse.move(bandX0, bandY0); await p.mouse.down(); await p.mouse.move(bandX1, bandY0 + 40, { steps: 4 }); await p.mouse.up(); await p.waitForTimeout(250);
  const bandRg = await calls("region");
  check("Region Tools leaves a region on the graph with its panel (0.4.66)", !!(await p.$(".gband rect")) && ((await p.textContent(".gpanel")) || "").includes("Control") && bandRg[0]?.mode === "stats", JSON.stringify(bandRg));
  await reset();
  await p.click('.gptabs button:text-is("Integrate")'); await p.waitForTimeout(200);
  check("…its tabs work it out again (Integrate)", (await calls("region")).some(c => c.mode === "integrate"));
  await reset();
  const bandPl = await p.evaluate(() => { const r = document.querySelector(".gpaper").getBoundingClientRect(); return [r.left, r.top]; });  // the panel may move the graph
  const edx = bandPl[0] + (bandX1 - plot[0]), edy = bandPl[1] + (render.plot[1] + 40) * k;
  const bw0 = await p.$eval(".gband rect", r => +r.getAttribute("width"));
  await p.mouse.move(edx, edy); await p.waitForTimeout(80);
  const edgeCur = await p.$eval(".gpaper", e => e.classList.contains("onedge"));
  await p.mouse.down(); await p.mouse.move(edx + 30, edy, { steps: 3 }); await p.waitForTimeout(80);
  const bwMid = await p.$eval(".gband rect", r => +r.getAttribute("width")), midCalls = (await calls("region")).length;
  await p.mouse.move(edx + 60, edy, { steps: 3 }); await p.mouse.up(); await p.waitForTimeout(250);
  const bandRz = await calls("region"), bw1 = await p.$eval(".gband rect", r => +r.getAttribute("width"));
  check("…dragging its edge resizes it, worked out while it moves", bandRz.length >= 1 && bandRz[bandRz.length - 1].x1 > bandRg[0].x1 && Math.abs(bandRz[bandRz.length - 1].x0 - bandRg[0].x0) < 1e-9, JSON.stringify([bandRg[0], bandRz[bandRz.length - 1]]));
  check("…its rectangle follows the edge while dragged, the engine is asked once on release, and the edge shows a resize arrow (0.6.16, #128)", bwMid > bw0 && bw1 > bwMid && midCalls === 0 && bandRz.length === 1 && edgeCur, JSON.stringify([bw0, bwMid, bw1, midCalls, bandRz.length, edgeCur]));
  await p.click('.gptabs button:has-text("Keep")'); await p.waitForTimeout(250);
  check("…and Keep opens the matching analysis limited to its X range", ((await p.textContent(".dlg")) || "").includes("Area under the curve") && (await p.$$eval(".dlg input[type=number]", is => is.map(i => i.value))).some(v => v !== "" && Math.abs(+v - bandRz[bandRz.length - 1].x1) < 1e-6 * Math.max(1, Math.abs(+v))));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await p.click('.gptabs button:text-is("Close")'); await p.waitForTimeout(100);
  check("…Close takes it off", !(await p.$(".gband")) && !(await p.$(".gpanel")));
  // 0.6.16 (#128): Esc stops Region Tools (and Zoom to a Box) chosen from the right-click menu, keyboard or not on the graph
  await p.mouse.click(hx + 40, hy - 40, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Region Tools")'); await p.waitForTimeout(100);
  const armed = await p.$eval(".gpaper", e => e.classList.contains("annot"));
  await p.evaluate(() => (document.activeElement)?.blur?.()); await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  const stopped = await p.$eval(".gpaper", e => !e.classList.contains("annot"));
  check("Esc stops Region Tools chosen from the right-click menu (0.6.16, #128)", armed && stopped, JSON.stringify([armed, stopped]));
  await reset();
  await p.mouse.click(hx, hy, { button: "right" });
  await p.waitForTimeout(100);
  check("right-clicking a point offers to exclude it", ((await p.textContent(".menu")) || "").includes("Exclude"));
  check("the graph's menu offers Copy Picture and Copy Embedded", ((await p.textContent(".menu")) || "").includes("Copy Embedded"));
  await p.click('.menu button:has-text("Copy Embedded")'); await p.waitForTimeout(150);
  check("Copy Embedded asks the shell for that graph", JSON.stringify(await calls("copy_embedded")) === JSON.stringify([{ id: P.graphs[0].id }]), JSON.stringify(await calls("copy_embedded")));
  await reset();
  await p.mouse.click(hx, hy, { button: "right" }); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Exclude")');
  await p.waitForTimeout(150);
  const exP = (await ops()).find(o => o.Exclude);
  check("…and excludes its replicates in the table", exP && exP.Exclude.on && exP.Exclude.cells.length >= 1 && exP.Exclude.cells.every(c => c[0] === exP.Exclude.cells[0][0]), JSON.stringify(exP));
  await reset();
  await p.mouse.click(hx, hy, { button: "right" });
  await p.click('.menu button:has-text("Zoom to a Box")');
  await p.mouse.move(hx - 40, hy - 40); await p.mouse.down(); await p.mouse.move(hx + 40, hy + 40, { steps: 4 }); await p.mouse.up();
  await p.waitForTimeout(150);
  const zm = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
  check("Zoom to a Box sets fixed axis ranges", zm && zm.x.auto === false && zm.y.auto === false && zm.x.min < zm.x.max && zm.y.min < zm.y.max, JSON.stringify(zm && [zm.x, zm.y]));
  // 4. The data table: headings over their columns, typing, ranges, exclude, paste.
  await p.click(".nav .nitem:nth-of-type(2)");
  await p.waitForTimeout(300);
  check("the navigator opens the data table", !!(await p.$(".dgrid")));
  const align = await p.evaluate(() => {
    const subs = [...document.querySelectorAll(".dhead .hc.sub")], row = document.querySelector(".gbody .row").children;
    const x = document.querySelector(".dhead .xh").getBoundingClientRect().left - row[2].getBoundingClientRect().left;
    return [x, ...subs.map((h, i) => h.getBoundingClientRect().left - row[3 + i].getBoundingClientRect().left)].map(Math.abs);
  });
  check("headings line up with their columns", align.length > 4 && Math.max(...align) < 1, JSON.stringify(align));
  const cell = (r, c) => p.evaluate(([r, c]) => { const e = document.querySelectorAll(".gbody .row")[r].children[c + 1].getBoundingClientRect(); return [e.left + e.width / 2, e.top + e.height / 2]; }, [r, c]);
  await reset();
  let [cx, cy] = await cell(1, 2);
  await p.mouse.click(cx, cy);
  await p.keyboard.type("4.25");
  await p.keyboard.press("Enter");
  await p.waitForTimeout(150);
  const typed = (await ops()).find(o => o.Cells);
  check("typing sets the cell (row 1, data column 1 = A:Y1)", typed && JSON.stringify(typed.Cells.cells) === JSON.stringify([[1, 1, "4.25"]]), JSON.stringify(typed));
  const [ax, ay] = await cell(2, 2), [bx, by] = await cell(4, 4);
  await p.mouse.move(ax, ay); await p.mouse.down(); await p.mouse.move(bx, by, { steps: 5 }); await p.mouse.up();
  check("dragging selects a 3×3 block", (await p.$$(".gbody .c.in")).length === 9, String((await p.$$(".gbody .c.in")).length));
  check("Sum, Average and Count of the selection", (await p.textContent(".fbar")).includes("Count 9"));
  await reset();
  await p.keyboard.press("Control+e");
  await p.waitForTimeout(150);
  const ex = (await ops()).find(o => o.Exclude);
  check("Ctrl+E excludes the selected values", ex && ex.Exclude.on === true && ex.Exclude.cells.length === 9, JSON.stringify(ex));
  await reset();
  [cx, cy] = await cell(0, 1);
  await p.mouse.click(cx, cy);
  await p.evaluate(() => { const d = new DataTransfer(); d.setData("text/plain", "Time\tA\tB\n1\t2\t3\n"); document.querySelector(".dgrid").dispatchEvent(new ClipboardEvent("paste", { clipboardData: d, bubbles: true })); });
  await p.waitForTimeout(150);
  const pa = (await ops()).find(o => o.Paste);
  check("paste from a spreadsheet sends the rows with their headings", pa && pa.Paste.row === 0 && pa.Paste.col === 0 && pa.Paste.rows.length === 2 && pa.Paste.rows[0][0] === "Time", JSON.stringify(pa));
  check("excluded values are shown struck through in blue", (await p.$$(".gbody .c.ex")).length === P.tables[0].excluded.length);
  // 0.4.25 (#70): Ctrl+T pastes transposed (here from the system clipboard: one row becomes one column)
  await reset();
  await p.evaluate(() => { const inv = window.__TAURI__.core.invoke; window.__TAURI__.core.invoke = async (c, a) => c === "read_clipboard" ? (window.__calls.push([c, a]), "1\t2\t3") : inv(c, a); });
  await p.mouse.click(cx, cy); await p.keyboard.press("Control+t"); await p.waitForTimeout(200);
  const ptr = (await ops()).find(o => o.Paste);
  check("Ctrl+T pastes transposed", ptr && JSON.stringify(ptr.Paste.rows) === '[["1"],["2"],["3"]]', JSON.stringify(ptr));

  // 5. Ribbon: every tab fits without a sideways scrollbar; Analyze explains what comes next.
  for (const w of [1280, 1600]) {
    await p.setViewportSize({ width: w, height: 900 });
    for (const t of ["Data", "Analyze", "Graph", "Layout", "Tools", "View", "Help"]) {
      await p.click(`.tabs button:text-is("${t}")`);
      await p.waitForTimeout(80);
      const over = await p.evaluate(() => { const r = document.querySelector(".ribbon"); return r.scrollWidth - r.clientWidth; });
      if (over > 1) check(`ribbon ${t} fits at ${w}px`, false, `${over}px too wide`);
    }
  }
  check("ribbon tabs fit at 1280 and 1600 px", true);
  await p.setViewportSize({ width: 1440, height: 900 });
  await p.click('.tabs button:text-is("Tools")');
  check("every ribbon command is ready (none planned any more)", (await p.$$(".ribbon .rb.soonb")).length === 0);
  // 0.5.2 (G10): Export Study and Replay Study
  await reset();
  await p.click('.ribbon .rb:has-text("Replay Study")'); await p.waitForTimeout(200);
  const rp = (await p.textContent(".dlg")) || "";
  check("Tools › Replay Study lists what agrees and what does not (0.5.2)", rp.includes("does not fully replay") && rp.includes("✗") && rp.includes("Line B") && !!(await p.$(".dlg .replay li.note")) && !!(await p.$('.ribbon .rb:has-text("Export Study")')), rp.slice(0, 160));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.7.0 (J4): Help › Verification
  await p.click('.tabs button:text-is("Help")');
  await reset();
  await p.click('.ribbon .rb:has-text("Verification")'); await p.waitForTimeout(250);
  const vf = (await p.textContent(".dlg")) || "";
  const vcases = await p.$$(".dlg .verify details");
  await p.click('.dlg .verify details:last-of-type summary').catch(() => {}); await p.waitForTimeout(80);
  await p.click('.dlg .btn:has-text("Save report")'); await p.waitForTimeout(120);
  const vsave = await p.evaluate(() => window.__calls.filter(x => x[0] === "save_file").pop());
  check("Help › Verification lists the NIST cases by group, marks a fit that said it failed, and saves the report (0.7.0, J4)", vf.includes("1 of 2 reference cases agree") && vcases.length === 2 && !!(await p.$(".dlg .verify summary.note")) && !!(await p.$(".dlg .verify summary.ok")) && vf.includes("Linear regression") && !!vsave && vsave[1].data.includes("PASS Norris") && ((await p.textContent(".dlg .verify details:last-of-type")) || "").includes("Did not converge"), JSON.stringify([vf.slice(0, 120), vcases.length, vsave]));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await p.click('.tabs button:text-is("Tools")');
  await reset();
  await p.click('.ribbon .rb:has-text("Python Console")');
  await p.waitForTimeout(150);
  check("Python Console opens with its code box, Run and a How to use guide", ((await p.textContent(".dlg header")) || "").includes("Python Console") && !!(await p.$(".dlg textarea.concode")) && !!(await p.$('.conbar .btn:has-text("How to use")')));
  await p.click('.conbar .btn:has-text("How to use")');
  check("How to use explains where to write, how to run and how to reach the tables", ((await p.textContent(".conguide")) || "").includes("new_table") && (await p.textContent(".conguide")).includes("Ctrl"));
  await p.fill(".dlg textarea.concode", "6 * 7");
  await p.press(".dlg textarea.concode", "Control+Enter");
  await p.waitForTimeout(250);
  check("Ctrl+Enter runs the code and shows the output", (await calls("console"))[0]?.code === "6 * 7" && ((await p.textContent(".conlog")) || "").includes("42"), JSON.stringify(await calls("console")));
  await p.click('.conbar .btn:has-text("Examples")');
  await p.click('.menu button:has-text("Fit a straight line")');
  check("Examples fill the code box", ((await p.inputValue(".dlg textarea.concode")) || "").includes("linregress"));
  await p.click('.dlg footer .btn:has-text("Close")');
  await p.locator(".ribbon .cap", { hasText: "Python" }).locator(".help").click({ force: true });
  await p.waitForTimeout(150);
  check("? beside Python opens the console's guide card", ((await p.textContent(".dlg")) || "").includes("How to run") && (await p.textContent(".dlg")).includes("Your data"));
  await p.keyboard.press("Escape");
  await reset();
  await p.click('.ribbon .rb:has-text("Notebook")'); await p.waitForTimeout(100);
  check("Notebook asks the shell for a Jupyter notebook", (await calls("export_notebook")).length === 1);
  await reset();
  await p.click('.ribbon .rb:has-text("Slides")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Document")'); await p.waitForTimeout(100);
  check("Slides and Document ask the shell for slides and a document", JSON.stringify((await calls("export_report")).map(c => c.kind)) === '["slides","word"]', JSON.stringify(await calls("export_report")));
  await p.click('.tabs button:text-is("Analyze")');
  await p.click('.ribbon .rb:has-text("Analyze…")');
  await p.waitForTimeout(150);
  // 0.4.21 (J10, #61): Analyze Data: the analyses that suit this table first, then every group; search; the data sets
  const groupsA = await p.$$eval(".anitems .angroup", gs => gs.map(g => g.textContent));
  check("Analyze lists every family of analyses, those for this table first", groupsA.length >= 6 && /^Suggested for this XY table/.test(groupsA[0] || ""), JSON.stringify(groupsA.slice(0, 3)));
  check("…with Linear regression among the suggested", ((await p.$$eval(".anitems .angroup ~ .anitem", bs => bs.map(b => b.textContent))) || []).slice(0, 8).some(t => t.includes("Linear regression")));
  await p.fill(".dlg .ansearch", "anova"); await p.waitForTimeout(100);
  const found = await p.$$eval(".anitems .anitem", bs => bs.map(b => b.textContent));
  check("searching finds the matching analyses only", found.length >= 2 && found.every(t => /anova/i.test(t) || t.length > 0) && found.some(t => t.includes("One-way ANOVA")) && !found.some(t => t.includes("Peak analysis")), JSON.stringify(found));
  await p.fill(".dlg .ansearch", "descriptive"); await p.waitForTimeout(100);
  const nsets = (await p.$$(".dlg .ansetlist label")).length;
  if (nsets > 1) await p.click(".dlg .ansetlist label >> nth=0");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  if ((await p.textContent(".dlg").catch(() => "")).includes("Make Another")) { await p.click('.dlg button:has-text("Make Another")'); await p.waitForTimeout(250); }
  const firstOn = await p.$eval(".dlg .form .inline input[type=checkbox]", e => e.checked).catch(() => null);
  check("Next opens the options with the data sets chosen", (await p.textContent(".dlg header").catch(() => "")).includes("Descriptive") && (nsets < 2 || firstOn === false), JSON.stringify([nsets, firstOn]));
  for (let i = 0; i < 3 && (await p.$$(".dlg")).length; i++) { await p.keyboard.press("Escape"); await p.waitForTimeout(100); }

  // 5a. Analyses: the gallery leads to the options; OK adds a linked analysis drawn on the graph.
  await p.click('.tabs button:text-is("Analyze")');
  await reset();
  await p.click('.ribbon .rb.big:has-text("Linear Regression")');
  await p.waitForTimeout(200);
  // 0.4.2 (#39): the table already has a linear regression: open it, show it on this graph, or make another.
  {
    const txt = (await p.textContent(".dlg")) || "";
    check("an analysis the table already has offers to open it or make another", txt.includes("Open Growth fit") && txt.includes("Make Another"), txt.slice(0, 200));
    await reset();
    await p.click('.dlg button:has-text("Make Another")');
    await p.waitForTimeout(200);
  }
  check("Linear Regression opens its options", ((await p.textContent(".dlg header")) || "").includes("Linear regression"));
  await p.fill('.dlg input[placeholder="end"]', "10");
  await p.press('.dlg input[placeholder="end"]', "Tab");
  // 0.7.5: weights 1/X^k with their power
  await p.selectOption('.dlg select:has(option[value="xpower"])', "xpower"); await p.waitForTimeout(60);
  await p.fill('.dlg input[title^="The weight of each point is 1/X^k"]', "1.5"); await p.press('.dlg input[title^="The weight of each point is 1/X^k"]', "Tab");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const add = (await ops()).find(o => o.AddAnalysis);
  check("Linear regression takes weights 1/X^k with their power (0.7.5)", add && add.AddAnalysis.analysis.options.weight === "xpower" && add.AddAnalysis.analysis.options.wpower === 1.5, JSON.stringify(add && add.AddAnalysis.analysis.options));
  check("OK adds the analysis with its fit range, drawn on the graph", add && add.AddAnalysis.analysis.kind === "linear" && add.AddAnalysis.analysis.options.xmax === 10 && add.AddAnalysis.overlay === true, JSON.stringify(add));
  // 0.4.11 (B38): IC50 / EC50 offers its options and adds an analysis drawn on the graph
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb.big:has-text("IC50 / EC50")'); await p.waitForTimeout(200);
  if ((await p.textContent(".dlg").catch(() => "")).includes("Make Another")) { await p.click('.dlg button:has-text("Make Another")'); await p.waitForTimeout(200); }
  const icTxt = (await p.textContent(".dlg")) || "";
  check("IC50 / EC50 offers inhibition or stimulation, log10 X, units and normalising", ["Inhibition", "X is log10 of the concentration", "Normalise"].every(w => icTxt.includes(w)) || icTxt.includes("From the data"), icTxt.slice(0, 200));
  await p.click('.dlg label:has-text("X is log10 of the concentration")'); await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const ic = (await ops()).find(o => o.AddAnalysis);
  check("…and adds it, drawn on the graph", !!ic && ic.AddAnalysis.analysis.kind === "ic50" && ic.AddAnalysis.analysis.options.xlog === true && ic.AddAnalysis.overlay === true, JSON.stringify(ic));
  check("…comparing the data sets' IC50s by default (0.4.12)", !!ic && ic.AddAnalysis.analysis.options.compare === true && icTxt.includes("Do the IC50s"), JSON.stringify(ic?.AddAnalysis.analysis.options));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb.big:has-text("Curve Fit")');
  await p.waitForTimeout(200);
  check("Curve Fit lists the model library", (await p.$$eval(".dlg select option", os => os.map(o => o.textContent))).some(t => t.includes("Exponential decay")));
  check("Curve Fit offers a global fit and a second model", ((await p.textContent(".dlg")) || "").includes("Global fit") && ((await p.textContent(".dlg")) || "").includes("Compare with"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  {  // 0.5.13 (B57): Fit and Rank, Segmented, ODE Fit and Convolution Fit on the Analyze tab
    const names = ["Fit and Rank", "Segmented", "ODE Fit", "Convolution Fit"], found = [];
    for (const nm of names) found.push(!!(await p.$(`.ribbon .rb:has-text("${nm}")`)));
    await p.click('.ribbon .rb:has-text("ODE Fit")'); await p.waitForTimeout(200);
    const odeTxt = (await p.textContent(".dlg").catch(() => "")) || "";
    check("Analyze offers Fit and Rank, Segmented, ODE Fit and Convolution Fit; ODE Fit asks for the rate equation (0.5.13)", found.every(Boolean) && odeTxt.includes("dY/dX"), JSON.stringify(found));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb.big:has-text("Curve Fit")'); await p.waitForTimeout(200);
  }
  {  // 0.5.10 (B54): profile intervals, outliers, Hougaard's skewness, parameters between data sets
    const vals = await p.$$eval(".dlg select option", os => os.map(o => o.value)), txt = (await p.textContent(".dlg")) || "";
    check("Curve Fit offers profile intervals, robust outlier removal, Hougaard's skewness and parameter comparison (0.5.10)", vals.includes("profile") && vals.includes("remove") && txt.includes("Hougaard") && txt.includes("Compare each parameter"), txt.slice(0, 80));
  }
  check("Curve Fit groups ~60 models by category, with a picture of the chosen one (0.4.57)", (await p.$$(".dlg optgroup")).length >= 8 && (await p.$$(".dlg option")).length >= 60 && !!(await p.$(".dlg .mshape polyline")));
  await p.selectOption('.dlg select:has(optgroup[label="Peaks"]) >> nth=0', "custom"); await p.waitForTimeout(100);
  await p.fill('.dlg input.mono', "Y = A*X/(B + X)"); await p.press('.dlg input.mono', "Tab");
  p.once("dialog", d => d.accept("Saturation")); await reset();
  await p.click('.dlg button:has-text("Save as My Function")'); await p.waitForTimeout(150);
  const ff = (await calls("set_options")).pop()?.opts?.fitFuncs;
  check("…and Save as My Function keeps your equation under My functions", JSON.stringify(ff) === JSON.stringify([{ name: "Saturation", equation: "Y = A*X/(B + X)" }]) && !!(await p.$('.dlg optgroup[label="My functions"]')), JSON.stringify(ff));
  // 0.5.1 (B52): your own equation needs no starting values (a search finds them); any model can try several starts
  const svp = await p.getAttribute('.dlg input[placeholder*="search"]', "placeholder").catch(() => "");
  check("…your own equation's starting values come from a search, and Try several starts is offered (0.5.1)", (svp || "").includes("found by a search") && !!(await p.$('.dlg label:has-text("Try several starts") input')), svp);
  check("…limits and Poisson and 1/SD² weights (0.4.56)", ((await p.textContent(".dlg")) || "").includes("Limits") && (await p.$$eval(".dlg select option", os => os.map(o => o.value))).filter(v => v === "1/y" || v === "sd").length === 2);
  // 0.4.62 (B46): errors in X and Y, and implicit fits
  await p.selectOption('.dlg select:has(option[value="odr"])', "odr"); await p.waitForTimeout(100);
  check("Curve Fit › Errors in X asks for the ratio of the SDs (0.4.62)", ((await p.textContent(".dlg")) || "").includes("SD of X ÷ SD of Y"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb:has-text("Implicit Fit")'); await p.waitForTimeout(200);
  check("…and Implicit Fit offers a circle, an ellipse or your own f(X, Y) = 0", (await p.$$eval(".dlg select option", os => os.map(o => o.value))).filter(v => ["circle", "ellipse", "custom"].includes(v)).length === 3);
  await reset(); await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const imp = (await ops()).find(o => o.AddAnalysis);
  check("…and adds an implicit fit drawn on the graph", !!imp && imp.AddAnalysis.analysis.kind === "implicit" && imp.AddAnalysis.analysis.options.model === "circle", JSON.stringify(imp));
  await p.keyboard.press("Escape");
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb.big:has(span:text-is("Tensile Test"))');
  await p.waitForTimeout(200);
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const ten = (await ops()).find(o => o.AddAnalysis);
  check("Tensile Test adds a tensile analysis drawn on the graph", ten && ten.AddAnalysis.analysis.kind === "tensile" && ten.AddAnalysis.overlay === true, JSON.stringify(ten));
  // 0.5.4 (K3): the guided task: settings, the files (the engine's answer is mocked), every specimen's status
  await p.keyboard.press("Escape"); await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb.big:has-text("Compare Tensile Tests")'); await p.waitForTimeout(150);
  await p.fill(".dlg .tensiletask input[placeholder=area]", "20"); await p.fill(".dlg .tensiletask input[placeholder=length]", "50");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const wf = (await calls("workflow"))[0], wt = (await p.textContent(".dlg")) || "";
  check("Compare Tensile Tests sends the geometry and lists every specimen's status (0.5.4)", wf?.kind === "tensile" && wf?.opts?.area === 20 && wf?.opts?.gauge === 50 && wt.includes("skipped") && wt.includes("two columns could be the strain") && !!(await p.$(".dlg .taskstatus tr.bad")), JSON.stringify(wf) + wt.slice(0, 120));
  await p.keyboard.press("Escape"); await reset();
  // 0.5.5 (K4): Compare Dose–Response Curves sends its choices
  await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb.big:has-text("Compare Dose–Response")'); await p.waitForTimeout(150);
  await p.selectOption(".dlg .dosetask select >> nth=0", "controls"); await p.waitForTimeout(80);
  const fixOn = await p.isChecked('.dlg .dosetask label:has-text("Fix the curves") input');
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const dw = (await calls("workflow"))[0];
  check("Compare Dose–Response Curves sends its normalising and model (0.5.5)", dw?.kind === "dose" && dw?.opts?.normalize === "controls" && dw?.opts?.fix === true && fixOn && dw?.opts?.model === "4", JSON.stringify(dw));
  await p.keyboard.press("Escape"); await reset();
  // 0.5.6 (K5): the Analytical Chemistry module: Calibration and the guided task
  await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
  const chemGroup = !!(await p.$('.ribbon .rb.big:has-text("Calibration and Unknowns")')) && !!(await p.$('.ribbon .rb.big:has(span:text-is("Calibration"))'));
  await p.click('.ribbon .rb.big:has-text("Calibration and Unknowns")'); await p.waitForTimeout(150);
  await p.selectOption(".dlg .calibtask select >> nth=1", "1/x2"); await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const cw = (await calls("workflow"))[0];
  check("Modules › Analytical Chemistry offers Calibration and the Calibration and Unknowns task (0.5.6)", chemGroup && cw?.kind === "calib" && cw?.opts?.weight === "1/x2" && cw?.opts?.model === "linear", JSON.stringify(cw));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.5.7 (K6): Quality › Process Assessment and the Assess a Process task
  await reset(); await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
  const procBtn = !!(await p.$('.ribbon .rb:has-text("Process Assessment")'));
  await p.click('.ribbon .rb:has-text("Assess a Process")'); await p.waitForTimeout(150);
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const procNone = (await calls("workflow")).length === 0 && !!(await p.$(".dlg .processtask"));
  await p.fill(".dlg .processtask input >> nth=0", "24.94"); await p.fill(".dlg .processtask input >> nth=1", "25.06");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const pw = (await calls("workflow"))[0];
  check("Quality offers Process Assessment and Assess a Process, which needs a limit and sends LSL and USL (0.5.7)", procBtn && procNone && pw?.kind === "process" && pw?.opts?.lsl === "24.94" && pw?.opts?.usl === "25.06", JSON.stringify(pw));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.5.8 (K7): the Astronomy module: Light Curve and Analyze a Light Curve
  await reset(); await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
  const astroGroup = !!(await p.$('.ribbon .rb.big:has(span:text-is("Light Curve"))'));
  await p.click('.ribbon .rb.big:has-text("Analyze a Light Curve")'); await p.waitForTimeout(150);
  await p.selectOption(".dlg .lighttask select", "flux"); await p.fill(".dlg .lighttask input >> nth=1", "20");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const lw = (await calls("workflow"))[0];
  check("Modules › Astronomy offers Light Curve and Analyze a Light Curve, which sends its unit and period range (0.5.8)", astroGroup && lw?.kind === "light" && lw?.opts?.unit === "flux" && lw?.opts?.pmax === "20" && lw?.opts?.pmin === "", JSON.stringify(lw));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.5.11 (B55): Analyze › Simulate, a curve with a Monte Carlo study; no files asked for
  await reset(); await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Simulate")'); await p.waitForTimeout(150);
  await p.fill(".dlg .simtask input >> nth=0", "Y = A*X + B"); await p.fill(".dlg .simtask input >> nth=1", "A=2, B=1");
  await p.fill('.dlg .simtask input[placeholder="random"]', "7");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
  const simw = (await calls("workflow"))[0];
  check("Analyze › Simulate sends the equation, parameters and seed, without files (0.5.11)", simw?.kind === "simulate" && simw?.files === false && simw?.opts?.equation === "Y = A*X + B" && simw?.opts?.params === "A=2, B=1" && simw?.opts?.seed === "7", JSON.stringify(simw));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.5.12 (B56): Analyze › Time Series and its views
  {
    await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
    const tsBtn = !!(await p.$('.ribbon .rb:has-text("Time Series")'));
    check("Analyze offers Time Series (0.5.12)", tsBtn);
  }
  {  // 0.5.15 (D50): the new graph types are offered for column tables and tables of many variables
    const fsx = require("fs"), pth = require("path"), dir = pth.join(__dirname, "..", "ui", "dist", "assets");
    const js = fsx.readdirSync(dir).filter(f => f.endsWith(".js")).map(f => fsx.readFileSync(pth.join(dir, f), "utf8")).join("\n");
    check("Graph types: raincloud, ridgeline, densities, scatter matrix, marginal and 2D density (0.5.15)", ["Raincloud (half violin, box and points)", "Ridgeline (each group's density, stacked)", "Scatter matrix (every pair of variables)", "Scatter with marginal distributions (first two)", "2D density (first two variables)"].every(s => js.includes(s)));
  }
  {  // 0.5.16 (D51): the new graph types, the Y axis of each data set, and Layout › Linked Cursor
    const fsx = require("fs"), pth = require("path"), dir = pth.join(__dirname, "..", "ui", "dist", "assets");
    const js = fsx.readdirSync(dir).filter(f => f.endsWith(".js")).map(f => fsx.readFileSync(pth.join(dir, f), "utf8")).join("\n");
    check("Graph types: clustered heat map, correlation plot, parallel coordinates, wind rose; Linked Cursor on layouts (0.5.16)", ["Clustered heat map with dendrograms", "Correlation plot (circles and r)", "Parallel coordinates (each row a line)", "Wind rose (direction in degrees, then speed)", "Linked Cursor"].every(s => js.includes(s)));
  }
  {  // 0.5.17 (D69): Venn and Taylor diagrams, 3D ribbons and walls, parametric surfaces, a contour map under a surface
    const fsx = require("fs"), pth = require("path"), dir = pth.join(__dirname, "..", "ui", "dist", "assets");
    const js = fsx.readdirSync(dir).filter(f => f.endsWith(".js")).map(f => fsx.readFileSync(pth.join(dir, f), "utf8")).join("\n");
    check("Graph types: Venn, Taylor, 3D ribbons and walls, parametric surface; contour map underneath; Parametric Surface task (0.5.17)", ["Venn diagram (two or three sets of items)", "Taylor diagram (the first data set is the reference)", "3D ribbons (each data set at its own depth)", "3D walls (each data set filled down, at its own depth)", "Parametric surface (U, V, X, Y, Z)", "Contour map underneath (0.5.17)", "Parametric Surface"].every(s => js.includes(s)));
    await reset(); await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
    await p.click('.ribbon .rb:has-text("Parametric Surface")'); await p.waitForTimeout(150);
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(300);
    const pw = (await calls("workflow"))[0];
    check("Analyze › Parametric Surface sends the three equations and ranges, without files (0.5.17)", pw?.kind === "parametric" && pw?.files === false && pw?.opts?.z === "sin(V)" && pw?.opts?.u1 === "2*pi", JSON.stringify(pw));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  }
  // 0.4.75 (B51): MANOVA, discriminant and factor analysis, stepwise regression
  for (const [btn, word, kind] of [["MANOVA", "Groups from", "manova"], ["Discriminant", "Groups from", "lda"], ["Factor Analysis", "Rotation", "factor"]]) {
    await reset();
    await p.click('.tabs button:text-is("Analyze")'); await p.click(`.ribbon .rb:has-text("${btn}")`); await p.waitForTimeout(200);
    const tx = (await p.textContent(".dlg")) || "";
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
    const an = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
    check(`Analyze › ${btn} asks its questions and adds the analysis (0.4.75)`, tx.includes(word) && an?.kind === kind, JSON.stringify([tx.slice(0, 60), an?.kind]));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  }
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb:has(span:text-is("Multiple"))'); await p.waitForTimeout(200);
  check("…and Multiple regression can choose its predictors stepwise", (await p.$$eval(".dlg select option", os => os.map(o => o.value))).includes("backward"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.71 (B50): distribution fitting, and partial correlation
  await reset();
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb:has-text("Distribution Fit")'); await p.waitForTimeout(200);
  const dfTxt = (await p.textContent(".dlg")) || "";
  check("Analyze › Distribution Fit offers seven distributions and bootstrap P values (0.4.71)", ["Normal", "Log-normal", "Weibull", "Gamma", "Exponential", "Logistic", "Gumbel"].every(d => dfTxt.includes(d)) && dfTxt.includes("bootstrap samples"));
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const dfA = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
  check("…and adds the fit", dfA?.kind === "distfit", JSON.stringify(dfA));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb:has-text("Correlation")'); await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="1"]):has(option:text-is("The data sets with each other (row by row)"))', "1"); await p.waitForTimeout(100);
  check("…Correlation between data sets can hold others constant (partial correlation)", ((await p.textContent(".dlg")) || "").includes("Hold constant"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.70 (A30): matrix tools (an XY table: gridding)
  await reset();
  await p.click('.tabs button:text-is("Data")'); await p.click('.ribbon .rb:has-text("Reshape") + .rb.split'); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Matrix Tools")'); await p.waitForTimeout(200);
  const mtTxt = (await p.textContent(".dlg")) || "", mtOps = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  check("Data › Reshape ▾ › Matrix Tools grids scattered X, Y, Z on a table of points (0.4.70)", mtTxt.includes("X, Y and Z") && ["linear", "cubic", "nearest", "rbf"].every(v => mtOps.includes(v)) && !mtOps.includes("transpose"), JSON.stringify(mtOps));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.6.11 (A33, #122): Reshape ▾ › Change Table Type: an XY table becomes a many-variables table (a new one)
  await reset();
  await p.click('.tabs button:text-is("Data")'); await p.click('.ribbon .rb:has-text("Reshape") + .rb.split'); await p.waitForTimeout(100);
  await p.click('.menu button:has-text("Change Table Type")'); await p.waitForTimeout(200);
  const ctOpts = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  await p.selectOption(".dlg select", "multi"); await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const ct = (await ops()).find(o => o.ConvertTable)?.ConvertTable;
  check("Data › Reshape ▾ › Change Table Type makes a table of another type from the open one (0.6.11, #122)", JSON.stringify(ctOpts) === '["column","multi"]' && ct?.kind === "multi" && ct?.table === P.tables[0].id && ct.graph === null, JSON.stringify([ctOpts, ct]));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.68 (A28): reshaping tables
  await reset();
  await p.click('.tabs button:text-is("Data")'); await p.click('.ribbon .rb:has-text("Reshape")'); await p.waitForTimeout(200);
  const rsOps = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  check("Data › Reshape offers stack, split, reduce rows, remove duplicates and fill gaps (0.4.68)", ["stack", "split", "reduce", "dedupe", "fill"].every(v => rsOps.includes(v)) && !rsOps.includes("unstack"), JSON.stringify(rsOps));
  await p.selectOption('.dlg select:has(option[value="dedupe"])', "reduce"); await p.waitForTimeout(100);
  check("…reduce rows asks how and how many", ((await p.textContent(".dlg")) || "").includes("Average each block of"));
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const rsA = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
  check("…and adds a linked reshape of the table", rsA?.kind === "reshape" && rsA.options.op === "reduce", JSON.stringify(rsA));
  // 0.4.69 (A29): pivot, join, filter, row and column statistics
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await reset();
  await p.click('.tabs button:text-is("Data")'); await p.click('.ribbon .rb:has-text("Reshape")'); await p.waitForTimeout(200);
  const rs2 = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  check("Reshape also offers row and column statistics, pivot tables, joins and filters (0.4.69)", ["rowstats", "colstats", "pivot", "join", "filter"].every(v => rs2.includes(v)));
  await p.selectOption('.dlg select:has(option[value="join"])', "join"); await p.waitForTimeout(100);
  check("…a join asks for the other table and the key in each", ((await p.textContent(".dlg")) || "").includes("Choose a table") && ((await p.textContent(".dlg")) || "").includes("Match"));
  await p.selectOption('.dlg select:has(option[value="filter"])', "filter"); await p.waitForTimeout(100);
  const fsel = await p.$$('.dlg select:has(option[value="gt"])');
  await p.selectOption('.dlg select:has(option:text-is("Choose a column…"))', { index: 1 }); await p.fill('.dlg input[type=number] >> nth=0', "1.5"); await p.press('.dlg input[type=number] >> nth=0', "Tab"); await p.waitForTimeout(100);
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const flt = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
  check("…and a filter keeps its conditions", fsel.length === 2 && flt?.options.op === "filter" && flt.options.where?.[0]?.[2] === "1.5", JSON.stringify(flt?.options));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.67 (B49): more signal tools
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb:has-text("Signal")'); await p.waitForTimeout(200);
  const sigOps = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  check("Signal offers envelope, correlation, PSD, S/N, rise and fall, convolution and decimation (0.4.67)", ["envelope", "xcorr", "psd", "snr", "risefall", "convolve", "deconvolve", "decimate"].every(v => sigOps.includes(v)));
  await p.selectOption('.dlg select:has(option[value="deconvolve"])', "deconvolve"); await p.waitForTimeout(100);
  check("…deconvolution asks for the response and the noise", ((await p.textContent(".dlg")) || "").includes("Response") && ((await p.textContent(".dlg")) || "").includes("noise"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.65 (B48): several peaks at once
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb:has-text("Multi-peak Fit")'); await p.waitForTimeout(200);
  const mpTxt = (await p.textContent(".dlg")) || "";
  check("Multi-peak Fit offers eight shapes, one per peak, a shared width and the baseline in the fit (0.4.65)", (await p.$$eval(".dlg select option", os => os.map(o => o.value))).filter(v => ["gauss", "lorentz", "voigt", "pvoigt", "emg", "pearson7", "lognormal", "skewgauss"].includes(v)).length === 8
    && mpTxt.includes("Each peak's shape") && mpTxt.includes("Same width for all") && mpTxt.includes("Baseline in the fit"));
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const mp = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
  check("…and adds a peak analysis that fits them, found by the second derivative", mp?.kind === "peaks" && mp.options.fit === "gauss" && mp.options.find === "deriv", JSON.stringify(mp?.options));
  await p.keyboard.press("Escape");
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb.big:has-text("Test Chooser")');
  await p.waitForTimeout(150);
  await p.click('.chooser label:has-text("Whether groups differ")');
  await p.click('.chooser label:has-text("Three or more")');
  await p.click('.chooser label:has-text("No: different items")');
  await p.click('.chooser label:has-text("Yes, or n")');
  check("the Test Chooser recommends one-way ANOVA with Tukey", ((await p.textContent(".cans")) || "").includes("One-way ANOVA with Tukey"));
  await reset();
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(250);
  check("…and opens its options", ((await p.textContent(".dlg header")) || "").includes("One-way ANOVA"));
  // 0.4.27: both Brown-Forsythe versions offered, and a ? that explains each one-way ANOVA
  const anovaKinds = await p.$$eval('.dlg select:has(option[value="bfm"]) option', os => os.map(o => o.value)).catch(() => []);
  check("One-way ANOVA offers Brown-Forsythe and its Mehrotra version", anovaKinds.includes("bf") && anovaKinds.includes("bfm"), JSON.stringify(anovaKinds));
  // 0.5.9 (B53): comparisons without equal SDs
  await p.click('.dlg .ftabs button:text-is("Comparisons")'); await p.waitForTimeout(100);
  const corr = await p.$$eval(".dlg select option", os => os.map(o => o.value));
  check("One-way ANOVA offers Games-Howell, Tamhane's T2 and Dunnett's T3 (0.5.9)", ["gameshowell", "t2", "t3"].every(v => corr.includes(v)), JSON.stringify(corr));
  await p.click('.dlg .ftabs button:text-is("Model")'); await p.waitForTimeout(100);
  await p.click('.dlg .form label:has-text("ANOVA") .help'); await p.waitForTimeout(200);
  const hc = (await p.textContent(".dlg >> nth=-1").catch(() => "")) || "";
  check("…and its ? explains every choice", hc.includes("Which one-way ANOVA?") && hc.includes("Mehrotra") && hc.includes("Welch"), hc.slice(0, 120));
  await p.keyboard.press("Escape"); await p.waitForTimeout(150);
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const an = (await ops()).find(o => o.AddAnalysis);
  check("ANOVA on an XY table draws no brackets", an && an.AddAnalysis.analysis.kind === "anova" && an.AddAnalysis.overlay === false && an.AddAnalysis.analysis.options.posthoc === "tukey", JSON.stringify(an));
  await reset();
  await p.click('.ribbon .rb[title^="Multiple, logistic"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="logistic"])', "logistic");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const mr = (await ops()).find(o => o.AddAnalysis);
  check("Multiple regression adds a logistic model with an outcome, not drawn on the graph", mr && mr.AddAnalysis.analysis.kind === "multireg" && mr.AddAnalysis.analysis.options.model === "logistic" && mr.AddAnalysis.analysis.options.y === 0 && mr.AddAnalysis.overlay === false, JSON.stringify(mr));
  // 0.7.2 (PLAN-0.7.1): Descriptive statistics' Bayesian estimate
  await reset();
  await p.click('.tabs button:text-is("Analyze")').catch(() => {}); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Descriptive")'); await p.waitForTimeout(200);
  await p.click('.dlg label.chk:has-text("Bayesian estimate")'); await p.waitForTimeout(60);
  await p.click('.dlg label.chk:has-text("Tolerance interval for")'); await p.waitForTimeout(60);
  await p.fill('.dlg input[title^="The proportion of the population"]', "0.9"); await p.press('.dlg input[title^="The proportion of the population"]', "Tab");
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const bz = (await ops()).find(o => o.AddAnalysis);
  check("Descriptive statistics can add a tolerance interval with its proportion (0.7.7)", bz && bz.AddAnalysis.analysis.options.tol === true && bz.AddAnalysis.analysis.options.tolp === 0.9, JSON.stringify(bz && bz.AddAnalysis.analysis.options));
  check("Descriptive statistics can add the Bayesian estimate of the mean and SD (0.7.2)", bz && bz.AddAnalysis.analysis.kind === "describe" && bz.AddAnalysis.analysis.options.bayes === true, JSON.stringify(bz));
  // 0.7.1 (PLAN-0.7.1): the nonlinear model: your equation in several X variables, with starting values
  await reset();
  await p.click('.ribbon .rb[title^="Multiple, logistic"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="nonlinear"])', "nonlinear"); await p.waitForTimeout(80);
  const noStep = !(await p.$('.dlg select:has(option[value="backward"])'));
  await p.fill('.dlg input.mono', "log(Y) = b1 - b2*X1*exp(-b3*X2)"); await p.press('.dlg input.mono', "Tab");
  await p.fill('.dlg input[placeholder^="optional, e.g. b1=2"]', "b1=2, b2=0.0001"); await p.press('.dlg input[placeholder^="optional, e.g. b1=2"]', "Tab");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const nl = (await ops()).find(o => o.AddAnalysis);
  check("Multiple regression takes your equation in several X variables, with starting values (0.7.1)", noStep && nl && nl.AddAnalysis.analysis.options.model === "nonlinear" && nl.AddAnalysis.analysis.options.equation.startsWith("log(Y)") && nl.AddAnalysis.analysis.options.init.b2 === 0.0001, JSON.stringify(nl));
  await reset();
  await p.click('.ribbon .rb[title^="Group similar rows"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="kmeans"])', "kmeans");
  await p.fill('.dlg input[type="number"]', "4");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const cl = (await ops()).find(o => o.AddAnalysis);
  check("Clusters adds a k-means cluster analysis with four clusters", cl && cl.AddAnalysis.analysis.kind === "cluster" && cl.AddAnalysis.analysis.options.method === "kmeans" && cl.AddAnalysis.analysis.options.k === 4, JSON.stringify(cl));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Kaplan-Meier curves"]');
  await p.waitForTimeout(200);
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const sv = (await ops()).find(o => o.AddAnalysis);
  check("Survival adds a survival analysis", sv && sv.AddAnalysis.analysis.kind === "survival" && sv.AddAnalysis.overlay === false, JSON.stringify(sv));
  await reset();
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb[title^="Nested t-test"]');
  await p.waitForTimeout(200);
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const ne = (await ops()).find(o => o.AddAnalysis);
  check("Nested adds a nested t-test or ANOVA", ne && ne.AddAnalysis.analysis.kind === "nested" && ne.AddAnalysis.overlay === false, JSON.stringify(ne));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Find peaks"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="voigt"])', "gauss");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const pk = (await ops()).find(o => o.AddAnalysis);
  check("Peaks adds a peak analysis with a Gaussian fit, drawn on the graph", pk && pk.AddAnalysis.analysis.kind === "peaks" && pk.AddAnalysis.analysis.options.fit === "gauss" && pk.AddAnalysis.overlay === true, JSON.stringify(pk));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Fourier spectrum"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="lowpass"])', "lowpass");
  await p.fill('.dlg input[type="number"]', "2");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const sg = (await ops()).find(o => o.AddAnalysis);
  check("Signal adds a low-pass filter with its cut-off", sg && sg.AddAnalysis.analysis.kind === "signal" && sg.AddAnalysis.analysis.options.op === "lowpass" && sg.AddAnalysis.analysis.options.high === 2, JSON.stringify(sg));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Thermal analysis"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="tga"])', "tga");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const th = (await ops()).find(o => o.AddAnalysis);
  check("DSC / TGA adds a TGA analysis drawn on the graph", th && th.AddAnalysis.analysis.kind === "thermal" && th.AddAnalysis.analysis.options.mode === "tga" && th.AddAnalysis.overlay === true, JSON.stringify(th));
  await reset();
  // 0.6.40 (DP-003): DSC takes the sample's mass, for J/g when the heat flow is in W or mW
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Thermal analysis"]');
  await p.waitForTimeout(200);
  await p.fill('.dlg label:text-is("Sample mass") + span input', "5.2"); await p.press('.dlg label:text-is("Sample mass") + span input', "Tab");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const ds = (await ops()).find(o => o.AddAnalysis);
  check("DSC takes the sample's mass (0.6.40, DP-003)", ds && ds.AddAnalysis.analysis.options.mode === "dsc" && ds.AddAnalysis.analysis.options.mass === 5.2, JSON.stringify(ds?.AddAnalysis?.analysis?.options));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Fatigue: Basquin"]');
  await p.waitForTimeout(200);
  await p.fill('.dlg input[placeholder="none"]', "10000000");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const sn = (await ops()).find(o => o.AddAnalysis);
  check("S–N Curves adds a Basquin fit with run-outs", sn && sn.AddAnalysis.analysis.kind === "sn" && sn.AddAnalysis.analysis.options.runout === 10000000, JSON.stringify(sn));
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb[title^="Fit Z = f(X, Y)"]');
  await p.waitForTimeout(200);
  await p.selectOption('.dlg select:has(option[value="gauss"])', "gauss");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(200);
  const sf = (await ops()).find(o => o.AddAnalysis);
  check("Surface Fit adds a 2D Gaussian surface fit", sf && sf.AddAnalysis.analysis.kind === "surface" && sf.AddAnalysis.analysis.options.model === "gauss", JSON.stringify(sf));

  // 5b. Import: the file comes back from Python; headings with gaps mean replicates; one Import op.
  await p.click('.tabs button:text-is("Data")');
  await reset();
  await p.click('.ribbon .rb:has-text("Sort")');
  await p.waitForTimeout(150);
  await p.selectOption(".dlg select >> nth=1", "1");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  const so = (await ops()).find(o => o.Sort);
  check("Sort sends the column and the order", so && so.Sort.col === 0 && so.Sort.desc === true, JSON.stringify(so));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Column")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Column asks the shell for a column table", (await calls("new_table"))[0]?.kind === "column", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Grouped")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Grouped asks the shell for a grouped table", (await calls("new_table"))[0]?.kind === "grouped", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Many variables")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Many variables asks the shell for a table of many variables", (await calls("new_table"))[0]?.kind === "multi", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Survival")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Survival asks the shell for a survival table", (await calls("new_table"))[0]?.kind === "survival", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Nested")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Nested asks the shell for a nested table", (await calls("new_table"))[0]?.kind === "nested", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.dlg nav button:has-text("Worksheets and 3D")');
  await p.click('.galitem:has-text("Worksheet")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Worksheet asks the shell for a worksheet", (await calls("new_table"))[0]?.kind === "sheet", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("New Table")');
  await p.waitForTimeout(150);
  await p.click('.dlg nav button:has-text("Worksheets and 3D")');
  await p.click('.galitem:has-text("Matrix")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  check("New Table › Matrix asks the shell for a matrix", (await calls("new_table"))[0]?.kind === "matrix", JSON.stringify(await calls("new_table")));
  await reset();
  await p.click('.ribbon .rb:has-text("Several Files")');
  await p.waitForTimeout(150);
  check("Several Files asks the shell to import several runs", (await calls("import_files")).length === 1);
  // 0.6.7 (A32): an HDF5 file: its variables are listed, a coordinate is X, ticked variables are loaded
  {
    await p.evaluate(() => { const inv = window.__TAURI__.core.invoke; window.__inv3 = inv; window.__TAURI__.core.invoke = async (c, a) => c === "import_file" ? (window.__calls.push([c, a]), {
      name: "run", sheets: [], hdf: { format: "HDF5", attrs: { title: "Bench" }, vars: [
        { name: "sensors/time", shape: [5], units: "s", label: "time", dims: ["time"], coord: true, attrs: { units: "s" } },
        { name: "sensors/temp", shape: [5], units: "degC", label: "Temperature", dims: ["time"], coord: false, attrs: { units: "degC" } },
        { name: "sensors/cube", shape: [2, 2, 2], units: "", label: "cube", dims: [], coord: false, attrs: {} }] } }) : c === "import_vars" ? (window.__calls.push([c, a]), await inv("state")) : inv(c, a); });
    await reset();
    await p.click('.ribbon .rb:has-text("Import")'); await p.waitForTimeout(200);
    const dlg = (await p.textContent(".dlg").catch(() => "")) || "";
    const cube = await p.$eval('.hvars input[aria-label="sensors/cube"]', e => e.disabled).catch(() => null);
    const temp = await p.$eval('.hvars input[aria-label="sensors/temp"]', e => e.checked).catch(() => null);
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
    const iv = (await calls("import_vars"))[0];
    check("Import of an HDF5 file lists its variables and loads the ticked ones against the coordinate (0.6.7, A32)", dlg.includes("sensors/temp") && dlg.includes("degC") && cube === true && temp === true
      && JSON.stringify(iv?.vars) === '["sensors/temp"]' && iv?.x === "sensors/time" && iv?.name === "run" && !(await p.$(".dlg")), JSON.stringify([cube, temp, iv]));
    await p.evaluate(() => { window.__TAURI__.core.invoke = window.__inv3; });
  }
  await reset();
  await p.click('.ribbon .rb:has-text("Column Formula")');
  await p.waitForTimeout(150);
  check("Column Formula explains that formulas fill one-value data sets", ((await p.textContent("#toast")) || "").includes("one value per row") && !(await p.$(".dlg")));
  await p.click(".nav .nitem:nth-of-type(2)");
  await p.waitForTimeout(200);
  await p.click(".dhead .hc.st >> nth=0", { clickCount: 2 });
  await p.waitForTimeout(150);
  check("Format Data Set has units, a comment and a formula (off for replicates)", ((await p.textContent(".dlg")) || "").includes("Units") && await p.isDisabled(".dlg input.mono"));
  // 0.4.80 (#92): mean/SD/N data sets take three formulas
  await p.selectOption(".dlg select >> nth=0", "msn"); await p.waitForTimeout(100);
  const fph = await p.getAttribute(".dlg input.mono", "placeholder");
  check("…and on for mean, SD and N, as three formulas (0.4.80)", !(await p.isDisabled(".dlg input.mono")) && (fph || "").includes("mean, SD, N"), fph);
  await p.keyboard.press("Escape");
  check("column headings have no delete cross (deleting is in the right-click menu)", !(await p.$(".dhead .hdel")));
  await reset();
  const rz = await p.$(".dhead .hc.sub .rsz");
  const rb = await rz.boundingBox();
  await p.mouse.move(rb.x + 3, rb.y + 5); await p.mouse.down(); await p.mouse.move(rb.x + 63, rb.y + 5, { steps: 4 }); await p.mouse.up();
  await p.waitForTimeout(150);
  const ui = (await ops()).find(o => o.Ui);
  check("dragging a heading's edge saves the column's width in the project", ui && ui.Ui.key.startsWith("colw.") && Object.values(ui.Ui.value)[0] >= 120, JSON.stringify(ui));
  await p.keyboard.press("Escape");
  // 0.4.6 (#49): the data set's title row resizes too: its right edge is the set's last sub-column.
  await reset();
  {
    const subs = (await p.$$(".dhead .hset >> nth=0 >> .hc.sub")).length;
    const tz = await (await p.$(".dhead .hset .hc.st .rsz")).boundingBox();
    await p.mouse.move(tz.x + 3, tz.y + 5); await p.mouse.down(); await p.mouse.move(tz.x + 53, tz.y + 5, { steps: 4 }); await p.mouse.up();
    await p.waitForTimeout(150);
    const u2 = (await ops()).find(o => o.Ui);
    const keys = u2 ? Object.keys(u2.Ui.value).map(Number) : [];
    check("dragging a data set title's edge resizes its last sub-column", !!u2 && u2.Ui.key.startsWith("colw.") && keys.includes(1 + subs), JSON.stringify(u2) + " subs " + subs);
    await p.keyboard.press("Escape");
  }
  await reset();
  await p.click('.ribbon .rb:has-text("Import") >> nth=0');
  await p.waitForTimeout(250);
  check("Import guesses 2 replicates from the headings", (await p.inputValue('.dlg input[type=number]').catch(() => "")) === "2");
  await p.click('.dlg .btn.pri');
  await p.waitForTimeout(150);
  const im = (await ops()).find(o => o.Import);
  check("Import sends the rows, headings and replicates", im && im.Import.reps === 2 && im.Import.header === true && im.Import.rows.length === 3 && im.Import.rows[0][0] === "Strain", JSON.stringify(im));
  await p.keyboard.press("Escape");

  // 5c. Copy Picture goes through Rust (WebView2 blocks the browser clipboard).
  await p.click(".side button:nth-of-type(4)");
  await p.waitForTimeout(300);
  await reset();
  await p.click('.tabs button:text-is("Graph")');
  await p.click('.ribbon .rb:has-text("Copy Picture")');
  await p.waitForTimeout(150);
  check("Copy Picture asks the shell to copy the graph", (await calls("copy_graph")).length === 1);
  await reset();
  await p.click('.ribbon .rb:has-text("Styles")');
  await p.click('.menu button:has-text("Nature")');
  await p.waitForTimeout(150);
  const sty = (await ops()).find(o => o.GraphSet);
  check("Styles › Nature sets 7 pt Arial at 89 mm", sty && sty.GraphSet.settings.fontSize === 7 && sty.GraphSet.settings.width === 89, JSON.stringify(sty?.GraphSet?.settings));
  check("…a style's own settings are not counted as yours (0.4.74)", !(sty?.GraphSet.settings.mine ?? []).length, JSON.stringify(sty?.GraphSet.settings.mine));
  // 0.4.61 (tester): a .mplstyle file becomes a saved style and goes to the open graph
  await reset();
  await p.click('.ribbon .rb:has-text("Styles")');
  const sfc = p.waitForEvent("filechooser");
  p.once("dialog", d => d.accept("Journal"));
  await p.click('.menu button:has-text("Import .mplstyle File")');
  await (await sfc).setFiles({ name: "journal.mplstyle", mimeType: "text/plain", buffer: Buffer.from("font.size: 9\naxes.linewidth: 0.8\n") });
  await p.waitForTimeout(400);
  const ims = (await ops()).find(o => o.GraphSet)?.GraphSet.settings, imo = (await calls("set_options")).pop()?.opts;
  check("Styles › Import .mplstyle File saves the style and gives it to the graph", ims?.mplstyle?.includes("font.size: 9") && ims?.mplstyleName === "Journal" && imo?.styles?.Journal?.mplstyle?.includes("axes.linewidth"), JSON.stringify([ims?.mplstyleName, Object.keys(imo?.styles ?? {})]));
  await p.click('.ribbon .rb:has-text("Colour Schemes")');
  await p.waitForTimeout(150);
  check("Colour Schemes shows each scheme as colour-blind people see it", (await p.$$(".paltbl tbody tr")).length >= 10 && (await p.$$(".paltbl .swatches i")).length > 100);
  check("Colour Schemes sits beside the graph, fits without scrolling and labels the four colour-blind-safe schemes", !!(await p.$(".ov.dock .paltbl")) && (await p.$$(".paltbl .cbsafe")).length === 4
    && await p.evaluate(() => { const b = document.querySelector(".ov.dock .bd"); return b.scrollWidth <= b.clientWidth + 1; }));
  const hb = await p.evaluate(() => { const r = document.querySelector(".dlg header").getBoundingClientRect(); return [r.x + 60, r.y + 10]; });
  await p.mouse.move(hb[0], hb[1]); await p.mouse.down(); await p.mouse.move(hb[0] - 120, hb[1] + 40, { steps: 4 }); await p.mouse.up();
  check("a dialog moves by its title bar", await p.evaluate(() => document.querySelector(".dlg").style.transform.includes("translate(-120px")));
  await reset();
  await p.click('.paltbl tr:has-text("Viridis")');
  await p.waitForTimeout(150);
  check("choosing a scheme sets the graph's palette", (await ops()).find(o => o.GraphSet)?.GraphSet.settings.palette === "viridis");
  await p.click('.dlg .btn:has-text("Close")');
  await reset();
  p.once("dialog", d => d.accept("Yield point"));
  await p.click('.ribbon .rb:has-text("Annotation")');
  await p.click('.menu button:has-text("Text")');
  const gp = await p.evaluate(() => { const r = document.querySelector(".gpaper").getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await p.mouse.click(gp[0], gp[1]);
  await p.waitForTimeout(200);
  const note = (await ops()).find(o => o.GraphSet)?.GraphSet.settings.notes;
  check("Annotation › Text: a click adds a note in data units", note && note.length === 1 && note[0].text === "Yield point" && note[0].kind === "text" && Number.isFinite(note[0].x), JSON.stringify(note));
  check("the navigator shows graph thumbnails", !!(await p.$(".nthumbs .nthumb img")));

  // 6. Info sheet edits go to the engine; File › Print previews the graph page; Options line up.
  await p.click(".side button:nth-of-type(1)");
  await p.waitForTimeout(150);
  await reset();
  await p.fill(".infopage .opt:nth-of-type(3) input", "Dr Lee");
  await p.press(".infopage .opt:nth-of-type(3) input", "Tab");
  await p.waitForTimeout(150);
  const info = (await ops()).find(o => o.Info);
  check("Info sheet fields are saved in the project", info && info.Info.info.researcher === "Dr Lee", JSON.stringify(info));
  await p.click(".side button:nth-of-type(4)");
  await p.waitForTimeout(300);
  await p.keyboard.press("Control+p");
  await p.waitForTimeout(500);
  check("Print shows a page with the graph, header and footer", !!(await p.$(".pprev .ppage .pgraph img")) && !!(await p.$(".pprev .ppage .phead")));
  check("the printed caption says what the points show", ((await p.textContent(".pprev .pcap").catch(() => "")) || "").includes("mean ± SD"));
  await p.click('.bs aside button:has-text("Roadmap")');
  await p.waitForTimeout(200);
  check("the Roadmap lists every feature with its status", (await p.$$(".rmtbl tr")).length >= 90 && (await p.$$(".rmtbl .chip.ok")).length >= 50, String((await p.$$(".rmtbl .chip.ok")).length));
  await p.fill(".roadmap .find", "regression");
  await p.waitForTimeout(100);
  check("the Roadmap can be searched", (await p.$$(".rmtbl tr")).length >= 2 && (await p.$$(".rmtbl tr")).length < 10);
  // 0.3.2: the guide in three languages, downloaded by the shell.
  await p.click(".bs aside .back"); await p.waitForTimeout(200);
  await p.click('.tabs button:text-is("Help")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb.big:has-text("Guide")'); await p.waitForTimeout(200);
  check("Help › Guide offers English, 中文 and Français", (await p.$$eval(".guidecard b", bs => bs.map(b => b.textContent).join(","))) === "English,中文,Français");
  await reset();
  await p.click('.guidecard:has-text("Français")'); await p.waitForTimeout(200);
  check("choosing Français asks the shell for the French guide", JSON.stringify(await calls("guide")) === JSON.stringify([{ lang: "fr" }]), JSON.stringify(await calls("guide")));
  await p.keyboard.press("Escape");
  await p.click(".tabs .file"); await p.waitForTimeout(200);
  await p.click('.bs aside button:has-text("Roadmap")'); await p.waitForTimeout(200);
  await p.click('.bs aside button:has-text("Options")');
  await p.waitForTimeout(200);
  const optRows = await p.evaluate(() => [...document.querySelectorAll(".options .opt")].map(o => o.children.length));
  check("Options: every row has a name and a control", optRows.length > 10 && optRows.every(n => n === 2), JSON.stringify(optRows));
  // 0.4.9 (#46): a style for every new graph, chosen from the built-in and your own styles
  await reset();
  await p.selectOption('.options .opt:has-text("Style for new graphs") select', "Black bars"); await p.waitForTimeout(100);
  await p.click('.options button:has-text("Save options")'); await p.waitForTimeout(200);
  const nso = (await calls("set_options")).pop()?.opts;
  check("Options › Style for new graphs saves the style's settings, data-set look included", nso && nso.newStyle === "Black bars" && nso.newLook?.setLook?.errColor === "#000000", JSON.stringify(nso && [nso.newStyle, nso.newLook]));
  await p.click(".bs aside .back");

  // 7. A results sheet: tables, the answer, checks and methods; outliers would offer to exclude.
  await p.click('.nav .nitem:has-text("Growth fit")');
  await p.waitForTimeout(300);
  check("the results sheet shows the summary tables", (await p.$$(".rview .rtable")).length >= 2);
  check("the Explain panel gives the answer and the checks", ((await p.textContent(".explain .ans")) || "").includes("slope") && (await p.$$(".explain .checks li")).length >= 1);
  check("residual plots are shown", (await p.$$(".rplots img")).length >= 1);
  // 0.4.36 (full check, step 4): the sheet shows the engine's text exactly, and after quick edits only the newest reply
  const shownRows = await p.$$eval(".rview .rtable tbody tr", trs => trs.map(tr => [...tr.querySelectorAll("td")].map(td => td.textContent)));
  const engineRows = lin.result.tabs[0].tables.flatMap(t => t.rows.map(r => r.map(String)));
  check("the results sheet shows every value exactly as the engine gives it", shownRows.length > 0 && JSON.stringify(shownRows) === JSON.stringify(engineRows), JSON.stringify([shownRows.length, engineRows.length, shownRows[0], engineRows[0]]));
  // 0.6.41 (DP-011): a rounded number's full value in its tooltip, and Copy full precision beside Copy
  const full = await p.$$eval(".rview .rtable tbody td[title]", tds => tds.map(td => [td.textContent, td.title]).filter(([s, t]) => /^-?\d/.test(t) && t.length > s.length));
  check("a rounded result's full value shows in its tooltip, with Copy full precision (0.6.41, DP-011)", full.length > 0 && (await p.$$('.rview .rtt button:text-is("Copy full precision")')).length > 0, JSON.stringify(full.slice(0, 3)));
  await p.evaluate(() => {
    const inv = window.__TAURI__.core.invoke; window.__inv0 = inv; let rev = 100, first = true;
    window.__TAURI__.core.invoke = async (c, a) => {
      if (c === "history") { const s = await inv(c, a); return { ...s, rev: ++rev }; }
      if (c === "result") { const x = await inv(c, a); if (first) { first = false; await new Promise(r => setTimeout(r, 400)); return { ...x, answer: "STALE ANSWER" }; } return x; }
      return inv(c, a);
    };
  });
  const asked0 = (await calls("result")).length;
  await p.keyboard.press("Control+z"); await p.waitForTimeout(40); await p.keyboard.press("Control+z"); await p.waitForTimeout(800);
  check("an edit asks the engine for the result again", (await calls("result")).length >= asked0 + 2, String((await calls("result")).length - asked0));
  check("…and a slower earlier reply does not replace the newer result", !((await p.textContent(".explain .ans")) || "").includes("STALE"), (await p.textContent(".explain .ans")) || "");
  await p.evaluate(() => { window.__TAURI__.core.invoke = window.__inv0; });
  await reset();
  await p.click('.explain .btn:has-text("Copy methods text")');
  await p.waitForTimeout(100);
  check("Copy methods text uses the Windows clipboard", ((await calls("copy_text"))[0]?.text || "").includes("least squares"));
  // 0.4.38 (#73): on the Analyze tab, analyses that do not fit the open (XY) table are greyed out and say what they need
  await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=0'); await p.waitForTimeout(200);  // the table (the first "Growth")
  await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
  const dimOf = (l) => p.$eval(`.ribbon .rb:has(span:text-is("${l}"))`, b => b.classList.contains("dim")).catch(() => null);
  check("Analyze tab: Two-way ANOVA greyed out on an XY table, Linear Regression not", (await dimOf("Two-way ANOVA")) === true && (await dimOf("Linear Regression")) === false, JSON.stringify([await dimOf("Two-way ANOVA"), await dimOf("Linear Regression")]));
  const tip = (await p.getAttribute('.ribbon .rb:has(span:text-is("Two-way ANOVA"))', "title")) || "";
  check("…its tooltip keeps what it does and adds what it is meant for", tip.includes("meant for a grouped table") && tip.split("\n").length === 2, tip);
  await p.click('.ribbon .rb:has(span:text-is("Two-way ANOVA"))'); await p.waitForTimeout(250);
  const said = (await p.textContent("#toast").catch(() => "")) || "";
  check("…and clicking it says so, then still opens it", said.includes("meant for a grouped table") && (await p.$$(".dlg")).length >= 1, said);
  for (let i = 0; i < 4 && (await p.$$(".dlg")).length; i++) { await p.evaluate(() => document.querySelector(".dlg header button.x")?.click()); await p.waitForTimeout(150); }
  // 0.4.44: AI Link: Tools › AI Link opens the three steps; turning it on shows the mark; the assistant's change redraws and says what it did
  await p.click('.tabs button:text-is("Tools")'); await p.waitForTimeout(80);
  await p.click('.ribbon .rb:has(span:text-is("AI Link"))'); await p.waitForTimeout(200);
  check("AI Link opens its dialog with three steps", (await p.$$(".dlg .ailink-step")).length === 3, String((await p.$$(".dlg .ailink-step")).length));
  await p.click('.dlg .ailink-step button:text-is("Turn on")'); await p.waitForTimeout(150);
  check("…Turn on switches the link on and marks the status bar", (await calls("ai_link"))[0]?.on === true && !!(await p.$(".status .aion")));
  await p.click('.dlg .ailink-step button:text-is("Add to Claude Desktop")'); await p.waitForTimeout(150);
  check("…Add to Claude Desktop saves the extension", (await calls("ai_add_to_claude")).length === 1 && ((await p.textContent(".dlg .ailink")) || "").includes("Datum Plot.mcpb"));
  for (let i = 0; i < 3 && (await p.$$(".dlg")).length; i++) { await p.evaluate(() => document.querySelector(".dlg header button.x")?.click()); await p.waitForTimeout(150); }
  await p.evaluate(async () => { const st = structuredClone(await window.__TAURI__.core.invoke("state")); st.project.tables[0].name = "Renamed by AI"; window.__ev["ai-change"]({ payload: { out: st, tool: "rename_item" } }); });
  await p.waitForTimeout(200);
  check("an assistant's change redraws the window and says what it did", ((await p.textContent(".nav")) || "").includes("Renamed by AI") && ((await p.textContent("#toast")) || "").includes("renamed an item"), (await p.textContent("#toast").catch(() => "")) || "");
  await p.evaluate(async () => { const st = await window.__TAURI__.core.invoke("state"); window.__ev["ai-change"]({ payload: { out: st, tool: "undo" } }); });
  await p.waitForTimeout(150);
  check("…the window tells the link what it shows", (await calls("ai_view_state")).some(a => a.state && a.state.section));
  // 8. 0.2.1: a "?" beside a tool opens its card; Help › What Is This Tool? lists every card.
  await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(80);
  await p.click(".ribbon .grp .cap:text-is('Regression') .help"); await p.waitForTimeout(150);
  check("? beside Regression opens its card", ((await p.textContent(".dlg header")) || "").includes("Regression") && ((await p.textContent(".dlg .helpcard")) || "").includes("How to use it"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(80);
  check("the card closes with Escape", !(await p.$(".dlg .helpcard")));
  await p.click('.tabs button:text-is("Help")'); await p.waitForTimeout(80);
  {  // 0.5.23 (#103): a big button's name takes two lines at most, so the group's name below stays in view
    await p.waitForTimeout(100);
    const ln = await p.evaluate(() => { const s = [...document.querySelectorAll(".ribbon .rb.big > span")].find(e => e.textContent.includes("Check Embedded Graphs")); return s ? s.offsetHeight / (parseFloat(getComputedStyle(s).lineHeight) || 13) : 0; });
    check("Help › Check Embedded Graphs has a name of two lines, not three (0.5.23)", ln > 0.5 && ln < 2.5, String(ln));
  }
  await p.click(".ribbon button[title*='Every tool explained']"); await p.waitForTimeout(150);
  await p.getByText("Navigator", { exact: true }).click(); await p.waitForTimeout(150);
  check("What Is This Tool? opens a card from the list", ((await p.textContent(".dlg .helpcard")) || "").includes("data tables → results → graphs"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(80);
  await p.click(".nhead .help"); await p.waitForTimeout(150);
  check("? in the navigator opens its card", ((await p.textContent(".dlg header")) || "").includes("Navigator"));
  await p.keyboard.press("Escape");
  // 8b. 0.2.11: page layouts.
  await p.click('.nav .nitem:has-text("Figure 1")');
  await p.waitForTimeout(300);
  check("a layout shows its page with a box per item", (await p.$$(".lpaper .litem")).length === 2 && !!(await p.$(".lpaper img.gimg")));
  await reset();
  const lb = await p.evaluate(() => { const r = document.querySelector(".lpaper .litem").getBoundingClientRect(); return [r.left + 30, r.top + 30]; });
  await p.mouse.move(lb[0], lb[1]); await p.mouse.down(); await p.mouse.move(lb[0] + 40, lb[1] + 20, { steps: 4 }); await p.mouse.up();
  await p.waitForTimeout(150);
  const ls = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
  check("dragging a panel moves it in whole millimetres", ls && ls.items[0].x > 0 && Number.isInteger(ls.items[0].x) && ls.items[0].y === 0, JSON.stringify(ls?.items?.[0]));
  // 0.4.54 (I10): Layout Tools › Arrange while a layout is open
  check("an open layout shows the Layout Tools › Arrange tab", !!(await p.$('.ctxgrp:has-text("Layout Tools") button:text-is("Arrange")')));
  await p.click('.ctxgrp button:text-is("Arrange")'); await p.waitForTimeout(150);
  await p.click(".lpaper .litem >> nth=0", { position: { x: 30, y: 30 } }); await p.waitForTimeout(100); await reset();
  await p.click('.ribbon .rb:has-text("Right")'); await p.waitForTimeout(150);
  const la = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
  check("…whose Align to Page › Right puts the selected panel at the page's right edge", la && Math.abs(la.items[0].x + la.items[0].w - la.width) < 1.01, JSON.stringify(la && [la.items[0].x, la.items[0].w, la.width]));
  // 0.4.77 (#90): the panels' order (and so their letters) from a graph panel's right-click menu
  await reset();
  const lb2 = await p.evaluate(() => { const r = document.querySelector(".lpaper .litem").getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await p.mouse.click(lb2[0], lb2[1], { button: "right" }); await p.waitForTimeout(150);
  const pm = (await p.textContent(".menu").catch(() => "")) || "";
  await p.click('.menu button:has-text("Letters by Position")'); await p.waitForTimeout(150);
  check("a graph panel's menu orders the panels and their letters (0.4.77)", pm.includes("Earlier in Order") && pm.includes("Later in Order") && ((await p.textContent("#toast")) || "").includes("already follow"), pm);
  // 0.4.58 (tester): Ctrl+= and Ctrl+0 zoom the layout page
  await p.click(".lpage", { position: { x: 5, y: 5 } }); await p.keyboard.press("Control+="); await p.waitForTimeout(100);
  const lz = (await p.textContent(".lbar")) || "";
  await p.keyboard.press("Control+0"); await p.waitForTimeout(100);
  check("Ctrl+= zooms the layout page, Ctrl+0 goes back to 100 %", lz.includes("115%") && ((await p.textContent(".lbar")) || "").includes("100%"), lz.slice(-60));
  // 0.6.4 (#120): Linked Cursor shows that it is on, and over a real page the same X is marked and read on the graph
  {
    await p.evaluate(pg => { const inv = window.__TAURI__.core.invoke; window.__inv1 = inv; window.__TAURI__.core.invoke = async (c, a) => (c === "render_page" ? pg : inv(c, a)); }, page0);
    await p.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await p.waitForTimeout(200); await p.click('.nav .nitem:has-text("Figure 1")'); await p.waitForTimeout(400);
    await p.click('.lbar button:has-text("Linked Cursor")'); await p.waitForTimeout(150);
    const onCls = await p.$eval('.lbar button:has-text("Linked Cursor")', b => b.classList.contains("on") && b.getAttribute("aria-pressed") === "true").catch(() => false);
    const box = page0.cursors[0].box, pr = await p.evaluate(() => { const r = document.querySelector(".lpaper").getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
    await p.mouse.move(pr[0] + pr[2] * (box[0] + 0.5 * (box[2] - box[0])), pr[1] + pr[3] * (box[1] + 0.5 * (box[3] - box[1])), { steps: 3 }); await p.waitForTimeout(150);
    const read = (await p.textContent(".lcread").catch(() => "")) || "";
    check("Linked Cursor shows that it is on, and over a page's graph marks and reads the same X (0.6.4, #120)", onCls && !!(await p.$(".lcline")) && read.includes("X =") && read.includes("Wild type"), JSON.stringify([onCls, read.slice(0, 80), page0.cursors.length]));
    await p.click('.lbar button:has-text("Linked Cursor")'); await p.mouse.move(5, 5);
    await p.evaluate(() => { window.__TAURI__.core.invoke = window.__inv1; });
  }
  // 0.6.6 (#118, #121): the layout's Font ▾ (its font, and the same font for every graph); moving a panel redraws no graph
  {
    await reset();
    await p.click('.lbar button:has-text("Font ▾")'); await p.waitForTimeout(100);
    const fm = (await p.textContent(".menu").catch(() => "")) || "";
    await p.click('.menu button:has-text("Georgia")'); await p.waitForTimeout(150);
    const lf = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
    await reset();
    await p.click('.lbar button:has-text("Font ▾")'); await p.click('.menu button:has-text("Same font for all graphs")'); await p.waitForTimeout(150);
    const lo = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
    await reset();
    await p.click('.lbar button:has-text("Font ▾")'); await p.click('.menu button:has-text("Font Size")'); await p.waitForTimeout(100);
    await p.click('.menu button:has-text("14 pt")'); await p.waitForTimeout(150);
    const lz = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
    await reset();
    await p.click('.lbar button:has-text("Font ▾")'); await p.click('.menu button:has-text("Font Size")'); await p.waitForTimeout(100);
    await p.click('.menu button:has-text("Same size for all graphs")'); await p.waitForTimeout(150);
    const lsz = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout;
    check("the layout's Font ▾ › Font Size sets its size, and the same size for all graphs (0.6.17, #118)", lz?.fontSize === 14 && lsz?.oneSize === true, JSON.stringify([lz?.fontSize, lsz?.oneSize]));
    check("the layout's Font ▾ sets its font and the same font for all graphs (0.6.6, #118)", fm.includes("Same font for all graphs") && lf?.font === "Georgia" && lo?.oneFont === true, JSON.stringify([lf?.font, lo?.oneFont]));
    // as the real shell does, every change comes back with a new revision (before 0.6.6 every graph was redrawn on it)
    await p.evaluate(() => { const inv = window.__TAURI__.core.invoke; window.__inv2 = inv; let rv = 1000; window.__TAURI__.core.invoke = async (c, a) => { const r = await inv(c, a); return c === "apply" && r && r.project ? { ...r, rev: ++rv } : r; }; window.__calls = window.__calls.filter(x => x[0] !== "render"); });
    await reset();
    const b0 = await p.evaluate(() => { const r = document.querySelector(".lpaper .litem").getBoundingClientRect(); return [r.left + 30, r.top + 30]; });
    await p.mouse.move(b0[0], b0[1]); await p.mouse.down(); await p.mouse.move(b0[0] + 30, b0[1] + 10, { steps: 3 }); await p.mouse.up(); await p.waitForTimeout(300);
    const rendersAfter = await p.evaluate(() => window.__calls.filter(x => x[0] === "render").length);
    const rw = await p.evaluate(() => JSON.stringify(window.__calls.filter(x => x[0] === "render").map(x => x[1])).slice(0, 600));
    check("…and moving a panel redraws no graph or thumbnail, only the page (0.6.6, #121)", rendersAfter === 0 && !!(await ops()).find(o => o.LayoutSet), rw);
    await p.evaluate(() => { window.__TAURI__.core.invoke = window.__inv2; });
  }
  // 0.5.23 (#109): Add Text opens the Text dialog: size, rotation, font
  await p.click('.ctxgrp button:text-is("Arrange")'); await p.waitForTimeout(100); await reset();
  await p.click('.ribbon .rb:has-text("Add Text")'); await p.waitForTimeout(150);
  const txd = (await p.textContent(".dlg .ltext").catch(() => "")) || "";
  await p.fill(".dlg .ltext input >> nth=0", "12"); await p.press(".dlg .ltext input >> nth=0", "Tab");
  await p.fill(".dlg .ltext input >> nth=1", "90"); await p.press(".dlg .ltext input >> nth=1", "Tab");
  await p.selectOption(".dlg .ltext select", "Georgia"); await p.waitForTimeout(80);
  await p.click(".dlg:has(.ltext) .btn.pri"); await p.waitForTimeout(200);
  const tx = (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout.items.filter(i => i.kind === "text").pop();  // the new one (the page has a caption already)
  check("Add Text sets the text's size, rotation and font (0.5.23)", txd.includes("Rotation") && tx?.size === 12 && tx?.angle === 90 && tx?.font === "Georgia" && tx?.text.startsWith("Figure 1"), JSON.stringify(tx));
  p.once("dialog", d => d.accept());
  await reset();
  await p.click('.nav .nitem:has-text("Figure 1")', { button: "right" }); await p.waitForTimeout(150);
  const lmenu = (await p.textContent(".menu")) || "";
  check("a layout's right-click menu copies, exports and deletes it", lmenu.includes("Copy Picture") && lmenu.includes("Export") && lmenu.includes("Delete"), lmenu);
  await p.click('.menu button:has-text("Delete")'); await p.waitForTimeout(250);
  check("Delete deletes a layout", JSON.stringify((await ops()).find(o => o.Delete)) === JSON.stringify({ Delete: { id: 98 } }), JSON.stringify(await ops()));
  await p.click('.nav .nthumbs >> nth=0', { button: "right" }); await p.waitForTimeout(150);
  check("a graph's preview has the same menu as its name", ((await p.textContent(".menu")) || "").includes("New Layout with This Graph"));
  await p.keyboard.press("Escape");
  await p.click('.nav .nhead:has-text("Graphs") button:has-text("＋")'); await p.waitForTimeout(150);
  const gmenu = (await p.textContent(".menu")) || "";
  check("the Graphs + offers a new graph of each table", gmenu.includes("New Graph of “Growth”"), gmenu);
  await p.keyboard.press("Escape");
  await p.click('.nav .nitem:has-text("Figure 1")'); await p.waitForTimeout(300);
  await reset();
  await p.click(".lpaper .litem >> nth=0", { button: "right" });
  await p.click('.menu button:has-text("Hide X Axis Title")');
  await p.waitForTimeout(150);
  check("a panel can drop its X axis title (stacked panels)", (await ops()).find(o => o.LayoutSet)?.LayoutSet.layout.items[0].hideX === true);
  await reset();
  await p.click('.tabs button:text-is("Layout")');
  await p.click('.ribbon .rb.big:has-text("New Layout")');
  await p.waitForTimeout(150);
  const al = (await ops()).find(o => o.AddLayout)?.AddLayout.layout;
  check("New Layout starts with the project's graphs", al && al.items.length === Math.min(4, P.graphs.length + 1) /* the page adds "Growth copy" */ && al.items[0].graph === P.graphs[0].id, JSON.stringify(al));
  await reset();
  await p.click('.ribbon .rb.big:has-text("Poster")');
  await p.waitForTimeout(200);
  const po = (await ops()).find(o => o.AddLayout)?.AddLayout.layout;
  check("Poster makes an A0 page with a big title and the graphs", po && po.width === 841 && po.height === 1189 && po.items[0].kind === "text" && po.items[0].size === 72 && po.items.some(i => i.kind === "graph"), JSON.stringify(po));
  // 9. 0.2.10: users' requests.
  await p.click(".nav .nitem:nth-of-type(2)");
  await p.waitForTimeout(200);
  await p.click('.tabs button:text-is("Data")');
  await reset();
  await p.click('.ribbon .rb:has-text("Remove Data Set")');
  await p.waitForTimeout(150);
  await p.click(".dlg label.chk >> nth=1");
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(150);
  const rm = (await ops()).find(o => o.Batch);
  check("Remove Data Set deletes the ticked data sets", rm && rm.Batch.length === 1 && rm.Batch[0].SetDef.k === 1 && rm.Batch[0].SetDef.set === null, JSON.stringify(rm));
  await p.evaluate(() => { window.__newTableReturns = true; });
  await p.click(".tabs .file");
  await p.waitForTimeout(150);
  await p.click('.bs aside button:has-text("New")');
  await p.waitForTimeout(150);
  await p.click('.galitem:has-text("Column")');
  await p.click(".dlg .btn.pri");
  await p.waitForTimeout(300);
  check("creating a table from the File page closes it and shows the table", !(await p.$(".bs")) && !!(await p.$(".dgrid")));
  // 0.3.7: an XY graph can be a waterfall.
  await p.click('.nav .nitem:has-text("Growth") >> nth=-1'); await p.waitForTimeout(300);
  await p.click('.tabs button:text-is("Graph")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Graph Style")'); await p.waitForTimeout(150);
  check("Graph Style offers a waterfall for an XY graph", ((await p.textContent(".menu").catch(() => "")) || "").includes("Waterfall"));
  await reset();
  await p.click('.menu button:has-text("Waterfall")'); await p.waitForTimeout(200);
  check("choosing Waterfall sets the graph's style", (await ops()).find(o => o.GraphSet)?.GraphSet.settings.column === "waterfall");
  // 0.3.6: Multiple t-tests open with their correction and threshold.
  await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Multiple t-tests")'); await p.waitForTimeout(300);
  check("Multiple t-tests offer the false discovery rate and a threshold", ((await p.textContent(".dlg").catch(() => "")) || "").includes("Correct for many rows") && ((await p.textContent(".dlg")) || "").includes("Benjamini-Hochberg"));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.3.9: the new analyses are in the gallery and their options open.
  await p.click('.tabs button:text-is("Analyze")'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb:has-text("Analyze…")'); await p.waitForTimeout(300);
  // 0.4.22 (#61): the analysis chosen earlier comes first, under Recently used
  const recentA = await p.$$eval(".anitems .angroup", gs => gs.map(g => g.textContent));
  check("Analyze Data lists the analyses used recently first", recentA[0] === "Recently used" && ((await p.textContent(".anitems")) || "").includes("Descriptive statistics"), JSON.stringify(recentA.slice(0, 2)));
  const gal = (await p.textContent(".dlg .anitems")) || "";
  check("the Analyze window offers Three-way ANOVA and ANCOVA", gal.includes("Three-way ANOVA") && gal.includes("ANCOVA"), gal.slice(0, 200));
  check("the Analyze window offers wavelets and spectrograms (0.4.0)", gal.includes("Wavelets and spectrograms"));
  await p.dblclick('.dlg .anitem:has-text("ANCOVA")'); await p.waitForTimeout(400);
  check("double-clicking ANCOVA opens its options and closes the Analyze window", JSON.stringify(await p.$$eval(".dlg header", hs => hs.map(h => h.textContent.replace(/[?×]/g, "")))) === '["ANCOVA"]');
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  // 0.4.31: the ROC curve's AUC confidence interval, two methods with a ?
  await p.click('.tabs button:text-is("Analyze")'); await p.click('.ribbon .rb:has-text("Analyze…")'); await p.waitForTimeout(250);
  await p.fill(".dlg .ansearch", "ROC curve"); await p.keyboard.press("Enter"); await p.waitForTimeout(300);
  if ((await p.textContent(".dlg").catch(() => "")).includes("Make Another")) { await p.click('.dlg button:has-text("Make Another")'); await p.waitForTimeout(250); }
  const aucOpts = await p.$$eval('.dlg select:has(option[value="hanley"]) option', os => os.map(o => o.value)).catch(() => []);
  check("ROC offers DeLong (first) and Hanley & McNeil for the AUC's CI", aucOpts[0] === "delong" && aucOpts.includes("hanley"), JSON.stringify(aucOpts));
  await p.click('.dlg .form label:has-text("CI of the AUC") .help'); await p.waitForTimeout(200);
  const ah = (await p.textContent(".dlg >> nth=-1").catch(() => "")) || "";
  check("…and its ? explains both", ah.includes("DeLong") && ah.includes("Hanley"), ah.slice(0, 100));
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  for (let i = 0; i < 4 && (await p.$$(".dlg")).length; i++) { await p.evaluate(() => document.querySelector(".dlg header button.x")?.click()); await p.waitForTimeout(150); }
  // 0.3.10: New Design asks the shell for the factorial table.
  await reset();
  await p.click('.tabs button:text-is("Modules")'); await p.click('.ribbon .rb:has-text("New Design")'); await p.waitForTimeout(200);
  check("New Design counts the runs", ((await p.textContent(".dlg").catch(() => "")) || "").includes("8 runs"));
  await p.click('.dlg .btn.pri'); await p.waitForTimeout(300);
  check("New Design asks the shell for a 3-factor full factorial", JSON.stringify(await calls("new_design")) === JSON.stringify([{ factors: 3, half: false, reps: 1, centers: 0 }]), JSON.stringify(await calls("new_design")));
  // 0.3.11: the X column can hold dates.
  await p.click('.nav .nitem >> nth=1'); await p.waitForTimeout(300);
  await reset();
  await p.click(".dhead .hc.xh", { button: "right" }); await p.waitForTimeout(200);
  check("right-clicking the X heading offers numbers or dates", ((await p.textContent(".dlg").catch(() => "")) || "").includes("Format X Column"));
  await p.selectOption(".dlg select", "date"); await p.waitForTimeout(100);
  check("dates are shown as 5 Nov 2026 by default", ((await p.textContent(".dlg").catch(() => "")) || "").includes("Nov 2026"));
  await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
  const xf = (await ops()).find(o => o.XFormat);
  check("OK asks the engine to make the X column dates", xf && xf.XFormat.format === "date" && xf.XFormat.table === P.tables[0].id, JSON.stringify(xf));
  // 0.3.12 (testers): Enter in a rename box keeps the new name (it used to close the window first).
  await reset();
  await p.dblclick(".tname"); await p.waitForTimeout(200);
  await p.fill(".dlg input", "Renamed by Enter"); await p.keyboard.press("Enter"); await p.waitForTimeout(250);
  const rn = (await ops()).find(o => o.TableSet);
  check("Enter in a rename box saves the new name and closes the window", rn && rn.TableSet.value === "Renamed by Enter" && (await p.$$(".dlg")).length === 0, JSON.stringify(rn));
  // 0.3.17 (#9): on a laptop-sized window, groups fold into labelled buttons that open their commands.
  await p.setViewportSize({ width: 1092, height: 589 }); await p.waitForTimeout(300);
  await p.click('.tabs button:text-is("Graph")'); await p.waitForTimeout(300);
  const folded = await p.$$eval('.ribbon .grp[data-fit="fold"] .gfold', bs => bs.map(b => b.textContent.trim()));
  check("a narrow window folds ribbon groups into named buttons, and nothing spills over", folded.length > 0 && folded.every(t => t.length > 2) && await p.evaluate(() => { const r = document.querySelector(".ribbon"); return r.scrollWidth <= r.clientWidth + 1; }), JSON.stringify(folded));
  await p.click('.ribbon .grp[data-fit="fold"] .gfold >> nth=0'); await p.waitForTimeout(200);
  check("a folded group opens its commands with their names", await p.evaluate(() => { const i = document.querySelector('.ribbon .grp.open > .items'); return !!i && getComputedStyle(i).display !== "none" && i.textContent.trim().length > 5; }));
  await p.keyboard.press("Escape"); await p.mouse.click(5, 400); await p.waitForTimeout(100);
  await p.setViewportSize({ width: 1440, height: 900 }); await p.waitForTimeout(300);
  // 0.3.3: the window names file types, never other companies' products.
  const brands = new RegExp(BRANDS.source);
  let named = [];
  for (const t of ["Data", "Analyze", "Graph", "Layout", "Tools", "View", "Help"]) {
    await p.click(`.tabs button:text-is("${t}")`); await p.waitForTimeout(60);
    named = named.concat(await p.$$eval(".ribbon .rb", (bs, re) => bs.map(b => `${b.textContent} ${b.title}`).filter(x => new RegExp(re).test(x)), brands.source));
  }
  check("no ribbon button names another company's product", named.length === 0, named.join(" | "));
  // 0.3.19: started by a document, the window opens on the embedded graph with its bar and Update (not on Home).
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      const st = { ...f.state, embedded: "the test document" };
      const m = { state: st, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "t", render: rd, recovery: null, startup_file: null };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c) => (c in m ? m[c] : null) }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    check("a window started by a document shows its graph, not Home", !(await q.$(".bs")) && !!(await q.$(".gview")), String(!!(await q.$(".bs"))));
    check("…with the editing bar and Update", ((await q.textContent(".embedbar").catch(() => "")) || "").includes("the test document") && !!(await q.$('.ribbon .rb:has-text("Update Document")')) || !!(await q.$('.embedbar .btn')));
    await q.close();
  }
  // 0.4.2 (#39, #42, #43): Format Graph lists the analyses it can show; symbols have their own Filled; error-bar colour.
  {
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    await p.click('.tabs button:text-is("View")'); await p.waitForTimeout(150); await p.click('.ribbon .rb:has-text("Graphs")'); await p.waitForTimeout(300);
    await p.click('.tabs button:text-is("Graph")'); await p.waitForTimeout(80);
    await p.click('.ribbon .rb:has-text("Format Axes")'); await p.waitForTimeout(250);
   
    await p.click('.dlg .dtabs button:text-is("Graph")'); await p.waitForTimeout(100);
    const txt = (await p.textContent(".dlg")) || "";
    check("Format Graph › Graph lists the analyses it can show", txt.includes("Show Growth fit"), txt.slice(0, 300));
    await reset();
    await p.click('.dlg label:has-text("Show Growth fit")'); await p.waitForTimeout(100);
    const ov = (await ops()).find(o => o.Overlay);
    check("…and ticking one sends Overlay for this graph", !!ov && ov.Overlay.analysis === 99, JSON.stringify(ov));
    // 0.4.13 (#55): text sizes of their own, and the X labels' angle
    await reset();
    await p.fill('.dlg .textsizes input >> nth=0', "14"); await p.press('.dlg .textsizes input >> nth=0', "Tab"); await p.waitForTimeout(150);
    const ts = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Format Graph › Graph sets the title's own size", ts?.titleSize === 14, JSON.stringify(ts && [ts.titleSize, ts.axisTitleSize]));
    // 0.4.14 (#56): the graph's name as the title, and a subtitle
    await reset();
    await p.click('.dlg label:has-text("Use the graph\'s name")'); await p.waitForTimeout(150);
    const tn = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Use the graph's name sets the title from the name", tn?.titleFromName === true, JSON.stringify(tn && [tn.titleFromName, tn.title]));
    await reset();
    await p.fill('.dlg input[placeholder^="Optional, smaller"]', "n = 3"); await p.press('.dlg input[placeholder^="Optional, smaller"]', "Tab"); await p.waitForTimeout(150);
    const sb = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("…and a subtitle", sb?.subtitle === "n = 3", JSON.stringify(sb?.subtitle));
    // 0.4.59 (tester): the axis lines' width and the ticks' length and width
    await reset();
    const lt = '.dlg .textsizes >> nth=1 >> input >> nth=0';
    await p.fill(lt, "2.5"); await p.press(lt, "Tab"); await p.waitForTimeout(150);
    const lw = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Format Graph › Graph sets the axis lines' width", lw?.axisWidth === 2.5 && ((await p.textContent(".dlg")) || "").includes("tick length"), JSON.stringify(lw?.axisWidth));
    // 0.4.74 (#84): what you change yourself is remembered, and the switch that lets styles win
    await reset();
    await p.fill(".dlg .textsizes input >> nth=0", "15"); await p.press(".dlg .textsizes input >> nth=0", "Tab"); await p.waitForTimeout(150);
    const mn = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Format Graph remembers the settings you change yourself (0.4.74)", (mn?.mine ?? []).length > 0 && ((await p.textContent(".dlg")) || "").includes("The style wins over my settings"), JSON.stringify(mn?.mine));
    // 0.4.73 (#81, #83): gridlines and each side of the frame
    await reset();
    await p.fill(".dlg .gridset input[type=number] >> nth=2", "0.3"); await p.press(".dlg .gridset input[type=number] >> nth=2", "Tab"); await p.waitForTimeout(150);
    const mg = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Format Graph › Graph › Gridlines turns minor gridlines on by their width (0.4.73)", mg?.minorGridWidth === 0.3, JSON.stringify(mg?.minorGridWidth));
    await reset();
    await p.selectOption('.dlg .sides .inline >> nth=1 >> select >> nth=0', "off"); await p.waitForTimeout(150);
    const sd = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("…and Frame sides turns one side's line off", sd?.sides?.right?.line === "off" && (await p.$$(".dlg .sides .inline")).length === 4, JSON.stringify(sd?.sides));
    // 0.4.61 (tester): heavy layers as pixels in vector files, off unless ticked
    await reset();
    await p.click('.dlg label:has-text("as pixels")'); await p.waitForTimeout(150);
    check("Format Graph › Graph › Vector files turns on rasterizing", (await ops()).find(o => o.GraphSet)?.GraphSet.settings.rasterize === true);
    await p.click('.dlg .dtabs button:text-is("X Axis")'); await p.waitForTimeout(100);
    await reset();
    await p.selectOption('.dlg .fmtpage .form > select >> nth=1', "45").catch(() => {});
    await p.waitForTimeout(150);
    const xa = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("Format Graph › X Axis sets the labels' angle", xa?.xAngle === "45", JSON.stringify(xa?.xAngle));
    await p.click('.dlg .dtabs button:text-is("Graph")'); await p.waitForTimeout(100);
    await p.click('.dlg .dtabs button:text-is("Data Sets")'); await p.waitForTimeout(100);
    const heads = await p.$$eval(".setfmt th", hs => hs.map(h => h.textContent));
    check("Data Sets has an Error bars colour", heads.some(h => /Error bars|Colour/.test(h || "")), heads.join("|"));
    // 0.4.78 (#91): a data set's symbol size you set is yours, so a style file leaves it alone
    await reset();
    const sz = '.setfmt tbody tr >> nth=0 >> input[type=number][max="20"] >> nth=0';
    await p.fill(sz, "9"); await p.press(sz, "Tab"); await p.waitForTimeout(150);
    const ds = (await ops()).find(o => o.GraphSet)?.GraphSet.settings;
    check("…and remembers a data set's own symbol size as yours (0.4.78)", ds?.sets?.[0]?.size === 9 && (ds?.mine ?? []).includes("sets.0.size"), JSON.stringify([ds?.sets?.[0]?.size, ds?.mine]));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  }
  // 0.4.79 (#95): the keys zoom a graph as far as the slider goes (400 %)
  {
    for (let i = 0; i < 20; i++) await p.keyboard.press("Control+=");
    await p.waitForTimeout(100);
    const zmax = await p.$eval("input.zoom", e => e.value).catch(() => "");
    await p.keyboard.press("Control+0"); await p.waitForTimeout(100);
    check("Ctrl+= zooms a graph up to 400 %, as the slider (0.4.79)", zmax === "400", zmax);
  }
  // 0.4.4 (B37): new t-tests, ANOVAs and correlations show a Bayes factor; the option reaches the engine.
  {
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    await p.click('.tabs button:text-is("Analyze")'); await reset();
    await p.click('.ribbon .rb:has-text("Correlation")'); await p.waitForTimeout(200);
    const txt = (await p.textContent(".dlg")) || "";
    check("a new correlation offers the Bayes factor, ticked", txt.includes("Show BF₁₀ beside the P value") && await p.isChecked('.dlg label:has-text("Show BF₁₀") input'), txt.slice(0, 200));
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
    const add = (await ops()).find(o => o.AddAnalysis);
    check("…and sends it with the analysis", !!add && add.AddAnalysis.analysis.kind === "correlation" && add.AddAnalysis.analysis.options.bayes === true, JSON.stringify(add));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  }
  // 0.4.7 (#51): a graph chooses its own brackets for an analysis, without changing the analysis. Its own window, with
  // a project of one column table, its one-way ANOVA and its graph (opened on the graph, as a document's window is).
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      const p0 = f.state.project, t0 = p0.tables[0];
      const project = { ...p0, tables: [{ ...t0, id: 90, name: "Groups", kind: "column" }], layouts: [],
        analyses: [{ id: 92, table: 90, name: "One-way ANOVA · Groups", kind: "anova", sets: [], options: { posthoc: "tukey", brackets: "sig", ptext: "stars" } }],
        graphs: [{ ...p0.graphs[0], id: 91, table: 90, name: "Group means", settings: { ...p0.graphs[0].settings, column: "bars", overlays: [92], palette: "bright" } }] };
      const st = { ...f.state, project, embedded: "a test" };
      const m = { state: st, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__calls = [];
      // graph changes are applied, as the engine does, so the window sees its own edits (0.4.15, #57)
      const apply = (op) => { if (op && op.GraphSet) { const g = st.project.graphs.find(x => x.id === op.GraphSet.graph); if (g) g.settings = op.GraphSet.settings; } return structuredClone(st); };
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? apply(a && a.op) : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    await q.click('.tabs button:text-is("Graph")'); await q.waitForTimeout(150);
    const fa = await q.$('.ribbon .rb:has-text("Format Axes")');
    if (fa && !(await fa.isVisible())) await fa.evaluate(e => e.closest(".grp")?.querySelector(".gfold")?.click());
    await q.click('.ribbon .rb:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:text-is("Graph")'); await q.waitForTimeout(150);
    const sel = '.dlg .stackr .inline:has-text("Show One-way ANOVA") select';
    const opts = await q.$$eval(sel + " >> nth=0 >> option", os => os.map(o => o.textContent)).catch(() => []);
    check("Format Graph › Graph offers this graph's own brackets for the ANOVA", opts.some(o => o.startsWith("As the analysis")) && opts.includes("Every pair"), opts.join("|"));
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(sel + " >> nth=0", "all").catch(() => {}); await q.waitForTimeout(150);
    const qops = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op));
    const gs = qops.find(o => o.GraphSet);
    check("…and choosing Every pair sets it on this graph only", !!gs && gs.GraphSet.graph === 91 && gs.GraphSet.settings.bracketOpts?.["92"]?.brackets === "all" && !qops.some(o => o.SetAnalysis), JSON.stringify(qops));
    // 0.4.15 (#57): the Colours box shows the graph's scheme, and Okabe-Ito can be chosen again
    await q.click('.dlg .dtabs button:text-is("Data Sets")'); await q.waitForTimeout(150);
    const pal = '.dlg .form .inline:has(button:has-text("Colour schemes")) select';
    check("Format Graph shows the graph's colour scheme (not always Okabe-Ito)", (await q.inputValue(pal).catch(() => "")) === "bright", await q.inputValue(pal).catch(() => "none"));
    await q.selectOption(pal, "muted"); await q.waitForTimeout(250);
    check("…and after changing the scheme with Format Graph open, it shows the new one", (await q.inputValue(pal).catch(() => "")) === "muted", await q.inputValue(pal).catch(() => "none"));
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(pal, "okabe"); await q.waitForTimeout(150);
    const ok57 = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet);
    check("…and choosing Okabe-Ito again changes it", ok57?.GraphSet.settings.palette === "okabe", JSON.stringify(ok57?.GraphSet.settings.palette));
    // 0.4.15 (#58): after dragging Format Graph, a colour pop-up still opens under its square
    const hd = await (await q.$(".dlg header")).boundingBox();
    await q.mouse.move(hd.x + 40, hd.y + 8); await q.mouse.down(); await q.mouse.move(hd.x - 260, hd.y + 120, { steps: 6 }); await q.mouse.up(); await q.waitForTimeout(150);
    const sq = await (await q.$(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0")).boundingBox();
    await q.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await q.waitForTimeout(150);
    const pp = await (await q.$(".swpop")).boundingBox();
    const vw = await q.evaluate(() => [innerWidth, innerHeight]);
    check("after moving Format Graph, a colour pop-up opens under its square (above it when there is no room), on screen", !!pp && (Math.abs(pp.y - (sq.y + sq.height + 4)) < 40 || Math.abs(pp.y + pp.height - (sq.y - 4)) < 40 || (sq.y + sq.height + 4 + pp.height > vw[1] && sq.y - 4 - pp.height < 0)) && Math.abs(pp.x - sq.x) < 260 && pp.x >= 0 && pp.y >= 0 && pp.x + pp.width <= vw[0] + 1 && pp.y + pp.height <= vw[1] + 1, JSON.stringify([sq, pp]));
    await q.click(".dlg header", { position: { x: 20, y: 10 } }); await q.waitForTimeout(100);
    // 0.4.8 (#46): a strength can be typed in a colour's pop-up
    await q.click('.dlg .dtabs button:text-is("Data Sets")'); await q.waitForTimeout(150);
    await q.click(".dlg .setfmt tbody tr >> nth=0 >> .swbtn >> nth=0"); await q.waitForTimeout(150);
    await q.evaluate(() => { window.__calls = []; });
    await q.fill(".swpop .swpct", "42"); await q.press(".swpop .swpct", "Tab"); await q.waitForTimeout(150);
    const typed = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet);
    check("a fill's strength can be typed (42 %)", !!typed && Math.abs(typed.GraphSet.settings.sets[0].alpha - 0.42) < 1e-9, JSON.stringify(typed?.GraphSet.settings.sets[0]));
    // 0.4.9 (#46): pick every data set, then one change applies to all of them
    await q.click(".dlg header", { position: { x: 20, y: 10 } }); await q.waitForTimeout(100);
    await q.click('.dlg .setfmt thead th.pickrow'); await q.waitForTimeout(100);
    const n = (await q.$$(".dlg .setfmt tbody tr.picked")).length;
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .setfmt tbody tr >> nth=0 >> td.gs >> nth=1 >> input[type=checkbox]"); await q.waitForTimeout(150);
    const many = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings.sets;
    check("with every data set picked, unticking one symbol's Filled unticks them all", n >= 2 && many && many.length >= n && many.slice(0, n).every(v => v.markerFilled === false), JSON.stringify([n, many?.map(v => v.markerFilled)]));
    await q.close();
  }
  // 0.4.25 (#71): deleting the data set under the selection leaves a working table (it froze with a TypeError)
  {
    const q = await b.newPage({ viewport: { width: 1400, height: 900 } });
    await q.addInitScript(([f]) => {
      let st = JSON.parse(JSON.stringify({ ...f.state, embedded: "a test" }));
      const t0 = st.project.tables[0], n = t0.rows;
      t0.kind = "column";
      t0.sets = ["A", "B", "C", "D"].map(x => ({ ...t0.sets[0], title: x, entry: "rep", reps: 3 }));
      t0.cols = [t0.cols[0], ...Array.from({ length: 12 }, (_, j) => Array.from({ length: n }, (_, r) => j >= 9 ? null : (r + 1) * (j + 1) * 0.1))];
      st.project.graphs.forEach(g => { if (g.table === t0.id) g.settings.sets = t0.sets.map(() => ({ show: true, color: "", symbol: "", size: 6, filled: true, line: null, width: 1 })); });
      const m = { options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "t" };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__calls = [];
      window.__TAURI__ = { core: { invoke: async (c, a) => {
        if (c === "state") return st;
        window.__calls.push([c, a]);
        if (c === "apply" && a.op.SetDef && a.op.SetDef.set === null) {  // what the core does: drop the set and its columns
          const t = st.project.tables.find(x => x.id === a.op.SetDef.table), k = a.op.SetDef.k, c0 = 1 + t.sets.slice(0, k).reduce((s_, x) => s_ + x.reps, 0);
          t.sets.splice(k, 1); t.cols.splice(c0, 3); st = JSON.parse(JSON.stringify(st));
        }
        return c === "apply" ? st : c in m ? m[c] : null;
      } }, event: { listen: async () => () => {} } };
      window.confirm = () => true;
    }, [fix]);
    await q.goto(url); await q.waitForTimeout(900);
    await q.click(".nav .nitem >> nth=1"); await q.waitForTimeout(500);
    await q.click(".hc.st >> nth=3", { button: "right" }); await q.waitForTimeout(200);
    await q.click('.menu button:has-text("Delete Data Set")'); await q.waitForTimeout(500);
    const heads = await q.$$eval(".hc.st", hs => hs.map(h => h.textContent));
    const toasts = await q.$$eval(".toast", ts => ts.map(x => x.textContent));
    check("deleting the selected data set leaves the table working (no error, the column gone)", heads.length === 3 && !toasts.some(x => /Error/.test(x)), JSON.stringify([heads, toasts]));
    await q.click(".hc.st >> nth=0"); await q.waitForTimeout(100);
    await q.keyboard.type("7"); await q.keyboard.press("Enter"); await q.waitForTimeout(250);
    check("…and typing into it still works", (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).some(o => o.Cells), "no Cells op");
    await q.close();
  }
  // 0.4.16 (#60): a grouped table: box and violin in the graph types, and its rows shown, hidden and ordered per graph
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      const p0 = f.state.project, t0 = p0.tables[0];
      const n = t0.rows;
      const project = { ...p0, layouts: [], analyses: [],
        tables: [{ ...t0, id: 80, name: "Tissues", kind: "grouped", rowTitles: Array.from({ length: n }, (_, r) => `Tissue ${r + 1}`) }],
        graphs: [{ ...p0.graphs[0], id: 81, table: 80, name: "Tissues graph", settings: { ...p0.graphs[0].settings, column: "box", overlays: [] } }] };
      const st = { ...f.state, project, embedded: "a test" };
      const m = { state: st, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__calls = [];
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? st : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    await q.click('.tabs button:text-is("Graph")'); await q.waitForTimeout(150);
    const fg = await q.$('.ribbon .rb:has-text("Format Graph")');
    if (fg && !(await fg.isVisible())) await fg.evaluate(e => e.closest(".grp")?.querySelector(".gfold")?.click());
    await q.click('.ribbon .rb:has-text("Format Graph")'); await q.waitForTimeout(250);
    const types = await q.$$eval(".dlg .fmtpage select >> nth=0 >> option", os => os.map(o => o.textContent)).catch(() => []);
    check("grouped graphs offer box and whiskers and violins", types.includes("Grouped box and whiskers") && types.includes("Grouped violins"), types.join("|"));
    const rowsTxt = (await q.textContent(".dlg .rowsfmt").catch(() => "")) || "";
    check("Format Graph › Data Sets lists the grouped table's rows", rowsTxt.includes("Tissue 1") && rowsTxt.includes("Tissue 2"), rowsTxt.slice(0, 120));
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .rowsfmt tbody tr >> nth=0 >> input[type=checkbox]"); await q.waitForTimeout(150);
    const hid = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings;
    check("…unticking a row hides it on this graph", JSON.stringify(hid?.rowHide) === "[0]", JSON.stringify(hid?.rowHide));
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .rowsfmt tbody tr >> nth=0 >> button:has-text('▼')"); await q.waitForTimeout(150);
    const ord = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings;
    check("…and ▼ moves it later", ord?.rowOrder?.[0] === 1 && ord?.rowOrder?.[1] === 0, JSON.stringify(ord?.rowOrder));
    // 0.4.17 (#59): a fill pattern per data set
    const pats = await q.$$eval(".dlg .setfmt tbody tr >> nth=0 >> select >> nth=0 >> option", os => os.map(o => o.value)).catch(() => []);
    check("Data Sets offers fill patterns", ["diag", "dots", "xcross"].every(v => pats.includes(v)), pats.join("|"));
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(".dlg .setfmt tbody tr >> nth=0 >> select >> nth=0", "dots"); await q.waitForTimeout(150);
    const pt = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings.sets?.[0];
    check("…and choosing one sets it for the data set", pt?.pattern === "dots", JSON.stringify(pt?.pattern));
    // 0.4.18 (#63): the pattern's line thickness
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(".dlg .setfmt tbody tr >> nth=0 >> select >> nth=1", "1.6"); await q.waitForTimeout(150);
    const pw = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings.sets?.[0];
    check("…and its lines can be made thicker", pw?.patternWidth === 1.6, JSON.stringify(pw?.patternWidth));
    // 0.4.24 (#66): a box plot has whiskers, not error bars (nor an error-bar colour)
    const fmtTxt = (await q.textContent(".dlg .fmtpage").catch(() => "")) || "";
    check("box plots offer Whiskers instead of Error bars", fmtTxt.includes("Whiskers") && !/Error bars/.test(fmtTxt.split("Data set")[0] || fmtTxt) && !((await q.textContent(".dlg .setfmt thead")) || "").includes("Error bars"), fmtTxt.slice(0, 160));
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption('.dlg select:has(option[value="tukey"])', "tukey"); await q.waitForTimeout(150);
    const wk = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.GraphSet)?.GraphSet.settings;
    check("…and choosing Tukey sets the graph's whiskers", wk?.whiskers === "tukey", JSON.stringify(wk?.whiskers));
    // 0.4.19 (#61): two-way ANOVA compares within rows, across rows, or both
    await q.keyboard.press("Escape"); await q.waitForTimeout(150);
    await q.click('.tabs button:text-is("Analyze")'); await q.waitForTimeout(150);
    const tw = await q.$('.ribbon .rb:has-text("Two-way ANOVA")');
    if (tw && !(await tw.isVisible())) await tw.evaluate(e => e.closest(".grp")?.querySelector(".gfold")?.click());
    await q.click('.ribbon .rb:has-text("Two-way ANOVA")'); await q.waitForTimeout(250);
    // 0.4.21 (J10): the options are in tabs; comparisons have their own
    check("Two-way ANOVA's options are in tabs: Model, Comparisons, Graph", JSON.stringify(await q.$$eval(".dlg .ftabs button", bs => bs.map(b => b.textContent))) === '["Model","Comparisons","Graph"]');
    await q.click('.dlg .ftabs button:has-text("Comparisons")'); await q.waitForTimeout(100);
    await q.click('.dlg label:has-text("The rows within each data set")'); await q.waitForTimeout(100);
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .btn.pri"); await q.waitForTimeout(250);
    const twa = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
    check("Two-way ANOVA can compare within each row and across rows at once", twa?.kind === "twoway" && twa?.options.compare === "rows+sets", JSON.stringify(twa?.options));
    // 0.4.20 (B40): the Comparisons page: against a control, with a diagram that follows the choices
    for (let i = 0; i < 3 && (await q.$$(".dlg")).length; i++) { await q.keyboard.press("Escape"); await q.waitForTimeout(100); }
    const tw2 = await q.$('.ribbon .rb:has-text("Two-way ANOVA")');
    if (tw2 && !(await tw2.isVisible())) await tw2.evaluate(e => e.closest(".grp")?.querySelector(".gfold")?.click());
    await q.click('.ribbon .rb:has-text("Two-way ANOVA")'); await q.waitForTimeout(250);
    if ((await q.textContent(".dlg").catch(() => "")).includes("Make Another")) { await q.click('.dlg button:has-text("Make Another")'); await q.waitForTimeout(250); }
    await q.click('.dlg .ftabs button:has-text("Comparisons")'); await q.waitForTimeout(100);
    const lines0 = (await q.$$(".dlg .cmpdiag path.cmpl")).length;
    await q.click('.dlg label:has-text("Every cell with every other")'); await q.waitForTimeout(150);
    const lines1 = (await q.$$(".dlg .cmpdiag path.cmpl")).length;
    check("the Comparisons diagram draws more lines when every cell is compared", lines1 > lines0 && lines0 > 0, `${lines0} -> ${lines1}`);
    await q.selectOption('.dlg select:has(option[value="control"])', "control"); await q.waitForTimeout(150);
    check("…and fills the control against which each is compared", (await q.$$(".dlg .cmpdiag circle.ctl")).length >= 1 && ((await q.textContent(".dlg .cmpdiag")) || "").includes("control"));
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .btn.pri"); await q.waitForTimeout(250);
    const twc = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.AddAnalysis)?.AddAnalysis.analysis.options;
    check("…and sends the families, the control and its correction", twc?.compare === "rows+cells" && twc?.vs === "control" && twc?.posthoc === "sidak", JSON.stringify(twc));
    // 0.4.22 (#61): what will be done, the repeated-measures layout, the false discovery rate and residual plots
    for (let i = 0; i < 3 && (await q.$$(".dlg")).length; i++) { await q.keyboard.press("Escape"); await q.waitForTimeout(100); }
    const tw3 = await q.$('.ribbon .rb:has-text("Two-way ANOVA")');
    if (tw3 && !(await tw3.isVisible())) await tw3.evaluate(e => e.closest(".grp")?.querySelector(".gfold")?.click());
    await q.click('.ribbon .rb:has-text("Two-way ANOVA")'); await q.waitForTimeout(250);
    if ((await q.textContent(".dlg").catch(() => "")).includes("Make Another")) { await q.click('.dlg button:has-text("Make Another")'); await q.waitForTimeout(250); }
    const plan0 = (await q.textContent(".dlg .plan").catch(() => "")) || "";
    check("the window says what will be done, in plain words", plan0.includes("Ordinary two-way ANOVA") && plan0.includes("corrected by Šidák"), plan0);
    check("…and draws no layout without repeated measures", (await q.$$(".dlg .rmlayout")).length === 0);
    await q.selectOption('.dlg select:has(option[value="both"])', "rows"); await q.waitForTimeout(150);
    check("repeated measures outline one subject's values down the rows", (await q.$$(".dlg .rmlayout rect.on")).length === 3 && ((await q.textContent(".dlg .plan")) || "").includes("repeated-measures"));
    await q.click('.dlg .ftabs button:has-text("Comparisons")'); await q.waitForTimeout(100);
    await q.selectOption('.dlg select:has(option[value="fdr"])', "fdr"); await q.waitForTimeout(100);
    check("…the false discovery rate is offered and the summary follows", ((await q.textContent(".dlg .plan")) || "").includes("false discovery rate"));
    await q.click('.dlg .ftabs button:has-text("Graph")'); await q.waitForTimeout(100);
    await q.click('.dlg label:has-text("Residual plots")'); await q.waitForTimeout(100);
    await q.evaluate(() => { window.__calls = []; });
    await q.click(".dlg .btn.pri"); await q.waitForTimeout(250);
    const tw4 = (await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op))).find(o => o.AddAnalysis)?.AddAnalysis.analysis.options;
    check("…and the analysis asks for them", tw4?.rm === "rows" && tw4?.posthoc === "fdr" && tw4?.resplots === true, JSON.stringify(tw4));
    await q.close();
  }
  // 0.4.48 (K1): modules. The first start asks once; a module switched off hides its Analyze commands, its samples and
  // its search results; Options lists every module.
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy" }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(1500);
    check("the first start asks which modules to show", ((await q.textContent(".dlg header").catch(() => "")) || "").includes("What do you work on?"));
    await q.click('.dlg label:has-text("Quality")'); await q.click('.dlg label:has-text("Life Sciences")'); await q.click(".dlg .btn.pri"); await q.waitForTimeout(200);
    const so = await q.evaluate(() => window.__calls.filter(x => x[0] === "set_options").map(x => x[1].opts).pop());
    check("…and saves the modules switched off", JSON.stringify(so?.modulesOff) === '["quality","life"]' && so?.modulesAsked === true, JSON.stringify(so && [so.modulesOff, so.modulesAsked]));
    if (await q.$(".bs")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.tabs button:text-is("Analyze")'); await q.waitForTimeout(150);
    const rb = await q.$$eval(".ribbon .rb", bs => bs.map(x => x.textContent || ""));
    check("…the Analyze tab keeps the Core analyses", !rb.some(x => x.includes("Tensile Test")) && rb.some(x => x.includes("Linear Regression")), rb.join("|").slice(0, 300));
    await q.click('.ribbon .rb:has-text("Analyze…")'); await q.waitForTimeout(200);
    const an = (await q.textContent(".dlg .anitems")) || "";
    check("…and Analyze Data", !an.includes("Control chart") && an.includes("Tensile test"), an.slice(0, 200));
    await q.keyboard.press("Escape"); await q.waitForTimeout(100);
    await q.keyboard.press("Control+k"); await q.waitForTimeout(150); await q.keyboard.type("IC50"); await q.waitForTimeout(150);
    const pl = (await q.textContent(".pal .pl").catch(() => "")) || "";
    check("…and command search", !/IC50/.test(pl), pl.slice(0, 200));
    await q.keyboard.press("Escape"); await q.waitForTimeout(100);
    // 0.4.55 (K2): the Modules tab has a group per module that is on, and the picker
    await q.click('.tabs button:text-is("Modules")'); await q.waitForTimeout(150);
    const mg = await q.$$eval(".ribbon > .grp", gs => gs.map(g => g.querySelector(".glabel, .gl, small")?.textContent || g.textContent?.slice(-30) || ""));
    const mrb = await q.$$eval(".ribbon .rb", bs => bs.map(x => x.textContent || ""));
    check("…its commands leave the Modules tab, the others stay", !mrb.some(x => x.includes("Control Chart")) && !mrb.some(x => x.includes("IC50")) && mrb.some(x => x.includes("Tensile Test")), mrb.join("|").slice(0, 300) + JSON.stringify(mg));
    await q.click('.ribbon .rb.big:has-text("Modules")'); await q.waitForTimeout(150);
    check("…whose Modules button opens the picker as it is now", ((await q.textContent(".dlg header").catch(() => "")) || "").includes("Modules") && !(await q.isChecked('.dlg label:has-text("Quality") input')) && (await q.isChecked('.dlg label:has-text("Engineering") input')));
    await q.click('.dlg label:has-text("Quality")'); await q.click(".dlg .btn.pri"); await q.waitForTimeout(200);
    check("…and switches a module back on", (await q.$$eval(".ribbon .rb", bs => bs.map(x => x.textContent || ""))).some(x => x.includes("Control Chart")));
    // 0.5.23: the ribbon settles (widening long names must not start a refit after every refit)
    const unsettled = [];
    for (const w of [1440, 1366, 1280, 1200, 1100, 1024, 960, 900]) {  // at every width, whichever groups fold
      await q.setViewportSize({ width: w, height: 900 });
      const still = await q.evaluate(() => new Promise(res => { const r = document.querySelector(".ribbon"), snap = () => [...r.querySelectorAll(".rb.big, .grp")].map(e => `${e.getBoundingClientRect().width}|${e.dataset?.fit ?? ""}`).join(); setTimeout(() => { const a = snap(); setTimeout(() => res(a === snap()), 300); }, 300); }));
      if (!still) unsettled.push(w);
    }
    await q.setViewportSize({ width: 1440, height: 900 }); await q.waitForTimeout(200);
    check("the ribbon settles at every width after a module comes back (0.5.23)", unsettled.length === 0, JSON.stringify(unsettled));
    await q.click('.ribbon .rb:has-text("Examples")'); await q.waitForTimeout(200);
    const ex = (await q.textContent(".menu").catch(() => "")) || "";
    check("…and Examples ▾ lists the module's example projects", ex.length > 0 && !ex.includes("Dose"), ex.slice(0, 200));
    await q.keyboard.press("Escape"); await q.close();
  }
  // 0.4.58 (tester): an example, a new or an opened project asks to save the changes of the one that is open
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: { ...f.state, dirty: true }, new_project: { ...f.state, dirty: false }, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(1500);
    const np = () => q.evaluate(() => window.__calls.filter(x => x[0] === "new_project").length);
    if (!(await q.$(".bs"))) { await q.click("button.file"); await q.waitForTimeout(300); }
    await q.click(".examples .tile >> nth=0"); await q.waitForTimeout(300);
    check("an example asks to save the open project's changes first", ((await q.textContent(".dlg header").catch(() => "")) || "").includes("Save changes?") && (await np()) === 0);
    await q.click('.dlg button:has-text("Cancel")'); await q.waitForTimeout(200);
    check("…Cancel keeps the project", (await np()) === 0 && !(await q.$(".dlg")));
    await q.click(".examples .tile >> nth=0"); await q.waitForTimeout(300);
    await q.click(".dlg button:has-text(\"Don't save\")"); await q.waitForTimeout(300);
    check("…Don't save opens the example", (await np()) === 1);
    await q.close();
  }
  // 0.4.51 (D48): the 3D View draws the engine's mesh with the graphics card, and Use This View saves the angle.
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd, ms]) => {
      window.__calls = [];
      const st = structuredClone(f.state);
      st.project.tables[0].kind = "matrix"; st.project.graphs[0].settings.column = "surface"; st.project.graphs[0].settings.elev = 20; st.project.graphs[0].settings.azim = -50;
      const m = { state: st, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd, mesh: ms, apply: st };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render, mesh3d]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.tabs button:text-is("View")'); await q.waitForTimeout(150); await q.click('.ribbon .rb:has-text("Graphs")'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.waitForTimeout(150);
    await q.click('.ribbon .rb:has-text("3D View")'); await q.waitForSelector(".v3d canvas", { timeout: 15000 }).catch(() => {});
    await q.waitForTimeout(600);
    const drawn = await q.evaluate(() => { const c = document.querySelector(".v3d canvas"); if (!c) return 0; const x = document.createElement("canvas"); x.width = 64; x.height = 64; const g = x.getContext("2d"); g.drawImage(c, 0, 0, 64, 64); const d = g.getImageData(0, 0, 64, 64).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; });
    check("Graph › 3D View draws the engine's mesh", drawn > 200 && (await q.evaluate(() => window.__calls.some(x => x[0] === "mesh"))), String(drawn));
    check("…with its colour bar", ((await q.textContent(".v3bar").catch(() => "")) || "").includes("Hardness"));
    if (process.env.SHOT) await q.screenshot({ path: process.env.SHOT });
    await q.evaluate(() => { window.__calls = []; });
    await q.click('.dlg button:has-text("Use This View")'); await q.waitForTimeout(200);
    const gs = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op).find(o => o.GraphSet)?.GraphSet.settings);
    check("…and Use This View saves its tilt and turn to the graph (the engine's view: the mesh says 28°, −60°)", !!gs && Math.abs(gs.elev - 28) < 0.2 && Math.abs(gs.azim + 60) < 0.2, JSON.stringify(gs && [gs.elev, gs.azim]));
    // 0.4.52 (D49): Graph Tools › 3D: ready views and the look
    await q.keyboard.press("Escape"); await q.waitForTimeout(150);
    await q.click('.ctxgrp button:text-is("3D")'); await q.waitForTimeout(150);
    await q.evaluate(() => { window.__calls = []; });
    await q.click('.ribbon .rb:has-text("Top")'); await q.waitForTimeout(150);
    await q.click('.ribbon .rb:has-text("Shadows")'); await q.waitForTimeout(150);
    const sets = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    const tabsRow = await q.$$eval(".ctxgrp button", bs => bs.length >= 2 && bs.every(b => Math.abs(b.getBoundingClientRect().top - bs[0].getBoundingClientRect().top) < 2));
    check("Graph Tools' tabs (Format, 3D) sit side by side under their title (0.6.16, #127)", tabsRow);
    // 0.6.36 (#148): the title's group is exactly as wide as its row of tabs (it used to be the title plus every tab)
    const fit = await q.$eval(".ctxgrp", g => {
      const w = g.getBoundingClientRect().width, bs = [...g.querySelectorAll("button")], s = g.querySelector("small");
      bs.forEach(b => { b.style.flex = "none"; }); s.style.display = "inline-block"; s.style.alignSelf = "flex-start"; s.style.flex = "none";
      const tabs = bs.reduce((a, b) => a + b.getBoundingClientRect().width, 0), title = s.getBoundingClientRect().width;
      bs.forEach(b => { b.style.flex = ""; }); s.style.display = ""; s.style.alignSelf = ""; s.style.flex = "";
      return [Math.round(w), Math.round(title), Math.round(tabs)];
    });
    check("Graph Tools' group is as wide as the wider of its title and its tabs, not both (0.6.36, #148)", Math.abs(fit[0] - Math.max(fit[1], fit[2])) <= 2, JSON.stringify(fit));
    check("Graph Tools › 3D sets a ready view and the shadows", sets.some(s => s.elev === 90 && s.azim === -90) && sets.some(s => s.shadows), JSON.stringify(sets.map(s => [s.elev, s.azim, s.shadows])));
    check("…its 3D Type lists the matrix's 3D graphs", await q.evaluate(() => !!document.querySelector('.ribbon .rb[title*="waterfall"]')));
    // 0.4.60 (tester): more colour maps, Reverse, and the colour bar's place
    await q.evaluate(() => { window.__calls = []; });
    await q.click('.ribbon .rb:has-text("Colour Map")'); await q.waitForTimeout(150);
    const cm = (await q.textContent(".menu").catch(() => "")) || "";
    await q.click('.menu button:has-text("Reverse")'); await q.waitForTimeout(150);
    const rv = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean).pop());
    check("Colour Map ▾ offers more maps and Reverse", cm.includes("Turbo") && cm.includes("Cool–warm") && rv?.cmapReverse === true, cm.slice(0, 120));
    await q.click('.tabs button:text-is("Graph")'); await q.waitForTimeout(100);
    await q.click('.ribbon .rb:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:text-is("Plot")'); await q.waitForTimeout(100);
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(".dlg .cbar select", "left", { timeout: 5000 }); await q.waitForTimeout(150);
    const cl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean).pop());
    check("Format Graph › Data Sets places the colour bar", cl?.cbarLoc === "left" && ((await q.textContent(".dlg")) || "").includes("Colour bar title"), JSON.stringify(cl?.cbarLoc));
    // 0.4.72 (#79, #80): inside the plot, its gap, its own ticks
    const cbOpts = await q.$$eval(".dlg .cbar select option", os => os.map(o => o.value));
    await q.evaluate(() => { window.__calls = []; });
    await q.fill(".dlg .cbargap input", "-4"); await q.press(".dlg .cbargap input", "Tab"); await q.waitForTimeout(150);
    await q.fill(".dlg .cbarticks input >> nth=0", "6"); await q.press(".dlg .cbarticks input >> nth=0", "Tab"); await q.waitForTimeout(150);
    const cg = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));  // the test engine keeps no changes: one per edit
    check("…inside the plot, a gap (negative is closer) and its own ticks (0.4.72)", cbOpts.includes("inside-ur") && cbOpts.includes("inside-ll") && cg.some(c => c.cbarPad === -4) && cg.some(c => c.cbarTickLength === 6), JSON.stringify(cg.map(c => [c.cbarPad, c.cbarTickLength])));
    // 0.4.77 (#80): horizontal or vertical where the place leaves it open
    await q.evaluate(() => { window.__calls = []; });
    await q.selectOption(".dlg .cbar select >> nth=1", "horizontal", { timeout: 5000 }); await q.waitForTimeout(150);
    const co = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean).pop());
    check("…and its direction (0.4.77)", co?.cbarOrient === "horizontal", JSON.stringify(co?.cbarOrient));
    // 0.5.21 (#110): 3D graphs have a Z Axis page
    const tabs3 = await q.$$eval(".dlg .dtabs button", bs => bs.map(b => b.textContent));
    check("3D graphs have a Z Axis page in Format Graph (0.5.21)", tabs3.includes("Z Axis"), JSON.stringify(tabs3));
    // 0.5.22 (#113): the colour bar's range and what is drawn beyond it
    await q.evaluate(() => { window.__calls = []; });
    await q.fill(".dlg .cbrange input >> nth=0", "0.2"); await q.press(".dlg .cbrange input >> nth=0", "Tab"); await q.waitForTimeout(150);
    await q.selectOption(".dlg .cbbeyond select >> nth=0", "colour"); await q.waitForTimeout(150);
    await q.selectOption(".dlg .cbrange select", "tri"); await q.waitForTimeout(150);
    const cr = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    check("Format Graph sets the colour bar's range, what is drawn beyond it and triangle ends (0.5.22)", cr.some(c => c.cbarMin === 0.2) && cr.some(c => c.cbarOver === "colour") && cr.some(c => c.cbarEnds === "tri"), JSON.stringify(cr.map(c => [c.cbarMin, c.cbarOver, c.cbarEnds])));
    await q.close();
  }
  // 0.4.54 (I10): the Data tab's Number group and the quick access bar's undo list
  await p.keyboard.press("Escape"); await p.click('.tabs button:text-is("Data")'); await reset();
  await p.click('.ribbon .rb[title^="Show values as they were typed"]'); await p.waitForTimeout(100);
  await p.click('.ribbon .rb[title^="More decimal places"]'); await p.waitForTimeout(100);
  const dso = (await calls("set_options")).map(a => a.opts.decimals);
  check("Data › Number sets the decimal places (As typed, then 3)", JSON.stringify(dso) === "[-1,3]", JSON.stringify(dso));
  check("no Data group folds at 1440 px", (await p.$$('.ribbon > .grp[data-fit]')).length === 0);
  await p.click('.qat .qdd >> nth=0'); await p.waitForTimeout(150);
  const um = (await p.textContent(".menu")) || "";
  await p.click('.menu button:has-text("2. Format graph")'); await p.waitForTimeout(150);
  check("Undo ▾ lists the steps by name and undoes two at once", um.includes("1. Typing") && JSON.stringify((await calls("history")).pop()) === JSON.stringify({ redo: false, steps: 2 }), um + JSON.stringify(await calls("history")));
  // 0.4.1 (E8): the digitizer sends pixels (in the picture's own size) and the typed values; the core makes the table.
  await p.keyboard.press("Escape"); await p.click('.tabs button:text-is("Data")'); await reset();
  await p.click('.ribbon .rb:has-text("Digitize Graph")'); await p.waitForSelector(".digipic svg");
  {
    const box = await p.locator(".digipic svg").boundingBox(), at = (fx, fy) => p.mouse.click(box.x + fx * box.width, box.y + fy * box.height);
    await at(0.1, 0.9); await at(0.9, 0.9); await at(0.1, 0.9); await at(0.1, 0.1); await at(0.5, 0.5); await at(0.7, 0.3);
    await p.click(".digipic svg", { button: "right", position: { x: 5, y: 5 } });  // removes the last point
    const v = await p.$$(".digival");
    for (const [i, t] of ["0", "10", "0", "100"].entries()) await v[i].fill(t);
    await p.click('.dlg footer .btn.pri'); await p.waitForTimeout(150);
    const d = (await ops()).find(o => o.Digitize)?.Digitize;
    const near = (a, b) => Math.abs(a - b) < 1.5;
    check("Digitize Graph sends the marks in the picture's pixels with their values",
      !!d && near(d.calib.x[1].px, 360) && near(d.calib.x[1].py, 270) && d.calib.x[1].value === 10 && near(d.calib.y[1].py, 30) && d.calib.y[1].value === 100 && d.calib.xlog === false, JSON.stringify(d?.calib));
    check("…and the clicked points (right-click removed the last)", !!d && d.sets.length === 1 && d.sets[0].points.length === 1 && near(d.sets[0].points[0][0], 200) && near(d.sets[0].points[0][1], 150), JSON.stringify(d?.sets));
  }
  // 0.6.1 (B59): Modules › Machine Learning › Classification: its options, the analysis it adds, its ? card, and a real
  // result from the engine whose titles, labels, answer and checks all have Chinese in the catalogue
  {
    await reset(); await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
    const mlBtn = !!(await p.$('.ribbon .rb.big:has(span:text-is("Classification"))'));
    await p.click('.ribbon .rb.big:has(span:text-is("Classification"))'); await p.waitForTimeout(200);
    const mlTxt = (await p.textContent(".dlg")) || "";
    await p.selectOption('.dlg select:has(option[value="forest"])', "forest"); await p.waitForTimeout(100);
    const trees = (await p.textContent(".dlg")) || "";
    await p.selectOption('.dlg select:has(option[value="loo"])', "loo");
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(200);
    const ma = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
    check("Modules › Machine Learning › Classification asks for the Answer, method, cross-validation and seed, and adds the analysis (0.6.1)",
      mlBtn && ["Answer", "Support vector machine", "Cross-validation", "Seed"].every(w => mlTxt.includes(w)) && trees.includes("Trees") && ma?.kind === "mlclass" && ma?.options?.method === "forest" && ma?.options?.folds === "loo" && ma?.options?.seed === 1,
      JSON.stringify([mlBtn, mlTxt.slice(0, 80), ma?.kind, ma?.options]));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    await p.click('.tabs button:text-is("Modules")'); await p.click(".ribbon .grp .cap:text-is('Classification') .help"); await p.waitForTimeout(150);
    check("…its ? card explains cross-validation and permutation importance", /Cross-validation/.test((await p.textContent(".dlg").catch(() => "")) || "") && /Permutation importance/.test((await p.textContent(".dlg").catch(() => "")) || ""));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    const pyml = `import json,sys; sys.path.insert(0, sys.argv[1]); import numpy as np; from datum import analysis as A
r = np.random.default_rng(1); X = np.r_[r.normal(0, 1, (12, 2)), r.normal(2.5, 1, (12, 2))]; n = 24
t = {"kind": "multi", "rows": n, "rowTitles": [], "excluded": [], "sets": [{"title": s, "entry": "rep", "reps": 1} for s in ["G", "a", "b"]], "cols": [[None] * n, [1] * 12 + [2] * 12, X[:, 0].tolist(), X[:, 1].tolist()]}
print(json.dumps([A.run("mlclass", t, [], {"y": 0, "method": m, "trees": 20}) for m in ("svm", "forest", "knn")]))`;
    const mres = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", pyml, path.join(__dirname, "../py")], { maxBuffer: 1 << 26 }).toString());
    const zh = JSON.parse(fs.readFileSync(path.join(__dirname, "../ui/src/i18n/zh-CN.json"), "utf8")), known = { ...zh.terms, ...zh.ui, ...zh.engine };
    const pats = Object.keys(known).filter(k => /\{\d+\}/.test(k)).map(k => new RegExp("^" + k.split(/(\{\d+\})/).map(x => /^\{\d+\}$/.test(x) ? "[\\s\\S]+?" : x.replace(/[.*+?^$()|[\]\\]/g, "\\$&")).join("") + "$"));
    const ok = s => !/[A-Za-z]{2}/.test(s) || s.trim() in known || pats.some(re => re.test(s)) || /^(G|a|b|1|2|Yes|No)$/.test(s.trim());
    const texts = mres.flatMap(r => [r.title, r.answer, ...r.checks.map(c => c[1]), ...r.plots.map(x => x.title), ...r.tabs.flatMap(tb => [tb.name, ...tb.tables.flatMap(x => [x.title, ...x.columns, ...x.rows.map(row => row[0]), ...(x.title.startsWith("Cross-validated") ? x.rows.map(row => row[1]) : [])])])]);
    const lost = [...new Set(texts.filter(s => s && !ok(s)))];
    check("…its results (three methods) have Chinese for every title, label, answer and check", lost.length === 0 && mres.every(r => r.plots.length === 3), lost.slice(0, 8).join(" | "));
  }
  // 0.6.2 (B60): Machine Learning › Regression: regression, redundancy analysis and Predict New Rows (a model made by
  // the engine is stood in for by an analysis added to the state the mocked shell returns)
  {
    await p.keyboard.press("Escape"); await p.waitForTimeout(100); await reset();
    await p.evaluate(() => {
      const inv = window.__TAURI__.core.invoke;
      window.__TAURI__.core.invoke = async (c, a) => {
        const r = await inv(c, a);
        if (c !== "apply" || !r?.project || r.project.analyses.some(x => x.id === 77)) return r;
        return { ...r, project: { ...r.project, analyses: [...r.project.analyses, { id: 77, table: r.project.tables[0].id, name: "Forest model", kind: "mlreg", sets: [0, 1], options: { y: 0, method: "rf", seed: 3 } }] } };
      };
    });
    await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
    const grp = !!(await p.$('.ribbon .rb:has-text("Redundancy Analysis")')) && !!(await p.$('.ribbon .rb:has-text("Predict New Rows")'));
    await p.click('.ribbon .rb[title^="Random-forest or neural-network"]'); await p.waitForTimeout(200);
    await p.selectOption('.dlg select:has(option[value="mlp"])', "mlp"); await p.waitForTimeout(50);
    await p.fill('.dlg .form label:text-is("Hidden layers") + span input', "10, 5"); await p.press('.dlg .form label:text-is("Hidden layers") + span input', "Tab");
    await p.selectOption('.dlg select:has(option[value="loo"])', "10");
    await p.click('.dlg .form label:has-text("Method") .help'); await p.waitForTimeout(150);
    const mh = (await p.textContent(".dlg >> nth=-1").catch(() => "")) || "";
    await p.keyboard.press("Escape"); await p.waitForTimeout(100);
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(250);
    const ml = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis;
    check("Modules › Machine Learning › Regression adds a neural network with its layers, folds and seed, not drawn (0.6.2)", grp && ml?.analysis.kind === "mlreg" && ml.analysis.options.method === "mlp" && ml.analysis.options.hidden === "10, 5" && ml.analysis.options.folds === 10 && ml.analysis.options.seed === 1 && ml.overlay === false, JSON.stringify(ml));
    check("…and its ? explains the methods, cross-validation and Predict New Rows (0.6.2)", mh.includes("Random forest") && mh.includes("Cross-validation") && mh.includes("Predict New Rows"), mh.slice(0, 120));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100); await reset();
    await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
    await p.click('.ribbon .rb:has-text("Redundancy Analysis")'); await p.waitForTimeout(200);
    await p.click('.dlg .form label:text-is("Explanatory") + span .chk >> nth=1');
    await p.click('.dlg .form .chk:has-text("Scale each response")');
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(250);
    const rd = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
    check("…Redundancy Analysis sends the explanatory variables ticked and the responses scaled (0.6.2)", rd?.kind === "rda" && JSON.stringify(rd.options.x) === "[1]" && rd.options.scale === true && rd.options.perms === 999, JSON.stringify(rd));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100); await reset();
    await p.click('.tabs button:text-is("Modules")'); await p.waitForTimeout(100);
    await p.click('.ribbon .rb:has-text("Predict New Rows")'); await p.waitForTimeout(200);
    await p.selectOption('.dlg select:has(option:text-is("Forest model"))', "77");
    await p.click(".dlg .btn.pri"); await p.waitForTimeout(250);
    const pr = (await ops()).find(o => o.AddAnalysis)?.AddAnalysis.analysis;
    check("…Predict New Rows offers the models and copies the chosen one's kind, options, data sets and table (0.6.2)", pr?.kind === "predict" && pr.options.model === 77 && pr.options.kind === "mlreg" && pr.options.of?.seed === 3 && JSON.stringify(pr.options.sets) === "[0,1]" && pr.options.other === P.tables[0].id && pr.options.modelName === "Forest model", JSON.stringify(pr));
    await p.keyboard.press("Escape"); await p.waitForTimeout(100); await reset();
  }
  // 0.6.35 (#142): a matrix surface's box (Z ×) and contour lines on it
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "matrix", rows: 3, sets: [{ title: "0", entry: "rep", reps: 1 }, { title: "1", entry: "rep", reps: 1 }], cols: [[0, 1, 2], [1, 2, 3], [2, 3, 4]], excluded: [] });
      g.settings.column = "surface";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const zs = q.locator('.dlg label:text-is("Box") + span input >> nth=1');
    await zs.fill("2"); await zs.press("Tab"); await q.waitForTimeout(150);
    await q.click('.dlg label:has-text("Contour lines on it") input'); await q.waitForTimeout(150);
    const pl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a matrix surface's Z × and contour lines on it (0.6.35, #142)", pl.some(x => x.zScale === 2) && pl.some(x => x.surfaceContours === true), JSON.stringify(pl));
    await q.close();
  }
  // 0.6.12 (D76, #123): a matrix graph's Format Graph has a Plot page (no data sets list): its own look, and X and Y values
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "matrix", rows: 3, sets: [{ title: "0", entry: "rep", reps: 1 }, { title: "1", entry: "rep", reps: 1 }], cols: [[0, 1, 2], [1, 2, 3], [2, 3, 4]], excluded: [] });
      g.settings.column = "heatmap";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const noList = !(await q.$(".dlg .setwrap"));
    await q.click('.dlg .dtabs button:has-text("Y Axis")'); await q.waitForTimeout(100);
    const noLog = ((await q.textContent(".dlg .fmtpage")) || "").includes("this graph has no log scale");
    check("a matrix graph's axes offer no log scale that would do nothing (0.6.18, #134)", noLog);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(100);
    await q.click('.dlg label:has-text("Write each cell\'s value in it") input'); await q.waitForTimeout(150);
    const ops = () => q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op));
    const pl = (await ops()).map(o => o.GraphSet?.settings?.plot).filter(Boolean);
    await q.click('.dlg button:has-text("Set X and Y Values")'); await q.waitForTimeout(200);
    const ins = await q.$$(".dlg .mxvals input");
    await ins[0].fill("10"); await ins[1].fill("20"); await q.click('.dlg .btn.pri:has-text("Set the Values")'); await q.waitForTimeout(200);
    const mv = (await ops()).find(o => o.MatrixValues)?.MatrixValues;
    check("a matrix graph's Format Graph › Plot: no data sets list, cell values, and Set X and Y Values (0.6.12, #123)", noList && pl.some(x => x.values === true) && JSON.stringify(mv?.x) === "[10,20]" && JSON.stringify(mv?.y) === "[0,1]", JSON.stringify([noList, pl, mv]));
    await q.close();
  }
  // 0.6.13 (D78, #123): a 3D scatter of a many-variables table also has a Plot page: symbols, drop lines…
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["X", "Y", "Z"].map(n => ({ title: n, entry: "rep", reps: 1 })), cols: [[null, null, null], [1, 2, 3], [2, 3, 4], [3, 4, 5]], excluded: [] });
      g.settings.column = "scatter3d";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const noList = !(await q.$(".dlg .setwrap"));
    await q.click('.dlg label:has-text("A line from each point down to the floor") input'); await q.waitForTimeout(150);
    const pl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a 3D scatter's Format Graph › Plot: no data sets list, drop lines (0.6.13, #123)", noList && pl.some(x => x.drops === true), JSON.stringify([noList, pl]));
    await q.close();
  }
  // 0.6.19 (#132): a Taylor diagram's correlation ticks and legend statistics
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "taylor";
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.fill(".dlg .taylorticks input", "0.5, 0.9"); await q.press(".dlg .taylorticks input", "Tab"); await q.waitForTimeout(150);
    await q.selectOption(".dlg .taylorticks select", "on"); await q.waitForTimeout(150);
    const pl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a Taylor diagram's correlation ticks and legend statistics (0.6.19, #132)", pl.some(x => x.ticks === "0.5, 0.9") && pl.some(x => x.stats === "on"), JSON.stringify(pl));
    await q.close();
  }
  // 0.6.21 (#136, #137): a 3D scatter's variables: which one takes each role, and the list to hide and order them
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["P", "Q", "R", "S"].map((n, i) => ({ title: n, entry: "rep", reps: 1, uid: 10 + i })), cols: [[null, null, null], [1, 2, 3], [2, 3, 4], [3, 4, 5], [4, 5, 6]], excluded: [] });
      g.settings.column = "scatter3d";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const slots = await q.$$eval(".dlg .roles select", s => s.length);
    await q.selectOption(".dlg .roles select >> nth=0", "13"); await q.waitForTimeout(150);
    await q.selectOption(".dlg .roles select >> nth=3", "-1"); await q.waitForTimeout(150);
    await q.click(".dlg .serieslist tbody tr:nth-child(2) input[type=checkbox]"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    check("a 3D scatter's variables: roles and the series list (0.6.21, #136, #137)", slots === 4 && ss.some(x => x.roles?.[0] === 13) && ss.some(x => x.roles?.[3] === -1) && ss.some(x => x.sets?.[1]?.show === false), JSON.stringify([slots, ss.map(x => [x.roles, x.sets?.map(y => y.show)])]));
    await q.close();
  }
  // 0.6.22 (#135): a correlation plot's Plot page: its shape, and the colour bar's numbers
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["P", "Q", "R"].map((n, i) => ({ title: n, entry: "rep", reps: 1, uid: 10 + i })), cols: [[null, null, null], [1, 2, 3], [2, 3, 5], [3, 1, 5]], excluded: [] });
      g.settings.column = "corrplot";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Shape") + select', "ellipse"); await q.waitForTimeout(150);
    await q.selectOption(".dlg .cbarnum select", "sci"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    check("a correlation plot's Plot page and the colour bar's numbers (0.6.22, #135)", ss.some(x => x.plot?.shape === "ellipse") && ss.some(x => x.cbarFormat === "sci"), JSON.stringify(ss.map(x => [x.plot?.shape, x.cbarFormat])));
    await q.close();
  }
  // 0.6.23 (#135): a Venn diagram's options on its Data Sets page, in the page's grid (not one cell of it)
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "venn";
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("In each region") + select', "both"); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Names") + select', "legend"); await q.waitForTimeout(150);
    // the label and its control share a row: the grid is intact
    const aligned = await q.evaluate(() => { const l = [...document.querySelectorAll(".dlg label")].find(x => x.textContent === "In each region"); const c = l.nextElementSibling; return Math.abs(l.getBoundingClientRect().top - c.getBoundingClientRect().top) < 12 && c.getBoundingClientRect().left > l.getBoundingClientRect().right; });
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a Venn diagram's options, each beside its label (0.6.23, #135)", aligned && ss.some(x => x.regions === "both") && ss.some(x => x.names === "legend"), JSON.stringify([aligned, ss]));
    await q.close();
  }
  // 0.6.24 (#138): a box plot's notches and mean, and its points' spread, on its Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); Object.assign(f.state.project.graphs[0].settings, { column: "box", points: "each" });
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.click('.dlg label:has-text("Notches") input'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Point spread") + span select', "jitter"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a box plot's notches and its points' spread (0.6.24, #138)", ss.some(x => x.notch === true) && ss.some(x => x.spread === "jitter"), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.25 (#139): a radar's spokes and grid on a grouped table's Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "radar";
      Object.assign(f.state.project.tables[0], { kind: "grouped" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.click('.dlg label:has-text("Clockwise") input'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Grid") + span select', "polygon"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a radar's direction and grid (0.6.25, #139)", ss.some(x => x.clockwise === true) && ss.some(x => x.gridShape === "polygon"), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.26 (#140): a pie's slices list (pulled out) and its labels, on a parts table's Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "pie";
      Object.assign(f.state.project.tables[0], { kind: "parts" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.click(".dlg .rowsfmt tbody tr:nth-child(1) td:last-child input"); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Labels") + span select', "namepct"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a pie's slices pulled out and its labels (0.6.26, #140)", ss.some(x => (x.pull ?? []).length === 1) && ss.some(x => x.label === "namepct"), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.27 (#141): an XY graph's line shape and a data set's line style
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "scatter";
      Object.assign(f.state.project.tables[0], { kind: "xy" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Lines") + span select', "smooth"); await q.waitForTimeout(150);
    await q.selectOption('.dlg .setfmt tbody tr:nth-child(1) td:nth-last-child(3) select', "dashed"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    check("an XY graph's line shape and a data set's line style (0.6.27, #141)", ss.some(x => x.plot?.shape === "smooth") && ss.some(x => x.sets?.[0]?.dash === "dashed"), JSON.stringify(ss.map(x => [x.plot?.shape, x.sets?.map(y => y.dash)])));
    await q.close();
  }
  // 0.6.28 (#142): a vector field's arrows on its Plot page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["X", "Y", "U", "V"].map((n, i) => ({ title: n, entry: "rep", reps: 1, uid: 10 + i })), cols: [[null, null, null], [1, 2, 3], [2, 3, 4], [1, 0, 1], [0, 1, 1]], excluded: [] });
      g.settings.column = "vector";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Arrows") + span select', "middle"); await q.waitForTimeout(150);
    await q.click('.dlg label:has-text("All one length") input'); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a vector field's arrows (0.6.28, #142)", ss.some(x => x.pivot === "middle") && ss.some(x => x.unit === true), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.29 (#144): the stars' and P values' own text size, beside the other text sizes
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "bars";
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:text-is("Graph")'); await q.waitForTimeout(150);
    const box = '.dlg .textsizes input[title*="stars and P values"]';
    await q.fill(box, "13"); await q.press(box, "Tab"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings).filter(Boolean));
    check("the significance text's own size (0.6.29, #144)", ss.some(x => x.sigSize === 13), JSON.stringify(ss.map(x => x.sigSize)));
    await q.close();
  }
  // 0.6.30 (#138): a box plot's width and median line on its Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "box";
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    const w = '.dlg label:text-is("Box") + span input >> nth=0';
    await q.fill(w, "0.3"); await q.press(w, "Tab"); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Median line") + span select', "one"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a box plot's width and median line (0.6.30, #138)", ss.some(x => x.boxWidth === 0.3) && ss.some(x => !!x.medianColor), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.31 (#138): split violins scaled by n, on the Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "violin";
      Object.assign(f.state.project.tables[0], { kind: "column" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Violins") + span select', "count"); await q.waitForTimeout(150);
    await q.click('.dlg label:has-text("Split: pairs share a violin") input'); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("split violins scaled by n (0.6.31, #138)", ss.some(x => x.violinScale === "count") && ss.some(x => x.split === true), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.32 (#139): a radar graph's error band and a grouped line's style column
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "radar";
      Object.assign(f.state.project.tables[0], { kind: "grouped" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Error band") + select', "sem"); await q.waitForTimeout(150);
    const styleCol = await q.$$eval('.dlg th', ths => ths.some(h => h.textContent.trim() === "Line style"));
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a radar graph's error band and line style column (0.6.32, #139)", styleCol && ss.some(x => x.band === "sem"), JSON.stringify([styleCol, ss]));
    await q.close();
  }
  // 0.6.33 (#141): survival curves' censor marks and proportion scale on the Data Sets page
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.column = "";
      Object.assign(f.state.project.tables[0], { kind: "survival" });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Censored") + span select', "plus"); await q.waitForTimeout(150);
    await q.selectOption('.dlg label:text-is("Y axis") + select', "fraction"); await q.waitForTimeout(150);
    const ss = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("survival censor marks and proportion scale (0.6.33, #141)", ss.some(x => x.censorSymbol === "plus") && ss.some(x => x.yScale === "fraction"), JSON.stringify(ss));
    await q.close();
  }
  // 0.6.34 (#142): a ternary graph's grid step and its Colour role offering the row titles
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["A", "B", "C", "D"].map(n => ({ title: n, entry: "rep", reps: 1 })), cols: [[null, null, null], [1, 2, 3], [2, 3, 4], [3, 4, 5], [5, 6, 7]], excluded: [] });
      g.settings.column = "ternary";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const roleOpts = await q.$$eval('.dlg .roles select', ss => ss.length === 4 ? [...ss[3].options].map(o => o.textContent) : []);
    const gs = q.locator('.dlg label:text-is("Grid") + span input');
    await gs.fill("25"); await gs.press("Tab"); await q.waitForTimeout(150);
    const pl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a ternary graph's grid step and Colour role (0.6.34, #142)", roleOpts.some(o => o.includes("Row titles")) && pl.some(x => x.gridStep === 25), JSON.stringify([roleOpts, pl]));
    await q.close();
  }
  // 0.6.37 (#149): a touchpad pinch (many small Ctrl+wheel steps) zooms the graph smoothly; a mouse notch about 10 %
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(400);
    const w = () => q.$eval(".gpage .gpaper", e => e.getBoundingClientRect().width);
    const wheel = (dy, n) => q.$eval(".gpage", (el, [dy, n]) => { for (let i = 0; i < n; i++) el.dispatchEvent(new WheelEvent("wheel", { deltaY: dy, ctrlKey: true, bubbles: true, cancelable: true })); }, [dy, n]);
    const w0 = await w(); await wheel(-4, 10); await q.waitForTimeout(150);
    const w1 = await w(); await wheel(-100, 1); await q.waitForTimeout(150);
    const w2 = await w();
    check("a touchpad pinch zooms a graph smoothly, a mouse notch about 10 % (0.6.37, #149)", w1 / w0 > 1.02 && w1 / w0 < 1.08 && w2 / w1 > 1.08 && w2 / w1 < 1.13, JSON.stringify([w0, w1, w2]));
    await q.close();
  }
  // 0.6.38 (#153): Update now with unsaved changes asks to save first; Don't Save then installs
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.dirty = true;
      const m = { state: f.state, check_update: { available: true, latest: "9.9.9", url: "https://example.invalid/x.exe", sums: "", size: 1048576, notes: "" }, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(1200);
    await q.click('button:has-text("Update now")'); await q.waitForTimeout(200);
    const asked = !!(await q.$('.dlg:has-text("Save changes?")'));
    const early = await q.evaluate(() => window.__calls.some(x => x[0] === "install_update"));
    await q.click('.dlg button:has-text("Don\'t save")'); await q.waitForTimeout(200);
    const later = await q.evaluate(() => window.__calls.some(x => x[0] === "install_update"));
    check("Update now asks to save unsaved changes first (0.6.38, #153)", asked && !early && later, JSON.stringify([asked, early, later]));
    await q.close();
  }
  // 0.6.38 (#151): a graph zoomed wider than its page, with Format Graph docked: its left edge can be scrolled to, and
  // the room kept for the dialog follows where the dialog is
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(400);
    await q.$eval(".gpage", el => { for (let i = 0; i < 12; i++) el.dispatchEvent(new WheelEvent("wheel", { deltaY: -100, ctrlKey: true, bubbles: true, cancelable: true })); });
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(300);
    const edge = await q.$eval(".gpage", pg => { pg.scrollLeft = 0; const a = pg.getBoundingClientRect(), b = pg.querySelector(".gpaper").getBoundingClientRect(); return [Math.round(b.left - a.left), Math.round(b.width), Math.round(a.width)]; });
    const pad0 = await q.$eval(".gpage", pg => getComputedStyle(pg).paddingRight);
    const h = await q.$(".ov.dock .dlg header"); const hb = await h.boundingBox();
    await q.mouse.move(hb.x + 40, hb.y + 8); await q.mouse.down(); await q.mouse.move(hb.x - 700, hb.y + 8, { steps: 4 }); await q.mouse.up(); await q.waitForTimeout(150);
    const pad1 = await q.$eval(".gpage", pg => getComputedStyle(pg).paddingRight);
    check("a zoomed graph beside Format Graph scrolls to its left edge; the room follows the dialog (0.6.38, #151)", edge[1] > edge[2] && edge[0] >= 0 && parseFloat(pad0) > 400 && parseFloat(pad1) < 40, JSON.stringify([edge, pad0, pad1]));
    await q.close();
  }
  // 0.6.39 (#152): the memory Datum Plot uses, in the status bar, with the engines' share and the peak in its tooltip
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: f.state, memory: { total: 412 * 1048576, engine: 240 * 1048576, peak: 520 * 1048576 }, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    const mem = await q.$eval(".status .mem", e => [e.textContent, e.title]).catch(() => null);
    check("the status bar shows the memory in use, the engines' share and the peak (0.6.39, #152)", !!mem && mem[0] === "Memory 412 MB" && mem[1].includes("240 MB") && mem[1].includes("520 MB"), JSON.stringify(mem));
    await q.close();
  }
  // 0.6.43 (#155): a surface from points: a colour map for one surface, in the Plot page's series list
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["X", "Y", "Upper", "Lower"].map((n, i) => ({ title: n, entry: "rep", reps: 1, uid: i + 1 })), cols: [[null, null, null], [1, 2, 3], [2, 3, 1], [3, 4, 5], [0, 1, 0]], excluded: [] });
      g.settings.column = "trisurf";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const rows = await q.$$(".dlg .serieslist tbody tr");
    const sel = rows.length > 2 ? await rows[2].$("select") : null;
    if (sel) { await sel.selectOption("magma"); await q.waitForTimeout(150); }
    const st = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.sets).filter(Boolean).pop());
    check("a surface from points takes its own colour map in the series list (0.6.43, #155)", !!sel && (st || []).some(s => s && s.cmap === "magma"), JSON.stringify([rows.length, st]));
    await q.close();
  }
  // 0.6.14 (D79, #123): a bubble graph's Plot page: the largest bubble's size
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t = f.state.project.tables[0], g = f.state.project.graphs[0];
      Object.assign(t, { kind: "multi", rows: 3, sets: ["X", "Y", "Size"].map(n => ({ title: n, entry: "rep", reps: 1 })), cols: [[null, null, null], [1, 2, 3], [2, 3, 4], [3, 4, 5]], excluded: [] });
      g.settings.column = "bubble";
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Plot")'); await q.waitForTimeout(150);
    const noList = !(await q.$(".dlg .setwrap"));
    const big = q.locator('.dlg label:has-text("Largest bubble") + span input');
    await big.fill("40"); await big.press("Tab"); await q.waitForTimeout(150);
    const pl = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.plot).filter(Boolean));
    check("a bubble graph's Format Graph › Plot: no data sets list, the largest bubble's size (0.6.14, #123)", noList && pl.some(x => x.size === 40), JSON.stringify([noList, pl]));
    await q.close();
  }
  // 0.6.15 (D77): an XY graph draws a data set of another XY table (Format Graph › Data Sets › Add from Another Table)
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t0 = f.state.project.tables[0];
      f.state.project.tables.push({ ...structuredClone(t0), id: 501, name: "Run B", rows: 2, sets: [{ title: "Strain B", entry: "rep", reps: 1, uid: 7 }], cols: [[0.5, 1.5], [3, 4]], excluded: [], rowTitles: [] });
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    await q.click('.dlg .extrasets button:has-text("Add from Another Table")'); await q.waitForTimeout(150);
    const menu = (await q.textContent(".menu").catch(() => "")) || "";
    await q.click('.menu button:has-text("Run B › Strain B")'); await q.waitForTimeout(150);
    const ex = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.extra).filter(Boolean).pop());
    check("Format Graph › Data Sets › Add from Another Table puts another XY table's data set on the graph (0.6.15)", menu.includes("Run B") && ex?.length === 1 && ex[0].table === 501 && ex[0].uid === 7, JSON.stringify([menu.slice(0, 60), ex]));
    await q.close();
  }
  // 0.6.36 (#145, #146): a data set from another table shows its Automatic colour (not near-black) and every line setting
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); const t0 = f.state.project.tables[0];
      f.state.project.tables.push({ ...structuredClone(t0), id: 501, name: "Run B", rows: 2, sets: [{ title: "Strain B", entry: "rep", reps: 1, uid: 7 }], cols: [[0.5, 1.5], [3, 4]], excluded: [], rowTitles: [] });
      f.state.project.graphs[0].settings.extra = [{ table: 501, uid: 7, style: { show: true, color: "", symbol: "", size: 6, filled: true, line: null, width: 1 } }];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Data Sets")'); await q.waitForTimeout(150);
    const box = await q.$eval(".dlg .extrasets td .cbox", b => [b.title, getComputedStyle(b.querySelector("i")).backgroundColor, !!b.querySelector("small")]);
    const heads = await q.$$eval(".dlg .extrasets th", ths => ths.map(h => h.textContent.trim()));
    await q.selectOption('.dlg .extrasets tbody tr select >> nth=2', "dashed"); await q.waitForTimeout(150);
    const ex = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.extra).filter(Boolean).pop());
    check("a data set from another table: Automatic colour from the scheme, every line setting (0.6.36, #145, #146)",
      box[0].includes("automatic") && box[2] && box[1] !== "rgb(34, 34, 34)" && ["Symbol border", "Symbol fill", "Line width", "Line style", "Error bars", "Y axis"].every(h => heads.includes(h)) && ex?.[0]?.style?.dash === "dashed",
      JSON.stringify([box, heads, ex]));
    await q.close();
  }
  // 0.6.16 (#126): Esc closes the top window even when the keyboard is outside it; a click on a window brings it to the top
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : c === "apply" ? f.state : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(150);  // the keyboard leaves the window
    await q.keyboard.press("Escape"); await q.waitForTimeout(150);
    const closed1 = !(await q.$(".dlg"));
    // two windows: Esc closes the top one first, then the next
    await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    const lg = await q.$$eval(".dlg .dtabs button", bs => bs.map(b => b.textContent.trim()).find(t => /^Legend/.test(t)) || "Legend");
    await q.click(`.dlg .dtabs button:has-text("${lg}")`); await q.waitForTimeout(100);
    await q.click('.dlg button:has-text("Add Entry")'); await q.waitForTimeout(200);
    const two = (await q.$$(".dlg")).length;
    await q.mouse.click(400, 860); await q.evaluate(() => (document.activeElement)?.blur?.());  // outside both windows
    await q.keyboard.press("Escape"); await q.waitForTimeout(150);
    const left = await q.$$eval(".dlg header", hs => hs.map(h => h.textContent));
    await q.keyboard.press("Escape"); await q.waitForTimeout(150);
    const none = !(await q.$(".dlg"));
    check("Esc closes a window when the keyboard is outside it, the top one first, one at a time (0.6.16, #126)", closed1 && two === 2 && left.length === 1 && left[0].includes("Format Graph") && none, JSON.stringify([closed1, two, left, none]));
    await q.close();
  }
  // 0.6.5 (#115): Format Graph › Notes: each note's line has a style and a width
  {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await q.addInitScript(([f, rd]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.graphs[0].settings.notes = [{ kind: "line", x: 1, y: 0.2, x2: 10, y2: 1.2, text: "", color: "", size: 0, bold: false }];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true, langAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render]);
    await q.goto(url); await q.waitForTimeout(900);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(150); }
    await q.click('.nav .nitem:has(span:text-is("Growth")) >> nth=1'); await q.waitForTimeout(300);
    await q.click('.tabs button:text-is("Graph")'); await q.click('.ribbon .rb.big:has-text("Format Axes")'); await q.waitForTimeout(250);
    await q.click('.dlg .dtabs button:has-text("Notes")'); await q.waitForTimeout(150);
    const head = (await q.textContent(".dlg .setfmt thead").catch(() => "")) || "";
    await q.selectOption(".dlg .notelines select", "dotted"); await q.waitForTimeout(150);
    await q.fill(".dlg .notelines input", "2.5"); await q.press(".dlg .notelines input", "Tab"); await q.waitForTimeout(150);
    const ns = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.notes?.[0]).filter(Boolean));
    const row = await q.evaluate(() => { const s = document.querySelector(".dlg .notelines select").getBoundingClientRect(), i = document.querySelector(".dlg .notelines input").getBoundingClientRect(); return Math.abs(s.top + s.height / 2 - (i.top + i.height / 2)) < 4 && i.left > s.left; });
    // 0.6.17 (#129): a note drawn under the data, and its place among the notes
    await q.click('.dlg .setfmt input[title="Drawn under the data"]'); await q.waitForTimeout(150);
    const under = await q.evaluate(() => window.__calls.filter(x => x[0] === "apply").map(x => x[1].op.GraphSet?.settings?.notes?.[0]).filter(Boolean).some(n => n.under === true));
    const orderBtns = await q.$$eval('.dlg .setfmt td.nowrap button', bs => bs.map(b => b.textContent + (b.disabled ? "-" : "+")));
    check("Format Graph › Notes: Below data, and ▲ ▼ to order the notes (0.6.17, #129)", under && orderBtns.join("") === "▲-▼-", JSON.stringify([under, orderBtns]));
    check("…the style and the width sit side by side, so the row keeps its height (0.6.9, #115)", row);
    check("Format Graph › Notes gives each note's line a style and a width (0.6.5, #115)", head.includes("Line") && ns.some(n => n.style === "dotted") && ns.some(n => n.width === 2.5), JSON.stringify([head.slice(0, 80), ns.map(n => [n.style, n.width])]));
    await q.close();
  }
  // 0.6.0 (J18): languages. A page whose system is in Chinese: the first start asks once; the View tab and Options
  // switch the window at once; the ribbon, tabs, navigator and status bar are then without English; statistical
  // terms stay English unless asked.
  for (const sys of ["zh-CN", "fr-FR"]) {
    const q = await b.newPage({ viewport: { width: 1440, height: 900 }, locale: sys });
    await q.addInitScript(([f, rd, ln]) => {
      window.__calls = [];
      f = structuredClone(f); f.state.project.analyses = [{ id: 99, table: f.state.project.tables[0].id, name: "Growth fit", kind: "linear", sets: [], options: { xmax: 10 } }];
      const m = { state: f.state, options: { theme: "light", autosave: 0, decimals: -1, reps: 3, entry: "rep", error: "sd", width: 80, height: 60, font: "Arial", fontSize: 10, dpi: 300, paper: "A4", dateOrder: "dmy", modulesAsked: true }, templates: f.templates, recent: [], version: "test", render: rd, render_page: rd, result: ln.result, models: ln.models };
      try { localStorage.setItem("guide-hint", "1"); } catch {}
      window.__TAURI__ = { core: { invoke: async (c, a) => { window.__calls.push([c, a]); return c in m ? m[c] : null; } }, event: { listen: async () => () => {} } };
    }, [fix, render, lin]);
    const errs = []; q.on("pageerror", e => errs.push(String(e)));
    await q.goto(url); await q.waitForTimeout(1200);
    const ask = (await q.textContent(".dlg").catch(() => "")) || "";
    if (sys === "fr-FR") {
      check("the first start asks once whether to use the system's language (French), English kept unless chosen (0.6.0)", ask.includes("Keep English") && ask.includes("Français") && (await q.textContent(".tabs")).includes("Data"), ask.slice(0, 120));
      await q.click('.dlg button:has-text("Keep English")'); await q.waitForTimeout(200);
      const kept = await q.evaluate(() => window.__calls.filter(x => x[0] === "set_options").map(x => x[1].opts).pop());
      check("…Keep English remembers that it asked", kept?.langAsked === true && !kept?.lang, JSON.stringify(kept && [kept.lang, kept.langAsked]));
      await q.close(); continue;
    }
    await q.click('.dlg button:has-text("简体中文")'); await q.waitForTimeout(600);
    const tabs = (await q.textContent(".tabs")) || "";
    const so = await q.evaluate(() => window.__calls.filter(x => x[0] === "set_options").map(x => x[1].opts).pop());
    check("…choosing Chinese switches the window at once and remembers it (0.6.0)", so?.lang === "zh-CN" && so?.langAsked === true && !/Data|Analyze|Graph|Help/.test(tabs) && /数据/.test(tabs), tabs);
    if (await q.$(".bs .back")) { await q.click(".bs .back"); await q.waitForTimeout(200); }
    let english = [];
    for (let i = 1; i < (await q.$$(".tabs > button")).length; i++) {
      await q.click(`.tabs > button >> nth=${i}`); await q.waitForTimeout(150);
      const txt = await q.evaluate(() => [...document.querySelectorAll(".ribbon .cap, .ribbon .rb span, .tabs, .nav .nhead, .status")].map(e => e.innerText).join("\n"));
      english.push(...txt.split("\n").map(s => s.trim()).filter(s => /\b[A-Za-z]{4,}\b/.test(s) && !/^(Datum Plot|Python|GitHub|IC50|EC50|Arial|Calibri|Segoe UI|Tahoma|Verdana|Times New Roman|Cambria|Georgia|Consolas|IBM Plex Sans|Bland-Altman|Weibull|Arrhenius|DSC \/ TGA|MANOVA|ANOVA|Growth.*|English|Français|Español|t-test|.*ANOVA|PCA|ROC.*|.*TIFF.*|.*Python.*|.*GITHUB.*|.*（Windows）)$/i.test(s)));
    }
    check("…then the ribbon, tabs, navigator and status bar have no English left (names, fonts and methods aside)", english.length === 0, [...new Set(english)].slice(0, 12).join(" | "));
    // results from the engine: titles, labels and the answer translated; terms English with the meaning in the tip
    await q.click('.nav .nitem:has-text("Growth fit")'); await q.waitForTimeout(500);
    const rt = (await q.textContent(".rview").catch(() => "")) || "";
    const tip = await q.evaluate(() => [...document.querySelectorAll(".rview td, .rview th")].find(e => e.textContent.replace(/\u2060/g, "").trim() === "P value")?.getAttribute("title") || "");
    check("…results: the engine's titles, rows and answer in Chinese, numbers as given, P value in English with its meaning in the tip", /斜率/.test(rt) && /答案|结论|回答/.test(rt) && rt.includes(lin.result.tabs[0].tables[0].rows[0][1]) && /P/.test(tip) && /值/.test(tip), rt.slice(0, 160) + " | tip " + tip);
    // "Text in graphs": the engine gets the labels it writes, and the results' own plots show them in Chinese
    await q.click('.tabs .file'); await q.waitForTimeout(200);
    await q.click('.bs aside button:has-text("选项")'); await q.waitForTimeout(200);
    await q.click('.options label.chk:has-text("图表自身的文字也使用此语言")'); await q.waitForTimeout(400);
    const gm = await q.evaluate(() => window.__calls.filter(x => x[0] === "set_graph_text").map(x => x[1].map).pop() || {});
    await q.click(".bs .back"); await q.waitForTimeout(200);
    await q.click('.nav .nitem:has-text("Growth fit")'); await q.waitForTimeout(500);
    const pic = decodeURIComponent((await q.getAttribute(".rplots img >> nth=0", "src").catch(() => "")) || "");
    check("…Text in graphs: the engine gets the labels it writes in Chinese, and a residual plot shows 残差 (0.6.0)", gm.Residual === "残差" && pic.includes(">残差</text>"), JSON.stringify([gm.Residual, Object.keys(gm).length, pic.includes("Residual")]));
    // the View tab switches back, and "Terms too"
    const view = await q.$$eval(".tabs > button", bs => bs.findIndex(b => b.textContent === "视图"));
    await q.click(`.tabs > button >> nth=${view}`); await q.waitForTimeout(150);
    await q.selectOption(".ribbon select.langpick", "en"); await q.waitForTimeout(300);
    check("View › Language switches back to English at once", ((await q.textContent(".tabs")) || "").includes("Analyze"));
    await q.click('.tabs button:text-is("File")'); await q.waitForTimeout(150);
    await q.click('.bs aside button:has-text("Options")'); await q.waitForTimeout(200);
    const op = (await q.textContent(".options").catch(() => "")) || "";
    check("File › Options › Language: the language, statistical terms and text in graphs (0.6.0)", op.includes("Translate statistical terms too") && op.includes("Draw the graphs' own text in this language"), op.slice(0, 200));
    check("…without script errors", errs.length === 0, errs.join(" | "));
    await q.close();
  }
  check("no script errors", errors.length === 0, errors.join(" | "));
  await b.close(); srv.close();
  console.log(failed ? `\n${failed} failed` : "\nall passed");
  process.exit(failed ? 1 : 0);
})();
