# Input layout

The code reads six CSV files from one folder (`--indir`). They are the tables the paper describes from the Jellyfish
(JF) platform, at the level of single events. Column names are the code's own: the authors' extract may name them
differently, and a short renaming step is all it needs. PAPER is the text of the version of November 14, 2026.

| file | one row per | columns (type) | paper |
|---|---|---|---|
| firms.csv | client firm | firm_id (text), research_consent (0/1), has_github (0/1), has_jira (0/1), coverage_start (date: the earlier of the starts of the firm's GitHub and Jira data in JF) | 304-306, 411-415, 1231-1233, 4678 |
| activity.csv | worker active in JF in a month | firm_id (text), worker_id (text), month (YYYY-MM) | 137, 418, 2263 |
| prs.csv | pull request | firm_id, pr_id, author_id (text), created_at (date), merged_at (date or empty), lines_added (number), body (text) | 363-366, 5347-5348 |
| commits.csv | commit | firm_id, commit_id, author_id (text), committed_at (date), message (text) | 361-363, 5345-5346 |
| ai_api.csv | worker and AI tool | firm_id, worker_id (text), tool (GC = GitHub Copilot, CURS = Cursor, CC = Claude Code), first_use (date) | 537-555, 5284-5290 |
| gh_accounts.csv | GitHub account seen in a firm | firm_id, login, name (text), first_seen (date of first appearance in the firm) | 5292-5297 |

Sample rules, in the order the code applies them:

1. Firms that opted in to research use and have both GitHub and Jira data (PAPER lines 413 to 415).
2. Months from January 2021 to August 2026 (PAPER line 304), and only from the month the firm's coverage began.
3. Firm-months with at least one active worker (the per-worker outcome needs a denominator).
4. For each tool, firms that adopt it during the sample period (PAPER line 1233); never adopters only in the Figure
   A7 Panel B and D variants (PAPER lines 1358 to 1364).
5. An adopter needs at least one month in the eight before adoption and one in the twelve after (the paper's first
   restriction, PAPER line 412, is not quantified; a switch).

Adoption dates (PAPER lines 550 to 555, 5279 to 5390): assistants, the earliest first use of GitHub Copilot or Cursor
before July 2024; agents, the earliest of the Claude Code first use and three GitHub signals (agent bot accounts,
commit message signatures, PR body signatures); code review tools, the earliest review bot account. The patterns are
in code/patterns.tsv, copied from the two tables of Appendix F.1 (PDF pages 99 and 100).
