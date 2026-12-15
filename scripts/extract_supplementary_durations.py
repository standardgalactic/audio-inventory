#!/usr/bin/env python3

import csv
import re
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

media = read("inventories/github-media.tsv")

family_ids = {
    r["cluster_id"] for r in families
}

by_path = defaultdict(list)

for r in media:
    key = (
        r["repository"],
        str(Path(r["path"]).with_suffix("")),
    )
    by_path[key].append(r)

timestamp = re.compile(
    r"(?:(\d+):)?(\d{2}):(\d{2})[.,](\d{3})"
)

def seconds(match):
    hours, minutes, secs, millis = match.groups()

    return (
        int(hours or 0) * 3600
        + int(minutes) * 60
        + int(secs)
        + int(millis) / 1000
    )

def extract_duration(path):
    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )

    starts = []
    ends = []
    invalid = 0

    for line in text.splitlines():
        if "-->" not in line:
            continue

        left, right = line.split("-->", 1)

        a = timestamp.search(left)
        b = timestamp.search(right)

        if not a or not b:
            invalid += 1
            continue

        start = seconds(a)
        end = seconds(b)

        if end < start:
            invalid += 1
            continue

        starts.append(start)
        ends.append(end)

    if not ends:
        return None

    return {
        "first_cue_seconds": min(starts),
        "last_cue_seconds": max(ends),
        "cue_span_seconds": max(ends) - min(starts),
        "cue_count": len(ends),
        "invalid_cues": invalid,
    }

publications = {}

for member in members:
    cid = member["cluster_id"]

    if cid not in family_ids:
        continue

    key = (
        member["repository"],
        str(Path(member["source_path"]).with_suffix("")),
    )

    for r in by_path[key]:
        if r["extension"].lower() not in {".vtt", ".srt"}:
            continue

        identity = (
            cid,
            r["repository"],
            r["path"],
        )

        publications[identity] = r

fields = [
    "cluster_id",
    "repository",
    "source_path",
    "content_hash",
    "extension",
    "first_cue_seconds",
    "last_cue_seconds",
    "cue_span_seconds",
    "cue_count",
    "invalid_cues",
    "duration_status",
]

rows = []
cache = {}
counts = Counter()

for (cid, repo, path), r in sorted(publications.items()):
    sha = r["blob_sha"]

    blob = Path("blobs") / sha[:2] / sha

    if sha not in cache:
        if not blob.exists():
            cache[sha] = ("missing-blob", {})
        else:
            result = extract_duration(blob)

            if result is None:
                cache[sha] = ("no-valid-cues", {})
            else:
                cache[sha] = ("timed-transcript-endpoint", result)

    status, result = cache[sha]

    rows.append({
        "cluster_id": cid,
        "repository": repo,
        "source_path": path,
        "content_hash": sha,
        "extension": r["extension"],
        **result,
        "duration_status": status,
    })

    counts[status] += 1

output = Path(
    "inventories/supplementary-duration-evidence.tsv"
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
    r["cluster_id"] for r in rows
    if r["duration_status"] == "timed-transcript-endpoint"
}

print("SUPPLEMENTARY DURATION EVIDENCE")
print()
print("Timed publication associations:", len(rows))
print("Distinct timed transcript blobs:", len(cache))
print("Families with duration evidence:", len(covered))
print("Families without duration evidence:",
      len(family_ids - covered))

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print()
print("Output:", output)
