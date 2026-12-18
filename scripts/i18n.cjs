// Languages: the window's English text stays in the source; this file finds it.
// - `transform(file, src)` (the Vite plugin in ui/vite.config.ts) wraps JSX text, text attributes and the text
//   arguments of toast/askText/askYes in `__t()` at build time, so the window shows them in the chosen language.
// - `node scripts/i18n.cjs` adds new English keys to ui/src/i18n/en.json (window text, engine messages, terms) and lists
//   what each language still lacks; `--check` fails on a missing key or on window text left outside the catalogue.
// See docs/MEMORY.md › Languages for how to add text.
const fs = require("fs"), path = require("path");
const ts = require("typescript");
const ROOT = path.join(__dirname, ".."), SRC = path.join(ROOT, "ui/src"), CAT = path.join(SRC, "i18n");
const LANGS = ["zh-CN", "ja", "fr", "es"];

/** Attributes whose string value is text a person reads (on any element or component). */
const ATTRS = new Set(["title", "placeholder", "alt", "aria-label", "label", "okText", "cancel", "tip", "hint", "empty", "note", "heading", "sub", "caption", "prompt", "l", "t", "about", "newHint", "ph", "markerLabel", "markerText"]);
/** The ribbon's buttons and groups translate their own label (it also names the shortcut). */
const OWN = new Set(["B.l", "G.l"]);
/** Calls whose arguments (by index) are text: translated where they are shown, collected here. */
const SINKS = { toast: [0], askText: [0, 1], askYes: [0, 1], askChoice: [0, 1], tx: [0], t: [0], tl: [0] };
/** Object properties whose string value is text shown through a sink (menus, tabs, help cards). */
const PROPS = new Set(["label", "what", "tip", "desc", "about", "hint", "help", "note", "text", "title", "how", "name", "group"]);
/** Text has a word in it (two letters together), and is not a code, a path or a CSS value. */
const isText = s => /[A-Za-z]{2}/.test(s) && !/sans-serif|monospace|^\s*=|^--|^\d+(\.\d+)?px /.test(s) && !/^(#|\.|\/|https?:|data:|[a-z][a-zA-Z0-9]*$|[a-z0-9]+([-_:.][a-z0-9]+)+$|%[a-zA-Z]|var\(|\$\{|[A-Z][A-Z0-9_]{1,}$|[a-z]+\/[a-z])/.test(s.trim());
const clean = s => s.replace(/\s+/g, " ").trim();
/** Where text is certain (JSX, a text attribute), one lowercase word is text too ("plans"). */
const isWord = s => /[A-Za-z]{2}/.test(s) && !/^(#|\.|\/|https?:|data:|var\(|[a-z]+(-[a-z]+)+$|[a-z]+[A-Z]\w*$)/.test(s.trim()) && !/sans-serif|monospace/.test(s);

/** JSX text as the JSX compiler keeps it: lines trimmed and joined with a space. */
const jsxText = raw => {
  if (!/[\r\n]/.test(raw)) return raw;
  const lines = raw.split(/\r\n|\n|\r/);
  let out = "";
  lines.forEach((l, i) => {
    let s = l.replace(/\t/g, " ");
    if (i) s = s.replace(/^ +/, "");
    if (i < lines.length - 1) s = s.replace(/ +$/, "");
    if (s) out += (out ? " " : "") + s;
  });
  return out;
};
const ENT = { "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": "\"", "&apos;": "'", "&rarr;": "→", "&larr;": "←", "&hellip;": "…", "&middot;": "·", "&times;": "×", "&mdash;": "—", "&ndash;": "–" };
const decode = s => s.replace(/&[a-z]+;/g, m => ENT[m] ?? m);

/** Scans one source file: the edits that wrap its text (for the build), the keys it holds, and text left outside. */
function scan(file, src, opt = {}) {
  const sf = ts.createSourceFile(file, src, ts.ScriptTarget.Latest, true, file.endsWith("x") ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const edits = [], keys = new Map(), covered = new Set();
  const key = (k, node, strong) => { if (!k.trim()) return false; if (strong ? isWord(k) : isText(k)) { if (!keys.has(k)) keys.set(k, `${path.basename(file)}:${sf.getLineAndCharacterOfPosition(node.getStart(sf)).line + 1}`); return true; } return false; };
  const edit = (s, e, text) => { for (let i = edits.length - 1; i >= 0; i--) if (edits[i].s >= s && edits[i].e <= e) edits.splice(i, 1); edits.push({ s, e, text }); };
  /** The source between s and e with the edits already made inside it. */
  const emit = (s, e) => {
    const inner = edits.filter(x => x.s >= s && x.e <= e).sort((a, b) => a.s - b.s);
    let out = "", at = s;
    for (const x of inner) { out += src.slice(at, x.s) + x.text; at = x.e; }
    return out + src.slice(at, e);
  };
  const lit = n => ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n);
  /** A template's key: its text with {0}, {1}… for the values. */
  const tpl = n => n.head.text + n.templateSpans.map((sp, i) => `{${i}}${sp.literal.text}`).join("");
  /** Wraps the text in an expression: a string, a template, either branch of a condition, the sides of || and ??. */
  const wrap = (n, mark = true, strong = false) => {
    if (!n) return;
    if (ts.isParenthesizedExpression(n) || ts.isAsExpression(n)) return wrap(n.expression, mark, strong);
    if (lit(n)) { covered.add(n); if (key(n.text, n, strong) && mark) edit(n.getStart(sf), n.end, `__t(${JSON.stringify(n.text)})`); return; }
    if (ts.isTemplateExpression(n)) {
      covered.add(n);
      n.templateSpans.forEach(sp => wrap(sp.expression, mark, strong));
      const k = tpl(n);
      if (key(k, n, strong) && mark) edit(n.getStart(sf), n.end, `__t(${JSON.stringify(k)}${n.templateSpans.map(sp => ", " + emit(sp.expression.getStart(sf), sp.expression.end)).join("")})`);
      return;
    }
    if (ts.isConditionalExpression(n)) { wrap(n.whenTrue, mark, strong); wrap(n.whenFalse, mark, strong); return; }
    if (ts.isBinaryExpression(n)) {
      const op = n.operatorToken.kind;
      if (op === ts.SyntaxKind.BarBarToken || op === ts.SyntaxKind.QuestionQuestionToken) { wrap(n.left, mark, strong); wrap(n.right, mark, strong); }
      else if (op === ts.SyntaxKind.AmpersandAmpersandToken) wrap(n.right, mark, strong);
    }
  };
  const hasJsx = n => { let f = false; const v = x => { if (f) return; if (ts.isJsxElement(x) || ts.isJsxSelfClosingElement(x) || ts.isJsxFragment(x)) f = true; else ts.forEachChild(x, v); }; v(n); return f; };
  /** The children of an element: each run of text and plain values becomes one key ("Found {0} tasks"). */
  const children = kids => {
    let run = [];
    const flush = () => {
      const r = run; run = [];
      if (!r.length) return;
      const texts = r.filter(c => ts.isJsxText(c));
      if (!texts.some(c => isText(decode(jsxText(c.text))) || isWord(clean(decode(jsxText(c.text)))) && /^[a-z]{3,}( [a-z]+)*$/.test(clean(decode(jsxText(c.text)))))) {
        for (const c of r) if (ts.isJsxExpression(c) && c.expression) {
          // Datum Plot 0.6.0: a value drawn as it is ({l} from a list, {x.name}) goes through tv(): known text is
          // translated, anything else (a user's name, a number, an element) is drawn unchanged.
          const x = c.expression;
          const ref = y => (ts.isIdentifier(y) || ts.isPropertyAccessExpression(y) || ts.isElementAccessExpression(y)) && !/children$/.test(y.getText(sf));
          if (ref(x)) edit(x.getStart(sf), x.end, `__tv(${x.getText(sf)})`);
          else {
            // {p.okText ?? "OK"}, {p.title || "Colour"}: the value given is drawn through tv() too, not only the fallback
            if (ts.isBinaryExpression(x) && [ts.SyntaxKind.QuestionQuestionToken, ts.SyntaxKind.BarBarToken].includes(x.operatorToken.kind) && ref(x.left)) edit(x.left.getStart(sf), x.left.end, `__tv(${x.left.getText(sf)})`);
            wrap(x, true, true);
          }
        }
        return;
      }
      let k = "", args = [];
      for (const c of r) {
        if (ts.isJsxText(c)) k += decode(jsxText(c.text));
        else if (c.expression) { wrap(c.expression, true, true); k += `{${args.length}}`; args.push(emit(c.expression.getStart(sf), c.expression.end)); }
      }
      const lead = k.match(/^\s*/)[0], trail = k.slice(lead.length).match(/\s*$/)[0], body = clean(k);
      for (const c of r) if (ts.isJsxText(c)) covered.add(c);
      key(body, r[0], /^[a-z]{3,}( [a-z]+)*$/.test(body));
      const s = ts.isJsxText(r[0]) ? r[0].pos : r[0].getStart(sf), e = r[r.length - 1].end;
      const pad = w => (w ? `{${JSON.stringify(w.replace(/\s+/g, " "))}}` : "");
      edit(s, e, `${pad(lead)}{${args.length ? "__tj" : "__t"}(${JSON.stringify(body)}${args.map(a => ", " + a).join("")})}${pad(trail)}`);
    };
    for (const c of kids) {
      if (ts.isJsxText(c) || (ts.isJsxExpression(c) && !(c.expression && hasJsx(c.expression)))) {
        if (ts.isJsxExpression(c) && !c.expression) continue;
        run.push(c);
      } else { flush(); if (ts.isJsxExpression(c) && c.expression) wrap(c.expression, true, true); }
    }
    flush();
  };
  const visit = n => {
    ts.forEachChild(n, visit);
    if (ts.isJsxElement(n) || ts.isJsxFragment(n)) children(n.children);
    // A drop-down's choices come from lists: each is shown through tx() (a value that is not known text stays as it is).
    if (ts.isJsxElement(n) && n.openingElement.tagName.getText(sf) === "option") {
      for (const c of n.children) if (ts.isJsxExpression(c) && c.expression && (ts.isIdentifier(c.expression) || ts.isPropertyAccessExpression(c.expression) || ts.isElementAccessExpression(c.expression)) && !edits.some(x => x.s <= c.expression.getStart(sf) && x.e >= c.expression.end))
        edit(c.expression.getStart(sf), c.expression.end, `__tx(${c.expression.getText(sf)})`);
    } else if (ts.isJsxAttribute(n) && n.initializer) {
      const name = n.name.getText(sf), tag = n.parent.parent.tagName.getText(sf);
      // Datum Plot 0.6.0: a component's name and desc (the File page's tiles) are text too; an input's name is not
      if (!(ATTRS.has(name) || /^(name|desc)$/.test(name) && /^[A-Z]/.test(tag)) || (name === "l" || name === "t") && /^[a-z]/.test(tag)) return;
      const v = n.initializer;
      if (OWN.has(`${tag}.${name}`)) { if (ts.isStringLiteral(v)) { covered.add(v); key(v.text, v, true); } else if (ts.isJsxExpression(v)) wrap(v.expression, false, true); return; }
      if (ts.isStringLiteral(v)) { covered.add(v); if (key(v.text, v, true)) edit(v.getStart(sf), v.end, `{__t(${JSON.stringify(v.text)})}`); }
      else if (ts.isJsxExpression(v) && v.expression) wrap(v.expression, true, true);
    } else if (ts.isCallExpression(n)) {
      const f = n.expression.getText(sf).split(".").pop();
      for (const i of (Object.hasOwn(SINKS, f) ? SINKS[f] : [])) if (n.arguments[i]) wrap(n.arguments[i], f !== "t" && f !== "tx" && f !== "tl", true);
    } else if (ts.isPropertyAssignment(n) && PROPS.has(n.name.getText(sf).replace(/["']/g, ""))) {
      const v = n.initializer;
      if (ts.isArrayLiteralExpression(v)) v.elements.forEach(x => wrap(x, false)); else wrap(v, false);
    }
  };
  visit(sf);
  // Text left outside: a sentence-like string in no known place (reported by --check).
  // Every other sentence-like string is text too (a label kept in a list, shown through t() where it is drawn):
  // it is collected as a key, and listed with --loose to find where it is shown.
  const leaks = [];
  {
    const skip = n => {
      for (let p = n.parent; p; p = p.parent) {
        if (ts.isImportDeclaration(p) || ts.isExportDeclaration(p)) return true;
        if (ts.isCallExpression(p) && /(^|\.)(t|tx|tl|tj|invoke|call|act|localStorage\.\w+|setItem|getItem|querySelector(All)?|closest|kept|pane|keepView|addEventListener|removeEventListener|console\.\w+|matchMedia|RegExp|split|join|replace|includes|startsWith|endsWith|indexOf|setProperty|getPropertyValue|createElement|setAttribute|getAttribute|toggle|open|listen|Error)$/.test(p.expression.getText(sf))) return true;
        if (ts.isJsxAttribute(p) && /^(class|classList|style|type|href|src|id|ref|value|name|for|d|viewBox|fill|stroke|transform|k|h|i|n|icon|key|mode|kind|accept|list|lang|dir|role|tabindex|min|max|step)$|^(data|aria)-/.test(p.name.getText(sf))) return true;
        if (ts.isJsxAttribute(p) && !/^on[A-Z]/.test(p.name.getText(sf))) break;
        if (ts.isCaseClause(p) || ts.isElementAccessExpression(p) || ts.isTypeNode(p)) return true;
        if (ts.isBinaryExpression(p) && [ts.SyntaxKind.EqualsEqualsEqualsToken, ts.SyntaxKind.ExclamationEqualsEqualsToken, ts.SyntaxKind.EqualsEqualsToken, ts.SyntaxKind.ExclamationEqualsToken].includes(p.operatorToken.kind)) return true;
        if (ts.isPropertyAssignment(p) && p.name === n) return true;
        if (ts.isFunctionLike(p) || ts.isBlock(p) || ts.isVariableStatement(p)) break;
      }
      return false;
    };
    const seen = n => {
      if ((lit(n) || ts.isTemplateExpression(n)) && !covered.has(n)) {
        const s = lit(n) ? n.text : tpl(n);
        // A label beside its key in a list ([key, "Label"]) is text too: tabs, choices and the sidebar draw it through tx().
        // Datum Plot 0.6.0: also labels with brackets, digits or a symbol first ("● Circle", "Logarithmic (log10)")
        const pair = lit(n) && ts.isArrayLiteralExpression(n.parent) && n.parent.elements.indexOf(n) > 0 && lit(n.parent.elements[0]) && (/^[A-Z][A-Za-z.&%' ]*[a-z.]$/.test(s) || /[A-Za-z]{3}/.test(s) && /^[^a-z]/.test(s) && !/^[A-Z][A-Z0-9_]+$/.test(s)) && s.length > 2;
        if ((pair || /[A-Za-z]{2,}\s+[A-Za-z]{2,}/.test(s) || /^[A-Z][a-z]{2,}[.…:?]?$/.test(s)) && isText(s) && !skip(n) && !/[{};]\s*$|^\s*[@.#]|:\s*\d|\b(px|rem|rgba?|solid|var)\b|<\/?[a-z]/.test(s)) { if (!(opt.allow && opt.allow.has(clean(s)))) { key(s, n); leaks.push(`${path.relative(ROOT, file)}:${sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1}  ${JSON.stringify(s).slice(0, 110)}`); } }
      }
      ts.forEachChild(n, seen);
    };
    seen(sf);
  }
  return { edits, keys, leaks };
}

/** The build step: wraps the text and imports the helpers. */
function transform(file, src) {
  if (!/\.tsx$/.test(file) || /[\\/]i18n\.tsx$/.test(file)) return null;
  const { edits } = scan(file, src);
  if (!edits.length) return null;
  edits.sort((a, b) => b.s - a.s);
  let out = src;
  for (const x of edits) out = out.slice(0, x.s) + x.text + out.slice(x.e);
  return `import { t as __t, tj as __tj, tx as __tx, tv as __tv } from "./i18n";\n` + out;
}

/** Engine messages that reach the window: Rust error texts, and the Python engine's results (titles, row and column
 *  labels, sentences with {0} for the values, checks), collected by scripts/i18n_py.py. */
function engine() {
  const keys = new Map();
  const dirs = [path.join(ROOT, "crates/core/src"), path.join(ROOT, "src-tauri/src")];
  const skipFile = /(tests|hardening|examples)\.rs$/;
  const fmt = s => { let i = 0; return s.replace(/\\\n\s*/g, "").replace(/\{\{/g, "\u0001").replace(/\}\}/g, "\u0002").replace(/\{[^}]*\}/g, () => `{${i++}}`).replace(/\u0001/g, "{").replace(/\u0002/g, "}").replace(/\\n/g, "\n").replace(/\\"/g, "\"").replace(/\\\\/g, "\\"); };
  for (const d of dirs) for (const f of fs.readdirSync(d).filter(f => f.endsWith(".rs") && !skipFile.test(f))) {
    const src = fs.readFileSync(path.join(d, f), "utf8").split(/#\[cfg\(test\)\]/)[0];
    const add = (s, at) => add2(keys, fmt(s), `${f}:${src.slice(0, at).split("\n").length}`);
    for (const m of src.matchAll(/(?:Err\(|ok_or(?:_else)?\((?:\|\|\s*)?|map_err\(\|[^|]*\|\s*|bail\(|return Err\()\s*(?:format!\()?"((?:[^"\\]|\\.)*)"/g)) add(m[1], m.index);
    // Datum Plot 0.6.0: the examples on the File page (templates.rs: their group, name and description)
    if (f === "templates.rs") for (const m of src.matchAll(/\b(?:group|name|desc): "((?:[^"\\]|\\.)*)"/g)) add(m[1], m.index);
    for (const line of src.split("\n").map((l, i) => [l, i])) if (/\/\/ i18n\b/.test(line[0])) for (const m of line[0].split("//")[0].matchAll(/"((?:[^"\\]|\\.)*)"/g)) add(m[1], src.split("\n").slice(0, line[1]).join("\n").length);
  }
  const py = require("child_process").spawnSync(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [path.join(__dirname, "i18n_py.py"), path.join(ROOT, "py/datum")], { encoding: "utf8", maxBuffer: 64 << 20 });
  if (py.status !== 0) throw new Error("scripts/i18n_py.py: " + py.stderr);
  // The scan keeps lowercase words only where the engine picks them for a sentence ("does"/"do"): kept as they are.
  for (const [k, at] of Object.entries(JSON.parse(py.stdout))) { if (/^[a-z]{2,}( [a-z]+)*$/.test(k) && !keys.has(k)) keys.set(k, at); else add2(keys, k, at); }
  return keys;
}
/** Messages only the AI tools see (they name tool arguments) stay out of the catalogue. */
const aiOnly = k => /\b[a-z]+_[a-z_]+\b|ask the user|^(\w+ is needed|\w+ is one of|\w+ is \w+ or)|switch_plan|\(discard true\)/.test(k);
const add2 = (keys, k, at) => { if (isText(k) && /[a-z]/.test(k) && !aiOnly(k) && !keys.has(k)) keys.set(k, at); };

/** Statistical terms and abbreviations (ui/src/i18n/terms.txt): English unless the user asks, with the meaning in a tip. */
function terms() {
  const keys = new Map(), extra = path.join(CAT, "terms.txt");
  if (fs.existsSync(extra)) for (const l of fs.readFileSync(extra, "utf8").split("\n")) if (l.trim() && !l.startsWith("#")) keys.set(l.trim(), "terms.txt");
  return keys;
}

function files() { return fs.readdirSync(SRC).filter(f => /\.tsx?$/.test(f) && f !== "i18n.tsx").map(f => path.join(SRC, f)); }

function main() {
  const check = process.argv.includes("--check");
  const ui = new Map(), leaks = [];
  const allowFile = path.join(CAT, "allow.txt"), allow = new Set(fs.existsSync(allowFile) ? fs.readFileSync(allowFile, "utf8").split("\n").map(s => s.trim()).filter(s => s && !s.startsWith("#")) : []);
  for (const f of files()) { const r = scan(f, fs.readFileSync(f, "utf8"), { allow }); for (const [k, v] of r.keys) if (!ui.has(k)) ui.set(k, v); leaks.push(...r.leaks); }
  const eng = engine(), tm = terms();
  for (const k of tm.keys()) { ui.delete(k); eng.delete(k); }
  for (const k of ui.keys()) eng.delete(k);
  const sec = { terms: tm, ui, engine: eng };
  const enFile = path.join(CAT, "en.json");
  const en = fs.existsSync(enFile) ? JSON.parse(fs.readFileSync(enFile, "utf8")) : { terms: {}, ui: {}, engine: {} };
  let added = 0;
  if (!check) {
    const next = {};
    for (const s of ["terms", "ui", "engine"]) { next[s] = {}; for (const k of [...sec[s].keys()].sort()) { if (!(k in (en[s] ?? {}))) added++; next[s][k] = k; } }
    fs.writeFileSync(enFile, JSON.stringify(next, null, 1) + "\n");
    // Datum Plot 0.6.0: the engine's graph text (exact keys from the drawing modules), which Options › Language ›
    // "Text in graphs" sends to the engine translated (ui/src/i18n.tsx, graphText).
    // (short labels from every module: the results' own plots, residuals and the like, use them too)
    fs.writeFileSync(path.join(CAT, "graph.json"), JSON.stringify([...eng].filter(([k, at]) => /\.py:/.test(at) && !/\{\d+\}/.test(k) && k.length <= 40 && !/[.:;?!]$/.test(k)).map(([k]) => k).sort()) + "\n");
    Object.assign(en, next);
    // The other languages follow English: its keys in its order (a key no longer used is dropped).
    for (const l of LANGS) {
      const fp = path.join(CAT, `${l}.json`); if (!fs.existsSync(fp)) continue;
      const c = JSON.parse(fs.readFileSync(fp, "utf8")), out = {};
      for (const s of ["terms", "ui", "engine"]) { out[s] = {}; for (const k of Object.keys(next[s])) { let v = c[s]?.[k] ?? c.ui?.[k] ?? c.engine?.[k] ?? c.terms?.[k];
        if (v === undefined && clean(k) !== k) { const w = c[s]?.[clean(k)] ?? c.ui?.[clean(k)]; if (typeof w === "string" && !/\n/.test(k)) v = k.match(/^\s*/)[0] + w + k.match(/\s*$/)[0]; }
        if (typeof v === "string") out[s][k] = v; } }
      fs.writeFileSync(fp, JSON.stringify(out, null, 1) + "\n");
    }
  } else {
    const missing = [];
    for (const s of ["terms", "ui", "engine"]) for (const [k, at] of sec[s]) if (!(k in (en[s] ?? {}))) missing.push(`${s}  ${at}  ${JSON.stringify(k)}`);
    if (missing.length) { console.log(`en.json lacks ${missing.length} keys (run node scripts/i18n.cjs):\n  ` + missing.slice(0, 50).join("\n  ")); process.exitCode = 1; }
  }
  // Every language has every key of English.
  for (const l of LANGS) {
    const fp = path.join(CAT, `${l}.json`), c = fs.existsSync(fp) ? JSON.parse(fs.readFileSync(fp, "utf8")) : {};
    const miss = [];
    for (const s of ["terms", "ui", "engine"]) for (const k of Object.keys(en[s] ?? {})) if (!c[s] || typeof c[s][k] !== "string") miss.push(`${s}: ${JSON.stringify(k)}`);
    const bad = [];
    for (const s of ["terms", "ui", "engine"]) for (const [k, v] of Object.entries(c[s] ?? {})) { const ph = x => new Set(x.match(/\{\d+\}/g) || []), pk = ph(k); if (typeof v === "string" && [...ph(v)].some(x => !pk.has(x))) bad.push(`${s}: ${JSON.stringify(k)} → ${JSON.stringify(v)}`); }
    console.log(`${l}: ${miss.length ? `${miss.length} missing` : "complete"}${bad.length ? `, ${bad.length} with other placeholders` : ""}`);
    if (miss.length && (check || process.argv.includes("-v"))) console.log("  " + miss.slice(0, check ? 30 : 1e9).join("\n  "));
    if (bad.length) console.log("  " + bad.slice(0, 30).join("\n  "));
    if ((miss.length || bad.length) && check) process.exitCode = 1;
  }
  if (process.argv.includes("--loose")) console.log(`${leaks.length} texts kept in lists or variables (shown through t()/tx() where drawn):\n  ` + leaks.join("\n  "));
  console.log(`keys: ${ui.size} window, ${eng.size} engine, ${tm.size} terms${check ? "" : `; ${added} new`}`);
}

module.exports = { transform, scan, isText, engine, terms, files };
if (require.main === module) main();
