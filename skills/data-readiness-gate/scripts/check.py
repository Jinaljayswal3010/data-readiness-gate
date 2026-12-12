#!/usr/bin/env python3
"""Data readiness checks for classification datasets (standard library only for CSV)."""
import argparse, csv, re, sys
from collections import Counter, defaultdict

MISSING = {"", "null", "none", "nan", "na", "n/a"}

def is_missing(v):
    return v is None or str(v).strip().lower() in MISSING

def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def load_bigquery(table, limit):
    if not re.fullmatch(r"[\w\-]+\.\w+\.\w+", table):
        sys.exit("Table must look like project.dataset.table")
    from google.cloud import bigquery  # pip install google-cloud-bigquery
    client = bigquery.Client(project=table.split(".")[0])
    rows = client.query(f"SELECT * FROM `{table}` LIMIT {int(limit)}").result()
    return [{k: None if v is None else str(v) for k, v in r.items()} for r in rows]

def analyse(rows, target):
    if not rows:
        raise ValueError("Dataset is empty")
    if target not in rows[0]:
        raise ValueError(f"Target '{target}' not found. Columns: {list(rows[0])}")
    n, findings, exclude = len(rows), [], []

    def add(level, col, msg):
        findings.append((level, col, msg))

    labelled = [r for r in rows if not is_missing(r[target])]
    if len(labelled) < n:
        add("WARN", target, f"{n - len(labelled)} rows have no label")
    classes = Counter(r[target] for r in labelled)
    if len(classes) < 2:
        add("BLOCK", target, "target has fewer than 2 classes")
    elif min(classes.values()) / len(labelled) < 0.10:
        add("WARN", target, "class imbalance: smallest class is under 10%")

    dupes = n - len({tuple(r.values()) for r in rows})
    if dupes:
        add("WARN", "(rows)", f"{dupes} exact duplicate rows")

    for col in rows[0]:
        if col == target:
            continue
        values = [r[col] for r in rows if not is_missing(r[col])]
        missing = 1 - len(values) / n
        unique = len(set(values))
        if missing > 0.30:
            add("WARN", col, f"{missing:.0%} missing")
        if unique <= 1:
            add("WARN", col, "constant or empty; carries no signal")
            exclude.append(col)
            continue
        if re.search(r"(^|_)(id|uuid)$", col, re.I) and unique / len(values) > 0.95:
            add("WARN", col, "looks like an identifier")
            exclude.append(col)
            continue
        # Leakage: a repeated feature value almost perfectly determines the label.
        groups = defaultdict(Counter)
        for r in labelled:
            if not is_missing(r[col]):
                groups[r[col]][r[target]] += 1
        repeated = [c for c in groups.values() if sum(c.values()) >= 5]
        covered = sum(sum(c.values()) for c in repeated)
        if len(classes) >= 2 and covered >= 0.8 * len(labelled):
            purity = sum(max(c.values()) for c in repeated) / covered
            baseline = max(classes.values()) / len(labelled)
            if purity >= 0.99 and purity - baseline > 0.05:
                add("BLOCK", col, f"predicts the target {purity:.1%} of the time; possible leakage")
                exclude.append(col)

    levels = {f[0] for f in findings}
    verdict = "BLOCKED" if "BLOCK" in levels else "REVIEW" if "WARN" in levels else "PASS"
    return verdict, findings, exclude

def training_sql(model, source, target, exclude):
    for name in [target, *exclude]:
        if "`" in name or "\\" in name:
            raise ValueError(f"Unsafe column name: {name}")
    drop = f" EXCEPT ({', '.join(f'`{c}`' for c in exclude)})" if exclude else ""
    return (f"CREATE OR REPLACE MODEL `{model}`\n"
            f"OPTIONS (model_type='LOGISTIC_REG', input_label_cols=['{target}'],\n"
            f"         auto_class_weights=TRUE) AS\n"
            f"SELECT *{drop}\nFROM `{source}`\nWHERE `{target}` IS NOT NULL;")

def main():
    p = argparse.ArgumentParser()
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--csv")
    src.add_argument("--table")
    p.add_argument("--target", required=True)
    p.add_argument("--limit", type=int, default=50000)
    p.add_argument("--sql", metavar="MODEL", help="print BigQuery ML SQL for this model name")
    a = p.parse_args()
    rows = load_csv(a.csv) if a.csv else load_bigquery(a.table, a.limit)
    verdict, findings, exclude = analyse(rows, a.target)
    print(f"Rows checked: {len(rows)}\nVerdict: {verdict}")
    for level, col, msg in findings:
        print(f"  [{level}] {col}: {msg}")
    if a.sql:
        source = a.table or "PROJECT.DATASET.TABLE"
        print("\n-- Review before running. Excluded columns: " + (", ".join(exclude) or "none"))
        print(training_sql(a.sql, source, a.target, exclude))
    sys.exit(2 if verdict == "BLOCKED" else 0)

if __name__ == "__main__":
    main()
