#!/usr/bin/env python3

import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def utc(value):
    if not value:
        return ""

    dt = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if dt.tzinfo is None:
        raise ValueError(
            f"Timezone missing from timestamp: {value}"
        )

    return dt.astimezone(timezone.utc).isoformat()

primary = read(
    "inventories/canonical-transcripts.tsv"
)

clusters = read(
    "inventories/supplementary-clusters.tsv"
)

history = read(
    "inventories/supplementary-historical-chronology.tsv"
)

durations = read(
    "inventories/supplementary-integrated-durations.tsv"
)

cluster_map = {
    r["cluster_id"]: r for r in clusters
}

duration_map = {
    r["cluster_id"]: r for r in durations
}

fields = [
    "recording_id",
    "population",
    "recording_title",
    "recording_time",
    "earliest_git_author_date",
    "earliest_git_committer_date",
    "chronology_time",
    "chronology_source",
    "chronology_status",
    "duration_seconds",
    "duration_source",
    "word_count",
    "canonical_transcript_hash",
    "source_repository",
    "source_path",
    "historical_commit",
]

rows = []

for r in primary:

    chronology = utc(r["chronology_time"])

    rows.append({
        "recording_id": r["recording_id"],
        "population": "primary",
        "recording_title":
            Path(r["original_filename"]).stem,
        "recording_time": chronology,
        "earliest_git_author_date": "",
        "earliest_git_committer_date": "",
        "chronology_time": chronology,
        "chronology_source": r["chronology_source"],
        "chronology_status":
            "original-media-chronology-proxy",
        "duration_seconds": r["duration_seconds"],
        "duration_source": "original-acoustic-metadata",
        "word_count": r["word_count"],
        "canonical_transcript_hash":
            r["lexical_sha256"],
        "source_repository": r["repository"],
        "source_path": r["source_path"],
        "historical_commit": "",
    })

for r in history:

    cid = r["recording_family_id"]

    cluster = cluster_map[cid]
    duration = duration_map[cid]

    author = utc(r["earliest_author_date"])
    committer = utc(r["earliest_committer_date"])

    rows.append({
        "recording_id": cid,
        "population": "supplementary",
        "recording_title":
            Path(r["representative_filename"]).stem,
        "recording_time": "",
        "earliest_git_author_date": author,
        "earliest_git_committer_date": committer,
        "chronology_time": author,
        "chronology_source":
            "earliest-observed-git-author-date",
        "chronology_status":
            "historical-publication-proxy",
        "duration_seconds":
            duration["representative_duration_seconds"],
        "duration_source": duration["duration_source"],
        "word_count":
            cluster["representative_words"],
        "canonical_transcript_hash":
            cluster["representative_lexical_hash"],
        "source_repository":
            r["earliest_author_repository"],
        "source_path":
            r["earliest_author_path"],
        "historical_commit":
            r["earliest_author_commit"],
    })

assert len(primary) == 739
assert len(history) == 100
assert len(rows) == 839

assert len({
    r["recording_id"] for r in rows
}) == 839

rows.sort(
    key=lambda r: (
        not bool(r["chronology_time"]),
        r["chronology_time"],
        r["recording_id"],
    )
)

output = Path(
    "inventories/unified-recording-chronology.tsv"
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

populations = Counter(
    r["population"] for r in rows
)

sources = Counter(
    r["chronology_source"] for r in rows
)

duration_sources = Counter(
    r["duration_source"] for r in rows
)

dated = [
    r for r in rows if r["chronology_time"]
]

measured = [
    r for r in rows if r["duration_seconds"]
]

total_duration = sum(
    float(r["duration_seconds"]) for r in measured
)

total_words = sum(
    int(r["word_count"]) for r in rows
)

print("UNIFIED RECORDING CHRONOLOGY")
print()
print("Recording families:", len(rows))
print("Chronological coverage:", len(dated))
print("Duration coverage:", len(measured))
print("Representative words:", f"{total_words:,}")
print("Representative duration:",
      f"{total_duration / 3600:.2f} hours")

print("\nPOPULATIONS")

for name, count in sorted(populations.items()):
    print(f"{name}: {count}")

print("\nCHRONOLOGY SOURCES")

for name, count in sorted(sources.items()):
    print(f"{name}: {count}")

print("\nDURATION SOURCES")

for name, count in sorted(duration_sources.items()):
    print(f"{name}: {count}")

print("\nEARLIEST CHRONOLOGICAL EVIDENCE")

for r in dated[:10]:
    print(
        r["chronology_time"],
        r["population"],
        r["recording_title"],
        sep="\t",
    )

print("\nLATEST CHRONOLOGICAL EVIDENCE")

for r in dated[-10:]:
    print(
        r["chronology_time"],
        r["population"],
        r["recording_title"],
        sep="\t",
    )

print("\nOutput:", output)
