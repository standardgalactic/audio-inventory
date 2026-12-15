#!/usr/bin/env python3

import csv
import subprocess
from collections import defaultdict, Counter
from pathlib import Path

with open(
    "inventories/supplementary-audio-probe-queue.tsv",
    encoding="utf-8",
) as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)

for row in rows:
    groups[row["content_hash"]].append(row)

fields = [
    "content_hash",
    "size_bytes",
    "repository",
    "source_path",
    "blob_path",
    "local_repository",
    "availability",
]

output = []
counts = Counter()

for sha, candidates in sorted(groups.items()):
    selected = candidates[0]
    local_repo = ""
    blob = Path(selected["blob_path"])

    if blob.is_file():
        status = "content-addressed-blob"

    else:
        status = "remote-retrieval-required"

        for candidate in candidates:
            repo = (
                Path.home()
                / candidate["repository"].split("/")[-1]
            )

            if not (repo / ".git").exists():
                continue

            result = subprocess.run(
                [
                    "git", "-C", str(repo),
                    "cat-file", "-e", f"{sha}^{{blob}}"
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={
                    **__import__("os").environ,
                    "GIT_NO_LAZY_FETCH": "1",
                },
            )

            if result.returncode == 0:
                status = "local-git-object"
                local_repo = str(repo)
                selected = candidate
                break

    output.append({
        "content_hash": sha,
        "size_bytes": selected["size_bytes"],
        "repository": selected["repository"],
        "source_path": selected["source_path"],
        "blob_path": selected["blob_path"],
        "local_repository": local_repo,
        "availability": status,
    })

    counts[status] += 1

path = Path(
    "inventories/supplementary-audio-object-availability.tsv"
)

with path.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(output)

print("LOCAL AUDIO OBJECT AVAILABILITY")
print()

for status, count in sorted(counts.items()):
    size = sum(
        int(r["size_bytes"])
        for r in output
        if r["availability"] == status
    )

    print(
        f"{status}: {count} objects, "
        f"{size / 2**20:.2f} MiB"
    )

print()
print("Output:", path)
