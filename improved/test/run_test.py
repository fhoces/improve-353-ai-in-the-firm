"""Test of the three scripts on tiny made-up files (header line "MADE UP, FOR EXECUTION ONLY").

Writes made-up inputs to a temporary folder, runs 01 to 03 there, and writes only "passed" or "failed" per check to
test/RESULT.txt. No number from the made-up files is written anywhere; the temporary folder is deleted.
"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")
sys.path.insert(0, CODE)
from common import MARK, read_csv  # noqa: E402

M0 = 2021 * 12  # 2021-01
M1 = 2026 * 12 + 7  # 2026-08


def lab(m, day=15):
    return f"{m // 12:04d}-{m % 12 + 1:02d}-{day:02d}"


def write(df, path):
    with open(path, "w", newline="") as fh:
        fh.write(MARK + "\n")
        df.to_csv(fh, index=False)


def make(dirn, delta, seed):
    """Made-up event-level tables. delta: lines added per PR at full effect after agent adoption."""
    rng = np.random.default_rng(seed)
    nf = 50
    firms, api, acc, prs, com, act = [], [], [], [], [], []
    plan = {}
    truth_rows = []
    for f in range(nf):
        fid = f"F{f:03d}"
        cov0 = M0 + int(rng.integers(0, 30))
        consent = 0 if f in (1, 2) else 1
        jira = 0 if f == 3 else 1
        firms.append((fid, consent, 1, jira, lab(cov0, 1)))
        nw = int(rng.integers(4, 26))
        fe = rng.normal(0, 0.3)
        # assistants: GitHub Copilot seat activation for 30 firms; firm 4 has only Cursor after the cutoff
        asst = None
        if f < 30:
            asst = 2023 * 12 + 1 + int(rng.integers(0, 15))
            api.append((fid, "w0", "GC", lab(asst)))
            api.append((fid, "w1", "GC", lab(asst + 2)))
        if f == 4 or f == 40:
            api.append((fid, "w2", "CURS", lab(2024 * 12 + 8)))
        # agents: 40 adopters, one source each sets the earliest date; 10 never adopt
        agent = None
        if f < 40:
            agent = 2024 * 12 + 10 + int(rng.integers(0, 16))
            src = ["api", "A", "B", "C"][f % 4]
            if src == "api":
                api.append((fid, "w3", "CC", lab(agent)))
            elif src == "A":
                acc.append((fid, "devin-ai-integration[bot]", "Devin", lab(agent, 3)))
            elif src == "B":
                com.append((fid, "c-sig", "w0", lab(agent, 20), "fix\n\nCo-authored-by: Claude <noreply@anthropic.com>"))
            else:
                prs.append((fid, "p-sig", "w0", lab(agent, 9), "", 10, "Summary\nGenerated with [Claude Code]"))
            # a later signal of another kind must not move the date
            acc.append((fid, "copilot-swe-agent[bot]", "Copilot", lab(agent + 3)))
        # decoys: a Claude co-author line without the address, a review bot before agent adoption
        com.append((fid, "c-decoy", "w1", lab(2023 * 12 + 5), "Co-authored-by: Claude Shannon <cs@example.com>"))
        acc.append((fid, "coderabbitai[bot]", "CodeRabbit", lab(2024 * 12 + 2)))
        plan[fid] = (asst, agent, consent, jira)

        months = np.arange(cov0, M1 + 1)
        size_trend = 0.004 * np.log(nw)
        for m in months:
            active = rng.random(nw) < 0.9
            ws = np.flatnonzero(active)
            for w in ws:
                act.append((fid, f"w{w}", lab(m)[:7]))
            n_pr = rng.poisson(2.0, len(ws))
            if n_pr.sum() == 0:
                continue
            base = np.exp(6.0 + fe + size_trend * (m - M0) + 0.003 * (m - M0)) * rng.lognormal(0, 0.5, n_pr.sum())
            k = (m - agent) if agent is not None else -99
            eff = delta * min(k + 1, 13) / 13 if k >= 0 else 0.0
            lines = np.round(base + eff)
            if agent is not None and k == 12 and len(ws) > 0:
                truth_rows.append((fid, (np.round(base + eff).sum() - np.round(base).sum()) / len(ws)))
            authors = np.repeat(ws, n_pr)
            mdays = rng.integers(1, 29, n_pr.sum())
            for i in range(n_pr.sum()):
                merged = lab(m + (1 if mdays[i] > 20 else 0), 5) if rng.random() < 0.85 else ""
                prs.append((fid, f"p{m}-{i}", f"w{authors[i]}", lab(m, int(mdays[i])), merged, lines[i], "routine change"))
            n_c = rng.poisson(5.0, len(ws))
            for w, c in zip(ws, n_c):
                for j in range(c):
                    com.append((fid, f"c{m}-{w}-{j}", f"w{w}", lab(m, 10), "update"))
    write(pd.DataFrame(firms, columns=["firm_id", "research_consent", "has_github", "has_jira", "coverage_start"]),
          os.path.join(dirn, "firms.csv"))
    write(pd.DataFrame(api, columns=["firm_id", "worker_id", "tool", "first_use"]), os.path.join(dirn, "ai_api.csv"))
    write(pd.DataFrame(acc, columns=["firm_id", "login", "name", "first_seen"]), os.path.join(dirn, "gh_accounts.csv"))
    write(pd.DataFrame(prs, columns=["firm_id", "pr_id", "author_id", "created_at", "merged_at", "lines_added", "body"]),
          os.path.join(dirn, "prs.csv"))
    write(pd.DataFrame(com, columns=["firm_id", "commit_id", "author_id", "committed_at", "message"]),
          os.path.join(dirn, "commits.csv"))
    write(pd.DataFrame(act, columns=["firm_id", "worker_id", "month"]), os.path.join(dirn, "activity.csv"))
    truth = float(np.mean([t for _, t in truth_rows])) if truth_rows else 0.0
    return plan, truth


def run(*args):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    return r.returncode == 0, r.stderr


def main():
    checks = []
    add = lambda name, ok: checks.append((name, "passed" if ok else "failed"))
    tmp = tempfile.mkdtemp(prefix="t353_")
    try:
        for scen, delta in [("plant", 300.0), ("null", 0.0)]:
            dd = os.path.join(tmp, scen)
            os.makedirs(dd)
            plan, truth = make(dd, delta, seed=353)
            ok1, e1 = run(os.path.join(CODE, "01_adoption.py"), "--indir", dd, "--out", os.path.join(dd, "adoption.csv"))
            ok2, e2 = run(os.path.join(CODE, "02_panel.py"), "--indir", dd, "--adoption", os.path.join(dd, "adoption.csv"),
                          "--out", os.path.join(dd, "panel.csv"))
            od = os.path.join(dd, "out")
            ok3, e3 = run(os.path.join(CODE, "03_eventstudy.py"), "--panel", os.path.join(dd, "panel.csv"), "--outdir", od)
            add(f"{scen}: the three scripts finish", ok1 and ok2 and ok3)
            if not (ok1 and ok2 and ok3):
                print(e1, e2, e3)
                continue
            ad = read_csv(os.path.join(dd, "adoption.csv"), dtype={"firm_id": str}).set_index("firm_id")
            good_agent = all((pd.isna(ad.loc[f, "agent_month"]) if p[1] is None else int(ad.loc[f, "agent_month"]) == p[1])
                             for f, p in plan.items())
            good_asst = all((pd.isna(ad.loc[f, "assistant_month"]) if p[0] is None else int(ad.loc[f, "assistant_month"]) == p[0])
                            for f, p in plan.items())
            good_rev = (ad["review_month"] == 2024 * 12 + 2).all()
            add(f"{scen}: agent adoption month equals the planted earliest signal for every firm (API, bot, commit, PR body), decoys ignored", good_agent)
            add(f"{scen}: assistant month equals the planted Copilot seat month; Cursor after the cutoff not counted", good_asst)
            add(f"{scen}: review bot sets the review month", bool(good_rev))
            pan = read_csv(os.path.join(dd, "panel.csv"), dtype={"firm_id": str})
            dropped = {f for f, p in plan.items() if p[2] == 0 or p[3] == 0}
            add(f"{scen}: firms without consent or Jira are out of the panel", not (set(pan.firm_id) & dropped))
            ev = read_csv(os.path.join(od, "event_agent_lines.csv"))
            km1 = ev[ev.k == -1]
            add(f"{scen}: event window runs from -8 to 12 and k = -1 is the omitted month",
                list(ev.k) == list(range(-8, 13)) and float(km1.coef.iloc[0]) == 0.0)
            r12 = ev[ev.k == 12].iloc[0]
            summ = open(os.path.join(od, "summary_agent_lines.txt")).read()
            p_pre = float(summ.split("p = ")[1].split("\n")[0])
            if scen == "plant":
                add("plant: the planted effect at k = 12 lies inside the 95 percent interval", r12.ci_low <= truth <= r12.ci_high)
                add("plant: the k = 12 interval excludes zero", r12.ci_low > 0)
            else:
                add("null: zero lies inside the k = 12 interval", r12.ci_low <= 0 <= r12.ci_high)
                add("null: pre-period coefficients not jointly rejected at 1 percent", p_pre > 0.01)
            outs = [os.path.join(od, n) for n in os.listdir(od)] + [os.path.join(dd, "adoption.csv"), os.path.join(dd, "panel.csv")]
            add(f"{scen}: every output carries the made-up mark", all(open(p).readline().strip() == MARK for p in outs))

            if scen == "plant":
                ok, e = run(os.path.join(CODE, "03_eventstudy.py"), "--panel", os.path.join(dd, "panel.csv"),
                            "--outdir", od, "--method", "dummies", "--tag", "_dummies")
                if ok:
                    a = read_csv(os.path.join(od, "event_agent_lines.csv"))
                    b = read_csv(os.path.join(od, "event_agent_lines_dummies.csv"))
                    same_b = np.allclose(a.coef, b.coef, rtol=1e-6, atol=1e-6)
                    same_s = np.allclose(a.se, b.se, rtol=1e-6, atol=1e-6)
                else:
                    print(e)
                    same_b = same_s = False
                add("plant: firm and month dummies give the same coefficients as the within version", same_b)
                add("plant: and the same clustered standard errors", same_s)
                variants = [
                    ["--never-adopters", "--tag", "_A7B"], ["--no-controls", "--tag", "_A7C"],
                    ["--never-adopters", "--balanced", "--tag", "_A7D"], ["--firm-totals", "--tag", "_A7E"],
                    ["--treat", "assistant"], ["--outcome", "commits"], ["--outcome", "prs"],
                    ["--baseline", "km1", "--tag", "_km1"], ["--winsorize", "99", "--tag", "_w99"],
                    ["--est-start", "2023-01", "--tag", "_from2023"], ["--cov-bins", "3,12", "--tag", "_bins"],
                ]
                res = [run(os.path.join(CODE, "03_eventstudy.py"), "--panel", os.path.join(dd, "panel.csv"),
                           "--outdir", od, *v)[0] for v in variants]
                add("plant: the Figure A7 variants, the assistant arm, the commits and PR outcomes and the switches all finish", all(res))
                pv = os.path.join(dd, "panel_merged_events.csv")
                ok_a, _ = run(os.path.join(CODE, "02_panel.py"), "--indir", dd, "--adoption", os.path.join(dd, "adoption.csv"),
                              "--out", pv, "--lines-date", "merged", "--active", "events")
                ok_b, _ = run(os.path.join(CODE, "03_eventstudy.py"), "--panel", pv, "--outdir", od, "--tag", "_merged_events") if ok_a else (False, "")
                add("plant: lines by merge date and active workers from events finish", ok_a and ok_b)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(HERE, "RESULT.txt"), "w") as fh:
        fh.write("Test on made-up files (seed 353). Only passed or failed is reported.\n")
        for name, v in checks:
            fh.write(f"{v}\t{name}\n")
    for name, v in checks:
        print(v, name)


if __name__ == "__main__":
    main()
