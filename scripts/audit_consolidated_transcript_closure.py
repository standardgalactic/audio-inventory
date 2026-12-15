#!/usr/bin/env python3

import csv
from collections import defaultdict
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

sources = [
    ("inventories/transcript-catalogue.tsv", "content_hash"),
    ("inventories/canonical-transcripts.tsv", "content_hash"),
    ("analysis/supplementary-primary-comparison.tsv", "content_hash"),
    ("inventories/supplementary-classifications.tsv", "content_hash"),
    ("inventories/txt-only-classifications.tsv", "content_hash"),
    ("inventories/txt-only-external-sources.tsv", "content_hash"),
    ("inventories/consolidated-transcript-classifications.tsv",
     "content_hash"),
    ("inventories/consolidated-residual-classifications.tsv",
     "content_hash"),
    ("inventories/corrupted-transcript-lineage.tsv", "derived_blob"),
    ("inventories/corrupted-transcript-lineage.tsv", "original_blob"),
]

accounted = defaultdict(set)

for filename, field in sources:
    assert Path(filename).exists(), filename

    for row in read(filename):
        sha = row[field]

        if sha:
            accounted[sha].add(filename)

media = read("inventories/github-media.tsv")

consolidated = [
    r for r in media
    if r["repository"] == "standardgalactic/flyxion-corpus"
    and r["path"].startswith("transcripts/")
    and r["path"].lower().endswith(".txt")
]

groups = defaultdict(list)

for row in consolidated:
    groups[row["blob_sha"]].append(row)

fields = [
    "content_hash",
    "publication_associations",
    "representative_path",
    "accounting_status",
    "accounting_sources",
]

output = Path(
    "inventories/consolidated-transcript-closure.tsv"
)

unresolved = []

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()

    for sha, rows in sorted(groups.items()):
        evidence = accounted.get(sha, set())

        writer.writerow({
            "content_hash": sha,
            "publication_associations": len(rows),
            "representative_path": rows[0]["path"],
            "accounting_status":
                "accounted-for" if evidence else "unresolved",
            "accounting_sources": "|".join(sorted(evidence)),
        })

        if not evidence:
            unresolved.append(sha)

print("CONSOLIDATED TRANSCRIPT CLOSURE AUDIT")
print()
print("Publication associations:", len(consolidated))
print("Distinct transcript blobs:", len(groups))
print("Accounted-for blobs:", len(groups) - len(unresolved))
print("Unresolved blobs:", len(unresolved))

if groups:
    print(
        "Accounting coverage:",
        f"{100 * (len(groups) - len(unresolved)) / len(groups):.6f}%"
    )

for sha in unresolved:
    for row in groups[sha]:
        print("UNRESOLVED:", sha, row["path"])

print()
print("Output:", output)

if unresolved:
    raise SystemExit(1)
