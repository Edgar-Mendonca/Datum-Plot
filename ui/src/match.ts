// 0.5.3 (A31): templates and batch find each data set by its name, not its place (tested in tests_ui/run.cjs).
import type { Table } from "./api";
/** A name as compared: lower case, without units in brackets, spaces and punctuation run together. */
export const nameKey = (s: string) => s.toLowerCase().replace(/\s*[([{][^)\]}]*[)\]}]\s*/g, " ").replace(/[\s_\-.:]+/g, " ").trim();
const units = (s: string) => (s.match(/[([{]([^)\]}]*)[)\]}]/)?.[1] ?? "").trim();
export type Match = { sets: number[]; how: "names" | "places" | "all"; note: string; ok: boolean };
/** The template analysis's data sets (`sets`, places in `src`; empty = all) found in `dst` by name; untitled data
 * sets on both sides are matched by place. A missing or doubled name stops it, with the reason. */
export const matchSets = (src: Table, dst: Table, sets: number[]): Match => {
  if (!sets.length) return { sets: [], how: "all", note: "all data sets", ok: true };
  const title = (t: Table, k: number) => t.sets[k]?.title?.trim() ?? "";
  const out: number[] = [], notes: string[] = [];
  let byPlace = false;
  for (const k of sets) {
    const name = title(src, k);
    if (!name) {  // untitled: the same place
      if (k >= dst.sets.length) return { sets: [], how: "places", note: `no data set ${String.fromCharCode(65 + k)}`, ok: false };
      out.push(k); byPlace = true; continue;
    }
    const hits = dst.sets.map((s, j) => (nameKey(s.title ?? "") === nameKey(name) ? j : -1)).filter(j => j >= 0);
    if (!hits.length) return { sets: [], how: "names", note: `no data set called “${name}”`, ok: false };
    if (hits.length > 1) return { sets: [], how: "names", note: `two data sets called “${name}”`, ok: false };
    const u1 = units(name) || src.sets[k].units || "", u2 = units(dst.sets[hits[0]].title ?? "") || dst.sets[hits[0]].units || "";
    if (u1 && u2 && u1 !== u2) notes.push(`“${name}” is in ${u1} here, ${u2} there`);
    out.push(hits[0]);
  }
  const moved = out.some((j, i) => j !== sets[i]);
  return { sets: out, how: byPlace ? "places" : "names", ok: true,
    note: [byPlace ? "untitled data sets by place" : moved ? `found by name (${sets.map((k, i) => `${String.fromCharCode(65 + k)}→${String.fromCharCode(65 + out[i])}`).join(", ")})` : "found by name", ...notes].join("; ") };
};
