"""Languages: the Python engine's text that reaches the window (results' titles, row and column labels, sentences,
checks and error messages), as catalogue keys. An f-string becomes a key with {0}, {1}… for its values, which the
window finds again with a pattern (ui/src/i18n.tsx, tx). Docstrings, dictionary keys, comparisons, style values and
the Methods and Code texts (kept English, for papers and scripts) are left out. Called by scripts/i18n.cjs:
python scripts/i18n_py.py py/datum  →  JSON {key: "file:line"} on stdout."""
import ast
import json
import os
import re
import sys

# Keyword arguments whose values are settings, or texts kept in English (Methods for a paper, Python code).
SKIP_KW = {"code", "methods", "fontfamily", "family", "color", "colors", "c", "ls", "linestyle", "marker", "ha", "va", "loc", "cmap", "fmt", "format",
           "kind", "mode", "how", "method", "alternative", "nan_policy", "dtype", "sep", "encoding", "edgecolor", "facecolor", "fc", "ec", "hatch",
           "rotation_mode", "transform", "zorder", "capstyle", "solid_capstyle", "joinstyle", "orientation", "location", "extend", "align", "where",
           "interpolation", "shading", "aspect", "origin", "norm", "boxstyle", "arrowstyle", "connectionstyle", "weight", "fontweight", "style",
           "fontstyle", "verticalalignment", "horizontalalignment", "multialignment", "formula", "expr", "model", "link", "family_", "kernel", "label_kw"}
# Calls whose text arguments are names, paths or formulas, not words for a person.
SKIP_CALL = re.compile(r"(get|setdefault|pop|startswith|endswith|split|rsplit|replace|join|strip|format|re\.\w+|open|getattr|hasattr|setattr|import_module|"
                       r"astype|savefig|rc_context|cm\.\w+|colormaps|subplots|add_subplot|Path|encode|decode|lower|upper|ols|glm|smf\.\w+|from_formula|"
                       r"set_\w*style|set_\w*family|ix_|eval|compile|sympify|parse_expr|Symbol|symbols|struct\.\w+|warn|filterwarnings|simplefilter)$")
SKIP_FILES = {"odf.py", "__init__.py"}  # OpenDocument XML


def is_text(s):
    s2 = s.strip()
    if not re.search(r"[A-Za-z]{2}", s2) or len(s2) > 1500:
        return False
    if re.fullmatch(r"[a-z0-9_.\-:/ ]+", s2) and " " not in s2:
        return False  # keys and codes
    if re.fullmatch(r"[A-Z][A-Z0-9_]+", s2) or re.fullmatch(r"[a-z]+[A-Z]\w*", s2):
        return False
    if re.match(r"^(#|\.|/|https?:|%|\$|\\|<)", s2) or re.search(r"\\[a-zA-Z]+\{|\$\\|</?[a-z:]+[ >]|\*\*|\bnp\.|\bmath\.", s2):
        return False  # paths, mathtext, markup, formulas
    if re.fullmatch(r"[\w.]+\s*[~=]\s*.*", s2) and re.search(r"[~*]|\bC\(", s2):
        return False  # model formulas (y ~ C(A) * x)
    return True


def scan(root):
    keys = {}

    def key(s, at):
        s = s if "\n" in s else re.sub(r"\s+", " ", s).strip()
        if is_text(s) and s not in keys:
            keys[s] = at
    for f in sorted(os.listdir(root)):
        if not f.endswith(".py") or f in SKIP_FILES:
            continue
        src = open(os.path.join(root, f), encoding="utf8").read()
        tree = ast.parse(src)
        quiet = {i + 1 for i, l in enumerate(src.split("\n")) if l.rstrip().endswith("# not text")}  # names, patterns, English-only output
        skip = set()
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr) \
                    and isinstance(n.body[0].value, ast.Constant):
                skip.add(id(n.body[0].value))  # docstrings
            parts = []
            if isinstance(n, ast.keyword) and n.arg in SKIP_KW:
                parts = [n.value]
            elif isinstance(n, ast.Subscript):
                parts = [n.slice]
            elif isinstance(n, ast.Compare):
                parts = [n]
            elif isinstance(n, ast.Dict):
                parts = [k for k in n.keys if k is not None]
            elif isinstance(n, ast.Call) and SKIP_CALL.search(ast.unparse(n.func)):
                parts = n.args
            elif isinstance(n, (ast.Import, ast.ImportFrom, ast.Assert)):
                parts = [n]
            for p in parts:
                for m in ast.walk(p):
                    skip.add(id(m))
        for n in ast.walk(tree):
            # The small words the engine chooses for a sentence ("does" if one else "do", "look"/"do not look"):
            # fragments the window translates on their own when it fills the sentence's pattern. Taken where they are
            # chosen inside an f-string, or assigned when one of them is a phrase (codes are single words).
            choices = []
            if isinstance(n, ast.JoinedStr):
                choices = [v.value for v in n.values if isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.IfExp)]
            elif isinstance(n, ast.Assign) and isinstance(n.value, ast.IfExp):
                c = [x.value for x in (n.value.body, n.value.orelse) if isinstance(x, ast.Constant) and isinstance(x.value, str)]
                if any(" " in x.strip() for x in c):
                    choices = [n.value]
            for ie in choices:
                for v in (ie.body, ie.orelse):
                    s = v.value.strip() if isinstance(v, ast.Constant) and isinstance(v.value, str) else ""
                    if re.fullmatch(r"[A-Za-z]{2,}(?: [a-z]+)*", s) and s not in keys and v.lineno not in quiet:
                        keys[s] = f"{f}:{v.lineno}"
            if id(n) in skip or getattr(n, "lineno", 0) in quiet:
                continue
            if isinstance(n, ast.JoinedStr):
                out, i = [], 0
                for v in n.values:
                    if isinstance(v, ast.Constant):
                        out.append(str(v.value))
                    else:
                        out.append("{%d}" % i)
                        i += 1
                    for m in ast.walk(v):
                        skip.add(id(m))
                s = "".join(out)
                if re.search(r"[A-Za-z]{3}", re.sub(r"\{\d+\}", "", s)):
                    key(s, f"{f}:{n.lineno}")
            elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                key(n.value, f"{f}:{n.lineno}")
    return keys


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump(scan(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "py", "datum")), sys.stdout, ensure_ascii=False)
