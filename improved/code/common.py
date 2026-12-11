"""Shared helpers: reading inputs that may carry the made-up mark, month arithmetic, writing outputs."""
import io
import sys

import pandas as pd

MARK = "MADE UP, FOR EXECUTION ONLY"


def read_csv(path, **kw):
    """Read a CSV. A first line equal to MARK is skipped and reported, so outputs can carry it on."""
    with open(path, encoding="utf-8") as fh:
        first = fh.readline()
        made_up = first.strip() == MARK
        if not made_up:
            fh.seek(0)
        df = pd.read_csv(fh, **kw)
    df.attrs["made_up"] = made_up
    return df


def any_made_up(*dfs):
    return any(d.attrs.get("made_up", False) for d in dfs)


def write_csv(df, path, made_up):
    """Write a CSV; when any input was made up, the first line is MARK."""
    with open(path, "w", encoding="utf-8", newline="") as fh:
        if made_up:
            fh.write(MARK + "\n")
        df.to_csv(fh, index=False)


def write_text(text, path, made_up):
    with open(path, "w", encoding="utf-8") as fh:
        if made_up:
            fh.write(MARK + "\n")
        fh.write(text)


def month_index(s):
    """Dates or 'YYYY-MM' strings to an integer month count (year * 12 + month - 1)."""
    d = pd.to_datetime(s, errors="coerce")
    return (d.dt.year * 12 + d.dt.month - 1).astype("Int64")


def month_label(i):
    i = int(i)
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def die(msg):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(2)
