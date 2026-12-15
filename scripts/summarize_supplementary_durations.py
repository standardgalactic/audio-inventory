#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from statistics import median
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

families = read(
    "inventories/supplementary-chronology-survey.tsv"
)

evidence = read(
    "inventories/supplementary-duration-evidence.tsv"
)

groups = defaultdict(dict)

for r in evidence:
    if r["duration_status"] != "timed-transcript-endpoint":
        continue

    groups[r["cluster_id"]][r["content_hash"]] = float(
        r["last_cue_seconds"]
    )

fields = [
    "cluster_id",
    "representative_filename",
    "representative_words",
    "distinct_timed_blobs",
    "minimum_seconds",
    "median_seconds",
    "maximum_seconds",
    "duration_ratio",
    "duration_status",
]

rows = []
counts = Counter()

for family in families:
    cid = family["cluster_id"]

    values = sorted(groups[cid].values())

    row = {
        "cluster_id": cid,
        "representative_filename":
            family["representative_filename"],
        "representative_words":
            family["representative_words"],
        "distinct_timed_blobs": len(values),
    }

    if not values:
        status = "no-timed-evidence"

    else:
        low = min(values)
        high = max(values)

        ratio = high / low if low > 0 else None

        if len(values) == 1:
            status = "single-timed-source"
        elif ratio is None:
            status = "invalid-duration-review"
        elif ratio <= 1.01:
            status = "closely-consistent"
        elif ratio <= 1.15:
            status = "moderate-duration-variation"
        else:
            status = "substantial-duration-variation"

        row.update({
            "minimum_seconds": f"{low:.3f}",
            "median_seconds": f"{median(values):.3f}",
            "maximum_seconds": f"{high:.3f}",
            "duration_ratio":
                f"{ratio:.6f}" if ratio is not None else "",
        })

    row["duration_status"] = status
    counts[status] += 1
    rows.append(row)

output = Path(
    "inventories/supplementary-duration-summary.tsv"
)

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(rows)

print("SUPPLEMENTARY DURATION SUMMARY")
print()

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print("\nSUBSTANTIAL DURATION VARIATIONS")

for r in rows:
    if r["duration_status"] == "substantial-duration-variation":
        print(
            r["representative_filename"],
            r["minimum_seconds"],
            r["maximum_seconds"],
            r["duration_ratio"],
            sep="\t",
        )

print("\nFAMILIES WITHOUT TIMED EVIDENCE")

for r in rows:
    if r["duration_status"] == "no-timed-evidence":
        print(r["representative_filename"])

print()
print("Output:", output)
