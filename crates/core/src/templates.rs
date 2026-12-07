//! Sample projects for the Home page: real-looking data and a ready graph.
use crate::model::*;
use serde::Serialize;

#[derive(Serialize)]
pub struct Tpl {
    pub id: &'static str,
    /// The heading it sits under in Home › Samples (0.3.13), in the order of `GROUPS`.
    pub group: &'static str,
    pub name: &'static str,
    pub desc: &'static str,
    /// Mean points of the first data set (x, y), scaled 0–1, for the tile's picture.
    pub dots: Vec<(f64, f64)>,
}

/// Repeatable "noise" so the samples look like measurements and never change.
fn jitter(seed: &mut u64, size: f64) -> f64 {
    *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    ((*seed >> 33) as f64 / (1u64 << 31) as f64 - 0.5) * 2.0 * size
}
fn round(v: f64, d: i32) -> f64 {
    let k = 10f64.powi(d);
    (v * k).round() / k
}

/// A table from X values and, per data set, a model curve with replicate noise.
/// `titles`: table name, X title, X units, Y title, Y units.
fn table(titles: [&str; 5], xs: &[f64], sets: &[(&str, &dyn Fn(f64) -> f64)], reps: usize, noise: f64, digits: i32) -> Table {
    let mut seed = 7u64;
    let mut cols = vec![xs.iter().map(|&v| Some(v)).collect::<Vec<_>>()];
    for (_, f) in sets {
        for _ in 0..reps {
            cols.push(xs.iter().map(|&v| Some(round(f(v) * (1.0 + jitter(&mut seed, noise)), digits))).collect());
        }
    }
    let mut t = Table {
        name: titles[0].into(), x_title: titles[1].into(), x_units: titles[2].into(), y_title: titles[3].into(), y_units: titles[4].into(), rows: xs.len().max(12),
        sets: sets.iter().map(|(n, _)| DataSet { title: (*n).into(), entry: Entry::Replicates, reps, ..Default::default() }).collect(), cols, ..Default::default()
    };
    t.normalize();
    t
}

/// The samples, grouped under the headings of `GROUPS` (in that order) for Home › Samples.
pub fn list() -> Vec<Tpl> {
    let mut l = all();
    l.sort_by_key(|t| GROUPS.iter().position(|g| *g == t.group).unwrap_or(GROUPS.len()));
    l
}

fn all() -> Vec<Tpl> {
    let dots = |id: &str| {
        let p = build(Some(id)).unwrap();
        let t = &p.tables[0];
        let (xc, yc) = if t.kind == "multi" { (1, t.width() - 1) } else { (0, 1) };
        if t.kind == "survival" {
            let tmax = (0..t.rows).filter_map(|r| t.get(r, 0)).fold(1e-9f64, f64::max);
            let mut pts: Vec<(f64, f64)> = (0..t.rows).filter_map(|r| Some((t.get(r, 0)?, t.get(r, 1)?))).collect();
            pts.sort_by(|a, b| a.0.total_cmp(&b.0));
            let (mut s, mut out, n) = (1.0, vec![(0.0, 1.0)], pts.len());
            for (i, (x, e)) in pts.iter().enumerate() {
                if *e == 1.0 { s *= 1.0 - 1.0 / (n - i) as f64; }
                out.push((x / tmax, s));
            }
            return out;
        }
        if t.kind == "matrix" {
            let mid = t.sets.len() / 2;
            let v: Vec<f64> = (0..t.rows).filter_map(|r| t.get(r, 1 + mid)).collect();
            let (lo, hi) = v.iter().fold((f64::MAX, f64::MIN), |a, &b| (a.0.min(b), a.1.max(b)));
            return v.iter().enumerate().map(|(i, &z)| (i as f64 / (v.len() - 1).max(1) as f64, (z - lo) / (hi - lo).max(1e-9))).collect();
        }
        if t.kind != "xy" && t.kind != "multi" {
            let means: Vec<f64> = t.spans().iter().map(|&(c, _)| { let v: Vec<f64> = (0..t.rows).filter_map(|r| t.get(r, c)).collect(); v.iter().sum::<f64>() / v.len().max(1) as f64 }).collect();
            let top = means.iter().fold(0f64, |a, b| a.max(*b));
            return means.iter().enumerate().map(|(i, m)| (i as f64 / (means.len() - 1).max(1) as f64, m / top.max(1e-9))).collect();
        }
        let pts: Vec<(f64, f64)> = (0..t.rows).filter_map(|r| { let x = t.get(r, xc)?; let ys: Vec<f64> = (yc..yc + t.sets[0].width()).filter_map(|c| t.get(r, c)).collect(); (!ys.is_empty()).then(|| (x, ys[0])) }).collect();
        let log = p.graphs[0].settings.x.scale == "log";
        let fx = |x: f64| if log { x.log10() } else { x };
        let (x0, x1) = pts.iter().fold((f64::MAX, f64::MIN), |a, p| (a.0.min(fx(p.0)), a.1.max(fx(p.0))));
        let (y0, y1) = pts.iter().fold((f64::MAX, f64::MIN), |a, p| (a.0.min(p.1), a.1.max(p.1)));
        let y0 = if y1 > 0.0 { y0.min(0.0) } else { y0 };
        pts.iter().map(|p| ((fx(p.0) - x0) / (x1 - x0).max(1e-9), (p.1 - y0) / (y1 - y0).max(1e-9))).collect()
    };
    vec![
        Tpl { id: "growth", group: "Curves and regression", name: "Growth curve", desc: "Optical density over time, two strains in triplicate.", dots: dots("growth") },
        Tpl { id: "standard", group: "Curves and regression", name: "Standard curve", desc: "Absorbance of standards entered as mean, SD and N.", dots: dots("standard") },
        Tpl { id: "dose", group: "Curves and regression", name: "Dose-response", desc: "Response to two compounds on a log concentration axis.", dots: dots("dose") },
        Tpl { id: "modulus", group: "Curves and regression", name: "Tensile test", desc: "Stress–strain of two alloys; the modulus is a linear fit of the elastic region.", dots: dots("modulus") },
        Tpl { id: "arrhenius", group: "Curves and regression", name: "Arrhenius", desc: "Rate constants at six temperatures; the analysis gives the activation energy.", dots: dots("arrhenius") },
        Tpl { id: "groups", group: "Comparing groups", name: "Compare groups", desc: "Yield strength after three heat treatments: one-way ANOVA with Tukey's test.", dots: dots("groups") },
        Tpl { id: "weibull", group: "Survival and reliability", name: "Weibull strength", desc: "Fracture strength of two ceramics, 20 bars each: Weibull modulus and characteristic strength.", dots: dots("weibull") },
        Tpl { id: "twoway", group: "Comparing groups", name: "Two factors", desc: "Strength of three alloys as received and aged: two-way ANOVA with grouped bars.", dots: dots("twoway") },
        Tpl { id: "counts", group: "Comparing groups", name: "Pass or fail", desc: "Specimens that passed or failed inspection with two coating processes: Fisher's exact test and relative risk.", dots: dots("counts") },
        Tpl { id: "phases", group: "Comparing groups", name: "Phase fractions", desc: "Point counts of the phases in annealed and quenched steel: pie charts and fractions with 95% CIs.", dots: dots("phases") },
        Tpl { id: "hardness", group: "Curves and regression", name: "Many variables", desc: "Hardness of 24 steels from their carbon content and tempering temperature: multiple regression.", dots: dots("hardness") },
        Tpl { id: "corrosion", group: "Survival and reliability", name: "Time to failure", desc: "Hours to failure of coated and bare specimens in a salt-spray test stopped at 1000 h: Kaplan-Meier curves and the log-rank test.", dots: dots("corrosion") },
        Tpl { id: "batches", group: "Comparing groups", name: "Batches", desc: "Strength of specimens from three batches of each of three suppliers: a nested one-way ANOVA with batches as subgroups.", dots: dots("batches") },
        Tpl { id: "spectrum", group: "Signals, thermal analysis and worksheets", name: "Spectrum peaks", desc: "A Raman-like spectrum with three overlapping bands on a curved background: peak positions, widths and areas from a Gaussian fit.", dots: dots("spectrum") },
        Tpl { id: "worksheet", group: "Signals, thermal analysis and worksheets", name: "Worksheet", desc: "Cooling of a sample: time, temperature and its SD in free columns, with a formula column giving kelvin.", dots: dots("worksheet") },
        Tpl { id: "hardmap", group: "Maps, 3D and special graphs", name: "Hardness map", desc: "Hardness measured on a grid across a weld: a contour map, a 3D surface and a 2D Gaussian surface fit.", dots: dots("hardmap") },
        Tpl { id: "dsc", group: "Signals, thermal analysis and worksheets", name: "DSC peak", desc: "A melting peak on a sloping baseline: onset and peak temperatures, and the enthalpy from the area.", dots: dots("dsc") },
        Tpl { id: "tga", group: "Signals, thermal analysis and worksheets", name: "TGA steps", desc: "Mass loss of a filled polymer in two steps: onsets, the temperatures of fastest loss and the residue.", dots: dots("tga") },
        Tpl { id: "fatigue", group: "Curves and regression", name: "S–N curve", desc: "Stress against cycles to failure for an aluminium alloy, with run-outs: a Basquin fit and the fatigue strength at 10⁷ cycles.", dots: dots("fatigue") },
        Tpl { id: "trial", group: "Survival and reliability", name: "Survival study", desc: "Months to relapse of 20 patients on each of two treatments, followed for up to 36 months: Kaplan-Meier curves, log-rank test and hazard ratio.", dots: dots("trial") },
        Tpl { id: "agreement", group: "Medical tests", name: "Method comparison", desc: "Blood glucose of 30 patients by a lab analyser and a bedside meter: Bland-Altman bias and limits of agreement.", dots: dots("agreement") },
        Tpl { id: "diagnostic", group: "Medical tests", name: "Diagnostic test", desc: "A biomarker in 30 healthy people and 30 patients: the ROC curve, its AUC and the best cut-off.", dots: dots("diagnostic") },
        Tpl { id: "surface", group: "Maps, 3D and special graphs", name: "Response surface", desc: "Process yield over a grid of temperatures and times: a contour map and a quadratic surface fit locating the best settings.", dots: dots("surface") },
        Tpl { id: "ternary", group: "Maps, 3D and special graphs", name: "Composition triangle", desc: "Copper, nickel and zinc shares of 18 alloy samples on a ternary graph; switch Graph Style to Bubble to see hardness as bubble size.", dots: dots("ternary") },
        Tpl { id: "dates", group: "Curves and regression", name: "Readings over time", desc: "Weekly dissolved-oxygen readings at two river sites through a season, on a date axis, with a trend line per day.", dots: dots("dates") },
        Tpl { id: "polar", group: "Maps, 3D and special graphs", name: "Polar pattern", desc: "The radiation pattern of two antennas, gain against angle, on a polar graph.", dots: dots("polar") },
        Tpl { id: "peaks3d", group: "3D graphs", name: "Two peaks surface", desc: "Heights of a machined part on a grid: a lit 3D surface with its contours shadowed on the floor and walls.", dots: dots("peaks3d") },
        Tpl { id: "wafer", group: "3D graphs", name: "Wafer thickness", desc: "Thickness measured at 61 scattered points of a silicon wafer: a 3D surface drawn through the points.", dots: dots("wafer") },
        Tpl { id: "model3d", group: "3D graphs", name: "Model and measurement", desc: "Measured and modelled temperatures over a plate: two surfaces that cross, best seen in Graph › 3D View.", dots: dots("model3d") },
        Tpl { id: "toolpath", group: "3D graphs", name: "Tool path", desc: "The path of a milling tool spiralling down into a pocket, as a 3D line coloured by time.", dots: dots("toolpath") },
        Tpl { id: "yield3d", group: "3D graphs", name: "Yield by temperature and catalyst", desc: "Yield of three catalysts at four temperatures, three runs each: 3D bars of the means.", dots: dots("yield3d") },
        Tpl { id: "comp3d", group: "3D graphs", name: "Composition and hardness", desc: "Carbon, chromium and molybdenum of 40 tool steels in a 3D scatter, coloured by their hardness.", dots: dots("comp3d") },
        Tpl { id: "fit3d", group: "3D graphs", name: "Fitted response surface", desc: "Weld strength over welding current and speed: a 3D wireframe with the fitted quadratic surface over it.", dots: dots("fit3d") },
        Tpl { id: "spectra3d", group: "3D graphs", name: "Spectra over time", desc: "Infrared spectra taken every 5 minutes as a reaction runs: a 3D waterfall, one band falling and one rising.", dots: dots("spectra3d") },
    ]
}

/// A new project: blank (None) or one of the samples.
/// The headings of Home › Samples, in order.
pub const GROUPS: [&str; 7] = ["Curves and regression", "Comparing groups", "Survival and reliability", "Medical tests", "Signals, thermal analysis and worksheets", "Maps, 3D and special graphs", "3D graphs"];

pub fn build(id: Option<&str>) -> Option<Project> {
    let mut p = Project::new("Project1");
    let g = GraphSettings::default();
    match id {
        None | Some("xy") => {
            p.add_table(Table::default(), Some(g));
        }
        Some("growth") => {
            let xs: Vec<f64> = (0..=12).map(|h| h as f64 * 2.0).collect();
            let wt = |t: f64| 0.05 + 1.6 / (1.0 + (-(t - 9.0) / 2.0).exp());
            let mu = |t: f64| 0.05 + 1.1 / (1.0 + (-(t - 12.0) / 2.6).exp());
            let t = table(["Growth", "Time", "h", "OD600", ""], &xs, &[("Wild type", &wt), ("Mutant", &mu)], 3, 0.06, 3);
            p.name = "Growth curve".into();
            p.info = Info { title: "Growth curve".into(), experiment: "Growth of wild type and mutant strains in LB at 37 °C, OD600 every 2 hours, three biological replicates.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { error: "sd".into(), ..g }));
        }
        Some("standard") => {
            let xs = [0.0, 5.0, 10.0, 25.0, 50.0, 75.0, 100.0];
            let mut t = Table { name: "Standards".into(), x_title: "Concentration".into(), x_units: "µg/mL".into(), y_title: "Absorbance".into(), y_units: "A562".into(), rows: 12, ..Default::default() };
            t.sets = vec![DataSet { title: "BSA standard".into(), entry: Entry::MeanSdN, reps: 3, ..Default::default() }];
            let mut seed = 11u64;
            t.cols = vec![xs.iter().map(|&v| Some(v)).collect(), xs.iter().map(|&c| Some(round(0.095 + 0.0112 * c - 0.000021 * c * c, 3))).collect(),
                xs.iter().map(|_| Some(round(0.012 + jitter(&mut seed, 0.006), 3))).collect(), xs.iter().map(|_| Some(3.0)).collect()];
            t.normalize();
            p.name = "Standard curve".into();
            p.info = Info { title: "BCA protein assay".into(), experiment: "BSA standards read at 562 nm, each in triplicate (entered as mean, SD and N).".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { line: false, ..g }));
        }
        Some("dose") => {
            let xs = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0];
            let hill = |ec: f64, top: f64, h: f64| move |x: f64| 2.0 + (top - 2.0) / (1.0 + (ec / x).powf(h));
            let (a, b) = (hill(8.0, 98.0, 1.1), hill(60.0, 85.0, 0.9));
            let t = table(["Dose-response", "Concentration", "nM", "Response", "% of max"], &xs, &[("Compound A", &a), ("Compound B", &b)], 3, 0.05, 1);
            p.name = "Dose-response".into();
            p.info = Info { title: "Dose-response".into(), experiment: "Response of cells to compounds A and B, nine concentrations in triplicate. Analyze › IC50 / EC50 fits each curve and gives its EC50 with a 95% confidence interval.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: false, x: Axis { scale: "log".into(), ..Axis::default() }, ..g }));
            // 0.4.11 (B38): the fitted curves and their EC50s
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "EC50 · Dose-response".into(), kind: "ic50".into(), sets: vec![], options: serde_json::json!({ "direction": "auto", "model": "4", "unit": "nM", "compare": true }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("modulus") => {
            let xs: Vec<f64> = (0..=14).map(|i| i as f64 / 1000.0).collect();
            // Elastic up to ~0.4 % strain, then work hardening (stress in MPa).
            let curve = |e_mod: f64, ys: f64| move |e: f64| if e <= ys / e_mod { e_mod * e } else { ys + 0.25 * e_mod * (e - ys / e_mod).powf(0.6) * 0.08 };
            let (a, b) = (curve(205_000.0, 760.0), curve(70_000.0, 270.0));
            let t = table(["Tensile", "Strain", "", "Stress", "MPa"], &xs, &[("Steel", &a), ("Aluminium", &b)], 2, 0.012, 1);
            p.name = "Tensile test".into();
            p.info = Info { title: "Tensile test".into(), experiment: "Engineering stress against strain for a steel and an aluminium alloy, two specimens each. The elastic modulus is the slope of a straight line fitted from 0 to 0.003 strain (here in MPa; divide by 1000 for GPa).".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: false, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Elastic modulus".into(), kind: "linear".into(), sets: vec![],
                options: serde_json::json!({ "model": "line", "xmin": 0, "xmax": 0.003, "points": "each", "compare": true, "bands": "ci", "label": true }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
            let tid = p.take_id();
            p.analyses.push(Analysis { id: tid, table: id, name: "Tensile properties".into(), kind: "tensile".into(), sets: vec![], options: serde_json::json!({ "strain": "abs", "offset": 0.2 }) });
        }
        Some("groups") => {
            let mut seed = 5u64;
            let groups = [("As cast", 212.0, 14.0), ("T4 (solution treated)", 236.0, 12.0), ("T6 (aged)", 268.0, 15.0)];
            let mut t = Table::column(3);
            t.name = "Heat treatment".into();
            t.y_title = "Yield strength".into();
            t.y_units = "MPa".into();
            for (k, (name, mean, sd)) in groups.iter().enumerate() {
                t.sets[k].title = (*name).into();
                t.cols[k + 1] = (0..t.rows).map(|r| (r < 8).then(|| round(mean + jitter(&mut seed, sd * 1.7), 1))).collect();
            }
            p.name = "Compare groups".into();
            p.info = Info { title: "Heat treatment".into(), experiment: "Yield strength of an aluminium alloy as cast, after solution treatment (T4) and after ageing (T6), eight tensile specimens each. One-way ANOVA with Tukey's multiple comparisons; the stars on the graph come from the analysis.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "scatter".into(), points: "each".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "One-way ANOVA".into(), kind: "anova".into(), sets: vec![], options: serde_json::json!({ "anova": "ordinary", "posthoc": "tukey", "brackets": "sig" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("twoway") => {
            let mut seed = 13u64;
            let mut t = Table::grouped(3, 2);
            t.name = "Alloys".into();
            t.y_title = "Yield strength".into();
            t.y_units = "MPa".into();
            t.row_titles = vec!["6061".into(), "7075".into(), "2024".into()];
            t.normalize();
            let base = [[150.0, 276.0], [210.0, 503.0], [175.0, 345.0]];
            for (k, name) in ["As received", "Aged (T6)"].iter().enumerate() {
                t.sets[k].title = (*name).into();
                for j in 0..3 {
                    t.cols[1 + 3 * k + j] = (0..t.rows).map(|r| base.get(r).map(|b| round(b[k] * (1.0 + jitter(&mut seed, 0.04)), 0))).collect();
                }
            }
            p.name = "Two factors".into();
            p.info = Info { title: "Alloy and heat treatment".into(), experiment: "Yield strength of three aluminium alloys as received and after ageing, three specimens each. Two-way ANOVA: does ageing help, does the alloy matter, and does ageing help every alloy equally (interaction)? Šidák comparisons within each alloy give the stars.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "bars".into(), points: "each".into(), legend: Legend { show: true, loc: "upper left".into(), ..Default::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Two-way ANOVA".into(), kind: "twoway".into(), sets: vec![], options: serde_json::json!({ "posthoc": "sidak", "compare": "rows", "rowname": "Alloy", "colname": "Treatment", "brackets": "sig" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("counts") => {
            let mut t = Table::contingency(2, 2);
            t.name = "Inspection".into();
            t.row_titles = vec!["Old coating".into(), "New coating".into()];
            t.sets[0].title = "Failed".into();
            t.sets[1].title = "Passed".into();
            t.normalize();
            t.cols[1] = vec![Some(14.0), Some(5.0), None];
            t.cols[2] = vec![Some(36.0), Some(45.0), None];
            t.normalize();
            p.name = "Pass or fail".into();
            p.info = Info { title: "Coating inspection".into(), experiment: "50 specimens coated with each process were inspected for cracks. Fisher's exact test asks whether the failure rate differs; the relative risk says by how much.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "percent".into(), points: "mean".into(), error: "none".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Fisher's exact test".into(), kind: "contingency".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("phases") => {
            let mut t = Table::parts(4, 2);
            t.name = "Phases".into();
            t.y_title = "Points counted".into();
            t.row_titles = vec!["Ferrite".into(), "Pearlite".into(), "Martensite".into(), "Retained austenite".into()];
            t.sets[0].title = "Annealed".into();
            t.sets[1].title = "Quenched".into();
            t.cols[1] = vec![Some(610.0), Some(390.0), Some(0.0), Some(0.0)];
            t.cols[2] = vec![Some(35.0), Some(0.0), Some(885.0), Some(80.0)];
            t.normalize();
            p.name = "Phase fractions".into();
            p.info = Info { title: "Phase fractions".into(), experiment: "Point counting (1000 grid points) on micrographs of a steel annealed and quenched. Fractions of total give each phase's share with a 95% confidence interval.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "pie".into(), points: "mean".into(), error: "none".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Fractions of total".into(), kind: "parts".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("hardness") => {
            let mut seed = 5u64;
            let mut t = Table::multi(3, 24);
            t.name = "Steels".into();
            for (k, n) in ["Carbon", "Tempering", "Hardness"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            for r in 0..24 {
                let (c, temp) = (0.2 + 0.1 * (r % 6) as f64, 200.0 + 100.0 * (r / 6) as f64);
                t.row_titles[r] = format!("S{}", r + 1);
                t.cols[1][r] = Some(round(c + jitter(&mut seed, 0.01), 3));
                t.cols[2][r] = Some(temp);
                t.cols[3][r] = Some(round(330.0 + 520.0 * c - 0.55 * temp + jitter(&mut seed, 18.0), 0));
            }
            t.y_title = "Hardness".into();
            t.y_units = "HV".into();
            p.name = "Many variables".into();
            p.info = Info { title: "Hardness of tempered steels".into(), experiment: "Vickers hardness of 24 quenched steels with six carbon contents (wt%), tempered at four temperatures (°C). Multiple regression gives the effect of each on the hardness, holding the other constant.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { points: "each".into(), sets: vec![SetStyle::default(), SetStyle { show: false, ..Default::default() }], ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Multiple regression".into(), kind: "multireg".into(), sets: vec![], options: serde_json::json!({ "y": 2, "model": "linear" }) });
        }
        Some("corrosion") => {
            let mut seed = 11u64;
            let mut t = Table::survival(2);
            t.name = "Failures".into();
            t.x_title = "Time".into();
            t.x_units = "h".into();
            t.rows = 28;
            t.normalize();
            for (k, (name, scale)) in [("Bare", 380.0), ("Coated", 900.0)].iter().enumerate() {
                t.sets[k].title = (*name).into();
                for i in 0..14 {
                    let u: f64 = 0.5 + jitter(&mut seed, 0.48);
                    let h = round(scale * (-(1.0 - u).ln()).powf(1.0 / 1.8), 0);
                    let r = k * 14 + i;
                    t.cols[0][r] = Some(h.min(1000.0));
                    t.cols[k + 1][r] = Some(if h < 1000.0 { 1.0 } else { 0.0 });
                }
            }
            p.name = "Time to failure".into();
            p.info = Info { title: "Salt-spray corrosion".into(), experiment: "Hours until the first pit on 14 bare and 14 coated steel specimens in a salt-spray cabinet. The test stopped at 1000 h, so specimens still intact then are censored (0). Kaplan-Meier curves and the log-rank test compare the two.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { error: "none".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Survival analysis".into(), kind: "survival".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("batches") => {
            let mut seed = 21u64;
            let mut t = Table::nested(3, 3);
            t.name = "Specimens".into();
            t.y_title = "Tensile strength".into();
            t.y_units = "MPa".into();
            t.rows = 5;
            t.normalize();
            for (k, (name, mean)) in [("Supplier A", 512.0), ("Supplier B", 548.0), ("Supplier C", 520.0)].iter().enumerate() {
                t.sets[k].title = (*name).into();
                for b in 0..3 {
                    let batch = mean + jitter(&mut seed, 9.0);
                    t.cols[1 + 3 * k + b] = (0..5).map(|_| Some(round(batch + jitter(&mut seed, 6.0), 0))).collect();
                }
            }
            p.name = "Batches".into();
            p.info = Info { title: "Strength by supplier".into(), experiment: "Five specimens from each of three batches from each of three suppliers. Specimens from one batch are not independent, so the nested ANOVA tests the suppliers against the spread between batches.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { error: "sd".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Nested ANOVA".into(), kind: "nested".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("weibull") => {
            let mut seed = 3u64;
            let mut t = Table::column(2);
            t.name = "Fracture strength".into();
            t.y_title = "Flexural strength".into();
            t.y_units = "MPa".into();
            t.rows = 20;
            t.normalize();
            for (k, (name, s0, m)) in [("Alumina", 380.0, 11.0), ("Zirconia", 910.0, 16.0)].iter().enumerate() {
                t.sets[k].title = (*name).into();
                t.cols[k + 1] = (0..20).map(|_| { let u: f64 = 0.5 + jitter(&mut seed, 0.49); Some(round(s0 * (-(1.0 - u).ln()).powf(1.0 / m), 0)) }).collect();
            }
            p.name = "Weibull strength".into();
            p.info = Info { title: "Weibull analysis".into(), experiment: "Four-point bending strength of alumina and zirconia bars, 20 each. The Weibull analysis gives the Weibull modulus m (scatter: higher is more reliable) and the characteristic strength σ0 (63.2 % fail below it).".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "box".into(), points: "each".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Weibull analysis".into(), kind: "weibull".into(), sets: vec![], options: serde_json::json!({ "method": "mle" }) });
        }
        Some("spectrum") => {
            let xs: Vec<f64> = (0..=300).map(|i| 200.0 + 2.0 * i as f64).collect();
            let band = |x: f64, a: f64, c: f64, w: f64| a * (-((x - c) / w).powi(2) / 2.0).exp();
            let mut seed = 17u64;
            let mut t = Table { name: "Spectrum".into(), x_title: "Raman shift".into(), x_units: "cm⁻¹".into(), y_title: "Intensity".into(), y_units: "counts".into(), rows: xs.len(),
                sets: vec![DataSet { title: "Sample".into(), entry: Entry::Replicates, reps: 1, ..Default::default() }], ..Default::default() };
            let f = |x: f64| 120.0 + 0.00012 * (x - 200.0).powi(2) + band(x, 900.0, 420.0, 9.0) + band(x, 520.0, 470.0, 14.0) + band(x, 640.0, 640.0, 11.0);
            t.cols = vec![xs.iter().map(|&v| Some(v)).collect(), xs.iter().map(|&v| Some(round(f(v) + jitter(&mut seed, 12.0), 0))).collect()];
            t.normalize();
            p.name = "Spectrum peaks".into();
            p.info = Info { title: "Raman bands".into(), experiment: "A spectrum with three bands on a curved fluorescence background. Peak analysis removes a polynomial baseline, finds the bands and fits them as Gaussians: position, width and area of each.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: true, points: "mean".into(), error: "none".into(), y: Axis { auto: true, ..Axis::default() }, sets: vec![SetStyle { symbol: "none".into(), width: 1.0, ..Default::default() }], ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Peak analysis".into(), kind: "peaks".into(), sets: vec![], options: serde_json::json!({ "baseline": "poly", "order": 2, "fit": "gauss" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("worksheet") => {
            let mut seed = 23u64;
            let mut t = Table::sheet(4);
            t.name = "Cooling".into();
            for (k, (title, role, units)) in [("Time", "x", "min"), ("Temperature", "", "°C"), ("SD", "yerr", "°C"), ("Temperature (K)", "skip", "K")].iter().enumerate() {
                t.sets[k] = DataSet { title: (*title).into(), role: (*role).into(), units: (*units).into(), reps: 1, ..Default::default() };
            }
            t.sets[1].comment = "Mean of three thermocouples".into();
            t.sets[3].formula = "B + 273.15".into();
            t.rows = 13;
            t.normalize();
            for r in 0..13 {
                let (m, temp) = (5.0 * r as f64, 22.0 + 180.0 * (-(5.0 * r as f64) / 14.0).exp());
                let v = round(temp + jitter(&mut seed, 1.5), 1);
                t.cols[1][r] = Some(m);
                t.cols[2][r] = Some(v);
                t.cols[3][r] = Some(round(1.2 + jitter(&mut seed, 0.6), 1));
                t.cols[4][r] = Some(round(v + 273.15, 2));
            }
            p.name = "Worksheet".into();
            p.info = Info { title: "Cooling curve".into(), experiment: "A hot sample cooling in air. In a worksheet each column has a role: Time is X, Temperature is Y with its SD as the error, and Temperature (K) is a formula column (B + 273.15) that is not plotted.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { line: true, error: "sd".into(), ..g }));
        }
        Some("hardmap") => {
            let mut seed = 29u64;
            let mut t = Table::matrix(21, 9);
            t.name = "Hardness map".into();
            t.x_title = "Distance across the weld".into();
            t.x_units = "mm".into();
            t.y_title = "Hardness".into();
            t.y_units = "HV".into();
            for (k, s) in t.sets.iter_mut().enumerate() {
                s.title = format!("{}", k as f64 * 1.5);
            }
            for r in 0..21 {
                let x = -10.0 + r as f64;
                t.cols[0][r] = Some(x);
                for k in 0..9 {
                    let y = k as f64 * 1.5;
                    t.cols[k + 1][r] = Some(round(210.0 + 95.0 * (-(x * x) / (2.0 * 3.2 * 3.2) - (y - 4.0).powi(2) / (2.0 * 4.5 * 4.5)).exp() + jitter(&mut seed, 4.0), 0));
                }
            }
            p.name = "Hardness map".into();
            p.info = Info { title: "Hardness across a weld".into(), experiment: "Vickers hardness on a 21 × 9 grid across a weld bead (X: distance from the weld centre line, Y: depth below the surface). The contour map shows the hard zone; a 2D Gaussian surface fit gives its centre, peak hardness and width.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "contour".into(), palette: "viridis".into(), width: 100.0, y: Axis { title: "Depth (mm)".into(), ..Axis::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Surface fit".into(), kind: "surface".into(), sets: vec![], options: serde_json::json!({ "model": "gauss" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("dsc") => {
            let xs: Vec<f64> = (0..=120).map(|i| 140.0 + 0.5 * i as f64).collect();
            let peak = |t: f64| -0.35 - 0.004 * (t - 140.0) - 2.4 * (-((t - 167.0) / 3.2).powi(2)).exp();
            let mut seed = 9u64;
            let mut t = Table { name: "DSC".into(), x_title: "Temperature".into(), x_units: "°C".into(), y_title: "Heat flow".into(), y_units: "W/g".into(), rows: xs.len(),
                sets: vec![DataSet { title: "Polymer melt".into(), entry: Entry::Replicates, reps: 1, ..Default::default() }], ..Default::default() };
            t.cols = vec![xs.iter().map(|&v| Some(v)).collect(), xs.iter().map(|&v| Some(round(peak(v) + jitter(&mut seed, 0.012), 4))).collect()];
            t.normalize();
            p.name = "DSC peak".into();
            p.info = Info { title: "DSC melting peak".into(), experiment: "Heat flow of a semicrystalline polymer heated at 10 K/min (endotherm down). Thermal analysis gives the extrapolated onset and the peak temperature, and the melting enthalpy: the area between the curve and a straight baseline divided by the heating rate (J/g).".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: true, points: "mean".into(), error: "none".into(), sets: vec![SetStyle { symbol: "none".into(), width: 1.4, ..Default::default() }], ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Thermal analysis".into(), kind: "thermal".into(), sets: vec![], options: serde_json::json!({ "mode": "dsc", "rate": 10, "direction": "down" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("tga") => {
            let xs: Vec<f64> = (0..=250).map(|i| 50.0 + 2.5 * i as f64).collect();
            let step = |t: f64, c: f64, w: f64| 1.0 / (1.0 + (-(t - c) / w).exp());
            let mut seed = 13u64;
            let mut t = Table { name: "TGA".into(), x_title: "Temperature".into(), x_units: "°C".into(), y_title: "Mass".into(), y_units: "mg".into(), rows: xs.len(),
                sets: vec![DataSet { title: "Filled polymer".into(), entry: Entry::Replicates, reps: 1, ..Default::default() }], ..Default::default() };
            t.cols = vec![xs.iter().map(|&v| Some(v)).collect(), xs.iter().map(|&v| Some(round(12.0 * (1.0 - 0.08 * step(v, 260.0, 9.0) - 0.55 * step(v, 445.0, 12.0)) + jitter(&mut seed, 0.004), 4))).collect()];
            t.normalize();
            p.name = "TGA steps".into();
            p.info = Info { title: "TGA of a filled polymer".into(), experiment: "Mass of a 12 mg sample heated at 10 K/min in nitrogen: moisture and additives leave first, then the polymer decomposes; the filler stays as residue. Thermal analysis (TGA) gives each step's onset, the temperature of fastest loss and the mass lost.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: true, points: "mean".into(), error: "none".into(), y: Axis { auto: true, ..Axis::default() }, sets: vec![SetStyle { symbol: "none".into(), width: 1.4, ..Default::default() }], ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Thermal analysis".into(), kind: "thermal".into(), sets: vec![], options: serde_json::json!({ "mode": "tga" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("fatigue") => {
            let mut seed = 19u64;
            let n = [2.0e4, 4.5e4, 8.0e4, 1.5e5, 3.2e5, 6.0e5, 1.1e6, 2.4e6, 5.0e6, 1.0e7, 1.0e7];
            let mut t = Table { name: "Fatigue".into(), x_title: "Cycles to failure".into(), y_title: "Stress amplitude".into(), y_units: "MPa".into(), rows: n.len(),
                sets: vec![DataSet { title: "7075-T6".into(), entry: Entry::Replicates, reps: 1, ..Default::default() }], ..Default::default() };
            t.cols = vec![n.iter().map(|&v| Some(v)).collect(), n.iter().enumerate().map(|(i, &v)| Some(round(if i >= 9 { 158.0 + 4.0 * (i - 9) as f64 } else { 1060.0 * v.powf(-0.122) * (1.0 + jitter(&mut seed, 0.03)) }, 0))).collect()];
            t.normalize();
            p.name = "S–N curve".into();
            p.info = Info { title: "Fatigue of 7075-T6".into(), experiment: "Fully reversed stress amplitude against cycles to failure. Two specimens did not fail by 10⁷ cycles (run-outs). The Basquin fit gives the fatigue strength at any life.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { points: "each".into(), line: false, x: Axis { scale: "log".into(), ..Axis::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "S–N curve".into(), kind: "sn".into(), sets: vec![], options: serde_json::json!({ "runout": 1.0e7, "at": "1e6, 1e7" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("arrhenius") => {
            let xs = [300.0, 325.0, 350.0, 375.0, 400.0, 425.0];
            let k = |ea: f64, a: f64| move |c: f64| a * (-ea / (8.314462618 * (c + 273.15))).exp();
            let (x, y) = (k(62_000.0, 4.0e7), k(85_000.0, 6.0e9));
            let t = table(["Rates", "Temperature", "°C", "Rate constant k", "1/s"], &xs, &[("Catalyst A", &x), ("Catalyst B", &y)], 3, 0.05, 6);
            p.name = "Arrhenius".into();
            p.info = Info { title: "Activation energy".into(), experiment: "Rate constants of a reaction on two catalysts at six temperatures, three runs each. The Arrhenius analysis fits ln(k) against 1/T.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: false, y: Axis { scale: "log".into(), ..Axis::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Activation energy".into(), kind: "arrhenius".into(), sets: vec![],
                options: serde_json::json!({ "tunit": "C", "eunit": "kJ/mol", "points": "each", "label": true }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("trial") => {
            let mut seed = 41u64;
            let mut t = Table::survival(2);
            t.name = "Patients".into();
            t.x_title = "Time to relapse".into();
            t.x_units = "months".into();
            t.rows = 40;
            t.normalize();
            for (k, (name, scale)) in [("Standard care", 16.0), ("New treatment", 34.0)].iter().enumerate() {
                t.sets[k].title = (*name).into();
                for i in 0..20 {
                    let u: f64 = 0.5 + jitter(&mut seed, 0.48);
                    let m = round(scale * (-(1.0 - u).ln()).powf(1.0 / 1.3), 1);
                    let follow = 36.0 - (i % 5) as f64 * 3.0; // patients who joined later are followed for less time
                    let r = k * 20 + i;
                    t.cols[0][r] = Some(m.min(follow));
                    t.cols[k + 1][r] = Some(if m < follow { 1.0 } else { 0.0 });
                }
            }
            p.name = "Survival study".into();
            p.info = Info { title: "Relapse-free survival".into(), experiment: "Months to relapse of 20 patients on standard care and 20 on a new treatment. Patients still free of relapse at their last visit are censored (0). Kaplan-Meier curves, the log-rank test and the hazard ratio compare the two arms.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { error: "none".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Survival analysis".into(), kind: "survival".into(), sets: vec![], options: serde_json::json!({}) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("agreement") => {
            let mut seed = 43u64;
            let mut t = Table::column(2);
            t.name = "Glucose".into();
            t.y_title = "Blood glucose".into();
            t.y_units = "mmol/L".into();
            t.rows = 30;
            t.normalize();
            t.sets[0].title = "Lab analyser".into();
            t.sets[1].title = "Bedside meter".into();
            for r in 0..30 {
                let v = round(4.0 + 12.0 * (0.5 + jitter(&mut seed, 0.5)), 1);
                t.cols[1][r] = Some(v);
                t.cols[2][r] = Some(round(v * 1.03 + 0.15 + jitter(&mut seed, 0.45), 1));
                t.row_titles[r] = format!("P{}", r + 1);
            }
            p.name = "Method comparison".into();
            p.info = Info { title: "Glucose meter against the lab".into(), experiment: "Blood glucose of 30 patients measured on the same sample by the laboratory analyser and by a bedside meter (paired by row). Bland-Altman analysis gives the bias, the 95% limits of agreement and a test for proportional bias; the plot is on the results sheet.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "paired".into(), points: "each".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Bland-Altman".into(), kind: "blandaltman".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("diagnostic") => {
            let mut seed = 47u64;
            let mut t = Table::column(2);
            t.name = "Biomarker".into();
            t.y_title = "Biomarker".into();
            t.y_units = "ng/mL".into();
            t.rows = 30;
            t.normalize();
            for (k, (name, mean)) in [("Healthy (controls)", 2.2), ("Patients (cases)", 4.1)].iter().enumerate() {
                t.sets[k].title = (*name).into();
                t.cols[k + 1] = (0..30).map(|_| Some(round(mean * (jitter(&mut seed, 0.42) + jitter(&mut seed, 0.42)).exp(), 2))).collect();
            }
            p.name = "Diagnostic test".into();
            p.info = Info { title: "Biomarker for diagnosis".into(), experiment: "A blood biomarker in 30 healthy people (controls) and 30 patients (cases). The ROC analysis gives the area under the curve with its 95% CI and the cut-off with the best sensitivity and specificity (Youden); the curve is on the results sheet.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "scatter".into(), points: "each".into(), ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "ROC curve".into(), kind: "roc".into(), sets: vec![], options: serde_json::json!({}) });
        }
        Some("surface") => {
            let mut seed = 53u64;
            let mut t = Table::matrix(9, 7);
            t.name = "Yield".into();
            t.x_title = "Temperature".into();
            t.x_units = "°C".into();
            t.y_title = "Yield".into();
            t.y_units = "%".into();
            for (k, s) in t.sets.iter_mut().enumerate() {
                s.title = format!("{}", 30 + 15 * k);
            }
            for r in 0..9 {
                let x = 60.0 + 5.0 * r as f64;
                t.cols[0][r] = Some(x);
                for k in 0..7 {
                    let y = 30.0 + 15.0 * k as f64;
                    t.cols[k + 1][r] = Some(round(88.0 - 0.045 * (x - 78.0).powi(2) - 0.004 * (y - 95.0).powi(2) + 0.002 * (x - 78.0) * (y - 95.0) + jitter(&mut seed, 0.8), 1));
                }
            }
            p.name = "Response surface".into();
            p.info = Info { title: "Process optimisation".into(), experiment: "Yield of a reaction run on a 9 × 7 grid of temperatures (X) and reaction times (Y, minutes). The contour map shows the best region; a quadratic surface fit gives its equation, from which the temperature and time of highest yield follow.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "contour".into(), palette: "viridis".into(), width: 100.0, y: Axis { title: "Time (min)".into(), ..Axis::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Surface fit".into(), kind: "surface".into(), sets: vec![], options: serde_json::json!({ "model": "quad" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("ternary") => {
            let mut seed = 59u64;
            let mut t = Table::multi(4, 18);
            t.name = "Alloys".into();
            for (k, n) in ["Copper", "Nickel", "Zinc", "Hardness"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            for r in 0..18 {
                let (cu, ni) = (55.0 + 25.0 * (0.5 + jitter(&mut seed, 0.5)), 5.0 + 20.0 * (0.5 + jitter(&mut seed, 0.5)));
                let zn = (100.0 - cu - ni).max(1.0);
                t.cols[1][r] = Some(round(cu, 1));
                t.cols[2][r] = Some(round(ni, 1));
                t.cols[3][r] = Some(round(zn, 1));
                t.cols[4][r] = Some(round(60.0 + 3.0 * ni + 0.8 * zn + jitter(&mut seed, 6.0), 0));
                t.row_titles[r] = format!("A{}", r + 1);
            }
            p.name = "Composition triangle".into();
            p.info = Info { title: "Copper–nickel–zinc alloys".into(), experiment: "The copper, nickel and zinc content (wt%) of 18 alloy samples and their Vickers hardness. The ternary graph places each sample by its three shares; as a bubble graph, hardness sets the bubble size.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "ternary".into(), height: 75.0, ..g }));
        }
        Some("dates") => {
            let start = crate::doc::days_from_civil(2026, 3, 2).unwrap(); // a Monday
            let xs: Vec<f64> = (0..26).map(|w| start + 7.0 * w as f64).collect();
            let up = |d: f64| 10.6 - 0.008 * (d - start); // warming water holds less oxygen
            let down = |d: f64| 9.9 - 0.019 * (d - start); // and less still below the outfall
            let mut t = table(["Oxygen", "Date", "", "Dissolved oxygen", "mg/L"], &xs, &[("Upstream", &up), ("Downstream", &down)], 1, 0.03, 2);
            t.x_format = "date".into();
            p.name = "Readings over time".into();
            p.info = Info { title: "River monitoring".into(), experiment: "Dissolved oxygen measured every Monday from March to August at a site upstream and one downstream of an outfall, falling as the water warms. The X column holds dates (right-click its heading to change how they are shown); the linear fit gives the change per day.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { line: true, error: "none".into(), width: 120.0, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Trend".into(), kind: "linear".into(), sets: vec![], options: serde_json::json!({ "label": false }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("polar") => {
            let xs: Vec<f64> = (0..=72).map(|i| i as f64 * 5.0).collect();
            let dipole = |a: f64| 0.3 + 9.7 * a.to_radians().sin().abs(); // a figure of eight
            let yagi = |a: f64| { let c = a.to_radians().cos(); 0.2 + 9.8 * ((1.0 + c) / 2.0).powi(6) + 1.6 * ((1.0 - c) / 2.0).powi(8) }; // a main lobe forward, a small one back
            let t = table(["Pattern", "Angle", "°", "Relative gain", ""], &xs, &[("Dipole", &dipole), ("Yagi", &yagi)], 1, 0.03, 2);
            p.name = "Polar pattern".into();
            p.info = Info { title: "Antenna radiation pattern".into(), experiment: "Relative gain of a dipole and a Yagi antenna measured every 5° around them. On the polar graph the Yagi's narrow main lobe and small back lobe stand out.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { polar: true, line: true, error: "none".into(), sets: vec![SetStyle { symbol: "none".into(), width: 1.6, ..Default::default() }; 2], ..g }));
        }
        // 0.4.52 (D49): the 3D examples. Made-up data from formulas, with repeatable noise.
        Some("peaks3d") => {
            let mut seed = 61u64;
            let mut t = Table::matrix(25, 21);
            (t.name, t.x_title, t.x_units, t.y_title, t.y_units) = ("Heights".into(), "X".into(), "mm".into(), "Height".into(), "µm".into());
            for (k, s) in t.sets.iter_mut().enumerate() {
                s.title = format!("{}", k as f64 * 0.5);
            }
            for r in 0..25 {
                let x = r as f64 * 0.5;
                t.cols[0][r] = Some(x);
                for k in 0..21 {
                    let y = k as f64 * 0.5;
                    let g = |cx: f64, cy: f64, w: f64| (-((x - cx).powi(2) + (y - cy).powi(2)) / (2.0 * w * w)).exp();
                    t.cols[k + 1][r] = Some(round(12.0 * g(4.0, 6.5, 1.6) + 7.0 * g(8.5, 3.5, 1.3) - 3.0 * g(8.0, 8.0, 1.8) + 0.08 * x + jitter(&mut seed, 0.15), 2));
                }
            }
            p.name = "Two peaks surface".into();
            p.info = Info { title: "Heights of a machined part".into(), experiment: "Height measured on a 25 × 21 grid (0.5 mm steps) over a part with two bosses and a pocket. The 3D surface is lit so its shape reads at a glance; the shadows on the floor and walls show where the peaks are. Graph › 3D View turns it with the mouse.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "surface".into(), palette: "viridis".into(), shadows: true, width: 110.0, height: 85.0, y: Axis { title: "Y (mm)".into(), ..Axis::default() }, ..g }));
        }
        Some("wafer") => {
            let mut seed = 67u64;
            let mut t = Table::multi(3, 61);
            t.name = "Wafer".into();
            for (k, n) in ["X (mm)", "Y (mm)", "Thickness (µm)"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            // the centre, then rings of 6, 12, 18 and 24 points
            let mut pts = vec![(0.0, 0.0)];
            for (ring, n) in [(1, 6), (2, 12), (3, 18), (4, 24)] {
                for i in 0..n {
                    let a = std::f64::consts::TAU * (i as f64 + 0.3 * ring as f64) / n as f64;
                    let r = 23.0 * ring as f64 + jitter(&mut seed, 2.0);
                    pts.push((r * a.cos(), r * a.sin()));
                }
            }
            for (r, (x, y)) in pts.iter().enumerate() {
                let q = (x * x + y * y) / 1e4;
                t.cols[1][r] = Some(round(*x, 1));
                t.cols[2][r] = Some(round(*y, 1));
                t.cols[3][r] = Some(round(725.0 + 4.0 * q - 1.6 * x / 100.0 + 0.9 * y / 100.0 + jitter(&mut seed, 0.25), 2));
                t.row_titles[r] = format!("P{}", r + 1);
            }
            p.name = "Wafer thickness".into();
            p.info = Info { title: "Silicon wafer thickness".into(), experiment: "Thickness of a 200 mm wafer measured at its centre and on four rings, 61 points. A surface from points joins them with triangles (Delaunay): the wafer is thicker at the edge and slightly tilted.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "trisurf".into(), palette: "viridis".into(), width: 110.0, height: 85.0, ..g }));
        }
        Some("model3d") => {
            let mut seed = 71u64;
            let mut t = Table::multi(4, 49);
            t.name = "Plate".into();
            for (k, n) in ["X (cm)", "Y (cm)", "Measured (°C)", "Model (°C)"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            for r in 0..49 {
                let (x, y) = ((r % 7) as f64 * 5.0 + jitter(&mut seed, 1.2), (r / 7) as f64 * 5.0 + jitter(&mut seed, 1.2));
                let model = 20.0 + 60.0 * (-((x - 15.0).powi(2) + (y - 15.0).powi(2)) / 200.0).exp();
                t.cols[1][r] = Some(round(x, 1));
                t.cols[2][r] = Some(round(y, 1));
                t.cols[3][r] = Some(round(model + 0.35 * (x - 15.0) - 0.25 * (y - 15.0) + jitter(&mut seed, 1.0), 1));
                t.cols[4][r] = Some(round(model, 1));
            }
            p.name = "Model and measurement".into();
            p.info = Info { title: "Heated plate".into(), experiment: "Temperatures measured with thermocouples at 49 points of a plate heated at its centre, and a model's prediction at the same points. Two surfaces from the same X and Y cross where the model is right; the measured plate runs warmer on one side.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "trisurf".into(), width: 110.0, height: 85.0, legend: Legend { show: true, ..Default::default() }, ..g }));
        }
        Some("toolpath") => {
            let mut seed = 73u64;
            let mut t = Table::multi(4, 181);
            t.name = "Path".into();
            for (k, n) in ["X (mm)", "Y (mm)", "Z (mm)", "Time (s)"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            for r in 0..181 {
                let s = r as f64 / 180.0;
                let a = s * 5.0 * std::f64::consts::TAU;
                let rad = 20.0 - 14.0 * s;
                t.cols[1][r] = Some(round(rad * a.cos() + jitter(&mut seed, 0.05), 2));
                t.cols[2][r] = Some(round(rad * a.sin() + jitter(&mut seed, 0.05), 2));
                t.cols[3][r] = Some(round(-12.0 * s, 2));
                t.cols[4][r] = Some(round(90.0 * s, 1));
            }
            p.name = "Tool path".into();
            p.info = Info { title: "Milling a pocket".into(), experiment: "The position of a milling tool every half second as it spirals down into a pocket, five turns from a 20 mm radius to 6 mm and 12 mm deep. The 3D line follows the rows in order; the fourth column (time) colours it.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "line3d".into(), palette: "plasma".into(), width: 110.0, height: 85.0, elev: 22.0, ..g }));
        }
        Some("yield3d") => {
            let mut seed = 79u64;
            let mut t = Table::grouped(4, 3);
            t.name = "Yield".into();
            t.y_title = "Yield".into();
            t.y_units = "%".into();
            t.row_titles = vec!["60 °C".into(), "70 °C".into(), "80 °C".into(), "90 °C".into()];
            t.normalize();
            let base = [[42.0, 55.0, 38.0], [58.0, 71.0, 49.0], [66.0, 78.0, 63.0], [61.0, 74.0, 70.0]];
            for (k, name) in ["Catalyst A", "Catalyst B", "Catalyst C"].iter().enumerate() {
                t.sets[k].title = (*name).into();
                for j in 0..3 {
                    t.cols[1 + 3 * k + j] = (0..t.rows).map(|r| base.get(r).map(|b| round(b[k] + jitter(&mut seed, 2.5), 1))).collect();
                }
            }
            p.name = "Yield by temperature and catalyst".into();
            p.info = Info { title: "Catalyst screening".into(), experiment: "Yield of a reaction with three catalysts at four temperatures, three runs each. The 3D bars show the means: catalyst B leads up to 80 °C, catalyst C keeps rising at 90 °C. Two-way ANOVA (Analyze) tests both factors.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "bars3d".into(), width: 110.0, height: 85.0, ..g }));
        }
        Some("comp3d") => {
            let mut seed = 83u64;
            let mut t = Table::multi(4, 40);
            t.name = "Steels".into();
            for (k, n) in ["Carbon (%)", "Chromium (%)", "Molybdenum (%)", "Hardness (HRC)"].iter().enumerate() {
                t.sets[k].title = (*n).into();
            }
            for r in 0..40 {
                let (c, cr, mo) = (0.4 + 1.2 * (0.5 + jitter(&mut seed, 0.5)), 1.0 + 11.0 * (0.5 + jitter(&mut seed, 0.5)), 0.2 + 2.6 * (0.5 + jitter(&mut seed, 0.5)));
                t.cols[1][r] = Some(round(c, 2));
                t.cols[2][r] = Some(round(cr, 1));
                t.cols[3][r] = Some(round(mo, 2));
                t.cols[4][r] = Some(round(44.0 + 9.0 * c + 0.35 * cr + 1.6 * mo + jitter(&mut seed, 1.2), 1));
                t.row_titles[r] = format!("T{}", r + 1);
            }
            p.name = "Composition and hardness".into();
            p.info = Info { title: "Tool steels".into(), experiment: "Carbon, chromium and molybdenum content of 40 tool steels and their hardness after the same heat treatment. The 3D scatter places each steel by its composition; the colour gives its hardness, highest where carbon is highest. Multiple regression (Analyze) puts numbers on it.".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "scatter3d".into(), palette: "viridis".into(), width: 110.0, height: 85.0, ..g }));
        }
        Some("fit3d") => {
            let mut seed = 89u64;
            let mut t = Table::matrix(8, 7);
            (t.name, t.x_title, t.x_units, t.y_title, t.y_units) = ("Strength".into(), "Current".into(), "A".into(), "Strength".into(), "MPa".into());
            for (k, s) in t.sets.iter_mut().enumerate() {
                s.title = format!("{}", 4 + 2 * k);
            }
            for r in 0..8 {
                let x = 120.0 + 20.0 * r as f64;
                t.cols[0][r] = Some(x);
                for k in 0..7 {
                    let y = 4.0 + 2.0 * k as f64;
                    t.cols[k + 1][r] = Some(round(410.0 - 0.012 * (x - 210.0).powi(2) - 1.1 * (y - 9.0).powi(2) - 0.05 * (x - 210.0) * (y - 9.0) + jitter(&mut seed, 4.0), 0));
                }
            }
            p.name = "Fitted response surface".into();
            p.info = Info { title: "Weld strength".into(), experiment: "Tensile strength of welds made on an 8 × 7 grid of welding currents (X, A) and travel speeds (Y, mm/s). The wireframe shows the measurements; the quadratic surface fit, drawn over it in orange, gives the current and speed of highest strength.".into(), ..Default::default() };
            let id = p.add_table(t, Some(GraphSettings { column: "wireframe".into(), width: 110.0, height: 85.0, y: Axis { title: "Speed (mm/s)".into(), ..Axis::default() }, ..g }));
            let aid = p.take_id();
            p.analyses.push(Analysis { id: aid, table: id, name: "Surface fit".into(), kind: "surface".into(), sets: vec![], options: serde_json::json!({ "model": "quad" }) });
            p.graphs.last_mut().unwrap().settings.overlays.push(aid);
        }
        Some("spectra3d") => {
            let mut seed = 97u64;
            let mut t = Table::matrix(121, 9);
            (t.name, t.x_title, t.x_units, t.y_title, t.y_units) = ("Spectra".into(), "Wavenumber".into(), "1/cm".into(), "Absorbance".into(), "".into());
            for (k, s) in t.sets.iter_mut().enumerate() {
                s.title = format!("{}", 5 * k);
            }
            for r in 0..121 {
                let w = 1600.0 + 2.5 * r as f64;
                t.cols[0][r] = Some(w);
                for k in 0..9 {
                    let f = 1.0 - (-(k as f64) / 3.0).exp();  // how far the reaction has run
                    let band = |c: f64, h: f64, wd: f64| h * (-((w - c) / wd).powi(2)).exp();
                    t.cols[k + 1][r] = Some(round(0.05 + band(1715.0, 0.9 * (1.0 - f), 9.0) + band(1650.0, 0.75 * f, 11.0) + band(1780.0, 0.25, 8.0) + jitter(&mut seed, 0.006), 4));
                }
            }
            p.name = "Spectra over time".into();
            p.info = Info { title: "Reaction followed by infrared".into(), experiment: "Infrared spectra taken every 5 minutes for 40 minutes as a reaction runs: the band of the starting material near 1715 1/cm falls, the product's band near 1650 1/cm rises and the band at 1780 1/cm stays. The 3D waterfall puts each spectrum at its time (the column title).".into(), ..Default::default() };
            p.add_table(t, Some(GraphSettings { column: "waterfall3d".into(), palette: "viridis".into(), width: 120.0, height: 85.0, elev: 22.0, azim: -45.0, y: Axis { title: "Time (min)".into(), ..Axis::default() }, ..g }));
        }
        _ => return None,
    }
    p.normalize();
    Some(p)
}
