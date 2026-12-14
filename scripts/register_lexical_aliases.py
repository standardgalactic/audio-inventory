import csv
from pathlib import Path

source = Path(
    "analysis/supplementary-primary-comparison.tsv"
)

output = Path(
    "inventories/lexical-recording-aliases.tsv"
)

with source.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

fields = [
    "recording_id",
    "original_filename",
    "repository",
    "source_path",
    "filename",
    "extension",
    "content_hash",
    "lexical_sha256",
    "lexical_similarity",
    "shingle_containment",
    "association_method",
    "association_status",
]

results = []

for r in rows:
    if r["status"] not in {
        "exact-lexical-match",
        "near-identical-transcript",
        "probable-known-recording",
    }:
        continue

    results.append({
        "recording_id": r["matched_recording_id"],
        "original_filename": r["matched_original"],
        "repository": r["repository"],
        "source_path": r["source_path"],
        "filename": r["filename"],
        "extension": r["extension"],
        "content_hash": r["content_hash"],
        "lexical_sha256": r["lexical_sha256"],
        "lexical_similarity": r["lexical_similarity"],
        "shingle_containment": r["shingle_containment"],
        "association_method": "lexical-sequence-comparison",
        "association_status": r["status"],
    })

results.sort(
    key=lambda r: (
        r["original_filename"],
        r["repository"],
        r["source_path"],
    )
)

assert results, "No lexical aliases found"

with output.open("w", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

print("Registered associations:", len(results))

print("Distinct primary recordings:", len({
    r["recording_id"] for r in results
}))

print("Distinct lexical variants:", len({
    r["lexical_sha256"] for r in results
}))

print("Output:", output)
