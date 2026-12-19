"""0.6.7 (A32): HDF5 and NetCDF files. `listing` names every numeric variable (its shape, units, label and attributes)
for the Import dialog; `load` reads the chosen ones into the rows of an XY table, with the units in the titles and the
attributes in the table's notes. HDF5 and NetCDF-4 (which is HDF5 inside) are read with h5py, classic NetCDF with SciPy."""
import os

import numpy as np

from .io import MAX_ROWS, MAX_COLS

EXTS = (".h5", ".hdf5", ".hdf", ".he5", ".nc", ".nc4", ".cdf")
_HIDDEN = set(str.split("DIMENSION_LIST REFERENCE_LIST CLASS NAME _Netcdf4Dimid _Netcdf4Coordinates _NCProperties _nc3_strict"))
_FILL = "_FillValue missing_value".split()
NOTES_MAX = 6000


def _text(v):
    """An attribute as short text."""
    if isinstance(v, bytes):
        v = v.decode("utf-8", "replace")
    elif isinstance(v, np.ndarray):
        v = v.tolist() if v.size > 1 else v.reshape(-1)[0].item() if v.size else ""
        if isinstance(v, bytes):
            v = v.decode("utf-8", "replace")
    elif isinstance(v, np.generic):
        v = v.item()
    s = str(v).strip()
    return s if len(s) <= 300 else s[:297] + "…"


def _attrs(a):
    return {k: _text(v) for k, v in a.items() if k not in _HIDDEN and not k.startswith("_")}


def _numeric(dt):
    return dt.kind in "biuf"


def _kind(path):
    with open(path, "rb") as f:
        head = f.read(8)
    if head[:3] == b"CDF":
        if head[3:4] not in (b"\x01", b"\x02"):
            raise ValueError("That NetCDF file uses the 64-bit data format, which Datum Plot cannot read yet; save it as NetCDF-4.")
        return "NetCDF"
    for at in (0, 512, 1024, 2048):  # HDF5 allows a user block in front
        with open(path, "rb") as f:
            f.seek(at)
            if f.read(8) == b"\x89HDF\r\n\x1a\n":
                return "HDF5"
    raise ValueError(f"{os.path.basename(path)} is not an HDF5 or NetCDF file.")


def _var(name, shape, a, dims, coord):
    at = _attrs(a)
    return {"name": name, "shape": list(shape), "units": at.get("units", ""), "label": at.get("long_name") or at.get("standard_name") or name.rsplit("/", 1)[-1],
            "dims": dims, "coord": coord, "attrs": at}


def _h5_vars(f):
    out = []

    def visit(name, ds):
        import h5py
        if not isinstance(ds, h5py.Dataset):
            return
        dt = ds.dtype
        if dt.names:  # a compound table: each numeric field is a variable
            out.extend(_var(f"{name}:{k}", ds.shape, ds.attrs, [], False) for k in dt.names if _numeric(dt.fields[k][0]) and not dt.fields[k][0].shape)
            return
        if not _numeric(dt) or ds.ndim == 0:
            return
        dims = [d[0].name.rsplit("/", 1)[-1] if len(d) else "" for d in ds.dims]
        scale = ds.attrs.get("CLASS") == b"DIMENSION_SCALE"
        if scale and ds.attrs.get("NAME", b"").startswith(b"This is a netCDF dimension but not a netCDF variable"):
            return  # a NetCDF-4 dimension without values
        out.append(_var(name, ds.shape, ds.attrs, dims, bool(scale)))
    f.visititems(visit)
    return out


def _nc3_vars(f):
    return [_var(k, v.shape, v._attributes, list(v.dimensions), list(v.dimensions) == [k]) for k, v in f.variables.items() if _numeric(v.data.dtype) and v.data.ndim]


def _open(path):
    kind = _kind(path)
    if kind == "HDF5":
        import h5py
        return kind, h5py.File(path, "r")
    from scipy.io import netcdf_file
    return kind, netcdf_file(path, "r", mmap=False)


def listing(path):
    """{"format", "vars": [{name, shape, units, label, dims, coord, attrs}], "attrs"} for the Import dialog."""
    kind, f = _open(path)
    try:
        if kind == "HDF5":
            vs, at = _h5_vars(f), _attrs(f.attrs)
            if "_NCProperties" in f.attrs or path.lower().endswith((".nc", ".nc4", ".cdf")):
                kind = "NetCDF"  # NetCDF-4: HDF5 inside
        else:
            vs, at = _nc3_vars(f), _attrs(f._attributes)
    finally:
        f.close()
    if not vs:
        raise ValueError(f"{os.path.basename(path)} holds no numeric data.")
    return {"format": kind, "vars": vs, "attrs": at}


def _values(f, kind, name):
    """A variable's values as floats, with the CF packing (scale_factor, add_offset) undone and fill values empty."""
    if kind == "HDF5":
        path, _, field = name.partition(":")
        ds = f[path]
        raw, a = (ds.fields(field)[:MAX_ROWS] if field else ds[:MAX_ROWS]), ds.attrs  # never more than a table takes
    else:
        v = f.variables[name]
        raw, a = v.data[:MAX_ROWS], v._attributes
    x = np.asarray(raw, dtype=float)
    for k in _FILL:
        if k in a:
            for m in np.atleast_1d(np.asarray(a[k], dtype=float)):
                x[np.isclose(x, m, equal_nan=True)] = np.nan
    if "scale_factor" in a:
        x = x * float(np.asarray(a["scale_factor"]).reshape(-1)[0])
    if "add_offset" in a:
        x = x + float(np.asarray(a["add_offset"]).reshape(-1)[0])
    return x


def _title(v):
    return f"{v['label']} ({v['units']})" if v["units"] else v["label"]


def load(path, names, x=""):
    """The chosen variables as an XY table's rows: {"rows" (titles first), "xUnits", "notes", "note"}. A 2-D variable
    gives one data set per column; X is a chosen variable or the row number."""
    li = listing(path)
    info = {v["name"]: v for v in li["vars"]}
    names = [n for n in names if n != x]
    if not names:
        raise ValueError("Choose at least one variable to load.")
    for n in names + ([x] if x else []):
        if n not in info:
            raise ValueError(f"No variable {n} in that file.")
        if len(info[n]["shape"]) > 2:
            raise ValueError(f"{n} has {len(info[n]['shape'])} dimensions; choose 1- or 2-D variables.")
    same = len({info[n]["units"] for n in names}) == 1  # one unit for every data set: it goes on the Y axis
    title = (lambda v: v["label"]) if same else _title
    kind, f = _open(path)
    try:
        cols, titles = [], []
        for n in names:
            a, v = _values(f, kind, n), info[n]
            if a.ndim == 1:
                cols.append(a), titles.append(title(v))
            else:
                k = range(min(a.shape[1], MAX_COLS))
                cols.extend(a[:, j] for j in k), titles.extend(f"{title(v)} [{j + 1}]" for j in k)
        xs = _values(f, kind, x).reshape(-1) if x else None
    finally:
        f.close()
    notes = []
    lens = {info[n]["shape"][0] for n in names + ([x] if x else [])}
    longest = max(lens)
    total = sum(info[n]["shape"][1] if len(info[n]["shape"]) == 2 else 1 for n in names)
    if total > MAX_COLS - 1:
        notes.append(f"{total:,} columns: the first {MAX_COLS - 1:,} are loaded.")
        cols, titles = cols[:MAX_COLS - 1], titles[:MAX_COLS - 1]
    if len(lens) > 1:
        notes.append("The variables have different lengths; the shorter ones end with empty cells.")
    n = min(longest, MAX_ROWS)
    if longest > MAX_ROWS:
        notes.append(f"{longest:,} rows: the first {MAX_ROWS:,} are loaded.")
    if xs is None:
        xs = np.arange(1, n + 1, dtype=float)
    cell = lambda c, i: "" if i >= len(c) or not np.isfinite(c[i]) else repr(float(c[i]))
    rows = [[info[x]["label"] if x else "Row"] + titles]
    rows += [[cell(xs, i)] + [cell(c, i) for c in cols] for i in range(n)]
    about = [f"Imported from {os.path.basename(path)}."]
    about += [f"{k}: {v}" for k, v in li["attrs"].items()]
    for nm in ([x] if x else []) + names:
        at = {k: v for k, v in info[nm]["attrs"].items() if k not in ("units", "long_name")}
        about.append(f"{nm}: " + "; ".join(f"{k} = {v}" for k, v in at.items()) if at else f"{nm}")
    text = "\n".join(about)
    return {"rows": rows, "xUnits": info[x]["units"] if x else "", "yUnits": info[names[0]]["units"] if same else "",
            "yTitle": info[names[0]]["label"] if len(names) == 1 else "", "notes": text if len(text) <= NOTES_MAX else text[:NOTES_MAX - 1] + "…", "note": " ".join(notes)}
