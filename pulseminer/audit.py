"""Profile CSV and JSONL datasets and compare two of them."""
import csv
import json
import math
import statistics
from pathlib import Path

MAX_BYTES = 200 * 1024 * 1024
EMPTY = {"", "null", "none", "na", "n/a", "nan"}


class DataError(ValueError):
    pass


def load(path):
    """Return (columns, rows) with every value as text or None."""
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise DataError("file larger than 200 MB")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        if path.suffix.lower() in (".jsonl", ".ndjson"):
            records = []
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    item = json.loads(line)
                except (json.JSONDecodeError, RecursionError) as error:
                    raise DataError(f"line {number}: invalid JSON") from error
                if not isinstance(item, dict):
                    raise DataError(f"line {number}: expected an object")
                records.append(item)
            columns = list(dict.fromkeys(k for r in records for k in r))
            rows = [[_text(r.get(c)) for c in columns] for r in records]
        else:
            reader = csv.reader(handle)
            try:
                columns = next(reader, [])
                if len(set(columns)) != len(columns):
                    raise DataError("duplicate column names")
                rows = []
                for row in reader:
                    if len(row) > len(columns):
                        raise DataError(f"line {reader.line_num}: more values than columns")
                    rows.append([_text(v) for v in row] + [None] * (len(columns) - len(row)))
            except csv.Error as error:
                raise DataError(f"invalid CSV: {error}") from error
    if not columns:
        raise DataError("no columns found")
    return columns, rows


def _text(value):
    if value is None:
        return None
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
    return None if text.strip().lower() in EMPTY else text


def _numbers(values):
    result = []
    for value in values:
        try:
            number = float(value)
        except ValueError:
            return None
        if not math.isfinite(number):
            return None
        result.append(number)
    return result


def profile(columns, rows):
    report = {"rows": len(rows), "columns": [], "duplicate_rows": len(rows) - len({tuple(r) for r in rows})}
    for index, name in enumerate(columns):
        present = [r[index] for r in rows if r[index] is not None]
        numbers = _numbers(present) if present else None
        item = {"name": name, "type": "number" if numbers else ("text" if present else "empty"),
                "null_ratio": round(1 - len(present) / len(rows), 4) if rows else 0.0,
                "distinct": len(set(present)), "outliers": 0, "mean": None}
        if numbers:
            try:
                item["mean"] = statistics.fmean(numbers)
                if len(numbers) >= 4:
                    q1, _, q3 = statistics.quantiles(numbers, n=4, method="inclusive")
                    spread = 1.5 * (q3 - q1)
                    item["outliers"] = sum(1 for n in numbers if n < q1 - spread or n > q3 + spread)
            except OverflowError as error:
                raise DataError(f"column {index + 1}: numbers too large to summarize") from error
        report["columns"].append(item)
    return report


def drift(base, current, null_limit=0.1, mean_limit=0.25):
    old = {c["name"]: c for c in base["columns"]}
    new = {c["name"]: c for c in current["columns"]}
    findings = [("removed", n, "") for n in old if n not in new] + [("added", n, "") for n in new if n not in old]
    for name in old.keys() & new.keys():
        a, b = old[name], new[name]
        if a["type"] != b["type"]:
            findings.append(("type_changed", name, f"{a['type']} -> {b['type']}"))
        if abs(a["null_ratio"] - b["null_ratio"]) > null_limit:
            findings.append(("null_shift", name, f"{a['null_ratio']:.1%} -> {b['null_ratio']:.1%}"))
        if a["mean"] is not None and b["mean"] is not None:
            scale = max(abs(a["mean"]), 1e-9)
            if abs(b["mean"] - a["mean"]) / scale > mean_limit:
                findings.append(("mean_shift", name, f"{a['mean']:.4g} -> {b['mean']:.4g}"))
    return sorted(findings)
