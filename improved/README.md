# Code for Figure 3 of "Artificial Intelligence in the Firm: Bottlenecks in Software Production"

Fiona Chen and James Stratton, job market paper, Harvard University, version of November 14, 2026
(https://fion.ac/jellyfish.pdf). A version of November 19, 2026 is posted there now. A whole-file comparison of the two
texts found no change in the sample rules, the specification, the Figure 3 and Figure A7 notes, the robustness text,
the control notes or Appendix F.1; the changes are in wording, the descriptive figure notes and the references.

The authors published no code and no data. This folder holds Python code written from the paper that builds firm
adoption dates for AI coding assistants and agents, the firm-by-month panel of code output per active worker, and the
event studies of Figure 3. The main output it targets is Figure 3 Panel B: the effect of AI coding agents on lines of
code added per worker-month twelve months after adoption. The other five panels come from switches.

**The data are private.** They are Jellyfish's platform data on its client firms, used by the authors under a research
agreement (PAPER lines 16 and 40). There is no public stand-in. The code has been run only on tiny made-up files, to
show that it runs end to end. No number from those files is reported anywhere. Access to the data would have to be
granted by Jellyfish and the authors.

## What each script does

| script | input | output | what it does |
|---|---|---|---|
| `code/01_adoption.py` | ai_api.csv, gh_accounts.csv, commits.csv, prs.csv | adoption.csv | firm adoption month of assistants (Copilot or Cursor seats before July 2024), agents (earliest of the Claude Code API and the three GitHub signals of Appendix F.1) and code review tools |
| `code/patterns.tsv` | | | the bot account, commit message and PR body patterns printed in Appendix F.1, one per line; extend it with more tools |
| `code/02_panel.py` | firms.csv, activity.csv, prs.csv, commits.csv, adoption.csv | panel.csv | the firm-by-month panel: lines added, commits, PRs created, active workers, the per-worker outcomes, months since coverage began, baseline active engineers |
| `code/03_eventstudy.py` | panel.csv | event_*.csv, summary_*.txt | the two-way fixed effects event study of section 4.2 with the size and coverage controls, firm-clustered errors, the pooled coefficient, the baseline mean, a pre-trend test, and the line in the layout of the Figure 3 note |
| `code/common.py` | | | reading, writing, month arithmetic, the made-up mark |
| `test/run_test.py` | | test/RESULT.txt | writes made-up files in a temporary folder, runs the three scripts and their switches, writes passed or failed per check, deletes the folder |

The input columns, their types and the sample rules, each with its line in the paper, are in `out/layout.md`.

## How to run

Python 3 with pandas, numpy, scipy (tested with pandas 2.2.3, numpy 1.26.4, scipy 1.13.1).

```
python3 code/01_adoption.py   --indir data/ --out adoption.csv
python3 code/02_panel.py      --indir data/ --adoption adoption.csv --out panel.csv
python3 code/03_eventstudy.py --panel panel.csv --outdir results/
```

The last line gives Figure 3 Panel B. Other panels: `--treat assistant` (Panels A, C, E) and `--outcome commits` or
`--outcome prs` (Panels C to F). Test on made-up files: `python3 test/run_test.py` (under a minute).

## Switches

| script and switch | values | default | paper |
|---|---|---|---|
| `01 --assistant-cutoff` | YYYY-MM | 2024-07 | 5289 |
| `01 --agent-signals` | any of api, A, B, C | all four | 551-555, 5279-5390 |
| `02 --start`, `--end` | YYYY-MM | 2021-01, 2026-08 | 304 |
| `02 --lines-date` | created, merged | created | not stated (366, 2261-2263) |
| `02 --active` | table (JF list), events (any commit or PR) | table | 2263 |
| `02 --baseline-month` | YYYY-MM | 2023-01 | 418, 2816 |
| `02 --baseline-fallback` | first, drop | first | not stated |
| `03 --treat` | agent, assistant | agent | 1238-1250, 2137-2267 |
| `03 --outcome` | lines, commits, prs | lines | 2260-2267 |
| `03 --pre`, `--post`, `--report-k` | months | 8; 12 for agents, 16 for assistants; 12 | 1245-1252 |
| `03 --est-start`, `--est-end` | YYYY-MM | the panel | not stated |
| `03 --cov-bins` | bin edges | 6,12,18,24 | not stated (4592, 4678) |
| `03 --min-obs` | pre-and-post, none | pre-and-post | 412, not quantified |
| `03 --baseline` | window (-8 to -1), km1, allpre | window | not stated for Figure 3 (4584) |
| `03 --winsorize` | percentile, 0 = off | 0 | 4676 (other figures only) |
| `03 --never-adopters` | flag | off | Figure A7 Panel B, 1358-1359 |
| `03 --no-controls` | flag | off | Figure A7 Panel C, 1359-1360 |
| `03 --balanced` | flag (with --never-adopters) | off | Figure A7 Panel D, 1360-1364 |
| `03 --firm-totals` | flag | off | Figure A7 Panel E, 1365-1366 |
| `03 --method` | within, dummies | within | the dummies version exists to test the within version |

PAPER is the text of the version of November 14, 2026. Every choice the paper does not settle is in `out/choices.tsv`
(28 rows), with the line that bears on it.

## What would be checked with the data

Figure 3 Panel B's note: baseline mean 4,806.06; beta_12 2,113.65 (s.e. 1,401.59); pooled beta 1,084.59 (s.e. 715.68)
(PAPER line 2179). Figure A7: 57.7, 38.3, 73.8 and 77.6 percent of the baseline mean for its Panels B to E (PAPER lines
1357 to 1366). The descriptive medians before and after agent adoption, 3,679 and 6,482 lines per worker-month (PAPER
lines 1193 to 1194). The notes of the other five panels (PAPER lines 2159 to 2259). Match rule: beta_12 within 4 percent
of 2,113.65 with the same sign, and the baseline mean within 4 percent of 4,806.06.

Scale: the paper's sample holds about 298 million commits and 54 million pull requests (PAPER lines 361 and 364).
These will not load whole into pandas. On the real data, read the tables in chunks by firm, or compute the firm-month
counts and the signature matches in the database first and feed the scripts those results.

Not covered: the heterogeneity-robust estimators of Figure A7 Panel A, the IV of Figure A8, the Jira and review
outcomes, and the model of section 6.

## Test result

`test/RESULT.txt`: 22 checks, all passed (the scripts finish on a made-up plant and a made-up null; the agent adoption
month equals the planted earliest signal for every firm through each of the four sources, with decoy signatures
ignored; the assistant cutoff works; firms without consent or Jira are out; the window runs from -8 to 12 with k = -1
omitted; the planted effect at k = 12 lies inside the 95 percent interval and the interval excludes zero; under the
null zero lies inside it and the pre-period coefficients are not jointly rejected at 1 percent; firm and month dummies
give the same coefficients and clustered errors as the within version; every switch and Figure A7 variant finishes;
every output carries the made-up mark).
