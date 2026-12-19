// The colour picker (0.5.18, D70; #114, #108): one picker for every colour in the app. A saturation and value
// square, hue and opacity bars, HEX, R, G, B and opacity fields, the colour scheme's colours, a standard palette,
// recent and saved colours (kept with your options), and a pipette that takes a colour from anywhere on the screen
// (Windows is asked for the pixel under the mouse; the embedded browser's own eyedropper does nothing here).
// A drag changes the colour shown and applies it when the mouse is released: one undo step per change.
import { createSignal, For, Show, onCleanup, JSX } from "solid-js";
import { Portal } from "solid-js/web";
import { invoke, listen } from "./api";
import { opts, setOpts, setScreenPick } from "./store";

type HSVA = { h: number; s: number; v: number; a: number };
/** The colours of the open graph's scheme (Format Graph keeps it current), offered first. */
export const [schemeNow, setSchemeNow] = createSignal<string[]>(["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#F0E442", "#000000"]);
const STANDARD = ["#FFFFFF", "#D4D4D8", "#A1A1AA", "#71717A", "#3F3F46", "#18181B", "#000000", "#7F1D1D", "#14532D", "#1E3A8A",
  "#EF4444", "#F97316", "#EAB308", "#84CC16", "#22C55E", "#06B6D4", "#3B82F6", "#6366F1", "#A855F7", "#EC4899",
  "#FECACA", "#FED7AA", "#FEF08A", "#D9F99D", "#BBF7D0", "#A5F3FC", "#BFDBFE", "#C7D2FE", "#E9D5FF", "#FBCFE8"];

/** [r, g, b, a] (0–255, a 0–1) of #RGB, #RRGGBB or #RRGGBBAA; null otherwise. */
export const parseHex = (t: string): [number, number, number, number] | null => {
  let h = t.trim().replace(/^#?/, "");
  if (/^[0-9a-f]{3}$/i.test(h)) h = h.split("").map(c => c + c).join("");
  if (!/^([0-9a-f]{6}|[0-9a-f]{8})$/i.test(h)) return null;
  const n = (i: number) => parseInt(h.slice(i, i + 2), 16);
  return [n(0), n(2), n(4), h.length === 8 ? n(6) / 255 : 1];
};
const hx = (n: number) => Math.round(Math.min(255, Math.max(0, n))).toString(16).padStart(2, "0").toUpperCase();
export const toHex = (r: number, g: number, b: number) => `#${hx(r)}${hx(g)}${hx(b)}`;
export const toHsv = (r: number, g: number, b: number) => {
  r /= 255; g /= 255; b /= 255;
  const mx = Math.max(r, g, b), d = mx - Math.min(r, g, b);
  const h = d === 0 ? 0 : mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return { h: h * 60, s: mx ? d / mx : 0, v: mx };
};
export const toRgb = (h: number, s: number, v: number): [number, number, number] => {
  const f = (n: number) => { const k = (n + h / 60) % 6; return Math.round(255 * (v - v * s * Math.max(0, Math.min(k, 4 - k, 1)))); };
  return [f(5), f(3), f(1)];
};
const hsvOf = (hex: string, a: number): HSVA => { const c = parseHex(hex) ?? [34, 34, 34, 1]; return { ...toHsv(c[0], c[1], c[2]), a }; };

/** Saved and recent colours live with your options (shared by every project, kept between sessions). */
const keep = (patch: Record<string, string[]>) => { const o = { ...opts(), ...patch }; setOpts(o); invoke("set_options", { opts: o }).catch(() => {}); };
const remember = (hex: string) => keep({ recentColours: [hex, ...(opts().recentColours ?? []).filter(c => c !== hex)].slice(0, 12) });

/** The picker itself: `value` "" means automatic (`auto` is then shown); `alpha` and `setAlpha` only where a colour
 *  has an opacity of its own. */
export const ColourPanel = (p: { value: string; auto?: string; alpha?: number | null; title?: string; scheme?: string[]; set: (hex: string) => void; setAlpha?: (a: number | null) => void; close: () => void; noAuto?: boolean }) => {
  const [c, setC] = createSignal<HSVA>(hsvOf(p.value || p.auto || "#222222", p.alpha ?? 1));
  const [picking, setPicking] = createSignal<{ hex: string; grid: string[]; side: number } | null>(null), [busy, setBusy] = createSignal(false), [note, setNote] = createSignal("");
  const rgb = () => toRgb(c().h, c().s, c().v), hex = () => toHex(...rgb());
  const [draft, setDraft] = createSignal<string | null>(null);
  /** Applies what is shown (a change only: no empty undo steps), and remembers it. */
  const apply = () => {
    if (hex() !== (p.value || p.auto || "").toUpperCase()) p.set(hex());  // an automatic colour stays automatic when only its opacity changes
    if (p.setAlpha && Math.abs(c().a - (p.alpha ?? 1)) > 0.004) p.setAlpha(Math.round(c().a * 100) / 100);
    remember(hex());
  };
  const take = (h: string, close = false) => { const v = parseHex(h); if (!v) return; setC({ ...toHsv(v[0], v[1], v[2]), a: c().a }); apply(); if (close) p.close(); };
  /** Drag on the square or a bar: the colour follows, and is applied on release. */
  const drag = (e: PointerEvent, f: (x: number, y: number) => void) => {
    const el = e.currentTarget as HTMLElement, r = el.getBoundingClientRect();
    const at = (m: PointerEvent) => f(Math.min(1, Math.max(0, (m.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (m.clientY - r.top) / r.height)));
    el.setPointerCapture(e.pointerId); at(e);
    const mv = (m: PointerEvent) => at(m), up = () => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); apply(); };
    el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up);
  };
  /** Arrows nudge the square or a bar (Shift: ten times as far), Enter applies and closes. */
  const nudge = (f: (d: number, dy: number) => void) => (e: KeyboardEvent) => {
    const s = e.shiftKey ? 10 : 1, d = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, -s], ArrowDown: [0, s] }[e.key];
    if (d) { e.preventDefault(); f(d[0], d[1]); apply(); }
  };
  const pipette = async () => {
    if (busy()) return;
    setBusy(true); setScreenPick(true); setNote("Click anywhere on the screen to take its colour; Esc or a right-click gives up.");
    // 0.6.8 (#114): Esc seen by the window gives the pipette up too; while picking, the window draws no crosshair,
    // tip or hover colour of its own over what is being picked
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); invoke("cancel_screen_pick").catch(() => {}); } };
    window.addEventListener("keydown", esc, true); document.body.classList.add("picking");
    const stop = listen("pipette", (x: { hex: string; grid: string[]; side: number }) => setPicking(x));
    try {
      const got = await invoke<string | null>("pick_screen_colour");
      if (got) { take(got); setNote(`Taken from the screen: ${got}`); } else setNote("Nothing taken: the colour is as it was.");
    } catch (e) {
      const ED = (window as unknown as { EyeDropper?: new () => { open(): Promise<{ sRGBHex: string }> } }).EyeDropper;
      if (ED) { try { const r = await new ED().open(); take(r.sRGBHex); setNote(`Taken: ${r.sRGBHex}`); } catch { setNote("Nothing taken: the colour is as it was."); } }
      else setNote(String(e));
    } finally { window.removeEventListener("keydown", esc, true); document.body.classList.remove("picking"); setBusy(false); setScreenPick(false); setPicking(null); (await stop)?.(); }
  };
  const copy = () => { const a = c().a < 1 ? hx(c().a * 255) : ""; invoke("copy_text", { text: hex() + a }).then(() => setNote(`Copied ${hex()}${a}`)).catch(() => setNote("The clipboard is not available: copy the HEX field.")); };
  const typed = (t: string) => { const v = parseHex(t); setDraft(null); if (!v) return setNote("Type a HEX colour: #RRGGBB, or #RRGGBBAA with its opacity."); setC({ ...toHsv(v[0], v[1], v[2]), a: p.setAlpha && t.replace("#", "").trim().length === 8 ? v[3] : c().a }); apply(); };
  const num = (i: number, v: number) => { const r = rgb(); r[i] = Math.round(Math.min(255, Math.max(0, v || 0))); setC({ ...toHsv(r[0], r[1], r[2]), a: c().a }); apply(); };
  const Row = (q: { label: string; list: string[]; extra?: JSX.Element; remove?: (h: string) => void; cls?: string }) => <>
    <div class="cp-head"><span>{q.label}</span>{q.extra}</div>
    <div class={`cp-swatches ${q.cls ?? ""}`}><Show when={!q.list.length}><span class="cp-none">None yet: ＋ Add keeps the colour shown, for every project.</span></Show><For each={q.list}>{h => <button style={{ background: h }} title={q.remove ? `${h} · right-click to remove` : h} aria-label={h} classList={{ on: h.toUpperCase() === hex() }}
      onClick={() => take(h, true)} onContextMenu={e => { if (q.remove) { e.preventDefault(); q.remove(h); } }} />}</For></div></>;
  const keyAll = (e: KeyboardEvent) => { if (e.key === "Escape" && !busy()) { e.stopPropagation(); p.close(); } };
  return (
    <div class="cpanel" onKeyDown={keyAll} role="dialog" aria-label={p.title || "Colour"}>
      <div class="cp-title"><b>{p.title || "Colour"}</b><Show when={!p.value && p.auto}><small class="muted">automatic</small></Show></div>
      <div class="cp-sv" tabIndex={0} aria-label="Saturation and brightness" style={{ background: `hsl(${c().h}, 100%, 50%)` }}
        onPointerDown={e => drag(e, (x, y) => setC({ ...c(), s: x, v: 1 - y }))} onKeyDown={nudge((dx, dy) => setC({ ...c(), s: Math.min(1, Math.max(0, c().s + dx / 100)), v: Math.min(1, Math.max(0, c().v - dy / 100)) }))}>
        <i class="cp-white" /><i class="cp-black" /><b style={{ left: `${c().s * 100}%`, top: `${(1 - c().v) * 100}%`, background: hex() }} />
      </div>
      <div class="cp-row">
        <button class="cp-pip" classList={{ on: busy() }} title="Pipette: take a colour from anywhere on the screen" aria-label="Pipette" onClick={pipette}>
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m2 22 1-1h3l9-9" /><path d="M3 21v-3l9-9" /><path d="m15 6 3.4-3.4a2.1 2.1 0 1 1 3 3L18 9l.4.4a2.1 2.1 0 1 1-3 3l-3.8-3.8a2.1 2.1 0 1 1 3-3l.4.4Z" /></svg></button>
        <div class="cp-bars">
          <div class="cp-hue" tabIndex={0} aria-label="Hue" onPointerDown={e => drag(e, x => setC({ ...c(), h: x * 360 }))} onKeyDown={nudge(dx => setC({ ...c(), h: (c().h + dx * 3.6 + 360) % 360 }))}><b style={{ left: `${c().h / 3.6}%` }} /></div>
          <Show when={p.setAlpha}><div class="cp-alpha" tabIndex={0} aria-label="Opacity" onPointerDown={e => drag(e, x => setC({ ...c(), a: Math.round(x * 100) / 100 }))} onKeyDown={nudge(dx => setC({ ...c(), a: Math.min(1, Math.max(0, Math.round(c().a * 100 + dx) / 100)) }))}>
            <i style={{ background: `linear-gradient(to right, transparent, ${hex()})` }} /><b style={{ left: `${c().a * 100}%` }} /></div></Show>
        </div>
        <div class="cp-now"><i style={{ background: hex(), opacity: c().a }} /></div>
      </div>
      <Show when={picking()}>{x => <div class="cp-loupe"><div class="cp-grid" style={{ "grid-template-columns": `repeat(${x().side}, 1fr)` }}><For each={x().grid}>{(g, i) => <i style={{ background: g }} classList={{ mid: i() === (x().grid.length - 1) / 2 }} />}</For></div><span class="mono">{x().hex}</span></div>}</Show>
      <div class="cp-row"><span class="cp-l">HEX</span><input class="mono cp-hex" aria-label="HEX" value={draft() ?? hex()} onInput={e => setDraft(e.currentTarget.value)} onChange={e => typed(e.currentTarget.value)} onKeyDown={e => { if (e.key === "Enter") { typed(e.currentTarget.value); p.close(); } }} />
        <button class="btn sm" onClick={copy} title="Copy the HEX (with the opacity as two more digits when it is below 100 %)">Copy</button></div>
      <div class="cp-row cp-nums">
        <For each={["R", "G", "B"]}>{(l, i) => <label><span>{l}</span><input type="number" min="0" max="255" value={rgb()[i()]} onChange={e => num(i(), +e.currentTarget.value)} /></label>}</For>
        <Show when={p.setAlpha}><label><span>Opacity %</span><input class="swpct" type="number" min="0" max="100" value={Math.round(c().a * 100)} onChange={e => { setC({ ...c(), a: Math.min(100, Math.max(0, +e.currentTarget.value || 0)) / 100 }); apply(); }} /></label></Show>
      </div>
      <Show when={(p.scheme ?? schemeNow()).length}><Row label="Colour scheme" list={p.scheme ?? schemeNow()} cls="swset" /></Show>
      <Row label="Standard" list={STANDARD} />
      <Show when={(opts().recentColours ?? []).length}><Row label="Recent" list={opts().recentColours ?? []} /></Show>
      <Row label="Saved" list={opts().colours ?? []} remove={h => keep({ colours: (opts().colours ?? []).filter(x => x !== h) })}
        extra={<button class="btn sm" title="Keep this colour for every project" onClick={() => keep({ colours: [hex(), ...(opts().colours ?? []).filter(x => x !== hex())].slice(0, 30) })}>＋ Add</button>} />
      <div class="cp-foot"><small class="muted" role="status">{note() || "Drag the square and the bars; arrows nudge them (Shift: more)."}</small>
        <Show when={!p.noAuto && p.auto !== undefined}><button class="btn sm" disabled={!p.value && (p.alpha === undefined || p.alpha === null)} onClick={() => { p.set(""); p.setAlpha?.(null); p.close(); }}>Automatic</button></Show></div>
    </div>
  );
};

/** A colour square that opens the picker beside it (on top of everything, so a moving dialog cannot hide it).
 *  The square shows the colour as drawn; "A" marks one that follows the scheme. */
export const ColourBox = (p: { value: string; auto?: string; alpha?: number | null; title?: string; scheme?: string[]; set: (hex: string) => void; setAlpha?: (a: number | null) => void; noAuto?: boolean; class?: string }) => {
  const [at, setAt] = createSignal<[number, number] | null>(null);
  let el!: HTMLButtonElement, pop: HTMLDivElement | undefined;
  const off = (e: MouseEvent) => { if (at() && !el.contains(e.target as Node) && !pop?.contains(e.target as Node) && !document.querySelector(".cp-pip.on")) setAt(null); };
  addEventListener("mousedown", off);
  onCleanup(() => removeEventListener("mousedown", off));
  /** Under its square, or above it when there is no room below, and always on screen. */
  const toggle = () => {
    if (at()) return setAt(null);
    const r = el.getBoundingClientRect(), h = 600, top = r.bottom + 4 + h <= innerHeight ? r.bottom + 4 : r.top - 4 - h >= 0 ? r.top - 4 - h : Math.max(4, innerHeight - h - 4);
    setAt([Math.max(4, Math.min(r.left, innerWidth - 292)), top]);
  };
  const shown = () => p.value || p.auto || "#222222";
  return <>
    <button ref={el} class={`cbox ${p.class ?? ""}`} title={`${p.title ?? "Colour"}: ${p.value || (p.auto !== undefined ? "automatic" : shown())}`} aria-label={p.title ?? "Colour"} onClick={toggle}>
      <i style={{ background: shown(), opacity: p.alpha ?? 1 }} /><Show when={!p.value && p.auto !== undefined}><small>A</small></Show></button>
    <Show when={at()}>{xy => <Portal mount={document.body}><div class="cpop swpop" ref={pop} style={{ left: `${xy()[0]}px`, top: `${xy()[1]}px` }}>
      <ColourPanel {...p} close={() => setAt(null)} /></div></Portal>}</Show>
  </>;
};
