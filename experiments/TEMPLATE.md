---
experiment: RT-E000            # unique id
hypothesis: RT-H000
status: planned                # planned | running | complete | abandoned
owner: <human>
agents: []                     # agent ids that contributed (with run ids)
git_commit: <sha at execution>
software_version: <package version>
environment: <OS, Python, library versions — paste `kav env`>
date: YYYY-MM-DD
---

# <Experiment title>

## Question
## Prediction (written before running)
## Setup
Inputs, fixtures, how they were generated (deterministic seeds).

## Procedure
Exact commands, in order.

## Results

| # | Test | Input | Command | Expected | Actual | Pass | Time (ms) | Evidence path |
|---|------|-------|---------|----------|--------|------|-----------|---------------|

## Interpretation
Supports / falsifies / inconclusive — and why. Observed facts vs assumptions vs predictions.

## Limitations
## Reproduction
```bash
git checkout <sha>
<commands>
```
## Review
Link to `evaluations/<id>.md`.
