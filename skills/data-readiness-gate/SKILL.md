---
name: data-readiness-gate
description: Check a CSV or BigQuery table for leakage, ID columns, missing values, constant columns, duplicates and class imbalance before training a classification model. Use before writing any BigQuery ML CREATE MODEL statement.
---
# Data Readiness Gate

Run this before training. Do not train on a dataset that returns BLOCKED.

## Steps
1. Ask the user for the data source and the target (label) column if not given.
2. Run the checker:
   - CSV: `python scripts/check.py --csv FILE --target COL`
   - BigQuery: `python scripts/check.py --table project.dataset.table --target COL`
3. Show the verdict and every finding in plain language.
4. For each BLOCK finding, ask the user whether the column would be known at
   prediction time. If not, it must be excluded.
5. Only then offer the generated SQL (add `--sql project.dataset.model`).
   The user reviews it before it runs, since training costs money.

## Limits
The checks are heuristics. PASS does not prove there is no leakage.
BigQuery mode reads at most `--limit` rows (default 50000), not a random sample.
