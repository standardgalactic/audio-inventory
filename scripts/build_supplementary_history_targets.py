#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

families = read(
    "inventories/supplementary-chronology-survey.tsv"
)

members = read(
    "inventories/supplementary-cluster-members.tsv"
)

partials = read(
    "inventories/partial-transcript-associations.tsv"
)

media = read("inventories/github-media.tsv")

family_ids = {
    r["cluster_id"] for r in families
}

family_map = {
    cid: cid for cid in family_ids
}

for r in partials:
    if r["relationship"] == "partial-transcript":
        preferred = r["preferred_cluster_id"]

        if preferred in family_ids:
            family_map[r["cluster_id"]] = preferred

by_path = defaultdict(list)

for r in media:
    key = (
        r["repository"],
        str(Path(r["path"]).with_suffix("")),
    )
    by_path[key].append(r)

fields = [
    "recording_family_id",
    "source_cluster_id",
    "repository",
    "source_path",
    "content_hash",
    "extension",
    "size_bytes",
    "association_method",
]

targets = {}

def register(cid, source_cluster, r, method):
    key = (
        cid,
        r["repository"],
        r["path"],
        r["blob_sha"],
    )

    targets[key] = {
        "recording_family_id": cid,
        "source_cluster_id": source_cluster,
        "repository": r["repository"],
        "source_path": r["path"],
        "content_hash": r["blob_sha"],
        "extension": r["extension"],
        "size_bytes": r["size_bytes"],
        "association_method": method,
    }

for member in members:
    source_cluster = member["cluster_id"]

    if source_cluster not in family_map:
        continue

    cid = family_map[source_cluster]

    key = (
        member["repository"],
        str(Path(member["source_path"]).with_suffix("")),
    )

    for r in by_path[key]:
        register(
            cid,
            source_cluster,
            r,
            "cluster-member-publication-stem",
        )

output = Path(
    "inventories/supplementary-history-targets.tsv"
)

rows = sorted(
    targets.values(),
    key=lambda r: (
        r["repository"],
        r["recording_family_id"],
        r["source_path"],
    ),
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

covered = {
    r["recording_family_id"] for r in rows
}

repositories = {
    r["repository"] for r in rows
}

objects = {
    r["content_hash"] for r in rows
}

print("SUPPLEMENTARY HISTORY TARGETS")
print()
print("Recording families:", len(family_ids))
print("Families represented:", len(covered))
print("Publication associations:", len(rows))
print("Distinct historical target blobs:", len(objects))
print("Repositories:", len(repositories))

print("\nPUBLICATION ASSOCIATIONS BY REPOSITORY")

for repo, count in Counter(
    r["repository"] for r in rows
).most_common():
    print(f"{repo}: {count}")

print("\nUNREPRESENTED FAMILIES")

for cid in sorted(family_ids - covered):
    print(cid)

print()
print("Output:", output)
