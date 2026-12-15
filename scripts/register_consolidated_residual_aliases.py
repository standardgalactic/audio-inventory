#!/usr/bin/env python3

import csv
from collections import Counter, defaultdict
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

classified = read(
    "inventories/consolidated-residual-classifications.tsv"
)

comparisons = read(
    "analysis/consolidated-residual-reference-reconciliation.tsv"
)

groups = defaultdict(list)

for row in comparisons:
    groups[row["candidate_hash"]].append(row)

candidates = [
    r for r in classified
    if r["presentation_type"] == "conversational-overview"
]

assert len(candidates) == 5

assert set(groups) == {
    r["content_hash"] for r in candidates
}

fields = [
    "content_hash",
    "lexical_sha256",
    "repository",
    "source_path",
    "filename",
    "word_count",
    "presentation_type",
    "reference_population",
    "reference_identity",
    "reference_hash",
    "reference_filename",
    "reference_lexical_hash",
    "lexical_similarity",
    "candidate_coverage",
    "reference_coverage",
    "association_method",
    "relationship",
    "association_status",
]

aliases = []
unresolved = []

for row in candidates:
    best = max(
        groups[row["content_hash"]],
        key=lambda r: float(r["lexical_similarity"]),
    )

    similarity = float(best["lexical_similarity"])

    print(row["filename"])
    print("  Reference:", best["reference_filename"])
    print("  Population:", best["reference_population"])
    print("  Identity:", best["reference_identity"])
    print("  Similarity:", similarity)

    if similarity < 0.98:
        unresolved.append(row["filename"])
        print("  REVIEW REQUIRED")
        continue

    relationship = (
        "exact-lexical-alias"
        if similarity == 1.0
        else "alternate-transcription"
    )

    aliases.append({
        **{k: row[k] for k in fields[:7]},
        **{k: best[k] for k in fields[7:15]},
        "association_method": "lexical-sequence-alignment",
        "relationship": relationship,
        "association_status":
            "strongly-supported-common-recording",
    })

    print("  Relationship:", relationship)
    print()

if unresolved:
    raise SystemExit(
        "Unresolved candidates: " + ", ".join(unresolved)
    )

output = Path(
    "inventories/consolidated-residual-aliases.tsv"
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(aliases)

print("Registered aliases:", len(aliases))

print("Distinct reference identities:", len({
    (r["reference_population"], r["reference_identity"])
    for r in aliases
}))

print("Reference populations:")

for name, count in Counter(
    r["reference_population"] for r in aliases
).items():
    print(" ", name, count)

print("Output:", output)
