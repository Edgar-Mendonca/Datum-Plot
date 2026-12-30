"""Reading data files for File › Import: CSV, TSV, TXT and .xlsx workbooks. Every cell comes back
as text (numbers without trailing zeros, dates as ISO), the Rust engine parses the numbers."""
import csv
import datetime
import io
import itertools
import os
import math
import re

from .files import atomic

MAX_ROWS, MAX_COLS = 1_000_000, 500
MAX_BYTES = 300 << 20  # a file read into memory at once
DECIMAL_COMMA = re.compile(r"^-?\d+,\d+$")


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v).upper()
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    return str(v).strip()


def cut_note(rows_all, cols_all, rows, cols):
    """0.5.0 (the review): what a file holds and what was loaded; nothing is left out without a word."""
    parts = []
    if cols_all > cols:
        parts.append(f"{cols_all:,} columns: the first {cols:,} are loaded ({MAX_COLS:,} is the most a table takes), {cols_all - cols:,} left out")
    if rows_all > rows:
        parts.append(f"{rows_all:,} rows: the first {rows:,} are loaded, {rows_all - rows:,} left out")
    return ("The file has " + "; ".join(parts) + ". Split it, or keep the columns you need, to load the rest.") if parts else ""


def read_text(path):
    """A delimited text file: the delimiter is guessed; 1,5 becomes 1.5 when ; separates columns."""
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    sample = "\n".join(text.splitlines()[:50])
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",;\t| ").delimiter
    except csv.Error:
        delim = "\t" if "\t" in sample else ","
    rows, all_rows, all_cols = [], 0, 0
    try:
        reader = csv.reader(io.StringIO(text.replace("\x00", ""), newline=""), delimiter=delim, skipinitialspace=delim == " ")
        lines = []
        for r in reader:  # 0.5.0: every row counted, the first MAX_ROWS kept
            if any(c.strip() for c in r):
                all_rows += 1
                all_cols = max(all_cols, max((i + 1 for i, c in enumerate(r) if c.strip()), default=0))
            if len(lines) < MAX_ROWS:
                lines.append(r)
    except csv.Error as e:
        raise ValueError(f"That file could not be read as text columns ({e}).")
    for r in lines:
        r = [c.strip() for c in r[:MAX_COLS]]
        if delim == ";":
            r = [c.replace(",", ".") if DECIMAL_COMMA.match(c) else c for c in r]
        rows.append(r)
    while rows and not any(rows[-1]):
        rows.pop()
    kept = sum(1 for r in rows if any(r))
    width = max((max((i + 1 for i, c in enumerate(r) if c), default=0) for r in rows), default=0)
    return [{"name": os.path.splitext(os.path.basename(path))[0], "rows": rows, "delimiter": delim, "size": [all_rows, all_cols],
             "note": cut_note(all_rows, all_cols, kept, width)}]


def read_xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    out = []
    for ws in wb.worksheets:
        rows, all_rows, all_cols = [], 0, 0
        for r in ws.iter_rows(values_only=True):  # 0.5.0: every row and column counted, the first MAX_ROWS × MAX_COLS kept
            vals = [cell(v) for v in r]
            if any(vals):
                all_rows += 1
                all_cols = max(all_cols, max((i + 1 for i, c in enumerate(vals) if c), default=0))
            if len(rows) < MAX_ROWS:
                rows.append(vals[:MAX_COLS])
        while rows and not any(rows[-1]):
            rows.pop()
        width = max((max((i + 1 for i, c in enumerate(r) if c), default=0) for r in rows), default=0)
        kept = sum(1 for r in rows if any(r))
        out.append({"name": ws.title, "rows": [r[:width] for r in rows], "size": [all_rows, all_cols], "note": cut_note(all_rows, all_cols, kept, width)})
    wb.close()
    return out


def read_file(path):
    """{"sheets": [{"name", "rows": [[text]]}]} for a CSV, TSV, TXT or XLSX file."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".pzfx", ".xlsx", ".xlsm", ".csv", ".tsv", ".txt", ".dat", ".prn") and os.path.getsize(path) > MAX_BYTES:
        raise ValueError(f"{os.path.basename(path)} is larger than {MAX_BYTES >> 20} MB; split it into smaller files.")
    from .hdf import EXTS
    if ext in EXTS:  # 0.6.7 (A32): the variables, for the Import dialog to choose from
        from .hdf import listing
        return {"sheets": [], "hdf": listing(path)}
    if ext == ".pzfx":
        from .imports import read_pzfx
        return {"sheets": [], "tables": read_pzfx(path)}
    if ext in (".xlsx", ".xlsm"):
        try:
            sheets = read_xlsx(path)
        except (OSError, ValueError, KeyError, EOFError) as e:  # BadZipFile is an OSError's cousin: catch it by name below
            raise ValueError(f"That .xlsx file is damaged or not a workbook ({type(e).__name__}).")
        except Exception as e:
            if type(e).__name__ in ("BadZipFile", "InvalidFileException", "LargeZipFile"):
                raise ValueError(f"That .xlsx file is damaged or not a workbook ({type(e).__name__}).")
            raise
    elif ext in (".csv", ".tsv", ".txt", ".dat", ".prn"):
        sheets = read_text(path)
    else:
        raise ValueError(f"Datum Plot cannot read {ext or 'this kind of'} files yet. Use CSV, TXT, .xlsx, .pzfx, .h5 or .nc.")
    from .imports import plates
    return {"sheets": sheets, "plates": plates(sheets)}


def sheets(project, analyses):
    """The workbook's sheets, whatever the file type: [(name, rows, wide first column)], each cell a value or
    (value, style) with style head, bold, title or excl (an excluded value)."""
    from . import analysis, stats
    out, used = [], set()

    def name_of(name):
        base = re.sub(r"[\[\]:*?/\\]", " ", name).strip()[:28] or "Sheet"
        n, k = base, 2
        while n.lower() in used:
            n, k = f"{base[:25]} ({k})", k + 1
        used.add(n.lower())
        return n

    for t in project.get("tables", []):
        xy = t.get("kind", "xy") in ("xy", "survival", "matrix")
        grouped = t.get("kind") in ("grouped", "contingency", "parts", "multi", "sheet")
        heads = ([f"{t.get('xTitle') or 'X'}{' (' + t['xUnits'] + ')' if t.get('xUnits') else ''}"] if xy else ["Row"] if grouped else [])
        sub = {"msn": ["Mean", "SD", "N"], "mesn": ["Mean", "SEM", "N"]}
        for s, (c0, w) in zip(t["sets"], stats.set_columns(t)):
            heads += [f"{s['title']}" + (f" {sub[s['entry']][j]}" if s["entry"] != "rep" else f" Y{j + 1}" if w > 1 else "") for j in range(w)]
        rows = [[(h, "head") for h in heads]]
        ex = {tuple(e) for e in t.get("excluded", [])}
        first = 0 if xy else 1
        for r in range(t["rows"]):
            row = [t["cols"][c][r] if c < len(t["cols"]) and r < len(t["cols"][c]) else None for c in range(first, len(t["cols"]))]
            if any(v is not None for v in row):
                lead = [(t.get("rowTitles") or [""] * t["rows"])[r] or f"Row {r + 1}"] if grouped else []
                dated = lambda j, v: (v, t.get("xFormat")) if j == 0 and v is not None and xy and t.get("xFormat") in ("date", "datetime") else v  # 0.3.11: real dates
                rows.append(lead + [(v, "excl") if (r, j + first) in ex else dated(j + first, v) for j, v in enumerate(row)])
        out.append((name_of(t["name"]), rows, False))
    for a in analyses:
        t = next((x for x in project.get("tables", []) if x["id"] == a["table"]), None)
        if t is None:
            continue
        name = name_of(a["name"])
        try:
            res = analysis.run(a["kind"], t, a.get("sets", []), a.get("options", {}), analysis.other_of(project, a))
        except Exception as e:
            out.append((name, [[a["name"]], [f"Could not calculate: {e}"]], True))
            continue
        rows = [[(res["title"], "title")], [res["answer"]], []]
        for tab in res["tabs"]:
            for tb in tab["tables"]:
                rows.append([(f"{tab['name']} · {tb['title']}" if tb["title"] else tab["name"], "bold")])
                rows.append([(c, "head") for c in tb["columns"]])
                rows += [[num(v) for v in row] for row in tb["rows"]]
                rows.append([])
        rows += [[("Methods", "bold")], [res["methods"]]]
        out.append((name, rows, True))
    return out


def write_workbook(path, project, analyses):
    """File › Export › Workbook (G6): a sheet per data table and one per result, as .xlsx or .ods by the extension."""
    if path.lower().endswith(".ods"):
        from . import odf
        return odf.write_ods(path, sheets(project, analyses))
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    look = {"head": {"font": Font(bold=True), "fill": PatternFill("solid", fgColor="E3F5F2")}, "bold": {"font": Font(bold=True)},
            "title": {"font": Font(bold=True, size=13)}, "excl": {"font": Font(italic=True, color="1F6FD0")},
            "date": {"number_format": "yyyy-mm-dd"}, "datetime": {"number_format": "yyyy-mm-dd hh:mm"}}
    for name, rows, wide in sheets(project, analyses):
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append([as_date(c[0]) if isinstance(c, tuple) and c[1] in ("date", "datetime") else c[0] if isinstance(c, tuple) else c for c in row])
            for j, c in enumerate(row):
                if isinstance(c, tuple):
                    for k, v in look[c[1]].items():
                        setattr(ws.cell(ws.max_row, j + 1), k, v)
        if wide:
            ws.column_dimensions["A"].width = 34
        else:
            ws.freeze_panes = "A2"
    for ws in wb.worksheets:  # text such as "=HYPERLINK(…)" in a title must stay text, never become a live formula
        for row in ws.iter_rows():
            for c in row:
                if c.data_type == "f":
                    c.data_type = "s"
    with atomic(path) as tmp:
        wb.save(tmp)
    return {"path": path, "sheets": len(wb.sheetnames)}


def as_date(days):
    """Days since 1970-01-01 (Datum Plot's dates) as a datetime, for spreadsheets."""
    return datetime.datetime(1970, 1, 1) + datetime.timedelta(days=float(days))


def num(v):
    """Result cells are text; plain numbers go to the workbook as numbers (0.6.41, DP-011: at full precision)."""
    from .analysis import Num
    if isinstance(v, Num) and isinstance(v.v, (int, float)) and math.isfinite(v.v):
        return float(v.v)
    try:
        return float(v) if re.fullmatch(r"-?\d+(\.\d+)?(e[-+]?\d+)?", v.strip()) else v
    except (AttributeError, ValueError):
        return v
