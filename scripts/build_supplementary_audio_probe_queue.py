#!/usr/bin/env python3

import csv
from collections import defaultdict
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

summary = read(
    "inventories/supplementary-duration-summary.tsv"
)

members = read(
    "inventories/supplementary-cluster-members.tsv"
)

media = read("inventories/github-media.tsv")

targets = {
    r["cluster_id"]: r
    for r in summary
    if r["duration_status"] in {
        "no-timed-evidence",
        "substantial-duration-variation",
    }
}

by_path = defaultdict(list)

for r in media:
    if r["extension"].lower() not in {
        ".mp3", ".m4a", ".wav", ".ogg", ".opus"
    }:
        continue

    key = (
        r["repository"],
        str(Path(r["path"]).with_suffix("")),
    )

    by_path[key].append(r)

publications = {}

for member in members:
    cid = member["cluster_id"]

    if cid not in targets:
        continue

    key = (
        member["repository"],
        str(Path(member["source_path"]).with_suffix("")),
    )

    for r in by_path[key]:
        identity = (
            cid,
            r["repository"],
            r["path"],
        )

        publications[identity] = r

fields = [
    "cluster_id",
    "representative_filename",
    "repository",
    "source_path",
    "content_hash",
    "size_bytes",
    "extension",
    "blob_path",
    "probe_reason",
]

rows = []

for (cid, repo, path), r in sorted(publications.items()):
    sha = r["blob_sha"]

    rows.append({
        "cluster_id": cid,
        "representative_filename":
            targets[cid]["representative_filename"],
        "repository": repo,
        "source_path": path,
        "content_hash": sha,
        "size_bytes": r["size_bytes"],
        "extension": r["extension"],
        "blob_path": str(
            Path("blobs") / sha[:2] / sha
        ),
        "probe_reason": targets[cid]["duration_status"],
    })

output = Path(
    "inventories/supplementary-audio-probe-queue.tsv"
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

unique = {
    r["content_hash"]: r for r in rows
}

covered = {
    r["cluster_id"] for r in rows
}

total_bytes = sum(
    int(r["size_bytes"])
    for r in unique.values()
)

print("SUPPLEMENTARY AUDIO PROBE QUEUE")
print()
print("Target families:", len(targets))
print("Families with audio:", len(covered))
print("Publication associations:", len(rows))
print("Distinct audio blobs:", len(unique))
print(f"Total audio size: {total_bytes / 2**20:.2f} MiB")

print("\nFAMILIES WITHOUT AUDIO")

for cid in sorted(set(targets) - covered):
    print(targets[cid]["representative_filename"])

print()
print("Output:", output)
