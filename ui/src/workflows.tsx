// Modules › guided tasks (0.5.4 on, K3–K7): a task's settings, its files (read by role and unit in the engine), then
// what happened to every input and the results. The tables, analyses and graphs it makes are ordinary ones: edit
// them as any other, and the project still opens with the module switched off.
import { For, Show, createSignal, JSX } from "solid-js";
import { act, call, open, openDialog, setOut, toast, P } from "./store";
import { Dialog, Pick, Check } from "./ui";
import { setG } from "./format";

type Done = { plan?: { analysis: string; title?: string; sets?: number[]; options?: Record<string, unknown>; graph?: { x?: Record<string, unknown>; y?: Record<string, unknown>; set?: Record<string, unknown> } }[]; status?: string[][]; rows?: string[][]; columns?: string[]; summary?: string };

/** Runs a task: the engine makes the tables (one undo step), then each gets its analysis, drawn on its graph. */
export const runTask = async (kind: string, title: string, opts: Record<string, unknown>, files = true) => {
  const before = new Set(P().tables.map(t => t.id));
  const o = await call<any>("workflow", { kind, opts, files });
  if (!o) return false;
  setOut(o);
  const r: Done = o, fresh = P().tables.filter(t => !before.has(t.id));
  const ops = fresh.flatMap((t, i) => { const pl = r.plan?.[i]; return pl?.analysis ? [{ AddAnalysis: { analysis: { id: 0, table: t.id, name: `${pl.title ?? pl.analysis} · ${t.name}`, kind: pl.analysis, sets: pl.sets ?? [], options: pl.options }, overlay: true } }] : []; });
  if (ops.length) await act({ Batch: ops });
  for (const [i, t] of fresh.entries()) {  // the graph as the task needs it (a log dose axis)
    const pl = r.plan?.[i], g = P().graphs.find(x => x.table === t.id);
    if (pl?.graph && g) await setG(g, s => ({ ...s, ...(pl.graph!.set ?? {}), x: { ...s.x, ...(pl.graph!.x ?? {}) }, y: { ...s.y, ...(pl.graph!.y ?? {}) } }));
  }
  if (fresh.length) open("data", fresh[0].id);
  openDialog(() => <Dialog title={title} help="tasks" wide cancel="Close" extra={<button class="btn" onClick={() => call("copy_text", { text: [r.columns ?? [], ...(r.rows ?? [])].map(l => l.join("\t")).join("\n") })}>Copy Results</button>}>
    <p><b>{r.summary}</b> {fresh.length} table{fresh.length === 1 ? "" : "s"} added, each with its analysis and graph (see Results and Graphs).</p>
    <Show when={(r.rows ?? []).length}><table class="tbl taskres"><thead><tr><For each={r.columns ?? []}>{c => <th>{c}</th>}</For></tr></thead>
      <tbody><For each={r.rows ?? []}>{l => <tr><For each={l}>{c => <td>{c}</td>}</For></tr>}</For></tbody></table></Show>
    <p class="muted">Each input:</p>
    <table class="tbl taskstatus"><thead><tr><th>Input</th><th>Group</th><th>Status</th><th>How it was read, or why not</th></tr></thead>
      <tbody><For each={r.status ?? []}>{l => <tr classList={{ bad: l[2] === "skipped", note: l[2] !== "used" && l[2] !== "skipped" }}><For each={l}>{c => <td>{c}</td>}</For></tr>}</For></tbody></table>
  </Dialog>);
  return true;
};

const Num = (p: { v: () => string; set: (v: string) => void; w?: number; ph?: string }) =>
  <input type="number" min="0" step="any" style={{ width: `${p.w ?? 70}px` }} placeholder={p.ph ?? ""} value={p.v()} onInput={e => p.set(e.currentTarget.value)} />;
const Muted = (p: { children: JSX.Element }) => <span class="muted">{p.children}</span>;

/** Engineering & Materials › Compare Tensile Tests (K3, 0.5.4). */
export const tensileTask = () => openDialog(() => {
  const [inp, setInp] = createSignal("auto"), [area, setArea] = createSignal(""), [gauge, setGauge] = createSignal(""), [off, setOff] = createSignal("0.2"), [lots, setLots] = createSignal("name");
  return (
    <Dialog title="Compare Tensile Tests" help="tasks" okText="Choose Files…" ok={() => runTask("tensile", "Compare Tensile Tests", { input: inp(), area: +area() || 0, gauge: +gauge() || 0, offset: +off() || 0.2, lots: lots() })}>
      <div class="form tensiletask">
        <label>Each file holds</label><Pick value={inp()} set={setInp} options={[["auto", "Found from the headings"], ["ss", "Strain and stress"], ["le", "Load and extension"]]} />
        <label>Specimens</label><span class="inline"><Muted>cross-section</Muted><Num v={area} set={setArea} ph="area" /><Muted>mm² · gauge length</Muted><Num v={gauge} set={setGauge} ph="length" /><Muted>mm (for load and extension)</Muted></span>
        <label>Offset yield</label><span class="inline"><Num v={off} set={setOff} w={60} /><Muted>% (0.2 gives Rp0.2)</Muted></span>
        <label>Lots</label><Pick value={lots()} set={setLots} options={[["name", "From the file names (Lot A_1, Lot A_2 … → Lot A)"], ["one", "All files in one lot"]]} />
      </div>
      <p class="muted">Choose one file per specimen next (CSV, TXT or a workbook). Columns are found by their headings: strain and stress, or load and extension, in any order; units in brackets are read (MPa, GPa, Pa, psi; N, kN; mm, m; % or mm/mm). Each specimen's modulus, offset yield and UTS come from its own points; every file gets a status, and one that cannot be read is skipped with the reason. Each lot becomes a table of curves with its tensile test, and with two lots or more the modulus, yield and UTS are compared between lots.</p>
    </Dialog>
  );
});

/** Life Sciences › Compare Dose–Response Curves (K4, 0.5.5). */
export const doseTask = () => openDialog(() => {
  const [norm, setNorm] = createSignal("none"), [fix, setFix] = createSignal(true), [model, setModel] = createSignal("4");
  return (
    <Dialog title="Compare Dose–Response Curves" help="tasks" okText="Choose Files…" ok={() => runTask("dose", "Compare Dose–Response Curves", { normalize: norm(), fix: fix(), model: model() })}>
      <div class="form dosetask">
        <label>Normalise</label><Pick value={norm()} set={setNorm} options={[["none", "No, fit the responses as they are"], ["controls", "Each file to its own controls (vehicle = 100 %, blank = 0 %)"], ["range", "Each compound to its own range"]]} />
        <Show when={norm() === "controls"}><label /><Check label="Fix the curves' bottom at 0 % and top at 100 %" value={fix()} set={setFix} /></Show>
        <label>Model</label><Pick value={model()} set={setModel} options={[["4", "4 parameters (variable Hill slope)"], ["3", "3 parameters (Hill slope fixed at 1)"]]} />
      </div>
      <p class="muted">Choose the files next: a dose column (Dose or Concentration, with its unit: nM, µM, M or ng/mL, µg/mL…) and response columns. Columns of one compound share its name with a replicate number (Drug A rep 1, Drug A rep 2); a file with one response column is the compound named by the file. Vehicle or DMSO columns (or dose 0) are the 100 % control and Blank or Positive columns the 0 % control. Doses are brought to one unit, every compound is fitted, their IC50s are compared, and every file gets a status.</p>
    </Dialog>
  );
});

/** Analytical Chemistry › Calibration and Unknowns (K5, 0.5.6). */
export const calibTask = () => openDialog(() => {
  const [model, setModel] = createSignal("linear"), [weight, setWeight] = createSignal("none");
  return (
    <Dialog title="Calibration and Unknowns" help="tasks" okText="Choose Files…" ok={() => runTask("calib", "Calibration and Unknowns", { model: model(), weight: weight() })}>
      <div class="form calibtask">
        <label>Line</label><Pick value={model()} set={setModel} options={[["linear", "Straight line"], ["origin", "Straight line through zero"], ["quadratic", "Quadratic"]]} />
        <label>Weighting</label><Pick value={weight()} set={setWeight} options={[["none", "None (equal scatter at every concentration)"], ["1/x", "1/x"], ["1/x2", "1/x² (scatter grows with the concentration)"]]} />
      </div>
      <p class="muted">Choose the files next: a Sample (or Name) column, a Concentration (or Standard) column with its unit, and one or more Response columns (Signal, Area, Absorbance…; several are replicates). Rows with a concentration are standards (a row named Blank counts as 0); rows without one are the unknown samples. Datum Plot fits the line, gives LOD and LOQ, and reads each unknown off it with its 95 % interval, flagging those below the limits or outside the standards.</p>
    </Dialog>
  );
});

/** Analyze › Simulate (B55, 0.5.11): data from a model, and a Monte Carlo study of its analysis; no files. */
export const simulateTask = () => openDialog(() => {
  const [kind, setKind] = createSignal("xy"), [eq, setEq] = createSignal("Y = Top*exp(-k*X)"), [pars, setPars] = createSignal("Top=100, k=0.3");
  const [x0, setX0] = createSignal("0"), [x1, setX1] = createSignal("10"), [pts, setPts] = createSignal("10"), [reps, setReps] = createSignal("2");
  const [noise, setNoise] = createSignal("3"), [nk, setNk] = createSignal("sd"), [means, setMeans] = createSignal("10, 11, 12"), [sd, setSd] = createSignal("2"), [n, setN] = createSignal("10");
  const [runs, setRuns] = createSignal("0"), [seed, setSeed] = createSignal("");
  const I = (v: () => string, s: (x: string) => void, w = "90px", ph = "") => <input style={{ width: w }} placeholder={ph} value={v()} onInput={e => s(e.currentTarget.value)} />;
  return (
    <Dialog title="Simulate Data" help="simulate" okText="Simulate" ok={() => runTask("simulate", "Simulate Data", kind() === "xy"
      ? { kind: "xy", equation: eq(), params: pars(), xmin: +x0(), xmax: +x1(), points: +pts() || 10, reps: +reps() || 1, noise: +noise() || 0, noiseKind: nk(), runs: +runs() || 0, seed: seed().trim() }
      : { kind: "groups", means: means(), sd: +sd() || 1, n: +n() || 10, runs: +runs() || 0, seed: seed().trim() }, false)}>
      <div class="form simtask">
        <label>Simulate</label><Pick value={kind()} set={setKind} options={[["xy", "A curve: Y from an equation, with noise"], ["groups", "Groups: values from means and an SD"]]} />
        <Show when={kind() === "xy"} fallback={<>
          <label>Group means</label>{I(means, setMeans, "200px", "e.g. 10, 11, 12")}
          <label>SD, n per group</label><span class="inline">{I(sd, setSd)}{I(n, setN, "70px")}</span>
        </>}>
          <label>Equation</label>{I(eq, setEq, "260px")}
          <label>Parameters</label>{I(pars, setPars, "260px", "e.g. Top=100, k=0.3")}
          <label>X from, to</label><span class="inline">{I(x0, setX0)}{I(x1, setX1)}</span>
          <label>Points, replicates</label><span class="inline">{I(pts, setPts, "70px")}{I(reps, setReps, "70px")}</span>
          <label>Noise</label><span class="inline">{I(noise, setNoise)}<Pick value={nk()} set={setNk} options={[["sd", "SD (the same everywhere)"], ["pct", "% of Y (grows with Y)"]]} /></span>
        </Show>
        <label>Monte Carlo</label><span class="inline">{I(runs, setRuns, "80px")}<span class="muted">data sets analysed (0 = just one table; up to 2000)</span></span>
        <label>Seed</label>{I(seed, setSeed, "90px", "random")}
      </div>
      <p class="muted">A curve is fitted with its own equation; groups are compared by a t-test (two) or one-way ANOVA. With a Monte Carlo study, the same analysis runs on every simulated data set: for a curve, each parameter's mean, SD, bias and how often its 95 % CI holds the true value; for groups, how often P &lt; 0.05 (the power). The same seed gives the same data.</p>
    </Dialog>
  );
});

/** Analyze › Parametric Surface (D69, 0.5.17): X, Y and Z from U and V; no files. */
export const parametricTask = () => openDialog(() => {
  const [x, setX] = createSignal("(3 + cos(V))*cos(U)"), [y, setY] = createSignal("(3 + cos(V))*sin(U)"), [z, setZ] = createSignal("sin(V)");
  const [u0, setU0] = createSignal("0"), [u1, setU1] = createSignal("2*pi"), [v0, setV0] = createSignal("0"), [v1, setV1] = createSignal("2*pi"), [n, setN] = createSignal("40");
  const I = (v: () => string, s: (x: string) => void, w = "260px") => <input class="mono" style={{ width: w }} value={v()} onInput={e => s(e.currentTarget.value)} />;
  return (
    <Dialog title="Parametric Surface" help="graphstyle" okText="Make" ok={() => runTask("parametric", "Parametric Surface", { x: x(), y: y(), z: z(), u0: u0(), u1: u1(), v0: v0(), v1: v1(), n: +n() || 40 }, false)}>
      <div class="form paramtask">
        <label>X(U, V)</label>{I(x, setX)}<label>Y(U, V)</label>{I(y, setY)}<label>Z(U, V)</label>{I(z, setZ)}
        <label>U from, to</label><span class="inline">{I(u0, setU0, "90px")}{I(u1, setU1, "90px")}</span>
        <label>V from, to</label><span class="inline">{I(v0, setV0, "90px")}{I(v1, setV1, "90px")}</span>
        <label>Points</label><span class="inline">{I(n, setN, "70px")}<span class="muted">along each of U and V (4–200)</span></span>
      </div>
      <p class="muted">The equations use U, V, numbers, + − × ÷ ^ and exp, log, sqrt, sin, cos, tan, tanh, abs; pi is π. A table of U, V, X, Y and Z is made and drawn as the surface (a torus to start with).</p>
    </Dialog>
  );
});

/** Astronomy › Analyze a Light Curve (K7, 0.5.8). */
export const lightTask = () => openDialog(() => {
  const [unit, setUnit] = createSignal(""), [pmin, setPmin] = createSignal(""), [pmax, setPmax] = createSignal("");
  return (
    <Dialog title="Analyze a Light Curve" help="astro" okText="Choose Files…" ok={() => runTask("light", "Analyze a Light Curve", { unit: unit(), pmin: pmin().trim(), pmax: pmax().trim() })}>
      <div class="form lighttask">
        <label>Brightness</label><Pick value={unit()} set={setUnit} options={[["", "From the heading (flux, rate or counts; otherwise magnitude)"], ["mag", "Magnitude"], ["flux", "Flux"]]} />
        <label>Shortest period</label><input placeholder="automatic" value={pmin()} onInput={e => setPmin(e.currentTarget.value)} />
        <label>Longest period</label><input placeholder="automatic" value={pmax()} onInput={e => setPmax(e.currentTarget.value)} />
      </div>
      <p class="muted">Choose one file per object: a time column (Time, BJD, HJD, JD, MJD…), a brightness column (a magnitude such as V, or a flux), its uncertainty (err, error, sigma…) and a quality flag if there is one. Rows with a flag other than 0 are left out and counted. Each object gets its table, its periodogram, the period with its error and false-alarm probability, and the folded curve.</p>
    </Dialog>
  );
});

/** Quality › Assess a Process (K6, 0.5.7). */
export const processTask = () => openDialog(() => {
  const [lsl, setLsl] = createSignal(""), [usl, setUsl] = createSignal(""), [target, setTarget] = createSignal("");
  return (
    <Dialog title="Assess a Process" help="quality" okText="Choose Files…" ok={() => lsl().trim() || usl().trim() ? runTask("process", "Assess a Process", { lsl: lsl().trim(), usl: usl().trim(), target: target().trim() }) : (toast("Type at least one specification limit (LSL or USL)."), false)}>
      <div class="form processtask">
        <label>Lower limit (LSL)</label><input value={lsl()} onInput={e => setLsl(e.currentTarget.value)} />
        <label>Upper limit (USL)</label><input value={usl()} onInput={e => setUsl(e.currentTarget.value)} />
        <label>Target</label><input placeholder="optional, for Cpm" value={target()} onInput={e => setTarget(e.currentTarget.value)} />
      </div>
      <p class="muted">Type at least one specification limit, then choose the files in time order: a measurement column (Value, Measurement, Result, Diameter…) and, if the parts were measured in subgroups, a Subgroup (or Batch, Lot) column. Datum Plot draws the control chart, gives Cp, Cpk, Pp, Ppk and Cpm with the parts per million outside the specification, tests normality, and shows how each number was found.</p>
    </Dialog>
  );
});
