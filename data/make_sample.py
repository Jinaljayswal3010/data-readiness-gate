"""Creates a SYNTHETIC student dataset with deliberate problems. Not real data."""
import csv, random
from pathlib import Path
random.seed(17)
rows = []
for i in range(1, 501):
    attendance, hours = random.randint(40, 100), random.randint(0, 30)
    at_risk = int(attendance + hours * 1.5 + random.gauss(0, 15) < 85)
    rows.append({
        "student_id": i, "attendance_pct": attendance, "study_hours": hours,
        "campus": "main",                                   # constant
        "remedial_class_assigned": "yes" if at_risk else "no",  # leak
        "parent_survey": "" if random.random() < 0.6 else random.randint(1, 5),
        "at_risk": at_risk})
with open(Path(__file__).parent / "students.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
