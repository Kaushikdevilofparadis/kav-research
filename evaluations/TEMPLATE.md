---
evaluation: EV-000
subject: <experiment / code / publication id>
reviewer: <agent id or human>        # must not be an author of the subject
reviewer_run: <run id if agent>
date: YYYY-MM-DD
verdict: pending                     # accept | accept-with-changes | reject | pending
---

# Review of <subject>

## Claims under review
List each claim verbatim with its label (observed / established / assumption / hypothesis / prediction).

## Method check
Was the hypothesis stated before results? Are tests sufficient to falsify it? Is it reproducible from the stated commit?

## Security check
Key compromise · trust-root configuration · canonicalization · rollback/replay · path traversal · verify-to-execute gap · runtime compromise · revocation · overclaiming.

## Findings

| # | Severity | Finding | Evidence | Required change |
|---|----------|---------|----------|-----------------|

## Overclaiming check
Statements that exceed the evidence, with suggested wording.

## Verdict and conditions
