// Small building blocks: icons, menus, dialogs, tabs and form rows.
import { For, Show, JSX, createSignal, onMount, onCleanup, createContext, useContext } from "solid-js";
import { menu, setMenu, Item, closeDialog, msg, setMsg, screenPick, stack, raiseDialog } from "./store";
import { Help } from "./help";
import { LANGS, tx } from "./i18n";

/** 0.6.37 (#149): the zoom factor of a Ctrl+wheel event, by how far it turned: a mouse notch (about 100) still zooms about
 *  10 %, and a touchpad pinch, which the system sends as many small Ctrl+wheel steps, zooms smoothly with the fingers
 *  (each step used to zoom a full 10 %, so a pinch raced). Lines and pages count as 33 and 400. */
export const wheelZoom = (e: WheelEvent) => {
  const d = e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1);
  return Math.min(1.25, Math.max(0.8, Math.exp(-d * 0.001)));
};

export const Icon = (p: { n: string; size?: number }) => (
  <svg style={p.size ? { width: `${p.size}px`, height: `${p.size}px` } : undefined}><use href={`#i-${p.n}`} /></svg>
);

export const Menu = () => {
  // Open submenus by depth: hovering an item at depth d replaces everything deeper.
  const [subs, setSubs] = createSignal<{ x: number; y: number; px: number; items: Item[] }[]>([]);
  const close = () => { setMenu(null); setSubs([]); };
  const list = (items: Item[], x: number, y: number, depth: number, px = 0): JSX.Element => {
    let el!: HTMLDivElement;
    onMount(() => {
      const r = el.getBoundingClientRect();
      if (r.bottom > innerHeight - 4) el.style.top = `${Math.max(4, innerHeight - r.height - 4)}px`;
      if (r.right > innerWidth - 4) el.style.left = `${Math.max(4, depth ? px - r.width : innerWidth - r.width - 4)}px`;
    });
    return (
      <div class="menu" ref={el} style={{ left: `${x}px`, top: `${y}px` }} onMouseDown={e => e.stopPropagation()} onContextMenu={e => e.preventDefault()}>
        <For each={items}>{it => it === "-" ? <hr /> : (
          <button disabled={it.off} classList={{ on: it.on }}
            onMouseEnter={e => { const r = e.currentTarget.getBoundingClientRect(); setSubs([...subs().slice(0, depth), ...(it.sub ? [{ x: r.right, y: r.top - 4, px: r.left, items: it.sub }] : [])]); }}
            onClick={() => { if (it.sub) return; close(); it.run?.(); }}>
            <i class="tick">{it.on ? "✓" : it.icon ? <Icon n={it.icon} /> : ""}</i><span>{tx(it.label)}</span>{it.keys && <kbd>{it.keys}</kbd>}{it.sub && <b class="more">›</b>}
          </button>
        )}</For>
      </div>
    );
  };
  const down = (e: MouseEvent) => { if (!(e.target as HTMLElement).closest?.(".menu")) close(); };
  onMount(() => document.addEventListener("mousedown", down));
  onCleanup(() => document.removeEventListener("mousedown", down));
  return (
    <Show when={menu()}>{m => <>{list(m().items, m().x, m().y, 0)}<For each={subs()}>{(s, i) => list(s.items, s.x, s.y, i() + 1, s.px)}</For></>}</Show>
  );
};

export const Toast = () => (
  <Show when={msg()}>{m => <div id="toast" classList={{ ok: m().ok }} onClick={() => setMsg(null)}>{tx(m().text)}</div>}</Show>
);

/** A modal dialog. `ok` returns false to keep it open. */
/** Which window a Dialog belongs to, so its ×, Close, OK and Esc close that window and no other. */
export const DialogOf = createContext<() => JSX.Element>();
export const Dialog = (p: { title: string; wide?: boolean; children: JSX.Element; ok?: () => boolean | void | Promise<boolean | void>; okText?: string; extra?: JSX.Element; cancel?: string; side?: boolean; help?: string }) => {
  const me = useContext(DialogOf), close = () => closeDialog(me);
  const done = async () => { if (!p.ok || (await p.ok()) !== false) close(); };
  const key = (e: KeyboardEvent) => {
    if (e.key === "Escape") { e.stopPropagation(); if (!screenPick()) close(); }
    // 0.3.12: Enter in a text box first commits what was typed (its change event), then presses OK.
    if (e.key === "Enter" && !(e.target instanceof HTMLTextAreaElement) && !(e.target instanceof HTMLButtonElement)) {
      e.preventDefault();
      if (e.target instanceof HTMLInputElement) e.target.blur();
      // 0.4.18 (#64): side windows (Format Graph, Colour Schemes) apply as you go: Enter only confirms the value.
      if (!p.side) setTimeout(done);
    }
  };
  let el!: HTMLDivElement;
  /** Drag the dialog by its title bar, to see what is behind it. */
  const drag = (e: MouseEvent) => {
    if (e.button !== 0 || (e.target as HTMLElement).closest("button")) return;
    const m = new DOMMatrix(getComputedStyle(el).transform === "none" ? undefined : getComputedStyle(el).transform), x0 = e.clientX - m.e, y0 = e.clientY - m.f;
    const move = (ev: MouseEvent) => { el.style.transform = `translate(${ev.clientX - x0}px, ${Math.max(-el.offsetTop, ev.clientY - y0)}px)`; room(); };
    const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); };
    addEventListener("mousemove", move); addEventListener("mouseup", up);
    e.preventDefault();
  };
  /** 0.6.38 (#151): a dialog docked at the side keeps the graph page clear only where it is: the width it covers on the
   *  right, or none once dragged to the left half (before, 680 px stayed reserved wherever it went). */
  const room = () => {
    if (!p.side || !el) return;
    const r = el.getBoundingClientRect(), w = r.left > innerWidth / 2 ? Math.max(0, innerWidth - r.left + 12) : 0;
    document.documentElement.style.setProperty("--dockroom", `${Math.round(w)}px`);
  };
  onMount(() => { room(); ((el.querySelector("input:not([type=checkbox]),textarea") ?? el.querySelector(".btn.pri") ?? el.querySelector("footer .btn")) as HTMLElement | null)?.focus(); });
  onCleanup(() => { if (p.side) document.documentElement.style.removeProperty("--dockroom"); });
  return (
    <div class="ov" classList={{ dock: p.side }} style={{ "z-index": 20 + (me ? Math.min(9, Math.max(0, stack().indexOf(me))) : 0) }} onKeyDown={key} onMouseDown={() => me && raiseDialog(me)}>
      <div class="dlg" classList={{ wide: p.wide }} ref={el}>
        <header onMouseDown={drag}>{tx(p.title)}{p.help && <Help k={p.help} />}<button class="x" onClick={close}>×</button></header>
        <div class="bd">{p.children}</div>
        <footer>{p.extra}<span class="grow" />{p.ok && <button class="btn pri" onClick={done}>{tx(p.okText ?? "OK")}</button>}<button class="btn" onClick={close}>{tx(p.cancel ?? (p.ok ? "Cancel" : "Close"))}</button></footer>
      </div>
    </div>
  );
};

export const Tabs = (p: { tabs: [string, string][]; on: string; set: (k: string) => void }) => (
  <div class="dtabs"><For each={p.tabs}>{([k, l]) => <button classList={{ on: p.on === k }} onClick={() => p.set(k)}>{tx(l)}</button>}</For></div>
);

export const Row = (p: { label: string; children: JSX.Element }) => <><label>{tx(p.label)}</label><div>{p.children}</div></>;
export const Text = (p: { value: string | number | null | undefined; set: (v: string) => void; type?: string; disabled?: boolean; placeholder?: string; list?: string }) => (
  <input type={p.type ?? "text"} value={p.value ?? ""} disabled={p.disabled} placeholder={p.placeholder} list={p.list} onChange={e => p.set(e.currentTarget.value)} />
);
/** 0.6.0 (J18): the five languages, each in its own name. */
export const LangPick = (p: { value: string; set: (v: string) => void; title?: string }) => <select class="langpick" title={p.title} value={p.value} onChange={e => p.set(e.currentTarget.value)}><For each={LANGS}>{l => <option value={l[0]}>{l[1]}</option>}</For></select>;
export const Pick = (p: { value: string; set: (v: string) => void; options: (string | [string, string])[]; disabled?: boolean }) => (
  // 0.4.15 (#57): each option marks itself selected, so a rebuilt list (new options, e.g. after the colour scheme changed)
  // still shows the value; the select's own value alone fell back to the first option (Okabe-Ito), and picking that
  // option again then changed nothing
  <select value={p.value} disabled={p.disabled} onChange={e => p.set(e.currentTarget.value)}>
    <For each={p.options}>{o => { const v = typeof o === "string" ? o : o[0]; return <option value={v} selected={v === p.value}>{tx(typeof o === "string" ? o : o[1])}</option>; }}</For>
  </select>
);
export const Check = (p: { label: string; value: boolean; set: (v: boolean) => void; disabled?: boolean }) => (
  <label class="chk"><input type="checkbox" checked={p.value} disabled={p.disabled} onChange={e => p.set(e.currentTarget.checked)} />{tx(p.label)}</label>
);
export const Seg = (p: { options: [string, string][]; value: string; set: (v: string) => void }) => (
  <div class="seg"><For each={p.options}>{([k, l]) => <button classList={{ on: p.value === k }} onClick={() => p.set(k)}>{tx(l)}</button>}</For></div>
);
