// Calls into the Rust shell and the shapes it returns.
declare global {
  interface Window { __TAURI__?: { core: { invoke: (cmd: string, args?: object) => Promise<any> }; event: { listen: (e: string, f: (x: { payload: any }) => void) => Promise<() => void> } } }
}

export const invoke = <T = any>(cmd: string, args?: object): Promise<T> =>
  window.__TAURI__ ? window.__TAURI__.core.invoke(cmd, args) : Promise.reject("Datum Plot must run inside its desktop window.");
export const listen = (e: string, f: (p: any) => void) => window.__TAURI__?.event.listen(e, x => f(x.payload));

export type Entry = "rep" | "msn" | "mesn";
export interface DataSet { title: string; entry: Entry; reps: number; role?: string; units?: string; comment?: string; formula?: string; /** 0.5.1 (D68): its lasting number in the table. */ uid?: number }
export interface Table {
  id: number; name: string; kind: string; xTitle: string; xUnits: string; yTitle: string; yUnits: string; rows: number; rowTitles: string[];
  sets: DataSet[]; cols: (number | null)[][]; excluded: [number, number][]; style: Record<string, string>; notes: string;
  /** 0.3.11: the X column holds dates ("date", "datetime"; days since 1970) and how they are shown. */ xFormat?: string; xDisplay?: string;
}
export interface Axis { /** 0.4.40: "" automatic, plain, sci, frac, pct or thou; 0.6.10 (#124): pi, eng. */ format?: string; /** 0.6.10 (#124): labels divided by ("" none, "pi" or a number), shown in the title; decimal places (null = automatic). */ factor?: string; factorInTitle?: boolean; decimals?: number | null; /** 0.4.40: high to low. */ reverse?: boolean; title: string; scale: "lin" | "log"; auto: boolean; min: number | null; max: number | null; step: number | null; minor: boolean; /** 0.4.59: minor ticks between majors, or every step (null = automatic). */ minorCount?: number | null; minorStep?: number | null; grid: boolean; breakFrom?: number | null; /** 0.3.20: share of the axis below / before the break, and ticks beyond it. */ breakRatio?: number | null; breakStep?: number | null; breakTo?: number | null; /** Date X axes: auto, daymonth, monthyear, iso, week. */ dates?: string; /** Date X axes: d1, w1, w2, m1, m3, y1 or "" (0.3.12). */ dateStep?: string }
export interface SetStyle { show: boolean; color: string; symbol: string; size: number; filled: boolean; line: boolean | null; width: number; right?: boolean; /** 0.5.16 (D51): a third or fourth Y axis (0 none). */ axis?: number; /** 0.5.19 (#108): the symbols' face colour ("" = the symbol's colour). */ face?: string; /** Bars, boxes, violins: fill and border colours (0.3.15). */ fill?: string; edge?: string; /** 0.3.21: symbol border; fill strength 0–1. */ markerEdge?: string; alpha?: number | null; /** 0.4.2 (#42, #43): symbols' own fill switch; strengths of the bar border, symbol fill and symbol border; error-bar colour. */ markerFilled?: boolean | null; edgeAlpha?: number | null; markerAlpha?: number | null; markerEdgeAlpha?: number | null; errColor?: string; /** 0.4.17 (#59): a fill pattern and its colour. */ pattern?: string; patternColor?: string; /** 0.4.18 (#63): its strength and line thickness. */ patternAlpha?: number | null; patternWidth?: number | null; /** 0.6.27 (#141): "" solid, dashed, dotted, dashdot. */ dash?: string; /** 0.6.43 (#155): a surface's own colour map ("" one colour). */ cmap?: string }
/** 0.4.81 (#96): one legend entry, known by the text the graph gives it: shown or not, its own text ("" = as drawn). */
export interface LegendEntry { key: string; text: string; show: boolean; /** 0.4.83: 0 the main legend, 1, 2 … the others. */ group?: number }
/** 0.4.83 (#96): another legend's title, place, columns and frame. */
export interface LegendBox { title: string; loc: string; x?: number; y?: number; cols?: number; frame?: boolean; frameWidth?: number; frameColor?: string; round?: boolean; fill?: string; fillAlpha?: number }
/** The legend: shown, place (best, corners, outside, custom), column graphs' groups, with one data set; 0.4.81 (#96): title,
 * columns, frame (width, colour, rounded, background and its opacity), the Custom place (% of the plot from its top left), entries. */
export interface Legend { show: boolean; loc: string; groups?: boolean; single?: boolean; title?: string; cols?: number; frame?: boolean; frameWidth?: number; frameColor?: string; round?: boolean; fill?: string; fillAlpha?: number; x?: number; y?: number; entries?: LegendEntry[]; custom?: CustomEntry[]; more?: LegendBox[] }
/** 0.4.82 (#96): a legend entry you build (its place in the order: key "custom:<id>"). */
export interface CustomEntry { id: string; kind: "line" | "symbol" | "linesymbol" | "box" | "text"; text: string; color: string; line: string; width: number; symbol: string; size: number; filled: boolean; edge: string; pattern: string; /** 0.6.3 (#108): a filled symbol's own inside colour ("" = the colour). */ face?: string }
/** 0.6.12 (D76, #123): a matrix graph's own look (Format Graph › Plot). */
export interface PlotLook { color?: string; alpha?: number | null; edge?: string; edgeWidth?: number | null; stride?: number | null; contour?: string; labels?: boolean; values?: boolean; barWidth?: number | null; lineWidth?: number | null; /** 0.6.13 (D78). */ symbol?: string; size?: number | null; points?: string; drops?: boolean; /** 0.6.19 (#132): Taylor. */ ticks?: string; stats?: string;
  /** 0.6.22 (#135): clustered heat map, correlation plot, wind rose, Taylor, 2D density. */ scale?: string; cluster?: string; linkage?: string; distance?: string; dendro?: number | null; rowLabels?: string;
  method?: string; shape?: string; upper?: string; lower?: string; signif?: number | null; decimals?: number | null; sectors?: number | null; bins?: string; classes?: number | null; radial?: string; rmax?: number | null; calm?: number | null; normalize?: boolean; arcs?: string; fillLow?: boolean;
  /** 0.6.23 (#135): Venn, estimation plot, 3D ribbons and walls, parametric surface. */ regions?: string; names?: string; proportional?: string; effect?: string; level?: number | null; gap?: number | null; fill?: string; aspect?: string;
  /** 0.6.24 (#138): column graphs. */ spread?: string; spreadWidth?: number | null; inner?: string; notch?: boolean; meanMark?: boolean; lines?: string;
  /** 0.6.25 (#139): grouped graphs. */ totals?: boolean; reverseStack?: boolean; swap?: boolean; textColor?: string; start?: number | null; clockwise?: boolean; gridShape?: string; radialLabels?: string; colorBy?: string;
  /** 0.6.26 (#140): parts of a whole. */ sliceColors?: string[]; pull?: number[]; label?: string; labelPlace?: string; minPct?: number | null; anticlockwise?: boolean; hole?: number | null; centerText?: string; other?: number | null;
  /** 0.6.27 (#141): XY graphs, waterfalls, polar. */ fillUnder?: boolean; every?: number | null; errWidth?: number | null; angleUnits?: string; labelAngle?: number | null;
  /** 0.6.28 (#142): contour levels, scatter matrix, bubbles, vector fields. */ levelsList?: string; negDash?: boolean; diag?: string; fixedR?: boolean; fit?: boolean; minSize?: number | null; sizeBy?: string; key?: string; arrowScale?: number | null; head?: number | null; pivot?: string; unit?: boolean; refArrow?: number | null;
  /** 0.6.30 (#138): column graphs. */ sameSymbol?: boolean; meanWidth?: number | null; meanLength?: number | null; meanColor?: string; labelSize?: number | null; boxWidth?: number | null; outlierSymbol?: string; outlierSize?: number | null; outlierColor?: string; medianColor?: string; medianWidth?: number | null; capWidth?: number | null;
  /** 0.6.31 (#138): violins, before–after, raincloud, ridgeline, densities. */ split?: boolean; violinScale?: string; noMeans?: boolean; side?: string; boxColor?: string; rug?: boolean; hist?: boolean;
  /** 0.6.32 (#139, #140): grouped graphs and pies. */ lineOffset?: number | null; labelMin?: number | null; markers?: string; markerSize?: number | null; band?: string; depth?: number | null; rings?: boolean;
  /** 0.6.33 (#141): XY, waterfall, polar, survival. */ between?: number[]; betweenColor?: string; betweenAlpha?: number | null; shiftX?: number | null; scaleBar?: number | null; radiusTitle?: string; censorSymbol?: string; censorSize?: number | null; yScale?: string; medianLines?: boolean;
  /** 0.6.34 (#142): ternary, 3D scatter and line, margins. */ gridStep?: number | null; join?: boolean; dropLevel?: number | null; walls?: boolean; ends?: boolean; arrows?: boolean; marginSize?: number | null; marginBins?: number | null; marginColor?: string;
  /** 0.6.35 (#142): matrices. */ smooth?: number | null; labelEvery?: number | null; colorLog?: boolean; centerValue?: number | null; zScale?: number | null; zoom?: number | null; wallColor?: string; surfaceContours?: boolean; lightAzim?: number | null; lightElev?: number | null }
/** 0.6.15 (D77): a data set of another XY table on a graph (by its lasting number), with its look. */
export interface Extra { table: number; uid: number; style: SetStyle }
export interface GraphSettings { /** 0.6.12 (D76). */ plot?: PlotLook; /** 0.6.15 (D77). */ extra?: Extra[];
  error: string; errorDir: string; /** 0.4.24 (#66): box plots' whiskers ("" min to max). */ whiskers?: string; /** 0.4.39 (#72): grouped graphs by row ("") or by data set ("sets"). */ arrange?: string; /** 0.4.43: survival: number at risk. */ atRisk?: boolean; /** 0.4.42: grouped: each subject joined across rows. */ joinReps?: boolean; /** 0.4.42: XY: the error as a band. */ errorBand?: boolean; /** 0.4.41: sideways. */ horizontal?: boolean; /** 0.4.41: "" none, mean, n, meann. */ barLabels?: string; /** 0.5.9: rows of the table under a column graph (n,mean,sd,sem,median,ci). */ underTable?: string; /** 0.5.15: density bandwidth × Scott's; scatter margins ("" histogram, box, kde); ridgeline overlap 0–1. */ bw?: number | null; margin?: string; overlap?: number | null; /** 0.5.17: a surface over its contour map. */ contourBelow?: boolean; /** 0.5.21 (#110): the Z axis of 3D graphs. */ z?: Axis; /** 0.5.22 (#113): the colour bar's range and its ends. */ cbarMin?: number | null; cbarMax?: number | null; cbarOver?: string; cbarUnder?: string; cbarOverColor?: string; cbarUnderColor?: string; cbarEnds?: string; /** 0.6.22 (#135): the colour bar's number format and decimals. */ cbarFormat?: string; cbarDecimals?: number | null; /** 0.4.40: bars' width, % of normal. */ barWidth?: number | null; /** 0.4.40: grouped graphs' gap between groups, %. */ groupGap?: number | null; points: string; line: boolean; cap: number; width: number; height: number; font: string; fontSize: number; boldTitles: boolean;
  style: string; title: string; showTitle: boolean; legend: Legend; x: Axis; y: Axis; sets: SetStyle[]; overlays: number[]; /** 0.4.7 (#51): this graph's own brackets per analysis id (empty = as the analysis). */ bracketOpts?: Record<string, { brackets?: string; ptext?: string }>; /** 0.4.9 (#46): a style's look for every data set (empty = the usual). */ setLook?: SetLook; /** 0.4.13 (#55): X labels' angle ("" automatic) and text sizes (0 = from the font size). */ xAngle?: string; /** 0.4.14 (#56): the title is the graph's name; a subtitle. */ titleFromName?: boolean; subtitle?: string; /** 0.4.16 (#60): grouped graphs: the rows' own order, and hidden rows. */ rowOrder?: number[]; rowHide?: number[]; titleSize?: number; axisTitleSize?: number; tickSize?: number; legendSize?: number; /** 0.6.29 (#144): stars, ns, P values and letters, pt (0 = automatic). */ sigSize?: number; /** 0.4.59: axis line width and tick length and width in pt (0 = automatic). */ axisWidth?: number; tickLength?: number; tickWidth?: number; minorLength?: number; minorWidth?: number; /** 0.4.60: the colour map reversed; the colour bar's place ("" automatic, left, right, top, bottom, none), length %, thickness mm and title. */ cmapReverse?: boolean; cbarLoc?: string; cbarLength?: number; cbarWidth?: number; cbarTitle?: string; /** 0.4.72 (#79, #80) */ cbarPad?: number; cbarTickLength?: number; cbarTickWidth?: number; cbarTickDir?: string; cbarLineWidth?: number; /** 0.4.77 (#80): "" as the place suits, horizontal or vertical. */ cbarOrient?: string; /** 0.4.73 (#81, #83) */ gridWidth?: number; gridColor?: string; gridAlpha?: number; minorGridWidth?: number; sides?: Partial<Record<"top" | "right" | "bottom" | "left", { line?: string; ticks?: string; dir?: string }>>; /** 0.4.74 (#84): the look settings you changed yourself; a style leaves them alone unless it wins. */ mine?: string[]; styleWins?: boolean; /** 0.4.61: heavy layers as pixels in vector exports; a .mplstyle file (text) that wins over every other setting, and its name. */ rasterize?: boolean; mplstyle?: string; mplstyleName?: string;
  /** Column tables: scatter, bars, box, violin, paired or mean. */ column: string; /** Colour scheme name or "#hex, #hex…". */ palette: string; /** The right Y axis. */ y2: Axis; /** Annotations. */ notes: Note[]; /** 0.3.15: the order of the data sets along the graph. */ order?: number[]; /** 0.6.21 (#137): each role's variable (uid; 0 next, -1 row titles, -2 none). */ roles?: number[];
  /** XY: polar axes. Matrix: contour levels and the 3D view. */ polar?: boolean; levels?: number; elev?: number; azim?: number; /** 3D (D46): flat colours, shadows on the floor and walls. */ flat?: boolean; shadows?: boolean; /** Waterfall: lift between curves (0 = automatic). */ offset?: number;
}
/** An annotation in data coordinates: text at (x, y); an arrow from (x, y) to (x2, y2); a line; a box with those corners. */
export interface Note { /** 0.6.17 (#129): drawn under the data. */ under?: boolean; kind: string; x: number; y: number; x2: number; y2: number; text: string; color: string; size: number; bold: boolean; /** 0.6.5 (#115): line width in pt (0 = 1) and style ("" = the kind's own). */ width?: number; style?: string }
export interface Graph { id: number; table: number; name: string; settings: GraphSettings }
export interface Analysis { id: number; table: number; name: string; kind: string; sets: number[]; options: Record<string, any> }
/** An analysis's results from Python (py/datum/analysis.py). */
export interface ResultTable { title: string; columns: string[]; rows: string[][]; /** 0.6.41 (DP-011): each cell's full-precision number, or null */ values?: (number | null)[][] }
export interface Result {
  title: string; answer: string; tabs: { name: string; tables: ResultTable[] }[]; checks: [boolean | null, string][]; methods: string; legend: string; code: string;
  plots: { title: string; svg: string }[]; curves: unknown[]; cells: [number, number][];
  /** [set, set, P] over column graphs. */ brackets?: [number, number, number][];
  /** A new data table the result can become (transforms, histograms, smoothing). */ table?: Partial<Table>;
  /** 0.4.68 (A28): several (Reshape › Split). */ tables?: Partial<Table>[];
  /** Settings for that table's graph (a volcano plot draws points only). */ graph?: Partial<GraphSettings>;
}
export interface Info { title: string; experiment: string; researcher: string; organisation: string; date: string; notes: string }
/** A page layout: items placed in millimetres from the page's top-left. */
export interface LayoutItem { kind: string; graph: number; x: number; y: number; w: number; h: number; text: string; size: number; bold: boolean; inset?: boolean; hideX?: boolean; /** 0.4.81 (#96): an inset without its white card. */ noCard?: boolean; /** 0.5.23 (#109): a text's rotation (degrees) and font ("": the page's). */ angle?: number; font?: string }
export interface Layout { id: number; name: string; width: number; height: number; letters: string; letterSize: number; font: string; fontSize: number; align?: boolean; items: LayoutItem[]; /** 0.6.6 (#118): the layout's font for every graph on it. */ oneFont?: boolean; /** 0.6.17 (#118): its font size for every graph. */ oneSize?: boolean }
export interface Project { format: number; name: string; info: Info; tables: Table[]; graphs: Graph[]; analyses: Analysis[]; layouts: Layout[]; nextId: number; ui: any }
export interface Out { project: Project; path: string | null; dirty: boolean; undo: boolean; redo: boolean; /** 0.4.54: the next changes Undo and Redo take back. */ undo_steps?: string[]; redo_steps?: string[]; rev: number; /** 0.3.18: the program whose embedded graph this window edits. */ embedded?: string | null }
/** A graph drawn by the Python engine: SVG and where things are, in points from the top-left. */
/** One plot panel: its box (points from the top-left) and limits. */
export interface Part { plot: [number, number, number, number]; xlim: [number, number]; ylim: [number, number]; xlog: boolean; ylog: boolean }
export interface Render {
  svg: string; w: number; h: number; /** 0.4.81 (#96): the legend's entries as drawn (before your order and texts). */ entries?: string[]; /** 0.5.1 (D68): their texts as drawn (entries are lasting keys: set:<uid> for a data set). */ entryLabels?: string[]; /** 0.4.83: each legend's box, the plot box its Custom place is measured in, and which legend. */ legends?: { box: [number, number, number, number]; ref: [number, number, number, number]; group: number }[]; plot: [number, number, number, number]; all: [number, number, number, number]; legend: [number, number, number, number] | null;
  xlim: [number, number]; ylim: [number, number]; xlog: boolean; ylog: boolean; /** 0.4.80 (#93): a broken axis' parts (box and limits) and the box around them. */ parts?: Part[]; span?: [number, number, number, number]; /** Each data set's colour as drawn. */ colors?: string[]; points: ([number, number, number, number, number, number, number?] | null)[];
  /** 0.4.19 (#65): each value drawn as its own point: [set, x, y, row, column] (column null when unknown). */ dots?: [number, number, number, number | null, number | null][];
  /** 0.4.64 (B47): a baseline's anchor points: [analysis id, set, x, y]. */ handles?: [number, number, number, number][];
  /** 0.5.22 (#104): a matrix map's grid, to read Z at the cursor (nearest cell on heat maps), and whether the graph is 3D (no X, Y readout). */ zgrid?: { x: number[]; y: number[]; z: (number | null)[][]; nearest: boolean }; is3d?: boolean;
  /** 0.5.16 (D51): a page's XY panels for linked cursors: plot box (fractions of the page, from the top left), X range, data sets' means. */ cursors?: Cursor[];
}
export interface Cursor { box: [number, number, number, number]; xlim: [number, number]; log: boolean; sets: { name: string; color: string; x: number[]; y: number[] }[] }
/** 0.4.9 (#46): a style's look for all data sets: used where a data set has no value of its own. */
export type SetLook = { errColor?: string; alpha?: number | null; edgeAlpha?: number | null; markerAlpha?: number | null; markerEdgeAlpha?: number | null; markerFilled?: boolean | null };
export const LOOK_SET_KEYS = ["errColor", "alpha", "edgeAlpha", "markerAlpha", "markerEdgeAlpha", "markerFilled"] as const;
export interface Options {
  theme: string; autosave: number; beta: boolean; openLast: boolean; decimals: number; reps: number; entry: string; error: string; width: number; height: number;
  font: string; fontSize: number; style: string; dpi: number; paper: string; landscape: boolean; company: string; logo: string;
  /** Graph styles the user saved: name → settings. */ styles: Record<string, Partial<GraphSettings>>;
  /** My Analyses: console code the user saved (name → code); kept with the app, never in projects. */ snippets?: Record<string, string>;
  /** How dates are written: "dmy" day first, "mdy" month first ("" = from the system's language). */ dateOrder?: string;
  /** 0.4.9 (#46): the style every new graph starts with (its name, and its settings). */ newStyle?: string; newLook?: Record<string, unknown>;
  /** 0.4.44: the AI Link was on. */ aiLink?: boolean;
  /** 0.4.48 (K1): the modules switched off (none: all on), and whether the user has chosen at the first start. */ modulesOff?: string[]; modulesAsked?: boolean;
  /** 0.4.57 (B45): curve-fit equations saved as My functions. */ fitFuncs?: { name: string; equation: string }[]; /** 0.5.18 (D70): saved colours and the last colours used, for every project. */ colours?: string[]; recentColours?: string[];
  /** 0.6.0 (J18): the window's language ("" or en: English), statistical terms and the graphs' own text in it too, and whether the first start asked. */ lang?: string; langTerms?: boolean; langGraphs?: boolean; langAsked?: boolean;
  /** 0.6.6 (#118): the font of new layouts (letters, texts, and graphs when Same font for all graphs). */ layoutFont?: string; /** 0.6.17 (#118). */ layoutFontSize?: number;
}

/** Spreadsheet-style column letters: A, B, … Z, AA. */
export const letter = (k: number): string => (k < 26 ? String.fromCharCode(65 + k) : letter(Math.floor(k / 26) - 1) + letter(k % 26));
/** Grid columns of each data set: [first column, width]. */
export const spans = (t: Table) => { let c = 1; return t.sets.map(s => { const w = s.entry === "rep" ? Math.max(1, s.reps) : 3; const v: [number, number] = [c, w]; c += w; return v; }); };
/** A data set with no values yet (left out of graphs and analyses). */
export const isEmpty = (t: Table, k: number) => { const [c0, w] = spans(t)[k] ?? [0, 0]; return t.cols.slice(c0, c0 + w).every(c => !c || c.every(v => v === null)); };
export const width = (t: Table) => 1 + t.sets.reduce((a, s) => a + (s.entry === "rep" ? Math.max(1, s.reps) : 3), 0);
/** A number for a table cell: as typed (up to 10 significant digits) or with fixed decimals. */
export const num = (v: number | null | undefined, decimals = -1) => v === null || v === undefined ? "" : decimals >= 0 ? v.toFixed(decimals) : String(+v.toPrecision(10));

/** Days since 1970-01-01 (local) and ISO dates, for the fill handle's date series. */
export const dayDate = (d: number) => { const x = new Date(1970, 0, 1); x.setDate(x.getDate() + Math.floor(d)); return x; };
export const dateDay = (x: Date) => Math.round((Date.UTC(x.getFullYear(), x.getMonth(), x.getDate()) - Date.UTC(1970, 0, 1)) / 864e5);
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** A date value (days since 1970, the fraction the time of day) as text: "" 5 Nov 2026, dmy 05-Nov-26, iso 2026-11-05,
 *  num 05/11/2026 (or 11/05/2026 month first), my Nov 2026; with the time when `time`. Display only: the value stays a number. */
export const dateText = (v: number | null | undefined, display = "", time = false, monthFirst = false) => {
  if (v === null || v === undefined || !isFinite(v)) return "";
  const x = new Date(Date.UTC(1970, 0, 1) + Math.round(v * 864e5));
  const d = x.getUTCDate(), m = x.getUTCMonth(), y = x.getUTCFullYear(), p2 = (n: number) => String(n).padStart(2, "0");
  const day = display === "dmy" ? `${p2(d)}-${MON[m]}-${p2(y % 100)}` : display === "iso" ? `${y}-${p2(m + 1)}-${p2(d)}` : display === "num" ? (monthFirst ? `${p2(m + 1)}/${p2(d)}/${y}` : `${p2(d)}/${p2(m + 1)}/${y}`) : display === "my" ? `${MON[m]} ${y}` : `${d} ${MON[m]} ${y}`;
  return time ? `${day} ${p2(x.getUTCHours())}:${p2(x.getUTCMinutes())}` : day;
};
export const iso = (d: number) => { const x = dayDate(d); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`; };

/** Every grid column of a table as [index, label] ("0" is X where there is one): Exclude Rows, Reshape (0.4.69). */
export const gridColumns = (t: Table): [string, string][] => [...(t.kind === "column" || t.kind === "multi" ? [] : [["0", `X: ${t.xTitle || "X"}`] as [string, string]]),
  ...t.sets.flatMap((s, k) => Array.from({ length: spans(t)[k][1] }, (_, j) => [String(spans(t)[k][0] + j), `${letter(k)}: ${s.title || `Data set ${letter(k)}`}${spans(t)[k][1] > 1 ? ` · ${s.entry === "rep" ? `Y${j + 1}` : ["Mean", "SD/SEM", "N"][j]}` : ""}`] as [string, string]))];

/** The graph settings a style carries (Graph › Styles); 0.4.74 (#84): the ones you change yourself are kept in `mine`. */
export const LOOK_KEYS: (keyof GraphSettings)[] = ["font", "fontSize", "width", "height", "style", "boldTitles", "palette", "cap", "error", "column", "axisWidth", "tickLength", "tickWidth", "minorLength", "minorWidth", "cbarTickLength", "cbarTickWidth", "cbarTickDir", "cbarLineWidth", "gridWidth", "gridColor", "gridAlpha", "minorGridWidth", "sides", "mplstyle", "mplstyleName"];
/** 0.4.74 (#84): what `mine` records: the look settings, and each axis' minor ticks and gridlines. */
export const MINE_KEYS = [...LOOK_KEYS.filter(k => k !== "mplstyle" && k !== "mplstyleName"), "titleSize", "axisTitleSize", "tickSize", "legendSize", "sigSize", "x.minor", "x.grid", "y.minor", "y.grid"] as string[];
const lookValue = (s: GraphSettings, k: string) => k.includes(".") ? (s as any)[k[0]]?.[k.slice(2)] : (s as any)[k];
/** The look settings that differ between two versions of a graph's settings. */
export const lookChanges = (a: GraphSettings, b: GraphSettings) => [...MINE_KEYS.filter(k => JSON.stringify(lookValue(a, k) ?? null) !== JSON.stringify(lookValue(b, k) ?? null)), ...setChanges(a, b)];
/** 0.4.78 (#91): a data set's colours, symbol size and line width you set yourself, as "sets.<n>.<key>" (a style file leaves them alone). */
const SET_OWN: [keyof SetStyle, unknown][] = [["color", ""], ["fill", ""], ["edge", ""], ["size", 6], ["width", 1]];
const setChanges = (a: GraphSettings, b: GraphSettings) => Array.from({ length: Math.max(a.sets?.length ?? 0, b.sets?.length ?? 0) }, (_, i) =>
  SET_OWN.filter(([k, d]) => (a.sets?.[i]?.[k] ?? d) !== (b.sets?.[i]?.[k] ?? d)).map(([k]) => `sets.${i}.${k}`)).flat();
