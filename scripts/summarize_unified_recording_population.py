#!/usr/bin/env python3

import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path

source = Path(
    "inventories/unified-recording-chronology.tsv"
)

with source.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

primary = [
    r for r in rows
    if r["population"] == "primary"
]

supplementary = [
    r for r in rows
    if r["population"] == "supplementary"
]

dated = [
    r for r in rows
    if r["chronology_time"]
]

measured = [
    r for r in rows
    if r["duration_seconds"]
]

def seconds(records):
    return sum(
        (
            Decimal(r["duration_seconds"])
            for r in records
            if r["duration_seconds"]
        ),
        Decimal(0),
    )

def words(records):
    return sum(int(r["word_count"]) for r in records)

def hours(records):
    return seconds(records) / Decimal(3600)

first_primary = min(
    r["chronology_time"]
    for r in primary
    if r["chronology_time"]
)

early = [
    r for r in supplementary
    if r["chronology_time"]
    and r["chronology_time"] < first_primary
]

metrics = {
    "recording_families": len(rows),
    "primary_recordings": len(primary),
    "supplementary_recordings": len(supplementary),
    "chronological_coverage": len(dated),
    "duration_coverage": len(measured),
    "chronological_coverage_percent":
        f"{100 * len(dated) / len(rows):.4f}",
    "duration_coverage_percent":
        f"{100 * len(measured) / len(rows):.4f}",
    "primary_words": words(primary),
    "supplementary_words": words(supplementary),
    "total_words": words(rows),
    "primary_duration_hours": f"{hours(primary):.6f}",
    "supplementary_duration_hours":
        f"{hours(supplementary):.6f}",
    "total_duration_hours": f"{hours(rows):.6f}",
    "mean_duration_minutes":
        f"{seconds(measured) / len(measured) / 60:.6f}",
    "mean_words_per_recording":
        f"{words(rows) / len(rows):.6f}",
    "earliest_chronological_evidence":
        min(r["chronology_time"] for r in dated),
    "latest_chronological_evidence":
        max(r["chronology_time"] for r in dated),
    "earliest_primary_chronology": first_primary,
    "pre_primary_recordings": len(early),
    "pre_primary_words": words(early),
    "pre_primary_duration_hours": f"{hours(early):.6f}",
}

for field in ("chronology_source", "duration_source"):
    counts = Counter(r[field] for r in rows)

    for name, count in sorted(counts.items()):
        metrics[f"{field}:{name}"] = count

output = Path(
    "analysis/unified-recording-population-statistics.tsv"
)

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.writer(
        f, delimiter="\t", lineterminator="\n"
    )

    writer.writerow(["metric", "value"])
    writer.writerows(metrics.items())

for key, value in metrics.items():
    print(f"{key}: {value}")

print("\nOutput:", output)
