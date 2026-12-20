import ast
import io
import stat
import zipfile
from pathlib import PureWindowsPath


def inspect_source(src, path):
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError):
        return [{"file": path, "unsupported": "Invalid Python"}]
    rows = []
    for f in ast.walk(tree):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for call in ast.walk(f):
            if not isinstance(call, ast.Call) or not isinstance(
                call.func, ast.Attribute
            ):
                continue
            if call.func.attr not in ("where", "filter"):
                continue
            root = call.func.value
            while (
                isinstance(root, ast.Call)
                and isinstance(root.func, ast.Attribute)
                and root.func.attr in ("filter", "where", "order_by")
            ):
                root = root.func.value
            for arg in call.args:
                if not any(
                    getattr(n, "attr", "") == "tenant_id" for n in ast.walk(arg)
                ):
                    continue
                ok = (
                    isinstance(root, ast.Call)
                    and isinstance(root.func, ast.Name)
                    and root.func.id == "select"
                    and isinstance(arg, ast.Compare)
                    and len(arg.ops) == 1
                    and isinstance(arg.ops[0], ast.Eq)
                    and getattr(arg.left, "attr", "") == "tenant_id"
                    and isinstance(arg.comparators[0], ast.Name)
                )
                rows.append(
                    {
                        "file": path,
                        "function": f.name,
                        "line": arg.lineno,
                        "query": call.func.attr,
                        "condition": ast.get_source_segment(src, arg)[:250],
                        "confidence": "high" if ok else "unsupported",
                        "mutation": "inventory only",
                    }
                )
    return rows or [{"file": path, "unsupported": "No recognized tenant predicate"}]


def inventory(blob):
    rows = []
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if len(z.infolist()) > 100:
            raise ValueError
        total = 0
        for entry in z.infolist():
            p = PureWindowsPath(entry.filename)
            total += entry.file_size
            if (
                p.anchor
                or ".." in p.parts
                or ":" in entry.filename
                or stat.S_ISLNK(entry.external_attr >> 16)
                or total > 2000000
                or entry.file_size > 200000
                or entry.flag_bits & 1
                or entry.compress_type not in (0, 8)
            ):
                raise ValueError
            if entry.filename.endswith(".py"):
                src = z.read(entry).decode("utf-8-sig")
                rows.extend(inspect_source(src, entry.filename))
                if len(rows) > 200:
                    raise ValueError
    if not rows:
        raise ValueError
    return rows
