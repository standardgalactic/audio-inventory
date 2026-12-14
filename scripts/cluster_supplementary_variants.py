#!/usr/bin/env python3

import csv
import hashlib

from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations

def read_tsv(path):
    with Path(path).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

rows = read_tsv(
    "analysis/supplementary-primary-comparison.tsv"
)

pairs = read_tsv(
    "analysis/supplementary-variant-comparison.tsv"
)

annotations = {
    r["content_hash"]: r
    for r in read_tsv(
        "inventories/supplementary-classifications.tsv"
    )
}

variants = defaultdict(list)

for r in rows:
    if r["status"] == "potential-additional-recording":
        variants[r["lexical_sha256"]].append(r)

similarities = {}

for r in pairs:
    a = r["lexical_hash_a"]
    b = r["lexical_hash_b"]

    similarities[frozenset((a, b))] = float(
        r["lexical_similarity"]
    )

def similarity(a, b):
    if a == b:
        return 1.0

    return similarities.get(
        frozenset((a, b)), 0.0
    )

def presentation_types(lexical):
    return {
        annotations.get(r["content_hash"], {}).get(
            "presentation_type",
            r.get("presentation_type", "unclassified")
        )
        for r in variants[lexical]
    } - {"", "unclassified"}

def compatible(a, b):
    pa = presentation_types(a)
    pb = presentation_types(b)

    return not pa or not pb or bool(pa & pb)

clusters = {
    lexical: {lexical}
    for lexical in variants
}

membership = {
    lexical: lexical
    for lexical in variants
}

threshold = 0.95

edges = sorted(
    pairs,
    key=lambda r: (
        -float(r["lexical_similarity"]),
        r["lexical_hash_a"],
        r["lexical_hash_b"],
    )
)

merges = 0
blocked = 0

for r in edges:
    if float(r["lexical_similarity"]) < threshold:
        continue

    a = r["lexical_hash_a"]
    b = r["lexical_hash_b"]

    ca = membership[a]
    cb = membership[b]

    if ca == cb:
        continue

    left = clusters[ca]
    right = clusters[cb]

    if not all(
        similarity(x, y) >= threshold
        and compatible(x, y)
        for x in left
        for y in right
    ):
        blocked += 1
        continue

    merged = left | right
    new_key = min(merged)

    del clusters[ca]
    del clusters[cb]

    clusters[new_key] = merged

    for lexical in merged:
        membership[lexical] = new_key

    merges += 1

fields = [
    "cluster_id",
    "representative_filename",
    "representative_lexical_hash",
    "lexical_variants",
    "transcript_associations",
    "minimum_similarity",
    "representative_words",
    "presentation_types",
    "provenance_statuses",
    "repositories",
    "member_lexical_hashes",
]

catalogue = []
member_rows = []

for members in clusters.values():
    members = sorted(members)

    cluster_id = hashlib.sha256(
        "\0".join(members).encode("utf-8")
    ).hexdigest()[:24]

    associations = [
        r
        for lexical in members
        for r in variants[lexical]
    ]

    representative = sorted(
        associations,
        key=lambda r: (
            -int(r["word_count"]),
            r["extension"].lower().lstrip(".") != "txt",
            r["repository"],
            r["source_path"],
        )
    )[0]

    minimum = min(
        (
            similarity(a, b)
            for a, b in combinations(members, 2)
        ),
        default=1.0,
    )

    presentations = set()
    provenance = set()

    for r in associations:
        annotation = annotations.get(
            r["content_hash"], {}
        )

        presentations.add(
            annotation.get(
                "presentation_type",
                r.get("presentation_type", "unclassified")
            )
        )

        provenance.add(
            annotation.get(
                "provenance_status",
                r.get("provenance_status", "unresolved")
            )
        )

        member_rows.append({
            "cluster_id": cluster_id,
            "lexical_sha256": r["lexical_sha256"],
            "content_hash": r["content_hash"],
            "repository": r["repository"],
            "source_path": r["source_path"],
            "filename": r["filename"],
        })

    catalogue.append({
        "cluster_id": cluster_id,
        "representative_filename": representative["filename"],
        "representative_lexical_hash":
            representative["lexical_sha256"],
        "lexical_variants": len(members),
        "transcript_associations": len(associations),
        "minimum_similarity": f"{minimum:.6f}",
        "representative_words": representative["word_count"],
        "presentation_types": "|".join(sorted(presentations)),
        "provenance_statuses": "|".join(sorted(provenance)),
        "repositories": "|".join(sorted({
            r["repository"] for r in associations
        })),
        "member_lexical_hashes": "|".join(members),
    })

catalogue.sort(
    key=lambda r: (
        -int(r["representative_words"]),
        r["representative_filename"],
    )
)

def write_tsv(path, fields, rows):
    with Path(path).open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fields, delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)

write_tsv(
    "inventories/supplementary-clusters.tsv",
    fields,
    catalogue,
)

write_tsv(
    "inventories/supplementary-cluster-members.tsv",
    [
        "cluster_id",
        "lexical_sha256",
        "content_hash",
        "repository",
        "source_path",
        "filename",
    ],
    member_rows,
)

print("SUPPLEMENTARY CLUSTER STATISTICS")
print("=" * 72)
print("Input lexical variants:", len(variants))
print("Input transcript associations:", len(member_rows))
print("Similarity threshold:", threshold)
print("Accepted merges:", merges)
print("Blocked merges:", blocked)
print("Provisional clusters:", len(catalogue))
print("Collapsed lexical variants:",
      len(variants) - len(catalogue))

print("\nCLUSTER SIZE DISTRIBUTION")

for size, count in sorted(Counter(
    r["lexical_variants"] for r in catalogue
).items()):
    print(f"{size:3d} variants: {count:4d} clusters")

print("\nPRESENTATION DISTRIBUTION")

for category, count in Counter(
    r["presentation_types"] for r in catalogue
).most_common():
    print(f"{count:4d}  {category}")

print("\nMULTI-VARIANT CLUSTERS")

for r in catalogue:
    if r["lexical_variants"] > 1:
        print(
            f"{r['lexical_variants']:2d} variants  "
            f"{r['minimum_similarity']}  "
            f"{r['representative_filename']}"
        )

print("\nCONVERSATIONAL OVERVIEW CLUSTERS")

overviews = [
    r for r in catalogue
    if r["presentation_types"] in {
        "conversational-overview",
        "conversational-debate",
    }
]

print("Provisional overview/debate clusters:",
      len(overviews))

print("Representative words:",
      sum(int(r["representative_words"])
          for r in overviews))
