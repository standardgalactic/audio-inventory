#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (
    DEST / "results/sequential-coherence.tsv"
).open(encoding="utf-8") as f:
    records = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)

for row in records:
    month = row["chronology_time"][:7]
    groups[month].append(row)

results = []

for month, rows in sorted(groups.items()):

    excess = np.asarray([
        float(r["sequential_coherence_excess"])
        for r in rows
    ])

    segments = np.asarray([
        int(r["segment_count"])
        for r in rows
    ])

    qvalues = np.asarray([
        float(r["fdr_q"])
        for r in rows
    ])

    results.append({
        "month": month,
        "recordings": len(rows),
        "primary_recordings": sum(
            r["population"] == "primary"
            for r in rows
        ),
        "supplementary_recordings": sum(
            r["population"] == "supplementary"
            for r in rows
        ),
        "mean_segments": float(segments.mean()),
        "mean_coherence_excess": float(excess.mean()),
        "median_coherence_excess": float(np.median(excess)),
        "positive_fraction": float(np.mean(excess > 0)),
        "significant_fraction": float(np.mean(qvalues < 0.05)),
    })

output = DEST / "results/chronological-coherence.tsv"

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(results)

print("Monthly observations:", len(results))
print("Eligible recordings:", len(records))
print("Output:", output)
