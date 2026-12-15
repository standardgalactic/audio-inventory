#!/usr/bin/env python3

import csv
from collections import Counter, defaultdict
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

clusters = read("inventories/supplementary-clusters.tsv")
members = read("inventories/supplementary-cluster-members.tsv")
partials = read("inventories/partial-transcript-associations.tsv")
media = read("inventories/github-media.tsv")

excluded = {
    r["cluster_id"]
    for r in partials
    if r["relationship"] == "partial-transcript"
}

families = [
    r for r in clusters
    if (
        "conversational-overview" in r["presentation_types"]
        or "debate" in r["presentation_types"]
    )
    and r["cluster_id"] not in excluded
]

assert len(families) == 102, len(families)

by_cluster = defaultdict(list)

for r in members:
    by_cluster[r["cluster_id"]].append(r)

by_path = defaultdict(list)

for r in media:
    key = (
        r["repository"],
        str(Path(r["path"]).with_suffix("")),
    )
    by_path[key].append(r)

fields = [
    "cluster_id",
    "representative_filename",
    "representative_words",
    "publication_repositories",
    "transcript_associations",
    "audio_publications",
    "timed_transcript_publications",
    "plain_text_publications",
    "chronology_evidence_status",
]

output = []
counts = Counter()

for family in families:
    cid = family["cluster_id"]
    publications = {}

    for member in by_cluster[cid]:
        key = (
            member["repository"],
            str(Path(member["source_path"]).with_suffix("")),
        )

        for publication in by_path[key]:
            identity = (
                publication["repository"],
                publication["path"],
            )
            publications[identity] = publication

    audio = [
        r for r in publications.values()
        if r["extension"].lower() in {
            ".mp3", ".m4a", ".wav", ".ogg", ".opus"
        }
    ]

    timed = [
        r for r in publications.values()
        if r["extension"].lower() in {".vtt", ".srt"}
    ]

    plain = [
        r for r in publications.values()
        if r["extension"].lower() == ".txt"
    ]

    if audio:
        status = "audio-publication-available"
    elif timed:
        status = "timed-transcript-available"
    elif plain:
        status = "plain-text-publication-only"
    else:
        status = "publication-association-unresolved"

    counts[status] += 1

    output.append({
        "cluster_id": cid,
        "representative_filename":
            family["representative_filename"],
        "representative_words":
            family["representative_words"],
        "publication_repositories": "|".join(sorted({
            r["repository"]
            for r in by_cluster[cid]
        })),
        "transcript_associations": len(by_cluster[cid]),
        "audio_publications": len(audio),
        "timed_transcript_publications": len(timed),
        "plain_text_publications": len(plain),
        "chronology_evidence_status": status,
    })

path = Path(
    "inventories/supplementary-chronology-survey.tsv"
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

print("SUPPLEMENTARY CHRONOLOGY SURVEY")
print()
print("Recording families:", len(families))
print()

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print()
print("Audio publication associations:",
      sum(r["audio_publications"] for r in output))

print("Timed transcript publication associations:",
      sum(r["timed_transcript_publications"] for r in output))

print("Plain-text publication associations:",
      sum(r["plain_text_publications"] for r in output))

print()
print("Output:", path)
