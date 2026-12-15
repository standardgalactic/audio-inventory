#!/usr/bin/env python3

import csv
from collections import defaultdict

with open(
    "inventories/unified-recording-chronology.tsv",
    encoding="utf-8"
) as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

months = defaultdict(lambda: {
    "primary_recordings": 0,
    "supplementary_recordings": 0,
    "total_recordings": 0,
    "measured_recordings": 0,
    "primary_seconds": 0.0,
    "supplementary_seconds": 0.0,
    "word_count": 0,
})

for r in rows:

    month = (
        r["chronology_time"][:7]
        if r["chronology_time"]
        else "undated"
    )

    m = months[month]

    population = r["population"]

    m[f"{population}_recordings"] += 1
    m["total_recordings"] += 1
    m["word_count"] += int(r["word_count"])

    if r["duration_seconds"]:
        m["measured_recordings"] += 1
        m[f"{population}_seconds"] += float(
            r["duration_seconds"]
        )

fields = [
    "month",
    "primary_recordings",
    "supplementary_recordings",
    "total_recordings",
    "measured_recordings",
    "primary_hours",
    "supplementary_hours",
    "total_hours",
    "word_count",
    "cumulative_recordings",
    "cumulative_hours",
    "cumulative_words",
]

cumulative_recordings = 0
cumulative_hours = 0.0
cumulative_words = 0

output = []

for month, m in sorted(months.items()):

    primary_hours = m["primary_seconds"] / 3600

    supplementary_hours = (
        m["supplementary_seconds"] / 3600
    )

    hours = primary_hours + supplementary_hours

    cumulative_recordings += m["total_recordings"]
    cumulative_hours += hours
    cumulative_words += m["word_count"]

    output.append({
        "month": month,
        "primary_recordings":
            m["primary_recordings"],
        "supplementary_recordings":
            m["supplementary_recordings"],
        "total_recordings":
            m["total_recordings"],
        "measured_recordings":
            m["measured_recordings"],
        "primary_hours":
            f"{primary_hours:.4f}",
        "supplementary_hours":
            f"{supplementary_hours:.4f}",
        "total_hours": f"{hours:.4f}",
        "word_count": m["word_count"],
        "cumulative_recordings":
            cumulative_recordings,
        "cumulative_hours":
            f"{cumulative_hours:.4f}",
        "cumulative_words":
            cumulative_words,
    })

path = "analysis/unified-monthly-chronology.tsv"

with open(
    path, "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(output)

print("MONTHLY RECORDING CHRONOLOGY")
print()

print(
    f"{'Month':<9}"
    f"{'Primary':>9}"
    f"{'Supp.':>8}"
    f"{'Total':>8}"
    f"{'Hours':>10}"
    f"{'Words':>13}"
)

for r in output:
    print(
        f"{r['month']:<9}"
        f"{r['primary_recordings']:>9}"
        f"{r['supplementary_recordings']:>8}"
        f"{r['total_recordings']:>8}"
        f"{float(r['total_hours']):>10.2f}"
        f"{r['word_count']:>13,}"
    )

print()
print("Output:", path)
