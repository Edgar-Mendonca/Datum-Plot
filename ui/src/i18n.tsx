/// <reference types="vite/client" />
// Languages (0.6.0, from Datum Plan). The window is written in English; ui/src/i18n/<lang>.json give the other
// languages, loaded when chosen. A build step (scripts/i18n.cjs, through ui/vite.config.ts) wraps JSX text and text
// attributes in t(); text kept in lists or variables is translated where it is drawn (t), and text that arrives from
// the engine (results, messages) by matching (tx). Statistical terms and abbreviations ("terms": P value, SD, ANOVA…)
// stay English unless Options › Language says otherwise; the user's data and titles are never translated.
import { createSignal, JSX } from "solid-js";
import GRAPH_KEYS from "./i18n/graph.json";

export const LANGS: [string, string][] = [["en", "English"], ["zh-CN", "简体中文"], ["ja", "日本語"], ["fr", "Français"], ["es", "Español"]];
type Cat = { terms: Record<string, string>; ui: Record<string, string>; engine: Record<string, string> };
type Book = { text: Map<string, string>; terms: Map<string, string>; pats: [RegExp, string, boolean][]; memo: Map<string, string> };
const files = import.meta.glob<Cat>(["./i18n/*.json", "!./i18n/en.json"], { import: "default" });

const [lang, setLangRaw] = createSignal("en");
const [books, setBooks] = createSignal<Record<string, Book>>({});
/** The window's language, and whether statistical terms are translated too. */
export { lang };
export const [termsOn, setTermsOn] = createSignal(false);

const esc = (s: string) => s.replace(/[.*+?^$()|[\]\\]/g, "\\$&");
/** A key with {0}, {1}… as a pattern that finds the values in a finished text. */
const pat = (k: string): RegExp => new RegExp("^" + k.split(/(\{\d+\})/).map(p => (/^\{\d+\}$/.test(p) ? "([\\s\\S]+?)" : esc(p))).join("") + "$");
const book = (c: Cat): Book => {
  const text = new Map<string, string>(), terms = new Map<string, string>(), pats: [RegExp, string, boolean][] = [];
  // An empty translation is a real one (an English plural ending that the language does without).
  for (const [k, v] of Object.entries(c.ui ?? {})) text.set(k, v);
  for (const [k, v] of Object.entries(c.engine ?? {})) if (!text.has(k)) text.set(k, v);
  for (const [k, v] of Object.entries(c.terms ?? {})) terms.set(k, v);
  // A pattern needs words of its own ("{0} days"), so that "{0} {1}" never rewrites a user's text.
  for (const [m, term] of [[text, false], [terms, true]] as const) for (const [k, v] of m) if (/\{\d+\}/.test(k) && (k.replace(/\{\d+\}/g, "").match(/[A-Za-z]/g)?.length ?? 0) >= 3) pats.push([pat(k), v, term]);
  // The most specific pattern first ("Row {0} title" before "Row {0}"): the one with the most words of its own.
  const own = (re: RegExp) => re.source.replace(/\(\[\\s\\S\]\+\?\)/g, "").length;
  pats.sort((a, b) => own(b[0]) - own(a[0]));
  return { text, terms, pats, memo: new Map() };
};
/** Loads a language (English needs nothing). */
export const loadLang = async (l: string) => {
  if (l === "en" || books()[l]) return;
  const f = files[`./i18n/${l}.json`];
  if (f) { const c = await f(); setBooks(b => ({ ...b, [l]: book(c) })); }
};
/** Shows the window in a language at once (no restart). */
export const setLang = async (l: string) => {
  if (!LANGS.some(x => x[0] === l)) l = "en";
  await loadLang(l);
  setLangRaw(l);
  document.documentElement.lang = l;
};

let over: string | undefined;
/** Runs `f` with another language for every t() it calls (the first-start question shows both languages). */
export const inLang = <T,>(l: string | undefined, f: () => T): T => { const o = over; over = l || "en"; try { return f(); } finally { over = o; } };
const cur = () => over ?? lang();
const fill = (s: string, a: unknown[]) => (a.length ? s.replace(/\{(\d+)\}/g, (m, i) => (+i < a.length ? String(a[+i]) : m)) : s);

/** The text in the chosen language: `t("Found {0} tasks", n)`. */
export const t = (s: string, ...a: unknown[]): string => {
  const l = cur();
  if (l === "en") return fill(s, a);
  const b = books()[l];
  return fill(b ? b.text.get(s) ?? b.terms.get(s) ?? s : s, a);
};
/** Like t(), for a run of JSX text whose values may be elements: then the parts come back as a list. */
export const tj = (s: string, ...a: unknown[]): JSX.Element => {
  if (a.every(x => x == null || typeof x !== "object" && typeof x !== "function")) return t(s, ...a.map(x => x ?? ""));
  const r = t(s, ...a.map((_, i) => `\u0000${i}\u0000`));
  return r.split(/\u0000(\d+)\u0000/).map((p, i) => (i % 2 ? (a[+p] as JSX.Element) : p));
};
/** A key only: marks text kept in a list or a constant, translated where it is drawn with t(). */
export const tl = <T extends string>(s: T): T => s;

/** Marks a term kept in English, so a message that translates its text leaves it. */
const KEEP = "\u2060";
/** Text that arrives as it is (engine messages, menu labels, names kept in lists): the exact text, else a pattern
 *  ("Could not open {0}: {1}"), with each value translated in turn when it is itself known text (a statistical
 *  term in it stays English unless terms are translated). */
export const tx = (s: string | null | undefined): string => {
  if (s == null) return "";
  const l = cur();
  if (l === "en" || !s || s[0] === KEEP) return s;
  const b = books()[l];
  if (!b) return s;
  const v = b.text.get(s) ?? b.terms.get(s);
  if (v !== undefined) return v;
  const key = (termsOn() ? "1" : "0") + s, m0 = b.memo.get(key);
  if (m0 !== undefined) return m0;
  let r = s;
  const cjk = l === "zh-CN" || l === "ja";
  for (const [re, tr, isTerm] of b.pats) {
    const m = re.exec(s);
    // An English plural ending the engine adds ("row{1}" with "s") means nothing in Chinese or Japanese: it is left out.
    if (m) { r = fill(tr, m.slice(1).map(x => (cjk && /^e?s$/.test(x) ? "" : b.terms.has(x) ? term(x) : b.text.has(x) ? tx(x) : x))); if (isTerm && !termsOn()) r = s; break; }
  }
  // Two sentences joined (an engine error with a hint after it).
  if (r === s && /[.:] /.test(s) && s.length < 600) {
    const parts = s.split(/(?<=[.:]) (?=[A-Z"“(])/);
    if (parts.length > 1) { const tr = parts.map(p => tx(p)); if (tr.some((p, i) => p !== parts[i])) r = tr.join(l === "zh-CN" || l === "ja" ? "" : " "); }
  }
  if (b.memo.size > 5000) b.memo.clear();
  b.memo.set(key, r);
  return r;
};
/** A value drawn as it is (the build step's {l}, {x.name}): known text in the chosen language, anything else (a
 *  user's name, a number, an element) unchanged. */
export const tv = <T,>(x: T): T => (typeof x === "string" && x && cur() !== "en" ? (tx(x) as T) : x);
/** A statistical term or abbreviation (P value, SD, R², ANOVA): English unless terms are translated too
 *  (Options › Language). */
export const term = (s: string): string => {
  const l = cur();
  if (l === "en" || !s) return s;
  if (!termsOn()) return books()[l] ? KEEP + s : s;
  const b = books()[l];
  if (!b) return s;
  const v = b.terms.get(s) ?? b.text.get(s);
  if (v !== undefined) return v;
  for (const [re, tr, isTerm] of b.pats) { const m = isTerm ? re.exec(s) : null; if (m) return fill(tr, m.slice(1)); }
  return s;
};
/** A label from the engine (a results table's heading, row or cell, a title): a statistical term stays English unless
 *  terms are translated (its meaning in the tip, see `meaning`), any other known text is translated; the leading spaces
 *  that indent a sub-row ("  P value") are kept. */
export const label = (s: string | null | undefined): string => {
  if (s == null) return "";
  const lead = s.match(/^\s*/)![0], k = s.slice(lead.length), l = cur(), b = l === "en" ? null : books()[l];
  if (!b || !k) return s;
  return lead + (b.terms.has(k) ? term(k) : tx(k));
};
/** What a term means in the chosen language, for the tip of a term kept in English ("" when not needed). */
export const meaning = (s: string): string => {
  const l = cur();
  if (l === "en" || termsOn()) return "";
  const b = books()[l];
  if (!b) return "";
  const v = b.terms.get(s) ?? b.text.get(s);
  if (v !== undefined) return v !== s ? v : "";
  for (const [re, tr, isTerm] of b.pats) { const m = isTerm ? re.exec(s) : null; if (m) return fill(tr, m.slice(1)); }
  return "";
};

/** 0.6.0 (J18): bumped when the graphs' own text changes language, so graphs and layouts redraw. */
export const [graphRev, setGraphRev] = createSignal(0);
let sentGraph = "";
/** Sends the text the engine writes in graphs (axis titles, labels it makes) in the chosen language when `on`, else
 *  none (English); `send` hands it to the shell. Text the user typed is never translated (the engine checks). */
export const graphText = async (on: boolean, send: (m: Record<string, string>) => Promise<unknown>) => {
  const l = lang(), b = books()[l], m: Record<string, string> = {};
  if (on && l !== "en" && b) for (const k of GRAPH_KEYS as string[]) { const v = b.text.get(k); if (v && v !== k) m[k] = v; }
  const key = JSON.stringify(m);
  if (key === sentGraph) return;
  sentGraph = key;
  await send(m).catch(() => {});
  setGraphRev(r => r + 1);
};
const unesc = (s: string) => s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
const esc2 = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
/** 0.6.0 (J18): a picture the engine drew for a results sheet (SVG with its text as text), with its own labels in
 *  the chosen language when Options › Language › "Text in graphs" is on. */
export const svgText = (svg: string, on: boolean): string => {
  const l = lang(), b = books()[l];
  if (!on || l === "en" || !b) return svg;
  const keys = new Set(GRAPH_KEYS as string[]);
  return svg.replace(/>([^<>]{2,60})<\/text>/g, (m, s: string) => { const k = unesc(s).trim(), v = keys.has(k) ? b.text.get(k) : undefined; return v ? `>${esc2(v)}</text>` : m; });
};
/** The system's language, when the window has a translation for it ("" for English or another language). */
export const systemLang = (): string => {
  const l = (navigator.languages?.[0] ?? navigator.language ?? "").toLowerCase();
  return l.startsWith("zh") ? "zh-CN" : l.startsWith("ja") ? "ja" : l.startsWith("fr") ? "fr" : l.startsWith("es") ? "es" : "";
};
