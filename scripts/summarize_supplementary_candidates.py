#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict, Counter


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


rows = read_tsv(
    "analysis/supplementary-primary-comparison.tsv"
)

annotations = {
    r["content_hash"]: r
    for r in read_tsv(
        "inventories/supplementary-classifications.tsv"
    )
}

groups = defaultdict(list)

for r in rows:
    if r["status"] != "potential-additional-recording":
        continue

    annotation = annotations.get(r["content_hash"], {})

    for field in ("presentation_type", "provenance_status"):
        if field in annotation:
            r[field] = annotation[field]

    groups[r["normalized_stem"]].append(r)

results = []

for stem, members in groups.items():
    variants = defaultdict(list)

    for r in members:
        variants[r["lexical_sha256"]].append(r)

    representatives = [
        max(v, key=lambda r: int(r["word_count"]))
        for v in variants.values()
    ]

    representative = max(
        representatives,
        key=lambda r: int(r["word_count"]),
    )

    formats = sorted({
        r["presentation_type"]
        for r in members
        if r["presentation_type"] not in {
            "", "unclassified"
        }
    })

    provenance = sorted({
        r["provenance_status"]
        for r in members
        if r["provenance_status"] not in {
            "", "unresolved"
        }
    })

    counts = [
        int(r["word_count"])
        for r in representatives
    ]

    results.append({
        "normalized_stem": stem,
        "representative_filename": representative["filename"],
        "lexical_variants": len(variants),
        "transcript_associations": len(members),
        "minimum_words": min(counts),
        "maximum_words": max(counts),
        "has_timed_transcript": int(any(
            r["extension"] in {".vtt", ".srt"}
            for r in members
        )),
        "presentation_types": " | ".join(formats),
        "provenance_statuses": " | ".join(provenance),
        "repositories": " | ".join(sorted({
            r["repository"] for r in members
        })),
    })

results.sort(
    key=lambda r: (
        -r["maximum_words"],
        r["normalized_stem"],
    )
)

assert results, "No supplementary candidates found"

output = Path(
    "analysis/supplementary-candidate-groups.tsv"
)

with output.open("w", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
    )
    writer.writeheader()
    writer.writerows(results)

print("Additional candidate title groups:", len(results))

print("Distinct supplementary lexical hashes:", len({
    r["lexical_sha256"]
    for members in groups.values()
    for r in members
}))

print("Title groups with timed transcripts:", sum(
    r["has_timed_transcript"] for r in results
))

print("\nLEXICAL VARIANTS PER TITLE")

for n, count in sorted(Counter(
    r["lexical_variants"] for r in results
).items()):
    print(f"{n:3d} variants: {count:4d} titles")

print("\nWORD COUNT DISTRIBUTION")

for lower, upper in [
    (100, 500),
    (500, 2000),
    (2000, 4000),
    (4000, 6000),
    (6000, 8000),
    (8000, 10000),
    (10000, float("inf")),
]:
    count = sum(
        lower <= r["maximum_words"] < upper
        for r in results
    )

    print(f"{lower:6} - {upper:6}: {count:4d}")

print("\nCLASSIFIED TITLE GROUPS")

for kind, count in sorted(Counter(
    r["presentation_types"] or "unclassified"
    for r in results
).items()):
    print(f"{count:4d}  {kind}")

print("\nCANDIDATE TITLES")

for r in results:
    print(
        f'{r["maximum_words"]:6d} words',
        f'{r["lexical_variants"]:2d} variants',
        "timed" if r["has_timed_transcript"] else "plain",
        r["presentation_types"] or "unclassified",
        r["provenance_statuses"] or "unresolved",
        r["representative_filename"],
        sep="\t",
    )

print("\nOutput:", output)
