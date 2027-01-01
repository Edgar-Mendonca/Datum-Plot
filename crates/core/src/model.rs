//! The project file: data tables, graphs and the Info sheet. Saved as JSON in `.dplot` files.
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub const FORMAT: u32 = 1;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Project {
    pub format: u32,
    pub name: String,
    pub info: Info,
    pub tables: Vec<Table>,
    pub graphs: Vec<Graph>,
    /// Analyses (results): settings only; Python computes the results when they are shown.
    pub analyses: Vec<Analysis>,
    /// Page layouts: graphs, text and panel letters on a page of a given size.
    pub layouts: Vec<Layout>,
    pub next_id: u32,
    /// Window settings saved with the file (page setup, open item…).
    pub ui: serde_json::Value,
}

impl Default for Project {
    fn default() -> Self {
        Self { format: FORMAT, name: "Project1".into(), info: Info::default(), tables: vec![], graphs: vec![], analyses: vec![], layouts: vec![], next_id: 1, ui: serde_json::json!({}) }
    }
}

/// The Info sheet: what the experiment is, for the reader and for page headers.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Info {
    pub title: String,
    pub experiment: String,
    pub researcher: String,
    pub organisation: String,
    pub date: String,
    pub notes: String,
}

/// How a data set's values are entered: replicates, or a mean with SD or SEM and N.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, Default)]
pub enum Entry {
    #[default]
    #[serde(rename = "rep")]
    Replicates,
    #[serde(rename = "msn")]
    MeanSdN,
    #[serde(rename = "mesn")]
    MeanSemN,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct DataSet {
    pub title: String,
    pub entry: Entry,
    /// Replicate sub-columns (Replicates only; the other entries always have 3).
    pub reps: usize,
    /// Worksheet columns: "x", "" (Y), "yerr" (the error of the Y column before it) or "skip".
    pub role: String,
    pub units: String,
    pub comment: String,
    /// A column formula (A11), worked out by Python; its values are kept in the column.
    pub formula: String,
    /// 0.5.1 (D68): a number that stays with the data set when it is renamed or moved (unique in its table; given
    /// when the table is checked), so graph settings such as its legend entry follow it.
    pub uid: u32,
}

impl Default for DataSet {
    fn default() -> Self {
        Self { title: String::new(), entry: Entry::Replicates, reps: 3, role: String::new(), units: String::new(), comment: String::new(), formula: String::new(), uid: 0 }
    }
}

impl DataSet {
    pub fn width(&self) -> usize {
        if self.entry == Entry::Replicates { self.reps.clamp(1, 50) } else { 3 }
    }
}

/// A data table: an X column, then each data set's sub-columns. `cols` is that flat list
/// (column 0 is X); every column has `rows` cells. `kind` is "xy", "column" (one group per data
/// set, values down the rows) "grouped" (rows are one factor, named by the row titles, data sets
/// the other, replicates side by side) "contingency" (counts: rows × outcomes, one value per cell), "multi" (many variables: one row per sample), "survival" (time in X, 1 = event or 0 = censored in the subject's group), "nested" (sub-columns are subgroups, replicates down the rows), "sheet" (a worksheet: free columns with roles), "matrix" (Z on an X–Y grid: X down the rows, Y values as the data sets' titles) or "parts"
/// (parts of a whole: parts in the rows, one whole per data set);
/// only XY, survival and matrix tables use the X column (the others keep it hidden).
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Table {
    pub id: u32,
    pub name: String,
    pub kind: String,
    pub x_title: String,
    pub x_units: String,
    pub y_title: String,
    pub y_units: String,
    pub rows: usize,
    pub row_titles: Vec<String>,
    pub sets: Vec<DataSet>,
    pub cols: Vec<Vec<Option<f64>>>,
    /// Cells left out of graphs and analyses, as [row, column].
    pub excluded: Vec<[usize; 2]>,
    /// Text formatting of cells ("row:col" → style string, as in Datum Plan's fmt.ts).
    pub style: BTreeMap<String, String>,
    pub notes: String,
    /// The X column holds dates (0.3.11): "" numbers, "date" or "datetime". Values stay numbers: days since
    /// 1970-01-01 (matplotlib's epoch, Datum Plan's day number), the fraction being the time of day.
    pub x_format: String,
    /// How the table shows those dates: "" (5 Nov 2026), "dmy" (05-Nov-26), "iso" (2026-11-05), "num" (05/11/2026 or 11/05/2026), "my" (Nov 2026).
    pub x_display: String,
}

// By hand: comparing a million empty row titles one String at a time took most of an edit's time.
impl PartialEq for Table {
    fn eq(&self, o: &Self) -> bool {
        // Listing every field: a new one fails to compile here until it is compared.
        let Table { id, name, kind, x_title, x_units, y_title, y_units, rows, row_titles, sets, cols, excluded, style, notes, x_format, x_display } = self;
        let titles = row_titles.len() == o.row_titles.len() && row_titles.iter().zip(&o.row_titles).all(|(a, b)| a.len() == b.len() && (a.is_empty() || a == b));
        (*id, name, kind, x_title, x_units, y_title, y_units, *rows) == (o.id, &o.name, &o.kind, &o.x_title, &o.x_units, &o.y_title, &o.y_units, o.rows)
            && titles && *sets == o.sets && *cols == o.cols && *excluded == o.excluded && *style == o.style && *notes == o.notes && *x_format == o.x_format && *x_display == o.x_display
    }
}

impl Default for Table {
    fn default() -> Self {
        Self {
            id: 0, name: "Data 1".into(), kind: "xy".into(), x_title: "X".into(), x_units: String::new(), y_title: "Y".into(), y_units: String::new(), rows: 20,
            row_titles: vec![], sets: vec![DataSet { title: "Data set A".into(), ..Default::default() }], cols: vec![], excluded: vec![], style: BTreeMap::new(), notes: String::new(),
            x_format: String::new(), x_display: String::new(),
        }
    }
}

impl Table {
    /// An empty column table (groups A, B, C, one value per row).
    pub fn column(groups: usize) -> Self {
        let sets = (0..groups).map(|k| DataSet { title: format!("Group {}", crate::doc::set_letter(k)), entry: Entry::Replicates, reps: 1, ..Default::default() }).collect();
        let mut t = Table { kind: "column".into(), x_title: String::new(), y_title: "Value".into(), sets, ..Default::default() };
        t.normalize();
        t
    }
    /// An empty grouped table: `rows` rows (named in the row titles), `groups` data sets of 3 replicates.
    pub fn grouped(rows: usize, groups: usize) -> Self {
        let sets = (0..groups).map(|k| DataSet { title: format!("Data set {}", crate::doc::set_letter(k)), entry: Entry::Replicates, reps: 3, ..Default::default() }).collect();
        let mut t = Table { kind: "grouped".into(), x_title: String::new(), y_title: "Value".into(), sets, rows: rows.max(1), ..Default::default() };
        t.normalize();
        for (r, title) in t.row_titles.iter_mut().enumerate().take(rows) {
            *title = format!("Row {}", r + 1);
        }
        t
    }
    /// An empty contingency table: `rows` × `groups` counts (one value per cell), rows named in the row titles.
    pub fn contingency(rows: usize, groups: usize) -> Self {
        let mut t = Table::grouped(rows, groups);
        t.kind = "contingency".into();
        t.y_title = "Count".into();
        for (k, s) in t.sets.iter_mut().enumerate() {
            s.reps = 1;
            s.title = format!("Outcome {}", crate::doc::set_letter(k));
        }
        t.normalize();
        t
    }
    /// An empty parts-of-whole table: the parts in the rows (row titles), one whole per data set.
    pub fn parts(rows: usize, groups: usize) -> Self {
        let mut t = Table::contingency(rows, groups);
        t.kind = "parts".into();
        t.y_title = "Value".into();
        for (k, s) in t.sets.iter_mut().enumerate() {
            s.title = format!("Whole {}", crate::doc::set_letter(k));
        }
        for (r, n) in t.row_titles.iter_mut().enumerate() {
            *n = format!("Part {}", r + 1);
        }
        t
    }
    /// An empty table of many variables: one row per sample (named in the row titles), one data set
    /// per variable with one value per cell. Graphs put the first variable on X.
    pub fn multi(vars: usize, rows: usize) -> Self {
        let sets = (0..vars).map(|k| DataSet { title: format!("Variable {}", crate::doc::set_letter(k)), entry: Entry::Replicates, reps: 1, ..Default::default() }).collect();
        let mut t = Table { kind: "multi".into(), x_title: String::new(), y_title: "Value".into(), sets, rows: rows.max(1), ..Default::default() };
        t.normalize();
        t
    }
    /// A two-level factorial design (B35): `k` factors coded −1/+1 (a half fraction with the last factor as the
    /// product of the others when `half`), each run `reps` times, plus `centers` centre points (0), and an empty
    /// Response column. Row titles give a random run order (fixed seed), so the runs can be done in that order.
    pub fn design(k: usize, half: bool, reps: usize, centers: usize) -> Self {
        let k = k.clamp(2, 7);
        let half = half && k >= 3;
        let base = if half { k - 1 } else { k };
        let mut runs: Vec<Vec<f64>> = vec![];
        for _ in 0..reps.clamp(1, 10) {
            for i in 0..(1usize << base) {
                let mut r: Vec<f64> = (0..base).map(|j| if i >> j & 1 == 1 { 1.0 } else { -1.0 }).collect();
                if half {
                    r.push(r.iter().product());
                }
                runs.push(r);
            }
        }
        runs.extend((0..centers.min(20)).map(|_| vec![0.0; k]));
        let n = runs.len();
        let mut order: Vec<usize> = (1..=n).collect();
        let mut seed = 0x2545_F491_4F6C_DD1Du64;
        for i in (1..n).rev() {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            order.swap(i, (seed % (i as u64 + 1)) as usize);
        }
        let mut t = Table::multi(k + 1, n);
        t.name = format!("{}2^{}{} design", if half { "Half-fraction " } else { "" }, k, if half { "−1" } else { "" });
        for (j, s) in t.sets.iter_mut().enumerate() {
            s.title = if j < k { format!("Factor {}", crate::doc::set_letter(j)) } else { "Response".into() };
        }
        for (r, run) in runs.iter().enumerate() {
            for (j, v) in run.iter().enumerate() {
                t.cols[j + 1][r] = Some(*v);
            }
            t.row_titles[r] = format!("Run {}", order[r]);
        }
        t
    }
    /// An empty worksheet (A9): free columns, one value per row, the first one X.
    pub fn sheet(cols: usize) -> Self {
        let sets = (0..cols).map(|k| DataSet { title: crate::doc::set_letter(k), entry: Entry::Replicates, reps: 1, role: if k == 0 { "x".into() } else { String::new() }, ..Default::default() }).collect();
        let mut t = Table { kind: "sheet".into(), x_title: String::new(), y_title: String::new(), sets, rows: 12, ..Default::default() };
        t.normalize();
        t
    }
    /// An empty matrix (A10): Z values on an X–Y grid. X runs down the rows (the X column), Y across:
    /// each data set is one Y value, its title the number.
    pub fn matrix(rows: usize, cols: usize) -> Self {
        let sets = (0..cols).map(|k| DataSet { title: format!("{}", k + 1), entry: Entry::Replicates, reps: 1, ..Default::default() }).collect();
        let mut t = Table { kind: "matrix".into(), x_title: "X".into(), y_title: "Z".into(), sets, rows: rows.max(2), ..Default::default() };
        t.normalize();
        t
    }
    /// An empty nested table: `groups` data sets with `subs` sub-columns each (one per subgroup:
    /// a batch, an animal), replicates down the rows.
    pub fn nested(groups: usize, subs: usize) -> Self {
        let sets = (0..groups).map(|k| DataSet { title: format!("Group {}", crate::doc::set_letter(k)), entry: Entry::Replicates, reps: subs.max(1), ..Default::default() }).collect();
        let mut t = Table { kind: "nested".into(), x_title: String::new(), y_title: "Value".into(), sets, ..Default::default() };
        t.normalize();
        t
    }
    /// An empty survival table: one row per subject, the time in X, and in its group's column 1 for an
    /// event (death, failure) or 0 for censored.
    pub fn survival(groups: usize) -> Self {
        let sets = (0..groups).map(|k| DataSet { title: format!("Group {}", crate::doc::set_letter(k)), entry: Entry::Replicates, reps: 1, ..Default::default() }).collect();
        let mut t = Table { kind: "survival".into(), x_title: "Time".into(), y_title: "Percent survival".into(), sets, ..Default::default() };
        t.normalize();
        t
    }
    /// (first grid column, width) of each data set.
    pub fn spans(&self) -> Vec<(usize, usize)> {
        let mut c = 1;
        self.sets.iter().map(|s| { let v = (c, s.width()); c += s.width(); v }).collect()
    }
    pub fn width(&self) -> usize {
        1 + self.sets.iter().map(DataSet::width).sum::<usize>()
    }
    pub fn get(&self, r: usize, c: usize) -> Option<f64> {
        self.cols.get(c).and_then(|v| v.get(r)).copied().flatten()
    }
    pub fn is_excluded(&self, r: usize, c: usize) -> bool {
        self.excluded.contains(&[r, c])
    }
    /// The data set a grid column belongs to, and the sub-column within it.
    pub fn set_of(&self, c: usize) -> Option<(usize, usize)> {
        self.spans().iter().enumerate().find(|(_, (c0, w))| c >= *c0 && c < c0 + w).map(|(k, (c0, _))| (k, c - c0))
    }
    /// Makes every column `rows` long and matches the columns to the data sets.
    pub fn normalize(&mut self) {
        if !["", "date", "datetime"].contains(&self.x_format.as_str()) {
            self.x_format.clear();
        }
        if !["", "dmy", "iso", "num", "my"].contains(&self.x_display.as_str()) {
            self.x_display.clear();
        }
        // Limits that keep a damaged or hostile file from exhausting memory: 1000 data sets of at most
        // 50 replicates, a million rows, and no more than 20 million cells in all.
        self.sets.truncate(MAX_SETS);
        for s in &mut self.sets {
            s.reps = s.reps.clamp(1, 50);
        }
        // 0.5.1 (D68): every data set has its own number; a new, copied or repeated one gets the next free one
        let mut seen = std::collections::BTreeSet::new();
        let mut next = self.sets.iter().map(|s| s.uid).max().unwrap_or(0);
        for s in &mut self.sets {
            if s.uid == 0 || !seen.insert(s.uid) {
                next += 1;
                s.uid = next;
                seen.insert(next);
            }
        }
        let w = self.width();
        self.rows = self.rows.clamp(1, (MAX_CELLS / w.max(1)).clamp(1, MAX_ROWS));
        self.cols.resize(w, vec![]);
        for c in &mut self.cols {
            c.resize(self.rows, None);
        }
        self.row_titles.resize(self.rows, String::new());
        let (rows, w) = (self.rows, self.width());
        self.excluded.retain(|[r, c]| *r < rows && *c < w);
        self.excluded.sort_unstable();
        self.excluded.dedup();
    }
}

pub const MAX_ROWS: usize = 1_000_000;
/// Ids above this are renumbered from 1 (a file can never push the counter past the end of u32).
pub const ID_LIMIT: u32 = 1 << 30;
pub const MAX_SETS: usize = 1000;
pub const MAX_CELLS: usize = 20_000_000;

/// A page layout (F1): items placed in millimetres from the top-left of a `width` × `height` page.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Layout {
    pub id: u32,
    pub name: String,
    pub width: f64,
    pub height: f64,
    /// Panel letters on the graphs: A, a, (a) or none.
    pub letters: String,
    pub letter_size: f64,
    pub font: String,
    pub font_size: f64,
    /// Line up the plot frames of graphs in the same column and row (D12).
    pub align: bool,
    pub items: Vec<LayoutItem>,
    /// 0.6.6 (#118): the layout's font for every graph on it (else each graph keeps its own; letters and texts always
    /// use the layout's).
    pub one_font: bool,
    /// 0.6.17 (#118): every graph on the layout in its font size (else that size is the least a graph's text is).
    pub one_size: bool,
}

impl Default for Layout {
    fn default() -> Self {
        Self { id: 0, name: "Layout 1".into(), width: 180.0, height: 120.0, letters: "A".into(), letter_size: 10.0, font: "Arial".into(), font_size: 8.0, align: true, items: vec![], one_font: false, one_size: false }
    }
}

/// A graph (by id) or a text block on a layout; a graph can be an inset (a small graph on a white
/// card over another) or drop its X axis title and numbers (stacked panels sharing X).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct LayoutItem {
    pub kind: String,
    pub graph: u32,
    pub x: f64,
    pub y: f64,
    pub w: f64,
    pub h: f64,
    pub text: String,
    pub size: f64,
    pub bold: bool,
    pub inset: bool,
    pub hide_x: bool,
    /// 0.4.81 (#96): an inset without its white card (a legend-only graph on a layout).
    pub no_card: bool,
    /// 0.5.23 (#109): a text's rotation in degrees (anticlockwise) and its font ("" = the page's).
    pub angle: f64,
    pub font: String,
}

impl Default for LayoutItem {
    fn default() -> Self {
        Self { kind: "graph".into(), graph: 0, x: 0.0, y: 0.0, w: 80.0, h: 60.0, text: String::new(), size: 0.0, bold: false, inset: false, hide_x: false, no_card: false, angle: 0.0, font: String::new() }
    }
}

/// An analysis of one data table: describe, normality, outliers, linear, fit or arrhenius.
/// `sets` are the data sets it uses (empty = all); `options` are read by py/datum/analysis.py.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Analysis {
    pub id: u32,
    pub table: u32,
    pub name: String,
    pub kind: String,
    pub sets: Vec<usize>,
    pub options: serde_json::Value,
}

/// A graph of one data table. Its settings are what the Python graph engine reads.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Graph {
    pub id: u32,
    pub table: u32,
    pub name: String,
    pub settings: GraphSettings,
}

impl Graph {
    /// 0.4.14 (#56): the settings as drawn: with "use the graph's name", the title is the graph's current name.
    pub fn drawn(&self) -> GraphSettings {
        let mut s = self.settings.clone();
        if s.title_from_name {
            s.title = self.name.clone();
        }
        s
    }
}

impl Default for Graph {
    fn default() -> Self {
        Self { id: 0, table: 0, name: "Graph 1".into(), settings: GraphSettings::default() }
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct GraphSettings {
    /// sd, sem, ci, range or none.
    pub error: String,
    /// both, up or down.
    pub error_dir: String,
    /// 0.4.24 (#66): box plots' whiskers: "" min to max, "tukey" 1.5 × IQR, "p10", "p5" or "p1" (percentiles).
    pub whiskers: String,
    /// 0.4.39 (#72): grouped graphs: "" one cluster per row (data sets side by side) or "sets" one block per data set
    /// (rows side by side).
    pub arrange: String,
    /// 0.4.43 (D42): survival graphs: the number at risk under the X axis.
    pub at_risk: bool,
    /// 0.4.42 (D40): grouped graphs: each subject (a replicate column) joined across the rows.
    pub join_reps: bool,
    /// 0.4.42 (D41): XY graphs: the error as a shaded band instead of error bars.
    pub error_band: bool,
    /// 0.4.41 (D38): column and grouped graphs drawn sideways (horizontal bars).
    pub horizontal: bool,
    /// 0.4.41 (D39): values written on bars: "" none, "mean", "n" or "meann" (both).
    pub bar_labels: String,
    /// 0.5.9 (B53): rows of a small table under a column graph, comma-separated: n, mean, sd, sem, median, ci.
    pub under_table: String,
    /// 0.6.12 (D76, #123): a matrix or 3D graph's own look (Format Graph › Plot), in place of the data sets' list.
    pub plot: PlotLook,
    /// 0.6.15 (D77): data sets of other XY tables drawn on this XY graph, each with its own X values and look.
    pub extra: Vec<Extra>,
    /// 0.5.15 (D50): kernel densities' bandwidth × Scott's (none = 1); a scatter's margins ("" histogram, "box",
    /// "kde"); how much a ridgeline's curves overlap (0–1, none = 0.6).
    pub bw: Option<f64>,
    pub margin: String,
    pub overlap: Option<f64>,
    /// 0.4.40: the bars' width, % of normal (20–200); none = normal.
    pub bar_width: Option<f64>,
    /// 0.4.40: grouped graphs: the gap between groups, % of each group's space (0–80); none = 20.
    pub group_gap: Option<f64>,
    /// mean (with error bars) or each (every replicate).
    pub points: String,
    /// Connect the points of each data set.
    pub line: bool,
    pub cap: f64,
    /// Size of the whole graph in millimetres.
    pub width: f64,
    pub height: f64,
    pub font: String,
    pub font_size: f64,
    pub bold_titles: bool,
    /// prism (open axes, ticks out) or frame (box, ticks in).
    pub style: String,
    pub title: String,
    pub show_title: bool,
    pub legend: Legend,
    pub x: Axis,
    pub y: Axis,
    pub sets: Vec<SetStyle>,
    /// Analyses whose fitted curves (or significance brackets) are drawn on this graph.
    pub overlays: Vec<u32>,
    /// 0.4.7 (#51): this graph's own way of showing an analysis's brackets (by analysis id); empty = as the analysis.
    pub bracket_opts: BTreeMap<u32, BracketView>,
    /// 0.4.9 (#46): the data sets' look from a style (error-bar colour, strengths, symbols filled): used by every data
    /// set that has no value of its own, data sets added later included.
    pub set_look: SetLook,
    /// 0.4.13 (#55): the X axis labels' angle ("" automatic: tilted only if they would overlap; "0", "30", "45", "90"),
    /// and the sizes (pt; 0 = from the font size) of the title, the axis titles, the axis numbers and group names,
    /// and the legend.
    pub x_angle: String,
    pub title_size: f64,
    pub axis_title_size: f64,
    pub tick_size: f64,
    pub legend_size: f64,
    /// 0.6.29 (#144): the significance stars', "ns"'s, P values' and letters' size in points (0 = from the font size).
    #[serde(default)]
    pub sig_size: f64,
    /// 0.4.59 (tester): the axis lines' width and the ticks' length and width, in pt (0 = automatic: 1, 4 × 1, 2 × 0.6).
    pub axis_width: f64,
    pub tick_length: f64,
    pub tick_width: f64,
    pub minor_length: f64,
    pub minor_width: f64,
    /// 0.4.60 (tester): the colour map turned around; the colour bar's place ("" the graph type's own, left, right,
    /// top, bottom, none), length (% of the plot's side; 0 = automatic), thickness (mm; 0 = automatic) and title ("" = automatic).
    pub cmap_reverse: bool,
    pub cbar_loc: String,
    pub cbar_length: f64,
    pub cbar_width: f64,
    pub cbar_title: String,
    /// 0.4.72 (#79, #80): the colour bar's gap (mm added to the usual one; negative is closer, −30 to 30), its own
    /// ticks (length and width in pt, 0 = 4 × 1; direction "" out, in, inout) and outline width (pt, 0 = 1).
    pub cbar_pad: f64,
    pub cbar_tick_length: f64,
    pub cbar_tick_width: f64,
    pub cbar_tick_dir: String,
    pub cbar_line_width: f64,
    /// 0.4.77 (#80): the colour bar's direction: "" as its place suits, horizontal or vertical.
    pub cbar_orient: String,
    /// 0.5.22 (#113): the colour bar's range (none = from the data), what is drawn beyond each end ("" the end colour,
    /// "hide" left out, "colour" its own colour), and triangle ends ("tri").
    pub cbar_min: Option<f64>,
    pub cbar_max: Option<f64>,
    pub cbar_over: String,
    pub cbar_under: String,
    pub cbar_over_color: String,
    pub cbar_under_color: String,
    pub cbar_ends: String,
    /// 0.6.22 (#135): the colour bar's numbers, as an axis's (`format` values) and their decimals.
    pub cbar_format: String,
    pub cbar_decimals: Option<f64>,
    /// 0.4.73 (#81): gridlines' width (pt, 0 = 0.6), colour ("" = light grey, or a style file's) and opacity (0 = solid);
    /// minor gridlines when `minor_grid_width` is above 0, on every axis whose gridlines are on.
    pub grid_width: f64,
    pub grid_color: String,
    pub grid_alpha: f64,
    pub minor_grid_width: f64,
    /// 0.4.73 (#83): each side of the frame: its line, its ticks and their direction ("" = as the style).
    pub sides: Sides,
    /// 0.4.74 (#84): the look settings you changed yourself (a style leaves them alone), and whether the style wins
    /// over them instead (as before 0.4.74).
    pub mine: Vec<String>,
    pub style_wins: bool,
    /// 0.4.61 (tester): heavy layers (heat maps, contours, surfaces, dense scatters) drawn as pixels at the export
    /// DPI inside vector files (off unless asked); and a style file (.mplstyle text, up to 64 KB) that wins over every
    /// other setting, with its name.
    pub rasterize: bool,
    pub mplstyle: String,
    pub mplstyle_name: String,
    /// 0.4.14 (#56): the title is the graph's name (new graphs: on, but hidden until shown), and a smaller subtitle.
    pub title_from_name: bool,
    pub subtitle: String,
    /// 0.4.16 (#60): grouped graphs: this graph's own order of the rows (row indices; others follow) and rows it hides.
    pub row_order: Vec<usize>,
    pub row_hide: Vec<usize>,
    /// The order of the data sets along a column, grouped or pie graph (indices into the table's sets); empty or
    /// missing ones follow in table order. 0.3.15: a graph's own order, the table unchanged (#23).
    pub order: Vec<usize>,
    /// 0.6.21 (#137): a graph of many variables: which variable takes each of its roles (X, Y, size, colour…, in the
    /// order of graph.py's ROLES), as a data set's lasting number (`uid`); 0 the next one, -1 the row titles, -2 none.
    #[serde(default)]
    pub roles: Vec<i64>,
    /// 0.3.21: set once a graph's bar colours no longer follow its symbol colour (see `Project::normalize`).
    /// Graphs from older files have none: `false`.
    #[serde(default)]
    pub colors2: bool,
    /// 0.4.2 (#42, #43): set once a graph's symbols have their own fill switch and an automatic symbol border follows
    /// the scheme (see `Project::normalize`). Graphs from older files have none: `false`.
    #[serde(default)]
    pub colors3: bool,
    /// 0.4.3 (#43): set once automatic error bars on bar, box and violin graphs follow the scheme, not the symbols'
    /// colour. Graphs from older files have none: `false`.
    #[serde(default)]
    pub colors4: bool,
    /// Column tables: scatter, bars, box, violin, paired or mean.
    pub column: String,
    /// Annotations drawn on the graph (text, arrows, lines, boxes), in data coordinates.
    pub notes: Vec<Note>,
    /// The second Y axis (right), for data sets marked `right`.
    pub y2: Axis,
    /// 0.5.21 (#110): the Z axis of 3D graphs (range, ticks, title); unset, it follows Y as before.
    pub z: Axis,
    /// Colour scheme: okabe, tableau, bright, muted, dark, pastel, viridis, cividis, magma, grey, or "#hex, #hex…".
    pub palette: String,
    /// XY graphs drawn on polar axes (X is the angle in degrees).
    pub polar: bool,
    /// Matrix graphs: contour levels (0 = automatic) and the 3D view (elevation and azimuth in degrees).
    pub levels: u32,
    pub elev: f64,
    pub azim: f64,
    /// Waterfall graphs (D19): the lift between curves, in Y units (0 = automatic).
    pub offset: f64,
    /// 3D graphs (D46): flat colours instead of light shading, and filled contours on the floor with the profiles on
    /// the back walls. Older files have neither: shaded, no shadows.
    pub flat: bool,
    pub shadows: bool,
    /// 0.5.17 (D69): a matrix's 3D surface drawn over its contour map.
    pub contour_below: bool,
}

impl Default for GraphSettings {
    fn default() -> Self {
        Self {
            error: "sd".into(), error_dir: "both".into(), whiskers: String::new(), arrange: String::new(), at_risk: false, join_reps: false, error_band: false, horizontal: false, bar_labels: String::new(), under_table: String::new(), plot: PlotLook::default(), extra: vec![], bw: None, margin: String::new(), overlap: None, bar_width: None, group_gap: None, points: "mean".into(), line: true, cap: 3.0, width: 80.0, height: 60.0, font: "Arial".into(), font_size: 10.0,
            bold_titles: true, style: "prism".into(), title: String::new(), show_title: true, legend: Legend::default(), x: Axis::default(), y: Axis::default(), sets: vec![], overlays: vec![], bracket_opts: BTreeMap::new(), set_look: SetLook::default(), x_angle: String::new(), title_size: 0.0, axis_title_size: 0.0, tick_size: 0.0, legend_size: 0.0, sig_size: 0.0, axis_width: 0.0, tick_length: 0.0, tick_width: 0.0, minor_length: 0.0, minor_width: 0.0, cmap_reverse: false, cbar_loc: String::new(), cbar_length: 0.0, cbar_width: 0.0, cbar_title: String::new(), cbar_pad: 0.0, cbar_tick_length: 0.0, cbar_tick_width: 0.0, cbar_tick_dir: String::new(), cbar_line_width: 0.0, cbar_orient: String::new(), cbar_min: None, cbar_max: None, cbar_over: String::new(), cbar_under: String::new(), cbar_over_color: String::new(), cbar_under_color: String::new(), cbar_ends: String::new(), cbar_format: String::new(), cbar_decimals: None, grid_width: 0.0, grid_color: String::new(), grid_alpha: 0.0, minor_grid_width: 0.0, sides: Sides::default(), mine: vec![], style_wins: false, rasterize: false, mplstyle: String::new(), mplstyle_name: String::new(), title_from_name: false, subtitle: String::new(), row_order: vec![], row_hide: vec![], order: vec![], roles: vec![], colors2: true, colors3: true, colors4: true,
            column: "scatter".into(), palette: String::new(), y2: Axis::default(), z: Axis::default(), notes: vec![], polar: false, levels: 0, elev: 28.0, azim: -60.0, offset: 0.0, flat: false, shadows: false, contour_below: false,
        }
    }
}

/// 0.4.73 (#83): one side of the frame: `line` and `ticks` "" (as the style), "on" or "off"; `dir` "", in, out or inout.
#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Side {
    pub line: String,
    pub ticks: String,
    pub dir: String,
}

#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Sides {
    pub top: Side,
    pub right: Side,
    pub bottom: Side,
    pub left: Side,
}

impl Sides {
    /// Unknown words become "" (as the style).
    fn clean(&mut self) {
        for s in [&mut self.top, &mut self.right, &mut self.bottom, &mut self.left] {
            for v in [&mut s.line, &mut s.ticks] {
                if !matches!(v.as_str(), "" | "on" | "off") {
                    v.clear();
                }
            }
            if !matches!(s.dir.as_str(), "" | "in" | "out" | "inout") {
                s.dir.clear();
            }
        }
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Legend {
    pub show: bool,
    /// best, upper left, upper right, lower left, lower right or outside.
    pub loc: String,
    /// 0.3.20 (#36): column graphs show a legend of their groups only when this is on (off: graphs made before
    /// 0.3.20, which had `show` on but no legend, stay as they were).
    pub groups: bool,
    /// 0.4.37 (#74): a legend also when only one data set is shown (off: graphs made before stay as they were).
    pub single: bool,
    /// 0.4.81 (#96): the legend's title; its columns (0 = 1); the frame: on, line width (pt, 0 = 0.8), colour ("" =
    /// the axes'), rounded corners, background colour ("" = white) and its opacity (0–1; 0 = 0.8); the Custom place
    /// (`loc` "custom": the legend's top-left corner, in % of the plot from its top-left); each entry's own look.
    pub title: String,
    pub cols: u32,
    pub frame: bool,
    pub frame_width: f64,
    pub frame_color: String,
    pub round: bool,
    pub fill: String,
    pub fill_alpha: f64,
    pub x: f64,
    pub y: f64,
    pub entries: Vec<LegendEntry>,
    /// 0.4.82 (#96): your own entries (their place in the order: `entries` with key "custom:<id>").
    pub custom: Vec<CustomEntry>,
    /// 0.4.83 (#96): more legends on the graph (an entry's `group` 1, 2 … puts it in `more[group − 1]`).
    pub more: Vec<LegendBox>,
}

/// 0.4.83 (#96): another legend: its title, place (as the legend's, "custom" with x and y), columns and frame.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct LegendBox {
    pub title: String,
    pub loc: String,
    pub x: f64,
    pub y: f64,
    pub cols: u32,
    pub frame: bool,
    pub frame_width: f64,
    pub frame_color: String,
    pub round: bool,
    pub fill: String,
    pub fill_alpha: f64,
}

impl Default for LegendBox {
    fn default() -> Self {
        Self { title: String::new(), loc: "upper right".into(), x: 0.0, y: 0.0, cols: 0, frame: false, frame_width: 0.0, frame_color: String::new(), round: false, fill: String::new(), fill_alpha: 0.0 }
    }
}

/// 0.4.82 (#96): a legend entry you build: kind (line, symbol, linesymbol, box, text), its text, colour, line style
/// (solid, dashed, dotted, dashdot), line width (pt, 0 = 1.5), symbol and size (pt, 0 = 6), filled, border colour ("" =
/// the colour) and a box's fill pattern; `id` stays when others are added or removed.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct CustomEntry {
    pub id: String,
    pub kind: String,
    pub text: String,
    pub color: String,
    pub line: String,
    pub width: f64,
    pub symbol: String,
    pub size: f64,
    pub filled: bool,
    pub edge: String,
    pub pattern: String,
    /// 0.6.3 (#108): a filled symbol's own inside colour ("" = the entry's colour), as Data Sets' Symbol fill.
    pub face: String,
}

impl Default for CustomEntry {
    fn default() -> Self {
        Self { id: String::new(), kind: "line".into(), text: String::new(), color: String::new(), line: "solid".into(), width: 0.0, symbol: "circle".into(), size: 0.0, filled: true, edge: String::new(), pattern: String::new(), face: String::new() }
    }
}

/// 0.4.81 (#96): one legend entry, known by the text the graph gives it (`key`): shown or not, its own text ("" = as
/// drawn); the list's order is the legend's (entries not listed follow, as drawn).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct LegendEntry {
    pub key: String,
    pub text: String,
    pub show: bool,
    /// 0.4.83 (#96): which legend shows it: 0 the main one, 1, 2 … the others (`Legend::more`).
    pub group: u32,
}

impl Default for LegendEntry {
    fn default() -> Self {
        Self { key: String::new(), text: String::new(), show: true, group: 0 }
    }
}

impl Default for Legend {
    fn default() -> Self {
        Self { show: true, loc: "best".into(), groups: false, single: false, title: String::new(), cols: 0, frame: false, frame_width: 0.0, frame_color: String::new(),
               round: false, fill: String::new(), fill_alpha: 0.0, x: 0.0, y: 0.0, entries: vec![], custom: vec![], more: vec![] }
    }
}

/// 0.6.15 (D77): a data set of another table on a graph: the table, the data set (by its lasting number) and its look.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Extra {
    pub table: u32,
    pub uid: u32,
    pub style: SetStyle,
}

/// 0.6.12 (D76, #123): how a matrix graph (surface, wireframe, contour, heat map, 3D bars, 3D waterfall) is drawn.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct PlotLook {
    /// One colour for the surface, mesh, bars or curves ("" = the colour map).
    pub color: String,
    /// Opacity 0–1 (none = as usual).
    pub alpha: Option<f64>,
    /// Grid, cell or bar edges: "" as usual, "none", or a colour; their width in points.
    pub edge: String,
    pub edge_width: Option<f64>,
    /// Surfaces and wireframes: every nth grid line (none or 1 = all).
    pub stride: Option<u32>,
    /// Contour maps: "" filled with lines, "filled", or "lines"; the values written on the lines.
    pub contour: String,
    pub labels: bool,
    /// Heat maps: each cell's value written in it.
    pub values: bool,
    /// 3D bars: their width as a share of a cell (0.1–1, none = 0.6).
    pub bar_width: Option<f64>,
    /// Wireframes, contour lines and 3D waterfall curves: the line width in points.
    pub line_width: Option<f64>,
    /// 0.6.13 (D78): 3D scatter, 3D lines and surfaces from points: the symbol ("" = the first data set's) and its
    /// size; the measured points ("" as usual, "show", "hide"); lines dropped from each point to the floor.
    pub symbol: String,
    pub size: Option<f64>,
    pub points: String,
    pub drops: bool,
    /// 0.6.19 (#132): a Taylor diagram's correlation ticks, comma-separated ("" = by the picture's size), and its legend's
    /// statistics ("" = when the picture is wide enough, "on", "off").
    pub ticks: String,
    pub stats: String,
    /// 0.6.22 (#135): a clustered heat map: `scale` "" each variable, "rows" or "none"; `cluster` "" both, "rows",
    /// "cols" or "none"; `linkage` "" Ward, average, complete, single; `distance` "" Euclidean, correlation,
    /// cityblock; `dendro` the dendrograms' share (none = 1/6); `row_labels` "" up to 30, "show", "hide".
    pub scale: String,
    pub cluster: String,
    pub linkage: String,
    pub distance: String,
    pub dendro: Option<f64>,
    pub row_labels: String,
    /// A correlation plot: `method` pearson or spearman; `shape` "" circle, square, ellipse, colour; what the
    /// `upper` and `lower` triangles show ("" usual, shape, number, none); `signif` the level that marks pairs;
    /// `decimals` of r (none = 2).
    pub method: String,
    pub shape: String,
    pub upper: String,
    pub lower: String,
    pub signif: Option<f64>,
    pub decimals: Option<f64>,
    /// A wind rose: `sectors` (none = 16), `bins` typed speed edges or `classes` equal steps, `radial` "" percent or
    /// count up to `rmax`, `calm` the speed below which the wind is calm.
    pub sectors: Option<u32>,
    pub bins: String,
    pub classes: Option<u32>,
    pub radial: String,
    pub rmax: Option<f64>,
    pub calm: Option<f64>,
    /// A Taylor diagram: standard deviations as shares of the reference's; the RMS arcs ("" on, "off").
    pub normalize: bool,
    pub arcs: String,
    /// A 2D density: the lowest level filled (usually left clear).
    pub fill_low: bool,
    /// 0.6.23 (#135): a Venn diagram's `regions` ("" counts, percent, both, none), `names` ("" outside, inside, legend,
    /// none; 3D ribbons and walls: "" on the depth axis, legend) and `proportional` ("" areas to scale, "off" equal
    /// circles); an estimation plot's `effect` ("" mean difference, median, cohen, hedges), CI `level` (none = 0.95) and
    /// `gap` before the effect (none = 1.6 group widths); 3D ribbons' and walls' one `fill` colour; a parametric
    /// surface's `aspect` ("" its true shape, "box" stretched to the box).
    pub regions: String,
    pub names: String,
    pub proportional: String,
    pub effect: String,
    pub level: Option<f64>,
    pub gap: Option<f64>,
    pub fill: String,
    pub aspect: String,
    /// 0.6.24 (#138): column graphs: the points' `spread` ("" bee swarm, "jitter", "line") and half-width
    /// (`spread_width`, in group widths); a violin's `inner` mark ("" box, "quartiles", "median", "none"); box `notch`es
    /// and the mean as a symbol (`mean_mark`); before–after `lines` ("" grey, "direction" or a colour). Kernel densities
    /// also use `scale` ("" density, "count", "max"), `fill` ("none": lines only), `points` ("hide": no rug), `line_width`.
    pub spread: String,
    pub spread_width: Option<f64>,
    pub inner: String,
    pub notch: bool,
    pub mean_mark: bool,
    pub lines: String,
    /// 0.6.25 (#139): grouped graphs: stacked bars' `totals` and reversed order (`reverse_stack`); a heat map's
    /// `swap` (rows across), `text_color` ("" by the cell, "none" or a colour); a radar's `start` (degrees clockwise from
    /// the top), `clockwise`, `grid_shape` ("" circles, "polygon") and `radial_labels` ("" shown, "off"); 3D bars'
    /// `color_by` ("" data set, "height"). They also use `gap` (between a group's bars), `decimals`, `edge`,
    /// `edge_width`, `aspect` ("square"), `fill` ("none") and `alpha`.
    pub totals: bool,
    pub reverse_stack: bool,
    pub swap: bool,
    pub text_color: String,
    pub start: Option<f64>,
    pub clockwise: bool,
    pub grid_shape: String,
    pub radial_labels: String,
    pub color_by: String,
    /// 0.6.26 (#140): parts of a whole: each part's own colour (`slice_colors`, by row; "" the scheme's) and the parts
    /// pulled out (`pull`, rows); `label` ("" percent, name, value, namepct, valuepct, none), `label_place` ("" inside,
    /// "outside" with leader lines) and `min_pct` (4); `anticlockwise`; a donut's `hole` (share of the radius, 0.58) and
    /// `center_text` ({total}); `other`: parts below this % in every whole as one "Other". They also use `start`,
    /// `decimals`, `text_color`, `edge` and `edge_width`.
    pub slice_colors: Vec<String>,
    pub pull: Vec<u32>,
    pub label: String,
    pub label_place: String,
    pub min_pct: Option<f64>,
    pub anticlockwise: bool,
    pub hole: Option<f64>,
    pub center_text: String,
    pub other: Option<f64>,
    /// 0.6.27 (#141): XY graphs: `fill_under` each curve (to zero; a waterfall's to its baseline), a symbol `every`
    /// nth point, the error bars' line width (`err_width`); the line's `shape` ("" straight, steps, smooth). Waterfalls
    /// also use `label_place` ("" at the line's end, legend, none) and `color_by` ("map"); polar graphs `start`,
    /// `clockwise`, `angle_units` ("" degrees, "radians") and the radius labels' `label_angle` (degrees).
    pub fill_under: bool,
    pub every: Option<u32>,
    pub err_width: Option<f64>,
    pub angle_units: String,
    pub label_angle: Option<f64>,
    /// 0.6.28 (#142): a contour map's `levels_list` (typed levels "0, 5, 10" or first:step:last "0:2:20") and dashed
    /// negative levels (`neg_dash`); a scatter matrix's `diag` ("" density, "hist", "name"), `fixed_r` (r in one size)
    /// and least-squares lines (`fit`), with `upper` ("" r, "scatter", "none") and `decimals`; a bubble graph's smallest
    /// bubble (`min_size`, pt across), `size_by` ("" area, "diameter") and size `key` ("" shown, "off"), its row titles
    /// on the bubbles via `row_labels` "show"; a vector field's `arrow_scale`, `head` (× usual), `pivot` (tail, middle,
    /// tip), equal-length arrows (`unit`) and a reference arrow of `ref_arrow` units.
    pub levels_list: String,
    pub neg_dash: bool,
    pub diag: String,
    pub fixed_r: bool,
    pub fit: bool,
    pub min_size: Option<f64>,
    pub size_by: String,
    pub key: String,
    pub arrow_scale: Option<f64>,
    pub head: Option<f64>,
    pub pivot: String,
    pub unit: bool,
    pub ref_arrow: Option<f64>,
    /// 0.6.30 (#138): column graphs: every group in the first one's symbol (`same_symbol`); the mean or median line's
    /// `mean_width` (pt), `mean_length` (half its length, in group widths) and `mean_color`; values on bars in
    /// `label_size` (pt), placed by `label_place` ("" past the end, inside, base) with `decimals`; box plots'
    /// `box_width` (0.1–0.9), outliers' `outlier_symbol`, `outlier_size` and `outlier_color`, the median line's
    /// `median_color` and `median_width`, and the whisker caps' `cap_width` (a share of the box's width).
    pub same_symbol: bool,
    pub mean_width: Option<f64>,
    pub mean_length: Option<f64>,
    pub mean_color: String,
    pub label_size: Option<f64>,
    pub box_width: Option<f64>,
    pub outlier_symbol: String,
    pub outlier_size: Option<f64>,
    pub outlier_color: String,
    pub median_color: String,
    pub median_width: Option<f64>,
    pub cap_width: Option<f64>,
    /// 0.6.31 (#138): violins `split` in pairs and their `violin_scale` ("" width, "area", "count"); before–after
    /// without the means (`no_means`); a raincloud's cloud `side` ("" right, "left") and `box_color` ("" white,
    /// "group"); a ridgeline's `rug` (also `alpha`, `line_width`, `inner` "quartiles", `color_by` "map"); a histogram
    /// behind kernel densities (`hist`).
    pub split: bool,
    pub violin_scale: String,
    pub no_means: bool,
    pub side: String,
    pub box_color: String,
    pub rug: bool,
    pub hist: bool,
    /// 0.6.32 (#139, #140): grouped lines moved apart (`line_offset`, a share of a row's space); bars by data set
    /// coloured by row (`color_by` "row"); the smallest stacked segment labelled (`label_min`, %) and the labels'
    /// `label_size` (also heat maps and pies); radar symbols (`markers` "none", `marker_size` ×) and an error `band`
    /// ("sd", "sem"); 3D bars' `depth`; several wholes of a donut as nested `rings`.
    pub line_offset: Option<f64>,
    pub label_min: Option<f64>,
    pub markers: String,
    pub marker_size: Option<f64>,
    pub band: String,
    pub depth: Option<f64>,
    pub rings: bool,
    /// 0.6.33 (#141): the area `between` two data sets' curves (their indices) in `between_color` at `between_alpha`;
    /// a waterfall's curves shifted right (`shift_x`, X units per curve) and a Y `scale_bar`; a polar graph's
    /// `radius_title` ("" at the labels, left, below, none); survival curves' `censor_symbol` ("" ticks, plus, cross,
    /// a symbol, none) and `censor_size` (×), `y_scale` ("" percent, fraction) and `median_lines`.
    pub between: Vec<u32>,
    pub between_color: String,
    pub between_alpha: Option<f64>,
    pub shift_x: Option<f64>,
    pub scale_bar: Option<f64>,
    pub radius_title: String,
    pub censor_symbol: String,
    pub censor_size: Option<f64>,
    pub y_scale: String,
    pub median_lines: bool,
    /// 0.6.34 (#142): a ternary graph's `grid_step` (%) and points joined in row order (`join`; also `y_scale`,
    /// `row_labels`); a 3D scatter's drop lines to Z = `drop_level` and shadows on the `walls`; a 3D line's `ends`
    /// marked and `arrows`; a scatter with margins' `margin_size` (share of the plot), `margin_bins`, `margin_color`.
    pub grid_step: Option<f64>,
    pub join: bool,
    pub drop_level: Option<f64>,
    pub walls: bool,
    pub ends: bool,
    pub arrows: bool,
    pub margin_size: Option<f64>,
    pub margin_bins: Option<f64>,
    pub margin_color: String,
    /// 0.6.35 (#142): a contour map's grid made `smooth` times finer, every nth level labelled (`label_every`; also
    /// `label_size`); a matrix heat map's `color_log` scale or colours centred on `center_value` (also `aspect`,
    /// `decimals`, `label_size`); 3D matrix graphs' `z_scale`, the box's `zoom` and `wall_color`; a surface's
    /// `surface_contours` and light (`light_azim`, `light_elev`, degrees).
    pub smooth: Option<f64>,
    pub label_every: Option<f64>,
    pub color_log: bool,
    pub center_value: Option<f64>,
    pub z_scale: Option<f64>,
    pub zoom: Option<f64>,
    pub wall_color: String,
    pub surface_contours: bool,
    pub light_azim: Option<f64>,
    pub light_elev: Option<f64>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Axis {
    /// Empty: the table's title and units.
    pub title: String,
    /// lin or log.
    pub scale: String,
    pub auto: bool,
    pub min: Option<f64>,
    pub max: Option<f64>,
    /// Major tick step (linear axes); none = automatic.
    pub step: Option<f64>,
    pub minor: bool,
    /// 0.4.59 (tester): minor ticks between two major ones (1–20), or every `minor_step`; none = automatic.
    pub minor_count: Option<u32>,
    pub minor_step: Option<f64>,
    pub grid: bool,
    /// Y axis break: the values from `break_from` to `break_to` are cut out (both set and from < to).
    pub break_from: Option<f64>,
    pub break_to: Option<f64>,
    /// 0.3.20 (#34): the share of the axis below (Y) or before (X) the break, 0.1–0.9; none = 2.2 : 1.
    pub break_ratio: Option<f64>,
    /// 0.3.20 (#34): major ticks above (Y) or after (X) the break; none = automatic.
    pub break_step: Option<f64>,
    /// Date X axes: tick labels ("" or auto, daymonth, monthyear, iso, week). Kept since 0.3.12 (0.3.11 lost it).
    pub dates: String,
    /// Date X axes (0.3.12): major tick every "d1", "w1", "w2", "m1", "m3" or "y1"; "" automatic.
    pub date_step: String,
    /// 0.4.40: the numbers: "" automatic, "plain", "sci" (1.5×10⁻³), "frac" (0.25 → 25%), "pct" (25 → 25%), "thou" (12,500);
    /// 0.6.15: "eng" (10k, 2.5m) and "pi" (multiples of π).
    pub format: String,
    /// 0.4.40: the axis runs from high to low.
    pub reverse: bool,
    /// 0.6.10 (#124): the tick labels are divided by this ("" none, "pi" or a number such as "1000"); `factor_in_title`
    /// adds it to the axis title (on by default); `decimals` fixes the labels' decimal places (none = automatic).
    pub factor: String,
    pub factor_in_title: bool,
    pub decimals: Option<u32>,
}

impl Default for Axis {
    fn default() -> Self {
        Self { title: String::new(), scale: "lin".into(), auto: true, min: None, max: None, step: None, minor: false, minor_count: None, minor_step: None, grid: false, break_from: None, break_to: None, break_ratio: None, break_step: None, dates: String::new(), date_step: String::new(), format: String::new(), reverse: false, factor: String::new(), factor_in_title: true, decimals: None }
    }
}

/// An annotation: `kind` text, arrow, line or box; (x, y) is where it starts (the text's place),
/// (x2, y2) where an arrow points, a line ends or the box's opposite corner is (data coordinates).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Note {
    pub kind: String,
    pub x: f64,
    pub y: f64,
    pub x2: f64,
    pub y2: f64,
    pub text: String,
    /// Empty: dark grey.
    pub color: String,
    /// Font size in points; 0 = the graph's size.
    pub size: f64,
    pub bold: bool,
    /// 0.6.5 (#115): the line of a line, arrow, box or line at X: its width in points (0 = 1 pt) and style ("" = the
    /// kind's own: solid, or dashed for boxes and lines at X; solid, dashed, dotted, dashdot).
    pub width: f64,
    pub style: String,
    /// 0.6.17 (#129): drawn under the data (else over it); among notes on the same side, later ones are drawn on top.
    pub under: bool,
}

impl Default for Note {
    fn default() -> Self {
        Self { kind: "text".into(), x: 0.0, y: 0.0, x2: 0.0, y2: 0.0, text: String::new(), color: String::new(), size: 0.0, bold: false, width: 0.0, style: String::new(), under: false }
    }
}

/// 0.4.7 (#51): which brackets a graph shows for one analysis ("all", "sig", "none") and how ("stars", "p");
/// empty = as the analysis's own options.
#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct BracketView {
    pub brackets: String,
    pub ptext: String,
}

/// 0.4.9 (#46): a style's look for all data sets; empty = the usual default.
#[derive(Debug, Clone, PartialEq, Default, Serialize, Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct SetLook {
    pub err_color: String,
    pub alpha: Option<f64>,
    pub edge_alpha: Option<f64>,
    pub marker_alpha: Option<f64>,
    pub marker_edge_alpha: Option<f64>,
    pub marker_filled: Option<bool>,
}

/// The look of one data set; empty values mean the default for its position.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct SetStyle {
    pub show: bool,
    pub color: String,
    pub symbol: String,
    pub size: f64,
    pub filled: bool,
    pub line: Option<bool>,
    pub width: f64,
    /// Drawn against the second Y axis on the right.
    pub right: bool,
    /// 0.5.16 (D51): drawn against a third or fourth Y axis further out on the right (0 = neither).
    pub axis: u8,
    /// Bars, boxes and violins (0.3.15, #20): their fill and border colours; empty = the scheme's colour (0.3.21).
    pub fill: String,
    pub edge: String,
    /// 0.3.21 (#38): the symbols' border colour (empty = the symbol's colour) and the fill's strength (0–1; none =
    /// 35 % for bars, 30 % for boxes and violins, 85 % for grouped bars).
    #[serde(rename = "markerEdge")]
    pub marker_edge: String,
    /// 0.5.19 (#108): the symbols' face colour on graphs without bars (empty = the symbol's colour).
    pub face: String,
    pub alpha: Option<f64>,
    /// 0.4.2 (#42, #43): the symbols' own fill switch on bar, box and violin graphs (none = filled); the strength
    /// (0–1, none = full) of the bars' border, the symbols' fill and the symbols' border; the error bars' colour
    /// (empty = the symbol's colour).
    #[serde(rename = "markerFilled")]
    pub marker_filled: Option<bool>,
    #[serde(rename = "edgeAlpha")]
    pub edge_alpha: Option<f64>,
    #[serde(rename = "markerAlpha")]
    pub marker_alpha: Option<f64>,
    #[serde(rename = "markerEdgeAlpha")]
    pub marker_edge_alpha: Option<f64>,
    #[serde(rename = "errColor")]
    pub err_color: String,
    /// 0.4.17 (#59): a fill pattern for bars, boxes and violins ("" none, or one of `PATTERNS`) and its colour
    /// (empty = the border's).
    pub pattern: String,
    #[serde(rename = "patternColor")]
    pub pattern_color: String,
    /// 0.4.18 (#63): the pattern's strength (0–1; none = full) and its line thickness in points (none = 0.8).
    #[serde(rename = "patternAlpha")]
    pub pattern_alpha: Option<f64>,
    #[serde(rename = "patternWidth")]
    pub pattern_width: Option<f64>,
    /// 0.6.27 (#141): the line's style: "" solid, "dashed", "dotted" or "dashdot".
    #[serde(default)]
    pub dash: String,
    /// 0.6.43 (#155): a surface from points coloured by this colour map over its own Z range, with its own colour bar
    /// ("" one colour, as `color`).
    #[serde(default)]
    pub cmap: String,
}

/// 0.4.17 (#59): the fill patterns offered (the engine draws each as a hatch).
pub const PATTERNS: [&str; 9] = ["diag", "rdiag", "horiz", "vert", "cross", "xcross", "dots", "circles", "stars"];

impl Default for SetStyle {
    fn default() -> Self {
        Self { show: true, color: String::new(), symbol: String::new(), size: 6.0, filled: true, line: None, width: 1.0, right: false, axis: 0, face: String::new(), fill: String::new(), edge: String::new(), marker_edge: String::new(), alpha: None, marker_filled: None, edge_alpha: None, marker_alpha: None, marker_edge_alpha: None, err_color: String::new(), pattern: String::new(), pattern_color: String::new(), pattern_alpha: None, pattern_width: None, dash: String::new(), cmap: String::new() }
    }
}

impl Project {
    pub fn new(name: &str) -> Self {
        Self { name: name.into(), ..Default::default() }
    }
    /// 0.4.69 (A29): the second table an analysis reads (Reshape › Join), named by its `other` option.
    pub fn other_table(&self, x: &Analysis) -> Option<&Table> {
        x.options.get("other").and_then(serde_json::Value::as_u64).and_then(|i| self.table(i as u32))
    }

    pub fn table(&self, id: u32) -> Option<&Table> {
        self.tables.iter().find(|t| t.id == id)
    }
    pub fn table_mut(&mut self, id: u32) -> Result<&mut Table, String> {
        self.tables.iter_mut().find(|t| t.id == id).ok_or_else(|| "That data table no longer exists.".into())
    }
    pub fn analysis(&self, id: u32) -> Option<&Analysis> {
        self.analyses.iter().find(|a| a.id == id)
    }
    pub fn graph(&self, id: u32) -> Option<&Graph> {
        self.graphs.iter().find(|g| g.id == id)
    }
    /// 0.6.15 (D77): what a graph is drawn from: its table and settings, with the data sets it borrows from other XY
    /// tables added as data sets of their own on extra rows (their X values in the X column, empty cells elsewhere), so
    /// each keeps its own X; their looks follow the table's own. A table or data set that is gone is left out.
    pub fn drawn_with(&self, g: &Graph) -> Option<(Table, GraphSettings)> {
        let mut t = self.table(g.table)?.clone();
        let mut s = g.drawn();
        if s.extra.is_empty() || t.kind != "xy" {
            return Some((t, s));
        }
        let own = t.sets.len();
        s.sets.resize(own, SetStyle::default());
        for e in std::mem::take(&mut s.extra) {
            let Some(o) = self.table(e.table).filter(|o| o.kind == "xy") else { continue };
            let Some((k, set)) = o.sets.iter().enumerate().find(|(_, x)| x.uid == e.uid) else { continue };
            let (c0, w) = o.spans()[k];
            let rows: Vec<usize> = (0..o.rows).filter(|&r| (c0..c0 + w).any(|c| o.get(r, c).is_some())).collect();
            if rows.is_empty() {
                continue;
            }
            let (r0, width) = (t.rows, t.width());
            t.rows += rows.len();
            for c in &mut t.cols {
                c.resize(t.rows, None);
            }
            t.row_titles.resize(r0, String::new());
            t.row_titles.resize(t.rows, String::new());
            t.cols[0].splice(r0.., rows.iter().map(|&r| o.get(r, 0)));
            for j in 0..w {
                let mut col = vec![None; t.rows];
                for (i, &r) in rows.iter().enumerate() {
                    col[r0 + i] = o.get(r, c0 + j);
                    if o.is_excluded(r, c0 + j) {
                        t.excluded.push([r0 + i, width + j]);
                    }
                }
                t.cols.push(col);
            }
            let title = if set.title.is_empty() { o.name.clone() } else { set.title.clone() };
            t.sets.push(DataSet { title, uid: 0, formula: String::new(), ..set.clone() });
            s.sets.push(e.style);
        }
        Some((t, s))
    }
    /// 0.3.18: the small project a document keeps for an embedded graph: the graph, its data table and the analyses
    /// drawn on it, with the project's info (ids unchanged).
    pub fn graph_only(&self, id: u32) -> Option<Project> {
        let g = self.graph(id)?.clone();
        let t = self.table(g.table)?.clone();
        let analyses = self.analyses.iter().filter(|a| g.settings.overlays.contains(&a.id)).cloned().collect();
        // 0.6.15 (D77): and the tables it borrows data sets from
        let mut tables = vec![t];
        for e in &g.settings.extra {
            if let Some(o) = self.table(e.table).filter(|o| !tables.iter().any(|x| x.id == o.id)) {
                tables.push(o.clone());
            }
        }
        let mut p = Project { name: g.name.clone(), info: self.info.clone(), tables, graphs: vec![g], analyses, next_id: self.next_id, ..Default::default() };
        p.normalize();
        Some(p)
    }
    pub fn take_id(&mut self) -> u32 {
        if self.next_id >= ID_LIMIT {
            self.renumber();
        }
        let id = self.next_id.max(1);
        self.next_id = id + 1;
        id
    }
    /// Gives every table, graph, analysis and layout a fresh id from 1 (links kept): for files whose ids
    /// are repeated or near the top of the range.
    fn renumber(&mut self) {
        let mut map = std::collections::HashMap::new();
        let mut n = 0u32;
        let mut next = |old: u32, kind: u8| { n += 1; map.insert((kind, old), n); n };
        for t in &mut self.tables { t.id = next(t.id, 0); }
        let tid = |m: &std::collections::HashMap<(u8, u32), u32>, old| m.get(&(0, old)).copied().unwrap_or(0);
        for a in &mut self.analyses { a.id = next(a.id, 2); }
        for g in &mut self.graphs { g.id = next(g.id, 1); }
        for l in &mut self.layouts { l.id = next(l.id, 3); }
        let total = n;
        for a in &mut self.analyses { a.table = tid(&map, a.table); }
        for g in &mut self.graphs {
            g.table = tid(&map, g.table);
            g.settings.overlays = g.settings.overlays.iter().filter_map(|o| map.get(&(2, *o)).copied()).collect();
            g.settings.bracket_opts = std::mem::take(&mut g.settings.bracket_opts).into_iter().filter_map(|(o, v)| Some((*map.get(&(2, o))?, v))).collect();
        }
        for l in &mut self.layouts {
            for i in &mut l.items {
                if i.kind == "graph" { i.graph = map.get(&(1, i.graph)).copied().unwrap_or(0); }
            }
        }
        self.next_id = total + 1;
    }
    /// Adds a table (and a graph of it); returns the table's id.
    pub fn add_table(&mut self, mut t: Table, g: Option<GraphSettings>) -> u32 {
        t.normalize(); // 0.3.15: a table made in code had no columns yet, so typing in it failed (#26)
        t.id = self.take_id();
        let id = t.id;
        if self.tables.iter().any(|x| x.name == t.name) || t.name.is_empty() {
            t.name = (1..).map(|k| format!("Data {k}")).find(|n| !self.tables.iter().any(|x| &x.name == n)).unwrap();
        }
        let name = t.name.clone();
        self.tables.push(t);
        if let Some(settings) = g {
            let gid = self.take_id();
            self.graphs.push(Graph { id: gid, table: id, name: name.clone(), settings });
        }
        id
    }
    pub fn normalize(&mut self) {
        let mut ids: Vec<u32> = self.tables.iter().map(|t| t.id).chain(self.graphs.iter().map(|g| g.id)).chain(self.analyses.iter().map(|a| a.id)).chain(self.layouts.iter().map(|l| l.id)).collect();
        let n = ids.len();
        ids.sort_unstable();
        ids.dedup();
        if ids.len() < n || ids.last().is_some_and(|&m| m >= ID_LIMIT) || ids.first() == Some(&0) {
            self.renumber(); // repeated, zero or near-maximum ids (a damaged or hand-made file)
        }
        self.tables.iter_mut().for_each(Table::normalize);
        let ids: Vec<u32> = self.tables.iter().map(|t| t.id).collect();
        self.graphs.retain(|g| ids.contains(&g.table));
        self.analyses.retain(|a| ids.contains(&a.table));
        for a in &mut self.analyses {
            if !a.options.is_object() {
                a.options = serde_json::json!({});
            }
        }
        let an: Vec<(u32, u32)> = self.analyses.iter().map(|a| (a.id, a.table)).collect();
        for g in &mut self.graphs {
            g.settings.overlays.retain(|o| an.contains(&(*o, g.table)));
            // 0.4.7 (#51): only analyses the graph shows, and only known values
            let shown = g.settings.overlays.clone();
            g.settings.bracket_opts.retain(|o, _| shown.contains(o));
            for v in g.settings.bracket_opts.values_mut() {
                if !matches!(v.brackets.as_str(), "all" | "sig" | "none" | "letters") {
                    v.brackets.clear();
                }
                if !matches!(v.ptext.as_str(), "stars" | "stars4" | "p") {
                    v.ptext.clear();
                }
            }
            g.settings.bracket_opts.retain(|_, v| !v.brackets.is_empty() || !v.ptext.is_empty());
        }
        let kinds: Vec<(u32, String)> = self.tables.iter().map(|t| (t.id, t.kind.clone())).collect();
        for g in &mut self.graphs {
            let kind = kinds.iter().find(|k| k.0 == g.table).map_or("", |k| k.1.as_str());
            let s = &mut g.settings;
            // 0.4.3 (#43): where automatic error bars took the symbols' colour (they now take the scheme's), older
            // graphs keep it: the colour is copied into the error bars' own once.
            let col = s.column.as_str();
            let followed = match kind {
                "column" => matches!(col, "bars" | "mean" | "paired"),
                "grouped" => matches!(col, "scatter" | "lines"),
                "nested" => true,
                _ => false,
            };
            if !s.colors4 && followed {
                for st in &mut s.sets {
                    if st.err_color.is_empty() && !st.color.is_empty() {
                        st.err_color = st.color.clone();
                    }
                }
            }
            s.colors4 = true;
            let fit = |v: f64, lo: f64, hi: f64, d: f64| if v.is_finite() { v.clamp(lo, hi) } else { d };
            (s.width, s.height, s.font_size, s.cap) = (fit(s.width, 10.0, 1000.0, 80.0), fit(s.height, 10.0, 1000.0, 60.0), fit(s.font_size, 4.0, 96.0, 10.0), fit(s.cap, 0.0, 20.0, 3.0));
            (s.elev, s.azim, s.levels, s.offset) = (fit(s.elev, -90.0, 90.0, 28.0), fit(s.azim, -360.0, 360.0, -60.0), s.levels.min(200), fit(s.offset, 0.0, 1e12, 0.0));
            s.notes.truncate(500);
            s.order.truncate(1000);
            for a in [&mut s.x, &mut s.y, &mut s.y2, &mut s.z] {
                a.break_ratio = a.break_ratio.filter(|r| r.is_finite()).map(|r| r.clamp(0.1, 0.9));
                a.break_step = a.break_step.filter(|v| v.is_finite() && *v > 0.0);
            }
            s.subtitle = s.subtitle.chars().take(300).collect();
            s.row_order.truncate(100_000);
            s.row_hide.truncate(100_000);
            if !matches!(s.whiskers.as_str(), "" | "tukey" | "p10" | "p5" | "p1") {
                s.whiskers.clear();
            }
            if !matches!(s.arrange.as_str(), "" | "sets") {
                s.arrange.clear();
            }
            s.bar_width = s.bar_width.filter(|v| v.is_finite()).map(|v| v.clamp(20.0, 200.0));
            if !matches!(s.bar_labels.as_str(), "" | "mean" | "n" | "meann") {
                s.bar_labels.clear();
            }
            for st in &mut s.sets {
                if !matches!(st.axis, 0 | 3 | 4) {
                    st.axis = 0;
                }
            }
            s.bw = s.bw.filter(|v| v.is_finite()).map(|v| v.clamp(0.1, 10.0));
            s.overlap = s.overlap.filter(|v| v.is_finite()).map(|v| v.clamp(0.0, 1.0));
            if !matches!(s.margin.as_str(), "" | "box" | "kde") {
                s.margin.clear();
            }
            s.under_table = s.under_table.split(',').filter(|r| matches!(*r, "n" | "mean" | "sd" | "sem" | "median" | "ci")).collect::<Vec<_>>().join(",");
            s.group_gap = s.group_gap.filter(|v| v.is_finite()).map(|v| v.clamp(0.0, 80.0));
            for a in [&mut s.x, &mut s.y, &mut s.y2, &mut s.z] {
                // 0.6.36 (#147): "eng" and "pi" too (the engine draws them since 0.6.15; this list had not been told)
                if !matches!(a.format.as_str(), "" | "plain" | "sci" | "frac" | "pct" | "thou" | "eng" | "pi") {
                    a.format.clear();
                }
                a.minor_count = a.minor_count.filter(|n| *n > 0).map(|n| n.min(20));
                a.minor_step = a.minor_step.filter(|v| v.is_finite() && *v > 0.0);
            }
            if !matches!(s.x_angle.as_str(), "" | "0" | "30" | "45" | "90") {
                s.x_angle.clear();
            }
            for z in [&mut s.title_size, &mut s.axis_title_size, &mut s.tick_size, &mut s.legend_size, &mut s.sig_size] {
                *z = fit(*z, 0.0, 96.0, 0.0);
            }
            for z in [&mut s.axis_width, &mut s.tick_length, &mut s.tick_width, &mut s.minor_length, &mut s.minor_width] {
                *z = fit(*z, 0.0, 20.0, 0.0);
            }
            let lg = &mut s.legend;  // 0.4.81 (#96)
            if !matches!(lg.loc.as_str(), "best" | "upper left" | "upper right" | "lower left" | "lower right" | "outside" | "custom") {
                lg.loc = "best".into();
            }
            clip(&mut lg.title, 200);
            lg.cols = lg.cols.min(6);
            lg.frame_width = fit(lg.frame_width, 0.0, 20.0, 0.0);
            lg.fill_alpha = fit(lg.fill_alpha, 0.0, 1.0, 0.0);
            lg.x = fit(lg.x, -50.0, 150.0, 0.0);
            lg.y = fit(lg.y, -50.0, 150.0, 0.0);
            clip(&mut lg.frame_color, 20);
            clip(&mut lg.fill, 20);
            lg.entries.truncate(200);
            lg.more.truncate(5);
            for b in &mut lg.more {
                if !matches!(b.loc.as_str(), "best" | "upper left" | "upper right" | "lower left" | "lower right" | "outside" | "custom") {
                    b.loc = "upper right".into();
                }
                clip(&mut b.title, 200);
                b.cols = b.cols.min(6);
                b.frame_width = fit(b.frame_width, 0.0, 20.0, 0.0);
                b.fill_alpha = fit(b.fill_alpha, 0.0, 1.0, 0.0);
                b.x = fit(b.x, -50.0, 150.0, 0.0);
                b.y = fit(b.y, -50.0, 150.0, 0.0);
                clip(&mut b.frame_color, 20);
                clip(&mut b.fill, 20);
            }
            let groups = lg.more.len() as u32;
            for e in &mut lg.entries {
                clip(&mut e.key, 200);
                clip(&mut e.text, 200);
                if e.group > groups {
                    e.group = 0;  // its legend is gone: back to the main one
                }
            }
            lg.custom.truncate(50);
            for c in &mut lg.custom {
                if !matches!(c.kind.as_str(), "line" | "symbol" | "linesymbol" | "box" | "text") {
                    c.kind = "line".into();
                }
                if !matches!(c.line.as_str(), "solid" | "dashed" | "dotted" | "dashdot") {
                    c.line = "solid".into();
                }
                c.width = fit(c.width, 0.0, 20.0, 0.0);
                c.size = fit(c.size, 0.0, 40.0, 0.0);
                for (f, n) in [(&mut c.id, 20), (&mut c.text, 200), (&mut c.color, 20), (&mut c.edge, 20), (&mut c.symbol, 20), (&mut c.pattern, 20)] {
                    clip(f, n);
                }
            }
            let mut ids = std::collections::BTreeSet::new();
            lg.custom.retain(|c| !c.id.is_empty() && ids.insert(c.id.clone()));  // an entry needs its own id
            if !matches!(s.cbar_loc.as_str(), "" | "left" | "right" | "top" | "bottom" | "none" | "inside-ur" | "inside-ul" | "inside-lr" | "inside-ll") {
                s.cbar_loc.clear();
            }
            s.cbar_pad = fit(s.cbar_pad, -30.0, 30.0, 0.0);
            s.cbar_tick_length = fit(s.cbar_tick_length, 0.0, 20.0, 0.0);
            s.cbar_tick_width = fit(s.cbar_tick_width, 0.0, 20.0, 0.0);
            s.cbar_line_width = fit(s.cbar_line_width, 0.0, 20.0, 0.0);
            s.cbar_min = s.cbar_min.filter(|v| v.is_finite());
            s.cbar_max = s.cbar_max.filter(|v| v.is_finite());
            for e in [&mut s.cbar_over, &mut s.cbar_under] {
                if !matches!(e.as_str(), "" | "hide" | "colour") {
                    e.clear();
                }
            }
            if s.cbar_ends != "tri" {
                s.cbar_ends.clear();
            }
            if !matches!(s.cbar_tick_dir.as_str(), "" | "in" | "out" | "inout") {
                s.cbar_tick_dir.clear();
            }
            if !matches!(s.cbar_orient.as_str(), "" | "horizontal" | "vertical") {
                s.cbar_orient.clear();
            }
            s.grid_width = fit(s.grid_width, 0.0, 20.0, 0.0);
            s.minor_grid_width = fit(s.minor_grid_width, 0.0, 20.0, 0.0);
            s.grid_alpha = fit(s.grid_alpha, 0.0, 1.0, 0.0);
            clip(&mut s.grid_color, 32);
            s.sides.clean();
            s.mine.retain(|k| !k.is_empty() && k.len() <= 40);
            s.mine.dedup();
            s.mine.truncate(400); // 0.4.78 (#91): data sets' own entries too ("sets.<n>.<key>")
            s.cbar_length = fit(s.cbar_length, 0.0, 100.0, 0.0);
            s.cbar_width = fit(s.cbar_width, 0.0, 50.0, 0.0);
            clip(&mut s.cbar_title, 200);
            clip(&mut s.mplstyle, 65536);
            clip(&mut s.mplstyle_name, 200);
            {
                let l = &mut s.set_look;
                for a in [&mut l.alpha, &mut l.edge_alpha, &mut l.marker_alpha, &mut l.marker_edge_alpha] {
                    *a = a.filter(|a| a.is_finite()).map(|a| a.clamp(0.0, 1.0));
                }
                clip(&mut l.err_color, 32);
            }
            for st in &mut s.sets {
                (st.size, st.width) = (fit(st.size, 0.0, 60.0, 6.0), fit(st.width, 0.0, 20.0, 1.0));
                if !st.pattern.is_empty() && !PATTERNS.contains(&st.pattern.as_str()) {
                    st.pattern.clear();
                }
                clip(&mut st.pattern_color, 32);
                st.pattern_width = st.pattern_width.filter(|w| w.is_finite()).map(|w| w.clamp(0.1, 5.0));
                for a in [&mut st.alpha, &mut st.edge_alpha, &mut st.marker_alpha, &mut st.marker_edge_alpha, &mut st.pattern_alpha] {
                    *a = a.filter(|a| a.is_finite()).map(|a| a.clamp(0.0, 1.0));
                }
                // 0.4.2 (#42, #43): symbols had no fill switch of their own (they followed the bars'), and an automatic
                // symbol border followed the symbol's colour. Older graphs keep their look: both are copied once.
                if !s.colors3 {
                    if !st.filled {
                        st.marker_filled = Some(false);
                    }
                    if st.marker_edge.is_empty() && !st.color.is_empty() {
                        st.marker_edge = st.color.clone();
                    }
                }
                // 0.3.21 (#38): until now a bar's fill and border followed the data set's colour when not set; they now
                // follow the scheme. Graphs saved before keep their look: the colour is copied into fill and border once.
                if !s.colors2 && !st.color.is_empty() {
                    if st.fill.is_empty() {
                        st.fill = st.color.clone();
                    }
                    if st.edge.is_empty() {
                        st.edge = st.color.clone();
                    }
                }
            }
            s.colors2 = true;
            s.colors3 = true;
        }
        let gids: Vec<u32> = self.graphs.iter().map(|g| g.id).collect();
        for l in &mut self.layouts {
            l.items.retain(|i| i.kind != "graph" || gids.contains(&i.graph));
            (l.width, l.height) = (l.width.clamp(20.0, 2000.0), l.height.clamp(20.0, 2000.0));
        }
        let top = self.tables.iter().map(|t| t.id).chain(self.graphs.iter().map(|g| g.id)).chain(self.analyses.iter().map(|a| a.id)).chain(self.layouts.iter().map(|l| l.id)).max().unwrap_or(0);
        self.next_id = self.next_id.max(top.saturating_add(1)).min(ID_LIMIT);
    }
    /// Cells in all the tables (for the undo budget).
    pub fn cells(&self) -> usize {
        self.tables.iter().map(|t| t.rows * t.width()).sum()
    }
    pub fn from_json(text: &str) -> Result<Self, String> {
        let mut p: Project = serde_json::from_str(text).map_err(|e| e.to_string())?;
        if p.format > FORMAT {
            return Err("it was saved by a newer Datum Plot; update the app to open it".into());
        }
        p.format = FORMAT;
        p.normalize();
        Ok(p)
    }
}

/// Shortens text to at most `n` bytes without cutting a letter in two (`String::truncate` panics there).
pub(crate) fn clip(s: &mut String, n: usize) {
    if s.len() > n {
        let mut i = n;
        while !s.is_char_boundary(i) {
            i -= 1;
        }
        s.truncate(i);
    }
}
