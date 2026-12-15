import csv
from pathlib import Path
from collections import Counter

source = Path(
    "analysis/consolidated-transcript-inspection.tsv"
)

with source.open(encoding="utf-8", newline="") as f:
    inspected = list(csv.DictReader(f, delimiter="\t"))

assert len(inspected) == 19

exceptions = {
    "703250e55b2cb094ef2a002ae5a631b389579999": (
        "written-document-reproduction",
        "user-associated",
        "narration-status-unresolved",
    ),
    "37c0e1f311d0fe658c307c1a824e1b7cee3ad0c6": (
        "conversational-overview",
        "probable-user-directed-generation",
        "probable-terminal-hallucination",
    ),
}

rows = []

for r in inspected:
    sha = r["content_hash"]

    assert r["integrity_status"] == "verified-git-blob"
    assert int(r["nul_bytes"]) == 0

    presentation, provenance, condition = exceptions.get(
        sha,
        (
            "conversational-overview",
            "probable-user-directed-generation",
            "apparently-complete",
        ),
    )

    rows.append({
        "content_hash": sha,
        "lexical_sha256": r["lexical_sha256"],
        "repository": r["repository"],
        "source_path": r["source_path"],
        "filename": r["filename"],
        "word_count": r["word_count"],
        "presentation_type": presentation,
        "provenance_status": provenance,
        "transcript_condition": condition,
        "classification_method":
            "manual-opening-and-ending-inspection",
    })

output = Path(
    "inventories/consolidated-transcript-classifications.tsv"
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print("Classified:", len(rows))

for kind, count in Counter(
    r["presentation_type"] for r in rows
).most_common():
    print(f"{count:4d}  {kind}")

print("Output:", output)
