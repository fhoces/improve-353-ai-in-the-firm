"""Firm adoption months of AI coding assistants, agents and code review tools (PAPER lines 537 to 555, 5279 to 5390).

Inputs (see out/layout.md): ai_api.csv, gh_accounts.csv, commits.csv, prs.csv.
Output: adoption.csv, one row per firm: assistant_month, agent_month, review_month (integer month index,
empty when the firm never adopts) and the source that set each date.
"""
import argparse
import os

import pandas as pd

from common import any_made_up, die, month_index, read_csv, write_csv

HERE = os.path.dirname(os.path.abspath(__file__))


def load_patterns(path):
    p = pd.read_csv(path, sep="\t", dtype=str)
    p["parts"] = p["pattern"].str.split(" && ")
    return p


def match_any(text, parts_list):
    """Case-insensitive substring match; a pattern with ' && ' needs every part (PAPER line 5350)."""
    t = str(text).lower()
    for parts in parts_list:
        if all(part.lower() in t for part in parts):
            return True
    return False


def earliest(df, firm_col, date_col, label):
    if df.empty:
        return pd.DataFrame(columns=[firm_col, label])
    g = df.groupby(firm_col)[date_col].min().rename(label).reset_index()
    return g


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--indir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--patterns", default=os.path.join(HERE, "patterns.tsv"))
    ap.add_argument("--assistant-cutoff", default="2024-07",
                    help="assistant API first use counted only before this month (PAPER line 5289)")
    ap.add_argument("--agent-signals", default="api,A,B,C",
                    help="sources for the agent date, comma list of api, A, B, C (PAPER lines 551 to 555)")
    a = ap.parse_args()

    api = read_csv(os.path.join(a.indir, "ai_api.csv"), dtype={"firm_id": str, "worker_id": str, "tool": str})
    acc = read_csv(os.path.join(a.indir, "gh_accounts.csv"), dtype={"firm_id": str, "login": str, "name": str},
                   keep_default_na=False)
    com = read_csv(os.path.join(a.indir, "commits.csv"), dtype={"firm_id": str, "message": str},
                   keep_default_na=False)
    prs = read_csv(os.path.join(a.indir, "prs.csv"), dtype={"firm_id": str, "body": str}, keep_default_na=False)
    made_up = any_made_up(api, acc, com, prs)
    pat = load_patterns(a.patterns)
    sources = set(s.strip() for s in a.agent_signals.split(","))
    if not sources <= {"api", "A", "B", "C"}:
        die("--agent-signals takes api, A, B, C")

    api["m"] = month_index(api["first_use"])
    cutoff = int(month_index(pd.Series([a.assistant_cutoff + "-01"]))[0])
    tool = api["tool"].str.upper()
    unknown = sorted(set(tool) - {"GC", "CURS", "CC"})
    if unknown:
        die(f"unknown tool codes in ai_api.csv: {unknown} (expected GC, CURS, CC; PAPER lines 5288 to 5290)")

    # Assistants: earliest seat activation, GitHub Copilot or Cursor, before the cutoff (PAPER lines 550, 5288 to 5289)
    asst = api[tool.isin(["GC", "CURS"]) & (api["m"] < cutoff)]
    out = earliest(asst, "firm_id", "m", "assistant_month")

    pieces = []
    if "api" in sources:
        pieces.append(earliest(api[tool == "CC"], "firm_id", "m", "api"))
    # Signal A: bot accounts by login or name (PAPER lines 5292 to 5297)
    acc["m"] = month_index(acc["first_seen"])
    a_parts = {c: pat[(pat.signal == "A") & (pat.category == c)]["parts"].tolist() for c in ["agent", "review"]}
    acc_agent = acc[acc.apply(lambda r: match_any(r["login"], a_parts["agent"]) or match_any(r["name"], a_parts["agent"]), axis=1)]
    acc_review = acc[acc.apply(lambda r: match_any(r["login"], a_parts["review"]) or match_any(r["name"], a_parts["review"]), axis=1)]
    if "A" in sources:
        pieces.append(earliest(acc_agent, "firm_id", "m", "A"))
    # Signal B: commit messages; classified as agent signals (PAPER lines 5345 to 5346)
    if "B" in sources:
        com["m"] = month_index(com["committed_at"])
        b_parts = pat[pat.signal == "B"]["parts"].tolist()
        pieces.append(earliest(com[com["message"].map(lambda t: match_any(t, b_parts))], "firm_id", "m", "B"))
    # Signal C: PR bodies; agent signals (PAPER lines 5347 to 5348)
    if "C" in sources:
        prs["m"] = month_index(prs["created_at"])
        c_parts = pat[pat.signal == "C"]["parts"].tolist()
        pieces.append(earliest(prs[prs["body"].map(lambda t: match_any(t, c_parts))], "firm_id", "m", "C"))

    firms = pd.DataFrame({"firm_id": sorted(set(api.firm_id) | set(acc.firm_id) | set(com.firm_id) | set(prs.firm_id))})
    ag = firms.copy()
    for p in pieces:
        ag = ag.merge(p, on="firm_id", how="left")
    cols = [c for c in ["api", "A", "B", "C"] if c in ag.columns]
    ag[cols] = ag[cols].astype("float")
    ag["agent_month"] = ag[cols].min(axis=1)
    ag["agent_source"] = ag[cols].idxmin(axis=1, skipna=True).where(ag["agent_month"].notna(), "")

    rev = earliest(acc_review, "firm_id", "m", "review_month")  # earliest GitHub signal (PAPER line 555)

    res = firms.merge(out, on="firm_id", how="left").merge(ag[["firm_id", "agent_month", "agent_source"]], on="firm_id",
                                                           how="left").merge(rev, on="firm_id", how="left")
    for c in ["assistant_month", "agent_month", "review_month"]:
        res[c] = res[c].astype("Int64")
    write_csv(res, a.out, made_up)
    print(f"adoption: {len(res)} firms written to {a.out}")


if __name__ == "__main__":
    main()
