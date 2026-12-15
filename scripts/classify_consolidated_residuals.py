#!/usr/bin/env python3

import csv
from collections import Counter
from pathlib import Path

source = Path("analysis/consolidated-residual-inspection.tsv")

with source.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

assert len(rows) == 10

decisions = {
    "4adf181f44902ca36815f1efba08fb993cd3a7a7": (
        "conversational-overview",
        "probable-user-directed-generation",
        "apparently-complete",
    ),
    "50889f75f53db602ed84a44c5fd7f166e672de87": (
        "conversational-overview",
        "probable-user-directed-generation",
        "apparently-complete",
    ),
    "ef38a71b9074aabe5aff1af04e7c6067e4ad6634": (
        "conversational-overview",
        "probable-user-directed-generation",
        "probable-terminal-hallucination",
    ),
    "bfa0008334c8c9e35264a105e969a418b34c8c5d": (
        "conversational-overview",
        "probable-user-directed-generation",
        "apparently-complete",
    ),
    "596bdc8fafdc147a46b807d65a3ec3d2633948f3": (
        "conversational-overview",
        "probable-user-directed-generation",
        "apparently-complete",
    ),
    "bb837a65e3ab422f5765439365f608efc3e48266": (
        "musical-composition",
        "user-confirmed",
        "completeness-unresolved",
    ),
    "10dbbe0ef15241012d6b5d0f49c7d3376e098cd7": (
        "music-only-video",
        "user-confirmed",
        "spurious-transcription",
    ),
    "6aa7b4214e6274dd60e866d913eab10f55fdc44a": (
        "short-audio-effect",
        "user-confirmed",
        "spurious-transcription",
    ),
    "b17c21beaeff845ee4820e564ed72f55a132a040": (
        "short-audio-effect",
        "user-confirmed",
        "spurious-transcription",
    ),
    "889451aad8309fbc622a01209d95e695ad3b1b1c": (
        "short-audio-effect",
        "user-confirmed",
        "spurious-transcription",
    ),
}

assert {r["content_hash"] for r in rows} == set(decisions)

fields = [
    "content_hash",
    "lexical_sha256",
    "repository",
    "source_path",
    "filename",
    "word_count",
    "presentation_type",
    "provenance_status",
    "transcript_condition",
    "classification_method",
]

results = []

for row in rows:
    assert row["integrity_status"] == "verified"
    assert int(row["nul_bytes"]) == 0

    presentation, provenance, condition = decisions[
        row["content_hash"]
    ]

    results.append({
        **{k: row[k] for k in fields[:6]},
        "presentation_type": presentation,
        "provenance_status": provenance,
        "transcript_condition": condition,
        "classification_method": (
            "user-confirmed-source-provenance"
            if provenance == "user-confirmed"
            else "manual-content-inspection"
        ),
    })

output = Path(
    "inventories/consolidated-residual-classifications.tsv"
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

for name, count in Counter(
    r["presentation_type"] for r in results
).most_common():
    print(count, name)

print("Total classified:", len(results))
print("Output:", output)
