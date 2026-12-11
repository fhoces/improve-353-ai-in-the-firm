# Improvement report: Artificial Intelligence in the Firm: Bottlenecks in Software Production

| | |
|---|---|
| Study | Artificial Intelligence in the Firm: Bottlenecks in Software Production |
| Authors | Fiona Chen and James Stratton, 2026 |
| Version used | Job market paper of 14 November 2026 (the version of 19 November changes nothing the code follows) |
| Census score before | 3 of 7: method described in detail, no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the authors' data; mark "our code" |
| Date | 10 December 2026 |
| Done by | Claude Opus 5.5 (search, plan, code and checks), under the census project's improvement protocol |
| Cost | 5.83 dollars at list prices (search, plan, code and checks) |

## 1. Summary
The paper studies what AI coding tools did to software output at client firms of Jellyfish, an engineering analytics
company. Its main output, Figure 3 panel B, is that AI coding agents add 2,113.65 lines of code per engineer-month
twelve months after adoption (standard error 1,401.59), 44.0 percent of the baseline mean. The authors published no
code and the data are private. This repository adds Python code for the whole chain from the raw records to the
event studies of Figure 3. The study moves from 3 to 4 of 7: code now exists, though it cannot be run without the data.

## 2. What the authors published
The paper only. See `original/README.md`.

## 3. What was improved
Three scripts: adoption dates from the paper's matching patterns (its appendix F.1, in `code/patterns.tsv`), the
firm-by-month panel of output per active engineer, and the event studies (eight months before to twelve after, the
month before adoption omitted), with all six panels of Figure 3 and the variants of its appendix Figure A7.

## 4. How it was checked
Nothing can be compared with the paper: the data are private. A test on made-up files passed every check: adoption
months recovered with decoys ignored, the sample rules applied, a planted effect inside its 95 percent interval and a
null not rejected, firm dummies and the within estimator giving the same coefficients and clustered errors, every switch
running, and every output carrying the made-up mark. The census project ran the test again from this repository's
copy. No number from the made-up files is kept. The targets for real data are in `improved/README.md`.

## 5. What it does not do
It does not reproduce Figure 3. It does not cover the other estimators of Figure A7 panel A, the instrumental-variables
results of Figure A8 or the model of section 6. The real data hold about 298 million commits, so the tables will need
chunked reading.

## 6. Choices the paper does not state
All 28 in `improved/out/choices.tsv`, each with a switch. The main ones: the pull request date that places output in a
month (its creation); what makes an engineer active (Jellyfish's own list); the baseline size control; the coverage
bins; the baseline mean (adopters' months eight to one before adoption); the small-sample correction of the clustered
errors.

## 7. How to get the data
Jellyfish's records, shared with the authors under an agreement. The repository holds no data.

## 8. How to run it
Python 3; the commands are in `improved/README.md`.

## 9. Files
`original/README.md`: what the authors published. `improved/code/`: the scripts and the matching patterns.
`improved/out/`: the input layout and the choices. `improved/test/`: the test on made-up files.
