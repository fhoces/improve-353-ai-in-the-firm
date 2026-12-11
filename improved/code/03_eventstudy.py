"""Event study of AI adoption on code output (PAPER section 4.2, lines 1214 to 1253; Figure 3, lines 2137 to 2267).

Activity_fm = firm FE + month FE + sum_{k != -1} beta_k 1{m - AI_f = k} + theta_m X_f + coverage bins + e_fm,
with the months beyond the window binned into one indicator on each side, standard errors clustered by firm.
X_f is log baseline active engineers, interacted with month; coverage bins are binned months since the firm's
coverage began (PAPER lines 4592, 4677 to 4678). The pooled coefficient compares months 0 to post with the pre
months of the window (PAPER lines 4583 to 4586).

Input: panel.csv from 02_panel.py. Outputs in --outdir: event_<treat>_<outcome><tag>.csv (one row per k) and
summary_<treat>_<outcome><tag>.txt (the line in the layout of the Figure 3 note, the pre-trend test, counts).
"""
import argparse
import os

import numpy as np
import pandas as pd
from scipy import stats

from common import die, read_csv, write_csv, write_text

OUTCOMES = {"lines": "lines_pw", "commits": "commits_pw", "prs": "prs_pw"}
TOTALS = {"lines": "lines", "commits": "commits", "prs": "prs"}


def kname(k):
    return f"k_m{-k}" if k < 0 else f"k_{k}"


def absorb(M, g1, g2, tol=1e-12, maxit=10000):
    """Remove firm and month means from every column of M by alternating projections."""
    M = M.astype(float).copy()
    n1, n2 = g1.max() + 1, g2.max() + 1
    c1 = np.bincount(g1, minlength=n1)[:, None]
    c2 = np.bincount(g2, minlength=n2)[:, None]
    for _ in range(maxit):
        s1 = np.zeros((n1, M.shape[1]))
        np.add.at(s1, g1, M)
        M -= (s1 / c1)[g1]
        s2 = np.zeros((n2, M.shape[1]))
        np.add.at(s2, g2, M)
        d = (s2 / c2)[g2]
        M -= d
        if np.max(np.abs(d)) < tol:
            break
    return M


def cluster_vcov(X, u, cl, k_extra):
    """CR1: G/(G-1) * (N-1)/(N-K), K = columns of X plus absorbed month effects (firm effects nest in clusters)."""
    N, K = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    G = cl.max() + 1
    S = np.zeros((G, K))
    np.add.at(S, cl, X * u[:, None])
    meat = S.T @ S
    adj = G / (G - 1) * (N - 1) / (N - K - k_extra)
    return adj * XtX_inv @ meat @ XtX_inv


def build(pan, a, pooled):
    tcol = {"assistant": "assistant_month", "agent": "agent_month"}[a.treat]
    pre, post = a.pre, a.post
    d = pan.copy()
    if a.est_start:
        d = d[d.month >= int(a.est_start[:4]) * 12 + int(a.est_start[5:7]) - 1]
    if a.est_end:
        d = d[d.month <= int(a.est_end[:4]) * 12 + int(a.est_end[5:7]) - 1]
    lo, hi = d.month.min(), d.month.max()
    adopt = d[tcol]
    is_adopter = adopt.notna() & (adopt >= lo) & (adopt <= hi)  # adopts during the sample period (PAPER line 1233)
    d["adopter"] = is_adopter
    d["k"] = (d.month - adopt).where(is_adopter)

    # Sample restriction 1 (PAPER line 412, not quantified): an adopter needs at least one month in the pre
    # window and one in the post window.
    if a.min_obs == "pre-and-post":
        ok = d[d.adopter].groupby("firm_id")["k"].agg(lambda s: ((s >= -pre) & (s <= -1)).any() and ((s >= 0) & (s <= post)).any())
        good = set(ok[ok].index)
    else:
        good = set(d[d.adopter].firm_id)
    if a.balanced:
        full = d[d.adopter & d.k.between(-pre, post)].groupby("firm_id")["k"].nunique()
        good = set(full[full == pre + post + 1].index) & good
    keep = d.firm_id.isin(good)
    if a.never_adopters:
        keep |= d[tcol].isna()
    d = d[keep].copy()
    if d.empty:
        die("no firm left in the estimation sample")

    yname = TOTALS[a.outcome] if a.firm_totals else OUTCOMES[a.outcome]
    d["y"] = d[yname].astype(float)
    if a.winsorize:
        d["y"] = d["y"].clip(upper=d["y"].quantile(a.winsorize / 100.0))

    cols = []
    k = d["k"]
    if pooled:
        d["post"] = (k.between(0, post)).astype(float)
        cols.append("post")
    else:
        for j in range(-pre, post + 1):
            if j == -1:
                continue
            d[kname(j)] = (k == j).astype(float)
            cols.append(kname(j))
    d["bin_pre"] = (k < -pre).astype(float)
    d["bin_post"] = (k > post).astype(float)
    cols += ["bin_pre", "bin_post"]

    if not a.no_controls:
        lb = np.log(d["base_eng"].astype(float))
        months = sorted(d.month.unique())
        for m in months[1:]:  # one month left out: its interaction is a firm constant, absorbed by firm effects
            c = f"size_x_{m}"
            d[c] = lb * (d.month == m)
            cols.append(c)
        edges = [int(e) for e in a.cov_bins.split(",")]
        b = np.digitize(d["cov_months"], edges)
        for j in range(1, len(edges) + 1):
            c = f"cov_bin_{j}"
            d[c] = (b == j).astype(float)
            cols.append(c)
    return d, cols


def estimate(d, cols, method):
    g1 = pd.factorize(d.firm_id)[0]
    g2 = pd.factorize(d.month)[0]
    y = d["y"].to_numpy(float)
    X = d[cols].to_numpy(float)
    if method == "within":
        Z = absorb(np.column_stack([y, X]), g1, g2)
        yt, Xt = Z[:, 0], Z[:, 1:]
        live = np.abs(Xt).max(axis=0) > 1e-9  # columns with no variation left after the effects
        Xt = Xt[:, live]
        k_extra = g2.max()  # month effects, one left out against the firm effects
    else:  # dummies: firm and month indicators in the design itself (test of the within version)
        F = np.eye(g1.max() + 1)[g1]
        T = np.eye(g2.max() + 1)[g2][:, 1:]
        live = np.abs(X).max(axis=0) > 1e-9
        Xt = np.column_stack([X[:, live], F, T])
        yt = y
        k_extra = 0
    beta = np.linalg.lstsq(Xt, yt, rcond=None)[0]
    u = yt - Xt @ beta
    if method == "within":
        V = cluster_vcov(Xt, u, g1, k_extra)
    else:
        V = cluster_vcov(Xt, u, g1, 0)
        # The firm dummies nest in the clusters: drop them from K, as the within version does.
        N, K = Xt.shape
        G = g1.max() + 1
        nf = g1.max() + 1
        V = V * (N - K) / (N - (K - nf))
    names = [c for c, l in zip(cols, live) if l]
    nb = len(names)
    return pd.Series(beta[:nb], index=names), pd.DataFrame(V[:nb, :nb], index=names, columns=names)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--panel", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--treat", choices=["assistant", "agent"], default="agent", help="Figure 3 Panel B is agent")
    ap.add_argument("--outcome", choices=["lines", "commits", "prs"], default="lines", help="Panel B is lines")
    ap.add_argument("--pre", type=int, default=8, help="pre months in the window (PAPER line 1245)")
    ap.add_argument("--post", type=int, default=None,
                    help="post months in the window: 12 for agents, 16 for assistants (PAPER lines 1245 to 1250)")
    ap.add_argument("--report-k", type=int, default=12, help="coefficient reported (PAPER line 1252)")
    ap.add_argument("--est-start", default="", help="first month of the estimation sample, YYYY-MM (default: panel)")
    ap.add_argument("--est-end", default="", help="last month of the estimation sample, YYYY-MM (default: panel)")
    ap.add_argument("--cov-bins", default="6,12,18,24",
                    help="edges of the bins of months since coverage began (not stated)")
    ap.add_argument("--min-obs", choices=["pre-and-post", "none"], default="pre-and-post",
                    help="sample restriction 1 for adopters (PAPER line 412, not quantified)")
    ap.add_argument("--baseline", choices=["window", "km1", "allpre"], default="window",
                    help="baseline mean over adopters' months -pre..-1, month -1 only, or all months before adoption")
    ap.add_argument("--winsorize", type=float, default=0, help="clip the outcome at this percentile (0 = off)")
    ap.add_argument("--never-adopters", action="store_true", help="Figure A7 Panel B: add never adopters")
    ap.add_argument("--no-controls", action="store_true", help="Figure A7 Panel C: no size or coverage controls")
    ap.add_argument("--balanced", action="store_true",
                    help="Figure A7 Panel D: adopters observed in every month -pre..post (use with --never-adopters)")
    ap.add_argument("--firm-totals", action="store_true", help="Figure A7 Panel E: firm totals, not per worker")
    ap.add_argument("--method", choices=["within", "dummies"], default="within")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    if a.post is None:
        a.post = 12 if a.treat == "agent" else 16

    pan = read_csv(a.panel, dtype={"firm_id": str})
    made_up = pan.attrs["made_up"]
    pan["assistant_month"] = pd.to_numeric(pan["assistant_month"], errors="coerce")
    pan["agent_month"] = pd.to_numeric(pan["agent_month"], errors="coerce")
    os.makedirs(a.outdir, exist_ok=True)

    d, cols = build(pan, a, pooled=False)
    b, V = estimate(d, cols, a.method)
    se = np.sqrt(np.diag(V))
    z = stats.norm.ppf(0.975)
    ev = []
    for j in range(-a.pre, a.post + 1):
        n = d[d.k == j].firm_id.nunique()
        if j == -1:
            ev.append((j, 0.0, 0.0, 0.0, 0.0, n))
            continue
        c = kname(j)
        if c in b.index:
            s = float(np.sqrt(V.loc[c, c]))
            ev.append((j, float(b[c]), s, float(b[c]) - z * s, float(b[c]) + z * s, n))
        else:
            ev.append((j, np.nan, np.nan, np.nan, np.nan, n))
    ev = pd.DataFrame(ev, columns=["k", "coef", "se", "ci_low", "ci_high", "firms_at_k"])

    adopters = d[d.adopter]
    if a.baseline == "window":
        base = adopters[adopters.k.between(-a.pre, -1)]["y"].mean()
    elif a.baseline == "km1":
        base = adopters[adopters.k == -1]["y"].mean()
    else:
        base = adopters[adopters.k < 0]["y"].mean()
    ev["pct_of_baseline"] = 100 * ev["coef"] / base

    pre_names = [kname(j) for j in range(-a.pre, -1) if kname(j) in b.index]
    bp, Vp = b[pre_names].to_numpy(), V.loc[pre_names, pre_names].to_numpy()
    wald = float(bp @ np.linalg.pinv(Vp) @ bp)
    p_pre = float(1 - stats.chi2.cdf(wald, len(pre_names)))

    dp, colsp = build(pan, a, pooled=True)
    bpool, Vpool = estimate(dp, colsp, a.method)

    tag = f"{a.treat}_{a.outcome}{a.tag}"
    write_csv(ev, os.path.join(a.outdir, f"event_{tag}.csv"), made_up)
    r = ev.set_index("k").loc[a.report_k]
    line = (f"Baseline mean = {base:.2f}. β{a.report_k} = {r.coef:.2f} (s.e. = {r.se:.2f}). "
            f"Pooled β = {bpool['post']:.2f} (s.e. = {np.sqrt(Vpool.loc['post', 'post']):.2f}).")
    txt = (f"{line}\n"
           f"beta_{a.report_k} as percent of baseline mean: {100 * r.coef / base:.1f}\n"
           f"pre-period coefficients jointly zero: chi2({len(pre_names)}) = {wald:.3f}, p = {p_pre:.3f}\n"
           f"firm-months: {len(d)}; firms: {d.firm_id.nunique()}; adopters: {adopters.firm_id.nunique()}\n"
           f"settings: {vars(a)}\n")
    write_text(txt, os.path.join(a.outdir, f"summary_{tag}.txt"), made_up)
    print(f"written: event_{tag}.csv and summary_{tag}.txt in {a.outdir}")


if __name__ == "__main__":
    main()
