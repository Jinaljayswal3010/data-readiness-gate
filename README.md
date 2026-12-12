# Data Readiness Gate

An Agent Skill that checks a dataset **before** a model is trained on it, for
Code Vipassana Season 17 (Skill-Ville): Agentic Data Science on Google Cloud.

A model that learns from a column filled in *after* the outcome looks excellent
in testing and fails in real use. This skill blocks that, then writes BigQuery ML
SQL with the problem columns excluded.

## Try it (Python 3.9+, nothing to install)
    python data/make_sample.py
    python skills/data-readiness-gate/scripts/check.py \
      --csv data/students.csv --target at_risk --sql my-project.demo.risk_model
    python -m unittest discover -s tests

The sample run returns BLOCKED (exit code 2) because
`remedial_class_assigned` is decided from the outcome. The data is synthetic.

## Use it with an AI coding agent
Copy `skills/data-readiness-gate` into the skills folder your agent reads, then
ask: "Check my table before training a model."

## Use it with BigQuery
    pip install google-cloud-bigquery
    gcloud auth application-default login
    python skills/data-readiness-gate/scripts/check.py \
      --table PROJECT.DATASET.TABLE --target COLUMN --sql PROJECT.DATASET.MODEL

## Limits
- Heuristic checks on single columns; PASS does not prove there is no leakage.
- BigQuery mode reads up to 50,000 rows, not a random sample.
- The generated training SQL has not been run yet.

## Second example: food delivery (synthetic data)
    python3 skills/data-readiness-gate/scripts/check.py \
      --csv data/food_orders.csv --target delivered_late
It blocks `late_coupon_sent`, which is only known after an order is late.

## Tested on BigQuery (Code Vipassana Season 17, Lab 1 data)
Run on the synthetic AuraRetail view `v_customer_churn_features`, target `churned`:
5,000 rows checked, verdict REVIEW.
- `customer_id` looks like an identifier
- `last_campaign_id` is 43% missing (stored as `NONE`)

Lab: https://github.com/AbiramiSukumaran/project-01-data-science-agent

## My Lab 1 run
I ran the official lab notebook end to end ([saved output](lab-notes/lab1_run.ipynb)).
The data is synthetic, and the notebook code is from the lab, with small setup fixes.

- BigQuery ML boosted tree churn model: ROC AUC 0.88, recall 0.76, precision 0.59
- Spark segmentation found 4 customer groups, with churn from 2.1% to 55.4%
- Key columns such as `cust_tier_cd` have no description in the data
