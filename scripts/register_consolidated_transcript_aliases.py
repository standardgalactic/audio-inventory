#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from pathlib import Path


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


classifications = read_tsv(
    "inventories/consolidated-transcript-classifications.tsv"
)

comparisons = read_tsv(
    "analysis/consolidated-transcript-reference-reconciliation.tsv"
)

groups = defaultdict(list)

for row in comparisons:
    groups[row["candidate_hash"]].append(row)

aliases = []
deferred = []

for candidate in classifications:
    sha = candidate["content_hash"]

    assert sha in groups, sha

    best = max(
        groups[sha],
        key=lambda r: (
            max(
                float(r["candidate_coverage"]),
                float(r["reference_coverage"]),
            ),
            float(r["lexical_similarity"]),
        ),
    )

    row = {
        "content_hash": sha,
        "lexical_sha256": candidate["lexical_sha256"],
        "repository": candidate["repository"],
        "source_path": candidate["source_path"],
        "filename": candidate["filename"],
        "word_count": candidate["word_count"],
        "presentation_type": candidate["presentation_type"],
        "reference_population": best["reference_population"],
        "reference_identity": best["reference_identity"],
        "reference_hash": best["reference_hash"],
        "reference_filename": best["reference_filename"],
        "reference_lexical_hash": best["reference_lexical_hash"],
        "lexical_similarity": best["lexical_similarity"],
        "candidate_coverage": best["candidate_coverage"],
        "reference_coverage": best["reference_coverage"],
        "association_method": "lexical-sequence-alignment",
    }

    if candidate["presentation_type"] != "conversational-overview":
        row["relationship"] = "related-document-variant"
        row["association_status"] = "recording-status-unresolved"
        deferred.append(row)
        continue

    similarity = float(best["lexical_similarity"])

    assert similarity >= 0.98, (
        candidate["filename"], similarity
    )

    row["relationship"] = (
        "exact-lexical-alias"
        if similarity == 1.0
        else "alternate-transcription"
    )

    row["association_status"] = (
        "strongly-supported-common-recording"
    )

    aliases.append(row)

assert len(aliases) == 18
assert len(deferred) == 1

fields = list(aliases[0])

for path, rows in [
    (
        "inventories/consolidated-transcript-aliases.tsv",
        aliases,
    ),
    (
        "inventories/consolidated-transcript-deferred.tsv",
        deferred,
    ),
]:
    with Path(path).open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"{path}: {len(rows)} rows")

print("\nReference populations:")

for key, count in Counter(
    r["reference_population"] for r in aliases
).most_common():
    print(key, count)

print("\nRelationships:")

for key, count in Counter(
    r["relationship"] for r in aliases
).most_common():
    print(key, count)

print("\nDistinct reference identities:")

print(len({
    (r["reference_population"], r["reference_identity"])
    for r in aliases
}))

print("\nAdditional recording families: 0")
