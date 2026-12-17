// 0.4.48 (K1): modules. One installer holds them all; a module that is switched off only hides its commands
// (the Modules tab, Analyze Data, samples). Projects that use it still open, show and recompute as usual.
import { For, createSignal } from "solid-js";
import { opts, setOpts, toast, openDialog } from "./store";
import { invoke } from "./api";
import { Dialog, Check } from "./ui";

/** [id, name, what it adds]. A module with nothing in it yet (Analytical Chemistry, Astronomy, Paper / Report) is
 *  added here with its first tool (PLAN-0.4.48 §2). */
export const MODULES: [string, string, string][] = [
  ["life", "Life Sciences / Bio-chem", "IC50 / EC50, survival, ROC curves, Bland-Altman, agreement (kappa), area under the curve"],
  ["eng", "Engineering & Materials", "Tensile tests, Weibull, Arrhenius, S–N curves, DSC / TGA, peaks, signals and wavelets, smoothing, surface fits"],
  ["quality", "Quality", "Control charts and capability, Assess a Process, two-level designs and factorial analysis"],
  ["chem", "Analytical Chemistry", "Calibration lines, LOD and LOQ, unknown samples' concentrations; Calibration and Unknowns"],
  ["astro", "Astronomy", "Light curves: periodogram, period and its error, false-alarm probability, phase folding; Analyze a Light Curve"],
  ["ml", "Machine Learning", "Classification (support vector machines, random forests, nearest neighbours) with cross-validation; regression, redundancy analysis and predictions for new rows"],
];

/** The modules of each analysis (its Analyze key); not listed: the Core, always on. */
const OF: Record<string, string[]> = {
  B38: ["life"], B19: ["life"], B18: ["life"], B18r: ["life"], B34c: ["life"], B14: ["life", "eng"],
  B27: ["eng"], B29: ["eng"], B28: ["eng"], B30: ["eng"], B31: ["eng"], B24: ["eng"], B48: ["eng"], B25: ["eng"], B36: ["eng"], B14s: ["eng"], B26: ["eng"],
  B35c: ["quality"], B35d: ["quality"], newDesign: ["quality"], K6: ["quality"], K5: ["chem"], K7: ["astro"],
  B59: ["ml"],  // 0.6.1
  B60: ["ml"], B60r: ["ml"], B60p: ["ml"],  // 0.6.2
};
/** The modules of each analysis kind (as saved in projects). */
const KIND_OF: Record<string, string[]> = {
  ic50: ["life"], survival: ["life"], roc: ["life"], blandaltman: ["life"], agreement: ["life"], auc: ["life", "eng"],
  tensile: ["eng"], weibull: ["eng"], arrhenius: ["eng"], sn: ["eng"], thermal: ["eng"], peaks: ["eng"], signal: ["eng"], smooth: ["eng"], surface: ["eng"],
  control: ["quality"], process: ["quality"], doe: ["quality"], calibration: ["chem"], lightcurve: ["astro"],
  mlclass: ["ml"],  // 0.6.1
  mlreg: ["ml"], rda: ["ml"], predict: ["ml"],  // 0.6.2
};
/** The samples of each module (by template id); the others are Core samples. */
const SAMPLES: Record<string, string[]> = {
  dose: ["life"], trial: ["life"], agreement: ["life"], diagnostic: ["life"],
  modulus: ["eng"], arrhenius: ["eng"], hardness: ["eng"], fatigue: ["eng"], weibull: ["eng"], corrosion: ["eng"], spectrum: ["eng"], dsc: ["eng"], tga: ["eng"], hardmap: ["eng"],
  peaks3d: ["eng"], wafer: ["eng"], model3d: ["eng"], toolpath: ["eng"], yield3d: ["eng"], comp3d: ["eng"], fit3d: ["eng"], spectra3d: ["eng"],
};

const off = () => opts().modulesOff ?? [];
/** Is this module switched on? */
export const moduleOn = (m: string) => !off().includes(m);
/** Is this analysis (Analyze key) or command shown? It is while any of its modules is on. */
export const shown = (key: string) => !OF[key] || OF[key].some(moduleOn);
/** The modules a sample belongs to (none: the Core). */
export const sampleModules = (id: string) => SAMPLES[id] ?? [];
export const sampleShown = (id: string) => !SAMPLES[id] || SAMPLES[id].some(moduleOn);
/** The names of the modules an analysis belongs to, for messages. */
export const moduleNames = (key: string) => (OF[key] ?? []).map(m => MODULES.find(x => x[0] === m)?.[1] ?? m);

/** Saves which modules are off (and that the user has chosen). */
export const setModulesOff = (list: string[]) => {
  const o = { ...opts(), modulesOff: list, modulesAsked: true };
  setOpts(o); invoke("set_options", { opts: o }).catch(() => {});
};

/** A project that uses analyses of a module that is off: they keep working; say how to show their commands again. */
export const checkProjectModules = (kinds: string[]) => {
  const hidden = kinds.filter(k => KIND_OF[k] && !KIND_OF[k].some(moduleOn));
  const names = [...new Set(hidden.flatMap(k => KIND_OF[k]))].map(m => MODULES.find(x => x[0] === m)?.[1] ?? m);
  if (names.length) toast(`This project uses ${names.join(" and ")}, switched off in File › Options › Modules. Its analyses work as usual; switch the module on there to add new ones.`);
};

/** The first start: "What do you work on?", every module ticked; Skip keeps them all. */
export const askModules = () => { setModulesOff(opts().modulesOff ?? []); pickModules(true); };
/** 0.4.55 (K2): the module picker (Modules tab › Modules, View › Modules), ticked as they are now. */
export const pickModules = (first = false) => openDialog(() => {
  const [offList, setOffList] = createSignal<string[]>(first ? [] : off());
  return (
    <Dialog title={first ? "What do you work on?" : "Modules"} help="modules" okText="Done" ok={() => setModulesOff(offList())} cancel={first ? "Skip" : "Cancel"}>
      <p>{first ? "Datum Plot has tools for several fields. All are on; untick the ones you do not need to keep the ribbon short." : "Tick the fields you work in; their tools show on the Modules tab."} You can change this any time on the Modules tab or in File › Options › Modules.</p>
      <p class="muted small">Core (always on): tables, statistics, comparing groups, regression and curve fits, graphs, layouts, exports, the AI Link.</p>
      <For each={MODULES}>{([id, name, what]) => <div class="modpick"><Check label={name} value={!offList().includes(id)} set={v => setOffList(v ? offList().filter(x => x !== id) : [...offList(), id])} /><p class="muted small">{what}</p></div>}</For>
    </Dialog>
  );
});
