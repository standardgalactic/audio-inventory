#!/usr/bin/env python3

import csv
from collections import Counter, defaultdict
from pathlib import Path


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


known = defaultdict(set)

sources = [
    ("inventories/transcript-catalogue.tsv", "content_hash"),
    ("inventories/canonical-transcripts.tsv", "content_hash"),
    ("analysis/supplementary-primary-comparison.tsv", "content_hash"),
    ("inventories/supplementary-classifications.tsv", "content_hash"),
    ("inventories/txt-only-classifications.tsv", "content_hash"),
    ("inventories/txt-only-external-sources.tsv", "content_hash"),
    ("inventories/consolidated-transcript-classifications.tsv", "content_hash"),
    ("inventories/consolidated-residual-classifications.tsv", "content_hash"),
    ("inventories/corrupted-transcript-lineage.tsv", "derived_blob"),
    ("inventories/corrupted-transcript-lineage.tsv", "original_blob"),
]

for path, field in sources:
    for row in read_tsv(path):
        sha = row[field].strip()

        if sha:
            known[sha].add(path)

media = read_tsv("inventories/github-media.tsv")

consolidated = [
    row for row in media
    if row["repository"] == "standardgalactic/flyxion-corpus"
    and row["path"].startswith("transcripts/")
    and row["path"].lower().endswith(".txt")
]

groups = defaultdict(list)

for row in consolidated:
    groups[row["blob_sha"]].append(row)

residuals = []
covered = 0
distribution = Counter()
sizes = Counter()

for sha, rows in sorted(groups.items()):
    if sha in known:
        covered += 1
        continue

    for row in rows:
        size = int(row["size_bytes"])

        if size < 5000:
            band = "below-5000"
        elif size <= 150000:
            band = "5000-150000"
        else:
            band = "above-150000"

        parts = row["path"].split("/")
        source_repo = parts[1] if len(parts) > 2 else "unknown"

        distribution[source_repo] += 1
        sizes[band] += 1

        blob = Path("blobs") / sha[:2] / sha

        residuals.append({
            "repository": row["repository"],
            "source_path": row["path"],
            "filename": row["filename"],
            "content_hash": sha,
            "size_bytes": size,
            "source_repository": source_repo,
            "size_band": band,
            "blob_path": str(blob),
            "availability": (
                "locally-available"
                if blob.is_file()
                else "retrieval-required"
            ),
        })

output = Path("inventories/consolidated-transcript-residuals.tsv")

fields = [
    "repository",
    "source_path",
    "filename",
    "content_hash",
    "size_bytes",
    "source_repository",
    "size_band",
    "blob_path",
    "availability",
]

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(residuals)

print("Consolidated TXT associations:", len(consolidated))
print("Distinct consolidated blobs:", len(groups))
print("Previously accounted-for blobs:", covered)
print("Residual associations:", len(residuals))
print("Distinct residual blobs:", len({
    r["content_hash"] for r in residuals
}))

print("\nResidual source repositories:")

for name, count in distribution.most_common():
    print(f"{count:6d}  {name}")

print("\nResidual size distribution:")

for name, count in sorted(sizes.items()):
    print(f"{count:6d}  {name}")

print("\nAvailability:")

for name, count in Counter(
    r["availability"] for r in residuals
).most_common():
    print(f"{count:6d}  {name}")

print("\nOutput:", output)
