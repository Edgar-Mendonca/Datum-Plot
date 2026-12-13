// AI Link (Tools › AI Link, 0.4.44): an AI assistant works on the project open in this window, copied from Datum
// Plan's ai.tsx. The engine has the tools (crates/core/src/assist.rs); the window switches the link on, sets up
// Claude Desktop, and shows the assistant's changes as they happen (each one an Undo step).
import { Show, createSignal, createEffect, createRoot } from "solid-js";
import { backstage, call, item, open, openDialog, opts, out, setBackstage, setOpts, setOut, tab, toast } from "./store";
import { Dialog } from "./ui";
import { Out, invoke, listen } from "./api";

type Info = { on: boolean; exe: string; claude_config: string | null; claude_set: boolean; snippet: string };
export const [aiOn, setAiOn] = createSignal(false);

/** What the assistant just did, in words for the note at the bottom. */
const DID: Record<string, string> = {
  new_table: "added a table", set_cells: "typed values in a table", paste_rows: "pasted rows into a table", insert_rows: "inserted rows", delete_rows: "deleted rows",
  set_table_fields: "changed a table's titles", rename_item: "renamed an item", duplicate_item: "duplicated an item", delete_item: "deleted an item",
  add_analysis: "added an analysis", set_analysis: "changed an analysis", set_formula: "set a column formula", add_graph: "added a graph", set_graph: "changed a graph",
  apply_template: "repeated analyses on other tables", add_layout: "added a layout", set_layout: "changed a layout", results_to_table: "made a table from results",
  import_file: "imported a file", import_files: "imported files", new_project: "started a new project", open_project: "opened a project",
  undo: "undid a change", redo: "redid a change", apply_operation: "changed the project", save_project: "saved the project", save_project_as: "saved the project as a new file",
  export_study: "exported a study", replay_study: "replayed a study",
};

/** At start: the link's state, and the assistant's changes shown as they come. */
export const initAi = async () => {
  const i = await invoke<Info>("ai_info").catch(() => null);
  if (i) setAiOn(i.on);
  listen("ai-change", async (p: { out: Out; tool: string; table?: number }) => {
    setOut(p.out);
    // A project the assistant started or opened is shown as when you open one yourself.
    if (p.tool === "new_project" || p.tool === "open_project") { setBackstage(null); const g = p.out.project.graphs[0]; if (g) open("graphs", g.id); else open("data"); }
    // Column formulas follow their data, as after the user's own edits (the recalculation joins that Undo step).
    const t = typeof p.table === "number" ? p.out.project.tables.find(x => x.id === p.table) : undefined;
    if (t?.sets.some(s => s.formula)) await invoke<Out>("formula", { table: t.id, k: null, text: null, merge: true }).then(setOut).catch(() => {});
    toast(`AI Link: the assistant ${DID[p.tool] ?? "changed the project"}. Undo (Ctrl+Z) takes it back.`, true);
  });
  // What the assistant asks the window to show (it changes the view only, never the project).
  listen("ai-ui", (p: { action: string; a: any }) => {
    if (p.action === "show") { setBackstage(null); open(p.a.s, p.a.id); }
  });
  // The window tells the AI Link what it shows, for the assistant's get_view.
  createRoot(() => createEffect(() => {
    const it = item(), pr = out()?.project;
    const name = it.s === "data" ? pr?.tables.find(t => t.id === it.id)?.name : it.s === "graphs" ? pr?.graphs.find(g => g.id === it.id)?.name
      : it.s === "results" ? pr?.analyses?.find(a => a.id === it.id)?.name : it.s === "layouts" ? pr?.layouts?.find(l => l.id === it.id)?.name : undefined;
    invoke("ai_view_state", { state: { section: it.s, id: it.id || null, name: name ?? null, ribbon_tab: tab(), page: backstage() } }).catch(() => {});
  }));
};

export const aiLink = () => openDialog(() => {
  const [i, setI] = createSignal<Info | null>(null);
  const [busy, setBusy] = createSignal(false);
  const load = async () => { const x = await call<Info>("ai_info"); if (x) { setI(x); setAiOn(x.on); } };
  const turn = async (on: boolean) => { setBusy(true); const x = await call<Info>("ai_link", { on }); setBusy(false); if (x) { setI(x); setAiOn(x.on); setOpts({ ...opts(), aiLink: x.on }); toast(on ? "AI Link on: your AI assistant can work on the project you have open." : "AI Link off.", true); } };
  const [added, setAdded] = createSignal<{ file: string; opened: boolean } | null>(null);
  const add = async () => { setBusy(true); const x = await call<{ file: string; opened: boolean }>("ai_add_to_claude"); setBusy(false); if (x) { setAdded(x); toast(x.opened ? "Claude Desktop is asking to install Datum Plot: click Install." : "Datum Plot.mcpb is in Downloads: drag it onto Claude Desktop › Settings › Extensions and click Install.", true); } };
  const setup = async () => { const f = await call<string>("ai_setup_claude"); if (f) { toast(`Claude Desktop knows Datum Plot now (${f}). Restart Claude Desktop once.`, true); load(); } };
  const live = (x: Info) => `claude mcp add --scope user datum-plot -- "${x.exe}" --mcp`;
  const copy = (t: string, what: string) => navigator.clipboard?.writeText(t).then(() => toast(`${what} copied.`, true));
  load();
  return (
    <Dialog title="AI Link" help="ailink" cancel="Close">
      <div class="ailink">
        <p>Ask your AI assistant to read or change the project you have open here: <i>“Make a column table of these values with a graph”</i>, <i>“Run a t-test on Control and Treated and tell me the P value”</i>. You see each change at once, and <b>Undo</b> takes it back. The AI Link works with Claude Desktop (and Claude Code) through MCP, with your own account: no API key is needed.</p>
        <Show when={i()}>{x => <>
          <div class="ailink-step" classList={{ done: x().on }}>
            <b>1</b><div><div class="t">Switch the AI Link on</div><div class="muted">Only an assistant on this computer can reach it, with a key that changes each time. Datum Plot never saves your file unless you ask.</div></div>
            <button class="btn" classList={{ pri: !x().on }} disabled={busy()} onClick={() => turn(!x().on)}>{x().on ? "Turn off" : "Turn on"}</button>
          </div>
          <div class="ailink-step" classList={{ done: !!added() || x().claude_set }}>
            <b>2</b><div><div class="t">Add Datum Plot to Claude Desktop</div><div class="muted">Once. Datum Plot saves <b>Datum Plot.mcpb</b> in your Downloads folder and shows it. Open Claude Desktop › Settings › Extensions, drag the file onto that page and click <b>Install</b>. Nothing to edit.
              <Show when={added()}>{a => <> {a().opened ? "If Claude Desktop opened by itself, just click Install." : <>The file: {a().file}</>}</>}</Show></div></div>
            <button class="btn" classList={{ pri: x().on && !added() }} disabled={busy()} onClick={add}>Add to Claude Desktop</button>
          </div>
          <div class="ailink-step">
            <b>3</b><div><div class="t">Ask</div><div class="muted">In Claude Desktop, check Settings › Extensions shows Datum Plot switched on, then start a new chat: <i>“What is in the project open in Datum Plot?”</i> Claude Desktop lists the tools that only read in a group of their own.</div></div>
          </div>
          <div class="ailink-code">
            <div class="t">Claude Code</div>
            <div class="muted">Run this once in a terminal, with the AI Link above on; then ask Claude Code about your project.</div>
            <div class="row"><pre>{live(x())}</pre><button class="btn sm" onClick={() => copy(live(x()), "The command")}>Copy</button></div>
          </div>
          <details class="ailink-more">
            <summary>Other ways: Claude Desktop's settings file, or another AI app</summary>
            <p class="muted">Write Datum Plot into Claude Desktop's settings file{x().claude_config ? ` (${x().claude_config})` : ""}, with a backup; close Claude Desktop first, then open it again: <button class="btn sm" onClick={setup}>{x().claude_set ? "Write again" : "Write settings"}</button></p>
            <p class="muted">Or by hand: add this to {x().claude_config ?? "claude_desktop_config.json"} (Settings › Developer › Edit Config):</p>
            <pre>{x().snippet}</pre>
            <button class="btn sm" onClick={() => copy(x().snippet, "The settings text")}>Copy</button>
            <p class="muted">Another AI app on this computer that can use local MCP servers (tools): add a server with this command and the argument <code>--mcp</code>. The AI Link is made and tested with Claude Desktop and Claude Code; other apps may work differently.</p>
            <pre>{`"${x().exe}" --mcp`}</pre>
            <button class="btn sm" onClick={() => copy(`"${x().exe}" --mcp`, "The command")}>Copy</button>
          </details>
        </>}</Show>
      </div>
    </Dialog>
  );
});
