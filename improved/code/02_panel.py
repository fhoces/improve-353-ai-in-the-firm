"""Firm-by-month panel of code output per active worker (Figure 3 notes, PAPER lines 2260 to 2267).

Inputs (see out/layout.md): firms.csv, activity.csv, prs.csv, commits.csv, and adoption.csv from 01_adoption.py.
Output: panel.csv, one row per firm-month from the start of the firm's coverage, with totals, per-worker
outcomes, months since coverage began, baseline active engineers and the adoption months.
"""
import argparse
import os

import numpy as np
import pandas as pd

from common import any_made_up, die, month_index, read_csv, write_csv


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--indir", required=True)
    ap.add_argument("--adoption", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", default="2021-01", help="first month of the panel (PAPER line 304)")
    ap.add_argument("--end", default="2026-08", help="last month of the panel (PAPER line 304)")
    ap.add_argument("--lines-date", choices=["created", "merged"], default="created",
                    help="which PR date places its lines added in a month (not stated)")
    ap.add_argument("--active", choices=["table", "events"], default="table",
                    help="table: activity.csv lists the workers active in JF each month (PAPER line 2263); "
                         "events: a worker with any commit or PR in the month")
    ap.add_argument("--baseline-month", default="2023-01",
                    help="month of the baseline active engineer count (PAPER line 418, Table 4 line 2816)")
    ap.add_argument("--baseline-fallback", choices=["first", "drop"], default="first",
                    help="firm with no active workers in the baseline month: first month with any, or drop")
    a = ap.parse_args()

    rd = lambda n, **kw: read_csv(os.path.join(a.indir, n), **kw)
    firms = rd("firms.csv", dtype={"firm_id": str})
    prs = rd("prs.csv", dtype={"firm_id": str, "author_id": str}, keep_default_na=False)
    com = rd("commits.csv", dtype={"firm_id": str, "author_id": str}, keep_default_na=False)
    act = rd("activity.csv", dtype={"firm_id": str, "worker_id": str}) if a.active == "table" else None
    adopt = read_csv(a.adoption, dtype={"firm_id": str})
    made_up = any_made_up(firms, prs, com, adopt, *( [act] if act is not None else [] ))

    m0 = int(month_index(pd.Series([a.start + "-01"]))[0])
    m1 = int(month_index(pd.Series([a.end + "-01"]))[0])
    mb = int(month_index(pd.Series([a.baseline_month + "-01"]))[0])

    # Sample restrictions 2 and 3 (PAPER lines 413 to 415): research consent, both GitHub and Jira.
    keep = firms[(firms.research_consent == 1) & (firms.has_github == 1) & (firms.has_jira == 1)].copy()
    keep["cov0"] = month_index(keep["coverage_start"])
    if keep["cov0"].isna().any():
        die("coverage_start missing for some firms")

    grid = keep[["firm_id", "cov0"]].merge(pd.DataFrame({"month": np.arange(m0, m1 + 1)}), how="cross")
    grid = grid[grid.month >= grid.cov0].copy()
    grid["cov_months"] = grid.month - grid.cov0

    # lines_added is read as text (keep_default_na=False keeps empty bodies as ""); a blank or non-number counts
    # as zero lines, and the PR still counts as a PR (out/choices.tsv).
    lines_num = pd.to_numeric(prs["lines_added"], errors="coerce")
    if lines_num.isna().any():
        print("note: some PRs have no numeric lines_added; counted as zero lines")
    prs["lines_added"] = lines_num.fillna(0)
    prs["m"] = month_index(prs["created_at"] if a.lines_date == "created" else prs["merged_at"])
    prs["mc"] = month_index(prs["created_at"])
    com["m"] = month_index(com["committed_at"])
    lines = prs.dropna(subset=["m"]).groupby(["firm_id", "m"])["lines_added"].sum().rename("lines")
    nprs = prs.dropna(subset=["mc"]).groupby(["firm_id", "mc"]).size().rename("prs")
    nprs.index = nprs.index.set_names(["firm_id", "m"])
    ncom = com.dropna(subset=["m"]).groupby(["firm_id", "m"]).size().rename("commits")

    if a.active == "table":
        act["m"] = month_index(act["month"].astype(str).str.slice(0, 7) + "-01")
        nact = act.drop_duplicates(["firm_id", "worker_id", "m"]).groupby(["firm_id", "m"]).size().rename("active")
    else:
        ev = pd.concat([prs[["firm_id", "author_id", "mc"]].rename(columns={"mc": "m"}),
                        com[["firm_id", "author_id", "m"]]])
        nact = ev.dropna().drop_duplicates().groupby(["firm_id", "m"]).size().rename("active")

    agg = pd.concat([lines, nprs, ncom, nact], axis=1).reset_index().rename(columns={"m": "month"})
    agg["month"] = agg["month"].astype(int)
    pan = grid.merge(agg, on=["firm_id", "month"], how="left")
    for c in ["lines", "prs", "commits", "active"]:
        pan[c] = pan[c].fillna(0)
    pan = pan[pan.active > 0].copy()  # a per-worker outcome needs at least one active worker
    for c in ["lines", "prs", "commits"]:
        pan[c + "_pw"] = pan[c] / pan["active"]

    base = pan[pan.month == mb].set_index("firm_id")["active"].rename("base_eng")
    if a.baseline_fallback == "first":
        first = pan.sort_values("month").groupby("firm_id")["active"].first()
        base = base.reindex(first.index).fillna(first).rename("base_eng")
    pan = pan.merge(base.reset_index(), on="firm_id", how="inner")

    pan = pan.merge(adopt[["firm_id", "assistant_month", "agent_month"]], on="firm_id", how="left")
    cols = ["firm_id", "month", "cov_months", "active", "lines", "commits", "prs", "lines_pw", "commits_pw", "prs_pw",
            "base_eng", "assistant_month", "agent_month"]
    write_csv(pan[cols].sort_values(["firm_id", "month"]), a.out, made_up)
    print(f"panel written to {a.out}")


if __name__ == "__main__":
    main()
