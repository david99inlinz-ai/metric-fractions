import argparse
import csv
from fractions import Fraction
from io import TextIOWrapper
from pathlib import Path
import re
import sys


FIELDS = ("kind", "row", "column", "metric", "value", "denominator", "fraction", "status")
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def accumulate(target, key, value):
    if value is None:
        target.setdefault(key, None)
    else:
        target[key] = (target.get(key) or 0) + value


def export(source, dest, row, column, metrics, basis, totals=False):
    if basis not in ("table", "row", "column"):
        raise ValueError("basis must be table, row, or column")
    metrics = tuple(metrics)
    selected = (row, column, *metrics)
    if not metrics or len(set(selected)) != len(selected):
        raise ValueError("select distinct row, column, and metric fields")
    reader = csv.reader(source, strict=True)
    header = next(reader, None)
    if not header or len(set(header)) != len(header) or any(not field.strip() for field in header):
        raise ValueError("an input header with distinct, nonempty names is required")
    if any(field not in header for field in selected):
        raise ValueError("one or more selected fields are missing from the header")
    ri, ci, *indices = [header.index(field) for field in selected]
    cells, rows, cols, grand = {}, {}, {}, {}
    for fields in reader:
        if len(fields) != len(header):
            raise ValueError(f"line {reader.line_num}: expected {len(header)} fields, got {len(fields)}")
        r, c = fields[ri], fields[ci]
        if not r.strip() or not c.strip():
            raise ValueError(f"line {reader.line_num}: blank dimension key")
        for m, idx in zip(metrics, indices):
            raw = fields[idx].strip()
            if raw and not NUMBER.fullmatch(raw):
                raise ValueError(f"line {reader.line_num}: invalid decimal in {m!r}")
            value = Fraction(raw) if raw else None
            accumulate(cells, (r, c, m), value)
            accumulate(rows, (r, m), value)
            accumulate(cols, (c, m), value)
            accumulate(grand, m, value)

    writer = csv.writer(dest, lineterminator="\r\n")
    writer.writerow(FIELDS)

    def write(kind, r, c, m, value):
        if basis == "row" and r is not None:
            denominator = rows[r, m]
        elif basis == "column" and c is not None:
            denominator = cols[c, m]
        else:
            denominator = grand[m]
        if value is None or denominator is None:
            status, share = "missing", None
        elif denominator == 0:
            status, share = "zero-denominator", None
        else:
            status, share = "ok", value / denominator
        writer.writerow((kind, r, c, m, value, denominator, share, status))

    for (r, c, m), value in cells.items():
        write("cell", r, c, m, value)
    if totals:
        for (r, m), value in rows.items():
            write("row_total", r, None, m, value)
        for (c, m), value in cols.items():
            write("column_total", None, c, m, value)
        for m, value in grand.items():
            write("grand_total", None, None, m, value)


def main(argv=None):
    p = argparse.ArgumentParser(description="Export exact per-metric pivot fractions as tidy CSV.")
    p.add_argument("input", help="UTF-8 CSV file, or - for stdin")
    p.add_argument("--row", required=True)
    p.add_argument("--column", required=True)
    p.add_argument("--metric", action="append", required=True)
    p.add_argument("--basis", choices=("table", "row", "column"), required=True)
    p.add_argument("--totals", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.input == "-":
            export(sys.stdin, sys.stdout, args.row, args.column, args.metric, args.basis, args.totals)
        else:
            with Path(args.input).open(encoding="utf-8-sig", newline="") as source:
                export(source, sys.stdout, args.row, args.column, args.metric, args.basis, args.totals)
    except (OSError, ValueError, csv.Error) as error:
        p.exit(2, f"metric-fractions: {error}\n")


if __name__ == "__main__":
    if isinstance(sys.stdin, TextIOWrapper):
        sys.stdin.reconfigure(encoding="utf-8-sig", newline="")
    if isinstance(sys.stdout, TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", newline="")
    main()
