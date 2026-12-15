#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from statistics import median
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

families = read(
    "inventories/supplementary-duration-summary.tsv"
)

queue = read(
    "inventories/supplementary-audio-probe-queue.tsv"
)

metadata = read(
    "inventories/supplementary-audio-metadata.tsv"
)

audio = {
    r["content_hash"]: r
    for r in metadata
    if r["probe_status"] == "verified-audio-duration"
}

groups = defaultdict(dict)

for r in queue:
    sha = r["content_hash"]

    if sha in audio:
        groups[r["cluster_id"]][sha] = float(
            audio[sha]["duration_seconds"]
        )

fields = [
    "cluster_id",
    "representative_filename",
    "representative_words",
    "timed_minimum_seconds",
    "timed_median_seconds",
    "timed_maximum_seconds",
    "distinct_audio_objects",
    "audio_minimum_seconds",
    "audio_median_seconds",
    "audio_maximum_seconds",
    "representative_duration_seconds",
    "duration_source",
    "duration_status",
]

rows = []
counts = Counter()
totals = defaultdict(float)

for r in families:
    cid = r["cluster_id"]

    values = sorted(groups[cid].values())

    row = {
        "cluster_id": cid,
        "representative_filename":
            r["representative_filename"],
        "representative_words":
            r["representative_words"],
        "timed_minimum_seconds":
            r["minimum_seconds"],
        "timed_median_seconds":
            r["median_seconds"],
        "timed_maximum_seconds":
            r["maximum_seconds"],
        "distinct_audio_objects": len(values),
    }

    if values:
        duration = median(values)

        source = "published-audio-median"

        row.update({
            "audio_minimum_seconds": f"{min(values):.6f}",
            "audio_median_seconds": f"{duration:.6f}",
            "audio_maximum_seconds": f"{max(values):.6f}",
        })

        status = (
            "multiple-audio-variants-review"
            if max(values) / min(values) > 1.15
            else "published-audio-duration"
        )

    elif r["median_seconds"]:
        duration = float(r["median_seconds"])

        source = "timed-transcript-median"
        status = r["duration_status"]

    else:
        duration = None
        source = "unavailable"
        status = "duration-unresolved"

    row.update({
        "representative_duration_seconds": (
            f"{duration:.6f}"
            if duration is not None else ""
        ),
        "duration_source": source,
        "duration_status": status,
    })

    rows.append(row)
    counts[source] += 1

    if duration is not None:
        totals[source] += duration

assert len(rows) == 102

output = Path(
    "inventories/supplementary-integrated-durations.tsv"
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

print("INTEGRATED SUPPLEMENTARY DURATIONS")
print()

for source, count in sorted(counts.items()):
    print(
        f"{source}: {count} families, "
        f"{totals[source] / 3600:.2f} hours"
    )

total = sum(totals.values()) / 3600

print()
print(f"Supplementary duration: {total:.2f} hours")
print(f"Combined duration: {561.08 + total:.2f} hours")

print("\nUNRESOLVED DURATIONS")

for r in rows:
    if not r["representative_duration_seconds"]:
        print(r["representative_filename"])

print("\nAUDIO VARIANT REVIEW")

for r in rows:
    if r["duration_status"] == "multiple-audio-variants-review":
        print(
            r["representative_filename"],
            r["audio_minimum_seconds"],
            r["audio_maximum_seconds"],
            sep="\t",
        )

print("\nTARTAN DURATION EVIDENCE")

for r in rows:
    if "tartan" in r["representative_filename"].lower():
        print(json_row := "\n".join(
            f"{k}: {v}" for k, v in r.items()
        ))

print()
print("Output:", output)
