#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

base = read(
    "inventories/supplementary-history-targets.tsv"
)

families = read(
    "inventories/supplementary-chronology-survey.tsv"
)

media = read("inventories/github-media.tsv")

family_ids = {
    r["cluster_id"] for r in families
}

by_hash = defaultdict(list)

for r in media:
    by_hash[r["blob_sha"]].append(r)

fields = list(base[0])

targets = {
    (
        r["recording_family_id"],
        r["repository"],
        r["source_path"],
        r["content_hash"],
    ): r
    for r in base
}

initial_count = len(targets)
counts = Counter()

sources = [
    "inventories/txt-only-recording-aliases.tsv",
    "inventories/consolidated-transcript-aliases.tsv",
    "inventories/consolidated-residual-aliases.tsv",
]

for source in sources:
    for alias in read(source):

        population = alias.get(
            "reference_population", "supplementary"
        )

        if population != "supplementary":
            continue

        cid = (
            alias.get("supplementary_recording_id")
            or alias.get("reference_identity")
        )

        if cid not in family_ids:
            counts["unresolved-family"] += 1
            continue

        sha = alias["content_hash"]

        for r in by_hash[sha]:
            key = (
                cid,
                r["repository"],
                r["path"],
                sha,
            )

            if key in targets:
                continue

            targets[key] = {
                "recording_family_id": cid,
                "source_cluster_id": "",
                "repository": r["repository"],
                "source_path": r["path"],
                "content_hash": sha,
                "extension": r["extension"],
                "size_bytes": r["size_bytes"],
                "association_method":
                    "lexically-reconciled-transcript-alias",
            }

            counts[Path(source).stem] += 1

rows = sorted(
    targets.values(),
    key=lambda r: (
        r["repository"],
        r["recording_family_id"],
        r["source_path"],
    ),
)

output = Path(
    "inventories/supplementary-history-targets-expanded.tsv"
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

print("EXPANDED HISTORICAL TARGETS")
print()
print("Original associations:", initial_count)
print("Expanded associations:", len(rows))
print("Additional associations:", len(rows) - initial_count)
print("Distinct blobs:", len({
    r["content_hash"] for r in rows
}))
print("Repositories:", len({
    r["repository"] for r in rows
}))

for name, count in sorted(counts.items()):
    print(f"{name}: {count}")

print()
print("Output:", output)
