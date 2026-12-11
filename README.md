# Improvement of "Artificial Intelligence in the Firm: Bottlenecks in Software Production" (Chen and Stratton)

Job market paper, Harvard University, November 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It was carried out on 10 December 2026. It holds code and no data.

## What is original and what is improved

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published no code and no data | (nothing of the authors' to copy) |
| `improved/` | Python code that dates each firm's adoption of AI coding assistants and agents, builds the firm-by-month panel of code output per active engineer, and estimates the event studies of Figure 3; the input layout; a test on made-up files; the list of choices | the census project |

## How to get the data

The Jellyfish records (pull requests, commits, active engineers by firm and month) are held by Jellyfish and shared
with the authors under an agreement. Nothing was obtained in this improvement. The input layout the code expects is in
`improved/out/layout.md`.

## Running

Python 3 with numpy, pandas and statsmodels. The commands are in `improved/README.md`. The census project ran the test
again from this repository's copy: all checks passed.
